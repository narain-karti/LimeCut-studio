import { useState } from 'react';
import { Play } from 'lucide-react';
import { mediaUrl } from '../api';
import { LimeArrowPill } from '../components/Buttons';
import { playClickSound, playHoverSound } from '../sound';

export function GalleryPage({ samples, userVideos, onInspectVideo, onGoStudio }) {
  const [filter, setFilter] = useState('all');

  const combined = [
    ...samples.map((s) => ({ ...s, _isSample: true })),
    ...userVideos.map((v) => ({ ...v, _isSample: false })),
  ].filter((item) => {
    if (filter === 'samples') return item._isSample;
    if (filter === 'renders') return !item._isSample;
    if (filter === '16:9' || filter === '9:16') return item.aspect_ratio === filter;
    return true;
  });

  return (
    <div className="px-5 sm:px-10 lg:px-14 py-10">
      <div className="flex flex-wrap items-end justify-between gap-4 pb-6 border-b border-[#F1F2F4]">
        <div>
          <span className="font-mono-tech text-[11px] uppercase tracking-wider text-[#6D7278]">
            Original Video Showcase &amp; Library
          </span>
          <h1 className="text-3xl font-bold tracking-tight mt-1">Sample Gallery</h1>
          <p className="text-sm text-[#6D7278] mt-1">
            Distinct 15–30s narrated short videos produced end-to-end with LimeCut Studio.
          </p>
        </div>

        <LimeArrowPill onClick={onGoStudio}>Create New Video</LimeArrowPill>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-2 mt-6">
        {[
          { id: 'all', label: `All (${samples.length + userVideos.length})` },
          { id: 'samples', label: `Showcase (${samples.length})` },
          { id: 'renders', label: `My Renders (${userVideos.length})` },
          { id: '16:9', label: '16:9 Wide' },
          { id: '9:16', label: '9:16 Vertical' },
        ].map((tab) => (
          <button
            key={tab.id}
            type="button"
            onMouseEnter={playHoverSound}
            onClick={() => {
              playClickSound();
              setFilter(tab.id);
            }}
            className={`px-4 py-1.5 rounded-full text-xs font-semibold transition cursor-pointer ${
              filter === tab.id
                ? 'bg-[#0E0F0E] text-[#C1F261]'
                : 'bg-[#F5F6F7] text-[#6D7278] hover:text-[#0E0F0E]'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Grid */}
      {combined.length === 0 ? (
        <div className="mt-8 rounded-[24px] border border-dashed border-[#D7DCE2] bg-[#FAFAFB] p-12 text-center">
          <div className="text-base font-semibold">No videos in this filter yet</div>
          <p className="text-xs text-[#6D7278] mt-1">
            Open the Studio Workbench to render your first AI short video.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mt-7">
          {combined.map((item) => (
            <div
              key={item.id}
              onMouseEnter={playHoverSound}
              onClick={() => {
                playClickSound();
                onInspectVideo(item);
              }}
              className="rounded-[24px] border border-[#E6E8EC] bg-white hover:border-[#0E0F0E] p-3.5 shadow-[0_10px_30px_-20px_rgba(0,0,0,0.12)] transition-all duration-300 hover:-translate-y-1 hover:shadow-xl cursor-pointer group flex flex-col justify-between"
            >
              <div>
                <div className="rounded-[18px] bg-[#E8ECEF] aspect-video overflow-hidden relative">
                  <img
                    src={mediaUrl(item.poster_url)}
                    alt={item.title}
                    className="w-full h-full object-cover group-hover:scale-[1.03] transition duration-300"
                  />
                  <div className="absolute inset-0 bg-black/0 group-hover:bg-black/25 transition flex items-center justify-center">
                    <span className="w-11 h-11 rounded-full bg-[#C1F261] text-[#0E0F0E] flex items-center justify-center opacity-0 group-hover:opacity-100 scale-90 group-hover:scale-100 transition">
                      <Play className="w-5 h-5 fill-current translate-x-0.5" />
                    </span>
                  </div>
                  <span className="absolute top-2.5 left-2.5 px-2.5 py-0.5 rounded-full bg-white/90 text-[#0E0F0E] font-mono-tech text-[10px] font-semibold">
                    {item._isSample ? 'SHOWCASE' : 'RENDER'}
                  </span>
                  <span className="absolute bottom-2.5 right-2.5 px-2.5 py-0.5 rounded-full bg-[#0E0F0E]/85 text-[#C1F261] font-mono-tech text-[10px]">
                    {item.duration}s · {item.aspect_ratio}
                  </span>
                </div>

                <div className="pt-3.5 px-1">
                  <h3 className="font-bold text-base tracking-tight">{item.title}</h3>
                  <p className="text-xs text-[#6D7278] line-clamp-2 mt-1">{item.topic}</p>
                </div>
              </div>

              <div className="mt-4 pt-3 border-t border-[#F2F3F5] px-1 flex items-center justify-between text-[11px] text-[#6D7278]">
                <span className="font-mono-tech">{item.motion_preset.replace('_', ' ')}</span>
                <span className="font-semibold text-[#0E0F0E] group-hover:underline">
                  Watch &amp; Inspect →
                </span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
