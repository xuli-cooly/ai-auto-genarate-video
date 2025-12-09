import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com"
    
    EDGE_TTS_VOICE: str = "zh-CN-YunxiNeural"
    
    # 即梦API配置（火山引擎）
    JIMENG_ACCESS_KEY: str = os.getenv("JIMENG_ACCESS_KEY", "")
    JIMENG_SECRET_KEY: str = os.getenv("JIMENG_SECRET_KEY", "")
    
    STORAGE_DIR: str = "storage"

    class Config:
        env_file = ".env"

settings = Settings()
