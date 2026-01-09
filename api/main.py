"""
FastAPI application for Supertonic TTS
"""
from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, Literal, cast
import numpy as np
import time
from pathlib import Path

from tts_engine import SupertonicTTS, write_wav_file, chunk_text


app = FastAPI(
    title="Supertonic TTS API",
    description="Lightning-fast, on-device multilingual text-to-speech API",
    version="2.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize TTS engine
tts_engine: Optional[SupertonicTTS] = None

# Available voices and languages
AVAILABLE_VOICES = {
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

AVAILABLE_LANGUAGES = {
    "en": "English",
    "ko": "Korean",
    "es": "Spanish",
    "pt": "Portuguese",
    "fr": "French"
}

VoiceType = Literal["M1", "M2", "M3", "M4", "M5", "F1", "F2", "F3", "F4", "F5"]
LanguageType = Literal["en", "ko", "es", "pt", "fr"]


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=10, max_length=5000, description="Text to synthesize")
    voice: VoiceType = Field(
        default="M3",
        description="Voice ID"
    )
    language: LanguageType = Field(
        default="en",
        description="Language code"
    )
    quality: int = Field(
        default=5,
        ge=2,
        le=16,
        description="Quality level (number of denoising steps)"
    )
    speed: float = Field(
        default=1.0,
        ge=0.8,
        le=1.3,
        description="Speech speed multiplier"
    )
    format: Literal["wav", "chunked"] = Field(
        default="wav",
        description="Output format (wav for single file, chunked for streaming)"
    )


class TTSResponse(BaseModel):
    success: bool
    message: str
    processing_time: float
    audio_duration: float
    chars_per_second: float
    rtf: float  # Real-time factor


@app.on_event("startup")
async def startup_event():
    """Initialize TTS engine on startup"""
    global tts_engine
    
    print("Initializing Supertonic TTS engine...")
    
    # Determine assets path
    api_dir = Path(__file__).parent
    assets_path = api_dir.parent / "assets" / "onnx"
    
    if not assets_path.exists():
        raise RuntimeError(f"Assets not found at {assets_path}")
    
    tts_engine = SupertonicTTS(str(assets_path))
    
    # Try GPU first, fallback to CPU
    try:
        print("Attempting to use CUDA...")
        tts_engine.load_models(execution_provider="CUDAExecutionProvider")
        print("✓ Models loaded with CUDA acceleration")
    except Exception as e:
        print(f"CUDA not available: {e}")
        print("Falling back to CPU...")
        tts_engine.load_models(execution_provider="CPUExecutionProvider")
        print("✓ Models loaded with CPU")
    
    print("API ready!")


@app.get("/")
async def root():
    """API information"""
    return {
        "name": "Supertonic TTS API",
        "version": "2.0.0",
        "status": "ready" if tts_engine else "initializing",
        "endpoints": {
            "synthesize": "/api/tts/synthesize",
            "stream": "/api/tts/stream",
            "voices": "/api/voices",
            "languages": "/api/languages"
        }
    }


@app.get("/api/voices")
async def get_voices():
    """Get available voices"""
    return {
        "voices": AVAILABLE_VOICES
    }


@app.get("/api/languages")
async def get_languages():
    """Get available languages"""
    return {
        "languages": AVAILABLE_LANGUAGES
    }


@app.post("/api/tts/synthesize")
async def synthesize_speech(request: TTSRequest):
    """
    Synthesize speech from text
    
    Returns WAV audio file or metadata for chunked streaming
    """
    if not tts_engine:
        raise HTTPException(status_code=503, detail="TTS engine not initialized")
    
    start_time = time.time()
    
    try:
        if request.format == "chunked":
            # Return metadata for streaming endpoint
            chunks = chunk_text(request.text, lang=request.language)
            return JSONResponse({
                "success": True,
                "message": "Use /api/tts/stream endpoint for chunked synthesis",
                "num_chunks": len(chunks),
                "chunks": chunks[:3] + ["..."] if len(chunks) > 3 else chunks
            })
        
        # Single synthesis
        audio_data, sample_rate = tts_engine.synthesize(
            text=request.text,
            voice=request.voice,
            lang=request.language,
            total_steps=request.quality,
            speed=request.speed
        )
        
        processing_time = time.time() - start_time
        audio_duration = len(audio_data) / sample_rate
        
        # Convert to WAV
        wav_bytes = write_wav_file(audio_data, sample_rate)
        
        # Calculate metrics
        chars_per_second = len(request.text) / processing_time
        rtf = processing_time / audio_duration  # Real-time factor
        
        # Return audio file with metadata in headers
        return Response(
            content=wav_bytes,
            media_type="audio/wav",
            headers={
                "X-Processing-Time": str(processing_time),
                "X-Audio-Duration": str(audio_duration),
                "X-Chars-Per-Second": str(chars_per_second),
                "X-RTF": str(rtf),
                "Content-Disposition": 'attachment; filename="speech.wav"'
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/tts/stream")
async def stream_speech(request: TTSRequest):
    """
    Stream speech synthesis with chunking
    
    Generates audio in chunks and combines them into a single valid WAV file
    """
    if not tts_engine:
        raise HTTPException(status_code=503, detail="TTS engine not initialized")
    
    start_time = time.time()
    
    try:
        text_chunks = chunk_text(request.text, lang=request.language)
        
        # Generate all audio chunks
        audio_segments = []
        sample_rate = None
        
        for i, text_chunk in enumerate(text_chunks):
            try:
                audio_data, sr = tts_engine.synthesize(
                    text=text_chunk,
                    voice=request.voice,
                    lang=request.language,
                    total_steps=request.quality,
                    speed=request.speed
                )
                
                if sample_rate is None:
                    sample_rate = sr
                
                audio_segments.append(audio_data)
                
                # Add silence between chunks (300ms)
                if i < len(text_chunks) - 1:
                    silence_samples = int(0.3 * sample_rate)
                    silence = np.zeros(silence_samples, dtype=np.float32)
                    audio_segments.append(silence)
                
            except Exception as e:
                print(f"Error generating chunk {i}: {e}")
                continue
        
        # Combine all audio segments
        if not audio_segments:
            raise HTTPException(status_code=500, detail="Failed to generate any audio")
        
        combined_audio = np.concatenate(audio_segments)
        
        # Convert to WAV
        assert sample_rate is not None
        wav_bytes = write_wav_file(combined_audio, sample_rate)
        
        processing_time = time.time() - start_time
        audio_duration = len(combined_audio) / sample_rate
        
        # Calculate metrics
        chars_per_second = len(request.text) / processing_time
        rtf = processing_time / audio_duration
        
        return Response(
            content=wav_bytes,
            media_type="audio/wav",
            headers={
                "X-Processing-Time": str(processing_time),
                "X-Audio-Duration": str(audio_duration),
                "X-Chars-Per-Second": str(chars_per_second),
                "X-RTF": str(rtf),
                "X-Num-Chunks": str(len(text_chunks)),
                "Content-Disposition": 'attachment; filename="speech_stream.wav"',
                "Cache-Control": "no-cache"
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/tts/synthesize")
async def synthesize_speech_get(
    text: str = Query(..., min_length=10, max_length=5000),
    voice: str = Query("M3", regex="^(M[1-5]|F[1-5])$"),
    language: str = Query("en", regex="^(en|ko|es|pt|fr)$"),
    quality: int = Query(5, ge=2, le=16),
    speed: float = Query(1.0, ge=0.8, le=1.3)
):
    """
    Synthesize speech from text (GET endpoint for simple usage)
    """
    request = TTSRequest(
        text=text,
        voice=cast(VoiceType, voice),
        language=cast(LanguageType, language),
        quality=quality,
        speed=speed
    )
    return await synthesize_speech(request)


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "engine_ready": tts_engine is not None
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8600)
