// frontend/lib/api.ts
import axios from 'axios';

const API_BASE_URL = 'http://localhost:8080'; // Adjust if your backend runs elsewhere

export const api = axios.create({
  baseURL: API_BASE_URL,
});

export interface Scene {
  id: number;
  text: string;
  prompt: string;
  duration_estimate: number;
  image_path?: string;
  audio_path?: string;
  video_path?: string;
}

export interface Voice {
  name: string;
  short_name: string;
  gender: string;
  locale: string;
}

export interface QAPair {
  question: string;
  answer: string;
}

export interface Project {
  id: string;
  topic: string;
  status: string;
  voice: string;
  qa_pairs?: QAPair[];
  polished_qa_pairs?: QAPair[];
  scenes: Scene[];
  final_video?: string;
  created_at?: string;
  updated_at?: string;
}

export interface ProjectSummary {
  id: string;
  topic: string;
  status: string;
  voice: string;
  scene_count: number;
  final_video?: string;
  created_at: string;
  updated_at: string;
}

export const getVoices = async () => {
  const res = await api.get<{ voices: Voice[] }>('/voices');
  return res.data.voices;
};

export const getVoicePreviewUrl = (voiceName: string) => {
  return `${API_BASE_URL}/voices/${encodeURIComponent(voiceName)}/preview`;
};

export const listProjects = async () => {
  const res = await api.get<ProjectSummary[]>('/projects');
  return res.data;
};

export const createProject = async (topic: string, voice?: string) => {
  const res = await api.post<Project>('/projects', { topic, voice });
  return res.data;
};

export const generateScript = async (pid: string) => {
  const res = await api.post<Project>(`/projects/${pid}/generate_script`);
  return res.data;
};

export const getProject = async (pid: string) => {
  const res = await api.get<Project>(`/projects/${pid}`);
  return res.data;
};

export const runWorkflow = async (pid: string) => {
  const res = await api.post(`/projects/${pid}/run_workflow`);
  return res.data;
};

export const renderVideo = async (pid: string) => {
  const res = await api.post(`/projects/${pid}/render_video`);
  return res.data;
};

export const replaceImage = async (pid: string, sceneId: number) => {
  const res = await api.post(`/projects/${pid}/scenes/${sceneId}/replace_image`);
  return res.data;
};

export const polishQA = async (topic: string, qaPairs: QAPair[]) => {
  const res = await api.post<{ polished_qa_pairs: QAPair[] }>('/polish-qa', {
    topic,
    qa_pairs: qaPairs
  });
  return res.data.polished_qa_pairs;
};

export const updateQAPairs = async (pid: string, qaPairs: QAPair[]) => {
  const res = await api.put<Project>(`/projects/${pid}/qa-pairs`, qaPairs);
  return res.data;
};

export const updatePolishedQAPairs = async (pid: string, polishedQAPairs: QAPair[]) => {
  const res = await api.put<Project>(`/projects/${pid}/polished-qa-pairs`, polishedQAPairs);
  return res.data;
};

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
}

export const sendChatMessage = async (
  messages: ChatMessage[],
  onChunk: (content: string) => void,
  onComplete: () => void,
  onError: (error: string) => void
) => {
  try {
    const response = await fetch(`${API_BASE_URL}/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ messages }),
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const reader = response.body?.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    if (!reader) {
      throw new Error('No reader available');
    }

    while (true) {
      const { done, value } = await reader.read();
      
      if (done) {
        onComplete();
        break;
      }

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.slice(6));
            if (data.error) {
              onError(data.error);
              return;
            }
            if (data.content) {
              onChunk(data.content);
            }
            if (data.done) {
              onComplete();
              return;
            }
          } catch (e) {
            console.error('Failed to parse SSE data:', e);
          }
        }
      }
    }
  } catch (error) {
    onError(error instanceof Error ? error.message : 'Unknown error');
  }
};

