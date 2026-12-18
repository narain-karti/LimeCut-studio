import { useState } from 'react';
import { Film, Layers, Music, Play, Sparkles, Subtitles } from 'lucide-react';
import { mediaUrl } from '../api';
import { CompactDarkPill, LimeArrowPill, SpecChip } from '../components/Buttons';
import { playClickSound, playHoverSound } from '../sound';

const TRUST_TOOLS = [
  'Gemini 2.5 Flash',
  'Pollinations.ai Flux',
  'Pixabay Video',
  'Pexels API',
  'edge-tts Neural',
  'MoviePy 2.x',
  'FFmpeg Mastering',
  'Pillow RGBA FX',
];

export function HomePage({ health, samples, onStartWithTopic, onNavigate, onInspectVideo }) {
  const [quickTopic, setQuickTopic] = useState('');
  const [heroAspect, setHeroAspect] = useState('16:9');
  const [heroCaptions, setHeroCaptions] = useState(true);

  const featured =
    samples.find((s) => s.aspect_ratio === heroAspect) || samples[0] || null;
  const geminiOk = health?.services?.gemini;
  const llmReady = !!(health?.services?.gemini || health?.services?.pollinations);

  return (
    <div>
      {/* 3-Column Hero with Motion Graphics & Staggered Entrances */}
      <section className="px-4 sm:px-10 lg:px-14 pt-8 sm:pt-12 pb-12 relative overflow-hidden">
        {/* Subtle radial studio glow */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -top-24 left-1/2 -translate-x-1/2 w-[620px] h-[320px] rounded-full bg-[#C1F261]/18 blur-3xl"
        />

        <div className="relative grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-10 items-center">
          {/* Left Column */}
          <div className="lg:col-span-4 space-y-5 animate-fade-up">
            <div>
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#F5F6F7] border border-[#E6E8EC] text-xs font-medium text-[#4B5056]">
                <span className="w-1.5 h-1.5 rounded-full bg-[#39C95B] animate-pulse" />
                AI-Powered Text-to-Video
              </div>
              <h1 className="text-[36px] sm:text-[48px] lg:text-[54px] font-bold tracking-[-0.035em] leading-[0.98] uppercase text-[#0E0F0E] mt-3">
                SHORT VIDEO
                <br />
                STUDIO
              </h1>
            </div>

            <p className="text-sm text-[#6D7278] leading-relaxed max-w-sm">
              Enter any topic to generate editable multi-scene storyboards, AI art &amp; stock footage,
              neural voiceovers, kinetic motion graphics, and ducked BGM in one 24 FPS MP4.
            </p>

            {/* Quick Launch Input + Primary Lime Pill */}
            <div className="space-y-3 pt-1">
              <input
                type="text"
                value={quickTopic}
                onChange={(e) => setQuickTopic(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    playClickSound();
                    onStartWithTopic(quickTopic);
                  }
                }}
                placeholder="Type a video topic to start..."
                className="w-full max-w-sm rounded-full bg-[#F5F6F7] clay-inset border border-[#E6E8EC] focus:border-[#0E0F0E] focus:bg-white focus:outline-none px-4 py-2.5 text-xs text-[#0E0F0E] placeholder:text-[#9CA0A6] transition"
              />
              <div>
                <LimeArrowPill onClick={() => onStartWithTopic(quickTopic)}>
                  Create a Short
                </LimeArrowPill>
              </div>
            </div>
          </div>

          {/* Center Column: Elevated Media Pedestal + Floating Motion Chip */}
          <div className="lg:col-span-5 flex justify-center animate-fade-up-1 relative">
            <div className="w-full max-w-[395px] bg-white rounded-[30px] p-3.5 clay-surface border border-[#E8EAEE] transition-transform duration-300 hover:-translate-y-1">
              <div
                className={`relative rounded-[22px] bg-[#DCE2E7] overflow-hidden flex items-center justify-center transition-all duration-300 ${
                  heroAspect === '9:16' ? 'aspect-[9/13]' : 'aspect-[4/4.2]'
                }`}
              >
                {featured ? (
                  <video
                    key={featured.id}
                    src={mediaUrl(featured.video_url)}
                    poster={mediaUrl(featured.poster_url)}
                    autoPlay
                    loop
                    muted
                    playsInline
                    onMouseEnter={playHoverSound}
                    onClick={() => {
                      playClickSound();
                      onInspectVideo(featured);
                    }}
                    className="w-full h-full object-cover cursor-pointer"
                  />
                ) : (
                  <div className="w-full h-full bg-gradient-to-br from-[#232629] via-[#1B1D1F] to-[#111211] p-6 flex flex-col justify-between text-white">
                    <div className="inline-flex items-center gap-2 self-start px-3 py-1 rounded-full bg-white/10 text-[11px] font-mono-tech">
                      <span className="w-2 h-2 rounded-full bg-[#C1F261]" />
                      SCENE 01 · {heroAspect}
                    </div>
                    <div className="space-y-3">
                      <div className="border-l-4 border-[#C1F261] pl-3">
                        <div className="text-xs text-white/60 uppercase font-mono-tech">Motion Title Card</div>
                        <div className="text-xl font-bold leading-tight">
                          HOW DEEP-SEA VENTS CREATE LIFE
                        </div>
                      </div>
                      {heroCaptions && (
                        <div className="inline-flex items-center gap-1.5 rounded-full bg-black/70 px-3 py-1.5 text-xs font-bold">
                          <span>BENEATH</span>
                          <span className="px-2 py-0.5 rounded-md bg-[#C1F261] text-[#0E0F0E]">
                            CRUSHING
                          </span>
                          <span>DARKNESS</span>
                        </div>
                      )}
                    </div>
                    <div className="h-1 w-full bg-white/15 rounded-full overflow-hidden">
                      <div className="h-full w-2/3 bg-[#C1F261]" />
                    </div>
                  </div>
                )}

                {/* Vertical Glass Action Chips positioned cleanly below upper title banner */}
                <div className="absolute right-3 top-1/2 -translate-y-1/2 flex flex-col gap-2">
                  <button
                    type="button"
                    onMouseEnter={playHoverSound}
                    onClick={() => {
                      playClickSound();
                      setHeroAspect((a) => (a === '16:9' ? '9:16' : '16:9'));
                    }}
                    className="w-9 h-9 rounded-full bg-[#0E0F0E]/65 backdrop-blur-md text-white hover:bg-[#0E0F0E] flex items-center justify-center text-[10px] font-mono-tech font-semibold transition cursor-pointer"
                    title="Toggle 16:9 / 9:16 preview"
                  >
                    {heroAspect}
                  </button>
                  <button
                    type="button"
                    onMouseEnter={playHoverSound}
                    onClick={() => {
                      playClickSound();
                      setHeroCaptions((c) => !c);
                    }}
                    className={`w-9 h-9 rounded-full backdrop-blur-md flex items-center justify-center transition cursor-pointer ${
                      heroCaptions
                        ? 'bg-[#C1F261] text-[#0E0F0E]'
                        : 'bg-[#0E0F0E]/65 text-white'
                    }`}
                    title="Toggle caption badge preview"
                  >
                    <Subtitles className="w-4 h-4" />
                  </button>
                  <button
                    type="button"
                    onMouseEnter={playHoverSound}
                    onClick={() => {
                      playClickSound();
                      onNavigate('studio');
                    }}
                    className="w-9 h-9 rounded-full bg-[#0E0F0E]/65 backdrop-blur-md text-white hover:bg-[#0E0F0E] flex items-center justify-center transition cursor-pointer"
                    title="Auto-ducked BGM"
                  >
                    <Music className="w-4 h-4" />
                  </button>
                  <button
                    type="button"
                    onMouseEnter={playHoverSound}
                    onClick={() => {
                      playClickSound();
                      onNavigate('studio');
                    }}
                    className="w-9 h-9 rounded-full bg-[#0E0F0E]/65 backdrop-blur-md text-white hover:bg-[#0E0F0E] flex items-center justify-center transition cursor-pointer"
                    title="Motion FX"
                  >
                    <Sparkles className="w-4 h-4" />
                  </button>
                </div>
              </div>

              {/* Pedestal Footer Status */}
              <div className="pt-3 pb-1 flex items-center justify-center gap-2 text-xs font-medium text-[#0E0F0E] text-center px-2">
                <span
                  className={`w-2 h-2 rounded-full shrink-0 ${
                    !health
                      ? 'bg-[#9CA0A6] animate-pulse'
                      : llmReady
                      ? 'bg-[#39C95B] animate-pulse'
                      : 'bg-amber-500'
                  }`}
                />
                <span>
                  {!health
                    ? 'Waking up studio backend...'
                    : geminiOk
                    ? 'Pipeline Ready · Gemini 2.5 Flash + Pollinations + Pixabay'
                    : llmReady
                    ? 'Pipeline Ready · Pollinations AI + Pixabay + FFmpeg'
                    : 'Media Engine Ready · Add LLM Key in backend/.env'}
                </span>
              </div>
            </div>
          </div>

          {/* Right Column */}
          <div className="lg:col-span-3 space-y-6 animate-fade-up-2">
            <div>
              <div className="text-xs font-medium text-[#6D7278]">
                24 FPS · H.264 / AAC
                <br />
                Zero-Cost AI Pipeline
              </div>
              <h2 className="text-3xl sm:text-[34px] font-bold tracking-[-0.03em] leading-[1.03] uppercase text-[#0E0F0E] mt-3">
                TEXT TO
                <br />
                SHORT MP4
              </h2>
            </div>

            <div>
              <div className="flex items-center -space-x-2.5">
                {['US', 'UK', 'IN', 'FX'].map((tag, i) => (
                  <span
                    key={tag}
                    className={`w-9 h-9 rounded-full border-2 border-white flex items-center justify-center text-[11px] font-bold transition-transform hover:-translate-y-0.5 ${
                      i === 3
                        ? 'bg-[#0E0F0E] text-[#C1F261]'
                        : 'bg-[#E8ECEF] text-[#0E0F0E]'
                    }`}
                  >
                    {tag}
                  </span>
                ))}
              </div>
              <div className="mt-2.5">
                <div className="text-sm font-bold text-[#0E0F0E]">
                  3–5 Scenes <span className="font-normal text-[#6D7278]">15–30s Shorts</span>
                </div>
                <div className="text-xs text-[#6D7278]">
                  Editable storyboards &amp; synced captions
                </div>
              </div>
            </div>

            {/* Subtle floating motion graphic chip */}
            <div className="animate-float-slow inline-flex items-center gap-2.5 rounded-2xl bg-[#F5F6F7] clay-soft border border-[#E6E8EC] px-3.5 py-2.5 text-xs">
              <span className="flex items-end gap-0.5 h-3.5">
                <span className="eq-bar w-1 h-3 bg-[#0E0F0E] rounded-full" />
                <span className="eq-bar w-1 h-3.5 bg-[#0E0F0E] rounded-full" style={{ animationDelay: '0.2s' }} />
                <span className="eq-bar w-1 h-2.5 bg-[#0E0F0E] rounded-full" style={{ animationDelay: '0.4s' }} />
              </span>
              <span className="font-medium text-[#0E0F0E]">Auto-Ducked BGM + SFX</span>
            </div>
          </div>
        </div>
      </section>

      {/* Smooth Infinite Marquee Trust Strip */}
      <section className="px-4 sm:px-10 lg:px-14 py-5 border-y border-[#F1F2F4] overflow-hidden">
        <div className="flex flex-col sm:flex-row sm:items-center gap-4 sm:gap-6">
          <div className="text-xs font-medium text-[#6D7278] sm:pr-6 sm:border-r border-[#E6E8EC] shrink-0">
            Powered by free APIs &amp; open tools
          </div>
          <div className="relative flex-1 overflow-hidden [mask-image:linear-gradient(to_right,transparent,black_8%,black_92%,transparent)]">
            <div className="animate-marquee gap-10 text-sm font-bold tracking-tight text-[#4B5056]">
              {[...TRUST_TOOLS, ...TRUST_TOOLS].map((tool, i) => (
                <span key={i} className="whitespace-nowrap inline-flex items-center gap-2">
                  <span className="w-1.5 h-1.5 rounded-full bg-[#C1F261]" />
                  {tool}
                </span>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Dual-Tone Spotlight + Animated Feature Cards */}
      <section className="px-4 sm:px-10 lg:px-14 py-14">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-6 space-y-6 animate-fade-up-1">
            <h2 className="text-2xl sm:text-3xl font-semibold tracking-[-0.025em] leading-[1.25] text-[#0E0F0E]">
              Combine AI visuals and real stock footage.{' '}
              <span className="text-[#8A9099] font-normal">
                Add kinetic captions, motion graphics, and auto-ducked music seamlessly.
              </span>
            </h2>

            <div className="flex flex-wrap gap-6 pt-1">
              <SpecChip icon={Layers} label="Motion Graphics" value="Titles, Stats & Word-Pop" />
              <SpecChip icon={Music} label="Audio Mastering" value="Sidechain-Ducked BGM" />
            </div>

            <div className="pt-2">
              <CompactDarkPill onClick={() => onNavigate('studio')}>
                Launch Studio Workbench
              </CompactDarkPill>
            </div>
          </div>

          <div className="lg:col-span-6 grid grid-cols-1 sm:grid-cols-2 gap-4 animate-fade-up-2">
            <div
              onMouseEnter={playHoverSound}
              onClick={() => {
                playClickSound();
                onNavigate('studio');
              }}
              className="rounded-[22px] bg-[#E8ECEF] hover:bg-[#E1E6EA] clay-soft p-5 min-h-[190px] sm:aspect-square flex flex-col justify-between border border-[#E2E6EA] hover:border-[#0E0F0E] transition-all duration-300 hover:-translate-y-1 cursor-pointer group"
            >
              <div className="flex items-center justify-between">
                <div className="w-10 h-10 rounded-full bg-white clay-surface flex items-center justify-center transition-transform duration-300 group-hover:scale-110">
                  <Sparkles className="w-4 h-4 text-[#0E0F0E]" />
                </div>
                <span className="font-mono-tech text-[10px] px-2.5 py-1 rounded-full bg-white/80 text-[#0E0F0E]">
                  ZOOM / PAN
                </span>
              </div>
              <div>
                <div className="font-mono-tech text-[10px] uppercase text-[#6D7278]">Mode 01</div>
                <div className="font-bold text-base mt-0.5">AI Art + Ken Burns</div>
                <p className="text-xs text-[#6D7278] mt-1">
                  Style-locked Pollinations images graded with smooth zoom &amp; pan.
                </p>
              </div>
            </div>

            <div
              onMouseEnter={playHoverSound}
              onClick={() => {
                playClickSound();
                onNavigate('studio');
              }}
              className="rounded-[22px] bg-[#E8ECEF] hover:bg-[#E1E6EA] clay-soft p-5 min-h-[190px] sm:aspect-square flex flex-col justify-between border border-[#E2E6EA] hover:border-[#0E0F0E] transition-all duration-300 hover:-translate-y-1 cursor-pointer group"
            >
              <div className="flex items-center justify-between">
                <div className="w-10 h-10 rounded-full bg-[#0E0F0E] clay-dark text-[#C1F261] flex items-center justify-center transition-transform duration-300 group-hover:scale-110">
                  <Film className="w-4 h-4" />
                </div>
                <span className="font-mono-tech text-[10px] px-2.5 py-1 rounded-full bg-[#0E0F0E] text-white">
                  WORD-POP
                </span>
              </div>
              <div>
                <div className="font-mono-tech text-[10px] uppercase text-[#6D7278]">Mode 02</div>
                <div className="font-bold text-base mt-0.5">Stock Clips + FX</div>
                <p className="text-xs text-[#6D7278] mt-1">
                  Pixabay &amp; Pexels footage locked to exact narration duration.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Showcase Gallery Strip */}
      <section className="px-4 sm:px-10 lg:px-14 pb-8 animate-fade-up-3">
        <div className="flex items-center justify-between mb-5">
          <div>
            <span className="font-mono-tech text-[11px] uppercase tracking-wider text-[#6D7278]">
              Original Showcase
            </span>
            <h3 className="text-xl font-bold tracking-tight mt-0.5">
              3 Sample Videos Built With LimeCut
            </h3>
          </div>
          <button
            type="button"
            onMouseEnter={playHoverSound}
            onClick={() => {
              playClickSound();
              onNavigate('gallery');
            }}
            className="text-xs font-semibold text-[#0E0F0E] hover:underline cursor-pointer"
          >
            View All →
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {(samples.length > 0 ? samples.slice(0, 3) : [1, 2, 3]).map((item, idx) =>
            samples.length > 0 ? (
              <button
                key={item.id}
                type="button"
                onMouseEnter={playHoverSound}
                onClick={() => {
                  playClickSound();
                  onInspectVideo(item);
                }}
                className="text-left rounded-[22px] border border-[#E6E8EC] bg-[#FAFAFB] clay-surface hover:border-[#0E0F0E] p-3 transition-all duration-300 hover:-translate-y-1 cursor-pointer group"
              >
                <div className="rounded-[16px] bg-[#E8ECEF] aspect-video overflow-hidden relative">
                  <img
                    src={mediaUrl(item.poster_url)}
                    alt={item.title}
                    className="w-full h-full object-cover group-hover:scale-[1.04] transition duration-300"
                  />
                  <div className="absolute inset-0 bg-black/0 group-hover:bg-black/20 transition flex items-center justify-center">
                    <span className="w-10 h-10 rounded-full bg-[#C1F261] text-[#0E0F0E] flex items-center justify-center opacity-0 group-hover:opacity-100 scale-75 group-hover:scale-100 transition duration-200">
                      <Play className="w-4 h-4 fill-current translate-x-0.5" />
                    </span>
                  </div>
                  <span className="absolute bottom-2 right-2 px-2.5 py-0.5 rounded-full bg-[#0E0F0E]/85 text-[#C1F261] font-mono-tech text-[10px]">
                    {item.duration}s · {item.aspect_ratio}
                  </span>
                </div>
                <div className="pt-3 px-1">
                  <div className="font-bold text-sm truncate">{item.title}</div>
                  <div className="text-xs text-[#6D7278] truncate mt-0.5">{item.topic}</div>
                </div>
              </button>
            ) : (
              <div
                key={idx}
                className="rounded-[22px] border border-dashed border-[#D7DCE2] bg-[#FAFAFB] p-5 text-center"
              >
                <div className="font-mono-tech text-xs text-[#6D7278]">SAMPLE 0{idx + 1}</div>
                <div className="text-sm font-semibold mt-1">Showcase Reel Pending</div>
                <p className="text-xs text-[#6D7278] mt-1">
                  Open Studio to generate a showcase video.
                </p>
              </div>
            ),
          )}
        </div>
      </section>
    </div>
  );
}
