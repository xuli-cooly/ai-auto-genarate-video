import sys
import os
sys.path.append(os.getcwd())

from backend.services.visual import JimengService

def test_jimeng_api():
    print("\n--- Testing 即梦 (Jimeng) API ---")
    service = JimengService()
    test_dir = "test_jimeng_output"
    os.makedirs(test_dir, exist_ok=True)
    
    prompt = "A futuristic cyberpunk city with neon lights, cinematic lighting, 8k resolution"
    print(f"Prompt: {prompt}")
    
    try:
        output_path = service.generate_image(prompt, test_dir)
        
        if os.path.exists(output_path) and os.path.getsize(output_path) > 1000:
            print(f"✅ Image Generated Successfully!")
            print(f"Path: {output_path}")
            print(f"Size: {os.path.getsize(output_path)} bytes")
        else:
            print("❌ Image generation failed (file missing or too small)")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_jimeng_api()

