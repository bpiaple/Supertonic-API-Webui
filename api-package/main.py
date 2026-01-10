from fastapi import FastAPI, HTTPException, Response
from fastapi.concurrency import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_redoc_html
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import Optional
import time
import tempfile
import os
import json
import asyncio
import base64
from supertonic import TTS
from supertonic.utils import chunk_text


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager to initialize TTS engine"""
    global tts_engine
    try:
        print("Initializing Supertonic TTS engine...")
        tts_engine = TTS(auto_download=True)
        print("✓ TTS engine initialized successfully")
    except Exception as e:
        print(f"✗ Failed to initialize TTS engine: {e}")
        raise
    yield
    # Cleanup if needed
    print("Shutting down Supertonic TTS API...")


# Initialize FastAPI app
app = FastAPI(
    title="Supertonic TTS API",
    description="Lightning-fast, on-device multilingual text-to-speech API",
    version="2.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url=None,  # Disable default ReDoc to use custom one
    openapi_url="/openapi.json",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
    max_age=3600,
)

# Global TTS instance
tts_engine: Optional[TTS] = None

# Available voice names
VoiceType = str


# Request models
class TTSRequest(BaseModel):
    text: str = Field(..., description="Text to synthesize", min_length=1)
    voice: VoiceType = Field(default="F3", description="Voice to use for synthesis")
    speed: float = Field(
        default=1.05,
        ge=0.5,
        le=2.0,
        description="Speech speed multiplier (default: 1.05)",
    )
    total_steps: int = Field(
        default=5,
        ge=2,
        le=16,
        description="Number of synthesis steps (default: 5, higher=better quality but slower)",
    )
    max_chunk_length: int = Field(
        default=300,
        ge=100,
        le=1000,
        description="Max characters per chunk (default: 300)",
    )
    silence_duration: float = Field(
        default=0.3,
        ge=0.0,
        le=2.0,
        description="Silence between chunks in seconds (default: 0.3)",
    )
    verbose: bool = Field(
        default=False, description="Print detailed progress information"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "text": "The train delay was announced at 4:45 PM on Wed, Apr 3, 2024.",
                    "voice": "F3",
                    "speed": 1.05,
                    "total_steps": 5,
                    "max_chunk_length": 300,
                    "silence_duration": 0.3,
                    "verbose": False,
                }
            ]
        }
    }


# Response models
class VoiceInfo(BaseModel):
    name: str
    gender: str
    description: str


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    available_voices: int


@app.get("/", tags=["General"])
async def root():
    """Root endpoint"""
    return {"message": "Supertonic TTS API", "version": "2.0.0", "docs": "/docs"}


@app.get("/redoc", include_in_schema=False)
async def redoc_html():
    """Custom ReDoc documentation with stable CDN version"""
    return get_redoc_html(
        openapi_url=app.openapi_url or "/openapi.json",
        title=f"{app.title} - ReDoc",
        redoc_js_url="https://cdn.jsdelivr.net/npm/redoc@latest/bundles/redoc.standalone.js",
    )


@app.get("/health", response_model=HealthResponse, tags=["General"])
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy" if tts_engine else "unhealthy",
        "model_loaded": tts_engine is not None,
        "available_voices": len(tts_engine.voice_style_names) if tts_engine else 0,
    }


@app.get("/voices", response_model=list[str], tags=["TTS"])
async def get_voices():
    """Get list of available voices"""
    if not tts_engine:
        raise HTTPException(status_code=503, detail="TTS engine not initialized")
    return tts_engine.voice_style_names


@app.post("/tts/synthesize", tags=["TTS"])
async def synthesize_speech(request: TTSRequest):
    """
    Synthesize speech from text

    Returns audio file in WAV format with metadata in headers:
    - X-Processing-Time: Time taken to generate audio (seconds)
    - X-Audio-Duration: Duration of generated audio (seconds)
    - X-RTF: Real-time factor (processing_time / audio_duration)
    """
    if not tts_engine:
        raise HTTPException(status_code=503, detail="TTS engine not initialized")

    try:
        start_time = time.time()

        # Get voice style
        voice_style = tts_engine.get_voice_style(voice_name=request.voice)

        # Synthesize speech with all parameters
        wav, duration = tts_engine.synthesize(
            text=request.text,
            voice_style=voice_style,
            total_steps=request.total_steps,
            speed=request.speed,
            max_chunk_length=request.max_chunk_length,
            silence_duration=request.silence_duration,
            verbose=request.verbose,
        )

        processing_time = time.time() - start_time
        audio_duration = (
            float(duration[0]) if hasattr(duration, "__getitem__") else float(duration)
        )
        rtf = processing_time / audio_duration if audio_duration > 0 else 0

        # Save to temporary file and read back
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
            temp_path = temp_file.name

        try:
            tts_engine.save_audio(wav, temp_path)
            with open(temp_path, "rb") as f:
                wav_bytes = f.read()
        finally:
            # Clean up temp file
            if os.path.exists(temp_path):
                os.unlink(temp_path)

        # Return audio with metadata headers
        return Response(
            content=wav_bytes,
            media_type="audio/wav",
            headers={
                "Content-Disposition": f'attachment; filename="speech_{request.voice}.wav"',
                "X-Processing-Time": f"{processing_time:.3f}",
                "X-Audio-Duration": f"{audio_duration:.3f}",
                "X-RTF": f"{rtf:.3f}",
                "X-Voice": request.voice,
            },
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Synthesis failed: {str(e)}")


@app.post("/tts/synthesize-stream", tags=["TTS"])
async def synthesize_speech_stream(request: TTSRequest):
    """
    Synthesize speech from text with progressive streaming

    Streams audio chunks as they are generated using Server-Sent Events (SSE).
    Each event contains:
    - chunk_index: Index of the current chunk
    - total_chunks: Total number of chunks
    - audio_data: Base64-encoded WAV audio data
    - duration: Duration of this chunk in seconds
    - processing_time: Time taken to generate this chunk
    - is_final: Boolean indicating if this is the last chunk

    The client can start playing the first chunk immediately while subsequent chunks
    are still being generated.
    """

    async def generate_chunks():
        if not tts_engine:
            raise HTTPException(status_code=503, detail="TTS engine not initialized")

        try:
            start_time = time.time()

            # Get voice style
            voice_style = tts_engine.get_voice_style(voice_name=request.voice)

            # Split text into chunks using supertonic's text_chunk function
            chunks = chunk_text(request.text, max_len=request.max_chunk_length)
            total_chunks = len(chunks)

            for i, text_chunk in enumerate(chunks):
                chunk_start_time = time.time()

                # Generate audio for this chunk
                wav, duration = tts_engine.synthesize(
                    text=text_chunk,
                    voice_style=voice_style,
                    total_steps=request.total_steps,
                    speed=request.speed,
                    max_chunk_length=request.max_chunk_length,
                    silence_duration=0,  # No silence in individual chunks
                    verbose=request.verbose,
                )

                chunk_processing_time = time.time() - chunk_start_time
                audio_duration = (
                    float(duration[0])
                    if hasattr(duration, "__getitem__")
                    else float(duration)
                )

                # Save chunk to temporary file
                with tempfile.NamedTemporaryFile(
                    suffix=".wav", delete=False
                ) as temp_file:
                    temp_path = temp_file.name

                try:
                    tts_engine.save_audio(wav, temp_path)
                    with open(temp_path, "rb") as f:
                        wav_bytes = f.read()
                finally:
                    if os.path.exists(temp_path):
                        os.unlink(temp_path)

                # Encode audio as base64 for JSON transport
                audio_base64 = base64.b64encode(wav_bytes).decode("utf-8")

                # Create event data
                event_data = {
                    "chunk_index": i,
                    "total_chunks": total_chunks,
                    "audio_data": audio_base64,
                    "duration": audio_duration,
                    "processing_time": chunk_processing_time,
                    "rtf": (
                        chunk_processing_time / audio_duration
                        if audio_duration > 0
                        else 0
                    ),
                    "is_final": i == total_chunks - 1,
                    "total_elapsed_time": time.time() - start_time,
                }

                # Yield as Server-Sent Event
                yield f"data: {json.dumps(event_data)}\n\n"

                # Small delay to prevent overwhelming the client
                await asyncio.sleep(0.01)

        except Exception as e:
            error_data = {"error": str(e), "is_final": True}
            yield f"data: {json.dumps(error_data)}\n\n"

    return StreamingResponse(
        generate_chunks(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # Disable buffering in nginx
        },
    )


@app.post("/tts/synthesize-batch", tags=["TTS"])
async def synthesize_batch(texts: list[str], voice: VoiceType = "F3"):
    """
    Synthesize multiple texts with the same voice (not implemented yet)
    """
    raise HTTPException(status_code=501, detail="Batch synthesis not yet implemented")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8600)
