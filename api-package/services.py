"""TTS service layer for audio synthesis operations"""

import time
import tempfile
import os
import base64
import json
import asyncio
from typing import Optional
from supertonic import TTS
from supertonic.utils import chunk_text
from models import TTSRequest


# Global TTS instance
tts_engine: Optional[TTS] = None


def initialize_tts_engine():
    """Initialize the TTS engine"""
    global tts_engine
    print("Initializing Supertonic TTS engine...")
    tts_engine = TTS(auto_download=True)
    print("✓ TTS engine initialized successfully")


def get_tts_engine() -> Optional[TTS]:
    """Get the global TTS engine instance"""
    return tts_engine


def synthesize_audio(request: TTSRequest) -> tuple[bytes, float, float, float]:
    """
    Synthesize audio from text request
    
    Returns:
        tuple: (wav_bytes, processing_time, audio_duration, rtf)
    """
    if not tts_engine:
        raise RuntimeError("TTS engine not initialized")
    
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
    
    return wav_bytes, processing_time, audio_duration, rtf


async def generate_audio_chunks(request: TTSRequest):
    """
    Generate audio chunks for streaming synthesis
    
    Yields:
        str: Server-Sent Events formatted data
    """
    if not tts_engine:
        raise RuntimeError("TTS engine not initialized")
    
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
