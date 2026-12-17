import { ArrowRight, ArrowUpRight } from 'lucide-react';
import { playClickSound, playHoverSound } from '../sound';

export function LimeArrowPill({ children, onClick, disabled, type = 'button', className = '' }) {
  return (
    <button
      type={type}
      onMouseEnter={() => !disabled && playHoverSound()}
      onClick={(e) => {
        if (!disabled) playClickSound();
        if (onClick) onClick(e);
      }}
      disabled={disabled}
      className={`group inline-flex items-center gap-3 rounded-full bg-[#C1F261] hover:bg-[#B2E847] clay-lime active:scale-[0.97] disabled:opacity-50 disabled:cursor-not-allowed text-[#0E0F0E] font-semibold text-sm pl-6 pr-2 py-2 transition-all duration-200 hover:-translate-y-0.5 cursor-pointer ${className}`}
    >
      <span>{children}</span>
      <span className="w-8 h-8 rounded-full bg-[#0E0F0E] text-white flex items-center justify-center transition-transform duration-200 group-hover:rotate-12">
        <ArrowUpRight className="w-4 h-4" />
      </span>
    </button>
  );
}

export function DarkArrowPill({ children, onClick, disabled, type = 'button', className = '' }) {
  return (
    <button
      type={type}
      onMouseEnter={() => !disabled && playHoverSound()}
      onClick={(e) => {
        if (!disabled) playClickSound();
        if (onClick) onClick(e);
      }}
      disabled={disabled}
      className={`group inline-flex items-center gap-3 rounded-full bg-[#0E0F0E] hover:bg-[#1E201E] clay-dark active:scale-[0.97] disabled:opacity-50 disabled:cursor-not-allowed text-white font-medium text-sm pl-5 pr-1.5 py-1.5 transition-all duration-200 hover:-translate-y-0.5 cursor-pointer ${className}`}
    >
      <span>{children}</span>
      <span className="w-7 h-7 rounded-full bg-[#C1F261] text-[#0E0F0E] flex items-center justify-center transition-transform duration-200 group-hover:translate-x-0.5">
        <ArrowRight className="w-3.5 h-3.5" />
      </span>
    </button>
  );
}

export function CompactDarkPill({ children, onClick, disabled, type = 'button', className = '' }) {
  return (
    <button
      type={type}
      onMouseEnter={() => !disabled && playHoverSound()}
      onClick={(e) => {
        if (!disabled) playClickSound();
        if (onClick) onClick(e);
      }}
      disabled={disabled}
      className={`group inline-flex items-center gap-2 rounded-full bg-[#0E0F0E] hover:bg-[#222422] clay-dark active:scale-[0.97] disabled:opacity-50 text-white font-medium text-sm px-6 py-3 transition-all duration-200 hover:-translate-y-0.5 cursor-pointer ${className}`}
    >
      <span>{children}</span>
      <ArrowUpRight className="w-4 h-4 transition-transform duration-200 group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
    </button>
  );
}

export function SpecChip({ icon: Icon, label, value }) {
  return (
    <div
      onMouseEnter={playHoverSound}
      className="flex items-center gap-3 group transition-transform duration-200 hover:-translate-y-0.5"
    >
      <div className="w-10 h-10 rounded-full border border-[#E6E8EC] group-hover:border-[#0E0F0E] bg-white clay-surface flex items-center justify-center text-[#0E0F0E] shrink-0 transition-colors">
        <Icon className="w-4 h-4" />
      </div>
      <div className="leading-tight">
        <div className="text-[11px] font-medium text-[#6D7278]">{label}</div>
        <div className="text-xs font-semibold text-[#0E0F0E] mt-0.5">{value}</div>
      </div>
    </div>
  );
}
