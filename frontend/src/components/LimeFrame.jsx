import { Navbar } from './Navbar';

export function LimeFrame({ route, onNavigate, statsCount = 3, children }) {
  return (
    <div className="min-h-screen bg-[#F6F7F8] text-[#0E0F0E] pb-6 sm:pb-10">
      {/* Detached Always-On-Top Floating Rounded Navbar */}
      <Navbar route={route} onNavigate={onNavigate} />

      {/* Clean White Studio Canvas (zero limegreen outer border) */}
      <div className="max-w-[1340px] mx-auto mt-4 sm:mt-6 px-2.5 sm:px-6">
        <div className="bg-white rounded-[28px] sm:rounded-[34px] border border-[#E6E8EC] clay-surface overflow-hidden">
          <main>{children}</main>

          {/* Deep Graphite Contrast Footer Band with Animated Audio Equalizer */}
          <footer className="bg-[#2B2B2B] text-white px-6 sm:px-12 lg:px-16 pt-14 pb-12 mt-10">
            <div className="max-w-3xl mx-auto text-center">
              <h2 className="text-2xl sm:text-3xl lg:text-[34px] font-semibold tracking-[-0.025em] leading-[1.22]">
                We turn a single prompt into a complete edited short,{' '}
                <span className="text-[#9CA0A6] font-normal">
                  storyboard-first &amp; motion-polished.
                </span>
              </h2>
            </div>

            <div className="mt-12 grid grid-cols-1 md:grid-cols-12 gap-8 items-center border-t border-white/10 pt-10">
              <div className="md:col-span-4 flex items-center gap-4">
                <div className="w-28 h-16 rounded-2xl bg-[#1D1E1D] border border-white/10 flex items-end justify-center gap-1.5 pb-4 relative overflow-hidden shrink-0">
                  {[0, 0.2, 0.4, 0.15, 0.35].map((delay, i) => (
                    <span
                      key={i}
                      style={{ animationDelay: `${delay}s` }}
                      className="eq-bar w-1.5 h-6 rounded-full bg-[#C1F261]/85"
                    />
                  ))}
                  <span className="absolute top-1.5 right-2 text-[9px] font-mono-tech text-white/55">
                    24FPS
                  </span>
                </div>
                <div className="text-xs text-[#9CA0A6] leading-relaxed">
                  <div className="text-white font-semibold">LimeCut Studio Engine</div>
                  <div>MoviePy 2.x · FFmpeg · edge-tts · Pillow FX</div>
                </div>
              </div>

              <div className="md:col-span-8 grid grid-cols-1 sm:grid-cols-3 divide-y sm:divide-y-0 sm:divide-x divide-white/15">
                <div className="py-4 sm:py-0 sm:px-6 lg:px-8">
                  <div className="text-3xl sm:text-4xl lg:text-[44px] font-semibold tracking-tight tabular-nums">
                    24 FPS
                  </div>
                  <div className="text-xs text-[#9CA0A6] mt-1">H.264 / AAC Export</div>
                </div>
                <div className="py-4 sm:py-0 sm:px-6 lg:px-8">
                  <div className="text-3xl sm:text-4xl lg:text-[44px] font-semibold tracking-tight tabular-nums">
                    3–5
                  </div>
                  <div className="text-xs text-[#9CA0A6] mt-1">Editable Scenes</div>
                </div>
                <div className="py-4 sm:py-0 sm:px-6 lg:px-8">
                  <div className="text-3xl sm:text-4xl lg:text-[44px] font-semibold tracking-tight tabular-nums">
                    {statsCount}+
                  </div>
                  <div className="text-xs text-[#9CA0A6] mt-1">Free Showcase Shorts</div>
                </div>
              </div>
            </div>
          </footer>
        </div>
      </div>
    </div>
  );
}
