import { useEffect, useRef, useState } from 'react';
import { api, subscribeJobEvents } from '../api';
import { BriefForm } from '../components/BriefForm';
import { ProgressStepper } from '../components/ProgressStepper';
import { StoryboardGrid } from '../components/StoryboardGrid';
import { VideoPlayer } from '../components/VideoPlayer';
import { playSuccessSound } from '../sound';

const OFFLINE_TEMPLATE_STORYBOARD = {
  title: 'The Secret Life of Deep Ocean Vents',
  visual_style_guide: 'Dramatic dark abyssal documentary lighting with glowing bioluminescent accents',
  suggested_bgm_mood: 'cinematic_ambient',
  scenes: [
    {
      scene_number: 1,
      narration: 'Two miles beneath the ocean, sunlight never reaches the freezing seafloor.',
      visual_prompt: 'Deep ocean abyss underwater darkness with subtle glowing plankton, cinematic lighting',
      stock_query: 'deep ocean underwater',
      media_type: 'video',
      camera_motion: 'zoom_in',
      chapter_label: 'THE ABYSS',
      callout_stat: '3,800m',
      callout_label: 'OCEAN DEPTH',
    },
    {
      scene_number: 2,
      narration: 'Yet superheated mineral chimneys erupt at four hundred degrees Celsius.',
      visual_prompt: 'Underwater volcanic hydrothermal vent emitting dark mineral smoke plumes with warm orange glow',
      stock_query: 'underwater volcano bubbles',
      media_type: 'image',
      camera_motion: 'zoom_in',
      chapter_label: 'BLACK SMOKERS',
      callout_stat: '400°C',
      callout_label: 'VENT PLUME',
    },
    {
      scene_number: 3,
      narration: 'Microbes convert toxic sulfur into energy, feeding giant crimson tube worms.',
      visual_prompt: 'Bioluminescent deep sea ecosystem with glowing coral and alien tube worms',
      stock_query: 'jellyfish glowing underwater',
      media_type: 'image',
      camera_motion: 'pan_right',
      chapter_label: 'CHEMOSYNTHESIS',
      callout_stat: null,
      callout_label: null,
    },
    {
      scene_number: 4,
      narration: 'Proof that life thrives even without a single ray of sun.',
      visual_prompt: 'Serene glowing deep sea canyon shimmering with marine snow particles',
      stock_query: 'ocean underwater light',
      media_type: 'video',
      camera_motion: 'zoom_out',
      chapter_label: 'LIFE FINDS A WAY',
      callout_stat: null,
      callout_label: null,
    },
  ],
};

