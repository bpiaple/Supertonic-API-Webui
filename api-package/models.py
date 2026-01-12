"""Pydantic models for request/response schemas"""

from pydantic import BaseModel, Field


# Request models
class TTSRequest(BaseModel):
    text: str = Field(..., description="Text to synthesize", min_length=1)
    voice: str = Field(default="F3", description="Voice to use for synthesis")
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
