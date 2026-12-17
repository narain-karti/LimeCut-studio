import { useState } from 'react';
import { Menu, Volume2, VolumeX, X } from 'lucide-react';
import { isSoundMuted, playClickSound, playHoverSound, setSoundMuted } from '../sound';
import { DarkArrowPill } from './Buttons';

const NAV_ITEMS = [
  { id: 'home', label: 'Home' },
  { id: 'studio', label: 'Studio' },
  { id: 'gallery', label: 'Gallery' },
  { id: 'pipeline', label: 'Pipeline' },
  { id: 'faq', label: 'FAQ' },
];

export function Navbar({ route, onNavigate }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const [muted, setMuted] = useState(isSoundMuted);

  function go(id) {
    playClickSound();
    setMenuOpen(false);
    onNavigate(id);
  }

  function toggleAudio() {
    const next = !muted;
    setSoundMuted(next);
    setMuted(next);
    if (!next) playClickSound();
  }

  return (
    <div className="sticky top-3 sm:top-5 z-40 px-3 sm:px-6 pointer-events-none">
      <header className="pointer-events-auto max-w-[1260px] mx-auto rounded-full bg-white/90 backdrop-blur-xl border border-[#E4E6EB] clay-surface px-4 sm:px-6 py-2.5 flex items-center justify-between transition-all">
        <button
          type="button"
          onMouseEnter={playHoverSound}
          onClick={() => go('home')}
          className="flex items-center gap-2.5 cursor-pointer group shrink-0"
        >
          <span className="w-7 h-7 rounded-full bg-[#0E0F0E] flex items-center justify-center relative transition-transform duration-300 group-hover:scale-105">
            <span className="w-2.5 h-2.5 rounded-full bg-[#C1F261] translate-x-0.5 transition-transform duration-300 group-hover:scale-110" />
          </span>
          <span className="font-bold text-[17px] tracking-tight text-[#0E0F0E]">
            LimeCut
          </span>
        </button>

        <nav className="hidden md:flex items-center gap-1.5">
          {NAV_ITEMS.map((item) => {
            const active = route === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onMouseEnter={playHoverSound}
                onClick={() => go(item.id)}
                className={`relative px-3.5 py-1.5 rounded-full text-[13px] transition-all duration-200 cursor-pointer ${
                  active
                    ? 'font-semibold text-[#0E0F0E] bg-[#F2F4F7]'
                    : 'font-medium text-[#6D7278] hover:text-[#0E0F0E] hover:bg-[#F7F8FA]'
                }`}
              >
                {item.label}
                {active && (
                  <span className="inline-block ml-1.5 w-1.5 h-1.5 rounded-full bg-[#0E0F0E] align-middle" />
                )}
              </button>
            );
          })}
        </nav>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onMouseEnter={playHoverSound}
            onClick={toggleAudio}
            title={muted ? 'Unmute UI sound effects' : 'Mute UI sound effects'}
            aria-label={muted ? 'Unmute UI sound effects' : 'Mute UI sound effects'}
            className="w-9 h-9 rounded-full border border-[#E6E8EC] hover:border-[#0E0F0E] bg-[#FAFAFB] flex items-center justify-center text-[#0E0F0E] transition-colors cursor-pointer"
          >
            {muted ? <VolumeX className="w-4 h-4 text-[#6D7278]" /> : <Volume2 className="w-4 h-4" />}
          </button>

          <div className="hidden sm:block">
            {route === 'studio' ? (
              <DarkArrowPill onClick={() => onNavigate('gallery')}>
                Sample Gallery
              </DarkArrowPill>
            ) : (
              <DarkArrowPill onClick={() => onNavigate('studio')}>
                Open Studio
              </DarkArrowPill>
            )}
          </div>

          <button
            type="button"
            onMouseEnter={playHoverSound}
            onClick={() => {
              playClickSound();
              setMenuOpen((o) => !o);
            }}
            className="md:hidden w-9 h-9 rounded-full border border-[#E6E8EC] hover:border-[#0E0F0E] flex items-center justify-center text-[#0E0F0E] cursor-pointer"
            aria-label="Toggle navigation"
          >
            {menuOpen ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
          </button>
        </div>
      </header>

      {/* Detached floating mobile drawer */}
      {menuOpen && (
        <div className="pointer-events-auto md:hidden max-w-[1260px] mx-auto mt-2 rounded-3xl bg-white/95 backdrop-blur-xl border border-[#E4E6EB] shadow-[0_18px_45px_-16px_rgba(0,0,0,0.18)] p-3 flex flex-wrap items-center gap-2 animate-fade-up">
          {NAV_ITEMS.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => go(item.id)}
              className={`px-3.5 py-1.5 rounded-full text-xs font-semibold cursor-pointer transition ${
                route === item.id
                  ? 'bg-[#0E0F0E] text-white'
                  : 'bg-[#F5F6F7] text-[#6D7278] hover:text-[#0E0F0E]'
              }`}
            >
              {item.label}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
