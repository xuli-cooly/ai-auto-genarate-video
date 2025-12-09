import sys
import os
sys.path.append(os.getcwd())
import json

from backend.services.llm import DeepSeekService

def debug_deepseek():
    print("--- Debugging DeepSeek Script Generation ---")
    service = DeepSeekService()
    topic = "一只渴望飞翔的企鹅"
    
    print(f"Topic: {topic}")
    
    # We will replicate the internal logic of generate_script to see raw output
    system_prompt = """
    你是一个专业的视频脚本导演。请根据用户的主题，生成一个结构化的分镜脚本。
    输出必须是严格的 JSON 格式，不包含 markdown 标记。
    
    JSON 结构如下:
    [
        {
            "id": 1,
            "text": "分镜台词 (用于 TTS)",
            "prompt": "画面生成提示词 (英文, 详细描述画面内容, 风格, 光影)",
            "duration_estimate": 3.0
        },
        ...
    ]
    """
    
    user_prompt = f"主题: {topic}\n请生成 5-8 个分镜。"

    try:
        response = service.client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            stream=False,
            temperature=0.7
        )
        
        content = response.choices[0].message.content
        print("\n--- RAW RESPONSE ---")
        print(content)
        print("--- END RAW RESPONSE ---\n")
        
        # Test the cleaning logic
        cleaned_content = content
        if cleaned_content.startswith("```json"):
            cleaned_content = cleaned_content.replace("```json", "").replace("```", "")
        elif cleaned_content.startswith("```"):
             cleaned_content = cleaned_content.replace("```", "")
             
        print("--- CLEANED CONTENT ---")
        print(cleaned_content)
        
        try:
            parsed = json.loads(cleaned_content)
            print("\n✅ JSON Parsing Successful")
            print(f"Items: {len(parsed)}")
        except json.JSONDecodeError as e:
            print(f"\n❌ JSON Parsing Failed: {e}")

    except Exception as e:
        print(f"Error calling API: {e}")

if __name__ == "__main__":
    debug_deepseek()

