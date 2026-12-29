import React, { useState } from 'react';
import { 
  Sparkles,
  LayoutDashboard, 
  GitFork, 
  Share2, 
  Database, 
  Cpu, 
  FileCode2,
  Settings as SettingsIcon
} from 'lucide-react';
import { useFridayStore } from '../../store/useFridayStore';
import { sound } from '../../services/soundEngine';

interface NavItem {
  id: 'omni-core' | 'overview' | 'cot' | 'world' | 'memory' | 'resources' | 'artifacts' | 'settings';
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  shortLabel: string;
}

export const SideNav: React.FC = () => {
  const { activeTab, setTab } = useFridayStore();
  const [isExpanded, setIsExpanded] = useState(false);

  const navItems: NavItem[] = [
    { id: 'omni-core', label: 'Master Cockpit', icon: Sparkles, shortLabel: 'MAIN' },
    { id: 'overview', label: 'Modular Grid HUD', icon: LayoutDashboard, shortLabel: 'GRID' },
    { id: 'cot', label: 'CoT Reasoning', icon: GitFork, shortLabel: 'CoT' },
    { id: 'world', label: 'World Model Graph', icon: Share2, shortLabel: 'Graph' },
    { id: 'memory', label: 'Memory Tiers', icon: Database, shortLabel: 'Mem' },
    { id: 'resources', label: 'GPU & Compute', icon: Cpu, shortLabel: 'GPU' },
    { id: 'artifacts', label: 'Engineering & Diffs', icon: FileCode2, shortLabel: 'Diffs' },
    { id: 'settings', label: 'Control & Safety', icon: SettingsIcon, shortLabel: 'Ctrl' },
  ];

  const handleNavClick = (id: NavItem['id']) => {
    sound.playClick();
    setTab(id);
  };

  return (
    <aside 
      className={`bg-slate-panelDark/60 backdrop-blur-xl border-r border-teal-glow/8 flex flex-col py-4 select-none z-20 transition-all duration-500 ease-[cubic-bezier(0.16,1,0.3,1)] ${
        isExpanded ? 'w-56' : 'w-16'
      }`}
      onMouseEnter={() => setIsExpanded(true)}
      onMouseLeave={() => setIsExpanded(false)}
    >
      {/* Nav Items */}
      <nav className="flex-1 px-2 space-y-1.5">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => handleNavClick(item.id)}
              title={!isExpanded ? item.label : undefined}
              className={`w-full flex items-center rounded-xl transition-all duration-300 group relative overflow-hidden ${
                isExpanded ? 'px-3 py-2.5' : 'px-0 py-2.5 justify-center'
              } ${
                isActive
                  ? 'bg-teal-500/15 text-teal-glow shadow-hud-glow'
                  : 'text-slate-500 hover:text-slate-200 hover:bg-slate-800/40'
              }`}
            >
              {/* Active glow indicator bar */}
              {isActive && (
                <div className="absolute left-0 top-1.5 bottom-1.5 w-[3px] bg-teal-glow rounded-r-full shadow-[0_0_8px_rgba(0,240,255,0.6)]" />
              )}

              {/* Icon */}
              <div className={`flex-shrink-0 transition-all duration-200 ${isExpanded ? 'ml-2' : ''}`}>
                <Icon className={`w-[18px] h-[18px] transition-all duration-200 ${
                  isActive 
                    ? 'text-teal-glow drop-shadow-[0_0_8px_rgba(0,240,255,0.5)]' 
                    : 'text-slate-500 group-hover:text-teal-400'
                }`} />
              </div>

              {/* Label - shown when expanded */}
              {isExpanded && (
                <div className="ml-3 flex items-center justify-between w-full pr-1">
                  <span className={`text-[11px] font-mono tracking-wider whitespace-nowrap transition-all duration-200 ${
                    isActive ? 'font-bold text-teal-glow' : 'font-medium'
                  }`}>
                    {item.label}
                  </span>
                  <span className={`text-[8px] font-mono px-1 py-0.2 rounded ${
                    isActive ? 'bg-teal-400/20 text-teal-300' : 'text-slate-600'
                  }`}>
                    {item.shortLabel}
                  </span>
                </div>
              )}
            </button>
          );
        })}
      </nav>

      {/* Bottom status badge */}
      <div className="px-2 pt-3 border-t border-slate-800/40">
        <div className={`text-center transition-all duration-300 ${isExpanded ? 'opacity-100' : 'opacity-0'}`}>
          <div className="text-[8px] font-mono text-teal-500/60 tracking-[0.2em] uppercase font-bold">
            F.R.I.D.A.Y. CORTEX
          </div>
          <div className="text-[7px] font-mono text-slate-600 tracking-wider">
            QUANTUM AGI v1.0
          </div>
        </div>
      </div>
    </aside>
  );
};
