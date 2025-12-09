# AI Video Generator Web App - Design Specification

## 1. 系统架构 (System Architecture)

本系统采用 **前后端分离** 架构，后端负责主要的 API 调用、任务调度和视频合成，前端负责交互与展示。

### 技术栈 (Tech Stack)
*   **Frontend**: Next.js (React) + TailwindCSS
    *   实时显示生成进度。
    *   分镜脚本的编辑器 (允许用户微调 DeepSeek 生成的脚本)。
*   **Backend**: Python (FastAPI)
    *   利用 Python 丰富的 AI 生态 (OpenAI SDK, FFmpeg 绑定)。
    *   **Celery + Redis**: 处理耗时的生图和视频合成任务。
*   **Database**: SQLite (轻量级) 或 PostgreSQL
    *   存储 Project, Scenes, Assets (Image/Audio paths)。
*   **File Storage**: 本地文件系统 (`/media`) 或 S3 Compatible。

---

## 2. 核心模块设计 (Core Modules)

### 2.1 LLM Service (DeepSeek-V3)
*   **Endpoint**: `https://api.deepseek.com`
*   **Protocol**: OpenAI Compatible
*   **Function**: 输入主题，输出 JSON 格式的分镜脚本。
*   **Input**: `topic` (string), `style` (string)
*   **Output**: `List[Scene]` where Scene has `text`, `image_prompt`, `duration_est`.

### 2.2 TTS Service (EdgeTTS)
*   **Endpoint**: 无 (本地库 `edge-tts`)
*   **Function**: 文本转语音，保存为本地 MP3。
*   **Details**: 
    *   **Voice**: `zh-CN-XiaoxiaoNeural` (默认)。
    *   **关键**: 需下载音频并通过 `mutagen` 获取精确时长 (`duration`)。

### 2.3 Visual Service (Jimeng / Volcengine)
*   **Endpoint**: 假设为 REST API 或 火山引擎文生图接口。
*   **Function**: 根据 Prompt 生成高分辨率图片。
*   **Flow**: Submit Task -> Get Task ID -> Poll Status -> Download Image.

### 2.4 Composer Service (FFmpeg)
*   **Function**: 
    *   `Image` + `Audio` -> `Clip` (with Ken Burns effect).
    *   `Concat` all clips -> `Final Video`.

---

## 3. 数据模型 (Data Model)

```python
class Project(BaseModel):
    id: str
    topic: str
    status: "draft" | "generating_script" | "generating_assets" | "rendering" | "completed"
    created_at: datetime

class Scene(BaseModel):
    id: int
    project_id: str
    text: str           # 台词
    image_prompt: str   # 画面提示词
    image_path: str | None
    audio_path: str | None
    duration: float | None
```

## 4. API 设计 (Backend Endpoints)

*   `POST /api/projects`: 创建新项目。
*   `POST /api/projects/{id}/script`: 调用 DeepSeek 生成脚本。
*   `GET /api/projects/{id}`: 获取项目状态和当前脚本。
*   `POST /api/projects/{id}/generate_assets`: 触发 Celery 任务，并行生成音频和图片。
*   `POST /api/projects/{id}/render`: 触发视频合成。

---

## 5. 目录结构

```
ai-video-generator/
├── frontend/           # Next.js app
├── backend/
│   ├── main.py         # FastAPI app
│   ├── config.py       # API Keys
│   ├── services/
│   │   ├── llm.py      # DeepSeek wrapper
│   │   ├── tts.py      # Minimax wrapper
│   │   ├── visual.py   # Jimeng wrapper
│   │   └── composer.py # FFmpeg wrapper
│   ├── tasks.py        # Celery tasks
│   └── models.py       # Pydantic models
└── storage/            # Generated files
```

