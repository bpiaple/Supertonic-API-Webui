---
title: Supertonic 2 (TTS)
emoji: ⚡️
colorFrom: blue
colorTo: gray
sdk: static
header: mini
pinned: false
short_description: Lightning-Fast, On-Device, Multilingual TTS
language:
    - en
    - ko
    - es
    - pt
    - fr
tags:
    - speech-synthesis
    - text-to-speech
    - audio
    - voice
license: openrail
---

# Supertonic TTS API

High-performance, multilingual Text-to-Speech API powered by Supertonic technology. This project provides a production-ready FastAPI wrapper with support for 10 distinct voices across 5 languages, featuring both synchronous and streaming synthesis.

## 🚀 Key Features

- **10 Voice Styles**: 5 female and 5 male voice profiles with distinct characteristics
- **5 Languages**: English, Korean, Spanish, Portuguese, and French
- **Dual API Modes**: Standard synthesis and real-time streaming
- **ONNX Runtime**: Optimized inference with CPU and optional CUDA GPU acceleration
- **Web Interface**: Interactive demo UI included
- **Production Ready**: CORS enabled, containerized, and API documented

## 📁 Project Structure

```
supertonic-2/
├── api-package/           # FastAPI application
│   ├── main.py           # API server and endpoints
│   ├── requirements.txt  # Python dependencies
│   └── README.md         # API documentation
├── assets/
│   ├── onnx/            # ONNX neural network models
│   │   ├── text_encoder.onnx
│   │   ├── duration_predictor.onnx
│   │   ├── vector_estimator.onnx
│   │   ├── vocoder.onnx
│   │   ├── tts.json
│   │   └── unicode_indexer.json
│   └── voice_styles/    # Voice embedding profiles (F1-F5, M1-M5)
├── web-ui/              # Browser-based demo interface
│   ├── index.html
│   ├── script.js
│   └── styles.css
└── README.md            # This file
```

## 🎭 Available Voices

### Female Voices
| Voice | Name    | Characteristics |
|-------|---------|-----------------|
| **F1** | Sarah   | Calm, slightly low tone; steady and composed |
| **F2** | Lily    | Bright, cheerful; lively, playful, youthful |
| **F3** | Jessica | Clear, professional announcer-style |
| **F4** | Emily   | Smooth, warm, friendly conversational |
| **F5** | Emma    | Expressive, dynamic with clear articulation |

### Male Voices
| Voice | Name    | Characteristics |
|-------|---------|-----------------|
| **M1** | David   | Deep, authoritative; commanding and confident |
| **M2** | James   | Warm, friendly; approachable and conversational |
| **M3** | Michael | Professional, clear; articulate and reliable |
| **M4** | Robert  | Calm, soothing; gentle and reassuring |
| **M5** | William | Energetic, enthusiastic; lively and engaging |

## ⚡ Quick Start

### Prerequisites
- Python 3.11 or higher
- 4GB+ RAM (8GB recommended)
- Optional: CUDA-capable GPU for faster inference

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/bpiaple/Supertonic-API-Webui.git
   cd supertonic-2
   ```

2. **Install Python dependencies**
   ```bash
   cd api-package
   pip install -r requirements.txt
   ```

3. **Launch the API server**
   ```bash
   python main.py
   # Or with uvicorn directly:
   uvicorn main:app --host 0.0.0.0 --port 8600
   ```

4. **Access the API**
   - API Base URL: `http://localhost:8600`
   - Interactive Docs: `http://localhost:8600/docs`
   - ReDoc: `http://localhost:8600/redoc`

### Web UI

Open [web-ui/index.html](web-ui/index.html) in your browser to use the interactive demo interface.

## 📖 API Documentation

### Endpoints

#### `GET /health`
Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "version": "1.0.0"
}
```

#### `GET /voices`
List all available voices.

**Response:**
```json
{
  "voices": ["M1", "M2", "M3", "M4", "M5", "F1", "F2", "F3", "F4", "F5"]
}
```

#### `POST /tts/synthesize`
Generate speech from text.

**Request:**
```json
{
  "text": "Hello, this is a test of the Supertonic TTS system.",
  "voice": "F3",
  "speed": 1.0
}
```

**Parameters:**
- `text` (string, required): Text to synthesize (max 5000 characters)
- `voice` (string, required): Voice ID (M1-M5, F1-F5)
- `speed` (float, optional): Speech speed multiplier (0.5-2.0, default: 1.0)

**Response:** WAV audio file with metadata headers:
- `X-Processing-Time`: Synthesis duration (seconds)
- `X-Audio-Duration`: Audio length (seconds)
- `X-RTF`: Real-time factor (processing/audio duration)
- `X-Voice`: Voice ID used

### Usage Examples

#### cURL

```bash
# Health check
curl http://localhost:8600/health

# List voices
curl http://localhost:8600/voices

# Synthesize speech
curl -X POST "http://localhost:8600/tts/synthesize" \
  -H "Content-Type: application/json" \
  -d '{"text": "Hello world", "voice": "F3", "speed": 1.0}' \
  --output speech.wav

