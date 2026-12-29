import React, { useState, useEffect } from 'react';
import { 
  Mic, 
  MicOff, 
  Sun, 
  Moon, 
  Zap,
  Volume2,
  VolumeX,
  Sparkles,
  LayoutDashboard
} from 'lucide-react';
import { useFridayStore } from '../../store/useFridayStore';
import { sound } from '../../services/soundEngine';

export const TopBar: React.FC = () => {
  const { 
    theme, 
    toggleTheme, 
    isVoiceActive, 
    toggleVoice, 
    isSpeaking, 
    operator, 
    isAgiThinking,
    backendConnected,
    activeTab,
    setTab
  } = useFridayStore();

  const [currentTime, setCurrentTime] = useState<string>('');
  const [currentDate, setCurrentDate] = useState<string>('');
  const [isAudioEnabled, setIsAudioEnabled] = useState<boolean>(true);

  useEffect(() => {
    const updateTime = () => {
      const now = new Date();
      setCurrentTime(now.toLocaleTimeString([], { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' }));
      setCurrentDate(now.toLocaleDateString([], { weekday: 'short', month: 'short', day: 'numeric', year: 'numeric' }).toUpperCase());
    };
    updateTime();
    const timer = setInterval(updateTime, 1000);
    return () => clearInterval(timer);
  }, []);

  const handleSoundToggle = () => {
    const next = sound.toggleSound();
    setIsAudioEnabled(next);
  };

  const handleModeSwitch = (mode: 'omni-core' | 'overview') => {
    sound.playClick();
    setTab(mode);
  };

  return (
    <header className="h-14 px-5 bg-slate-panelDark/80 backdrop-blur-2xl flex items-center justify-between z-30 select-none relative">
      {/* Left: Arc Reactor Branding */}
      <div className="flex items-center space-x-5">
        <div 
          onClick={() => handleModeSwitch('omni-core')} 
          className="flex items-center space-x-3 group cursor-pointer"
          title="Return to Omni-Core Living Hologram"
        >
          <div className="relative flex items-center justify-center w-9 h-9">
            {/* Outer spinning ring */}
            <div className="absolute inset-0 rounded-full border border-teal-glow/30 arc-ring-spin" />
            {/* Inner reverse ring */}
            <div className="absolute inset-[3px] rounded-full border border-teal-500/20 arc-ring-spin-reverse" />
            {/* Core */}
            <div className="relative w-7 h-7 rounded-full bg-gradient-to-br from-teal-600/40 to-teal-900/60 flex items-center justify-center arc-pulse border border-teal-glow/40">
              <span className="text-teal-glow font-display text-xs font-black neon-text">◈</span>
            </div>
          </div>

          <div>
            <div className="flex items-center space-x-2.5">
              <span className="font-display font-black text-lg tracking-[0.2em] text-slate-50 group-hover:text-teal-glow transition-colors duration-300 neon-text-subtle">
                F.R.I.D.A.Y.
              </span>
              <span className="text-[9px] uppercase font-mono px-1.5 py-0.5 rounded-md bg-teal-500/10 text-teal-400 border border-teal-500/20 tracking-widest font-semibold">
                QUANTUM AGI
              </span>
            </div>
            <p className="text-[9px] text-slate-500 font-mono tracking-[0.15em] mt-0.5">
              AUTONOMOUS COGNITIVE COCKPIT
            </p>
          </div>
        </div>

        {/* Live Status Badges */}
        <div className="hidden lg:flex items-center space-x-2 pl-4 border-l border-slate-800/60">
          <div className={`flex items-center space-x-1.5 px-2.5 py-1 rounded-lg border ${
            !backendConnected
              ? 'bg-red-950/50 border-red-500/40'
              : 'bg-slate-900/50 border-slate-800/60'
          }`}>
            <div className="relative">
              <div className={`w-1.5 h-1.5 rounded-full ${
                !backendConnected ? 'bg-red-500' : isAgiThinking ? 'bg-amber-400' : 'bg-emerald-400'
              }`} />
              <div className={`absolute inset-0 w-1.5 h-1.5 rounded-full ${
                !backendConnected ? 'bg-red-500' : isAgiThinking ? 'bg-amber-400' : 'bg-emerald-400'
              } animate-ping opacity-75`} />
            </div>
            <span className={`text-[10px] font-mono font-medium tracking-wider ${
              !backendConnected ? 'text-red-400 font-bold' : 'text-slate-400'
            }`}>
              {!backendConnected ? 'DAEMON OFFLINE' : isAgiThinking ? 'REASONING' : 'NOMINAL'}
            </span>
          </div>

          <div className="flex items-center space-x-1 px-2.5 py-1 rounded-lg bg-slate-900/50 border border-slate-800/60">
            <Zap className="w-3 h-3 text-teal-glow/70" />
            <span className="text-[10px] font-mono text-slate-400 tracking-wide">HYBRID MESH</span>
          </div>

          {isSpeaking && (
            <div className="flex items-center space-x-1.5 px-2.5 py-1 rounded-full bg-teal-500/10 border border-teal-500/30 animate-glow-pulse">
              <Volume2 className="w-3 h-3 text-teal-glow" />
              <span className="text-[10px] font-mono text-teal-300 tracking-wider">VOCALIZING</span>
            </div>
          )}
        </div>
      </div>

      {/* Center: Flagship View Mode Switcher */}
      <div className="hidden md:flex items-center space-x-1.5 p-1 rounded-xl bg-slate-900/60 border border-teal-glow/15 select-none shadow-hud-glow">
        <button
          onClick={() => handleModeSwitch('omni-core')}
          className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-[10px] font-mono tracking-wider transition-all duration-300 ${
            activeTab === 'omni-core'
              ? 'bg-gradient-to-r from-teal-600/40 to-teal-500/40 border border-teal-glow/50 text-teal-glow font-bold shadow-hud-glow'
              : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/40'
          }`}
        >
          <Sparkles className="w-3.5 h-3.5" />
          <span>MASTER COCKPIT</span>
        </button>

        <button
          onClick={() => handleModeSwitch('overview')}
          className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-[10px] font-mono tracking-wider transition-all duration-300 ${
            activeTab === 'overview'
              ? 'bg-gradient-to-r from-teal-600/40 to-teal-500/40 border border-teal-glow/50 text-teal-glow font-bold shadow-hud-glow'
              : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/40'
          }`}
        >
          <LayoutDashboard className="w-3.5 h-3.5" />
          <span>MODULAR GRID</span>
        </button>
      </div>

      {/* Right: Audio, Voice, Clock, Operator */}
      <div className="flex items-center space-x-2.5">
        {/* Sound FX Toggle */}
        <button
          onClick={handleSoundToggle}
          title={isAudioEnabled ? "Sci-Fi Sound FX: ON (Click to Mute)" : "Sci-Fi Sound FX: MUTED (Click to Enable)"}
          className={`p-2 rounded-lg border text-[10px] transition-all duration-200 ${
            isAudioEnabled
              ? 'bg-slate-900/50 border-teal-glow/20 text-teal-400 hover:text-teal-glow'
              : 'bg-slate-900/50 border-slate-800 text-slate-600 hover:text-slate-400'
          }`}
        >
          {isAudioEnabled ? <Volume2 className="w-3.5 h-3.5" /> : <VolumeX className="w-3.5 h-3.5" />}
        </button>

        {/* Voice Recognition Toggle */}
        <button 
          onClick={toggleVoice}
          title={isVoiceActive ? "Voice Input: ACTIVE" : "Voice Input: MUTED"}
          className={`flex items-center space-x-1.5 px-2.5 py-1.5 rounded-lg border text-[10px] font-mono tracking-wider transition-all duration-300 ${
            isVoiceActive 
              ? 'bg-teal-500/15 border-teal-glow/40 text-teal-glow shadow-hud-glow' 
              : 'bg-slate-900/50 border-slate-800 text-slate-500 hover:text-slate-300 hover:border-slate-700'
          }`}
        >
          {isVoiceActive ? <Mic className="w-3.5 h-3.5" /> : <MicOff className="w-3.5 h-3.5" />}
          <span className="hidden sm:inline">{isVoiceActive ? 'VOICE ON' : 'VOICE'}</span>
        </button>

        {/* Theme Toggle */}
        <button 
          onClick={toggleTheme}
          className="p-2 rounded-lg bg-slate-900/50 border border-slate-800 hover:border-slate-700 text-slate-400 hover:text-teal-glow transition-all duration-200"
        >
          {theme === 'dark' ? <Moon className="w-3.5 h-3.5" /> : <Sun className="w-3.5 h-3.5 text-amber-400" />}
        </button>

        {/* Digital Clock */}
        <div className="text-right pl-3 hidden sm:block border-l border-slate-800/60">
          <div className="text-sm font-mono font-bold tracking-[0.2em] data-readout">
            {currentTime || '00:00:00'}
          </div>
          <div className="text-[8px] font-mono text-slate-500 tracking-[0.15em]">
            {currentDate || 'CALIBRATING'}
          </div>
        </div>

        {/* Operator Profile */}
        <div className="flex items-center space-x-2.5 pl-3 border-l border-slate-800/60">
          <div className="relative">
            <div className="w-8 h-8 rounded-full bg-gradient-to-br from-teal-500 to-teal-700 flex items-center justify-center font-bold text-[11px] text-white ring-2 ring-teal-500/30 shadow-lg">
              BK
            </div>
            <div className="absolute -bottom-0.5 -right-0.5 w-2.5 h-2.5 rounded-full bg-emerald-400 border-2 border-slate-900 status-online" />
          </div>
          <div className="hidden xl:block text-left">
            <div className="text-[11px] font-semibold text-slate-200 tracking-wide">{operator}</div>
            <div className="text-[8px] font-mono text-teal-500 font-medium tracking-[0.1em]">PRIMARY OPERATOR</div>
          </div>
        </div>
      </div>
    </header>
  );
};
