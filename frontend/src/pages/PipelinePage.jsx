import { useEffect, useState } from 'react';
import {
  ChevronDown,
  Cpu,
  Film,
  Layers,
  Mic,
  Play,
  Sliders,
  Sparkles,
} from 'lucide-react';
import { MermaidDiagram } from '../components/MermaidDiagram';
import { playClickSound, playHoverSound } from '../sound';

const FAQS = [
  {
    q: 'How does LimeCut stay 100% free-tier compatible?',
    a: 'Storyboards use Google Gemini 2.5 Flash free tier (with Pollinations Text LLM fallback), images use Pollinations.ai Flux, stock footage uses Pixabay/Pexels free APIs, neural narration uses zero-key edge-tts, and video/audio rendering runs locally via MoviePy 2.x, Pillow, and FFmpeg.',
  },
  {
    q: 'How are motion graphics and captions added without paid video tools?',
    a: 'Every word boundary from edge-tts is captured automatically and rendered by Pillow onto crisp RGBA overlays (using Plus Jakarta Sans), then composited onto Ken Burns images and stock clips alongside title cards, stat badges, and a global bottom progress bar.',
  },
  {
    q: 'How does background music auto-ducking work?',
    a: 'FFmpeg runs a sidechain compressor on the selected BGM loop keyed to the voiceover track, smoothly lowering music volume whenever the narrator speaks and fading cleanly at the start and end.',
  },
  {
    q: 'Where are API keys stored?',
    a: 'All keys live strictly inside backend/.env and are never shipped to the React bundle. /api/health exposes availability booleans only.',
  },
];

const SERVICES_META = [
  { key: 'gemini', name: 'Google Gemini 2.5 Flash', role: 'Primary · Script & Storyboard JSON' },
  { key: 'pollinations', name: 'Pollinations.ai (Flux + LLM)', role: 'AI Images + LLM Fallback' },
  { key: 'pixabay', name: 'Pixabay Video & Photo API', role: 'Stock Footage + 24h Cache' },
  { key: 'pexels', name: 'Pexels API (Optional)', role: 'Additional HD Stock Clips' },
  { key: 'edge_tts', name: 'edge-tts Neural Voice', role: 'Free Voiceover + Word Timestamps' },
  { key: 'ffmpeg', name: 'FFmpeg + MoviePy 2.x', role: 'Timeline, Ducking & H.264 Export' },
  { key: 'bundled_bgm', name: 'Bundled Royalty-Free BGM', role: '4 Built-In Ambient Loops + SFX' },
  { key: 'jamendo', name: 'Jamendo API (Optional)', role: 'Live CC Music Search' },
];

