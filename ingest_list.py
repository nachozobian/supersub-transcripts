# ingest_playlist_simple.py
import argparse
import os
import re
import sys
import time
import subprocess
import random
from typing import List, Optional
from urllib.parse import urlparse, parse_qs

from yt_dlp import YoutubeDL

def normalize_playlist_url(url_or_id: str) -> str:
    """Normaliza la URL de la lista de reproducción"""
    if "://" not in url_or_id and url_or_id.startswith(("PL", "UU", "LL", "OL", "RD")):
        return f"https://www.youtube.com/playlist?list={url_or_id}"
    u = urlparse(url_or_id)
    qs = parse_qs(u.query)
    if "list" in qs and qs["list"]:
        return f"https://www.youtube.com/playlist?list={qs['list'][0]}"
    return url_or_id

def list_playlist_video_ids(playlist_input: str) -> List[str]:
    """
    Extrae los IDs de todos los videos de una lista de reproducción de YouTube
    """
    playlist_url = normalize_playlist_url(playlist_input)
    ydl_opts = {
        "quiet": True,
        "simulate": True,          # no downloads
        "skip_download": True,
        "extract_flat": True,      # metadata only
        "dump_single_json": True,
        "yesplaylist": True,
        "ignoreerrors": True,
    }

    try:
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(playlist_url, download=False)

        entries = (info or {}).get("entries") or []
        ids: List[str] = []
        for e in entries:
            vid = (e.get("id") or e.get("url") or "").strip()
            if "watch?v=" in vid:
                vid = vid.split("watch?v=")[-1].split("&")[0]
            if vid:
                ids.append(vid)
        return ids
    except Exception as e:
        print(f"[!] Error extrayendo lista de reproducción: {e}")
        return []

def get_video_info(video_id: str) -> dict:
    """
    Obtiene información básica del video (título, duración, etc.)
    """
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": True,
    }

    try:
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f"https://www.youtube.com/watch?v={video_id}", download=False)
            return {
                "title": info.get("title", "Unknown"),
                "duration": info.get("duration", 0),
                "uploader": info.get("uploader", "Unknown"),
            }
    except Exception as e:
        print(f"[!] Error obteniendo información del video: {e}")
        return {"title": "Unknown", "duration": 0, "uploader": "Unknown"}

def run_ingest_for_video(video_id: str, max_retries: int = 3) -> bool:
    """
    Ejecuta ingest.py para un video específico con reintentos
    """
    for attempt in range(max_retries):
        try:
            # Construir la URL del video
            video_url = f"https://www.youtube.com/watch?v={video_id}"
            
            # Ejecutar ingest.py como subproceso
            result = subprocess.run([
                sys.executable, "ingest.py", video_url
            ], capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                print(f"    ✅ Video procesado exitosamente")
                return True
            else:
                error_msg = result.stderr.strip()
                if "blocked" in error_msg.lower() or "too many requests" in error_msg.lower():
                    print(f"    ⚠️  Intento {attempt + 1}/{max_retries}: YouTube bloqueando solicitudes")
                    if attempt < max_retries - 1:
                        wait_time = (attempt + 1) * 30  # Esperar 30, 60, 90 segundos
                        print(f"    ⏳ Esperando {wait_time} segundos antes del siguiente intento...")
                        time.sleep(wait_time)
                    continue
                else:
                    print(f"    ❌ Error en ingest.py: {error_msg}")
                    return False
                    
        except subprocess.TimeoutExpired:
            print(f"    ⚠️  Intento {attempt + 1}/{max_retries}: Timeout")
            if attempt < max_retries - 1:
                time.sleep(30)
            continue
        except Exception as e:
            print(f"    ❌ Error ejecutando ingest.py: {e}")
            return False
    
    print(f"    ❌ Falló después de {max_retries} intentos")
    return False

def main():
    p = argparse.ArgumentParser(
        description="Ejecuta ingest.py para todos los videos de una lista de reproducción de YouTube"
    )
    p.add_argument("playlist", help="URL o ID de la lista de reproducción de YouTube")
    p.add_argument("--limit", type=int, default=0, help="Máximo número de videos a procesar (0 = todos)")
    p.add_argument("--offset", type=int, default=0, help="Saltar los primeros N videos")
    p.add_argument("--sleep", type=float, default=5.0, help="Segundos de espera entre videos")
    p.add_argument("--dry-run", action="store_true", help="Solo listar videos sin procesarlos")
    p.add_argument("--retries", type=int, default=3, help="Número de reintentos por video")
    args = p.parse_args()

    # Obtener lista de videos
    print(f"[i] Extrayendo videos de la lista de reproducción...")
    video_ids = list_playlist_video_ids(args.playlist)
    
    if args.offset:
        video_ids = video_ids[args.offset:]
    if args.limit and args.limit > 0:
        video_ids = video_ids[:args.limit]

    if not video_ids:
        print("[!] La lista de reproducción no tiene videos o es inaccesible.")
        sys.exit(1)

    print(f"[i] Encontrados {len(video_ids)} videos")

    if args.dry_run:
        print("\n[DRY RUN] Videos que serían procesados:")
        for i, vid in enumerate(video_ids, 1):
            video_info = get_video_info(vid)
            print(f"  {i}. {video_info['title']} ({vid})")
        return

    # Procesar videos
    successful = 0
    failed = 0
    start_time = time.time()

    print(f"\n🚀 Iniciando procesamiento de {len(video_ids)} videos...")
    print("=" * 80)

    for idx, video_id in enumerate(video_ids, 1):
        print(f"\n[{idx}/{len(video_ids)}] Procesando video: {video_id}")
        
        # Obtener información del video
        video_info = get_video_info(video_id)
        title = video_info["title"]
        duration = video_info["duration"]
        
        print(f"    📹 Título: {title}")
        if duration > 0:
            minutes = duration // 60
            seconds = duration % 60
            print(f"    ⏱️  Duración: {minutes}:{seconds:02d}")
        
        # Ejecutar ingest.py con reintentos
        print(f"    🔄 Ejecutando ingest.py...")
        success = run_ingest_for_video(video_id, args.retries)
        
        if success:
            successful += 1
        else:
            failed += 1
        
        # Esperar entre videos (excepto el último)
        if idx < len(video_ids):
            # Agregar variabilidad al tiempo de espera para evitar patrones
            actual_sleep = args.sleep + random.uniform(-1, 1)
            print(f"    ⏳ Esperando {actual_sleep:.1f} segundos...")
            time.sleep(actual_sleep)

    # Resumen final
    elapsed_time = time.time() - start_time
    print("\n" + "=" * 80)
    print(f"🎉 Procesamiento completado en {elapsed_time:.1f} segundos")
    print(f"✅ Exitosos: {successful}")
    print(f"❌ Fallidos: {failed}")
    print(f"📊 Tasa de éxito: {(successful/len(video_ids)*100):.1f}%")
    print(f"\n📁 Los archivos se guardaron en la carpeta 'video/'")

if __name__ == "__main__":
    main()