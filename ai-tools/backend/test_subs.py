import sys
import os
import asyncio
sys.path.append(os.getcwd())

from backend.services.tts_edge import EdgeTTSService
from backend.services.composer import ComposerService

def test_audio_subtitle_burn():
    print("\n--- Testing Audio & Subtitle Generation + Burn-in ---")
    tts_service = EdgeTTSService()
    composer = ComposerService()
    
    test_dir = "test_output"
    os.makedirs(test_dir, exist_ok=True)
    
    text = "欢迎来到AI视频生成的奇妙世界。这是一段测试字幕，应该清晰可见。"
    print(f"Text: {text}")
    
    try:
        # 1. Generate Audio & Subtitles
        print("[Step 1] Generating Audio & VTT...")
        audio_path, sub_path = tts_service.generate_audio(text, test_dir)
        
        if os.path.exists(audio_path) and os.path.getsize(audio_path) > 0:
            print(f"✅ Audio generated: {audio_path}")
        else:
            print("❌ Audio generation failed")
            return

        if os.path.exists(sub_path) and os.path.getsize(sub_path) > 0:
            print(f"✅ Subtitles generated: {sub_path}")
            # Print VTT content for verification
            with open(sub_path, 'r') as f:
                print(f"--- VTT Content ---\n{f.read()}--- End VTT ---")
        else:
            print("❌ Subtitle generation failed")
            return

        # 2. Burn-in to Video (Create a test clip)
        print("[Step 2] Burning subtitles into video...")
        
        # Use an existing image or create a dummy one
        image_path = os.path.join(test_dir, "test_bg.jpg")
        if not os.path.exists(image_path):
             # Download a placeholder if needed, or create simple color block
             from PIL import Image
             img = Image.new('RGB', (1920, 1080), color = (50, 50, 50))
             img.save(image_path)
        
        output_video = os.path.join(test_dir, "subtitle_test.mp4")
        
        # Assume 5 seconds duration
        composer.create_clip(image_path, audio_path, sub_path, 5.0, output_video)
        
        if os.path.exists(output_video) and os.path.getsize(output_video) > 1000:
             print(f"✅ Video created with subtitles: {output_video}")
             print("Please open this video to verify subtitle appearance.")
        else:
             print("❌ Video creation failed")

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_audio_subtitle_burn()

