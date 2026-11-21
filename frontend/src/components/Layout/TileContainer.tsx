import React, { useState } from 'react';
import { 
  Maximize2, 
  Minimize2, 
  X 
} from 'lucide-react';
import { TileId } from '../../types';
import { useFridayStore } from '../../store/useFridayStore';

interface TileContainerProps {
  id: TileId;
  title: string;
  icon?: React.ReactNode;
  badge?: string;
  badgeColor?: 'teal' | 'amber' | 'emerald' | 'slate';
  colSpan?: number;
  actions?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}

export const TileContainer: React.FC<TileContainerProps> = ({
  id,
  title,
  icon,
  badge,
  badgeColor = 'teal',
  colSpan = 1,
  actions,
  children,
  className = '',
}) => {
  const { toggleTile } = useFridayStore();
  const [isExpanded, setIsExpanded] = useState<boolean>(false);

  const getColSpanClass = (span: number) => {
    if (isExpanded) return 'col-span-12';
    switch (span) {
      case 1: return 'col-span-12 sm:col-span-6 lg:col-span-3';
      case 2: return 'col-span-12 lg:col-span-6';
      case 3: return 'col-span-12 lg:col-span-8';
      case 4:
      case 6: return 'col-span-12 lg:col-span-6';
      default: return 'col-span-12';
    }
  };

  const badgeStyles = {
    teal: 'bg-teal-500/10 text-teal-400 border-teal-500/20',
    amber: 'bg-amber-500/10 text-amber-400 border-amber-500/20',
    emerald: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
    slate: 'bg-slate-800/60 text-slate-400 border-slate-700/50',
  };

  return (
    <div 
      className={`glass-panel glass-shine rounded-2xl flex flex-col relative overflow-hidden transition-all duration-500 ${getColSpanClass(colSpan)} ${
        isExpanded ? 'h-[85vh] z-40 fixed inset-6 md:inset-10' : 'min-h-[360px]'
      } ${className}`}
    >
      {/* Chamfered corners */}
      <div className="hud-corner-tl" />
      <div className="hud-corner-tr" />
      <div className="hud-corner-bl" />
      <div className="hud-corner-br" />

      {/* Header */}
      <div className="px-4 py-3 border-b border-teal-glow/8 flex items-center justify-between select-none relative">
        {/* Subtle bottom glow line */}
        <div className="absolute bottom-0 left-4 right-4 h-[1px] bg-gradient-to-r from-transparent via-teal-glow/15 to-transparent" />

        <div className="flex items-center space-x-2.5">
          <div className="text-teal-glow/70">
            {icon || <span className="text-teal-glow">◈</span>}
          </div>
          <h3 className="text-[11px] font-mono font-semibold tracking-[0.1em] text-slate-300 uppercase">
            {title}
          </h3>
          {badge && (
            <span className={`text-[9px] font-mono px-1.5 py-0.5 rounded-md border ${badgeStyles[badgeColor]}`}>
              {badge}
            </span>
          )}
        </div>

        {/* Controls */}
        <div className="flex items-center space-x-1">
          {actions}

          <button
            onClick={() => setIsExpanded(!isExpanded)}
            className="p-1.5 rounded-lg hover:bg-slate-800/50 text-slate-500 hover:text-teal-glow transition-all duration-200"
          >
            {isExpanded ? <Minimize2 className="w-3 h-3" /> : <Maximize2 className="w-3 h-3" />}
          </button>

          <button
            onClick={() => toggleTile(id)}
            className="p-1.5 rounded-lg hover:bg-red-500/10 text-slate-500 hover:text-red-400 transition-all duration-200"
          >
            <X className="w-3 h-3" />
          </button>
        </div>
      </div>

      {/* Content Area */}
      <div className="p-4 flex-1 overflow-y-auto font-sans relative">
        {children}
      </div>
    </div>
  );
};
