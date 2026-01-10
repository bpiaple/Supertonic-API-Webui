import requests
import json
import base64

def stream_tts(text, voice="F3"):
    url = "http://localhost:8600/tts/synthesize-stream"
    data = {"text": text, "voice": voice}
    
    response = requests.post(url, json=data, stream=True)
    
    audio_chunks = []
    for line in response.iter_lines():
        if line:
            line = line.decode('utf-8')
            if line.startswith('data: '):
                json_data = json.loads(line[6:])  # Remove 'data: ' prefix
                
                if 'audio_data' in json_data:
                    # Decode base64 audio
                    audio_bytes = base64.b64decode(json_data['audio_data'])
                    audio_chunks.append(audio_bytes)
                    
                    print(f"Chunk {json_data['chunk_index'] + 1}/{json_data['total_chunks']}")
                    print(f"Duration: {json_data['duration']:.2f}s")
                    print(f"RTF: {json_data['rtf']:.3f}")
                    
                    if json_data['is_final']:
                        print("Stream complete!")
    
    # Combine all chunks (though for WAV, you'd need to properly merge them)
    return b''.join(audio_chunks)

# Usage
audio = stream_tts("Hello, this is a streaming test.")
with open('streamed_audio.wav', 'wb') as f:
    f.write(audio)