# Supertonic TTS API

FastAPI-based REST API for the Supertonic text-to-speech engine.

## Installation

```bash
cd api
pip install -r requirements.txt
```

## Running the API

```bash
# Development mode
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Production mode with multiple workers
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

The API will be available at `http://localhost:8000`

## API Documentation

Interactive API documentation is available at:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Endpoints

### POST /api/tts/synthesize

Generate speech from text (returns WAV file).

**Request Body:**

```json
{
  "text": "Hello, this is a test.",
  "voice": "M3",
  "language": "en",
  "quality": 5,
  "speed": 1.0,
  "format": "wav"
}
```

**Parameters:**

- `text` (required): Text to synthesize (10-5000 characters)
- `voice` (optional): Voice ID - M1-M5 (male), F1-F5 (female). Default: "M3"
- `language` (optional): Language code - en, ko, es, pt, fr. Default: "en"
- `quality` (optional): Quality level 2-16 (higher = better quality, slower). Default: 5
- `speed` (optional): Speech speed 0.8-1.3. Default: 1.0
- `format` (optional): Output format - "wav" or "chunked". Default: "wav"

**Response:**
Returns a WAV audio file with metadata in headers:

- `X-Processing-Time`: Time taken to generate audio (seconds)
- `X-Audio-Duration`: Duration of generated audio (seconds)
- `X-Chars-Per-Second`: Characters processed per second
- `X-RTF`: Real-time factor (processing_time / audio_duration)

**Example with curl:**

```bash
curl -X POST "http://localhost:8000/api/tts/synthesize" \
  -H "Content-Type: application/json" \
  -d '{"text":"Hello world!","voice":"M3","language":"en"}' \
  --output speech.wav
```

### GET /api/tts/synthesize

Simplified GET endpoint for quick testing.

**Example:**

```bash
curl "http://localhost:8000/api/tts/synthesize?text=Hello%20world&voice=F2&language=en" \
  --output speech.wav
```

### POST /api/tts/stream

Stream speech synthesis with automatic text chunking for long texts.

**Request Body:** Same as `/api/tts/synthesize`

**Response:** Streaming audio with chunks separated by silence.

**Example with Python:**

```python
import requests

response = requests.post(
    "http://localhost:8000/api/tts/stream",
    json={
        "text": "This is a long text that will be chunked and streamed...",
        "voice": "M3",
        "language": "en",
        "quality": 5,
        "speed": 1.0
    },
    stream=True
)

with open("speech_stream.wav", "wb") as f:
    for chunk in response.iter_content(chunk_size=8192):
        f.write(chunk)
```

### GET /api/voices

Get available voices.

**Response:**

```json
{
  "voices": {
    "M1": "Alex - A lively, upbeat male voice",
    "M2": "James - A deep, robust male voice",
    "M3": "Robert - A polished, authoritative male voice",
    "M4": "Sam - A soft, neutral-toned male voice",
    "M5": "Daniel - A warm, soft-spoken male voice",
    "F1": "Sarah - A calm female voice",
    "F2": "Lily - A bright, cheerful female voice",
    "F3": "Jessica - A clear, professional female voice",
    "F4": "Olivia - A crisp, confident female voice",
    "F5": "Emily - A kind, gentle female voice"
  }
}
```

### GET /api/languages

Get available languages.

**Response:**

```json
{
  "languages": {
    "en": "English",
    "ko": "Korean",
    "es": "Spanish",
    "pt": "Portuguese",
    "fr": "French"
  }
}
```

## Example Usage

### Python

```python
import requests

# Simple synthesis
response = requests.post(
    "http://localhost:8000/api/tts/synthesize",
    json={
        "text": "Hello, this is Supertonic speaking!",
        "voice": "F2",
        "language": "en",
        "quality": 8,
        "speed": 1.1
    }
)

# Save audio
with open("output.wav", "wb") as f:
    f.write(response.content)

# Get metrics from headers
print(f"Processing time: {response.headers['X-Processing-Time']}s")
print(f"Audio duration: {response.headers['X-Audio-Duration']}s")
print(f"RTF: {response.headers['X-RTF']}")
```

### JavaScript/TypeScript

```javascript
// Using fetch
async function synthesizeSpeech(text) {
  const response = await fetch('http://localhost:8000/api/tts/synthesize', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      text: text,
      voice: 'M3',
      language: 'en',
      quality: 5,
      speed: 1.0
    })
  });
  
  const audioBlob = await response.blob();
  const audioUrl = URL.createObjectURL(audioBlob);
  
  // Play audio
  const audio = new Audio(audioUrl);
  audio.play();
  
  // Get metrics
  console.log('Processing time:', response.headers.get('X-Processing-Time'));
  console.log('Audio duration:', response.headers.get('X-Audio-Duration'));
}

synthesizeSpeech('Hello from JavaScript!');
```

### cURL

```bash
# Basic synthesis
curl -X POST "http://localhost:8000/api/tts/synthesize" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "This is a test.",
    "voice": "M3",
    "language": "en",
    "quality": 5,
    "speed": 1.0
  }' \
  --output speech.wav

# Using GET endpoint
curl "http://localhost:8000/api/tts/synthesize?text=Quick%20test&voice=F1&language=en" \
  --output quick_test.wav

# Stream long text
curl -X POST "http://localhost:8000/api/tts/stream" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "This is a very long text that will be automatically chunked and streamed for better performance...",
    "voice": "M2",
    "language": "en"
  }' \
  --output stream.wav
```

## Performance Tips

1. **Quality vs Speed**: Lower quality values (2-5) are faster, higher values (10-16) produce better quality
2. **Text Length**: For texts >300 characters (120 for Korean), use the `/stream` endpoint for better responsiveness
3. **GPU Acceleration**: The API will automatically use CUDA if available for faster synthesis
4. **Caching**: Consider implementing response caching for frequently requested phrases

## Docker Deployment

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Expose port
EXPOSE 8000

# Run application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

Build and run:

```bash
docker build -t supertonic-api .
docker run -p 8000:8000 -v $(pwd)/../assets:/app/assets supertonic-api
```

## Error Handling

All endpoints return appropriate HTTP status codes:

- `200`: Success
- `400`: Bad request (invalid parameters)
- `422`: Validation error
- `500`: Internal server error
- `503`: Service unavailable (TTS engine not initialized)

Error response format:

```json
{
  "detail": "Error message here"
}
```

## License

Same as Supertonic project.
