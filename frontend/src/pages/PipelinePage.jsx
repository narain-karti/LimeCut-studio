import { useState } from 'react';
import { ChevronDown } from 'lucide-react';

const FAQS = [
  {
    q: 'How does LimeCut stay 100% free-tier compatible?',
    a: 'Storyboards use Google Gemini 2.5 Flash free tier, images use Pollinations.ai, stock footage uses Pixabay/Pexels free APIs, neural narration uses zero-key edge-tts, and video/audio rendering runs locally via MoviePy 2.x, Pillow, and FFmpeg.',
  },
  {
    q: 'How are motion graphics and captions added without paid video tools?',
    a: 'Every word boundary from edge-tts is captured automatically and rendered by Pillow onto crisp RGBA overlays (using Plus Jakarta Sans), then composited onto Ken Burns images and stock clips alongside title cards, stat badges, and a global lime progress bar.',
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
  { key: 'gemini', name: 'Google Gemini 2.5 Flash', role: 'Required · Script & Storyboard JSON' },
  { key: 'pollinations', name: 'Pollinations.ai (Flux)', role: 'AI Image Generation' },
  { key: 'pixabay', name: 'Pixabay Video & Photo API', role: 'Stock Footage + 24h Cache' },
  { key: 'pexels', name: 'Pexels API (Optional)', role: 'Additional HD Stock Clips' },
  { key: 'edge_tts', name: 'edge-tts Neural Voice', role: 'Free Voiceover + Word Timestamps' },
  { key: 'ffmpeg', name: 'FFmpeg 8 + MoviePy 2.x', role: 'Timeline, Ducking & H.264 Export' },
  { key: 'bundled_bgm', name: 'Bundled Royalty-Free BGM', role: '4 Built-In Ambient Loops + SFX' },
  { key: 'jamendo', name: 'Jamendo API (Optional)', role: 'Live CC Music Search' },
];

export function PipelinePage({ health, showFaqFirst = false }) {
  const [openFaq, setOpenFaq] = useState(0);

  return (
    <div className="px-5 sm:px-10 lg:px-14 py-10 space-y-12">
      {!showFaqFirst && (
        <>
          <section>
            <span className="font-mono-tech text-[11px] uppercase tracking-wider text-[#6D7278]">
              Architecture &amp; Live API Status
            </span>
            <h1 className="text-3xl font-bold tracking-tight mt-1">
              End-to-End Video Pipeline
            </h1>
            <p className="text-sm text-[#6D7278] mt-1 max-w-2xl">
              Audio-driven composition: every scene&apos;s visual duration locks to its synthesized MP3 voiceover,
              then Pillow RGBA motion layers and FFmpeg sidechain-ducked BGM master the final 24 FPS MP4.
            </p>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mt-7">
              {SERVICES_META.map((svc) => {
                const ok = !!health?.services?.[svc.key];
                return (
                  <div
                    key={svc.key}
                    className="rounded-[20px] border border-[#E6E8EC] bg-[#FAFAFB] p-4 flex flex-col justify-between"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-sm">{svc.name}</span>
                      <span
                        className={`w-2.5 h-2.5 rounded-full ${
                          ok ? 'bg-[#39C95B]' : 'bg-[#CBD2D9]'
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

          <section className="rounded-[24px] bg-[#E8ECEF] p-6 sm:p-8">
            <div className="font-mono-tech text-[11px] uppercase text-[#6D7278]">
              5-Stage Data Flow
            </div>
            <div className="grid grid-cols-1 md:grid-cols-5 gap-3 mt-4">
              {[
                ['01', 'Gemini 2.5 Flash', 'Structured JSON + style lock + stat callouts'],
                ['02', 'edge-tts', 'Async MP3 + WordBoundary timestamps'],
                ['03', 'Pollinations / Pixabay', 'Hybrid AI images & stock clips with fallback'],
                ['04', 'Pillow + MoviePy 2', 'Ken Burns, title cards, word-pop captions'],
                ['05', 'FFmpeg Mastering', 'Sidechain BGM ducking + H.264 yuv420p'],
              ].map(([num, title, desc]) => (
                <div key={num} className="rounded-2xl bg-white p-4 border border-[#E2E6EA]">
                  <span className="font-mono-tech text-xs px-2 py-0.5 rounded bg-[#C1F261] font-semibold">
                    {num}
                  </span>
                  <div className="font-bold text-sm mt-2.5">{title}</div>
                  <div className="text-xs text-[#6D7278] mt-1">{desc}</div>
                </div>
              ))}
            </div>
          </section>
        </>
      )}

      {/* FAQ Section */}
      <section>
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
                  onClick={() => setOpenFaq(open ? -1 : idx)}
                  className="w-full flex items-center justify-between text-left gap-4 cursor-pointer"
                >
                  <span className="font-semibold text-sm sm:text-base">{item.q}</span>
                  <ChevronDown
                    className={`w-4 h-4 text-[#6D7278] transition-transform ${
                      open ? 'rotate-180' : ''
                    }`}
                  />
                </button>
                {open && (
                  <p className="text-sm text-[#6D7278] mt-2.5 leading-relaxed max-w-3xl">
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
