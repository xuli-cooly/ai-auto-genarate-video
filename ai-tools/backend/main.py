from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional
import uuid
import os
import json
from datetime import datetime
from mutagen.mp3 import MP3

from backend.services.llm import DeepSeekService
from backend.services.tts_edge import EdgeTTSService
from backend.services.visual import JimengService
from backend.services.composer import ComposerService
from backend.config import settings

app = FastAPI()

# --- CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow all for MVP dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Static Files ---
os.makedirs(settings.STORAGE_DIR, exist_ok=True)
app.mount("/files", StaticFiles(directory=settings.STORAGE_DIR), name="files")

# --- Models ---
class Scene(BaseModel):
    id: int
    text: str
    prompt: str
    duration_estimate: float
    image_path: Optional[str] = None
    audio_path: Optional[str] = None
    subtitle_path: Optional[str] = None
    video_path: Optional[str] = None
    real_duration: Optional[float] = None

class Project(BaseModel):
    id: str
    topic: str
    status: str # draft, script_ready, assets_ready, completed
    voice: str = "zh-CN-YunxiNeural"  # Default voice
    qa_pairs: List[dict] = []  # 问答对
    polished_qa_pairs: List[dict] = []  # 润色后的问答对
    scenes: List[Scene] = []
    final_video: Optional[str] = None
    created_at: datetime = datetime.now()
    updated_at: datetime = datetime.now()  # 更新时间

class ProjectSummary(BaseModel):
    """项目摘要，用于列表展示"""
    id: str
    topic: str
    status: str
    voice: str
    scene_count: int
    final_video: Optional[str] = None
    created_at: datetime
    updated_at: datetime

class ProjectCreate(BaseModel):
    topic: str
    voice: Optional[str] = None  # Optional voice selection

class QAPair(BaseModel):
    question: str
    answer: str

class PolishQARequest(BaseModel):
    topic: str
    qa_pairs: List[QAPair]

class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str

class ChatRequest(BaseModel):
    messages: List[ChatMessage]

# --- In-memory DB for demo ---
projects_db = {}

def update_project_timestamp(project: Project):
    """更新项目的更新时间戳"""
    project.updated_at = datetime.now()

# --- Services ---
llm_service = DeepSeekService()
# tts_service = MinimaxService()
tts_service = EdgeTTSService()
visual_service = JimengService()
composer_service = ComposerService()

# --- API Endpoints ---

@app.get("/voices")
def get_voices():
    """获取所有可用的语音列表"""
    try:
        voices = EdgeTTSService.get_available_voices()
        return {"voices": voices}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/voices/{voice_name}/preview")
