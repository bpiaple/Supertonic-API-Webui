"""API route handlers"""

from fastapi import HTTPException, Response, APIRouter
from fastapi.responses import StreamingResponse
from models import TTSRequest, HealthResponse
from services import get_tts_engine, synthesize_audio, generate_audio_chunks
from config import API_TITLE, API_VERSION


# Create router
router = APIRouter()


@router.get("/", tags=["General"])
async def root():
    """Root endpoint"""
    return {"message": API_TITLE, "version": API_VERSION, "docs": "/docs"}


@router.get("/health", response_model=HealthResponse, tags=["General"])
async def health_check():
    """Health check endpoint"""
    tts_engine = get_tts_engine()
    return {
        "status": "healthy" if tts_engine else "unhealthy",
        "model_loaded": tts_engine is not None,
        "available_voices": len(tts_engine.voice_style_names) if tts_engine else 0,
    }


@router.get("/voices", response_model=list[str], tags=["TTS"])
async def get_voices():
    """Get list of available voices"""
    tts_engine = get_tts_engine()
    if not tts_engine:
        raise HTTPException(status_code=503, detail="TTS engine not initialized")
    return tts_engine.voice_style_names


@router.post("/tts/synthesize", tags=["TTS"])
async def synthesize_speech(request: TTSRequest):
    """
    Synthesize speech from text

    Returns audio file in WAV format with metadata in headers:
    - X-Processing-Time: Time taken to generate audio (seconds)
    - X-Audio-Duration: Duration of generated audio (seconds)
    - X-RTF: Real-time factor (processing_time / audio_duration)
    """
    try:
        wav_bytes, processing_time, audio_duration, rtf = synthesize_audio(request)
        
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
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Synthesis failed: {str(e)}")


@router.post("/tts/synthesize-stream", tags=["TTS"])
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
    try:
        return StreamingResponse(
            generate_audio_chunks(request),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",  # Disable buffering in nginx
            },
        )
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))


@router.post("/tts/synthesize-batch", tags=["TTS"])
async def synthesize_batch(texts: list[str], voice: str = "F3"):
    """
    Synthesize multiple texts with the same voice (not implemented yet)
    """
    raise HTTPException(status_code=501, detail="Batch synthesis not yet implemented")
