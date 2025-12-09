import sys
import os
import asyncio
sys.path.append(os.getcwd())

from backend.services.tts_edge import EdgeTTSService

def test_edgetts():
    print("\n--- Testing Edge-TTS ---")
    try:
        service = EdgeTTSService()
        test_dir = "test_output"
        os.makedirs(test_dir, exist_ok=True)
        
        text = "你好，这是一个基于微软Edge语音合成的测试音频。"
        print(f"Generating audio for text: '{text}'")
        print(f"Voice: {service.voice}")
        
        output_path = service.generate_audio(text, test_dir)
        
        if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
            print(f"✅ EdgeTTS Success! Audio generated at: {output_path}")
        else:
            print("❌ EdgeTTS Failed: File not created or empty")
            
    except Exception as e:
        print("❌ EdgeTTS Connection Failed")
        print(e)
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_edgetts()