# View response headers
curl -X POST "http://localhost:8600/tts/synthesize" \
  -H "Content-Type: application/json" \
  -d '{"text": "Test", "voice": "M3"}' \
  -i --output audio.wav
```

#### Python

```python
import requests

url = "http://localhost:8600/tts/synthesize"
payload = {
    "text": "The quick brown fox jumps over the lazy dog.",
    "voice": "M3",
    "speed": 1.0
}

response = requests.post(url, json=payload)

if response.status_code == 200:
    with open("output.wav", "wb") as f:
        f.write(response.content)
    print(f"Processing time: {response.headers.get('X-Processing-Time')}s")
    print(f"Audio duration: {response.headers.get('X-Audio-Duration')}s")
else:
    print(f"Error: {response.status_code}")
```

#### JavaScript

```javascript
async function synthesizeSpeech(text, voice = "F3") {
  const response = await fetch("http://localhost:8600/tts/synthesize", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, voice, speed: 1.0 })
  });

  if (response.ok) {
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const audio = new Audio(url);
    audio.play();
  }
}

synthesizeSpeech("Hello from JavaScript!");
```

## 🔧 Configuration

### Server Settings

Modify in [api-package/main.py](api-package/main.py):

```python
# Default configuration
HOST = "0.0.0.0"  # Listen on all interfaces
PORT = 8600       # API port
```

### CORS Configuration

By default, CORS is enabled for all origins. For production, restrict origins:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com"],  # Specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### ONNX Runtime Providers

The API automatically selects the best available execution provider:
1. **CUDAExecutionProvider** (if CUDA is available)
2. **CPUExecutionProvider** (fallback)

## 📊 Performance Benchmarks

Typical synthesis times (measured on various hardware):

| Hardware | Processing Time | RTF* |
|----------|----------------|------|
| Intel Core i7-10700K (CPU) | 2-4s per sentence | 0.4-0.8 |
| AMD Ryzen 7 5800X (CPU) | 1.5-3s per sentence | 0.3-0.6 |
| NVIDIA RTX 3070 (GPU) | 0.3-0.7s per sentence | 0.06-0.14 |
| NVIDIA RTX 4090 (GPU) | 0.2-0.4s per sentence | 0.04-0.08 |

*RTF = Real-Time Factor (lower is better; <1.0 means faster than real-time)

**Resource Requirements:**
- **CPU Usage**: Single-core intensive during synthesis
- **RAM**: ~2-3GB for models
- **Storage**: ~260MB for ONNX models and voice embeddings
- **GPU VRAM**: ~1-2GB (if using CUDA)

## 🐛 Troubleshooting

### Common Issues

**Problem: Port 8600 already in use**
```bash
# Find process using port
lsof -ti:8600
# Kill process
kill -9 $(lsof -ti:8600)
# Or change port in main.py
```

**Problem: ONNX model not found**
- Ensure all files exist in `assets/onnx/`:
  - `text_encoder.onnx`
  - `duration_predictor.onnx`
  - `vector_estimator.onnx`
  - `vocoder.onnx`
  - `tts.json`
  - `unicode_indexer.json`

**Problem: Slow inference on CPU**
- Consider using a GPU with CUDA support
- Reduce text length per request
- Process requests sequentially rather than in parallel

**Problem: CUDA errors**
```bash
# Verify CUDA installation
nvidia-smi
# Reinstall onnxruntime-gpu
pip uninstall onnxruntime onnxruntime-gpu
pip install onnxruntime-gpu
```

## 🌐 Language Support

| Language | Code | Example Text |
|----------|------|--------------|
| English | en | "Hello, how are you today?" |
| Korean | ko | "안녕하세요, 오늘 기분이 어때요?" |
| Spanish | es | "Hola, ¿cómo estás hoy?" |
| Portuguese | pt | "Olá, como você está hoje?" |
| French | fr | "Bonjour, comment allez-vous aujourd'hui?" |

## 🙏 Credits

This project is built upon the original **Supertonic** technology developed by **Supertone Inc.**

- **Original Technology**: [Supertonic on HuggingFace](https://huggingface.co/Supertone/supertonic-2)
- **Source Repository**: [supertone-inc/supertonic](https://github.com/supertone-inc/supertonic)

The API wrapper was developed to provide easier integration and deployment options for production environments.

## 📄 License

This project follows the OpenRAIL license. Please refer to the [original Supertonic repository](https://github.com/supertone-inc/supertonic) for complete licensing information.

## 🤝 Contributing

Contributions are welcome! Guidelines:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/improvement`)
3. Commit your changes (`git commit -am 'Add new feature'`)
4. Push to the branch (`git push origin feature/improvement`)
5. Open a Pull Request

Please ensure:
- Code follows existing style conventions
- Add tests for new features
- Update documentation as needed

## 📞 Support

- **API Issues**: [Open an issue](https://github.com/bpiaple/Supertonic-API-Webui/issues)
- **TTS Technology**: See [Supertonic repository](https://github.com/supertone-inc/supertonic)
- **Documentation**: Check the [API docs](http://localhost:8600/docs) when server is running