const ARCHITECTURE_NODES = [
  {
    id: 'brief',
    num: '01',
    title: 'Creative Brief',
    tech: 'React + Tailwind SPA',
    file: 'frontend/src/components/BriefForm.jsx',
    io: 'Topic + 3–5 scenes + voice + motion & BGM options',
    desc: 'Collects topic prompt, aspect ratio (16:9 or 9:16), visual mode (Hybrid / AI / Stock), voice preset, motion preset, and BGM mix settings.',
    icon: Sliders,
  },
  {
    id: 'storyboard',
    num: '02',
    title: 'Storyboard AI',
    tech: 'Gemini 2.5 / Pollinations LLM',
    file: 'backend/app/storyboard.py',
    io: 'Pydantic StoryboardDraft JSON + visual_style_guide',
    desc: 'Converts the prompt into strict JSON scenes with dynamic word budgets (to keep videos 15–30s), stock queries, camera motion hints, and stat callouts.',
    icon: Sparkles,
  },
  {
    id: 'assets',
    num: '03',
    title: 'Voice & Visuals',
    tech: 'edge-tts + Pollinations + Pixabay',
    file: 'backend/app/tts.py & visuals.py',
    io: 'MP3 + WordBoundary timings + graded JPEG / stock MP4',
    desc: 'Synthesizes speech sequentially via edge-tts semaphore queue while fetching AI art and stock clips in parallel with 24h JSON caching and fallback cascades.',
    icon: Mic,
  },
  {
    id: 'motion',
    num: '04',
    title: 'Motion Graphics',
    tech: 'Pillow RGBA + ImagePrep',
    file: 'backend/app/motion_fx.py & image_prep.py',
    io: 'Title card, chapter pill, stat badge, word-pop captions',
    desc: 'Applies 1.12× overscan Ken Burns grading and pre-renders transparent PlusJakartaSans RGBA overlays (word-highlighted captions, badges) without ImageMagick.',
    icon: Layers,
  },
  {
    id: 'master',
    num: '05',
    title: 'Timeline & Mastering',
    tech: 'MoviePy 2.x + FFmpeg',
    file: 'backend/app/compiler.py & audio_mix.py',
    io: 'sidechaincompress BGM + loudnorm + H.264/AAC 24 FPS',
    desc: 'Locks each visual duration to its exact MP3 length, alpha-blits overlays in tight NumPy bounding boxes, applies transitions, and sidechain-ducks BGM behind speech.',
    icon: Cpu,
  },
  {
    id: 'output',
    num: '06',
    title: 'MP4 + SRT Output',
    tech: 'FastAPI SSE + HTML5 Player',
    file: 'backend/app/main.py & VideoPlayer.jsx',
    io: 'Browser-ready MP4 + synced .SRT + JPG poster',
    desc: 'Streams live SSE progress events to the studio UI, persists metadata to library.json, and unlocks instant playback plus one-click MP4 & SRT downloads.',
    icon: Film,
  },
];

const MERMAID_CHARTS = {
  system: {
    label: 'System Architecture',
    title: 'End-to-End Text-to-Video Architecture (flowchart)',
    chart: `flowchart LR
  UI["React + Vite Studio UI"] -->|"POST /api/storyboard"| API["FastAPI Server + SSE"]
  API --> LLM["storyboard.py\\nGemini 2.5 Flash / Pollinations LLM"]
  LLM -->|"Editable JSON"| UI
  UI -->|"POST /api/jobs/:id/render"| API
  API -->|"Semaphore + WordBoundary"| TTS["tts.py\\nedge-tts MP3 + Timings"]
  API -->|"Parallel Fetch + 24h Cache"| VIS["visuals.py\\nPollinations Flux + Pixabay / Pexels"]
  TTS --> FX["motion_fx.py\\nPillow RGBA Overlays"]
  VIS --> PREP["image_prep.py\\nCrop, Vignette, Scrim"]
  PREP --> CMP["compiler.py\\nMoviePy 2.x Timeline + Ken Burns"]
  FX --> CMP
  TTS --> MIX["audio_mix.py\\nFFmpeg Sidechain BGM + SFX + loudnorm"]
  CMP --> MIX
  MIX --> OUT[("24 FPS H.264/AAC MP4\\n+ .SRT + Poster JPG")]
  OUT -->|"GET /api/jobs/:id/events + /download"| UI`,
  },
  sequence: {
    label: 'Two-Phase Sequence',
    title: 'Human-in-the-Loop Production Sequence (sequenceDiagram)',
    chart: `sequenceDiagram
  autonumber
  actor User
  participant UI as React Studio
  participant API as FastAPI + Jobs
  participant AI as Gemini / Pollinations
  participant Media as edge-tts & Visual APIs
  participant Engine as MoviePy 2 + FFmpeg

  User->>UI: Enter topic, scene count (3-5), voice, motion & BGM
  UI->>API: POST /api/storyboard
  API->>AI: Generate structured StoryboardDraft JSON
  AI-->>API: Scenes + visual_style_guide + callout_stat
  API-->>UI: job_id + editable storyboard

  User->>UI: Edit narration, toggle AI/Stock, preview scene
  UI->>API: POST /api/jobs/{id}/render
  API-->>UI: Subscribe GET /api/jobs/{id}/events (SSE)

  par Parallel Asset Pipeline
    API->>Media: edge-tts MP3 + WordBoundary timestamps
    API->>Media: Pollinations / Pixabay / Pexels visual fetch
  end

  API->>Engine: Pillow RGBA FX + MoviePy Ken Burns + transitions
  Engine->>Engine: FFmpeg sidechaincompress BGM + loudnorm
  Engine-->>API: Final 24 FPS H.264 MP4 + .SRT + Poster
  API-->>UI: SSE event complete + VideoRecord
  User->>UI: Preview HTML5 player & download MP4`,
  },
  audio: {
    label: 'Audio & FX Graph',
    title: 'FFmpeg Audio Mastering & Motion Overlay Pipeline (flowchart)',
    chart: `flowchart TD
  S["Per-Scene Audio MP3s"] -->|"adelay + amix"| VO["narration_full.wav"]
  CUTS["Scene Cut Timestamps"] -->|"whoosh.wav + adelay"| SFX["sfx_bus.wav"]
  BGM["Bundled / Jamendo / Uploaded BGM"] -->|"stream_loop + atrim + afade"| BGMPRE["BGM Pre-Mix"]
  VO -->|"asplit"| VOSC["Sidechain Key"]
  VO -->|"asplit"| VOMIX["Voice Mix"]
  BGMPRE --> SC["FFmpeg sidechaincompress\\nratio=5.5, release=420ms"]
  VOSC --> SC
  SC -->|"Ducked Music"| AMIX["amix (3 buses) + loudnorm (-16 LUFS)"]
  VOMIX --> AMIX
  SFX --> AMIX
  VID["Per-Scene MoviePy 24 FPS Clips\\n(Ken Burns + Tight RGBA Blit)"] --> MUX["Final Mux (libx264, yuv420p, aac, +faststart)"]
  AMIX --> MUX`,
  },
};

