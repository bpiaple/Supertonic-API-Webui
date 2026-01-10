# Supertonic TTS API (Package Wrapper)

FastAPI wrapper for the `supertonic` Python package.

## Installation

```bash
pip install -r requirements.txt
```

**Note**: First run will automatically download models (~260MB).

## Running the API

```bash
# Development mode with auto-reload
uvicorn main:app --host 0.0.0.0 --port 8600 --reload

# Production mode
uvicorn main:app --host 0.0.0.0 --port 8600 --workers 4
```

Or run directly:
```bash
python main.py
```

## API Endpoints

### Health Check
```bash
GET /health
```

### List Available Voices
```bash
GET /voices
```

### Synthesize Speech
```bash
POST /tts/synthesize
Content-Type: application/json

{
  "text": "The train delay was announced at 4:45 PM on Wed, Apr 3, 2024.",
  "voice": "F3",
  "speed": 1.0
}
```

**Available Voices**: M1, M2, M3, M4, M5, F1, F2, F3, F4, F5

**Response**: WAV audio file with headers:
- `X-Processing-Time`: Time taken (seconds)
- `X-Audio-Duration`: Audio length (seconds)
- `X-RTF`: Real-time factor
- `X-Voice`: Voice used

## cURL Examples

```bash
# Get available voices
curl http://localhost:8600/voices

# Synthesize speech
curl -X POST "http://localhost:8600/tts/synthesize" \
  -H "Content-Type: application/json" \
  -d '{"text":"Hello world","voice":"F3","speed":1.0}' \
  --output speech.wav

# Check headers for metadata
curl -X POST "http://localhost:8600/tts/synthesize" \
  -H "Content-Type: application/json" \
  -d '{"text":"Hello world","voice":"M3"}' \
  -i --output speech.wav
```

## API Documentation

Interactive API documentation available at:
- Swagger UI: http://localhost:8600/docs
- ReDoc: http://localhost:8600/redoc

## Configuration

- **Host**: `0.0.0.0` (all interfaces)
- **Port**: `8600`
- **CORS**: Enabled for all origins (modify for production)
- **Auto-download**: Models downloaded on first run

## Notes

- The TTS engine initializes on startup (may take a few seconds)
- Models are cached after first download
- Speed parameter range: 0.5 - 2.0 (may not be supported by supertonic package)
- Text length limit: 5000 characters per request
