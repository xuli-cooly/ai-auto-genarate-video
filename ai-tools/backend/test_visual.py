import sys
import os
import time
sys.path.append(os.getcwd())

from backend.services.visual import JimengService

def test_visual_gen():
    print("\n--- Testing Visual Generation (Pollinations) ---")
    service = JimengService()
    test_dir = "test_output"
    os.makedirs(test_dir, exist_ok=True)
    
    prompt = "A futuristic cyberpunk city with neon lights, cinematic lighting, 8k resolution"
    print(f"Prompt: {prompt}")
    
    start_time = time.time()
    try:
        output_path = service.generate_image(prompt, test_dir)
        end_time = time.time()
        
        if os.path.exists(output_path) and os.path.getsize(output_path) > 1000:
            print(f"✅ Image Generated Successfully!")
            print(f"Path: {output_path}")
            print(f"Time taken: {end_time - start_time:.2f}s")
            
            # Simple check if it's likely a real image or the mock fallback
            # (Mock images are usually very small if just plain color, but PIL saves might vary)
            # The best check is visual, but here we confirm the file exists and is substantial.
        else:
            print("❌ Image Generation Failed (File missing or empty)")
            
    except Exception as e:
        print(f"❌ Error during generation: {e}")

if __name__ == "__main__":
    test_visual_gen()

