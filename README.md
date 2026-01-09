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

A FastAPI-based Text-to-Speech API built on top of Supertonic, providing RESTful endpoints for high-quality multilingual speech synthesis.

## Overview

This project provides a production-ready API wrapper around Supertonic TTS technology, enabling easy integration of text-to-speech capabilities into your applications. It supports 10 distinct voices across 5 languages with real-time streaming capabilities.

### Based On

This implementation is built using the original Supertonic technology:
- **HuggingFace Space**: [https://huggingface.co/Supertone/supertonic-2](https://huggingface.co/Supertone/supertonic-2)
- **GitHub Repository**: [https://github.com/supertone-inc/supertonic](https://github.com/supertone-inc/supertonic)

## Features

### API Capabilities
- **RESTful Endpoints**: Simple HTTP API for speech synthesis
- **Streaming Support**: Real-time audio streaming for low-latency applications
- **Multiple Voices**: 10 pre-configured voices (5 female, 5 male)
- **Multilingual**: Support for English, French, Spanish, Portuguese, and Korean
- **ONNX Runtime**: Optimized inference with CPU and CUDA support
- **Docker Ready**: Containerized deployment with docker-compose
- **CORS Enabled**: Ready for cross-origin requests from web applications

### Voice Options

**Female Voices:**
- **F1 (Sarah)**: Calm voice with slightly low tone; steady and composed
- **F2 (Lily)**: Bright, cheerful voice; lively, playful, and youthful
- **F3 (Jessica)**: Clear, professional announcer-style voice
- **F4 (Emily)**: Smooth, warm, friendly conversational voice
- **F5 (Emma)**: Expressive, dynamic voice with clear articulation

**Male Voices:**
- **M1 (David)**: Deep, authoritative voice; commanding and confident
- **M2 (James)**: Warm, friendly voice; approachable and conversational
- **M3 (Michael)**: Professional, clear voice; articulate and reliable
- **M4 (Robert)**: Calm, soothing voice; gentle and reassuring
- **M5 (William)**: Energetic, enthusiastic voice; lively and engaging

## Project Structure

```
supertonic-2/
├── api/                  # FastAPI application
│   ├── main.py          # API endpoints and server
│   ├── tts_engine.py    # TTS synthesis engine
│   ├── requirements.txt # Python dependencies
│   ├── Dockerfile       # Container configuration
│   └── docker-compose.yml
├── assets/              # ONNX models and configurations
│   ├── onnx/           # Neural network models
│   └── voice_styles/   # Voice embedding profiles
├── web-ui/             # Original web interface (reference)
│   ├── index.html
│   ├── script.js
│   └── styles.css
└── README.md           # This file
```

## Quick Start

### Prerequisites
- Python 3.11+
- 4GB+ RAM recommended
- CUDA-capable GPU (optional, for faster inference)

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/bpiaple/Supertonic-API-Webui.git
cd supertonic-2
```

2. **Install dependencies**
```bash
cd api
pip install -r requirements.txt
```

3. **Run the API**
```bash
uvicorn main:app --host 0.0.0.0 --port 8600
```

The API will be available at `http://localhost:8600`

### Using Docker

```bash
cd api
docker-compose build
docker-compose up -d
```

## API Usage

### Health Check
```bash
curl http://localhost:8600/health
```

### Synthesize Speech
```bash
curl -X POST "http://localhost:8600/api/tts/synthesize" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Hello, this is a test of the Supertonic TTS API.",
    "voice": "M3",
    "language": "en"
  }' \
  --output output.wav
```

### Stream Speech (Chunked)
```bash
curl -X POST "http://localhost:8600/api/tts/stream" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "This text will be streamed in real-time as audio chunks.",
    "voice": "F2",
    "language": "en"
  }' \
  --output stream.wav
```

### List Available Voices
```bash
curl http://localhost:8600/api/tts/voices
```

### List Supported Languages
```bash
curl http://localhost:8600/api/tts/languages
```

## API Reference

### POST `/api/tts/synthesize`
Generate complete audio file from text.

**Request Body:**
```json
{
  "text": "Text to synthesize",
  "voice": "M3",
  "language": "en",
  "speed": 1.0
}
```

**Response:** WAV audio file (audio/wav)

### POST `/api/tts/stream`
Stream audio generation in chunks for lower latency.

**Request Body:** Same as `/synthesize`

**Response:** WAV audio file (audio/wav)

### GET `/api/tts/voices`
Get list of available voices with descriptions.

### GET `/api/tts/languages`
Get list of supported languages.

### GET `/health`
Health check endpoint.

## Configuration

### Environment Variables

Create a `.env` file in the `api/` directory:

```bash
# Server configuration
API_HOST=0.0.0.0
API_PORT=8600
API_WORKERS=1

# ONNX Runtime
EXECUTION_PROVIDER=CPUExecutionProvider  # or CUDAExecutionProvider
LOG_LEVEL=INFO

# Paths
ASSETS_PATH=../assets/onnx
```

### Docker Configuration

The `docker-compose.yml` includes resource limits and can be adjusted:

```yaml
deploy:
  resources:
    limits:
      cpus: '4'
      memory: 4G
```

## Performance

- **CPU**: ~2-5 seconds per sentence (Intel i7/Ryzen 7)
- **GPU**: ~0.5-1 second per sentence (NVIDIA RTX series)
- **Memory**: ~2-3GB RAM for models
- **Storage**: ~2-3GB for ONNX models and voice embeddings

## Development

### Running Tests
```bash
cd api
python test_simple.py
python test_api.py
```

### Local Development
```bash
cd api
uvicorn main:app --reload --port 8600
```

## Troubleshooting

### Common Issues

**Port already in use:**
```bash
# Find and kill process on port 8600
lsof -ti:8600 | xargs kill -9
```

**ONNX Runtime errors:**
- Ensure all `.onnx` files are present in `assets/onnx/`
- Check that unicode_indexer.json and tts.json are available
- Verify CUDA installation if using GPU

**Memory issues:**
- Reduce workers in docker-compose.yml to 1
- Use CPUExecutionProvider instead of CUDA

## Credits

This project is built upon the original Supertonic technology developed by Supertone Inc.

- Original implementation: [https://huggingface.co/Supertone/supertonic-2](https://huggingface.co/Supertone/supertonic-2)
- Source repository: [https://github.com/supertone-inc/supertonic](https://github.com/supertone-inc/supertonic)

The API wrapper and Python port were created to enable easier integration and deployment of Supertonic TTS in production environments.

## License

Please refer to the original Supertonic repository for licensing information: [https://github.com/supertone-inc/supertonic](https://github.com/supertone-inc/supertonic)

## Contributing

Contributions are welcome! Please ensure:
- Code follows existing style conventions
- Tests pass before submitting PR
- Documentation is updated for new features

## Support

For issues related to:
- **API Implementation**: Open an issue in this repository
- **Core TTS Technology**: Refer to the original [Supertonic repository](https://github.com/supertone-inc/supertonic)