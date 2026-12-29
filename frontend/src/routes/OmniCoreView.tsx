import React from 'react';
import { 
  Zap, 
  Brain, 
  Cpu, 
  Activity, 
  Sparkles, 
  ShieldCheck, 
  Target, 
  Play, 
  Volume2, 
  Network,
  GitFork,
  Radio,
  Clock,
  Compass,
  CornerDownRight
} from 'lucide-react';
import { useFridayStore } from '../store/useFridayStore';
import { NeuralCoreCanvas } from '../components/Hologram/NeuralCoreCanvas';
import { AudioWaveformCanvas } from '../components/Hologram/AudioWaveformCanvas';
import { sound } from '../services/soundEngine';

export const OmniCoreView: React.FC = () => {
  const { 
    isAgiThinking, 
    isSpeaking, 
    isVoiceActive,
    toggleVoice,
    triggerCycle, 
    agiGoals, 
    agiThoughts,
    hardware,
    metrics,
    cotExecution,
    runCoT,
    sendChatMessage
  } = useFridayStore();

  const currentGpu = hardware ? Math.round(hardware.gpu.utilization) : 68;
  const currentCpu = metrics ? Math.round(metrics.cpu.percent) : 25;
  const currentRam = metrics ? Math.round(metrics.memory.percent) : 61;
  const gpuTemp = hardware ? hardware.gpu.temperature : 59;
  const localTps = hardware ? hardware.edgeCloud.localTps : 34.6;
  const cloudLatency = hardware ? hardware.edgeCloud.cloudLatencyMs : 142;

  const latestThought = agiThoughts[0] || {
    action: 'CORTEX_REASON',
    thought: 'CoT reasoning DAG synchronized across RTX 4050 tensor clusters and cloud fallback pool.',
    timestamp: 'Live'
  };

  const handleQuickAction = (text: string) => {
    sound.playTransmit();
    sendChatMessage(text);
  };

  const handleForceCycle = () => {
    sound.playReasoningEngaged();
    triggerCycle();
  };

  const handleDeepCoT = () => {
    sound.playReasoningEngaged();
    runCoT("Synthesize optimal edge-cloud hybrid workload distribution for zero-latency speech reasoning");
  };

  return (
    <div className="h-full flex flex-col justify-between space-y-4 font-mono select-none relative overflow-y-auto pr-1">
      {/* Top Cockpit Ticker Bar */}
      <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 glass-panel-dark rounded-xl border border-teal-glow/15 text-[10px] flex-shrink-0">
        <div className="flex items-center space-x-3">
          <div className="flex items-center space-x-1.5 text-teal-glow">
            <span className="w-2 h-2 rounded-full bg-teal-glow animate-breath" />
            <span className="font-bold tracking-wider">COGNITIVE CORE ONLINE</span>
          </div>
          <span className="text-slate-600 hidden sm:inline">|</span>
          <div className="hidden sm:flex items-center space-x-1.5 text-slate-400">
            <Cpu className="w-3 h-3 text-teal-400" />
            <span>RTX 4050: <strong className="text-teal-300 font-bold">{localTps} tok/s</strong></span>
          </div>
          <span className="text-slate-600 hidden md:inline">|</span>
          <div className="hidden md:flex items-center space-x-1.5 text-slate-400">
            <Network className="w-3 h-3 text-blue-400" />
            <span>CLOUD RTT: <strong className="text-blue-300 font-bold">{cloudLatency}ms</strong></span>
          </div>
        </div>

        <div className="flex items-center space-x-3 text-[10px]">
          <div className="flex items-center space-x-1.5 text-emerald-400">
            <ShieldCheck className="w-3.5 h-3.5" />
            <span className="tracking-wider font-semibold">AST SAFEGUARD ACTIVE</span>
          </div>
          <button
            onClick={handleForceCycle}
            disabled={isAgiThinking}
            className="flex items-center space-x-1 px-3 py-1 rounded-lg bg-teal-500/15 border border-teal-glow/30 hover:border-teal-glow text-teal-300 text-[10px] font-bold tracking-wider hover:bg-teal-500/25 transition-all shadow-hud-glow"
          >
            <Play className="w-3 h-3 fill-current" />
            <span>{isAgiThinking ? 'COMPUTING...' : 'FORCE CYCLE'}</span>
          </button>
        </div>
      </div>

      {/* Centerpiece: Living 3D Holographic Core & Orbital Flanks */}
      <div className="flex-1 grid grid-cols-1 xl:grid-cols-12 gap-4 items-center min-h-[460px]">
        {/* Left Flank: Hierarchical Goals & Hardware Matrix */}
        <div className="xl:col-span-3 flex flex-col space-y-3 h-full justify-between order-2 xl:order-1">
          {/* Active Hierarchical Directives */}
          <div className="glass-panel rounded-2xl p-4 space-y-3 border border-teal-glow/15 flex-1">
            <div className="flex items-center justify-between pb-2 border-b border-teal-glow/8">
              <span className="flex items-center space-x-1.5 text-[11px] font-bold text-slate-200 tracking-wider">
                <Target className="w-3.5 h-3.5 text-teal-glow" />
                <span>DIRECTIVE HIERARCHY</span>
              </span>
              <span className="text-[9px] px-1.5 py-0.5 rounded bg-teal-500/10 text-teal-400 border border-teal-500/20">
                {agiGoals.length} ACTIVE
              </span>
            </div>

            <div className="space-y-2.5 overflow-y-auto max-h-[220px] pr-1">
              {agiGoals.map((g, idx) => (
                <div key={g.id || `goal-${idx}`} className="p-2.5 rounded-xl bg-slate-900/50 border border-slate-800/80 hover:border-teal-glow/20 transition-all">
                  <div className="flex items-center justify-between text-[9px] mb-1">
                    <span className="text-amber-400 font-semibold">{(g.horizon || 'Immediate').toUpperCase()}</span>
                    <span className="text-teal-glow font-bold">{g.progress ?? 0}%</span>
                  </div>
                  <div className="text-[10px] font-bold text-slate-200 line-clamp-1">{g.title || 'Autonomous Directive'}</div>
                  <div className="mt-1.5 h-1 w-full bg-slate-800 rounded-full overflow-hidden">
                    <div 
                      className="h-full bg-gradient-to-r from-teal-500 to-teal-glow rounded-full shadow-[0_0_6px_rgba(0,240,255,0.4)]"
                      style={{ width: `${g.progress ?? 0}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Quick Hardware Vitals Card */}
          <div className="glass-panel-dark rounded-2xl p-3.5 border border-teal-glow/10 space-y-2">
            <div className="flex items-center justify-between text-[10px] text-slate-400 pb-1 border-b border-slate-800/60">
              <span className="flex items-center space-x-1">
                <Activity className="w-3 h-3 text-teal-glow" />
                <span>EDGE COMPUTE MESH</span>
              </span>
              <span className="text-emerald-400 font-bold">{gpuTemp}°C NOMINAL</span>
            </div>
            <div className="grid grid-cols-3 gap-2 text-center pt-1">
              <div className="p-2 rounded-lg bg-slate-900/60 border border-slate-800/80">
                <div className="text-[8px] text-slate-500">RTX 4050</div>
                <div className="text-sm font-bold text-teal-glow">{currentGpu}%</div>
              </div>
              <div className="p-2 rounded-lg bg-slate-900/60 border border-slate-800/80">
                <div className="text-[8px] text-slate-500">CPU LOAD</div>
                <div className="text-sm font-bold text-amber-400">{currentCpu}%</div>
              </div>
              <div className="p-2 rounded-lg bg-slate-900/60 border border-slate-800/80">
                <div className="text-[8px] text-slate-500">RAM (DDR5)</div>
                <div className="text-sm font-bold text-slate-200">{currentRam}%</div>
              </div>
            </div>
          </div>
        </div>

        {/* Center: Hero 3D Holographic Living Core */}
        <div className="xl:col-span-6 flex flex-col items-center justify-center relative order-1 xl:order-2">
          {/* Tactical Crosshair Reticles Overlay */}
          <div className="absolute top-2 left-6 text-[9px] text-teal-500/40 tracking-[0.2em]">
            [ + ] SYS.RADIAL: 360° / 60FPS
          </div>
          <div className="absolute top-2 right-6 text-[9px] text-teal-500/40 tracking-[0.2em]">
            QUANTUM ENTROPY: 0.0024
          </div>

          {/* 3D Living Neural Core Canvas */}
          <div className="relative my-2">
            <NeuralCoreCanvas
              isThinking={isAgiThinking}
              isSpeaking={isSpeaking}
              size={380}
              onClick={handleForceCycle}
            />

            {/* Orbiting HUD status pill */}
            <div className="absolute -bottom-2 left-1/2 -translate-x-1/2 flex items-center space-x-2 px-3 py-1 rounded-full glass-panel border border-teal-glow/30 text-[10px] tracking-wider z-10 shadow-hud-glow">
              <Sparkles className={`w-3 h-3 ${isAgiThinking ? 'text-amber-400 animate-spin' : 'text-teal-glow animate-pulse'}`} />
              <span className="text-slate-200 font-bold">
                {isAgiThinking ? 'DEEP COGNITIVE REASONING' : 'NEURAL CORE ACTIVE'}
              </span>
              <span className="text-teal-400">•</span>
              <span className="text-emerald-400 font-mono">99.4% COHERENCE</span>
            </div>
          </div>

          {/* Live Audio Spectrum Visualizer */}
          <div className="w-full max-w-[420px] px-4 mt-3">
            <AudioWaveformCanvas
              isActive={isVoiceActive}
              isSpeaking={isSpeaking}
              height={32}
              barCount={36}
            />
          </div>

          {/* Real-time Thought Stream Ticker */}
          <div className="w-full max-w-[520px] mt-3 p-3 rounded-xl glass-panel-dark border border-teal-glow/15 text-[10px] leading-relaxed">
            <div className="flex items-center justify-between text-slate-500 text-[9px] mb-1">
              <span className="flex items-center space-x-1 text-teal-glow font-bold">
                <CornerDownRight className="w-3 h-3" />
                <span>ACTIVE CORTEX STREAM: {latestThought.action}</span>
              </span>
              <span>{latestThought.timestamp}</span>
            </div>
            <p className="text-slate-200 italic font-mono pl-3 border-l-2 border-teal-glow/40">
              &quot;{latestThought.thought}&quot;
            </p>
          </div>
        </div>

        {/* Right Flank: Chain-of-Thought DAG & Edge-Cloud Status */}
        <div className="xl:col-span-3 flex flex-col space-y-3 h-full justify-between order-3">
          {/* Active CoT Pipeline Snapshot */}
          <div className="glass-panel rounded-2xl p-4 space-y-3 border border-teal-glow/15 flex-1">
            <div className="flex items-center justify-between pb-2 border-b border-teal-glow/8">
              <span className="flex items-center space-x-1.5 text-[11px] font-bold text-slate-200 tracking-wider">
                <GitFork className="w-3.5 h-3.5 text-teal-glow" />
                <span>COT REASONING DAG</span>
              </span>
              <button
                onClick={handleDeepCoT}
                className="text-[9px] px-2 py-0.5 rounded-md bg-teal-500/10 border border-teal-glow/20 text-teal-300 hover:bg-teal-500/20 transition-all font-semibold"
              >
                ENGAGE
              </button>
            </div>

            <div className="space-y-2 overflow-y-auto max-h-[220px] pr-1">
              {(cotExecution?.steps || []).map((s) => (
                <div key={s.id} className="p-2.5 rounded-xl bg-slate-900/50 border border-slate-800/80 text-[10px] space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="text-[8px] text-slate-500 uppercase">Stage 0{s.stepNumber} • {s.type}</span>
                    <span className="text-emerald-400 font-bold">{s.confidence}%</span>
                  </div>
                  <div className="text-[10px] font-bold text-slate-200">{s.title}</div>
                  <div className="text-[9px] text-slate-400/80 line-clamp-1">{s.detail}</div>
                </div>
              ))}
            </div>
          </div>

          {/* Edge-Cloud Mesh Readout */}
          <div className="glass-panel-dark rounded-2xl p-3.5 border border-teal-glow/10 space-y-2">
            <div className="flex items-center justify-between text-[10px] text-slate-400 pb-1 border-b border-slate-800/60">
              <span className="flex items-center space-x-1">
                <Radio className="w-3 h-3 text-blue-400" />
                <span>DUAL-MESH TOPOLOGY</span>
              </span>
              <span className="text-teal-400 font-mono text-[9px]">ZERO EGRESS</span>
            </div>
            <div className="grid grid-cols-2 gap-2 text-center pt-1">
              <div className="p-2 rounded-lg bg-teal-950/30 border border-teal-500/20">
                <div className="text-[8px] text-slate-400">EDGE THROUGHPUT</div>
                <div className="text-xs font-bold text-teal-glow">{localTps} <span className="text-[8px] font-normal">tok/s</span></div>
              </div>
              <div className="p-2 rounded-lg bg-blue-950/20 border border-blue-500/20">
                <div className="text-[8px] text-slate-400">CLOUD LATENCY</div>
                <div className="text-xs font-bold text-blue-400">{cloudLatency} <span className="text-[8px] font-normal">ms</span></div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Command Deck: Quick Tactical Directives */}
      <div className="glass-panel-dark rounded-2xl p-3 border border-teal-glow/15 flex items-center justify-between gap-2 overflow-x-auto flex-shrink-0">
        <span className="text-[10px] font-bold text-teal-glow/70 uppercase tracking-wider pl-2 flex-shrink-0 flex items-center space-x-1.5">
          <Zap className="w-3.5 h-3.5 text-teal-glow" />
          <span>AUTONOMOUS DIRECTIVES:</span>
        </span>

        <div className="flex items-center space-x-2">
          {[
            { label: '⚡ Run Recursive Self-Improvement Loop', prompt: 'Initiate recursive self-improvement verification cycle. Audit codebase architecture, optimize tensor utilization, and check safety gates.' },
            { label: '🧠 Synthesize Hybrid Edge-Cloud Route', prompt: 'Optimize edge-cloud hybrid inference pipeline for zero network egress and minimum latency on RTX 4050.' },
            { label: '🌐 Query Epistemic World Graph', prompt: 'Traverse epistemic world model graph and list all active node linkages for operator Bhavesh Khullar.' },
            { label: '🛡️ Audit AST Repair Watcher', prompt: 'Perform an AST self-healing integrity verification on all active modules and report recent patches.' },
          ].map((action, idx) => (
            <button
              key={idx}
              onClick={() => handleQuickAction(action.prompt)}
              className="px-3 py-1.5 rounded-xl bg-slate-900/60 border border-teal-glow/15 hover:border-teal-glow/50 text-slate-300 hover:text-teal-glow text-[10px] whitespace-nowrap transition-all duration-200 hover:bg-slate-800/60 flex-shrink-0"
            >
              {action.label}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
};
