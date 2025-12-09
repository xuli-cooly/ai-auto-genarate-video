import json
import re
from openai import OpenAI
from backend.config import settings

class DeepSeekService:
    def __init__(self):
        self.client = OpenAI(
            api_key=settings.DEEPSEEK_API_KEY,
            base_url=settings.DEEPSEEK_BASE_URL
        )

    def generate_script(self, topic: str):
        """
        Generate a structured JSON script for the video based on the topic.
        """
        system_prompt = """
        你是一个专业的视频脚本导演。请根据用户的主题，生成一个结构化的分镜脚本。
        输出必须是严格的 JSON 格式，不要包含 markdown 标记（如 ```json ... ```）。
        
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
        
        请根据主题和内容需要，生成合适数量的分镜，确保故事完整、节奏流畅。
        不要限制分镜数量，根据内容复杂度自然决定。
        """
        
        user_prompt = f"主题: {topic}\n请根据内容需要生成合适数量的分镜，确保故事完整、节奏流畅。"

        try:
            response = self.client.chat.completions.create(
                model="deepseek-chat", 
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                stream=False,
                temperature=0.7
            )
            
            content = response.choices[0].message.content
            print(f"[DeepSeek] Raw response: {content[:100]}...") # Log beginning for debug

            # Robust JSON cleaning
            # 1. Remove markdown code blocks
            content = re.sub(r'```json\s*', '', content)
            content = re.sub(r'```\s*', '', content)
            
            # 2. Find the first '[' and last ']' to extract JSON array
            start = content.find('[')
            end = content.rfind(']')
            
            if start != -1 and end != -1:
                content = content[start:end+1]
            
            return json.loads(content)
            
        except Exception as e:
            print(f"Error calling DeepSeek: {e}")
            raise

    def polish_qa_pairs(self, topic: str, qa_pairs: list[dict]) -> list[dict]:
        """
        润色问答对，使其更生动、专业、适合视频脚本。
        qa_pairs格式: [{"question": "...", "answer": "..."}, ...]
        返回格式相同，但内容经过润色。
        """
        system_prompt = """
        你是一个专业的视频内容编辑。请对用户提供的问答对进行润色优化，使其：
        1. 语言更生动、有感染力
        2. 适合视频脚本的表达方式
        3. 保持原意不变
        4. 增强故事性和吸引力
        
        输出必须是严格的 JSON 格式，不要包含 markdown 标记。
        
        JSON 结构如下:
        [
            {
                "question": "润色后的问题",
                "answer": "润色后的回答"
            },
            ...
        ]
        """
        
        qa_text = "\n".join([f"Q: {qa['question']}\nA: {qa['answer']}" for qa in qa_pairs])
        user_prompt = f"主题: {topic}\n\n请润色以下问答对：\n\n{qa_text}"

        try:
            response = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                stream=False,
                temperature=0.7
            )
            
            content = response.choices[0].message.content
            
            # 清理JSON
            content = re.sub(r'```json\s*', '', content)
            content = re.sub(r'```\s*', '', content)
            start = content.find('[')
            end = content.rfind(']')
            
            if start != -1 and end != -1:
                content = content[start:end+1]
            
            return json.loads(content)
            
        except Exception as e:
            print(f"Error polishing QA pairs: {e}")
            raise

    def chat(self, messages: list[dict], stream: bool = False):
        """
        通用聊天接口，支持多轮对话。
        messages格式: [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}, ...]
        """
        system_prompt = """
        你是一个专业的创意助手，擅长帮助用户创作视频内容。
        你可以：
        1. 根据用户的需求提供创意建议（如：儿童读物、科幻故事等）
        2. 润色和优化用户输入的内容
        3. 提供视频脚本的创意方向
        4. 回答关于视频创作的问题
        
        请用友好、专业、富有创意的语言回复用户。
        """
        
        # 构建消息列表，在开头添加系统提示
        chat_messages = [{"role": "system", "content": system_prompt}]
        chat_messages.extend(messages)
        
        try:
            response = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=chat_messages,
                stream=stream,
                temperature=0.8
            )
            
            if stream:
                return response
            else:
                return response.choices[0].message.content
                
        except Exception as e:
            print(f"Error in chat: {e}")
            raise
