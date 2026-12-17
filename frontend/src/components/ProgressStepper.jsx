import { Check, Loader2, XCircle } from 'lucide-react';

const STEPS = [
  { id: 'storyboard_ready', num: '01', title: 'Generating Script', sub: 'Gemini JSON Storyboard' },
  { id: 'assets', num: '02', title: 'Visuals & Voiceover', sub: 'edge-tts + Pollinations / Stock' },
  { id: 'fx_bgm', num: '03', title: 'Motion FX & BGM', sub: 'Pillow Overlays + Ducked Music' },
  { id: 'compiling', num: '04', title: 'Rendering MP4', sub: '24 FPS H.264 / AAC' },
];

const STAGE_ORDER = {
  storyboard_ready: 0,
  assets: 1,
  fx_bgm: 2,
  compiling: 3,
  complete: 4,
};

export function ProgressStepper({
  stage,
  sceneProgress,
  logs,
  error,
  sceneCount,
  onCancel,
  onRetry,
}) {
  const currentIdx = STAGE_ORDER[stage] ?? 1;

  return (
    <section className="mt-8 rounded-[26px] border border-[#E6E8EC] bg-white p-6 sm:p-8 shadow-[0_12px_40px_-24px_rgba(0,0,0,0.08)]">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <span className="font-mono-tech text-[11px] uppercase tracking-wider text-[#6D7278]">
            Stage 03 · Live Production Pipeline
          </span>
          <h3 className="text-xl font-bold tracking-tight mt-1">
            {stage === 'complete' ? 'Render Complete' : error ? 'Pipeline Interrupted' : 'Compiling your video...'}
          </h3>
        </div>

        {stage !== 'complete' && !error && (
          <button
            type="button"
            onClick={onCancel}
            className="text-xs font-semibold px-4 py-2 rounded-full border border-[#E6E8EC] hover:border-[#0E0F0E] text-[#6D7278] hover:text-[#0E0F0E] cursor-pointer"
          >
            Cancel Render
          </button>
        )}
      </div>

      {/* 4-Step Track */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 mt-6">
        {STEPS.map((st, idx) => {
          const done = currentIdx > idx || stage === 'complete';
          const active = currentIdx === idx && stage !== 'complete' && !error;
          return (
            <div
              key={st.id}
              className={`rounded-2xl p-4 border transition ${
                done
                  ? 'bg-[#F1FCDB] border-[#C1F261]'
                  : active
                  ? 'bg-[#0E0F0E] border-[#0E0F0E] text-white'
                  : 'bg-[#F5F6F7] border-[#ECEEF1] text-[#6D7278]'
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-mono-tech text-xs font-semibold">{st.num}</span>
                {done ? (
                  <span className="w-6 h-6 rounded-full bg-[#0E0F0E] text-[#C1F261] flex items-center justify-center">
                    <Check className="w-3.5 h-3.5" />
                  </span>
                ) : active ? (
                  <Loader2 className="w-5 h-5 animate-spin text-[#C1F261]" />
                ) : (
                  <span className="w-2.5 h-2.5 rounded-full bg-current opacity-30" />
                )}
              </div>
              <div className="font-semibold text-sm mt-3">{st.title}</div>
              <div className={`text-xs mt-0.5 ${active ? 'text-white/70' : 'text-[#6D7278]'}`}>
                {st.sub}
              </div>
            </div>
          );
        })}
      </div>

      {/* Per-Scene Asset Status Chips */}
      <div className="flex flex-wrap gap-2 mt-5">
        {Array.from({ length: sceneCount }, (_, i) => i + 1).map((num) => {
          const s = sceneProgress[num] || {};
          return (
            <div
              key={num}
              className="px-3.5 py-2 rounded-full bg-[#F5F6F7] border border-[#E6E8EC] text-xs flex items-center gap-2"
            >
              <span className="font-mono-tech font-semibold">S{num}</span>
              <span className={s.audio === 'done' ? 'text-emerald-700 font-medium' : 'text-[#6D7278]'}>
                Voice {s.audio === 'done' ? `✓ ${s.duration || ''}s` : s.audio === 'running' ? '⏳' : '·'}
              </span>
              <span className={s.visual === 'done' ? 'text-emerald-700 font-medium' : 'text-[#6D7278]'}>
                Visual {s.visual === 'done' ? '✓' : s.visual === 'running' ? '⏳' : '·'}
              </span>
            </div>
          );
        })}
      </div>

      {/* Live Log Feed */}
      {logs.length > 0 && (
        <div className="mt-4 rounded-2xl bg-[#161716] text-white/85 px-4 py-3 font-mono-tech text-[11px] max-h-28 overflow-y-auto space-y-1">
          {logs.map((line, i) => (
            <div key={i}>
              <span className="text-[#C1F261] mr-2">&gt;</span>
              {line}
            </div>
          ))}
        </div>
      )}

      {error && (
        <div className="mt-4 rounded-2xl bg-red-50 border border-red-200 px-4 py-3 flex flex-wrap items-center justify-between gap-3 text-sm text-red-700">
          <div className="flex items-center gap-2.5 flex-1 min-w-[220px]">
            <XCircle className="w-5 h-5 shrink-0" />
            <span>{error}</span>
          </div>
          {onRetry && (
            <button
              type="button"
              onClick={onRetry}
              className="px-4 py-1.5 rounded-full bg-[#0E0F0E] text-[#C1F261] text-xs font-semibold cursor-pointer shrink-0"
            >
              Retry Render
            </button>
          )}
        </div>
      )}
    </section>
  );
}
