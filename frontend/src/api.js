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
  let closed = false;
  let seenCount = 0;
  let pollTimer = null;
  let pollFailures = 0;

  function dispatch(ev) {
    seenCount += 1;
    onEvent(ev);
    if (ev.type === 'complete' || ev.type === 'error') {
      cleanup();
    }
  }

  function cleanup() {
    closed = true;
    if (pollTimer) {
      clearTimeout(pollTimer);
      pollTimer = null;
    }
    es.close();
  }

  async function pollFallback() {
    if (closed) return;
    try {
      const state = await requestJson(`/api/jobs/${encodeURIComponent(jobId)}`);
      pollFailures = 0;
      const evs = state.events || [];
      while (seenCount < evs.length && !closed) {
        dispatch(evs[seenCount]);
      }
      if (!closed && state.status === 'complete' && state.video) {
        dispatch({ type: 'complete', video: state.video });
      } else if (!closed && state.status === 'error') {
        dispatch({ type: 'error', message: state.error || 'Render failed.' });
      } else if (!closed) {
        pollTimer = setTimeout(pollFallback, 2500);
      }
    } catch (err) {
      pollFailures += 1;
      if (pollFailures >= 5 && !closed) {
        cleanup();
        if (onError) onError(err?.message);
      } else if (!closed) {
        pollTimer = setTimeout(pollFallback, 3000);
      }
    }
  }

  const es = new EventSource(`${API_BASE}/api/jobs/${jobId}/events`);
  es.onmessage = (ev) => {
    try {
      const parsed = JSON.parse(ev.data);
      dispatch(parsed);
    } catch {
      // ignore keepalive / malformed chunk
    }
  };
  es.onerror = () => {
    es.close();
    if (!closed && !pollTimer) {
      pollTimer = setTimeout(pollFallback, 1500);
    }
  };
  return cleanup;
}
