"use client";

import { useState, useEffect, useRef } from 'react';
import { useRouter } from 'next/navigation';
import { createProject, getVoices, getVoicePreviewUrl, Voice, polishQA, QAPair, updatePolishedQAPairs, sendChatMessage, ChatMessage } from '@/lib/api';
import { Loader2, Clapperboard, Volume2, Play, Pause, Plus, X, Sparkles, MessageSquare, Send, ChevronDown, ChevronUp, History } from 'lucide-react';
import Link from 'next/link';

export default function Home() {
  const [topic, setTopic] = useState('');
  const [selectedVoice, setSelectedVoice] = useState<string>('');
  const [voices, setVoices] = useState<Voice[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [loadingVoices, setLoadingVoices] = useState(true);
  const [previewingVoice, setPreviewingVoice] = useState<string | null>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const audioRef = useRef<HTMLAudioElement>(null);
  const router = useRouter();
  
  // 问答对相关状态
  const [qaPairs, setQAPairs] = useState<QAPair[]>([{ question: '', answer: '' }]);
  const [polishedQAPairs, setPolishedQAPairs] = useState<QAPair[]>([]);
  const [isPolishing, setIsPolishing] = useState(false);
  const [showPolished, setShowPolished] = useState(false);
  
  // 聊天相关状态
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
  const [chatInput, setChatInput] = useState('');
  const [isChatting, setIsChatting] = useState(false);
  const [showChat, setShowChat] = useState(false);
  const chatEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const loadVoices = async () => {
      try {
        const voiceList = await getVoices();
        setVoices(voiceList);
        // 默认选择第一个语音
        if (voiceList.length > 0) {
          setSelectedVoice(voiceList[0].short_name);
        }
      } catch (error) {
        console.error("Failed to load voices", error);
      } finally {
        setLoadingVoices(false);
      }
    };
    loadVoices();
  }, []);

  const handleAddQA = () => {
    setQAPairs([...qaPairs, { question: '', answer: '' }]);
  };

  const handleRemoveQA = (index: number) => {
    if (qaPairs.length > 1) {
      setQAPairs(qaPairs.filter((_, i) => i !== index));
    }
  };

  const handleQAChange = (index: number, field: 'question' | 'answer', value: string) => {
    const updated = [...qaPairs];
    updated[index][field] = value;
    setQAPairs(updated);
  };

  const handlePolish = async () => {
    if (!topic.trim()) {
      alert('请先输入主题');
      return;
    }
    const validQAs = qaPairs.filter(qa => qa.question.trim() && qa.answer.trim());
    if (validQAs.length === 0) {
      alert('请至少添加一个完整的问答对');
      return;
    }
    
    setIsPolishing(true);
    try {
      const polished = await polishQA(topic, validQAs);
      setPolishedQAPairs(polished);
      setShowPolished(true);
    } catch (error) {
      console.error("Failed to polish QA", error);
      alert("润色失败，请重试");
    } finally {
      setIsPolishing(false);
    }
  };

  const handleUsePolished = () => {
    setQAPairs(polishedQAPairs);
    setShowPolished(false);
  };

  const handleCreate = async () => {
    if (!topic.trim()) return;
    setIsLoading(true);
    try {
      const project = await createProject(topic, selectedVoice);
      // 如果有润色后的问答对，保存到项目
      if (polishedQAPairs.length > 0) {
        await updatePolishedQAPairs(project.id, polishedQAPairs);
      }
      router.push(`/project/${project.id}`);
    } catch (error) {
      console.error("Failed to create project", error);
      alert("创建项目失败，请检查后端服务是否启动");
    } finally {
      setIsLoading(false);
    }
  };

  const handleSendChat = async () => {
    if (!chatInput.trim() || isChatting) return;
    
    const userMessage: ChatMessage = { role: 'user', content: chatInput };
    const newMessages = [...chatMessages, userMessage];
    setChatMessages(newMessages);
    setChatInput('');
    setIsChatting(true);
    
    // 添加一个空的助手消息，用于流式更新
    const assistantMessage: ChatMessage = { role: 'assistant', content: '' };
    setChatMessages([...newMessages, assistantMessage]);
    
    try {
      let fullContent = '';
      
      await sendChatMessage(
        newMessages,
        // onChunk: 每次收到新内容时更新
        (chunk: string) => {
          fullContent += chunk;
          setChatMessages([...newMessages, { role: 'assistant', content: fullContent }]);
        },
        // onComplete: 流式传输完成
        () => {
          setIsChatting(false);
        },
        // onError: 错误处理
        (error: string) => {
          console.error("Failed to send chat message", error);
          alert(`发送消息失败: ${error}`);
          // 移除失败的消息
          setChatMessages(newMessages);
          setIsChatting(false);
        }
      );
    } catch (error) {
      console.error("Failed to send chat message", error);
      alert("发送消息失败，请重试");
      // 移除失败的用户消息
      setChatMessages(chatMessages);
      setIsChatting(false);
    }
  };

  const handleUseChatContent = (content: string) => {
    // 将聊天内容应用到主题输入框
    setTopic(content);
    setShowChat(false);
  };

  useEffect(() => {
    // 自动滚动到底部
    if (chatEndRef.current) {
      chatEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [chatMessages]);

  const handlePreviewVoice = async (voiceName: string) => {
    if (previewingVoice === voiceName && audioRef.current) {
      // 如果正在预览同一个语音，切换播放/暂停
      if (isPlaying) {
        audioRef.current.pause();
        setIsPlaying(false);
      } else {
        audioRef.current.play();
        setIsPlaying(true);
      }
      return;
    }

    // 停止当前播放
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
    }

    // 设置新的预览语音
    setPreviewingVoice(voiceName);
    setIsPlaying(true);

    // 等待audio元素更新后播放
    setTimeout(() => {
      if (audioRef.current) {
        audioRef.current.play().catch(err => {
          console.error("Play failed:", err);
          setIsPlaying(false);
        });
      }
    }, 100);
  };

  const handleAudioEnded = () => {
    setIsPlaying(false);
  };

  const handleAudioPause = () => {
    setIsPlaying(false);
  };

  const handleAudioPlay = () => {
    setIsPlaying(true);
  };

  return (
    <main className="flex min-h-screen flex-col items-center justify-center p-24 bg-gray-50 text-gray-900">
      <div className="w-full max-w-2xl text-center space-y-8">
        <div className="flex justify-end w-full mb-4">
          <Link 
            href="/projects"
            className="flex items-center gap-2 px-4 py-2 text-sm text-gray-600 hover:text-gray-900 hover:bg-white rounded-lg transition-colors"
          >
            <History className="w-4 h-4" />
            生成记录
          </Link>
        </div>
        <div className="space-y-2">
          <div className="flex justify-center mb-4">
             <div className="p-4 bg-blue-600 rounded-2xl shadow-lg">
                <Clapperboard className="w-12 h-12 text-white" />
             </div>
          </div>
          <h1 className="text-4xl font-bold tracking-tight text-gray-900">
            AI 视频生成器
          </h1>
          <p className="text-lg text-gray-600">
            DeepSeek 策划 + EdgeTTS 配音 + 即梦 绘图
          </p>
        </div>

        <div className="bg-white p-8 rounded-2xl shadow-xl border border-gray-100 space-y-6">
          {/* 主题输入 */}
          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="block text-sm font-medium text-gray-700">视频主题</label>
              <button
                onClick={() => setShowChat(!showChat)}
                className="flex items-center gap-1 px-3 py-1 text-sm text-blue-600 hover:bg-blue-50 rounded-lg transition-colors"
              >
                <MessageSquare className="w-4 h-4" />
                {showChat ? '隐藏' : 'AI助手'}
                {showChat ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
              </button>
            </div>
            <input
              type="text"
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="输入视频主题，例如：'一个赛博朋克风格的未来侦探故事'..."
              className="w-full px-4 py-3 text-lg border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
              onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && handleCreate()}
            />
          </div>

          {/* AI聊天区域 */}
          {showChat && (
            <div className="border border-gray-200 rounded-xl bg-gray-50 overflow-hidden">
              <div className="p-3 bg-gradient-to-r from-blue-500 to-purple-500 text-white text-sm font-medium flex items-center gap-2">
                <MessageSquare className="w-4 h-4" />
                AI创意助手 - 获取创意建议和内容润色
              </div>
              <div className="h-64 overflow-y-auto p-4 space-y-3">
                {chatMessages.length === 0 ? (
                  <div className="text-center text-gray-500 py-8">
                    <MessageSquare className="w-8 h-8 mx-auto mb-2 opacity-50" />
                    <p className="text-sm">开始对话，例如："给我一个儿童读物的故事"</p>
                  </div>
                ) : (
                  chatMessages.map((msg, idx) => (
                    <div
                      key={idx}
                      className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                    >
                      <div
                        className={`max-w-[80%] rounded-lg px-3 py-2 ${
                          msg.role === 'user'
                            ? 'bg-blue-600 text-white'
                            : 'bg-white text-gray-800 border border-gray-200'
                        }`}
                      >
                        <p className="text-sm whitespace-pre-wrap">{msg.content}</p>
                        {msg.role === 'assistant' && (
                          <button
                            onClick={() => handleUseChatContent(msg.content)}
                            className="mt-2 text-xs text-blue-600 hover:text-blue-800 underline"
                          >
                            使用此内容
                          </button>
                        )}
                      </div>
                    </div>
                  ))
                )}
                {isChatting && (
                  <div className="flex justify-start">
                    <div className="bg-white border border-gray-200 rounded-lg px-3 py-2">
                      <Loader2 className="w-4 h-4 animate-spin text-gray-400" />
                    </div>
                  </div>
                )}
                <div ref={chatEndRef} />
              </div>
              <div className="p-3 border-t border-gray-200 bg-white">
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={chatInput}
                    onChange={(e) => setChatInput(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && handleSendChat()}
                    placeholder="输入你的问题或需求..."
                    className="flex-1 px-3 py-2 text-sm border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                    disabled={isChatting}
                  />
                  <button
                    onClick={handleSendChat}
                    disabled={!chatInput.trim() || isChatting}
                    className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-1"
                  >
                    {isChatting ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : (
                      <Send className="w-4 h-4" />
                    )}
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* 问答对输入区域 */}
          <div className="border-t border-gray-200 pt-4">
            <div className="flex items-center justify-between mb-3">
              <label className="text-sm font-medium text-gray-700">问答对（可选，AI将用于润色优化脚本）</label>
              <button
                onClick={handleAddQA}
                className="px-3 py-1 text-sm bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors flex items-center gap-1"
              >
                <Plus className="w-4 h-4" />
                添加
              </button>
            </div>
            
            <div className="space-y-3 max-h-64 overflow-y-auto">
              {qaPairs.map((qa, index) => (
                <div key={index} className="p-3 bg-gray-50 rounded-lg border border-gray-200">
                  <div className="flex items-start gap-2 mb-2">
                    <span className="text-xs font-medium text-gray-500 mt-2">Q{index + 1}:</span>
                    <input
                      type="text"
                      value={qa.question}
                      onChange={(e) => handleQAChange(index, 'question', e.target.value)}
                      placeholder="问题..."
                      className="flex-1 px-3 py-2 text-sm border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                    />
                    {qaPairs.length > 1 && (
                      <button
                        onClick={() => handleRemoveQA(index)}
                        className="p-1 text-red-500 hover:bg-red-50 rounded"
                      >
                        <X className="w-4 h-4" />
                      </button>
                    )}
                  </div>
                  <div className="flex items-start gap-2">
                    <span className="text-xs font-medium text-gray-500 mt-2">A{index + 1}:</span>
                    <textarea
                      value={qa.answer}
                      onChange={(e) => handleQAChange(index, 'answer', e.target.value)}
                      placeholder="回答..."
                      rows={2}
                      className="flex-1 px-3 py-2 text-sm border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 resize-none"
                    />
                  </div>
                </div>
              ))}
            </div>

            {/* 润色按钮和结果 */}
            {qaPairs.some(qa => qa.question.trim() && qa.answer.trim()) && (
              <div className="mt-3">
                {!showPolished ? (
                  <button
                    onClick={handlePolish}
                    disabled={isPolishing}
                    className="px-4 py-2 bg-gradient-to-r from-purple-600 to-pink-600 text-white rounded-lg hover:from-purple-700 hover:to-pink-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
                  >
                    {isPolishing ? (
                      <>
                        <Loader2 className="animate-spin w-4 h-4" />
                        AI润色中...
                      </>
                    ) : (
                      <>
                        <Sparkles className="w-4 h-4" />
                        AI润色问答对
                      </>
                    )}
                  </button>
                ) : (
                  <div className="space-y-2">
                    <div className="p-3 bg-green-50 border border-green-200 rounded-lg">
                      <div className="flex items-center justify-between mb-2">
                        <span className="text-sm font-medium text-green-800">润色完成！</span>
                        <button
                          onClick={() => setShowPolished(false)}
                          className="text-xs text-green-600 hover:text-green-800"
                        >
                          重新润色
                        </button>
                      </div>
                      <button
                        onClick={handleUsePolished}
                        className="w-full px-3 py-2 bg-green-600 text-white text-sm rounded-lg hover:bg-green-700 transition-colors"
                      >
                        使用润色后的内容
                      </button>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
          
          {/* 开始创作按钮 */}
          <div className="flex justify-end border-t border-gray-200 pt-4">
            <button
              onClick={handleCreate}
              disabled={isLoading || !topic.trim()}
              className="px-8 py-3 bg-blue-600 text-white font-semibold rounded-xl hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
            >
              {isLoading ? (
                <>
                  <Loader2 className="animate-spin w-5 h-5" />
                  创建中...
                </>
              ) : (
                '开始创作'
              )}
            </button>
          </div>
          
          {/* 语音选择 */}
          <div className="flex items-center gap-3">
            <label className="text-sm font-medium text-gray-700 whitespace-nowrap">选择语音：</label>
            <div className="flex-1 flex items-center gap-2">
              <select
                value={selectedVoice}
                onChange={(e) => {
                  const newVoice = e.target.value;
                  setSelectedVoice(newVoice);
                  // 切换语音时停止预览
                  if (audioRef.current) {
                    audioRef.current.pause();
                    setIsPlaying(false);
                    setPreviewingVoice(null);
                  }
                  // 如果切换到非中文语音，清除预览状态
                  if (!newVoice.startsWith('zh-')) {
                    setPreviewingVoice(null);
                  }
                }}
                disabled={loadingVoices}
                className="flex-1 px-4 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white text-gray-900"
              >
                {loadingVoices ? (
                  <option>加载中...</option>
                ) : (
                voices.map((voice) => {
                  const isChinese = voice.locale.startsWith('zh-');
                  const genderText = voice.gender === 'Female' ? '女' : '男';
                  const localeText = isChinese ? '' : ` [${voice.locale}]`;
                  return (
                    <option key={voice.short_name} value={voice.short_name}>
                      {voice.name} ({genderText}){localeText}
                    </option>
                  );
                })
                )}
              </select>
              {selectedVoice && !loadingVoices && selectedVoice.startsWith('zh-') && (
                <button
                  onClick={() => handlePreviewVoice(selectedVoice)}
                  className="px-4 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700 transition-colors flex items-center gap-2 disabled:opacity-50"
                  title="预览语音（仅中文）"
                >
                  {previewingVoice === selectedVoice && isPlaying ? (
                    <>
                      <Pause className="w-4 h-4" />
                      <span className="text-sm">暂停</span>
                    </>
                  ) : (
                    <>
                      <Play className="w-4 h-4" />
                      <span className="text-sm">预览</span>
                    </>
                  )}
                </button>
              )}
            </div>
          </div>
          
          {/* 隐藏的audio元素用于播放预览 */}
          {previewingVoice && (
            <audio
              ref={audioRef}
              src={getVoicePreviewUrl(previewingVoice)}
              onEnded={handleAudioEnded}
              onPause={handleAudioPause}
              onPlay={handleAudioPlay}
              preload="auto"
            />
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 text-left">
          <div className="p-6 bg-white rounded-xl shadow-sm border border-gray-100">
            <h3 className="font-semibold text-lg mb-2 text-blue-600">1. 智能脚本</h3>
            <p className="text-gray-500 text-sm">输入一句话主题，DeepSeek-V3 为您生成分镜脚本与画面描述。</p>
          </div>
          <div className="p-6 bg-white rounded-xl shadow-sm border border-gray-100">
            <h3 className="font-semibold text-lg mb-2 text-purple-600">2. 情感配音</h3>
            <p className="text-gray-500 text-sm">EdgeTTS (微软) 提供的免费高质量语音合成，音色自然流畅。</p>
          </div>
          <div className="p-6 bg-white rounded-xl shadow-sm border border-gray-100">
            <h3 className="font-semibold text-lg mb-2 text-pink-600">3. 自动剪辑</h3>
            <p className="text-gray-500 text-sm">即梦生成高清画面，FFmpeg 自动对齐音画并添加运镜效果。</p>
          </div>
        </div>
      </div>
    </main>
  );
}
