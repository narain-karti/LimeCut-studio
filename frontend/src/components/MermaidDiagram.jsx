import { useEffect, useId, useState } from 'react';
import mermaid from 'mermaid';
import { Code2, Eye } from 'lucide-react';
import { playClickSound, playHoverSound } from '../sound';

let initialized = false;

export function MermaidDiagram({ chart, title }) {
  const rawId = useId();
  const safeId = `mmd_${rawId.replace(/[^a-zA-Z0-9]/g, '')}`;
  const [svg, setSvg] = useState('');
  const [error, setError] = useState('');
  const [showCode, setShowCode] = useState(false);

  useEffect(() => {
    let cancelled = false;
    if (!initialized) {
      mermaid.initialize({
        startOnLoad: false,
        securityLevel: 'loose',
        theme: 'base',
        fontFamily: 'Plus Jakarta Sans, sans-serif',
        themeVariables: {
          primaryColor: '#F5F6F7',
          primaryTextColor: '#0E0F0E',
          primaryBorderColor: '#0E0F0E',
          lineColor: '#4B5056',
          secondaryColor: '#C1F261',
          tertiaryColor: '#E8ECEF',
          noteBkgColor: '#2B2B2B',
          noteTextColor: '#FFFFFF',
          actorBkg: '#FFFFFF',
          actorBorder: '#0E0F0E',
          actorTextColor: '#0E0F0E',
          signalColor: '#0E0F0E',
          signalTextColor: '#0E0F0E',
        },
      });
      initialized = true;
    }

    const renderId = `${safeId}_${Date.now()}`;
    mermaid
      .render(renderId, chart)
      .then(({ svg: rendered }) => {
        if (!cancelled) {
          setSvg(rendered);
          setError('');
        }
      })
      .catch((err) => {
        if (!cancelled) setError(err?.message || 'Could not render diagram');
      });

    return () => {
      cancelled = true;
    };
  }, [chart, safeId]);

  return (
    <div className="rounded-[24px] border border-[#E6E8EC] bg-white clay-surface overflow-hidden">
      <div className="flex items-center justify-between px-5 py-3.5 border-b border-[#F1F2F4] bg-[#FAFAFB]">
        <span className="font-mono-tech text-xs font-semibold text-[#0E0F0E]">
          {title}
        </span>
        <button
          type="button"
          onMouseEnter={playHoverSound}
          onClick={() => {
            playClickSound();
            setShowCode((v) => !v);
          }}
          className="inline-flex items-center gap-1.5 text-xs font-medium px-3 py-1 rounded-full bg-white border border-[#E6E8EC] hover:border-[#0E0F0E] text-[#4B5056] hover:text-[#0E0F0E] transition cursor-pointer"
        >
          {showCode ? <Eye className="w-3.5 h-3.5" /> : <Code2 className="w-3.5 h-3.5" />}
          {showCode ? 'View Graph' : 'Mermaid Source'}
        </button>
      </div>

      {showCode ? (
        <pre className="p-5 bg-[#191A19] text-[#E6E8EC] text-xs font-mono-tech overflow-x-auto leading-relaxed">
          {chart}
        </pre>
      ) : error ? (
        <div className="p-6 text-xs text-red-600">{error}</div>
      ) : (
        <div
          className="p-4 sm:p-6 overflow-x-auto flex justify-center [&_svg]:max-w-full [&_svg]:h-auto"
          dangerouslySetInnerHTML={{ __html: svg }}
        />
      )}
    </div>
  );
}
