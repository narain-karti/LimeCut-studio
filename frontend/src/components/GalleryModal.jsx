import { useEffect } from 'react';
import { Download, FileText, Trash2, X } from 'lucide-react';
import { mediaUrl } from '../api';
import { LimeArrowPill } from './Buttons';

export function GalleryModal({ video, isUserRender, onClose, onDelete }) {
  useEffect(() => {
    if (!video) return undefined;
    const onKey = (e) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [video, onClose]);

  if (!video) return null;
  const isVertical = video.aspect_ratio === '9:16';

  return (
    <div
      className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-3 sm:p-4"
      onClick={onClose}
    >
      <div
        className="bg-[#2B2B2B] text-white rounded-[24px] sm:rounded-[28px] max-w-5xl w-full max-h-[92vh] overflow-y-auto border border-white/15 p-5 sm:p-8"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-4 pb-4 border-b border-white/10">
          <div className="min-w-0">
            <span className="font-mono-tech text-[11px] text-[#C1F261] uppercase">
              {video.aspect_ratio} · {video.duration}s · {video.motion_preset.replace('_', ' ')}
            </span>
            <h3 className="text-lg sm:text-2xl font-bold mt-1">{video.title}</h3>
            <p className="text-xs text-[#9CA0A6] mt-1">{video.topic}</p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="w-9 h-9 rounded-full bg-white/10 hover:bg-white/20 flex items-center justify-center cursor-pointer shrink-0"
            aria-label="Close modal"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 mt-6">
          <div className="lg:col-span-7 flex justify-center bg-black rounded-2xl overflow-hidden border border-white/10">
            <video
              src={mediaUrl(video.video_url)}
              poster={mediaUrl(video.poster_url)}
              controls
              autoPlay
              playsInline
              className={isVertical ? 'max-h-[460px] w-auto max-w-full' : 'w-full h-auto'}
            />
          </div>

          <div className="lg:col-span-5 flex flex-col justify-between space-y-4">
            <div className="space-y-3">
              <div className="rounded-2xl bg-white/5 p-3.5 text-xs space-y-1.5">
                <div>
                  <span className="text-[#9CA0A6]">Voice:</span>{' '}
                  <span className="font-medium break-all">{video.voice}</span>
                </div>
                <div>
                  <span className="text-[#9CA0A6]">BGM Mood:</span>{' '}
                  <span className="font-medium">{video.bgm_mood}</span>
                </div>
                <div>
                  <span className="text-[#9CA0A6]">Resolution:</span>{' '}
                  <span className="font-mono-tech">{video.resolution} @ {video.fps} FPS</span>
                </div>
              </div>

              {video.storyboard?.scenes && (
                <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-[#9CA0A6]">
                    Scene Storyboard
                  </div>
                  {video.storyboard.scenes.map((s) => (
                    <div key={s.scene_number} className="rounded-xl bg-white/5 p-2.5 text-xs">
                      <span className="font-mono-tech text-[#C1F261] mr-2">
                        0{s.scene_number}
                      </span>
                      <span className="text-white/90">{s.narration}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-3 pt-2">
              <a href={mediaUrl(`/api/videos/${video.id}/download`)} download>
                <LimeArrowPill>
                  <span className="inline-flex items-center gap-1.5">
                    <Download className="w-4 h-4" /> MP4
                  </span>
                </LimeArrowPill>
              </a>
              {video.srt_url && (
                <a
                  href={mediaUrl(`/api/videos/${video.id}/captions.srt`)}
                  download
                  className="inline-flex items-center gap-1.5 text-xs px-4 py-2.5 rounded-full border border-white/20 hover:border-white"
                >
                  <FileText className="w-3.5 h-3.5" /> .SRT
                </a>
              )}
              {isUserRender && onDelete && (
                <button
                  type="button"
                  onClick={() => onDelete(video.id)}
                  className="inline-flex items-center gap-1 text-xs text-red-400 hover:text-red-300 ml-auto cursor-pointer"
                >
                  <Trash2 className="w-3.5 h-3.5" /> Delete
                </button>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
