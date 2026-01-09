"""Simple test to debug TTS engine"""
from tts_engine import SupertonicTTS
from pathlib import Path

# Initialize engine
assets_path = Path(__file__).parent.parent / "assets" / "onnx"
print(f"Assets path: {assets_path}")
print(f"Assets exists: {assets_path.exists()}")

tts = SupertonicTTS(str(assets_path))
print("Loading models...")
tts.load_models(execution_provider="CPUExecutionProvider")
print("Models loaded!")

# Try synthesis
print("\nTesting synthesis...")
try:
    audio_data, sample_rate = tts.synthesize(
        text="Hello, this is a test",
        voice="M3",
        lang="en",
        total_steps=5,
        speed=1.0
    )
    print(f"✓ Success! Generated {len(audio_data)} samples at {sample_rate}Hz")
    print(f"  Duration: {len(audio_data)/sample_rate:.2f}s")
except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()