export function PipelinePage({ health, showFaqFirst = false }) {
  const [openFaq, setOpenFaq] = useState(0);
  const [activeNode, setActiveNode] = useState(0);
  const [simulating, setSimulating] = useState(false);
  const [diagramTab, setDiagramTab] = useState('system');

  useEffect(() => {
    if (!simulating) return undefined;
    const timer = setInterval(() => {
      setActiveNode((prev) => {
        if (prev >= ARCHITECTURE_NODES.length - 1) {
          setSimulating(false);
          return prev;
        }
        return prev + 1;
      });
    }, 850);
    return () => clearInterval(timer);
  }, [simulating]);

  const currentNode = ARCHITECTURE_NODES[activeNode];

  return (
    <div className="px-4 sm:px-10 lg:px-14 py-10 space-y-12">
      {!showFaqFirst && (
        <>
          {/* Interactive Animated Pipeline Architecture */}
          <section className="animate-fade-up">
            <div className="flex flex-wrap items-end justify-between gap-4">
              <div>
                <span className="font-mono-tech text-[11px] uppercase tracking-wider text-[#6D7278]">
                  Interactive Architecture &amp; Live Flow
                </span>
                <h1 className="text-2xl sm:text-3xl font-bold tracking-tight mt-1">
                  End-to-End Video Pipeline
                </h1>
                <p className="text-sm text-[#6D7278] mt-1 max-w-2xl">
                  Click any stage below (or run the flow simulator) to inspect how prompts,
                  neural speech, AI/stock visuals, Pillow motion overlays, and FFmpeg mastering connect.
                </p>
              </div>

              <button
                type="button"
                onMouseEnter={playHoverSound}
                onClick={() => {
                  playClickSound();
                  setActiveNode(0);
                  setSimulating(true);
                }}
                className="inline-flex items-center gap-2 rounded-full bg-[#0E0F0E] hover:bg-[#222422] text-white text-xs font-semibold px-4 py-2.5 transition cursor-pointer"
              >
                <Play className="w-3.5 h-3.5 text-[#C1F261] fill-current" />
                {simulating ? 'Simulating Pipeline...' : 'Simulate Data Flow'}
              </button>
            </div>

            {/* Animated Interactive Stage Chain */}
            <div className="mt-7 rounded-[26px] bg-[#F5F6F7] clay-soft border border-[#E6E8EC] p-5 sm:p-7">
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3 items-stretch relative">
                {ARCHITECTURE_NODES.map((node, idx) => {
                  const Icon = node.icon;
                  const selected = idx === activeNode;
                  const passed = simulating && idx < activeNode;
                  return (
                    <div key={node.id} className="relative flex items-stretch">
                      <button
                        type="button"
                        onMouseEnter={() => {
                          playHoverSound();
                          if (!simulating) setActiveNode(idx);
                        }}
                        onClick={() => {
                          playClickSound();
                          setSimulating(false);
                          setActiveNode(idx);
                        }}
                        className={`w-full text-left rounded-[20px] p-4 border transition-all duration-300 cursor-pointer flex flex-col justify-between ${
                          selected
                            ? 'bg-[#0E0F0E] clay-dark border-[#0E0F0E] text-white -translate-y-1'
                            : passed
                            ? 'bg-[#ECFAE0] clay-soft border-[#D5E6C4] text-[#0E0F0E]'
                            : 'bg-white clay-surface border-[#E6E8EC] hover:border-[#0E0F0E] text-[#0E0F0E]'
                        }`}
                      >
                        <div className="flex items-center justify-between">
                          <span
                            className={`font-mono-tech text-[11px] font-semibold px-2 py-0.5 rounded-full ${
                              selected
                                ? 'bg-[#C1F261] text-[#0E0F0E]'
                                : 'bg-[#F2F4F7] text-[#0E0F0E]'
                            }`}
                          >
                            {node.num}
                          </span>
                          <Icon
                            className={`w-4 h-4 transition-transform duration-300 ${
                              selected ? 'text-[#C1F261] scale-110' : 'text-[#6D7278]'
                            }`}
                          />
                        </div>

                        <div className="mt-4">
                          <div className="font-bold text-sm leading-snug">{node.title}</div>
                          <div
                            className={`text-[11px] mt-1 ${
                              selected ? 'text-white/70' : 'text-[#6D7278]'
                            }`}
                          >
                            {node.tech}
                          </div>
                        </div>
                      </button>

                      {/* Animated SVG connector on large screens */}
                      {idx < ARCHITECTURE_NODES.length - 1 && (
                        <svg
                          aria-hidden="true"
                          viewBox="0 0 24 12"
                          className="hidden lg:block w-5 h-3 self-center -mx-2.5 z-10 shrink-0"
                        >
                          <line
                            x1="0"
                            y1="6"
                            x2="24"
                            y2="6"
                            stroke={idx < activeNode ? '#0E0F0E' : '#9CA0A6'}
                            strokeWidth="2"
                            className="flow-dash"
                          />
                        </svg>
                      )}
                    </div>
                  );
                })}
              </div>

              {/* Active Stage Inspector Card */}
              <div className="mt-5 rounded-2xl bg-white border border-[#E6E8EC] p-5 grid grid-cols-1 md:grid-cols-12 gap-4 items-center animate-fade-up">
                <div className="md:col-span-8">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono-tech text-xs px-2.5 py-0.5 rounded-full bg-[#C1F261] text-[#0E0F0E] font-semibold">
                      STAGE {currentNode.num}
                    </span>
                    <span className="font-bold text-base">{currentNode.title}</span>
                    <span className="font-mono-tech text-[11px] text-[#6D7278]">
                      · {currentNode.file}
                    </span>
                  </div>
                  <p className="text-sm text-[#4B5056] mt-2 leading-relaxed">
                    {currentNode.desc}
                  </p>
                </div>
                <div className="md:col-span-4 rounded-xl bg-[#F5F6F7] border border-[#E6E8EC] p-3.5">
                  <div className="font-mono-tech text-[10px] uppercase text-[#6D7278]">
                    Artifact / Contract
                  </div>
                  <div className="text-xs font-semibold text-[#0E0F0E] mt-1">
                    {currentNode.io}
                  </div>
                </div>
              </div>
            </div>
          </section>

          {/* Real Mermaid Graphs Switcher */}
          <section className="animate-fade-up-1">
            <div className="flex flex-wrap items-center justify-between gap-4 mb-5">
              <div>
                <span className="font-mono-tech text-[11px] uppercase tracking-wider text-[#6D7278]">
                  Live Mermaid Graphs
                </span>
                <h2 className="text-2xl font-bold tracking-tight mt-0.5">
                  Architecture &amp; Sequence Diagrams
                </h2>
              </div>

              <div className="flex flex-wrap gap-2">
                {Object.entries(MERMAID_CHARTS).map(([key, item]) => (
                  <button
                    key={key}
                    type="button"
                    onMouseEnter={playHoverSound}
                    onClick={() => {
                      playClickSound();
                      setDiagramTab(key);
                    }}
                    className={`px-4 py-1.5 rounded-full text-xs font-semibold transition cursor-pointer ${
                      diagramTab === key
                        ? 'bg-[#0E0F0E] text-[#C1F261]'
                        : 'bg-[#F5F6F7] text-[#6D7278] hover:text-[#0E0F0E]'
                    }`}
                  >
                    {item.label}
                  </button>
                ))}
              </div>
            </div>

            <MermaidDiagram
              key={diagramTab}
              title={MERMAID_CHARTS[diagramTab].title}
              chart={MERMAID_CHARTS[diagramTab].chart}
            />
          </section>

          {/* Live Service Health Grid */}
          <section className="animate-fade-up-2">
            <span className="font-mono-tech text-[11px] uppercase tracking-wider text-[#6D7278]">
              Backend Environment Checks
            </span>
            <h2 className="text-2xl font-bold tracking-tight mt-0.5">
              Live API &amp; Engine Status
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mt-5">
              {SERVICES_META.map((svc) => {
                const ok = !!health?.services?.[svc.key];
                return (
                  <div
                    key={svc.key}
                    onMouseEnter={playHoverSound}
                    className="rounded-[20px] border border-[#E6E8EC] hover:border-[#0E0F0E] bg-[#FAFAFB] clay-soft p-4 flex flex-col justify-between transition-all duration-200 hover:-translate-y-0.5"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-sm">{svc.name}</span>
                      <span
                        className={`w-2.5 h-2.5 rounded-full shrink-0 ${
                          ok ? 'bg-[#39C95B] animate-pulse' : 'bg-[#CBD2D9]'
                        }`}
                      />
                    </div>
                    <div className="text-xs text-[#6D7278] mt-2">{svc.role}</div>
                    <div className="font-mono-tech text-[10px] mt-3 uppercase text-[#0E0F0E]">
                      {ok ? 'Configured / Ready' : 'Not Set (Optional or Pending)'}
                    </div>
                  </div>
                );
              })}
            </div>
          </section>
        </>
      )}

      {/* FAQ Section */}
      <section className="animate-fade-up-3">
        <span className="font-mono-tech text-[11px] uppercase tracking-wider text-[#6D7278]">
          Questions &amp; Answers
        </span>
        <h2 className="text-2xl font-bold tracking-tight mt-1">Frequently Asked Questions</h2>

        <div className="mt-5 divide-y divide-[#E6E8EC] border-y border-[#E6E8EC]">
          {FAQS.map((item, idx) => {
            const open = openFaq === idx;
            return (
              <div key={item.q} className="py-4">
                <button
                  type="button"
                  onMouseEnter={playHoverSound}
                  onClick={() => {
                    playClickSound();
                    setOpenFaq(open ? -1 : idx);
                  }}
                  className="w-full flex items-center justify-between text-left gap-4 cursor-pointer"
                >
                  <span className="font-semibold text-sm sm:text-base">{item.q}</span>
                  <ChevronDown
                    className={`w-4 h-4 text-[#6D7278] transition-transform duration-200 ${
                      open ? 'rotate-180' : ''
                    }`}
                  />
                </button>
                {open && (
                  <p className="text-sm text-[#6D7278] mt-2.5 leading-relaxed max-w-3xl animate-fade-up">
                    {item.a}
                  </p>
                )}
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