export function StudioPage({ initialTopic, health, samples = [], onVideoCreated }) {
  const [topic, setTopic] = useState(initialTopic || '');
  const [sceneCount, setSceneCount] = useState(4);
  const [styleHint, setStyleHint] = useState('');
  const [voices, setVoices] = useState([]);
  const [bgmCatalog, setBgmCatalog] = useState([]);
  const [jamendoEnabled, setJamendoEnabled] = useState(false);

  const [options, setOptions] = useState({
    voice: 'en-US-AndrewMultilingualNeural',
    aspect_ratio: '16:9',
    quality: health?.default_quality || '480p',
    visual_mode: 'hybrid',
    motion_preset: 'kinetic_shorts',
    transition: 'crossfade',
    captions_enabled: true,
    bgm_mood: 'lofi_curiosity',
    bgm_volume: 0.22,
    bgm_custom_path: null,
    bgm_jamendo_url: null,
    bgm_attribution: null,
    sfx_enabled: true,
  });

  const [loadingStoryboard, setLoadingStoryboard] = useState(false);
  const [sbError, setSbError] = useState('');
  const [jobId, setJobId] = useState(null);
  const [provider, setProvider] = useState('');
  const [storyboard, setStoryboard] = useState(null);
  const [scenePreviews, setScenePreviews] = useState({});

  const [renderPhase, setRenderPhase] = useState(null); // null | 'rendering' | 'done' | 'error'
  const [stage, setStage] = useState('storyboard_ready');
  const [sceneProgress, setSceneProgress] = useState({});
  const [logs, setLogs] = useState([]);
  const [renderError, setRenderError] = useState('');
  const [outputVideo, setOutputVideo] = useState(null);

  const unsubRef = useRef(null);

  useEffect(() => {
    if (initialTopic) setTopic(initialTopic);
  }, [initialTopic]);

  useEffect(() => {
    if (health?.default_quality) {
      setOptions((prev) => ({ ...prev, quality: health.default_quality }));
    }
  }, [health?.default_quality]);

  useEffect(() => {
    api.voices().then(setVoices).catch(() => {});
    api.bgmOptions().then((d) => {
      setBgmCatalog(d.bundled || []);
      setJamendoEnabled(!!d.jamendo_enabled);
    }).catch(() => {});
    return () => {
      if (unsubRef.current) unsubRef.current();
    };
  }, []);

  async function handleGenerateStoryboard() {
    setLoadingStoryboard(true);
    setSbError('');
    setOutputVideo(null);
    setRenderPhase(null);
    setScenePreviews({});
    try {
      const res = await api.generateStoryboard({
        topic: topic.trim(),
        scene_count: sceneCount,
        visual_mode: options.visual_mode,
        style_hint: styleHint.trim() || null,
      });
      setJobId(res.job_id);
      setProvider(res.provider || 'gemini-2.5-flash');
      setStoryboard(res.storyboard);
      playSuccessSound();
      if (res.storyboard?.suggested_bgm_mood && options.bgm_mood !== 'none' && options.bgm_mood !== 'custom') {
        setOptions((p) => ({ ...p, bgm_mood: res.storyboard.suggested_bgm_mood }));
      }
    } catch (err) {
      setSbError(err.message);
    } finally {
      setLoadingStoryboard(false);
    }
  }

  async function handleLoadTemplate() {
    const sample = samples.find((s) => s.storyboard?.scenes?.length >= 3);
    const draft = sample ? sample.storyboard : OFFLINE_TEMPLATE_STORYBOARD;
    const sampleTopic = sample
      ? sample.topic
      : 'How deep-sea hydrothermal vents sustain alien life without sunlight';
    setTopic(sampleTopic);
    setSceneCount(draft.scenes.length);
    setSbError('');
    setOutputVideo(null);
    setRenderPhase(null);
    setScenePreviews({});
    try {
      const res = await api.registerDraft({
        topic: sampleTopic,
        storyboard: draft,
      });
      setJobId(res.job_id);
      setProvider(res.provider || 'offline-template');
      setStoryboard(res.storyboard);
    } catch (err) {
      setSbError(err.message);
    }
  }

  async function handleRender() {
    if (!jobId || !storyboard) return;
    if (unsubRef.current) unsubRef.current();

    setRenderPhase('rendering');
    setStage('assets');
    setSceneProgress({});
    setLogs(['Starting render pipeline...']);
    setRenderError('');
    setOutputVideo(null);

    try {
      await api.startRender(jobId, { storyboard, options });
      unsubRef.current = subscribeJobEvents(
        jobId,
        (ev) => {
          if (ev.type === 'stage') {
            setStage(ev.stage);
            if (ev.message) setLogs((l) => [...l, ev.message]);
          } else if (ev.type === 'scene_progress') {
            setSceneProgress((prev) => ({
              ...prev,
              [ev.scene]: {
                ...(prev[ev.scene] || {}),
                [ev.kind]: ev.status,
                duration: ev.duration ?? prev[ev.scene]?.duration,
              },
            }));
          } else if (ev.type === 'log') {
            setLogs((l) => [...l, ev.message]);
          } else if (ev.type === 'complete') {
            setStage('complete');
            setRenderPhase('done');
            setOutputVideo(ev.video);
            setLogs((l) => [...l, 'MP4 render finished!']);
            playSuccessSound();
            if (onVideoCreated) onVideoCreated(ev.video);
          } else if (ev.type === 'error') {
            setRenderPhase('error');
            setRenderError(ev.message || 'Render failed.');
          }
        },
        (msg) => {
          setRenderPhase('error');
          setRenderError((prev) => prev || msg || 'Connection to progress stream closed.');
        },
      );
    } catch (err) {
      setRenderPhase('error');
      setRenderError(err.message);
    }
  }

  async function handleCancel() {
    if (!jobId) return;
    await api.cancelRender(jobId).catch(() => {});
  }

  return (
    <div className="px-5 sm:px-10 lg:px-14 py-8">
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">Production Workbench</h1>
          <p className="text-xs sm:text-sm text-[#6D7278] mt-1">
            Generate storyboard → edit narration &amp; motion cues → render 24 FPS MP4
          </p>
        </div>

        <div className="flex items-center gap-2 text-xs font-mono-tech">
          {['01 Brief', '02 Storyboard', '03 Render', '04 Output'].map((lbl, idx) => {
            const active =
              (idx === 0 && !storyboard) ||
              (idx === 1 && storyboard && !renderPhase) ||
              (idx === 2 && renderPhase === 'rendering') ||
              (idx === 3 && outputVideo);
            return (
              <span
                key={lbl}
                className={`px-3 py-1.5 rounded-full border ${
                  active
                    ? 'bg-[#0E0F0E] border-[#0E0F0E] text-[#C1F261] font-semibold'
                    : 'bg-[#F5F6F7] border-[#E6E8EC] text-[#6D7278]'
                }`}
              >
                {lbl}
              </span>
            );
          })}
        </div>
      </div>

      <BriefForm
        topic={topic}
        setTopic={setTopic}
        sceneCount={sceneCount}
        setSceneCount={setSceneCount}
        options={options}
        setOptions={setOptions}
        styleHint={styleHint}
        setStyleHint={setStyleHint}
        voices={voices}
        bgmCatalog={bgmCatalog}
        jamendoEnabled={jamendoEnabled}
        loadingStoryboard={loadingStoryboard}
        geminiReady={!!health?.services?.gemini}
        onGenerate={handleGenerateStoryboard}
        onLoadTemplate={handleLoadTemplate}
      />

      {sbError && (
        <div className="mt-4 rounded-2xl bg-red-50 border border-red-200 px-5 py-3.5 text-sm text-red-700">
          {sbError}
        </div>
      )}

      {storyboard && (
        <StoryboardGrid
          jobId={jobId}
          provider={provider}
          storyboard={storyboard}
          setStoryboard={setStoryboard}
          options={options}
          scenePreviews={scenePreviews}
          setScenePreviews={setScenePreviews}
          rendering={renderPhase === 'rendering'}
          onRender={handleRender}
        />
      )}

      {renderPhase && (
        <ProgressStepper
          stage={stage}
          sceneProgress={sceneProgress}
          logs={logs}
          error={renderError}
          sceneCount={storyboard?.scenes?.length || sceneCount}
          onCancel={handleCancel}
          onRetry={handleRender}
        />
      )}

      {outputVideo && (
        <VideoPlayer
          video={outputVideo}
          onBackToEdit={() => {
            setRenderPhase(null);
            window.scrollTo({ top: 380, behavior: 'smooth' });
          }}
        />
      )}
    </div>
  );
}
