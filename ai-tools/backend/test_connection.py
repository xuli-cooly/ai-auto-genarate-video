import sys
import os
# Add root to path so we can import backend
sys.path.append(os.getcwd())

from backend.config import settings
from backend.services.llm import DeepSeekService
from backend.services.tts import MinimaxService
from backend.services.visual import JimengService
import traceback

def test_deepseek():
    print("\n--- Testing DeepSeek API ---")
    try:
        service = DeepSeekService()
        # Simple prompt to save tokens and time
        print(f"Using API Key: {settings.DEEPSEEK_API_KEY[:5]}***")
        # We'll mock the internal call to avoid spending money/tokens if possible, 
        # but the user asked to test if it *works*. So we make a real call.
        # However, generate_script has a specific prompt. Let's try to just hit the client.
        
        response = service.client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": "Hi, say 'OK' if you can hear me."}],
            max_tokens=10
        )
        print("Response:", response.choices[0].message.content)
        print("✅ DeepSeek Connection Successful")
    except Exception as e:
        print("❌ DeepSeek Connection Failed")
        print(e)
        traceback.print_exc()

def test_minimax():
    print("\n--- Testing Minimax API ---")
    try:
        service = MinimaxService()
        print(f"Using API Key: {settings.MINIMAX_API_KEY[:5]}***")
        print(f"Using Group ID: {settings.MINIMAX_GROUP_ID}")
        
        # Minimax T2A needs to save a file.
        test_dir = "test_output"
        os.makedirs(test_dir, exist_ok=True)
        
        output_path = service.generate_audio("测试语音合成连接。", test_dir)
        if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
            print(f"Audio generated at: {output_path}")
            print("✅ Minimax Connection Successful")
        else:
            print("❌ Minimax: File not created or empty")
            
    except Exception as e:
        print("❌ Minimax Connection Failed")
        print(e)
        # traceback.print_exc()

def test_jimeng():
    print("\n--- Testing Jimeng/Visual API ---")
    try:
        service = JimengService()
        print(f"Using API Key: {settings.JIMENG_API_KEY[:5]}***")
        
        # Note: Visual service is currently mocked in the code.
        # Checking if it runs the mock logic.
        test_dir = "test_output"
        os.makedirs(test_dir, exist_ok=True)
        
        output_path = service.generate_image("Testing image generation", test_dir)
        if os.path.exists(output_path):
             print(f"Image generated at: {output_path}")
             print("⚠️ Jimeng: Mock Successful (Real API endpoint not configured)")
        
    except Exception as e:
        print("❌ Jimeng Connection Failed")
        print(e)

if __name__ == "__main__":
    test_deepseek()
    test_minimax()
    test_jimeng()

