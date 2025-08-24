# SuperSub - Sistema de Transcripción con Timestamps para RAG

Este proyecto permite extraer transcripciones de videos de YouTube con timestamps precisos y prepararlas para su uso en sistemas RAG (Retrieval-Augmented Generation) para chatbots.

## 🚀 Características

- **Extracción de transcripciones** con timestamps precisos
- **Fallback a Speech-to-Text** cuando no hay subtítulos disponibles
- **Procesamiento para RAG** con chunks optimizados
- **Búsqueda por tiempo** y contenido
- **Chatbot de ejemplo** que puede referenciar momentos específicos del video

## 📁 Estructura del Proyecto

```
SuperSub/
├── ingest.py                    # Script principal de extracción
├── process_transcript.py        # Procesamiento para RAG
├── rag_chatbot_example.py       # Chatbot de ejemplo
├── requirements.txt             # Dependencias
├── video/                       # Carpeta con transcripciones
│   ├── {video_id}-transcript.txt
│   ├── {video_id}-chunks.json
│   └── {video_id}-index.json
└── README.md
```

## 🛠️ Instalación

1. **Instalar dependencias:**
```bash
pip install -r requirements.txt
```

2. **Configurar Google Cloud:**
   - Asegúrate de tener configuradas las credenciales de Google Cloud
   - El proyecto debe tener habilitado Vertex AI y Speech-to-Text

3. **Instalar ffmpeg** (requerido para yt-dlp):
   - Windows: `choco install ffmpeg`
   - macOS: `brew install ffmpeg`
   - Linux: `sudo apt install ffmpeg`

## 📖 Uso

### 1. Extraer Transcripción con Timestamps (Video Individual)

```bash
python ingest.py "https://www.youtube.com/watch?v=VIDEO_ID"
```

Esto generará:
- `video/{video_id}-transcript.txt` - Transcripción con timestamps
- Importará automáticamente a Vertex RAG Engine

### 2. Procesar Lista de Reproducción Completa

```bash
python ingest_list.py "https://www.youtube.com/playlist?list=PLAYLIST_ID"
```

Opciones disponibles:
```bash
# Procesar solo los primeros 10 videos
python ingest_list.py "PLAYLIST_URL" --limit 10

# Saltar los primeros 5 videos
python ingest_list.py "PLAYLIST_URL" --offset 5

# Solo listar videos sin procesarlos (dry run)
python ingest_list.py "PLAYLIST_URL" --dry-run

# Generar resumen de la lista de reproducción
python ingest_list.py "PLAYLIST_URL" --summary

# Esperar 5 segundos entre videos
python ingest_list.py "PLAYLIST_URL" --sleep 5
```

### 3. Procesar para RAG

```bash
python process_transcript.py
```

Esto creará:
- `video/{video_id}-chunks.json` - Chunks optimizados para RAG
- `video/{video_id}-index.json` - Índice de búsqueda

### 4. Usar el Chatbot

```bash
python rag_chatbot_example.py
```

## 📝 Formato de Transcripción

### Antes (sin timestamps):
```
hi
we're so excited that you're here
i'm emilio and i'm a program manager on
```

### Después (con timestamps):
```
# Transcripción con Timestamps

## Segmento 1 [00:00 - 00:03]
hi

<!-- JSON: {"start": 0.0, "end": 3.0, "text": "hi"} -->

## Segmento 2 [00:03 - 00:07]
we're so excited that you're here

<!-- JSON: {"start": 3.0, "end": 7.0, "text": "we're so excited that you're here"} -->
```

## 🤖 Chatbot RAG

El chatbot puede responder preguntas como:

- **"¿Qué es project management?"** - Búsqueda por contenido
- **"¿Qué dice en el minuto 2:30?"** - Búsqueda por tiempo específico
- **"¿Qué dice entre 1:00 y 2:00?"** - Búsqueda por rango de tiempo
- **"¿Cuáles son las habilidades necesarias?"** - Búsqueda semántica

