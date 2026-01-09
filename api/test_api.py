"""
Test script for Supertonic TTS API
"""
import requests
import time
from pathlib import Path


API_BASE_URL = "http://localhost:8600"


def test_health():
    """Test health check endpoint"""
    print("\n=== Testing Health Check ===")
    response = requests.get(f"{API_BASE_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    assert response.status_code == 200


def test_voices():
    """Test voices endpoint"""
    print("\n=== Testing Voices Endpoint ===")
    response = requests.get(f"{API_BASE_URL}/api/voices")
    print(f"Status: {response.status_code}")
    data = response.json()
    print(f"Available voices: {len(data['voices'])}")
    for voice_id, description in list(data['voices'].items())[:3]:
        print(f"  - {voice_id}: {description}")
    assert response.status_code == 200


def test_languages():
    """Test languages endpoint"""
    print("\n=== Testing Languages Endpoint ===")
    response = requests.get(f"{API_BASE_URL}/api/languages")
    print(f"Status: {response.status_code}")
    data = response.json()
    print(f"Available languages: {data['languages']}")
    assert response.status_code == 200


def test_synthesize_post():
    """Test POST synthesis endpoint"""
    print("\n=== Testing POST Synthesis ===")
    
    start_time = time.time()
    
    response = requests.post(
        f"{API_BASE_URL}/api/tts/synthesize",
        json={
            "text": "Hello, this is a test of the Supertonic text to speech API. It works great!",
            "voice": "M3",
            "language": "en",
            "quality": 5,
            "speed": 1.0
        }
    )
    
    elapsed_time = time.time() - start_time
    
    print(f"Status: {response.status_code}")
    print(f"Request time: {elapsed_time:.3f}s")
    
    if response.status_code == 200:
        # Save audio file
        output_path = Path("test_output.wav")
        with open(output_path, "wb") as f:
            f.write(response.content)
        print(f"Audio saved to: {output_path}")
        print(f"Audio size: {len(response.content)} bytes")
        
        # Print metrics from headers
        print("\nMetrics:")
        print(f"  Processing time: {response.headers.get('X-Processing-Time', 'N/A')}s")
        print(f"  Audio duration: {response.headers.get('X-Audio-Duration', 'N/A')}s")
        print(f"  Chars/second: {response.headers.get('X-Chars-Per-Second', 'N/A')}")
        print(f"  RTF: {response.headers.get('X-RTF', 'N/A')}")
    else:
        print(f"Error: {response.text}")
    
    assert response.status_code == 200


def test_synthesize_get():
    """Test GET synthesis endpoint"""
    print("\n=== Testing GET Synthesis ===")
    
    response = requests.get(
        f"{API_BASE_URL}/api/tts/synthesize",
        params={
            "text": "This is a quick GET request test.",
            "voice": "F2",
            "language": "en",
            "quality": 5,
            "speed": 1.0
        }
    )
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        output_path = Path("test_output_get.wav")
        with open(output_path, "wb") as f:
            f.write(response.content)
        print(f"Audio saved to: {output_path}")
        print(f"Audio size: {len(response.content)} bytes")
    else:
        print(f"Error: {response.text}")
    
    assert response.status_code == 200


def test_different_voices():
    """Test different voices"""
    print("\n=== Testing Different Voices ===")
    
    voices_to_test = ["M1", "M5", "F1", "F5"]
    text = "Testing different voice styles."
    
    for voice in voices_to_test:
        print(f"\nTesting voice: {voice}")
        response = requests.post(
            f"{API_BASE_URL}/api/tts/synthesize",
            json={
                "text": text,
                "voice": voice,
                "language": "en",
                "quality": 5,
                "speed": 1.0
            }
        )
        
        if response.status_code == 200:
            output_path = Path(f"test_voice_{voice}.wav")
            with open(output_path, "wb") as f:
                f.write(response.content)
            print(f"  ✓ Success - saved to {output_path}")
        else:
            print(f"  ✗ Failed: {response.text}")


def test_different_languages():
    """Test different languages"""
    print("\n=== Testing Different Languages ===")
    
    tests = [
        ("en", "Hello, how are you today?"),
        ("es", "Hola, ¿cómo estás hoy?"),
        ("fr", "Bonjour, comment allez-vous aujourd'hui?"),
        ("pt", "Olá, como você está hoje?"),
    ]
    
    for lang, text in tests:
        print(f"\nTesting language: {lang}")
        response = requests.post(
            f"{API_BASE_URL}/api/tts/synthesize",
            json={
                "text": text,
                "voice": "M3",
                "language": lang,
                "quality": 5,
                "speed": 1.0
            }
        )
        
        if response.status_code == 200:
            output_path = Path(f"test_lang_{lang}.wav")
            with open(output_path, "wb") as f:
                f.write(response.content)
            print(f"  ✓ Success - saved to {output_path}")
        else:
            print(f"  ✗ Failed: {response.text}")


def test_stream():
    """Test streaming endpoint"""
    print("\n=== Testing Streaming Synthesis ===")
    
    long_text = """
    This is a longer text that will be automatically chunked by the API.
    The streaming endpoint breaks the text into smaller pieces and generates
    audio for each piece sequentially. This allows for better responsiveness
    when dealing with very long texts. The chunks are separated by short
    periods of silence for natural pacing.
    """
    
    start_time = time.time()
    
    response = requests.post(
        f"{API_BASE_URL}/api/tts/stream",
        json={
            "text": long_text.strip(),
            "voice": "M3",
            "language": "en",
            "quality": 5,
            "speed": 1.0
        },
        stream=True
    )
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        output_path = Path("test_stream.wav")
        with open(output_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        elapsed_time = time.time() - start_time
        print(f"Stream completed in {elapsed_time:.3f}s")
        print(f"Audio saved to: {output_path}")
    else:
        print(f"Error: {response.text}")


def test_error_handling():
    """Test error handling"""
    print("\n=== Testing Error Handling ===")
    
    # Test with too short text
    print("\nTesting with short text...")
    response = requests.post(
        f"{API_BASE_URL}/api/tts/synthesize",
        json={
            "text": "Hi",  # Too short
            "voice": "M3",
            "language": "en"
        }
    )
    print(f"Status: {response.status_code} (expected 422)")
    print(f"Response: {response.json()}")
    
    # Test with invalid voice
    print("\nTesting with invalid voice...")
    response = requests.post(
        f"{API_BASE_URL}/api/tts/synthesize",
        json={
            "text": "This should fail with invalid voice.",
            "voice": "X99",
            "language": "en"
        }
    )
    print(f"Status: {response.status_code} (expected 422)")
    print(f"Response: {response.json()}")


def main():
    """Run all tests"""
    print("=" * 60)
    print("Supertonic TTS API Test Suite")
    print("=" * 60)
    
    try:
        test_health()
        test_voices()
        test_languages()
        test_synthesize_post()
        test_synthesize_get()
        test_different_voices()
        test_different_languages()
        test_stream()
        test_error_handling()
        
        print("\n" + "=" * 60)
        print("✓ All tests completed!")
        print("=" * 60)
        
    except AssertionError as e:
        print(f"\n✗ Test failed: {e}")
    except requests.exceptions.ConnectionError:
        print("\n✗ Cannot connect to API. Make sure the server is running at http://localhost:8000")
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")


if __name__ == "__main__":
    main()
