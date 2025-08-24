#!/usr/bin/env python3
"""
Ejemplo de chatbot RAG que utiliza transcripciones con timestamps
"""

import json
import re
from typing import List, Dict, Optional
from datetime import datetime
import os

class VideoRAGChatbot:
    def __init__(self, chunks_file: str, index_file: str):
        """
        Inicializa el chatbot con chunks e índice de búsqueda
        """
        with open(chunks_file, 'r', encoding='utf-8') as f:
            self.chunks = json.load(f)
        
        with open(index_file, 'r', encoding='utf-8') as f:
            self.index = json.load(f)
        
        print(f"Chatbot cargado con {len(self.chunks)} chunks")
    
    def search(self, query: str, max_results: int = 5) -> List[Dict]:
        """
        Busca chunks relevantes para una consulta
        """
        query_words = query.lower().split()
        matching_chunks = set()
        
        for word in query_words:
            if word in self.index["by_keyword"]:
                matching_chunks.update(self.index["by_keyword"][word])
        
        # Ordenar por relevancia (número de palabras coincidentes)
        chunk_scores = {}
        for chunk_idx in matching_chunks:
            chunk = self.chunks[chunk_idx]
            text = chunk["text"].lower()
            score = sum(1 for word in query_words if word in text)
            chunk_scores[chunk_idx] = score
        
        # Ordenar por puntuación y tomar los mejores
        sorted_chunks = sorted(chunk_scores.items(), key=lambda x: x[1], reverse=True)
        top_chunks = sorted_chunks[:max_results]
        
        return [self.chunks[idx] for idx, score in top_chunks]
    
    def search_by_time(self, start_time: str = None, end_time: str = None) -> List[Dict]:
        """
        Busca chunks por rango de tiempo (formato MM:SS o HH:MM:SS)
        """
        def time_to_seconds(time_str: str) -> float:
            parts = time_str.split(':')
            if len(parts) == 2:
                return int(parts[0]) * 60 + int(parts[1])
            elif len(parts) == 3:
                return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
            return 0
        
        start_seconds = time_to_seconds(start_time) if start_time else None
        end_seconds = time_to_seconds(end_time) if end_time else None
        
        results = []
        for chunk in self.chunks:
            chunk_start = chunk["metadata"]["start_time"]
            chunk_end = chunk["metadata"]["end_time"]
            
            if start_seconds is not None and chunk_end < start_seconds:
                continue
            if end_seconds is not None and chunk_start > end_seconds:
                continue
            
            results.append(chunk)
        
        return results
    
    def generate_response(self, query: str) -> str:
        """
        Genera una respuesta basada en la consulta del usuario
        """
        # Detectar si la consulta es sobre tiempo específico
        time_pattern = r'(\d{1,2}:\d{2}(?::\d{2})?)'
        time_matches = re.findall(time_pattern, query)
        
        if time_matches:
            # Búsqueda por tiempo
            time_query = time_matches[0]
            results = self.search_by_time(start_time=time_query)
            
            if results:
                chunk = results[0]
                response = f"En el minuto {time_query} del video:\n\n"
                response += f"**{chunk['metadata']['start_timestamp']} - {chunk['metadata']['end_timestamp']}**\n"
                response += f"{chunk['text']}\n\n"
                response += f"*Duración del segmento: {chunk['metadata']['duration']:.1f} segundos*"
                return response
            else:
                return f"No encontré contenido específico en el minuto {time_query}."
        
        # Búsqueda por texto
        results = self.search(query)
        
        if not results:
            return "No encontré información relevante sobre tu consulta en el video."
        
        response = f"Basándome en el contenido del video, aquí está lo que encontré:\n\n"
        
        for i, chunk in enumerate(results, 1):
            response += f"**{i}. {chunk['metadata']['start_timestamp']} - {chunk['metadata']['end_timestamp']}**\n"
            response += f"{chunk['text']}\n\n"
        
        response += f"*Encontré {len(results)} segmentos relevantes*"
        return response
    
    def get_video_summary(self) -> str:
        """
        Genera un resumen del video basado en los chunks
        """
        total_duration = max(chunk["metadata"]["end_time"] for chunk in self.chunks)
        total_segments = sum(chunk["metadata"]["segment_count"] for chunk in self.chunks)
        
        summary = f"**Resumen del Video:**\n\n"
        summary += f"• Duración total: {self.format_timestamp(total_duration)}\n"
        summary += f"• Segmentos de transcripción: {total_segments}\n"
        summary += f"• Chunks para RAG: {len(self.chunks)}\n\n"
        
        # Mostrar algunos chunks del inicio, medio y final
        if len(self.chunks) >= 3:
            summary += "**Inicio del video:**\n"
            summary += f"{self.chunks[0]['metadata']['start_timestamp']}: {self.chunks[0]['text'][:100]}...\n\n"
            
            mid_idx = len(self.chunks) // 2
            summary += "**Medio del video:**\n"
            summary += f"{self.chunks[mid_idx]['metadata']['start_timestamp']}: {self.chunks[mid_idx]['text'][:100]}...\n\n"
            
            summary += "**Final del video:**\n"
            summary += f"{self.chunks[-1]['metadata']['start_timestamp']}: {self.chunks[-1]['text'][:100]}...\n"
        
        return summary
    
    def format_timestamp(self, seconds: float) -> str:
        """Convierte segundos a formato MM:SS o HH:MM:SS"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        else:
            return f"{minutes:02d}:{secs:02d}"

def main():
    """
    Función principal para demostrar el chatbot
    """
    # Buscar archivos de chunks e índice
    video_dir = "video"
    chunks_files = [f for f in os.listdir(video_dir) if f.endswith("-chunks.json")]
    
    if not chunks_files:
        print("No se encontraron archivos de chunks. Ejecuta primero process_transcript.py")
        return
    
    # Usar el primer archivo encontrado
    chunks_file = os.path.join(video_dir, chunks_files[0])
    index_file = chunks_file.replace("-chunks.json", "-index.json")
    
    if not os.path.exists(index_file):
        print(f"No se encontró el archivo de índice: {index_file}")
        return
    
    # Inicializar chatbot
    chatbot = VideoRAGChatbot(chunks_file, index_file)
    
    print("🤖 Chatbot RAG con Timestamps Inicializado")
    print("=" * 50)
    print(chatbot.get_video_summary())
    print("=" * 50)
    
    # Ejemplos de consultas
    example_queries = [
        "¿Qué es project management?",
        "¿Qué dice en el minuto 2:30?",
        "¿Cuáles son las habilidades necesarias?",
        "¿Qué experiencia tiene Emilio?",
        "¿Qué dice entre 1:00 y 2:00?"
    ]
    
    print("\n📝 Ejemplos de consultas que puedes hacer:")
    for i, query in enumerate(example_queries, 1):
        print(f"{i}. {query}")
    
    print("\n💬 Escribe 'salir' para terminar")
    print("-" * 50)
    
    # Loop de chat interactivo
    while True:
        try:
            user_input = input("\n👤 Tú: ").strip()
            
            if user_input.lower() in ['salir', 'exit', 'quit']:
                print("👋 ¡Hasta luego!")
                break
            
            if not user_input:
                continue
            
            print("\n🤖 Chatbot:")
            response = chatbot.generate_response(user_input)
            print(response)
            
        except KeyboardInterrupt:
            print("\n👋 ¡Hasta luego!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    main() 