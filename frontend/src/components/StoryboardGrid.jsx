import { useState } from 'react';
import { ArrowDown, ArrowUp, Image as ImageIcon, RefreshCw, Sparkles, Video, Volume2 } from 'lucide-react';
import { api, mediaUrl } from '../api';
import { playClickSound, playHoverSound } from '../sound';
import { LimeArrowPill } from './Buttons';

export function StoryboardGrid({
  jobId,
  provider,
  storyboard,
  setStoryboard,
  options,
  scenePreviews,
  setScenePreviews,
  rendering,
  onRender,
}) {
  const [busyScene, setBusyScene] = useState({});
  const [sceneErr, setSceneErr] = useState({});

  const totalWords = storyboard.scenes.reduce(
    (sum, s) => sum + s.narration.trim().split(/\s+/).filter(Boolean).length,
    0,
  );
  const estSeconds = Math.round((totalWords / 2.45) + storyboard.scenes.length * 0.25);

  function updateScene(idx, patch) {
    setStoryboard((prev) => {
      const next = [...prev.scenes];
      next[idx] = { ...next[idx], ...patch };
      return { ...prev, scenes: next };
    });
  }

  function moveScene(idx, dir) {
    const target = idx + dir;
    if (target < 0 || target >= storyboard.scenes.length) return;
    setStoryboard((prev) => {
      const next = [...prev.scenes];
      [next[idx], next[target]] = [next[target], next[idx]];
      return {
        ...prev,
        scenes: next.map((s, i) => ({ ...s, scene_number: i + 1 })),
      };
    });
  }

  async function handlePreviewVisual(scene) {
    if (!jobId) return;
    const key = `vis_${scene.scene_number}`;
    setBusyScene((p) => ({ ...p, [key]: true }));
    setSceneErr((p) => ({ ...p, [scene.scene_number]: '' }));
    try {
      const currentSeed = scenePreviews[scene.scene_number]?.seedOffset || 0;
      const nextSeed = currentSeed + 1;
      const res = await api.previewSceneVisual(jobId, scene.scene_number, {
        visual_prompt: scene.visual_prompt,
        stock_query: scene.stock_query,
        visual_style_guide: storyboard.visual_style_guide,
        media_type: options.visual_mode === 'ai_image' ? 'image' : options.visual_mode === 'stock_video' ? 'video' : scene.media_type,
        aspect_ratio: options.aspect_ratio,
        quality: options.quality,
        seed_offset: nextSeed,
      });
      setScenePreviews((p) => ({
        ...p,
        [scene.scene_number]: {
          ...(p[scene.scene_number] || {}),
          visualUrl: mediaUrl(res.url),
          isVideo: res.is_video,
          attribution: res.attribution,
          seedOffset: nextSeed,
        },
      }));
    } catch (e) {
      setSceneErr((p) => ({ ...p, [scene.scene_number]: e.message }));
    } finally {
      setBusyScene((p) => ({ ...p, [key]: false }));
    }
  }

  async function handlePreviewAudio(scene) {
    if (!jobId) return;
    const key = `aud_${scene.scene_number}`;
    setBusyScene((p) => ({ ...p, [key]: true }));
    setSceneErr((p) => ({ ...p, [scene.scene_number]: '' }));
    try {
      const res = await api.previewSceneAudio(jobId, scene.scene_number, {
        narration: scene.narration,
        voice: options.voice,
      });
      setScenePreviews((p) => ({
        ...p,
        [scene.scene_number]: {
          ...(p[scene.scene_number] || {}),
          audioUrl: mediaUrl(res.url),
          duration: res.duration,
        },
      }));
    } catch (e) {
      setSceneErr((p) => ({ ...p, [scene.scene_number]: e.message }));
    } finally {
      setBusyScene((p) => ({ ...p, [key]: false }));
    }
  }

  return (
    <section className="mt-8 rounded-[26px] border border-[#E6E8EC] bg-white clay-surface p-6 sm:p-8">
      {/* Header + Style Guide */}
      <div className="flex flex-wrap items-start justify-between gap-4 pb-6 border-b border-[#F1F2F4]">
        <div className="flex-1 min-w-[260px]">
          <span className="font-mono-tech text-[11px] uppercase tracking-wider text-[#6D7278]">
            Stage 02 · Review &amp; Customize Storyboard
          </span>
          <input
            type="text"
            value={storyboard.title}
            onChange={(e) => setStoryboard((p) => ({ ...p, title: e.target.value }))}
            className="block w-full text-xl sm:text-2xl font-bold tracking-tight mt-1 bg-transparent border-b border-transparent focus:border-[#0E0F0E] focus:outline-none"
          />
          <div className="mt-2 flex items-center gap-2">
            <span className="text-[11px] font-semibold text-[#6D7278] uppercase">Style Lock:</span>
            <input
              type="text"
              value={storyboard.visual_style_guide}
              onChange={(e) => setStoryboard((p) => ({ ...p, visual_style_guide: e.target.value }))}
              className="flex-1 text-xs bg-[#F5F6F7] rounded-full px-3 py-1 border border-[#E6E8EC] focus:outline-none focus:border-[#0E0F0E]"
            />
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {provider && (
            <span className="px-3 py-1.5 rounded-full text-[11px] font-mono-tech bg-[#F5F6F7] border border-[#E6E8EC] text-[#4B5056]">
              AI: {provider}
            </span>
          )}
          <div
            className={`px-3.5 py-1.5 rounded-full text-xs font-mono-tech font-medium border ${
              estSeconds >= 15 && estSeconds <= 32
                ? 'bg-[#F2F4F7] border-[#D7DCE2] text-[#0E0F0E]'
                : 'bg-amber-50 border-amber-200 text-amber-800'
            }`}
          >
            {totalWords} words · est. ~{estSeconds}s
          </div>
        </div>
      </div>

      {/* Scene Cards */}
      <div className="space-y-5 mt-6">
        {storyboard.scenes.map((scene, idx) => {
          const prev = scenePreviews[scene.scene_number] || {};
          const visBusy = !!busyScene[`vis_${scene.scene_number}`];
          const audBusy = !!busyScene[`aud_${scene.scene_number}`];

          return (
            <div
              key={scene.scene_number}
              className="rounded-[22px] border border-[#E6E8EC] bg-[#FAFAFB] clay-soft p-5 grid grid-cols-1 lg:grid-cols-12 gap-5"
            >
              {/* Controls + Script */}
              <div className="lg:col-span-7 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-mono-tech text-xs font-semibold px-3 py-1 rounded-full bg-[#C1F261] text-[#0E0F0E]">
                      SCENE {String(scene.scene_number).padStart(2, '0')}
                    </span>
                    <button
                      type="button"
                      onClick={() =>
                        updateScene(idx, {
                          media_type: scene.media_type === 'image' ? 'video' : 'image',
                        })
                      }
                      className="inline-flex items-center gap-1.5 text-xs font-medium px-3 py-1 rounded-full bg-white border border-[#E6E8EC] hover:border-[#0E0F0E] cursor-pointer"
                    >
                      {scene.media_type === 'video' ? (
                        <>
                          <Video className="w-3.5 h-3.5" /> Stock Video
                        </>
                      ) : (
                        <>
                          <ImageIcon className="w-3.5 h-3.5" /> AI Image
                        </>
                      )}
                    </button>

                    <select
                      value={scene.camera_motion}
                      onChange={(e) => updateScene(idx, { camera_motion: e.target.value })}
                      className="text-xs bg-white border border-[#E6E8EC] rounded-full px-3 py-1 font-medium"
                    >
                      <option value="zoom_in">Zoom In</option>
                      <option value="zoom_out">Zoom Out</option>
                      <option value="pan_left">Pan Left</option>
                      <option value="pan_right">Pan Right</option>
                      <option value="static">Static</option>
                    </select>
                  </div>

                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      onClick={() => moveScene(idx, -1)}
                      disabled={idx === 0}
                      className="p-1.5 rounded-full bg-white border border-[#E6E8EC] disabled:opacity-30 cursor-pointer"
                      title="Move up"
                    >
                      <ArrowUp className="w-3.5 h-3.5" />
                    </button>
                    <button
                      type="button"
                      onClick={() => moveScene(idx, 1)}
                      disabled={idx === storyboard.scenes.length - 1}
                      className="p-1.5 rounded-full bg-white border border-[#E6E8EC] disabled:opacity-30 cursor-pointer"
                      title="Move down"
                    >
                      <ArrowDown className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>

                <div>
                  <div className="flex justify-between text-[11px] font-semibold text-[#6D7278] mb-1">
                    <span>Narration Voiceover</span>
                    <span className="font-mono-tech">
                      {scene.narration.trim().split(/\s+/).filter(Boolean).length} words
                      {prev.duration ? ` · ${prev.duration}s measured` : ''}
                    </span>
                  </div>
                  <textarea
                    rows={2}
                    value={scene.narration}
                    onChange={(e) => updateScene(idx, { narration: e.target.value })}
                    className="w-full rounded-xl bg-white border border-[#E6E8EC] focus:border-[#0E0F0E] focus:outline-none px-3.5 py-2.5 text-sm"
                  />
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[11px] font-semibold text-[#6D7278] mb-1">
                      Visual Prompt (AI Art)
                    </label>
                    <textarea
                      rows={2}
                      value={scene.visual_prompt}
                      onChange={(e) => updateScene(idx, { visual_prompt: e.target.value })}
                      className="w-full rounded-xl bg-white border border-[#E6E8EC] focus:border-[#0E0F0E] focus:outline-none px-3 py-2 text-xs"
                    />
                  </div>
                  <div className="space-y-2">
                    <div>
                      <label className="block text-[11px] font-semibold text-[#6D7278] mb-1">
                        Stock Search Query
                      </label>
                      <input
                        type="text"
                        value={scene.stock_query}
                        onChange={(e) => updateScene(idx, { stock_query: e.target.value })}
                        className="w-full rounded-xl bg-white border border-[#E6E8EC] px-3 py-1.5 text-xs"
                      />
                    </div>
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-1.5">
                      <input
                        type="text"
                        value={scene.chapter_label || ''}
                        onChange={(e) => updateScene(idx, { chapter_label: e.target.value })}
                        placeholder="Badge"
                        className="rounded-xl bg-white border border-[#E6E8EC] px-2.5 py-1.5 text-[11px]"
                        title="Chapter pill text"
                      />
                      <input
                        type="text"
                        value={scene.callout_stat || ''}
                        onChange={(e) => updateScene(idx, { callout_stat: e.target.value || null })}
                        placeholder="Stat (400°C)"
                        className="rounded-xl bg-white border border-[#E6E8EC] px-2.5 py-1.5 text-[11px]"
                        title="Animated stat callout"
                      />
                      <input
                        type="text"
                        value={scene.callout_label || ''}
                        onChange={(e) => updateScene(idx, { callout_label: e.target.value || null })}
                        placeholder="Label"
                        className="rounded-xl bg-white border border-[#E6E8EC] px-2.5 py-1.5 text-[11px]"
                        title="Stat label"
                      />
                    </div>
                  </div>
                </div>

                {/* Inline Preview Actions */}
                <div className="flex flex-wrap items-center gap-2 pt-1">
                  <button
                    type="button"
                    onMouseEnter={playHoverSound}
                    onClick={() => {
                      playClickSound();
                      handlePreviewVisual(scene);
                    }}
                    disabled={visBusy || !jobId}
                    className="inline-flex items-center gap-1.5 text-xs font-semibold px-3.5 py-1.5 rounded-full bg-white border border-[#E6E8EC] hover:border-[#0E0F0E] cursor-pointer disabled:opacity-50"
                  >
                    <RefreshCw className={`w-3.5 h-3.5 ${visBusy ? 'animate-spin' : ''}`} />
                    {prev.visualUrl ? 'Regenerate Visual' : 'Preview Visual'}
                  </button>
                  <button
                    type="button"
                    onMouseEnter={playHoverSound}
                    onClick={() => {
                      playClickSound();
                      handlePreviewAudio(scene);
                    }}
                    disabled={audBusy || !jobId}
                    className="inline-flex items-center gap-1.5 text-xs font-semibold px-3.5 py-1.5 rounded-full bg-white border border-[#E6E8EC] hover:border-[#0E0F0E] cursor-pointer disabled:opacity-50"
                  >
                    <Volume2 className="w-3.5 h-3.5" />
                    {audBusy ? 'Synthesizing...' : 'Preview Voice'}
                  </button>
                  {prev.audioUrl && (
                    <audio controls src={prev.audioUrl} className="h-8 w-full sm:w-auto sm:max-w-[210px]" />
                  )}
                </div>

                {sceneErr[scene.scene_number] && (
                  <div className="text-xs text-red-600">{sceneErr[scene.scene_number]}</div>
                )}
              </div>

              {/* Right Preview Stage */}
              <div className="lg:col-span-5 flex flex-col justify-between">
                <div className="rounded-[18px] bg-[#E8ECEF] overflow-hidden aspect-video relative flex items-center justify-center border border-[#DFE3E8]">
                  {prev.visualUrl ? (
                    prev.isVideo ? (
                      <video
                        src={prev.visualUrl}
                        autoPlay
                        loop
                        muted
                        playsInline
                        className="w-full h-full object-cover"
                      />
                    ) : (
                      <img
                        src={prev.visualUrl}
                        alt={`Scene ${scene.scene_number}`}
                        className="w-full h-full object-cover"
                      />
                    )
                  ) : (
                    <div className="text-center px-4">
                      <Sparkles className="w-6 h-6 text-[#6D7278] mx-auto mb-1.5" />
                      <div className="text-xs font-medium text-[#6D7278]">
                        Click &ldquo;Preview Visual&rdquo; or render directly
                      </div>
                    </div>
                  )}
                  {scene.chapter_label && (
                    <span className="absolute top-2.5 left-2.5 px-2.5 py-1 rounded-full bg-[#0E0F0E]/80 text-white text-[10px] font-semibold tracking-wider uppercase">
                      {scene.chapter_label}
                    </span>
                  )}
                  {scene.callout_stat && (
                    <span className="absolute top-2.5 right-2.5 px-2.5 py-1 rounded-xl bg-[#0E0F0E]/85 text-[#C1F261] text-xs font-bold">
                      {scene.callout_stat}
                    </span>
                  )}
                </div>
                {prev.attribution && (
                  <div className="text-[11px] text-[#6D7278] mt-1.5 truncate">{prev.attribution}</div>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Bottom Render Bar */}
      <div className="mt-7 pt-5 border-t border-[#F1F2F4] flex flex-wrap items-center justify-between gap-4">
        <div className="text-xs text-[#6D7278]">
          Exact visual timing will lock automatically to each scene&apos;s synthesized MP3 duration.
        </div>
        <LimeArrowPill onClick={onRender} disabled={rendering}>
          {rendering ? 'Rendering MP4...' : 'Render Final MP4'}
        </LimeArrowPill>
      </div>
    </section>
  );
}
