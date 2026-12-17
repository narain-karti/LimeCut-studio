import { DarkArrowPill } from './Buttons';

const NAV_ITEMS = [
  { id: 'home', label: 'Home' },
  { id: 'studio', label: 'Studio' },
  { id: 'gallery', label: 'Gallery' },
  { id: 'pipeline', label: 'Pipeline' },
  { id: 'faq', label: 'FAQ' },
];

export function Navbar({ route, onNavigate }) {
  return (
    <header className="flex items-center justify-between px-5 sm:px-10 lg:px-14 py-6 border-b border-[#F2F3F5]">
      <button
        type="button"
        onClick={() => onNavigate('home')}
        className="flex items-center gap-2.5 cursor-pointer group"
      >
        <span className="w-7 h-7 rounded-full bg-[#0E0F0E] flex items-center justify-center relative">
          <span className="w-2.5 h-2.5 rounded-full bg-[#C1F261] translate-x-0.5" />
        </span>
        <span className="font-bold text-[17px] tracking-tight text-[#0E0F0E]">
          LimeCut
        </span>
      </button>

      <nav className="hidden md:flex items-center gap-7">
        {NAV_ITEMS.map((item) => {
          const active = route === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onNavigate(item.id)}
              className={`relative text-[13px] transition-colors cursor-pointer ${
                active
                  ? 'font-semibold text-[#0E0F0E]'
                  : 'font-medium text-[#6D7278] hover:text-[#0E0F0E]'
              }`}
            >
              {item.label}
              {active && (
                <span className="absolute -bottom-2 left-1/2 -translate-x-1/2 w-1.5 h-1.5 rounded-full bg-[#C1F261]" />
              )}
            </button>
          );
        })}
      </nav>

      <div className="flex items-center gap-2">
        <div className="flex md:hidden items-center gap-1 mr-1">
          {['home', 'studio', 'gallery'].map((m) => (
            <button
              key={m}
              type="button"
              onClick={() => onNavigate(m)}
              className={`px-2.5 py-1 rounded-full text-xs capitalize ${
                route === m ? 'bg-[#C1F261] text-[#0E0F0E] font-semibold' : 'text-[#6D7278]'
              }`}
            >
              {m}
            </button>
          ))}
        </div>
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
    </header>
  );
}
