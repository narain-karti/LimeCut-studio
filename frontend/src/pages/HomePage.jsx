import { useState } from 'react';
import { Film, Layers, Music, Sparkles, Subtitles } from 'lucide-react';
import { CompactDarkPill, LimeArrowPill, SpecChip } from '../components/Buttons';

export function HomePage({ health, samples, onStartWithTopic, onNavigate, onInspectVideo }) {
  const [quickTopic, setQuickTopic] = useState('');
  const [heroAspect, setHeroAspect] = useState('16:9');
  const [heroCaptions, setHeroCaptions] = useState(true);

  const featured = samples[0] || null;
  const geminiOk = health?.services?.gemini;

  return (
    <div>
      {/* 3-Column Reference-Matched Hero */}
      <section className="px-5 sm:px-10 lg:px-14 pt-10 pb-12">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-10 items-center">
          {/* Left Column */}
          <div className="lg:col-span-4 space-y-5">
            <div>
              <div className="text-sm font-medium text-[#4B5056]">
                AI-Powered Text-to-Video
              </div>
              <h1 className="text-[44px] sm:text-[54px] font-bold tracking-[-0.035em] leading-[0.98] uppercase text-[#0E0F0E] mt-2">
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
                onKeyDown={(e) => e.key === 'Enter' && onStartWithTopic(quickTopic)}
                placeholder="Type a video topic to start..."
                className="w-full max-w-sm rounded-full bg-[#F5F6F7] border border-[#E6E8EC] focus:border-[#0E0F0E] focus:bg-white focus:outline-none px-4 py-2.5 text-xs text-[#0E0F0E] placeholder:text-[#9CA0A6]"
              />
              <div>
                <LimeArrowPill onClick={() => onStartWithTopic(quickTopic)}>
                  Create a Short
                </LimeArrowPill>
              </div>
            </div>
          </div>

          {/* Center Column: Elevated Media Pedestal */}
          <div className="lg:col-span-5 flex justify-center">
            <div className="w-full max-w-[390px] bg-white rounded-[30px] p-3.5 shadow-[0_24px_70px_-24px_rgba(0,0,0,0.16)] border border-[#EFEFF2]">
              <div
                className={`relative rounded-[22px] bg-[#DCE2E7] overflow-hidden flex items-center justify-center transition-all ${
                  heroAspect === '9:16' ? 'aspect-[9/13]' : 'aspect-[4/4.2]'
                }`}
              >
                {featured ? (
                  <video
                    src={featured.video_url}
                    poster={featured.poster_url}
                    autoPlay
                    loop
                    muted
                    playsInline
                    onClick={() => onInspectVideo(featured)}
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

                {/* Vertical Glass Action Chips (right edge, matching reference) */}
                <div className="absolute right-3 top-4 flex flex-col gap-2">
                  <button
                    type="button"
                    onClick={() => setHeroAspect((a) => (a === '16:9' ? '9:16' : '16:9'))}
                    className="w-9 h-9 rounded-full bg-[#5C636B]/70 backdrop-blur-md text-white hover:bg-[#0E0F0E] flex items-center justify-center text-[10px] font-mono-tech font-semibold transition cursor-pointer"
                    title="Toggle 16:9 / 9:16 preview"
                  >
                    {heroAspect}
                  </button>
                  <button
                    type="button"
                    onClick={() => setHeroCaptions((c) => !c)}
                    className={`w-9 h-9 rounded-full backdrop-blur-md flex items-center justify-center transition cursor-pointer ${
                      heroCaptions
                        ? 'bg-[#C1F261] text-[#0E0F0E]'
                        : 'bg-[#5C636B]/70 text-white'
                    }`}
                    title="Toggle caption badge preview"
                  >
                    <Subtitles className="w-4 h-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => onNavigate('studio')}
                    className="w-9 h-9 rounded-full bg-[#5C636B]/70 backdrop-blur-md text-white hover:bg-[#0E0F0E] flex items-center justify-center transition cursor-pointer"
                    title="Auto-ducked BGM"
                  >
                    <Music className="w-4 h-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => onNavigate('studio')}
                    className="w-9 h-9 rounded-full bg-[#5C636B]/70 backdrop-blur-md text-white hover:bg-[#0E0F0E] flex items-center justify-center transition cursor-pointer"
                    title="Motion FX"
                  >
                    <Sparkles className="w-4 h-4" />
                  </button>
                </div>
              </div>

              {/* Pedestal Footer Status */}
              <div className="pt-3 pb-1 flex items-center justify-center gap-2 text-xs font-medium text-[#0E0F0E]">
                <span
                  className={`w-2 h-2 rounded-full ${
                    geminiOk ? 'bg-[#39C95B] animate-pulse' : 'bg-amber-500'
                  }`}
                />
                <span>
                  {geminiOk
                    ? 'Pipeline Ready · Gemini + Pollinations + Pixabay'
                    : 'Media Engine Ready · Update Gemini Key for Scripts'}
                </span>
              </div>
            </div>
          </div>

          {/* Right Column */}
          <div className="lg:col-span-3 space-y-6">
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
                    className={`w-9 h-9 rounded-full border-2 border-white flex items-center justify-center text-[11px] font-bold ${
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
          </div>
        </div>
      </section>

      {/* Free API Trust Strip */}
      <section className="px-5 sm:px-10 lg:px-14 py-6 border-y border-[#F1F2F4]">
        <div className="flex flex-wrap items-center justify-between gap-6">
          <div className="text-xs font-medium text-[#6D7278] pr-6 md:border-r border-[#E6E8EC]">
            Powered by free
            <br />
            APIs &amp; open tools
          </div>
          <div className="flex-1 flex flex-wrap items-center justify-between gap-5 text-sm font-bold tracking-tight text-[#4B5056]">
            <span>Gemini 2.5</span>
            <span>Pollinations.ai</span>
            <span>Pixabay</span>
            <span>Pexels</span>
            <span>edge-tts</span>
            <span>MoviePy 2</span>
            <span>FFmpeg</span>
          </div>
        </div>
      </section>

      {/* Dual-Tone Spotlight + 2 Rounded Feature Cards */}
      <section className="px-5 sm:px-10 lg:px-14 py-14">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-6 space-y-6">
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

          <div className="lg:col-span-6 grid grid-cols-2 gap-4">
            <div className="rounded-[22px] bg-[#E8ECEF] p-5 aspect-square flex flex-col justify-between border border-[#E2E6EA] group">
              <div className="w-10 h-10 rounded-full bg-white flex items-center justify-center">
                <Sparkles className="w-4 h-4 text-[#0E0F0E]" />
              </div>
              <div>
                <div className="font-mono-tech text-[10px] uppercase text-[#6D7278]">Mode 01</div>
                <div className="font-bold text-base mt-0.5">AI Art + Ken Burns</div>
                <p className="text-xs text-[#6D7278] mt-1">
                  Style-locked Pollinations images graded with smooth zoom &amp; pan.
                </p>
              </div>
            </div>

            <div className="rounded-[22px] bg-[#E8ECEF] p-5 aspect-square flex flex-col justify-between border border-[#E2E6EA]">
              <div className="w-10 h-10 rounded-full bg-[#0E0F0E] text-[#C1F261] flex items-center justify-center">
                <Film className="w-4 h-4" />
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
      <section className="px-5 sm:px-10 lg:px-14 pb-8">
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
            onClick={() => onNavigate('gallery')}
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
                onClick={() => onInspectVideo(item)}
                className="text-left rounded-[22px] border border-[#E6E8EC] bg-[#FAFAFB] hover:border-[#0E0F0E] p-3 transition group cursor-pointer"
              >
                <div className="rounded-[16px] bg-[#E8ECEF] aspect-video overflow-hidden relative">
                  <img
                    src={item.poster_url}
                    alt={item.title}
                    className="w-full h-full object-cover group-hover:scale-[1.03] transition duration-300"
                  />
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
                  Generated in Step 6 once Gemini key is active.
                </p>
              </div>
            ),
          )}
        </div>
      </section>
    </div>
  );
}
