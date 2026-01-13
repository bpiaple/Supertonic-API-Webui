"""Supertonic TTS MCP Server - Model Context Protocol implementation"""

from fastmcp import FastMCP
from services import (
    get_tts_engine,
    synthesize_audio,
    initialize_tts_engine,
)
from models import TTSRequest
import base64
import re


# Initialize TTS engine at startup
try:
    initialize_tts_engine()
    print("✓ TTS engine initialized for MCP server")
except Exception as e:
    print(f"✗ Failed to initialize TTS engine: {e}")


# Create MCP server from FastAPI app
mcp = FastMCP(
    name="Supertonic TTS MCP Server",
)


# ===== TOOLS =====


@mcp.tool
def get_voices() -> list[str]:
    """Get list of available voice styles from the TTS engine

    Returns:
        list[str]: List of available voice names (e.g., ['F1', 'F2', 'M1', 'M2', ...])
    """
    tts_engine = get_tts_engine()
    if not tts_engine:
        raise RuntimeError("TTS engine not initialized")
    return tts_engine.voice_style_names


@mcp.tool
def synthesize_text_to_speech(
    text: str,
    voice: str = "F3",
    speed: float = 1.05,
    total_steps: int = 5,
    max_chunk_length: int = 300,
    silence_duration: float = 0.3,
) -> dict:
    """Synthesize text to speech and return audio as base64

    Args:
        text: Text to synthesize (required)
        voice: Voice to use (default: F3). Use get_voices() to see available voices
        speed: Speech speed multiplier between 0.5 and 2.0 (default: 1.05)
        total_steps: Synthesis quality steps between 2 and 16 (default: 5, higher=better)
        max_chunk_length: Max characters per chunk, 100-1000 (default: 300)
        silence_duration: Silence between chunks in seconds, 0.0-2.0 (default: 0.3)

    Returns:
        dict: {
            "audio_base64": base64-encoded WAV audio,
            "processing_time": seconds,
            "audio_duration": seconds,
            "rtf": real-time factor,
            "voice": voice used
        }
    """
    request = TTSRequest(
        text=text,
        voice=voice,
        speed=speed,
        total_steps=total_steps,
        max_chunk_length=max_chunk_length,
        silence_duration=silence_duration,
        verbose=False,
    )

    wav_bytes, processing_time, audio_duration, rtf = synthesize_audio(request)
    audio_base64 = base64.b64encode(wav_bytes).decode("utf-8")

    return {
        "audio_base64": audio_base64,
        "processing_time": round(processing_time, 3),
        "audio_duration": round(audio_duration, 3),
        "rtf": round(rtf, 3),
        "voice": voice,
    }


@mcp.tool
def transform_base64_to_wav(audio_base64: str, output_path: str) -> str:
    """Decode base64 audio and save as WAV file

    Args:
        audio_base64: Base64-encoded WAV audio string
        output_path: Path to save the decoded WAV file

    Returns:
        str: Path to the saved WAV file
    """
    # Clean the base64 string
    audio_base64 = audio_base64.strip()
    audio_base64 = re.sub(r'\s+', '', audio_base64)

    missing_padding = len(audio_base64) % 4
    if missing_padding:
        audio_base64 += '=' * (4 - missing_padding)

    # Now decode
    wav_bytes = base64.b64decode(audio_base64)
    with open(output_path, "wb") as f:
        f.write(wav_bytes)
    return output_path


@mcp.tool
def get_tts_status() -> dict:
    """Get the current status of the TTS engine

    Returns:
        dict: {
            "initialized": bool,
            "available_voices": int,
            "voice_names": list[str]
        }
    """
    tts_engine = get_tts_engine()
    if not tts_engine:
        return {
            "initialized": False,
            "available_voices": 0,
            "voice_names": [],
        }

    return {
        "initialized": True,
        "available_voices": len(tts_engine.voice_style_names),
        "voice_names": tts_engine.voice_style_names,
    }


# ===== RESOURCES =====


@mcp.resource("config://tts-info")
def get_tts_info() -> dict:
    """Get TTS engine configuration and capabilities"""
    return {
        "engine": "Supertonic",
        "version": "1.0",
        "description": "High-quality neural TTS engine with multiple voice styles",
        "features": [
            "Multiple voice styles (male and female)",
            "Adjustable speech speed",
            "Quality control via total_steps",
            "Text chunking for long texts",
            "Real-time factor (RTF) metrics",
        ],
        "default_settings": {
            "voice": "F3",
            "speed": 1.05,
            "total_steps": 5,
            "max_chunk_length": 300,
            "silence_duration": 0.3,
        },
    }


@mcp.resource("voice://{voice_name}")
def get_voice_info(voice_name: str) -> dict:
    """Get detailed information about a specific voice

    Args:
        voice_name: Name of the voice (e.g., 'F3', 'M1')

    Returns:
        dict: Voice information including gender and characteristics
    """
    tts_engine = get_tts_engine()
    if not tts_engine:
        raise RuntimeError("TTS engine not initialized")

    if voice_name not in tts_engine.voice_style_names:
        raise ValueError(
            f"Voice '{voice_name}' not found. Available voices: {tts_engine.voice_style_names}"
        )

    # Determine gender from voice name
    gender = "female" if voice_name.startswith("F") else "male"

    return {
        "name": voice_name,
        "gender": gender,
        "available": True,
        "description": f"Voice style {voice_name} - {gender} voice",
    }


@mcp.resource("example://tts-usage")
def get_usage_examples() -> dict:
    """Get usage examples for the TTS system"""
    return {
        "examples": [
            {
                "description": "Basic synthesis with default settings",
                "code": "synthesize_text_to_speech(text='Hello, world!')",
            },
            {
                "description": "Female voice with faster speech",
                "code": "synthesize_text_to_speech(text='Quick message', voice='F3', speed=1.3)",
            },
            {
                "description": "Male voice with higher quality",
                "code": "synthesize_text_to_speech(text='High quality output', voice='M1', total_steps=10)",
            },
            {
                "description": "Long text with custom chunking",
                "code": "synthesize_text_to_speech(text='Very long text...', max_chunk_length=500, silence_duration=0.5)",
            },
        ],
        "tips": [
            "Use higher total_steps (8-16) for better quality but slower synthesis",
            "Adjust speed between 0.8-1.3 for most natural results",
            "For long texts, increase max_chunk_length to reduce pauses",
            "Check available voices with get_voices() before synthesis",
        ],
    }


if __name__ == "__main__":
    mcp.run()
