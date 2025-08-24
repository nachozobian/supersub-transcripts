#!/usr/bin/env python3
"""
Script para procesar transcripciones con timestamps y prepararlas para RAG
"""

import json
import re
import os
from typing import List, Dict, Tuple
from datetime import datetime

def parse_transcript_file(file_path: str) -> List[Dict]:
    """
    Parsea un archivo de transcripción con timestamps y extrae los segmentos JSON
    """
    segments = []
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Buscar todos los comentarios JSON en el archivo
    json_pattern = r'<!-- JSON: ({[^}]+}) -->'
    matches = re.findall(json_pattern, content)
    
    for match in matches:
        try:
            # Limpiar el JSON y parsearlo
            json_str = match.replace('\\"', '"')
            segment = json.loads(json_str)
            segments.append(segment)
        except json.JSONDecodeError as e:
            print(f"Error parsing JSON: {e}")
            continue
    
    return segments

def create_rag_chunks(segments: List[Dict], chunk_size: int = 3) -> List[Dict]:
    """
    Crea chunks para RAG combinando múltiples segmentos con contexto temporal
    """
    chunks = []
    
    for i in range(0, len(segments), chunk_size):
        chunk_segments = segments[i:i + chunk_size]
        
        # Combinar texto de los segmentos
        combined_text = " ".join([seg["text"] for seg in chunk_segments])
        
        # Obtener timestamps de inicio y fin
        start_time = chunk_segments[0]["start"]
        end_time = chunk_segments[-1]["end"]
        
        # Crear metadata para el chunk
        metadata = {
            "start_time": start_time,
            "end_time": end_time,
            "start_timestamp": format_timestamp(start_time),
            "end_timestamp": format_timestamp(end_time),
            "segment_count": len(chunk_segments),
            "segment_indices": list(range(i, i + len(chunk_segments))),
            "duration": end_time - start_time
        }
        
        chunks.append({
            "text": combined_text,
            "metadata": metadata,
            "segments": chunk_segments
        })
    
    return chunks

def format_timestamp(seconds: float) -> str:
    """Convierte segundos a formato MM:SS o HH:MM:SS"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    else:
        return f"{minutes:02d}:{secs:02d}"

def save_rag_chunks(chunks: List[Dict], output_path: str):
    """
    Guarda los chunks en formato JSON para uso en RAG
    """
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(chunks, f, indent=2, ensure_ascii=False)
    
    print(f"Guardados {len(chunks)} chunks en {output_path}")

def create_searchable_index(chunks: List[Dict]) -> Dict:
    """
    Crea un índice de búsqueda por palabras clave y timestamps
    """
    index = {
        "by_keyword": {},
        "by_timestamp": {},
        "by_duration": {}
    }
    
    for i, chunk in enumerate(chunks):
        text = chunk["text"].lower()
        metadata = chunk["metadata"]
        
        # Indexar por palabras clave
        words = re.findall(r'\b\w+\b', text)
        for word in words:
            if len(word) > 3:  # Solo palabras de más de 3 caracteres
                if word not in index["by_keyword"]:
                    index["by_keyword"][word] = []
                index["by_keyword"][word].append(i)
        
        # Indexar por timestamp
        start_minute = int(metadata["start_time"] // 60)
        if start_minute not in index["by_timestamp"]:
            index["by_timestamp"][start_minute] = []
        index["by_timestamp"][start_minute].append(i)
        
        # Indexar por duración
        duration_range = f"{int(metadata['duration'] // 30) * 30}-{int(metadata['duration'] // 30) * 30 + 30}s"
        if duration_range not in index["by_duration"]:
            index["by_duration"][duration_range] = []
        index["by_duration"][duration_range].append(i)
    
    return index

def search_chunks(chunks: List[Dict], index: Dict, query: str = None, 
                 start_time: float = None, end_time: float = None) -> List[Dict]:
    """
    Busca chunks por texto, tiempo o ambos
    """
    results = []
    
    if query:
        query_words = query.lower().split()
        matching_chunks = set()
        
        for word in query_words:
            if word in index["by_keyword"]:
                matching_chunks.update(index["by_keyword"][word])
        
        # Filtrar por tiempo si se especifica
        if start_time is not None or end_time is not None:
            filtered_chunks = []
            for chunk_idx in matching_chunks:
                chunk = chunks[chunk_idx]
                chunk_start = chunk["metadata"]["start_time"]
                chunk_end = chunk["metadata"]["end_time"]
                
                if start_time is not None and chunk_end < start_time:
                    continue
                if end_time is not None and chunk_start > end_time:
                    continue
                
                filtered_chunks.append(chunk_idx)
            matching_chunks = set(filtered_chunks)
        
        results = [chunks[i] for i in matching_chunks]
    
    elif start_time is not None or end_time is not None:
        # Solo búsqueda por tiempo
        for chunk in chunks:
            chunk_start = chunk["metadata"]["start_time"]
            chunk_end = chunk["metadata"]["end_time"]
            
            if start_time is not None and chunk_end < start_time:
                continue
            if end_time is not None and chunk_start > end_time:
                continue
            
            results.append(chunk)
    
    return results

def main():
    """
    Función principal para procesar transcripciones
    """
    # Buscar archivos de transcripción en la carpeta video
    video_dir = "video"
    transcript_files = []
    
    for file in os.listdir(video_dir):
        if file.endswith("-transcript.txt"):
            transcript_files.append(os.path.join(video_dir, file))
    
    if not transcript_files:
        print("No se encontraron archivos de transcripción en la carpeta 'video'")
        return
    
    print(f"Archivos de transcripción encontrados: {len(transcript_files)}")
    
    for transcript_file in transcript_files:
        print(f"\nProcesando: {transcript_file}")
        
        # Parsear el archivo
        segments = parse_transcript_file(transcript_file)
        print(f"Segmentos extraídos: {len(segments)}")
        
        if not segments:
            print("No se pudieron extraer segmentos del archivo")
            continue
        
        # Crear chunks para RAG
        chunks = create_rag_chunks(segments, chunk_size=3)
        print(f"Chunks creados: {len(chunks)}")
        
        # Crear índice de búsqueda
        index = create_searchable_index(chunks)
        print(f"Índice creado con {len(index['by_keyword'])} palabras clave")
        
        # Guardar chunks
        base_name = os.path.splitext(transcript_file)[0]
        chunks_file = f"{base_name}-chunks.json"
        index_file = f"{base_name}-index.json"
        
        save_rag_chunks(chunks, chunks_file)
        
        with open(index_file, 'w', encoding='utf-8') as f:
            json.dump(index, f, indent=2, ensure_ascii=False)
        
        print(f"Índice guardado en: {index_file}")
        
        # Ejemplo de búsqueda
        print("\nEjemplo de búsqueda:")
        results = search_chunks(chunks, index, query="project management")
        print(f"Resultados para 'project management': {len(results)} chunks")
        
        if results:
            print("Primer resultado:")
            result = results[0]
            print(f"  Tiempo: {result['metadata']['start_timestamp']} - {result['metadata']['end_timestamp']}")
            print(f"  Texto: {result['text'][:100]}...")

if __name__ == "__main__":
    main() 