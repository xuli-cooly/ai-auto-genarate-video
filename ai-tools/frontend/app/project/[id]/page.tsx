"use client";

import { useEffect, useState, use } from 'react';
import { getProject, generateScript, runWorkflow, renderVideo, replaceImage, Project, Scene } from '@/lib/api';
import { Loader2, Film, Music, ImageIcon, Play, CheckCircle2, Clock, RefreshCw, Video } from 'lucide-react';

export default function ProjectPage({ params }: { params: Promise<{ id: string }> }) {
  const resolvedParams = use(params);
  const [project, setProject] = useState<Project | null>(null);
  const [loading, setLoading] = useState(false);
  const [polling, setPolling] = useState(false);

  const fetchProject = async () => {
    try {
      const data = await getProject(resolvedParams.id);
      setProject(data);
      return data;
    } catch (e) {
      console.error(e);
    }
    return null;
  };

  useEffect(() => {
    fetchProject();
  }, [resolvedParams.id]);

  // Polling logic for status updates
  useEffect(() => {
    let interval: NodeJS.Timeout;
    if (polling) {
      interval = setInterval(async () => {
        const p = await fetchProject();
        if (p) {
          // 如果状态是完成或失败，停止轮询
          if (p.status === 'completed' || p.status === 'assets_ready' || 
              p.status === 'render_failed' || p.status === 'failed') {
            setPolling(false);
          }
        }
      }, 3000);
    }
    return () => clearInterval(interval);
  }, [polling, resolvedParams.id]);

  const handleGenerateScript = async () => {
    setLoading(true);
    try {
      await generateScript(resolvedParams.id);
      await fetchProject();
    } catch (e) {
      alert("脚本生成失败");
    } finally {
      setLoading(false);
    }
  };

  const handleRunWorkflow = async () => {
    setLoading(true);
    try {
      await runWorkflow(resolvedParams.id);
      setPolling(true); // Start polling
      await fetchProject();
    } catch (e) {
      alert("工作流启动失败");
    } finally {
      setLoading(false);
    }
  };

  const handleRenderVideo = async () => {
    setLoading(true);
    try {
      await renderVideo(resolvedParams.id);
      setPolling(true); // Start polling
      // 立即刷新一次，然后轮询会继续更新
      await fetchProject();
    } catch (e) {
      alert("视频合成启动失败");
      setLoading(false);
    }
  };

  const handleReplaceImage = async (sceneId: number) => {
    if (!confirm('确定要替换这张图片吗？')) return;
    
    setLoading(true);
    try {
      await replaceImage(resolvedParams.id, sceneId);
      await fetchProject();
      alert('图片替换成功！');
    } catch (e) {
      alert("图片替换失败");
    } finally {
      setLoading(false);
    }
  };

  if (!project) return <div className="flex justify-center items-center h-screen"><Loader2 className="animate-spin" /></div>;

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-5xl mx-auto space-y-8">
        
        {/* Header */}
        <header className="flex justify-between items-center bg-white p-6 rounded-2xl shadow-sm">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">{project.topic}</h1>
            <div className="flex items-center gap-2 mt-2">
              <span className={`px-3 py-1 rounded-full text-xs font-medium 
                ${project.status === 'completed' ? 'bg-green-100 text-green-700' : 
                  project.status === 'draft' ? 'bg-gray-100 text-gray-700' : 'bg-blue-100 text-blue-700'}`}>
                Status: {project.status.toUpperCase()}
              </span>
              <span className="text-gray-400 text-sm">{project.id}</span>
            </div>
          </div>
          
          <div className="flex gap-3">
             {project.status === 'draft' && (
                <button 
                  onClick={handleGenerateScript}
                  disabled={loading}
                  className="px-6 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 disabled:opacity-50 flex items-center gap-2"
                >
                  {loading && <Loader2 className="w-4 h-4 animate-spin" />}
                  生成分镜脚本
                </button>
             )}

             {project.status === 'script_ready' && (
                <button 
                  onClick={handleRunWorkflow}
                  disabled={loading || polling}
                  className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 flex items-center gap-2"
                >
                  {polling ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      生成中...
                    </>
                  ) : (
                    <>
                      <Film className="w-4 h-4" />
                      生成音频和图片
                    </>
                  )}
                </button>
             )}

             {project.status === 'assets_ready' && (
                <button 
                  onClick={handleRenderVideo}
                  disabled={loading || polling}
                  className="px-6 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50 flex items-center gap-2"
                >
                  {polling ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      合成中...
                    </>
                  ) : (
                    <>
                      <Video className="w-4 h-4" />
                      合成视频
                    </>
                  )}
                </button>
             )}
          </div>
        </header>

        {/* Video Result */}
        {project.final_video && (
             <div className="bg-white p-6 rounded-2xl shadow-sm">
                <h2 className="text-xl font-bold mb-4 flex items-center gap-2">
                    <Play className="w-5 h-5 text-green-600" /> 最终成片
                    {project.status !== 'completed' && (
                      <span className="text-sm text-orange-600 ml-2">(状态: {project.status})</span>
                    )}
                </h2>
                <div className="aspect-video bg-black rounded-xl overflow-hidden">
                    <video 
                      controls 
                      className="w-full h-full" 
                      src={project.final_video?.startsWith('http') 
                        ? project.final_video 
                        : `http://localhost:8080${project.final_video}`}
                      onError={(e) => {
                        console.error('Video load error:', e);
                        console.error('Video src:', project.final_video?.startsWith('http') 
                          ? project.final_video 
                          : `http://localhost:8080${project.final_video}`);
                      }}
                    >
                        Your browser does not support the video tag.
                    </video>
                </div>
             </div>
        )}

        {/* Scene List */}
        {project.scenes.length > 0 && (
          <div className="space-y-4">
            <h2 className="text-xl font-bold text-gray-800">分镜列表 ({project.scenes.length})</h2>
            <div className="grid gap-4">
              {project.scenes.map((scene) => (
                <div key={scene.id} className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 flex gap-6">
                  {/* Status Indicator */}
                  <div className="flex flex-col items-center gap-2 pt-1">
                     <div className={`w-8 h-8 rounded-full flex items-center justify-center font-bold text-sm
                        ${scene.video_path ? 'bg-green-100 text-green-600' : 'bg-gray-100 text-gray-500'}`}>
                        {scene.id}
                     </div>
                  </div>

                  {/* Content */}
                  <div className="flex-1 space-y-4">
                    <div>
                        <span className="text-xs font-semibold text-gray-400 uppercase tracking-wider">Script</span>
                        <p className="text-lg text-gray-800 font-medium">{scene.text}</p>
                    </div>
                    <div>
                        <span className="text-xs font-semibold text-gray-400 uppercase tracking-wider">Prompt</span>
                        <p className="text-sm text-gray-500 italic">{scene.prompt}</p>
                    </div>
                    
                    {/* Audio Preview */}
                    {scene.audio_path && (
                      <div className="space-y-2">
                        <span className="text-xs font-semibold text-gray-400 uppercase tracking-wider">Audio Preview</span>
                        <audio 
                          controls 
                          className="w-full"
                          src={scene.audio_path.startsWith('http') 
                            ? scene.audio_path 
                            : `http://localhost:8080${scene.audio_path}`}
                        >
                          Your browser does not support the audio tag.
                        </audio>
                      </div>
                    )}
                    
                    {/* Image Preview */}
                    {scene.image_path && (
                      <div className="space-y-2">
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-semibold text-gray-400 uppercase tracking-wider">Image Preview</span>
                          <button
                            onClick={() => handleReplaceImage(scene.id)}
                            disabled={loading}
                            className="px-3 py-1 text-xs bg-orange-100 text-orange-700 rounded-md hover:bg-orange-200 disabled:opacity-50 flex items-center gap-1"
                          >
                            <RefreshCw className="w-3 h-3" />
                            替换图片
                          </button>
                        </div>
                        <div className="relative w-full max-w-md aspect-video bg-gray-100 rounded-lg overflow-hidden border border-gray-200">
                          <img 
                            src={scene.image_path.startsWith('http') 
                              ? scene.image_path 
                              : `http://localhost:8080${scene.image_path}`}
                            alt={`Scene ${scene.id}`}
                            className="w-full h-full object-cover"
                          />
                        </div>
                      </div>
                    )}
                    
                    {/* Metadata & Assets Status */}
                    <div className="flex gap-4 pt-2">
                        <div className={`flex items-center gap-1.5 text-xs px-2 py-1 rounded-md border ${scene.audio_path ? 'bg-purple-50 border-purple-100 text-purple-700' : 'bg-gray-50 border-gray-200 text-gray-400'}`}>
                            <Music className="w-3 h-3" />
                            {scene.audio_path ? 'Audio Ready' : 'No Audio'}
                        </div>
                        <div className={`flex items-center gap-1.5 text-xs px-2 py-1 rounded-md border ${scene.image_path ? 'bg-pink-50 border-pink-100 text-pink-700' : 'bg-gray-50 border-gray-200 text-gray-400'}`}>
                            <ImageIcon className="w-3 h-3" />
                            {scene.image_path ? 'Image Ready' : 'No Image'}
                        </div>
                        <div className="flex items-center gap-1.5 text-xs px-2 py-1 rounded-md bg-gray-50 border border-gray-200 text-gray-500">
                            <Clock className="w-3 h-3" />
                            {scene.real_duration ? `${scene.real_duration.toFixed(1)}s` : `${scene.duration_estimate}s (Est)`}
                        </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

