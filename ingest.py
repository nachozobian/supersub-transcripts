# ingest_youtube_with_timestamps.py
import os, re, sys
from typing import Optional, List, Dict
from youtube_transcript_api import (
    YouTubeTranscriptApi,
    NoTranscriptFound,
    TranscriptsDisabled,
)

# Preferencias de idioma: primero español, luego inglés
LANG_PREF = ["es", "en"]

def youtube_id(url: str) -> str:
    if "v=" in url:
        return url.split("v=")[-1].split("&")[0]
    return url.rstrip("/").rsplit("/", 1)[-1].split("?")[0]

def format_timestamp(seconds: float) -> str:
    """Convierte segundos a formato MM:SS o HH:MM:SS"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    else:
        return f"{minutes:02d}:{secs:02d}"

def fetch_transcript_segments(video_id):
    """
    Obtiene transcripciones con timestamps usando YouTube Transcript API
    """
    try:
        # Obtener lista de transcripciones disponibles
        transcripts = YouTubeTranscriptApi().list(video_id)
        
        # Intentar obtener transcripción en inglés primero
        try:
            transcript = transcripts.find_generated_transcript(['en'])
            fetched = transcript.fetch()
            print(f"    ✅ Transcripción en inglés encontrada")
        except:
            # Si no hay inglés, intentar español
            try:
                transcript = transcripts.find_generated_transcript(['es'])
                fetched = transcript.fetch()
                print(f"    ✅ Transcripción en español encontrada")
            except:
                # Si no hay transcripciones generadas, intentar cualquier idioma disponible
                transcript_list = list(transcripts)
                if transcript_list:
                    transcript = transcript_list[0]  # Tomar la primera disponible
                    fetched = transcript.fetch()
                    print(f"    ✅ Transcripción encontrada en {transcript.language}")
                else:
                    print(f"    ❌ No se encontraron transcripciones")
                    return []

        segments = []
        for s in fetched:
            if isinstance(s, dict):
                start = float(s.get("start", 0.0))
                duration = float(s.get("duration", 0.0))
                text = s.get("text", "")
            else:
                # FetchedTranscriptSnippet object
                start = float(getattr(s, "start", 0.0))
                duration = float(getattr(s, "duration", 0.0))
                text = getattr(s, "text", "")

            end = start + duration
            text = text.replace("\n", " ").strip()
            if text:
                segments.append({"start": start, "end": end, "text": text})
        
        return segments
        
    except Exception as e:
        print(f"    ❌ Error obteniendo transcripción: {e}")
        return []

def save_transcript_with_timestamps(segments: List[Dict], output_path: str):
    """Guarda la transcripción con timestamps en formato legible"""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("# Transcripción con Timestamps\n\n")
        
        for i, segment in enumerate(segments, 1):
            start_time = format_timestamp(segment["start"])
            end_time = format_timestamp(segment["end"])
            text = segment["text"]
            
            f.write(f"## Segmento {i} [{start_time} - {end_time}]\n")
            f.write(f"{text}\n\n")
            
            # También agregar formato JSON para procesamiento posterior
            f.write(f"<!-- JSON: {{\"start\": {segment['start']}, \"end\": {segment['end']}, \"text\": \"{text}\"}} -->\n\n")

def main(url: str):
    vid = youtube_id(url)
    print(f"[i] Video ID: {vid}")

    segments = fetch_transcript_segments(vid)
    
    if not segments:
        print("[!] No se pudo generar transcripción.")
        return False

    print(f"[i] Encontrados {len(segments)} segmentos con timestamps.")

    os.makedirs("video", exist_ok=True)
    local_path = os.path.join("video", f"{vid}-transcript.txt")

    save_transcript_with_timestamps(segments, local_path)
    print(f"[i] Transcripción guardada localmente: {local_path}")
    print("[✓] Procesamiento completado exitosamente.")
    return True

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python ingest.py <youtube_url>")
        sys.exit(1)
    main(sys.argv[1])
