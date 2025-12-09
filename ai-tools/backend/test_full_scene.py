import sys
import os
import time
sys.path.append(os.getcwd())

from backend.services.tts_edge import EdgeTTSService
from backend.services.visual import JimengService
from backend.services.composer import ComposerService
from mutagen.mp3 import MP3

def test_single_scene_workflow():
    print("\n--- Testing Single Scene Full Workflow (Audio + Image + Subtitle -> Video) ---")
    
    # 1. Setup Services
    tts_service = EdgeTTSService()
    visual_service = JimengService()
    composer = ComposerService()
    
    test_dir = "test_scene_output"
    os.makedirs(test_dir, exist_ok=True)
    
    scene_text = "这是一个全流程测试镜头。如果成功，您将看到高清画面、听到清晰语音，并看到底部黄色字幕。"
    scene_prompt = "A futuristic laboratory with glowing blue interfaces, cinematic lighting, highly detailed, 8k"
    
    print(f"Text: {scene_text}")
    print(f"Prompt: {scene_prompt}")
    
    try:
        # 2. Generate Assets
        print("\n[1/3] Generating Audio & Subtitles...")
        audio_path, sub_path = tts_service.generate_audio(scene_text, test_dir)
        print(f"✅ Audio: {audio_path}")
        print(f"✅ Subs: {sub_path}")
        
        # Get duration
        audio_meta = MP3(audio_path)
        duration = audio_meta.info.length
        print(f"⏱️ Duration: {duration:.2f}s")
        
        print("\n[2/3] Generating Image...")
        image_path = visual_service.generate_image(scene_prompt, test_dir)
        print(f"✅ Image: {image_path}")
        
        # 3. Compose Video
        print("\n[3/3] Composing Video Clip...")
        output_video = os.path.join(test_dir, "scene_test.mp4")
        
        # Add buffer to duration
        safe_duration = duration + 0.1
        
        composer.create_clip(
            image_path=image_path,
            audio_path=audio_path,
            subtitle_path=sub_path,
            duration=safe_duration,
            output_path=output_video
        )
        
        if os.path.exists(output_video) and os.path.getsize(output_video) > 1000:
            print(f"\n🎉 SUCCESS! Video generated at: {output_video}")
            print("Please open the file to verify audio, video, and subtitles.")
        else:
            print("\n❌ FAILED: Video file missing or empty")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_single_scene_workflow()

