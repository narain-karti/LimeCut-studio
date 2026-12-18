import { useRef, useState } from 'react';
import { Film, Music, Play, Sliders, Sparkles, Upload, Volume2 } from 'lucide-react';
import { api, mediaUrl } from '../api';
import { playClickSound, playHoverSound } from '../sound';
import { LimeArrowPill } from './Buttons';

const STARTER_TOPICS = [
  'How deep-sea hydrothermal vents sustain alien life without sunlight',
  'How coffee actually tricks your brain into feeling awake',
  'The mystery of the lost Library of Alexandria and what survived',
  'Why Saturn is slowly losing its iconic icy rings',
];

export function BriefForm({
  topic,
  setTopic,
  sceneCount,
  setSceneCount,
  options,
  setOptions,
  styleHint,
  setStyleHint,
  voices,
  bgmCatalog,
  jamendoEnabled,
  loadingStoryboard,
  onGenerate,
  onLoadTemplate,
}) {
  const [showFxDrawer, setShowFxDrawer] = useState(true);
  const [previewAudioUrl, setPreviewAudioUrl] = useState('');
  const [previewingVoice, setPreviewingVoice] = useState(false);
  const [jamendoQuery, setJamendoQuery] = useState('');
  const [jamendoTracks, setJamendoTracks] = useState([]);
  const [uploadingBgm, setUploadingBgm] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const fileInputRef = useRef(null);
  const audioRef = useRef(null);

  async function handleVoiceTest() {
    setPreviewingVoice(true);
    setErrorMsg('');
    try {
      const res = await api.previewVoice(options.voice);
      setPreviewAudioUrl(mediaUrl(`${res.url}?t=${Date.now()}`));
      setTimeout(() => audioRef.current?.play().catch(() => {}), 60);
    } catch (e) {
      setErrorMsg(e.message);
    } finally {
      setPreviewingVoice(false);
    }
  }

  async function handleBgmUpload(ev) {
    const file = ev.target.files?.[0];
    if (!file) return;
    setUploadingBgm(true);
    setErrorMsg('');
    try {
      const res = await api.uploadBgm(file);
      setOptions((prev) => ({
        ...prev,
        bgm_mood: 'custom',
        bgm_custom_path: res.path,
        bgm_jamendo_url: null,
        bgm_attribution: `Music: ${res.filename}`,
      }));
    } catch (e) {
      setErrorMsg(e.message);
    } finally {
      setUploadingBgm(false);
    }
  }

  async function handleJamendoSearch() {
    if (!jamendoQuery.trim()) return;
    setErrorMsg('');
    try {
      const res = await api.bgmOptions(jamendoQuery.trim());
      setJamendoTracks(res.jamendo || []);
    } catch (e) {
      setErrorMsg(e.message);
    }
  }

  return (
    <section className="rounded-[26px] border border-[#E6E8EC] bg-white clay-surface p-6 sm:p-8">
      <div className="flex flex-wrap items-center justify-between gap-4 pb-5 border-b border-[#F1F2F4]">
        <div>
          <span className="font-mono-tech text-[11px] uppercase tracking-wider text-[#6D7278]">
            Stage 01 · Creative Brief
          </span>
          <h2 className="text-xl sm:text-2xl font-bold tracking-tight mt-1">
            Describe your short video
          </h2>
        </div>
      </div>

      {/* Topic Prompt */}
      <div className="mt-5">
        <label className="block text-xs font-semibold uppercase tracking-wider text-[#6D7278] mb-2">
          Topic or Story Prompt
        </label>
        <textarea
          rows={3}
          value={topic}
          onChange={(e) => setTopic(e.target.value)}
          placeholder="e.g., How deep-sea hydrothermal vents power ecosystems without sunlight..."
          className="w-full rounded-2xl bg-[#F5F6F7] clay-inset border border-[#E6E8EC] focus:border-[#0E0F0E] focus:bg-white focus:outline-none px-4 py-3.5 text-sm text-[#0E0F0E] placeholder:text-[#9CA0A6] transition"
        />

        <div className="flex flex-wrap gap-2 mt-3">
          {STARTER_TOPICS.map((item) => (
            <button
              key={item}
              type="button"
              onMouseEnter={playHoverSound}
              onClick={() => {
                playClickSound();
                setTopic(item);
              }}
              className="text-xs px-3 py-1.5 rounded-full bg-[#F5F6F7] hover:bg-[#ECEFF3] border border-[#E6E8EC] hover:border-[#0E0F0E] text-[#4B5056] hover:text-[#0E0F0E] transition cursor-pointer"
            >
              {item.length > 52 ? `${item.slice(0, 52)}...` : item}
            </button>
          ))}
        </div>
      </div>

      {/* Core Selectors */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mt-6">
        {/* Scene Count */}
        <div className="rounded-2xl bg-[#F5F6F7] clay-soft p-3.5 border border-[#ECEEF1]">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6D7278]">
            Scenes (15–30s)
          </div>
          <div className="grid grid-cols-3 gap-1.5 mt-2">
            {[3, 4, 5].map((cnt) => (
              <button
                key={cnt}
                type="button"
                onMouseEnter={playHoverSound}
                onClick={() => {
                  playClickSound();
                  setSceneCount(cnt);
                }}
                className={`py-2 rounded-xl text-xs font-semibold transition cursor-pointer ${
                  sceneCount === cnt
                    ? 'bg-[#0E0F0E] text-[#C1F261]'
                    : 'bg-white text-[#6D7278] hover:text-[#0E0F0E]'
                }`}
              >
                {cnt} Scenes
              </button>
            ))}
          </div>
        </div>

        {/* Aspect Ratio */}
        <div className="rounded-2xl bg-[#F5F6F7] clay-soft p-3.5 border border-[#ECEEF1]">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6D7278]">
            Format &amp; Ratio
          </div>
          <div className="grid grid-cols-2 gap-1.5 mt-2">
            {[
              { id: '16:9', label: '16:9 Wide' },
              { id: '9:16', label: '9:16 Short' },
            ].map((r) => (
              <button
                key={r.id}
                type="button"
                onMouseEnter={playHoverSound}
                onClick={() => {
                  playClickSound();
                  setOptions((prev) => ({ ...prev, aspect_ratio: r.id }));
                }}
                className={`py-2 rounded-xl text-xs font-semibold transition cursor-pointer ${
                  options.aspect_ratio === r.id
                    ? 'bg-[#0E0F0E] text-[#C1F261]'
                    : 'bg-white text-[#6D7278] hover:text-[#0E0F0E]'
                }`}
              >
                {r.label}
              </button>
            ))}
          </div>
        </div>

        {/* Visual Source Mode */}
        <div className="rounded-2xl bg-[#F5F6F7] clay-soft p-3.5 border border-[#ECEEF1]">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6D7278]">
            Visual Source
          </div>
          <div className="grid grid-cols-3 gap-1 mt-2">
            {[
              { id: 'hybrid', label: 'Hybrid' },
              { id: 'ai_image', label: 'AI Art' },
              { id: 'stock_video', label: 'Stock' },
            ].map((m) => (
              <button
                key={m.id}
                type="button"
                onMouseEnter={playHoverSound}
                onClick={() => {
                  playClickSound();
                  setOptions((prev) => ({ ...prev, visual_mode: m.id }));
                }}
                className={`py-2 rounded-xl text-xs font-semibold transition cursor-pointer ${
                  options.visual_mode === m.id
                    ? 'bg-[#0E0F0E] text-[#C1F261]'
                    : 'bg-white text-[#6D7278] hover:text-[#0E0F0E]'
                }`}
              >
                {m.label}
              </button>
            ))}
          </div>
        </div>

        {/* Narrator Voice */}
        <div className="rounded-2xl bg-[#F5F6F7] clay-soft p-3.5 border border-[#ECEEF1]">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-[#6D7278]">
              Narrator Voice
            </span>
            <button
              type="button"
              onClick={handleVoiceTest}
              disabled={previewingVoice}
              className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#0E0F0E] hover:underline cursor-pointer"
            >
              <Play className="w-3 h-3" />
              {previewingVoice ? 'Loading...' : 'Test'}
            </button>
          </div>
          <select
            value={options.voice}
            onChange={(e) => setOptions((prev) => ({ ...prev, voice: e.target.value }))}
            className="w-full mt-2 rounded-xl bg-white border border-[#E6E8EC] px-3 py-2 text-xs font-medium text-[#0E0F0E] focus:outline-none"
          >
            {voices.map((v) => (
              <option key={v.id} value={v.id}>
                {v.label}
              </option>
            ))}
          </select>
          {previewAudioUrl && <audio ref={audioRef} src={previewAudioUrl} className="hidden" />}
        </div>
      </div>

      {/* Motion Graphics & Audio Mastering Drawer */}
      <div className="mt-5 rounded-2xl border border-[#E6E8EC] bg-[#FAFAFB] overflow-hidden">
        <button
          type="button"
          onClick={() => setShowFxDrawer((v) => !v)}
          className="w-full flex items-center justify-between px-4 py-3 text-left cursor-pointer hover:bg-[#F3F5F7] transition"
        >
          <span className="inline-flex items-center gap-2 text-xs font-semibold text-[#0E0F0E]">
            <Sliders className="w-4 h-4" />
            Motion Graphics, Captions &amp; BGM Auto-Ducking Controls
          </span>
          <span className="font-mono-tech text-[11px] text-[#6D7278]">
            {showFxDrawer ? 'Hide ▲' : 'Customize ▼'}
          </span>
        </button>

        {showFxDrawer && (
          <div className="px-4 pb-4 pt-2 border-t border-[#ECEEF1] grid grid-cols-1 md:grid-cols-3 gap-4">
            {/* Motion Preset & Transition */}
            <div className="space-y-3">
              <div>
                <label className="block text-[11px] font-semibold text-[#6D7278] mb-1">
                  Motion Graphics Preset
                </label>
                <select
                  value={options.motion_preset}
                  onChange={(e) => setOptions((p) => ({ ...p, motion_preset: e.target.value }))}
                  className="w-full rounded-xl bg-white border border-[#E6E8EC] px-3 py-2 text-xs font-medium"
                >
                  <option value="kinetic_shorts">Kinetic Shorts (Titles + Stat Badges + Word Pop)</option>
                  <option value="minimal_editorial">Minimal Editorial (Clean Pill + Lime Bar)</option>
                  <option value="clean_cinema">Clean Cinema (Subtle Captions Only)</option>
                </select>
              </div>
              <div>
                <label className="block text-[11px] font-semibold text-[#6D7278] mb-1">
                  Scene Transition
                </label>
                <select
                  value={options.transition}
                  onChange={(e) => setOptions((p) => ({ ...p, transition: e.target.value }))}
                  className="w-full rounded-xl bg-white border border-[#E6E8EC] px-3 py-2 text-xs font-medium"
                >
                  <option value="crossfade">Smooth Crossfade</option>
                  <option value="cinema_mix">Cinema VFX Mix</option>
                  <option value="slide">Editorial Slide</option>
                  <option value="fade_black">Dip to Black</option>
                </select>
              </div>
              <div>
                <label className="block text-[11px] font-semibold text-[#6D7278] mb-1">
                  Output Resolution
                </label>
                <div className="grid grid-cols-3 gap-1.5">
                  {[
                    { id: '480p', label: '480p' },
                    { id: '720p', label: '720p HD' },
                    { id: '1080p', label: '1080p FHD' },
                  ].map((q) => (
                    <button
                      key={q.id}
                      type="button"
                      onMouseEnter={playHoverSound}
                      onClick={() => {
                        playClickSound();
                        setOptions((p) => ({ ...p, quality: q.id }));
                      }}
                      className={`py-1.5 rounded-xl text-xs font-semibold transition cursor-pointer ${
                        options.quality === q.id
                          ? 'bg-[#0E0F0E] text-[#C1F261]'
                          : 'bg-white border border-[#E6E8EC] text-[#6D7278] hover:text-[#0E0F0E]'
                      }`}
                    >
                      {q.label}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            {/* Captions, SFX & Style Hint */}
            <div className="space-y-3">
              <div>
                <label className="block text-[11px] font-semibold text-[#6D7278] mb-1">
                  Visual Style Lock (optional)
                </label>
                <input
                  type="text"
                  value={styleHint}
                  onChange={(e) => setStyleHint(e.target.value)}
                  placeholder="e.g., moody cinematic documentary, warm amber"
                  className="w-full rounded-xl bg-white border border-[#E6E8EC] px-3 py-2 text-xs"
                />
              </div>
              <div className="flex flex-wrap gap-3 pt-1">
                <label className="inline-flex items-center gap-2 text-xs font-medium cursor-pointer">
                  <input
                    type="checkbox"
                    checked={options.captions_enabled}
                    onChange={(e) => setOptions((p) => ({ ...p, captions_enabled: e.target.checked }))}
                    className="accent-[#0E0F0E] w-4 h-4"
                  />
                  Word-Pop Captions + .SRT
                </label>
                <label className="inline-flex items-center gap-2 text-xs font-medium cursor-pointer">
                  <input
                    type="checkbox"
                    checked={options.sfx_enabled}
                    onChange={(e) => setOptions((p) => ({ ...p, sfx_enabled: e.target.checked }))}
                    className="accent-[#0E0F0E] w-4 h-4"
                  />
                  Transition Whoosh SFX
                </label>
              </div>
            </div>

            {/* BGM Mood, Upload & Ducking Volume */}
            <div className="space-y-3">
              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="text-[11px] font-semibold text-[#6D7278] inline-flex items-center gap-1">
                    <Music className="w-3.5 h-3.5" /> Background Music (Auto-Ducked)
                  </label>
                  <button
                    type="button"
                    onClick={() => fileInputRef.current?.click()}
                    disabled={uploadingBgm}
                    className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#0E0F0E] hover:underline cursor-pointer"
                  >
                    <Upload className="w-3 h-3" />
                    {uploadingBgm ? 'Uploading...' : 'Upload MP3'}
                  </button>
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept=".mp3,.wav,.m4a,.ogg"
                    onChange={handleBgmUpload}
                    className="hidden"
                  />
                </div>
                <select
                  value={options.bgm_mood}
                  onChange={(e) =>
                    setOptions((p) => ({
                      ...p,
                      bgm_mood: e.target.value,
                      bgm_custom_path: e.target.value === 'custom' ? p.bgm_custom_path : null,
                      bgm_jamendo_url: null,
                    }))
                  }
                  className="w-full rounded-xl bg-white border border-[#E6E8EC] px-3 py-2 text-xs font-medium"
                >
                  {bgmCatalog.map((b) => (
                    <option key={b.id} value={b.id}>
                      {b.label}
                    </option>
                  ))}
                  {options.bgm_custom_path && (
                    <option value="custom">{options.bgm_attribution || 'Custom Uploaded Track'}</option>
                  )}
                </select>
              </div>

              <div className="flex items-center gap-3">
                <Volume2 className="w-4 h-4 text-[#6D7278] shrink-0" />
                <input
                  type="range"
                  min={0}
                  max={0.45}
                  step={0.02}
                  value={options.bgm_volume}
                  onChange={(e) => setOptions((p) => ({ ...p, bgm_volume: Number(e.target.value) }))}
                  className="w-full accent-[#0E0F0E]"
                />
                <span className="font-mono-tech text-[11px] text-[#6D7278] w-10 text-right">
                  {Math.round(options.bgm_volume * 100)}%
                </span>
              </div>

              {jamendoEnabled && (
                <div className="flex gap-1.5">
                  <input
                    type="text"
                    value={jamendoQuery}
                    onChange={(e) => setJamendoQuery(e.target.value)}
                    placeholder="Search Jamendo CC music..."
                    className="flex-1 rounded-xl bg-white border border-[#E6E8EC] px-2.5 py-1.5 text-xs"
                  />
                  <button
                    type="button"
                    onClick={handleJamendoSearch}
                    className="px-3 py-1.5 rounded-xl bg-[#0E0F0E] text-white text-xs cursor-pointer"
                  >
                    Find
                  </button>
                </div>
              )}
              {jamendoTracks.length > 0 && (
                <div className="max-h-24 overflow-y-auto space-y-1 text-xs">
                  {jamendoTracks.map((t) => (
                    <button
                      key={t.id}
                      type="button"
                      onClick={() =>
                        setOptions((p) => ({
                          ...p,
                          bgm_mood: 'custom',
                          bgm_jamendo_url: t.download_url,
                          bgm_attribution: `Music: ${t.name} by ${t.artist} (Jamendo CC)`,
                        }))
                      }
                      className="w-full text-left px-2 py-1 rounded bg-white hover:bg-[#F1FCDB] border border-[#E6E8EC] truncate cursor-pointer"
                    >
                      {t.name} — {t.artist}
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {errorMsg && (
        <div className="mt-4 rounded-xl bg-red-50 border border-red-200 px-4 py-2.5 text-xs text-red-700">
          {errorMsg}
        </div>
      )}

      <div className="mt-6 flex flex-wrap items-center justify-between gap-4">
        <button
          type="button"
          onClick={onLoadTemplate}
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#6D7278] hover:text-[#0E0F0E] underline underline-offset-4 cursor-pointer"
        >
          <Film className="w-3.5 h-3.5" />
          Load Sample Storyboard (Test Without LLM)
        </button>

        <LimeArrowPill onClick={onGenerate} disabled={loadingStoryboard || topic.trim().length < 3}>
          <span className="inline-flex items-center gap-1.5">
            <Sparkles className="w-4 h-4" />
            {loadingStoryboard ? 'Generating Script...' : 'Generate Storyboard'}
          </span>
        </LimeArrowPill>
      </div>
    </section>
  );
}
