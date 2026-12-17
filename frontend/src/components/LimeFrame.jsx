import { Navbar } from './Navbar';

export function LimeFrame({ route, onNavigate, statsCount = 3, children }) {
  return (
    <div className="min-h-screen bg-[#C1F261] p-2.5 sm:p-5 lg:p-8">
      <div className="max-w-[1380px] mx-auto bg-white shadow-[0_30px_90px_-30px_rgba(0,0,0,0.22)] overflow-hidden">
        <Navbar route={route} onNavigate={onNavigate} />

        <main>{children}</main>

        {/* Reference-matched Deep Graphite Contrast Band */}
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
              <div className="w-28 h-16 rounded-2xl bg-[#1D1E1D] border border-white/10 flex items-center justify-center relative overflow-hidden shrink-0">
                <div className="w-9 h-9 rounded-full bg-[#C1F261]/15 flex items-center justify-center">
                  <div className="w-3.5 h-3.5 rounded-full bg-[#C1F261]" />
                </div>
                <span className="absolute bottom-1.5 right-2 text-[9px] font-mono-tech text-white/60">
                  H.264
                </span>
              </div>
              <div className="text-xs text-[#9CA0A6] leading-relaxed">
                <div className="text-white font-semibold">LimeCut Studio Engine</div>
                <div>MoviePy 2.x · FFmpeg · edge-tts · Pillow FX</div>
              </div>
            </div>

            <div className="md:col-span-8 grid grid-cols-3 divide-x divide-white/15">
              <div className="px-4 sm:px-8">
                <div className="text-3xl sm:text-4xl lg:text-[44px] font-semibold tracking-tight tabular-nums">
                  24 FPS
                </div>
                <div className="text-xs text-[#9CA0A6] mt-1">H.264 / AAC Export</div>
              </div>
              <div className="px-4 sm:px-8">
                <div className="text-3xl sm:text-4xl lg:text-[44px] font-semibold tracking-tight tabular-nums">
                  3–5
                </div>
                <div className="text-xs text-[#9CA0A6] mt-1">Editable Scenes</div>
              </div>
              <div className="px-4 sm:px-8">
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
  );
}
