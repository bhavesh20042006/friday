import React, { useState, useRef, useEffect } from 'react';
import { 
  Send, 
  Mic, 
  Terminal, 
  ShieldAlert, 
  ShieldCheck,
  Code2, 
  Volume2, 
  Check, 
  X,
  Bot,
  Brain,
  Copy,
  CheckCheck,
  Sparkles,
  Zap,
  Cpu,
  Activity,
  Network,
  GitFork,
  Radio,
  Clock,
  Target,
  Play,
  Pause,
  Database,
  Share2,
  FileCode2,
  Maximize2,
  Minimize2,
  CornerDownRight,
  RefreshCw,
  Search,
  Tag,
  Flame,
  Thermometer,
  Layers
} from 'lucide-react';
import { useFridayStore } from '../store/useFridayStore';
import { sound } from '../services/soundEngine';
import { NeuralCoreCanvas } from '../components/Hologram/NeuralCoreCanvas';
import { AudioWaveformCanvas } from '../components/Hologram/AudioWaveformCanvas';
import { WorldModelTile } from '../components/Tiles/WorldModelTile';
import { CoTPipelineTile } from '../components/Tiles/CoTPipelineTile';
import { CoTStep } from '../types';

export const MasterCockpit: React.FC = () => {
  const { 
    messages, 
    sendChatMessage, 
    isAgiThinking, 
    isSpeaking,
    isVoiceActive,
    toggleVoice,
    safetyApprovalPending, 
    approveAction,
    speak,
    runCoT,
    cotExecution,
    isExecutingCoT,
    hardware,
    metrics,
    agiGoals,
    agiThoughts,
    triggerCycle,
    toggleGoalStatus,
    selfHealingLogs,
    memoryLayers,
    setTab
  } = useFridayStore();

  const [inputVal, setInputVal] = useState<string>('');
  const [isRecording, setIsRecording] = useState<boolean>(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [activeLeftTab, setActiveLeftTab] = useState<'vitals' | 'healing'>('vitals');
  const [activeRightTab, setActiveRightTab] = useState<'world' | 'memory' | 'goals'>('world');
  const [inspectedCoTStep, setInspectedCoTStep] = useState<CoTStep | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const currentGpu = hardware ? Math.round(hardware.gpu.utilization) : 68;
  const currentCpu = metrics ? Math.round(metrics.cpu.percent) : 25;
  const currentRam = metrics ? Math.round(metrics.memory.percent) : 61;
  const gpuTemp = hardware ? hardware.gpu.temperature : 59;
  const vramUsed = hardware ? hardware.gpu.vramUsed.toFixed(1) : '4.1';
  const localTps = hardware ? hardware.edgeCloud.localTps : 34.6;
  const cloudLatency = hardware ? hardware.edgeCloud.cloudLatencyMs : 142;

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isAgiThinking]);

  const handleSend = (e: React.FormEvent) => {
    e.preventDefault();
    if (inputVal.trim()) {
      sound.playTransmit();
      sendChatMessage(inputVal);
      setInputVal('');
    }
  };

  const handleQuickDirective = (text: string) => {
    sound.playTransmit();
    sendChatMessage(text);
  };

  const handleDeepCoTDirective = (problem: string) => {
    sound.playReasoningEngaged();
    runCoT(problem);
  };

  const toggleMic = () => {
    sound.playClick();
    if (!isRecording) {
      setIsRecording(true);
      setTimeout(() => {
        setIsRecording(false);
        sound.playTransmit();
        sendChatMessage("Perform a comprehensive status verification of all neural modules and local GPU load.");
      }, 3000);
    } else {
      setIsRecording(false);
    }
  };

  const handleCopy = (id: string, text: string) => {
    try {
      navigator.clipboard.writeText(text);
      sound.playClick();
      setCopiedId(id);
      setTimeout(() => setCopiedId(null), 2000);
    } catch {}
  };

  const handleForceCycle = () => {
    sound.playReasoningEngaged();
    triggerCycle();
  };

  const activeCoTSteps = cotExecution?.steps || [];
  const latestThought = agiThoughts[0] || {
    action: 'CORTEX_REASON',
    thought: 'CoT reasoning DAG synchronized across RTX 4050 tensor clusters and cloud fallback pool.',
    timestamp: 'Live'
  };

  return (
    <div className="h-full flex flex-col space-y-3 font-mono select-none overflow-hidden text-slate-200">
      {/* ============================================================
          TOP TELEMETRY HUD TICKER TAPE
          ============================================================ */}
      <div className="flex items-center justify-between px-4 py-2 glass-panel-dark rounded-xl border border-teal-glow/20 text-[10px] flex-shrink-0 relative overflow-hidden">
        {/* Subtle cyan animated laser beam across ticker */}
        <div className="absolute top-0 left-0 right-0 h-[1px] bg-gradient-to-r from-transparent via-teal-glow to-transparent opacity-70 animate-shimmer" />

        <div className="flex items-center space-x-4 overflow-x-auto">
          {/* Core state */}
          <div className="flex items-center space-x-1.5 flex-shrink-0">
            <div className="relative">
              <span className={`w-2 h-2 rounded-full block ${isAgiThinking ? 'bg-amber-400' : 'bg-teal-glow'}`} />
              <span className={`absolute inset-0 w-2 h-2 rounded-full block animate-ping opacity-60 ${isAgiThinking ? 'bg-amber-400' : 'bg-teal-glow'}`} />
            </div>
            <span className="text-teal-glow font-bold tracking-wider">
              {isAgiThinking ? 'QUANTUM REASONING ACTIVE' : 'F.R.I.D.A.Y. CORTEX SYNCHRONIZED'}
            </span>
          </div>

          <span className="text-slate-700">|</span>

          {/* RTX 4050 status */}
          <div className="flex items-center space-x-1.5 flex-shrink-0 text-slate-300">
            <Cpu className="w-3.5 h-3.5 text-teal-400" />
            <span>RTX 4050: <strong className="text-teal-glow font-bold">{localTps} tok/s</strong> (Zero-Copy)</span>
          </div>

          <span className="text-slate-700">|</span>

          {/* Cloud latency */}
          <div className="flex items-center space-x-1.5 flex-shrink-0 text-slate-300">
            <Network className="w-3.5 h-3.5 text-blue-400" />
            <span>CLOUD RTT: <strong className="text-blue-300 font-bold">{cloudLatency}ms</strong> (TLS 1.3)</span>
          </div>

          <span className="text-slate-700">|</span>

          {/* VRAM & Temp */}
          <div className="flex items-center space-x-1.5 flex-shrink-0 text-slate-300">
            <Thermometer className="w-3.5 h-3.5 text-emerald-400" />
            <span>VRAM: <strong className="text-teal-300">{vramUsed}/6.0 GB</strong> • {gpuTemp}°C</span>
          </div>
        </div>

        <div className="flex items-center space-x-3 flex-shrink-0 pl-3">
          <div className="flex items-center space-x-1.5 text-emerald-400 font-semibold text-[9px] px-2 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/20">
            <ShieldCheck className="w-3 h-3" />
            <span className="hidden sm:inline">DEFCON-1 OPTIMAL</span>
          </div>
          <button
            onClick={handleForceCycle}
            disabled={isAgiThinking}
            className="flex items-center space-x-1 px-2.5 py-1 rounded-lg bg-teal-500/20 border border-teal-glow/40 hover:border-teal-glow text-teal-300 text-[9px] font-bold tracking-wider hover:bg-teal-500/30 transition-all shadow-hud-glow"
          >
            <Play className="w-2.5 h-2.5 fill-current" />
            <span>{isAgiThinking ? 'REASONING...' : 'FORCE CYCLE'}</span>
          </button>
        </div>
      </div>

      {/* ============================================================
          MAIN 3-COLUMN MASTER COCKPIT GRID
          ============================================================ */}
      <div className="flex-1 grid grid-cols-12 gap-3 min-h-0 overflow-hidden">
        {/* ============================================================
            LEFT FLANK: ARC CORE & HARDWARE TELEMETRY (3 Cols)
            ============================================================ */}
        <div className="col-span-12 lg:col-span-3 flex flex-col space-y-3 min-h-0 overflow-hidden">
          {/* Card 1: 3D Living Neural Core & Acoustic Spectrum */}
          <div className="glass-panel rounded-2xl p-3 flex flex-col items-center justify-between relative overflow-hidden border border-teal-glow/15 flex-shrink-0">
            <div className="hud-corner-tl" />
            <div className="hud-corner-tr" />

            {/* Header */}
            <div className="w-full flex items-center justify-between pb-1 border-b border-teal-glow/10 text-[10px]">
              <span className="flex items-center space-x-1.5 text-teal-glow font-bold tracking-wider">
                <Sparkles className="w-3.5 h-3.5" />
                <span>NEURAL ARC CORE</span>
              </span>
              <span className="text-[8px] px-1.5 py-0.5 rounded bg-teal-500/10 text-teal-300 border border-teal-500/20">
                360° 60FPS
              </span>
            </div>

            {/* 3D Rotating Canvas Core with HUD Orbit Rings */}
            <div className="relative py-2 w-full flex items-center justify-center">
              {/* Outer HUD ring */}
              <div className="absolute inset-0 flex items-center justify-center pointer-events-none opacity-40">
                <div className="w-[185px] h-[185px] rounded-full border border-dashed border-teal-glow/40 animate-spin-slow" />
              </div>
              <div className="absolute inset-0 flex items-center justify-center pointer-events-none opacity-25">
                <div className="w-[155px] h-[155px] rounded-full border border-teal-500/30" />
              </div>

              {/* Core Canvas */}
              <NeuralCoreCanvas
                isThinking={isAgiThinking}
                isSpeaking={isSpeaking}
                size={175}
                onClick={handleForceCycle}
              />

              <div className="absolute -bottom-1 left-1/2 -translate-x-1/2 px-2.5 py-0.5 rounded-full bg-slate-950/90 border border-teal-glow/40 text-[8px] text-teal-300 whitespace-nowrap shadow-hud-glow flex items-center space-x-1.5">
                <span className={`w-1.5 h-1.5 rounded-full ${isAgiThinking ? 'bg-amber-400 animate-ping' : 'bg-emerald-400 animate-pulse'}`} />
                <span className="font-bold tracking-wider">{isAgiThinking ? 'CORTEX RECURSIVE REASONING' : 'COHERENCE: 99.8% OPTIMAL'}</span>
              </div>
            </div>

            {/* Acoustic Waveform Ribbon */}
            <div className="w-full pt-2">
              <div className="flex items-center justify-between text-[8px] text-slate-400 mb-1">
                <span className="tracking-wider font-semibold">ACOUSTIC SPECTRUM // 16kHz VAD</span>
                <span className="text-teal-glow font-bold">{isSpeaking ? 'VOCALIZING' : 'SYNCHRONIZED'}</span>
              </div>
              <AudioWaveformCanvas
                isActive={isVoiceActive || isRecording}
                isSpeaking={isSpeaking}
                height={24}
                barCount={30}
              />
            </div>
          </div>

          {/* Card 2: Telemetry & Hardware Matrix / Self-Healing Switcher */}
          <div className="glass-panel-dark rounded-2xl p-3 flex-1 flex flex-col border border-teal-glow/15 min-h-0 overflow-hidden">
            {/* Tab switch */}
            <div className="flex items-center justify-between pb-2 border-b border-teal-glow/10 text-[10px] flex-shrink-0">
              <div className="flex items-center space-x-1">
                <button
                  onClick={() => { sound.playClick(); setActiveLeftTab('vitals'); }}
                  className={`px-2 py-0.5 rounded-md transition-all ${
                    activeLeftTab === 'vitals'
                      ? 'bg-teal-500/20 text-teal-glow border border-teal-glow/40 font-bold'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  RTX 4050 MATRIX
                </button>
                <button
                  onClick={() => { sound.playClick(); setActiveLeftTab('healing'); }}
                  className={`px-2 py-0.5 rounded-md transition-all ${
                    activeLeftTab === 'healing'
                      ? 'bg-teal-500/20 text-teal-glow border border-teal-glow/40 font-bold'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  AST HEALING ({selfHealingLogs.length})
                </button>
              </div>

              <button
                onClick={() => setTab('resources')}
                title="Expand to Fullscreen Hardware Telemetry"
                className="text-slate-400 hover:text-teal-glow p-0.5"
              >
                <Maximize2 className="w-3 h-3" />
              </button>
            </div>

            {/* Content: Vitals */}
            {activeLeftTab === 'vitals' ? (
              <div className="flex-1 overflow-y-auto space-y-2.5 pt-2 pr-1 min-h-0">
                {/* 4 Mini Radial Metric Cards with Glowing Progress Bars */}
                <div className="grid grid-cols-2 gap-2 text-center">
                  <div className="p-2 rounded-xl bg-slate-900/80 border border-slate-800/90 shadow-sm">
                    <div className="text-[8px] text-slate-400 uppercase tracking-wider">RTX 4050 GPU</div>
                    <div className="text-base font-bold text-teal-glow">{currentGpu}%</div>
                    <div className="text-[8px] text-teal-300/80">{vramUsed} / 6.0 GB</div>
                    <div className="mt-1.5 h-1 w-full bg-slate-800 rounded-full overflow-hidden">
                      <div className="h-full bg-gradient-to-r from-teal-500 to-teal-glow rounded-full shadow-[0_0_6px_#00f0ff]" style={{ width: `${currentGpu}%` }} />
                    </div>
                  </div>

                  <div className="p-2 rounded-xl bg-slate-900/80 border border-slate-800/90 shadow-sm">
                    <div className="text-[8px] text-slate-400 uppercase tracking-wider">CPU LOAD</div>
                    <div className="text-base font-bold text-amber-400">{currentCpu}%</div>
                    <div className="text-[8px] text-slate-300">16 Threads</div>
                    <div className="mt-1.5 h-1 w-full bg-slate-800 rounded-full overflow-hidden">
                      <div className="h-full bg-gradient-to-r from-amber-500 to-amber-300 rounded-full shadow-[0_0_6px_#fbbf24]" style={{ width: `${currentCpu}%` }} />
                    </div>
                  </div>

                  <div className="p-2 rounded-xl bg-slate-900/80 border border-slate-800/90 shadow-sm">
                    <div className="text-[8px] text-slate-400 uppercase tracking-wider">DDR5 RAM</div>
                    <div className="text-base font-bold text-blue-400">{currentRam}%</div>
                    <div className="text-[8px] text-slate-300">Zero Paging</div>
                    <div className="mt-1.5 h-1 w-full bg-slate-800 rounded-full overflow-hidden">
                      <div className="h-full bg-gradient-to-r from-blue-500 to-blue-400 rounded-full shadow-[0_0_6px_#60a5fa]" style={{ width: `${currentRam}%` }} />
                    </div>
                  </div>

                  <div className="p-2 rounded-xl bg-slate-900/80 border border-slate-800/90 shadow-sm">
                    <div className="text-[8px] text-slate-400 uppercase tracking-wider">GPU TEMP</div>
                    <div className="text-base font-bold text-emerald-400">{gpuTemp}°C</div>
                    <div className="text-[8px] text-emerald-300">Active Cool</div>
                    <div className="mt-1.5 h-1 w-full bg-slate-800 rounded-full overflow-hidden">
                      <div className="h-full bg-gradient-to-r from-emerald-500 to-emerald-400 rounded-full shadow-[0_0_6px_#34d399]" style={{ width: `${(gpuTemp / 100) * 100}%` }} />
                    </div>
                  </div>
                </div>

                {/* Dual-Mesh Bridge Info */}
                <div className="p-2.5 rounded-xl bg-slate-900/60 border border-teal-glow/15 space-y-1.5 text-[9px]">
                  <div className="flex items-center justify-between text-slate-200 font-bold">
                    <span className="flex items-center space-x-1.5 text-teal-300">
                      <Radio className="w-3 h-3 text-teal-glow animate-pulse" />
                      <span>HYBRID MESH TOPOLOGY</span>
                    </span>
                    <span className="text-emerald-400 font-semibold text-[8px] px-1.5 py-0.2 rounded bg-emerald-500/10 border border-emerald-500/20">SYNCED</span>
                  </div>
                  <div className="flex items-center justify-between pt-1 border-t border-slate-800/80">
                    <span className="text-slate-400">Local Engine:</span>
                    <span className="text-teal-300 font-bold">DeepSeek-R1 (RTX 4050)</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-400">Cloud Muscle:</span>
                    <span className="text-blue-300 font-bold">Claude 3.5 Sonnet</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-400">Zero-Egress:</span>
                    <span className="text-emerald-400 font-bold">ACTIVE (Local-First)</span>
                  </div>
                </div>

                {/* Autonomous Deliberation Monologue */}
                <div className="p-2.5 rounded-xl bg-slate-950/80 border border-teal-glow/20 text-[9px] space-y-1 shadow-hud-card">
                  <div className="flex items-center justify-between">
                    <span className="text-teal-glow font-bold flex items-center space-x-1.5">
                      <div className="w-1.5 h-1.5 rounded-full bg-teal-glow animate-ping" />
                      <span>{latestThought.action}</span>
                    </span>
                    <span className="text-slate-400 text-[8px]">{latestThought.timestamp}</span>
                  </div>
                  <p className="text-slate-200 italic font-mono leading-relaxed pl-2 border-l-2 border-teal-glow/40">
                    &quot;{latestThought.thought}&quot;
                  </p>
                </div>
              </div>
            ) : (
              /* Content: Self-Healing AST logs */
              <div className="flex-1 overflow-y-auto space-y-2 pt-2 pr-1 min-h-0 text-[10px]">
                {selfHealingLogs.map((log) => (
                  <div key={log.id} className="p-2 rounded-xl bg-slate-900/60 border border-slate-800 space-y-1">
                    <div className="flex items-center justify-between text-[8px]">
                      <span className="text-teal-glow font-bold truncate max-w-[140px]">{log.component}</span>
                      <span className="text-slate-500">{log.timestamp}</span>
                    </div>
                    <div className="text-[9px] text-red-300 bg-red-950/20 px-1.5 py-0.5 rounded border border-red-500/20">
                      {log.error}
                    </div>
                    <div className="text-[9px] text-emerald-300 flex items-center space-x-1">
                      <Check className="w-3 h-3 text-emerald-400" />
                      <span>{log.resolution}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* ============================================================
            CENTER HERO STAGE: COT REASONING DAG + NEURAL CHAT (6 Cols)
            ============================================================ */}
        <div className="col-span-12 lg:col-span-6 flex flex-col space-y-3 min-h-0 overflow-hidden">
          {/* Top Bar: Chain-of-Thought Reasoning Flow Dynamic Ribbon */}
          <div className="glass-panel-dark rounded-2xl p-3 border border-teal-glow/20 flex flex-col space-y-2 flex-shrink-0 relative overflow-hidden">
            <div className="hud-corner-tl" />
            <div className="hud-corner-tr" />

            <div className="flex items-center justify-between text-[10px] pb-1 border-b border-teal-glow/10">
              <span className="flex items-center space-x-1.5 text-teal-glow font-bold tracking-wider">
                <GitFork className="w-3.5 h-3.5" />
                <span>CHAIN-OF-THOUGHT REASONING PIPELINE (DAG)</span>
              </span>
              <div className="flex items-center space-x-2">
                <span className="text-[9px] text-emerald-400 font-bold">
                  OVERALL: {cotExecution?.overallConfidence || 97.4}%
                </span>
                <button
                  onClick={() => setTab('cot')}
                  title="Expand to Fullscreen CoT Pipeline"
                  className="text-slate-500 hover:text-teal-glow p-0.5"
                >
                  <Maximize2 className="w-3 h-3" />
                </button>
              </div>
            </div>

            {/* Stages ribbon with DAG visual flow */}
            <div className="flex items-center space-x-1.5 overflow-x-auto pb-1 pt-0.5">
              {activeCoTSteps.map((step, idx) => {
                const isSelected = inspectedCoTStep?.id === step.id;
                return (
                  <React.Fragment key={step.id}>
                    <div
                      onClick={() => { sound.playClick(); setInspectedCoTStep(isSelected ? null : step); }}
                      className={`flex-1 min-w-[125px] p-2 rounded-xl border transition-all duration-200 cursor-pointer select-none relative group ${
                        isSelected
                          ? 'bg-teal-950/90 border-teal-glow shadow-[0_0_12px_rgba(0,240,255,0.3)] ring-1 ring-teal-glow'
                          : 'bg-slate-900/80 border-slate-800/90 hover:border-teal-glow/40 hover:bg-slate-850/90'
                      }`}
                    >
                      <div className="flex items-center justify-between text-[8px] mb-1">
                        <span className="px-1.5 py-0.2 rounded bg-teal-500/15 text-teal-300 font-bold tracking-wider">
                          0{step.stepNumber} {step.type.toUpperCase()}
                        </span>
                        <span className="text-emerald-400 font-bold">{step.confidence}%</span>
                      </div>
                      <div className="text-[10px] font-bold text-slate-100 leading-snug line-clamp-1 group-hover:text-teal-200 transition-colors">
                        {step.title}
                      </div>
                      <div className="text-[8px] text-teal-400/80 mt-1 flex items-center justify-between">
                        <span>{step.durationMs}ms</span>
                        <span className="text-slate-400 group-hover:text-teal-300 transition-colors">Click to inspect ›</span>
                      </div>
                    </div>

                    {idx < activeCoTSteps.length - 1 && (
                      <span className="text-teal-500/60 font-mono text-xs font-bold animate-pulse px-0.5">⟶</span>
                    )}
                  </React.Fragment>
                );
              })}
            </div>

            {/* Step Detail Inspection Flyout (if step clicked) */}
            {inspectedCoTStep && (
              <div className="mt-1 bg-slate-950/90 border border-teal-glow/30 rounded-xl p-3 text-[10px] space-y-2 animate-fade-in-up shadow-xl">
                <div className="flex items-center justify-between border-b border-teal-glow/15 pb-1.5">
                  <div className="flex items-center space-x-2">
                    <span className="text-teal-glow font-bold uppercase tracking-wider">
                      Stage 0{inspectedCoTStep.stepNumber}: {inspectedCoTStep.title}
                    </span>
                    <span className="text-[9px] px-1.5 py-0.2 rounded bg-teal-500/20 text-teal-300 border border-teal-500/30 font-mono uppercase">
                      {inspectedCoTStep.type}
                    </span>
                  </div>
                  <div className="flex items-center space-x-3">
                    <span className="text-emerald-400 font-bold">Confidence: {inspectedCoTStep.confidence}%</span>
                    <button
                      onClick={() => setInspectedCoTStep(null)}
                      className="text-slate-400 hover:text-white p-0.5 rounded hover:bg-slate-800"
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
                <p className="text-slate-200 leading-relaxed font-mono">
                  {inspectedCoTStep.detail}
                </p>
                {inspectedCoTStep.codeSnippet && (
                  <div className="bg-slate-900/90 p-2.5 rounded-lg border border-teal-glow/15 font-mono text-[9px] text-emerald-300 overflow-x-auto">
                    <pre>{inspectedCoTStep.codeSnippet}</pre>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Central Hero: Neural Chat Console */}
          <div className="glass-panel rounded-2xl flex-1 flex flex-col border border-teal-glow/20 min-h-0 overflow-hidden relative shadow-2xl">
            {/* Console Header */}
            <div className="px-4 py-2.5 border-b border-teal-glow/10 flex items-center justify-between text-[10px] flex-shrink-0 bg-slate-950/40">
              <div className="flex items-center space-x-2">
                <Terminal className="w-3.5 h-3.5 text-teal-glow" />
                <span className="font-bold text-slate-200 tracking-wider">NEURAL COGNITIVE COMMAND STREAM</span>
              </div>
              <div className="flex items-center space-x-2 text-[9px] text-slate-400">
                <span>CHANNEL: <strong className="text-teal-glow">STARK-DEFCON-1</strong></span>
                <span>•</span>
                <span className="text-emerald-400 font-bold">BIOMETRIC 99.4%</span>
              </div>
            </div>

            {/* Messages Scroll Area */}
            <div className="flex-1 overflow-y-auto px-4 py-3 space-y-3 min-h-0">
              {messages.map((m, idx) => {
                const isUser = m.role === 'user';
                const isBot = m.role === 'assistant';
                const isSystem = m.role === 'system';
                return (
                  <div
                    key={m.id}
                    className={`flex items-start space-x-2.5 message-enter ${isUser ? 'justify-end' : 'justify-start'}`}
                    style={{ animationDelay: `${idx * 40}ms` }}
                  >
                    {!isUser && (
                      <div className={`w-7 h-7 rounded-lg flex items-center justify-center flex-shrink-0 mt-0.5 border ${
                        isSystem 
                          ? 'bg-amber-950/40 border-amber-500/25' 
                          : 'bg-gradient-to-br from-teal-600/30 to-teal-900/40 border-teal-glow/20'
                      }`}>
                        {isSystem ? (
                          <ShieldAlert className="w-3.5 h-3.5 text-amber-400" />
                        ) : (
                          <Bot className="w-3.5 h-3.5 text-teal-glow" />
                        )}
                      </div>
                    )}

                    <div
                      className={`max-w-[85%] rounded-2xl px-4 py-3 text-[12px] leading-relaxed transition-all relative group shadow-lg ${
                        isUser
                          ? 'message-bubble-user rounded-tr-sm text-slate-100'
                          : isSystem
                          ? 'bg-amber-950/20 border border-amber-500/20 rounded-tl-sm text-amber-200/90'
                          : 'message-bubble-bot rounded-tl-sm text-slate-200'
                      }`}
                    >
                      <div className="flex items-center justify-between text-[9px] mb-1.5 gap-4">
                        <span className={`font-mono font-semibold tracking-wider ${
                          isUser ? 'text-teal-400' : isSystem ? 'text-amber-400' : 'text-teal-glow'
                        }`}>
                          {isUser ? 'BHAVESH KHULLAR' : isSystem ? 'SYSTEM' : 'F.R.I.D.A.Y.'}
                        </span>
                        <div className="flex items-center space-x-2">
                          <span className="text-slate-500 text-[8px]">{m.timestamp}</span>
                          <button
                            onClick={() => handleCopy(m.id, m.content)}
                            title="Copy text"
                            className="opacity-0 group-hover:opacity-100 transition-opacity text-slate-500 hover:text-teal-glow p-0.5"
                          >
                            {copiedId === m.id ? (
                              <CheckCheck className="w-3 h-3 text-emerald-400" />
                            ) : (
                              <Copy className="w-3 h-3" />
                            )}
                          </button>
                        </div>
                      </div>

                      <div className="whitespace-pre-wrap select-text leading-relaxed">{m.content}</div>

                      {/* Execution result */}
                      {m.executionResult && (
                        <div className="mt-2.5 bg-slate-950/80 p-2.5 rounded-lg border border-teal-glow/15 font-mono text-[10px]">
                          <div className="text-[9px] uppercase text-slate-500 mb-1 flex items-center space-x-1">
                            <Code2 className="w-3 h-3 text-teal-400" />
                            <span>Execution Output</span>
                          </div>
                          <pre className="overflow-x-auto text-emerald-300">{m.executionResult}</pre>
                        </div>
                      )}

                      {/* Vocalize button */}
                      {isBot && (
                        <div className="mt-2 flex justify-end">
                          <button
                            onClick={() => { sound.playChirp(); speak(m.content); }}
                            title="Vocalize with Cartesia Sonic"
                            className="text-slate-500 hover:text-teal-glow p-1 rounded-md hover:bg-slate-800/40 transition-colors"
                          >
                            <Volume2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      )}
                    </div>

                    {isUser && (
                      <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-teal-500 to-teal-700 text-white flex items-center justify-center font-bold text-[10px] flex-shrink-0 mt-0.5 shadow-lg">
                        BK
                      </div>
                    )}
                  </div>
                );
              })}

              {/* Cortex Thinking indicator */}
              {isAgiThinking && (
                <div className="flex items-start space-x-2.5 message-enter">
                  <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-teal-600/30 to-teal-900/40 border border-teal-glow/20 flex items-center justify-center flex-shrink-0">
                    <Brain className="w-3.5 h-3.5 text-teal-glow animate-pulse" />
                  </div>
                  <div className="message-bubble-bot rounded-2xl rounded-tl-sm px-4 py-3 flex items-center space-x-2">
                    <span className="text-[10px] text-teal-glow font-bold tracking-wider">CORTEX RECURSIVE SYNTHESIS</span>
                    <div className="flex items-center space-x-1.5 pl-2">
                      <span className="typing-dot"></span>
                      <span className="typing-dot"></span>
                      <span className="typing-dot"></span>
                    </div>
                  </div>
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>

            {/* Safety Interception Gate */}
            {safetyApprovalPending && (
              <div className="mx-4 mb-2 bg-amber-950/30 border border-amber-500/30 rounded-xl p-3 text-xs space-y-2 animate-fade-in-up">
                <div className="flex items-center justify-between">
                  <span className="flex items-center space-x-1.5 text-amber-300 font-bold text-[11px]">
                    <ShieldAlert className="w-4 h-4 text-amber-400" />
                    <span>OPERATOR APPROVAL REQUIRED</span>
                  </span>
                  <span className="text-[9px] px-1.5 py-0.5 rounded bg-amber-500/20 border border-amber-500/30 text-amber-400 font-bold">
                    GATE ARMED
                  </span>
                </div>
                <p className="text-slate-300 text-[11px] leading-relaxed">
                  &quot;{safetyApprovalPending.task}&quot;
                </p>
                <div className="flex items-center space-x-2">
                  <button
                    onClick={() => { sound.playClick(); approveAction(true); }}
                    className="flex items-center space-x-1 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-[10px] transition-all shadow-lg"
                  >
                    <Check className="w-3 h-3" />
                    <span>AUTHORIZE EXECUTION</span>
                  </button>
                  <button
                    onClick={() => { sound.playClick(); approveAction(false); }}
                    className="flex items-center space-x-1 px-3 py-1.5 rounded-lg bg-red-600 hover:bg-red-500 text-white font-bold text-[10px] transition-all"
                  >
                    <X className="w-3 h-3" />
                    <span>ABORT DIRECTIVE</span>
                  </button>
                </div>
              </div>
            )}

            {/* Quick Action Suggestion Chips */}
            <div className="px-4 py-2 border-t border-teal-glow/8 flex items-center space-x-1.5 overflow-x-auto flex-shrink-0 bg-slate-950/20">
              {[
                { label: '⚡ 1. Recursive Self-Improvement', action: () => handleQuickDirective("Execute recursive self-improvement cycle: Optimize reasoning algorithms, evaluate neural weight efficiency, and benchmark RTX 4050 tensor clusters.") },
                { label: '🧠 Deep CoT Reasoning', action: () => handleDeepCoTDirective("Synthesize optimal edge-cloud hybrid workload distribution for zero-latency speech reasoning.") },
                { label: '🌐 Query World Graph', action: () => handleQuickDirective("Query Epistemic World-Model graph for all connected nodes and active links.") },
                { label: '🛡️ Self-Healing Audit', action: () => handleQuickDirective("Audit self-healing AST repair watcher and verify execution integrity.") },
              ].map((chip) => (
                <button
                  key={chip.label}
                  onClick={chip.action}
                  className="px-2.5 py-1 rounded-lg bg-slate-900/60 border border-teal-glow/15 hover:border-teal-glow/40 text-slate-300 hover:text-teal-300 text-[10px] whitespace-nowrap transition-all duration-200 hover:bg-slate-800/60 flex-shrink-0"
                >
                  {chip.label}
                </button>
              ))}
            </div>

            {/* Command Input Bar */}
            <div className="px-4 pb-3 pt-2 border-t border-teal-glow/10 flex-shrink-0 bg-slate-950/60">
              <form onSubmit={handleSend} className="flex items-center space-x-2">
                <button
                  type="button"
                  onClick={toggleMic}
                  title={isRecording ? "Listening... Click to stop" : "Speak to F.R.I.D.A.Y."}
                  className={`p-2.5 rounded-xl border transition-all duration-300 flex-shrink-0 ${
                    isRecording
                      ? 'bg-red-500/25 border-red-500/60 text-red-400 shadow-[0_0_15px_rgba(255,50,50,0.3)] animate-pulse'
                      : 'bg-slate-900/60 border-teal-glow/20 text-slate-400 hover:text-teal-glow hover:border-teal-glow/50'
                  }`}
                >
                  <Mic className="w-4 h-4" />
                </button>

                <input
                  type="text"
                  value={inputVal}
                  onChange={(e) => setInputVal(e.target.value)}
                  placeholder={isRecording ? "Listening via Faster-Whisper..." : "Enter directive for F.R.I.D.A.Y. Cognitive Core..."}
                  className="flex-1 bg-slate-900/50 border border-teal-glow/15 rounded-xl px-4 py-2.5 text-[12px] font-mono text-slate-100 placeholder-slate-500 focus:border-teal-glow/50 transition-all shadow-inner"
                />

                <button
                  type="submit"
                  disabled={!inputVal.trim() || isAgiThinking}
                  className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-teal-600 to-teal-500 hover:from-teal-500 hover:to-teal-400 text-slate-950 font-bold text-[10px] font-mono tracking-wider transition-all duration-300 disabled:opacity-30 disabled:cursor-not-allowed shadow-hud-glow flex items-center space-x-1.5 flex-shrink-0"
                >
                  <Send className="w-3.5 h-3.5 fill-current" />
                  <span>TRANSMIT</span>
                </button>
              </form>
            </div>
          </div>
        </div>

        {/* ============================================================
            RIGHT FLANK: WORLD MODEL GRAPH & AUTONOMOUS GOALS (3 Cols)
            ============================================================ */}
        <div className="col-span-12 lg:col-span-3 flex flex-col space-y-3 min-h-0 overflow-hidden">
          {/* Card 1: Interactive Epistemic World-Model Graph */}
          <div className="glass-panel rounded-2xl p-3 flex-1 flex flex-col border border-teal-glow/15 min-h-[260px] overflow-hidden">
            <div className="hud-corner-tl" />
            <div className="hud-corner-tr" />

            {/* Header */}
            <div className="flex items-center justify-between pb-1.5 border-b border-teal-glow/10 text-[10px] flex-shrink-0">
              <span className="flex items-center space-x-1.5 text-teal-glow font-bold tracking-wider">
                <Share2 className="w-3.5 h-3.5" />
                <span>EPISTEMIC WORLD GRAPH</span>
              </span>
              <button
                onClick={() => setTab('world')}
                title="Expand to Fullscreen Knowledge Graph"
                className="text-slate-500 hover:text-teal-glow p-0.5"
              >
                <Maximize2 className="w-3 h-3" />
              </button>
            </div>

            {/* World Graph Canvas */}
            <div className="flex-1 min-h-0 pt-1">
              <WorldModelTile />
            </div>
          </div>

          {/* Card 2: Hierarchical Goals & Memory Tiers Switcher */}
          <div className="glass-panel-dark rounded-2xl p-3 flex-1 flex flex-col border border-teal-glow/15 min-h-0 overflow-hidden">
            {/* Header tabs */}
            <div className="flex items-center justify-between pb-2 border-b border-teal-glow/10 text-[10px] flex-shrink-0">
              <div className="flex items-center space-x-1">
                <button
                  onClick={() => { sound.playClick(); setActiveRightTab('world'); }}
                  className={`px-2 py-0.5 rounded-md transition-all ${
                    activeRightTab === 'world'
                      ? 'bg-teal-500/20 text-teal-glow border border-teal-glow/40 font-bold'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  DIRECTIVES ({agiGoals.length})
                </button>
                <button
                  onClick={() => { sound.playClick(); setActiveRightTab('memory'); }}
                  className={`px-2 py-0.5 rounded-md transition-all ${
                    activeRightTab === 'memory'
                      ? 'bg-teal-500/20 text-teal-glow border border-teal-glow/40 font-bold'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  5-TIER MEMORY
                </button>
              </div>

              <button
                onClick={() => setTab('memory')}
                title="Expand to Fullscreen Memory Hierarchy"
                className="text-slate-400 hover:text-teal-glow p-0.5"
              >
                <Maximize2 className="w-3 h-3" />
              </button>
            </div>

            {/* Tab 1: Hierarchical Directives */}
            {activeRightTab === 'world' ? (
              <div className="flex-1 overflow-y-auto space-y-2 pt-2 pr-1 min-h-0 text-[10px]">
                {agiGoals.map((goal) => (
                  <div key={goal.id} className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800/90 space-y-1.5 hover:border-teal-glow/30 transition-all shadow-sm">
                    <div className="flex items-center justify-between">
                      <span className="text-[8px] font-bold px-1.5 py-0.5 rounded bg-amber-500/15 text-amber-300 border border-amber-500/30">
                        {goal.horizon.toUpperCase()}
                      </span>
                      <button
                        onClick={() => toggleGoalStatus(goal.id)}
                        className="text-slate-300 hover:text-teal-glow p-0.5 transition-colors"
                      >
                        {goal.status === 'active' ? <Pause className="w-2.5 h-2.5" /> : <Play className="w-2.5 h-2.5 fill-current text-teal-400" />}
                      </button>
                    </div>
                    <div className="text-[10px] font-bold text-slate-100">{goal.title}</div>
                    <div className="text-[9px] text-slate-300/90 line-clamp-2 leading-relaxed">{goal.description}</div>
                    <div className="mt-1 space-y-0.5">
                      <div className="flex justify-between text-[8px] text-slate-400 font-semibold">
                        <span>Convergence Metric</span>
                        <span className="text-teal-glow font-bold">{goal.progress}%</span>
                      </div>
                      <div className="h-1.5 w-full bg-slate-800/80 rounded-full overflow-hidden">
                        <div 
                          className="h-full bg-gradient-to-r from-teal-500 via-teal-400 to-cyan-300 rounded-full shadow-[0_0_8px_rgba(0,240,255,0.4)]"
                          style={{ width: `${goal.progress}%` }}
                        />
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              /* Tab 2: Memory Tiers */
              <div className="flex-1 overflow-y-auto space-y-2 pt-2 pr-1 min-h-0 text-[10px]">
                {memoryLayers.map((mem) => (
                  <div key={mem.id} className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800/90 space-y-1.5 hover:border-teal-glow/20 transition-all">
                    <div className="flex items-center justify-between text-[8px]">
                      <span className="font-bold text-slate-100 truncate max-w-[140px] tracking-wide">{mem.key}</span>
                      <span className="text-teal-300 font-bold px-1.5 py-0.2 rounded bg-teal-500/10 border border-teal-500/20">{mem.relevance}%</span>
                    </div>
                    <p className="text-[9px] text-slate-300 line-clamp-2 leading-relaxed font-mono">{mem.value}</p>
                    <div className="flex flex-wrap gap-1 pt-0.5">
                      {mem.tags.slice(0, 3).map((t) => (
                        <span key={t} className="text-[7.5px] px-1.5 py-0.2 rounded bg-teal-950/90 text-teal-300 border border-teal-500/30">
                          #{t}
                        </span>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
