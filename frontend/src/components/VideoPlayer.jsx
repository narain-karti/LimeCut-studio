import { Download, FileText, RotateCcw } from 'lucide-react';
import { mediaUrl } from '../api';
import { LimeArrowPill } from './Buttons';

export function VideoPlayer({ video, onBackToEdit }) {
  if (!video) return null;
  const sizeMb = (video.file_size_bytes / (1024 * 1024)).toFixed(2);
  const isVertical = video.aspect_ratio === '9:16';

  return (
    <section className="mt-8 rounded-[28px] bg-[#2B2B2B] text-white p-6 sm:p-10">
      <div className="flex flex-wrap items-center justify-between gap-4 pb-6 border-b border-white/10">
        <div>
          <span className="font-mono-tech text-[11px] uppercase tracking-wider text-[#C1F261]">
            Stage 04 · Screening Room
          </span>
          <h3 className="text-2xl font-bold tracking-tight mt-1">{video.title}</h3>
        </div>

        <div className="flex flex-wrap gap-2">
          <span className="font-mono-tech text-xs px-3 py-1.5 rounded-full bg-white/10">
            {video.duration}s
          </span>
          <span className="font-mono-tech text-xs px-3 py-1.5 rounded-full bg-white/10">
            {video.resolution} · {video.fps} FPS
          </span>
          <span className="font-mono-tech text-xs px-3 py-1.5 rounded-full bg-white/10">
            {sizeMb} MB
          </span>
        </div>
      </div>

      {/* Embedded HTML5 Video Player */}
      <div className="mt-7 flex justify-center">
        <div
          className={`rounded-[22px] overflow-hidden bg-black border border-white/15 shadow-2xl ${
            isVertical ? 'w-full max-w-[360px]' : 'w-full max-w-[840px]'
          }`}
        >
          <video
            key={video.video_url}
            src={mediaUrl(video.video_url)}
            poster={mediaUrl(video.poster_url)}
            controls
            playsInline
            className="w-full h-auto block"
          />
        </div>
      </div>

      {/* Actions */}
      <div className="mt-7 flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-3">
          <a href={mediaUrl(`/api/videos/${video.id}/download`)} download>
            <LimeArrowPill>
              <span className="inline-flex items-center gap-1.5">
                <Download className="w-4 h-4" /> Download MP4
              </span>
            </LimeArrowPill>
          </a>

          {video.srt_url && (
            <a
              href={mediaUrl(`/api/videos/${video.id}/captions.srt`)}
              download
              className="inline-flex items-center gap-2 rounded-full border border-white/20 hover:border-white px-5 py-2.5 text-sm font-medium transition"
            >
              <FileText className="w-4 h-4" /> Download .SRT
            </a>
          )}
        </div>

        <button
          type="button"
          onClick={onBackToEdit}
          className="inline-flex items-center gap-2 rounded-full bg-white/10 hover:bg-white/15 px-5 py-2.5 text-sm font-medium transition cursor-pointer"
        >
          <RotateCcw className="w-4 h-4" /> Edit Storyboard &amp; Re-render
        </button>
      </div>

      {video.attributions?.length > 0 && (
        <div className="mt-5 pt-4 border-t border-white/10 text-[11px] text-[#9CA0A6] flex flex-wrap gap-x-4 gap-y-1">
          <span>Credits:</span>
          {video.attributions.map((attr, i) => (
            <span key={i}>{attr}</span>
          ))}
        </div>
      )}
    </section>
  );
}