### Ejemplo de Respuesta:
```
Basándome en el contenido del video, aquí está lo que encontré:

**1. 00:25 - 00:30**
project management is the application of knowledge skills

**2. 01:15 - 01:20**
tools and techniques to meet the project requirements

*Encontré 2 segmentos relevantes*
```

## 🔧 Configuración

### Variables de Entorno
```bash
export GOOGLE_APPLICATION_CREDENTIALS="path/to/credentials.json"
```

### Configuración del Proyecto
En `ingest.py`, modifica:
```python
PROJECT   = "tu-proyecto-id"
LOCATION  = "us-central1"
CORPUS    = "projects/tu-proyecto/locations/us-central1/ragCorpora/TU_CORPUS_ID"
```

## 📊 Estructura de Datos

### Chunks JSON
```json
{
  "text": "combined text from segments",
  "metadata": {
    "start_time": 0.0,
    "end_time": 15.0,
    "start_timestamp": "00:00",
    "end_timestamp": "00:15",
    "segment_count": 3,
    "duration": 15.0
  },
  "segments": [...]
}
```

### Índice de Búsqueda
```json
{
  "by_keyword": {
    "project": [0, 5, 12],
    "management": [0, 5, 12]
  },
  "by_timestamp": {
    "0": [0, 1, 2],
    "1": [3, 4, 5]
  },
  "by_duration": {
    "0-30s": [0, 1, 2]
  }
}
```

## 🎯 Casos de Uso

### 1. Cursos Online
- Referenciar momentos específicos de lecciones
- Crear índices de contenido por tema
- Generar resúmenes temporales
- **Procesar listas de reproducción completas** de cursos

### 2. Entrevistas y Podcasts
- Buscar citas específicas por tiempo
- Crear clips automáticos
- Indexar por temas discutidos
- **Procesar series completas** de entrevistas

### 3. Tutoriales
- Navegación temporal por pasos
- Búsqueda de técnicas específicas
- Creación de guías interactivas
- **Procesar series de tutoriales** paso a paso

### 4. Listas de Reproducción Completas
- **Procesamiento en lote** de múltiples videos
- **Resúmenes automáticos** de listas de reproducción
- **Control de progreso** con límites y offsets
- **Manejo de errores** robusto para videos problemáticos

## 🔍 Búsquedas Avanzadas

### Por Tiempo
```python
# Buscar contenido en un rango específico
results = chatbot.search_by_time(start_time="1:30", end_time="2:00")
```

### Por Contenido
```python
# Buscar por palabras clave
results = chatbot.search("project management skills")
```

### Combinadas
```python
# Buscar contenido específico en un rango de tiempo
results = chatbot.search("budget planning", start_time="5:00", end_time="10:00")
```

## 🚨 Solución de Problemas

### Error de Transcripción
- Verifica que el video tenga subtítulos habilitados
- Asegúrate de que ffmpeg esté instalado correctamente
- Revisa las credenciales de Google Cloud

### Error de RAG
- Verifica la configuración del proyecto en Vertex AI
- Asegúrate de que el corpus exista y sea accesible
- Revisa los permisos de la cuenta de servicio

### Error de Chatbot
- Verifica que los archivos chunks.json e index.json existan
- Asegúrate de haber ejecutado process_transcript.py primero

## 📈 Mejoras Futuras

- [ ] Soporte para múltiples idiomas
- [ ] Integración con más plataformas de video
- [ ] Análisis de sentimiento por segmento
- [ ] Generación automática de resúmenes
- [ ] Interfaz web para el chatbot
- [ ] Exportación a formatos adicionales (SRT, VTT)

## 🤝 Contribuciones

Las contribuciones son bienvenidas. Por favor:

1. Fork el proyecto
2. Crea una rama para tu feature
3. Commit tus cambios
4. Push a la rama
5. Abre un Pull Request

## 📄 Licencia

Este proyecto está bajo la Licencia MIT. Ver `LICENSE` para más detalles. 