def preview_voice(voice_name: str):
    """生成语音预览音频（仅支持中文语音）"""
    try:
        # 检查是否为中文语音
        if not voice_name.startswith("zh-"):
            raise HTTPException(status_code=400, detail="Preview only available for Chinese voices")
        
        # 创建临时目录
        preview_dir = os.path.join(settings.STORAGE_DIR, "previews")
        os.makedirs(preview_dir, exist_ok=True)
        
        # 生成预览文本
        preview_text = "这是一段语音预览，您可以听到这个声音的效果。"
        
        # 生成音频
        audio_path, _ = tts_service.generate_audio(preview_text, preview_dir, voice=voice_name)
        
        # 返回音频文件
        from fastapi.responses import FileResponse
        return FileResponse(
            audio_path,
            media_type="audio/mpeg",
            filename="preview.mp3"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/projects", response_model=List[ProjectSummary])
def list_projects():
    """获取所有项目列表（按更新时间倒序）"""
    projects = []
    for pid, project in projects_db.items():
        summary = ProjectSummary(
            id=project.id,
            topic=project.topic,
            status=project.status,
            voice=project.voice,
            scene_count=len(project.scenes),
            final_video=convert_path_to_url(project.final_video, pid) if project.final_video else None,
            created_at=project.created_at,
            updated_at=project.updated_at
        )
        projects.append(summary)
    
    # 按更新时间倒序排列
    projects.sort(key=lambda x: x.updated_at, reverse=True)
    return projects

@app.post("/projects", response_model=Project)
def create_project(item: ProjectCreate):
    pid = str(uuid.uuid4())
    now = datetime.now()
    project = Project(
        id=pid,
        topic=item.topic,
        status="draft",
        voice=item.voice or "zh-CN-YunxiNeural",
        qa_pairs=[],
        polished_qa_pairs=[],
        created_at=now,
        updated_at=now
    )
    projects_db[pid] = project
    return project

@app.put("/projects/{pid}/qa-pairs")
def update_qa_pairs(pid: str, qa_pairs: List[QAPair]):
    """更新项目的问答对"""
    if pid not in projects_db:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project = projects_db[pid]
    project.qa_pairs = [{"question": qa.question, "answer": qa.answer} for qa in qa_pairs]
    project.polished_qa_pairs = []  # 清空润色后的内容
    return project

@app.put("/projects/{pid}/polished-qa-pairs")
def update_polished_qa_pairs(pid: str, polished_qa_pairs: List[dict]):
    """更新项目的润色后问答对"""
    if pid not in projects_db:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project = projects_db[pid]
    project.polished_qa_pairs = polished_qa_pairs
    return project

@app.post("/polish-qa")
def polish_qa(request: PolishQARequest):
    """润色问答对"""
    try:
        qa_list = [{"question": qa.question, "answer": qa.answer} for qa in request.qa_pairs]
        polished = llm_service.polish_qa_pairs(request.topic, qa_list)
        return {"polished_qa_pairs": polished}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/chat")
def chat(request: ChatRequest):
    """AI聊天接口，用于创意建议和内容润色（流式返回）"""
    async def generate():
        try:
            messages = [{"role": msg.role, "content": msg.content} for msg in request.messages]
            stream = llm_service.chat(messages, stream=True)
            
            for chunk in stream:
                if chunk.choices and len(chunk.choices) > 0:
                    delta = chunk.choices[0].delta
                    if hasattr(delta, 'content') and delta.content:
                        # 发送SSE格式的数据
                        data = json.dumps({
                            "content": delta.content,
                            "done": False
                        }, ensure_ascii=False)
                        yield f"data: {data}\n\n"
            
            # 发送结束标记
            yield f"data: {json.dumps({'done': True}, ensure_ascii=False)}\n\n"
            
        except Exception as e:
            error_data = json.dumps({
                "error": str(e),
                "done": True
            }, ensure_ascii=False)
            yield f"data: {error_data}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )

@app.post("/projects/{pid}/generate_script")
def generate_script(pid: str):
    if pid not in projects_db:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project = projects_db[pid]
    try:
        # 如果有润色后的问答对，将其整合到主题中
        topic_with_context = project.topic
        if project.polished_qa_pairs:
            qa_context = "\n\n关键问答：\n"
            for qa in project.polished_qa_pairs:
                qa_context += f"Q: {qa.get('question', '')}\nA: {qa.get('answer', '')}\n"
            topic_with_context = f"{project.topic}{qa_context}"
        
        raw_scenes = llm_service.generate_script(topic_with_context)
        # Transform to internal Scene model
        scenes = []
        for s in raw_scenes:
            scenes.append(Scene(
                id=s.get("id"),
                text=s.get("text"),
                prompt=s.get("prompt"),
                duration_estimate=s.get("duration_estimate", 3.0)
            ))
        
        project.scenes = scenes
        project.status = "script_ready"
        update_project_timestamp(project)
        return project
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def convert_path_to_url(path: Optional[str], pid: str) -> Optional[str]:
    """将绝对路径转换为前端可访问的URL路径"""
    if not path:
        return None
    
    # 如果已经是URL格式，直接返回
    if path.startswith('http://') or path.startswith('https://'):
        return path
    
    if path.startswith('/files/'):
        return path
    
    # 获取STORAGE_DIR的绝对路径
    storage_abs = os.path.abspath(settings.STORAGE_DIR)
    
    # 标准化路径
    try:
        # 如果是绝对路径
        if os.path.isabs(path):
            # 转换为绝对路径（处理相对路径的情况）
            abs_path = os.path.abspath(path)
            storage_abs_normalized = os.path.abspath(storage_abs)
            
            # 检查是否在STORAGE_DIR下
            try:
                # 使用commonpath检查是否在同一目录树下
                common = os.path.commonpath([abs_path, storage_abs_normalized])
                if common == storage_abs_normalized:
                    # 计算相对路径
                    rel_path = os.path.relpath(abs_path, storage_abs_normalized)
                    # 统一使用正斜杠
                    rel_path = rel_path.replace('\\', '/')
                    return f"/files/{rel_path}"
            except (ValueError, OSError):
                pass
        
        # 如果是相对路径，检查是否以storage开头
        if path.startswith(settings.STORAGE_DIR):
            rel_path = path[len(settings.STORAGE_DIR):].lstrip(os.sep).replace('\\', '/')
            return f"/files/{rel_path}"
        
        # 如果路径不包含storage，但可能是相对于项目目录的路径
        # 尝试构造：/files/pid/filename
        filename = os.path.basename(path)
        if filename:
            return f"/files/{pid}/{filename}"
            
    except Exception as e:
        print(f"Path conversion error: {e}, path: {path}")
    
    # 默认：直接使用路径，假设已经是正确的格式
    if not path.startswith('/'):
        return f"/files/{path}"
    return path

@app.get("/projects/{pid}", response_model=Project)
def get_project(pid: str):
    if pid not in projects_db:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project = projects_db[pid]
    
    # 创建副本，不修改原始数据（避免影响process_render等后台任务）
    from copy import deepcopy
    project_copy = deepcopy(project)
    
    # 转换所有路径为前端可访问的URL（只在返回的副本中）
    for scene in project_copy.scenes:
        scene.audio_path = convert_path_to_url(scene.audio_path, pid)
        scene.image_path = convert_path_to_url(scene.image_path, pid)
        scene.subtitle_path = convert_path_to_url(scene.subtitle_path, pid)
        scene.video_path = convert_path_to_url(scene.video_path, pid)
    
    if project_copy.final_video:
        project_copy.final_video = convert_path_to_url(project_copy.final_video, pid)
    
    return project_copy

# Background task wrapper
def process_assets(pid: str):
    project = projects_db[pid]
    
    # Create project storage dir
    p_dir = os.path.join(settings.STORAGE_DIR, pid)
    os.makedirs(p_dir, exist_ok=True)
    
    for scene in project.scenes:
        # 1. Generate Audio
        try:
            print(f"Generating audio for scene {scene.id} with voice: {project.voice}")
            audio_path, subtitle_path = tts_service.generate_audio(scene.text, p_dir, voice=project.voice)
            scene.audio_path = audio_path
            scene.subtitle_path = subtitle_path
            
            # Use mutagen to get EXACT duration
            if os.path.exists(audio_path):
                audio_meta = MP3(audio_path)
                scene.real_duration = audio_meta.info.length
                print(f"Scene {scene.id} Audio Duration: {scene.real_duration:.2f}s")
            else:
                print(f"Scene {scene.id} Audio file missing!")
                
        except Exception as e:
            print(f"Error TTS scene {scene.id}: {e}")
            scene.audio_path = None # Explicitly set to None on error

        # 2. Generate Image
        try:
            print(f"Generating image for scene {scene.id}")
            image_path = visual_service.generate_image(scene.prompt, p_dir)
            scene.image_path = image_path
            
            if not os.path.exists(image_path) or os.path.getsize(image_path) < 100:
                 print(f"Scene {scene.id} Image file invalid!")
                 scene.image_path = None
                 
        except Exception as e:
            print(f"Error Visual scene {scene.id}: {e}")
            scene.image_path = None

    project.status = "assets_ready"
    update_project_timestamp(project)
    
    # 不再自动合成视频，等待用户手动触发

def url_to_filepath(url_path: Optional[str]) -> Optional[str]:
    """将URL路径转换回文件系统路径"""
    if not url_path:
        return None
    
    # 如果已经是文件系统路径（绝对或相对），直接返回
    if not url_path.startswith('/files/'):
        # 可能是绝对路径或相对路径
        if os.path.isabs(url_path):
            return url_path
        # 相对路径，尝试转换为绝对路径
        return os.path.abspath(url_path)
    
    # 从 /files/pid/filename 转换为实际路径
    # 移除 /files/ 前缀
    rel_path = url_path[len('/files/'):]
    # 转换为绝对路径
    abs_path = os.path.join(os.path.abspath(settings.STORAGE_DIR), rel_path)
    return abs_path

def process_render(pid: str):
    project = projects_db[pid]
    p_dir = os.path.join(settings.STORAGE_DIR, pid)
    
    clip_paths = []
    valid_scenes_count = 0
    
    for scene in project.scenes:
        # 将URL路径转换回文件系统路径
        image_path = url_to_filepath(scene.image_path)
        audio_path = url_to_filepath(scene.audio_path)
        subtitle_path = url_to_filepath(scene.subtitle_path)
        
        # STRICT CHECK: Only process scene if Audio, Image AND Subtitles exist
        if image_path and audio_path and subtitle_path and scene.real_duration:
            # 验证文件是否存在
            if not os.path.exists(image_path):
                print(f"Scene {scene.id} Image file not found: {image_path}")
                continue
            if not os.path.exists(audio_path):
                print(f"Scene {scene.id} Audio file not found: {audio_path}")
                continue
            if not os.path.exists(subtitle_path):
                print(f"Scene {scene.id} Subtitle file not found: {subtitle_path}")
                continue
            
            try:
                out_clip = os.path.join(p_dir, f"clip_{scene.id}.mp4")
                
                # Add a small buffer (0.5s) to duration to ensure audio isn't cut off abruptly
                # FFmpeg sometimes cuts early if audio is slightly longer than video frames
                safe_duration = scene.real_duration + 0.1 
                
                print(f"Rendering scene {scene.id}: image={image_path}, audio={audio_path}, subtitle={subtitle_path}")
                
                composer_service.create_clip(
                    image_path, 
                    audio_path,
                    subtitle_path, # Pass subtitle path
                    safe_duration, 
                    out_clip
                )
                
                if os.path.exists(out_clip) and os.path.getsize(out_clip) > 1000:
                    clip_paths.append(out_clip)
                    scene.video_path = out_clip
                    valid_scenes_count += 1
                    print(f"Scene {scene.id} clip generated successfully")
                else:
                    print(f"Clip generation failed for scene {scene.id}: file not found or too small")
            except Exception as e:
                 print(f"Error rendering clip for scene {scene.id}: {e}")
                 import traceback
                 traceback.print_exc()
        else:
            print(f"Skipping scene {scene.id}: Missing assets (Audio: {bool(audio_path)}, Image: {bool(image_path)}, Subtitle: {bool(subtitle_path)}, Duration: {scene.real_duration})")
    
    if valid_scenes_count > 0:
        final_out = os.path.join(p_dir, "final.mp4")
        print(f"Starting to concatenate {valid_scenes_count} clips into {final_out}")
        try:
            composer_service.concat_clips(clip_paths, final_out)
            
            # 验证最终视频文件是否存在
            if os.path.exists(final_out):
                file_size = os.path.getsize(final_out)
                print(f"Final video file exists: {final_out}, size: {file_size} bytes")
                if file_size > 1000:
                    project.final_video = final_out
                    project.status = "completed"
                    update_project_timestamp(project)
                    print(f"Video rendering completed successfully! Status: {project.status}, Video: {project.final_video}")
                else:
                    print(f"Final video file too small: {file_size} bytes")
                    project.status = "render_failed"
                    update_project_timestamp(project)
            else:
                print(f"Final video file not found: {final_out}")
                project.status = "render_failed"
                update_project_timestamp(project)
        except Exception as e:
            print(f"Error concatenating clips: {e}")
            import traceback
            traceback.print_exc()
            project.status = "render_failed"
            update_project_timestamp(project)
    else:
        print(f"No valid scenes to render. valid_scenes_count: {valid_scenes_count}, total scenes: {len(project.scenes)}")
        project.status = "failed"
        update_project_timestamp(project)

@app.post("/projects/{pid}/run_workflow")
def run_workflow(pid: str, background_tasks: BackgroundTasks):
    """生成音频和图片资源（不合成视频）"""
    if pid not in projects_db:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Start background processing (only assets, no video rendering)
    background_tasks.add_task(process_assets, pid)
    
    return {"message": "Asset generation started", "project_id": pid}

@app.post("/projects/{pid}/render_video")
def render_video(pid: str, background_tasks: BackgroundTasks):
    """手动触发视频合成"""
    if pid not in projects_db:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project = projects_db[pid]
    if project.status != "assets_ready":
        raise HTTPException(status_code=400, detail="Assets not ready. Please generate assets first.")
    
    # Start video rendering
    background_tasks.add_task(process_render, pid)
    
    return {"message": "Video rendering started", "project_id": pid}

@app.post("/projects/{pid}/scenes/{scene_id}/replace_image")
def replace_image(pid: str, scene_id: int, background_tasks: BackgroundTasks):
    """替换指定分镜的图片"""
    if pid not in projects_db:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project = projects_db[pid]
    scene = next((s for s in project.scenes if s.id == scene_id), None)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
    
    p_dir = os.path.join(settings.STORAGE_DIR, pid)
    os.makedirs(p_dir, exist_ok=True)
    
    try:
        # 重新生成图片
        print(f"Regenerating image for scene {scene_id}")
        image_path = visual_service.generate_image(scene.prompt, p_dir)
        scene.image_path = image_path
        
        if not os.path.exists(image_path) or os.path.getsize(image_path) < 100:
            scene.image_path = None
            raise HTTPException(status_code=500, detail="Image generation failed")
        
        return {"message": "Image replaced", "image_path": image_path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
