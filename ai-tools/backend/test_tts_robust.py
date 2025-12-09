import sys
import os
sys.path.append(os.getcwd())

from backend.services.tts_edge import EdgeTTSService
from mutagen.mp3 import MP3

def test_tts_robustness():
    print("\n--- Testing TTS Robustness & Subtitles ---")
    service = EdgeTTSService()
    test_dir = "test_tts_output"
    os.makedirs(test_dir, exist_ok=True)
    
    # Test case 1: Normal text
    text_normal = "这是一个正常的测试句子，用于验证音频和字幕生成是否完美。"
    print(f"\n[Case 1] Normal Text: {text_normal}")
    try:
        audio_path, sub_path = service.generate_audio(text_normal, test_dir)
        print(f"✅ Audio: {audio_path}")
        print(f"✅ Subs: {sub_path}")
        
        # Check audio validity
        try:
            audio = MP3(audio_path)
            print(f"   Duration: {audio.info.length:.2f}s")
        except:
            print("❌ Invalid MP3 file")

        # Check subtitle content
        with open(sub_path, 'r') as f:
            content = f.read()
            print(f"   Subtitle Content Preview: {content.splitlines()[:5]}") # Print first few lines
            if "00:00:" in content:
                print("   ✅ Subtitle timestamps detected")
            else:
                print("   ⚠️ No timestamps found (Fallback might be active)")
                
    except Exception as e:
        print(f"❌ Failed: {e}")

    # Test case 2: Very short text (Prone to missing subtitles from edge-tts)
    text_short = "你好。"
    print(f"\n[Case 2] Short Text: {text_short}")
    try:
        audio_path, sub_path = service.generate_audio(text_short, test_dir)
        print(f"✅ Audio: {audio_path}")
        
        with open(sub_path, 'r') as f:
             print(f"   Subtitle Content: {f.read()}")
             
    except Exception as e:
        print(f"❌ Failed: {e}")

if __name__ == "__main__":
    test_tts_robustness()

