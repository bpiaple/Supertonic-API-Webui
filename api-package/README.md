# Supertonic TTS API Package

FastAPI-based REST API wrapper for Supertonic Text-to-Speech synthesis. This package provides HTTP endpoints for generating high-quality multilingual speech using ONNX models.

## 🚀 Quick Start

### Installation

```bash
# Install dependencies
pip install -r requirements.txt
```

**Note**: On first run, ONNX models (~260MB) will be loaded from the `../assets/onnx/` directory.

### Running the Server

```bash
# Method 1: Direct execution
python main.py

# Method 2: Using uvicorn (development)
uvicorn main:app --host 0.0.0.0 --port 8600 --reload

# Method 3: Production with multiple workers
uvicorn main:app --host 0.0.0.0 --port 8600 --workers 4
```

The API will be accessible at `http://localhost:8600`

## 📚 API Reference

### Endpoints Overview

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check and status |
| GET | `/voices` | List all available voice IDs |
| POST | `/tts/synthesize` | Generate speech from text |

### 1. Health Check

Check if the API is running and operational.

```bash
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "version": "1.0.0"
}
```

### 2. List Voices

Retrieve all available voice identifiers.

```bash
GET /voices
```

**Response:**
```json
{
  "voices": ["M1", "M2", "M3", "M4", "M5", "F1", "F2", "F3", "F4", "F5"]
}
```

### 3. Synthesize Speech

Convert text to speech audio.

```bash
POST /tts/synthesize
Content-Type: application/json
```

**Request Body:**
```json
{
  "text": "Welcome to Supertonic Text-to-Speech synthesis.",
  "voice": "F3",
  "speed": 1.0
}
```

**Parameters:**
- `text` (string, required): Input text (max 5000 characters)
- `voice` (string, required): Voice ID (M1-M5 for male, F1-F5 for female)
- `speed` (float, optional): Speed multiplier, range 0.5-2.0 (default: 1.0)

**Response:**
- Content-Type: `audio/wav`
- Custom Headers:
  - `X-Processing-Time`: Synthesis duration in seconds
  - `X-Audio-Duration`: Generated audio length in seconds
  - `X-RTF`: Real-Time Factor (processing_time / audio_duration)
  - `X-Voice`: Voice ID used for synthesis

## 💡 Usage Examples

### cURL

```bash
# Check API health
curl http://localhost:8600/health

# Get available voices
curl http://localhost:8600/voices

# Basic synthesis
curl -X POST "http://localhost:8600/tts/synthesize" \
  -H "Content-Type: application/json" \
  -d '{"text":"Hello world","voice":"F3"}' \
  --output speech.wav

# With speed control
curl -X POST "http://localhost:8600/tts/synthesize" \
  -H "Content-Type: application/json" \
  -d '{"text":"This is faster speech.","voice":"M3","speed":1.3}' \
  --output fast_speech.wav

# View response headers (with -i flag)
curl -X POST "http://localhost:8600/tts/synthesize" \
  -H "Content-Type: application/json" \
  -d '{"text":"Metadata example","voice":"F2"}' \
  -i --output speech.wav
```

### Python

```python
import requests

# Synthesize speech
response = requests.post(
    "http://localhost:8600/tts/synthesize",
    json={
        "text": "This is a test of the API.",
        "voice": "M3",
        "speed": 1.0
    }
)

if response.status_code == 200:
    # Save audio file
    with open("output.wav", "wb") as f:
        f.write(response.content)
    
    # Print metadata
    print(f"Processing time: {response.headers['X-Processing-Time']} seconds")
    print(f"Audio duration: {response.headers['X-Audio-Duration']} seconds")
    print(f"Real-time factor: {response.headers['X-RTF']}")
else:
    print(f"Error {response.status_code}: {response.json()}")
```

### JavaScript/Node.js

```javascript
const fs = require('fs');
const fetch = require('node-fetch');

async function synthesize() {
  const response = await fetch('http://localhost:8600/tts/synthesize', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      text: 'JavaScript synthesis test',
      voice: 'F4',
      speed: 1.0
    })
  });

  if (response.ok) {
    const buffer = await response.buffer();
    fs.writeFileSync('output.wav', buffer);
    console.log('Processing time:', response.headers.get('x-processing-time'));
  }
}

synthesize();
```

## 🔧 Configuration

