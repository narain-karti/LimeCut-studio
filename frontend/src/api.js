/** Typed REST, media URL, and SSE API helpers for LimeCut Studio. */

export const API_BASE = (import.meta.env.VITE_API_BASE || '').replace(/\/+$/, '');

export function mediaUrl(path) {
  if (!path) return '';
  if (path.startsWith('http://') || path.startsWith('https://')) return path;
  return `${API_BASE}${path}`;
}

async function requestJson(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, options);
  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { detail: text };
  }
  if (!res.ok) {
    throw new Error(data?.detail || `Request failed (${res.status})`);
  }
  return data;
}

export const api = {
  health: () => requestJson('/api/health'),
  voices: () => requestJson('/api/voices'),
  previewVoice: (voice, text) =>
    requestJson('/api/voices/preview', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ voice, text }),
    }),
  bgmOptions: (q = '') =>
    requestJson(`/api/bgm${q ? `?q=${encodeURIComponent(q)}` : ''}`),
  uploadBgm: (file) => {
    const fd = new FormData();
    fd.append('file', file);
    return requestJson('/api/bgm/upload', { method: 'POST', body: fd });
  },
  generateStoryboard: (payload) =>
    requestJson('/api/storyboard', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  registerDraft: (payload) =>
    requestJson('/api/storyboard/from-draft', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  previewSceneVisual: (jobId, sceneNumber, payload) =>
    requestJson(`/api/jobs/${jobId}/scene/${sceneNumber}/preview-visual`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  previewSceneAudio: (jobId, sceneNumber, payload) =>
    requestJson(`/api/jobs/${jobId}/scene/${sceneNumber}/preview-audio`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  startRender: (jobId, payload) =>
    requestJson(`/api/jobs/${jobId}/render`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  cancelRender: (jobId) =>
    requestJson(`/api/jobs/${jobId}/cancel`, { method: 'POST' }),
  samples: () => requestJson('/api/samples'),
  videos: () => requestJson('/api/videos'),
  deleteVideo: (id) =>
    requestJson(`/api/videos/${encodeURIComponent(id)}`, { method: 'DELETE' }),
};

export function subscribeJobEvents(jobId, onEvent, onError) {
  const es = new EventSource(`${API_BASE}/api/jobs/${jobId}/events`);
  es.onmessage = (ev) => {
    try {
      const parsed = JSON.parse(ev.data);
      onEvent(parsed);
      if (parsed.type === 'complete' || parsed.type === 'error') {
        es.close();
      }
    } catch {
      // ignore keepalive / malformed chunk
    }
  };
  es.onerror = () => {
    if (onError) onError();
    es.close();
  };
  return () => es.close();
}