### Server Settings

Default configuration in `main.py`:

```python
HOST = "0.0.0.0"  # Listen on all network interfaces
PORT = 8600       # API port
```

### CORS Settings

By default, CORS is enabled for all origins. For production environments, restrict allowed origins:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com"],  # Specify allowed domains
    allow_credentials=True,
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)
```

### Asset Paths

ONNX models and voice embeddings are expected at:
- Models: `../assets/onnx/*.onnx`
- Voice styles: `../assets/voice_styles/*.json`

Modify the asset path if needed in your deployment.

## 📖 Interactive Documentation

FastAPI provides auto-generated interactive API documentation:

- **Swagger UI**: [http://localhost:8600/docs](http://localhost:8600/docs)
  - Interactive API testing interface
  - Try out endpoints directly in browser
  
- **ReDoc**: [http://localhost:8600/redoc](http://localhost:8600/redoc)
  - Clean, readable API documentation
  - Better for documentation reading

## ⚙️ Technical Details

### Voice Options

| Voice | Gender | Characteristics |
|-------|--------|-----------------|
| M1 | Male | Deep, authoritative |
| M2 | Male | Warm, friendly |
| M3 | Male | Professional, clear |
| M4 | Male | Calm, soothing |
| M5 | Male | Energetic, enthusiastic |
| F1 | Female | Calm, steady |
| F2 | Female | Bright, cheerful |
| F3 | Female | Professional announcer |
| F4 | Female | Warm, conversational |
| F5 | Female | Expressive, dynamic |

### Processing Pipeline

1. **Text Input**: Receives text and parameters via POST request
2. **Voice Loading**: Loads appropriate voice embedding from JSON
3. **ONNX Inference**: Runs through neural network pipeline:
   - Text Encoder → Duration Predictor → Vector Estimator → Vocoder
4. **Audio Output**: Returns WAV audio with metadata headers

### Performance

- **Initialization**: 2-5 seconds on first load (model loading)
- **Synthesis Speed**: 
  - CPU: ~2-4 seconds per sentence
  - GPU (CUDA): ~0.3-0.7 seconds per sentence
- **Memory Usage**: ~2-3GB RAM for loaded models
- **Concurrency**: Supports multiple workers in production mode

### Limitations

- **Text Length**: Maximum 5000 characters per request
- **Speed Range**: 0.5x to 2.0x (exact support depends on model implementation)
- **Audio Format**: Output is always 16-bit PCM WAV
- **Language Detection**: Automatic based on input text

## 🐛 Troubleshooting

### Port Already in Use

```bash
# Find process using port 8600
lsof -ti:8600

# Kill the process
kill -9 $(lsof -ti:8600)
```

### Missing ONNX Models

Ensure all required files exist in `../assets/onnx/`:
- `text_encoder.onnx`
- `duration_predictor.onnx`
- `vector_estimator.onnx`
- `vocoder.onnx`
- `tts.json`
- `unicode_indexer.json`

### Import Errors

```bash
# Reinstall dependencies
pip install --force-reinstall -r requirements.txt
```

### CUDA/GPU Issues

```bash
# Check CUDA availability
python -c "import onnxruntime; print(onnxruntime.get_available_providers())"

# If CUDA not found, API will automatically fall back to CPU
```

## 🚀 Production Deployment

### Multi-Worker Setup

```bash
# Run with 4 worker processes
uvicorn main:app --host 0.0.0.0 --port 8600 --workers 4
```

### Using Gunicorn

```bash
gunicorn main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8600
```

### Systemd Service

Create `/etc/systemd/system/supertonic-api.service`:

```ini
[Unit]
Description=Supertonic TTS API
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/path/to/api-package
ExecStart=/usr/bin/uvicorn main:app --host 0.0.0.0 --port 8600 --workers 4
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

Then:
```bash
sudo systemctl enable supertonic-api
sudo systemctl start supertonic-api
```

## 📝 Notes

- TTS engine initialization occurs at server startup (2-5 seconds delay)
- Models are loaded into memory and persist across requests
- Each worker process loads its own copy of models
- Speed parameter may have limited effect depending on model implementation
- CORS is enabled by default for development; restrict for production
- Request processing is synchronous per worker; use multiple workers for concurrency

## 📄 License

Part of the Supertonic TTS project. See main repository for licensing details.
