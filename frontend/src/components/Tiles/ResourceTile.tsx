import React from 'react';
import { 
  ResponsiveContainer, 
  AreaChart, 
  Area, 
  XAxis, 
  YAxis, 
  Tooltip 
} from 'recharts';
import { Cpu, Zap, HardDrive, Thermometer } from 'lucide-react';
import { useFridayStore } from '../../store/useFridayStore';

const MiniGauge: React.FC<{ value: number; max: number; label: string; color: string; glowColor: string }> = ({ value, max, label, color, glowColor }) => {
  const percent = Math.min((value / max) * 100, 100);
  const circumference = 2 * Math.PI * 28;
  const offset = circumference - (percent / 100) * circumference;

  return (
    <div className="flex flex-col items-center space-y-1">
      <div className="relative w-16 h-16">
        <svg viewBox="0 0 64 64" className="w-full h-full -rotate-90">
          {/* Background track */}
          <circle cx="32" cy="32" r="28" fill="none" stroke="rgba(255,255,255,0.04)" strokeWidth="3" />
          {/* Value arc */}
          <circle
            cx="32" cy="32" r="28" fill="none"
            stroke={color}
            strokeWidth="3"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            style={{ transition: 'stroke-dashoffset 0.8s ease', filter: `drop-shadow(0 0 4px ${glowColor})` }}
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <span className="text-sm font-mono font-bold" style={{ color, textShadow: `0 0 6px ${glowColor}` }}>
            {Math.round(percent)}%
          </span>
        </div>
      </div>
      <span className="text-[9px] font-mono text-slate-500 tracking-wider">{label}</span>
    </div>
  );
};

export const ResourceTile: React.FC = () => {
  const { metrics, hardware, metricsHistory } = useFridayStore();

  const currentCpu = metrics ? Math.round(metrics.cpu.percent) : 25;
  const currentGpu = hardware ? Math.round(hardware.gpu.utilization) : 68;
  const currentRam = metrics ? Math.round(metrics.memory.percent) : 61;
  const gpuTemp = hardware ? hardware.gpu.temperature : 59;
  const vramUsed = hardware ? hardware.gpu.vramUsed.toFixed(1) : '4.1';
  const diskPercent = metrics ? metrics.disk.percent : 42;

  // Temperature color
  const tempColor = gpuTemp > 75 ? '#ff3366' : gpuTemp > 60 ? '#fbbf24' : '#00ffaa';

  return (
    <div className="h-full flex flex-col space-y-4">
      {/* Telemetry Graph */}
      <div className="h-40 w-full glass-panel-dark rounded-xl p-3 relative overflow-hidden">
        <div className="flex items-center justify-between px-1 mb-2">
          <span className="text-[9px] font-mono tracking-[0.15em] text-slate-500 uppercase">Live Telemetry • 2s</span>
          <div className="flex items-center space-x-3 text-[9px] font-mono">
            <span className="flex items-center space-x-1.5">
              <span className="w-2 h-1 rounded-full bg-teal-glow" />
              <span className="text-teal-glow/70">GPU {currentGpu}%</span>
            </span>
            <span className="flex items-center space-x-1.5">
              <span className="w-2 h-1 rounded-full bg-amber-400" />
              <span className="text-amber-400/70">CPU {currentCpu}%</span>
            </span>
          </div>
        </div>

        <ResponsiveContainer width="100%" height="80%">
          <AreaChart data={metricsHistory} margin={{ top: 2, right: 4, left: -30, bottom: 0 }}>
            <defs>
              <linearGradient id="gpuGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#00f0ff" stopOpacity={0.3}/>
                <stop offset="100%" stopColor="#00f0ff" stopOpacity={0}/>
              </linearGradient>
              <linearGradient id="cpuGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#FFBF00" stopOpacity={0.2}/>
                <stop offset="100%" stopColor="#FFBF00" stopOpacity={0}/>
              </linearGradient>
            </defs>
            <XAxis dataKey="time" stroke="#1e293b" fontSize={8} tickLine={false} axisLine={false} />
            <YAxis domain={[0, 100]} stroke="#1e293b" fontSize={8} tickLine={false} axisLine={false} />
            <Tooltip 
              contentStyle={{ 
                backgroundColor: 'rgba(4,8,14,0.95)', 
                borderColor: 'rgba(0,240,255,0.2)', 
                borderRadius: '12px', 
                fontSize: '10px', 
                fontFamily: 'Roboto Mono, monospace',
                backdropFilter: 'blur(12px)',
                boxShadow: '0 8px 32px rgba(0,0,0,0.5)'
              }}
              itemStyle={{ color: '#00f0ff' }}
            />
            <Area type="monotone" dataKey="gpu" stroke="#00f0ff" strokeWidth={1.5} fillOpacity={1} fill="url(#gpuGrad)" dot={false} />
            <Area type="monotone" dataKey="cpu" stroke="#FFBF00" strokeWidth={1} fillOpacity={1} fill="url(#cpuGrad)" dot={false} />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      {/* Arc Gauges Row */}
      <div className="flex items-center justify-around">
        <MiniGauge value={currentGpu} max={100} label="RTX 4050" color="#00f0ff" glowColor="rgba(0,240,255,0.3)" />
        <MiniGauge value={currentCpu} max={100} label="CPU" color="#fbbf24" glowColor="rgba(251,191,36,0.3)" />
        <MiniGauge value={currentRam} max={100} label="RAM" color="#38b2ac" glowColor="rgba(56,178,172,0.3)" />
        <MiniGauge value={diskPercent} max={100} label="DISK" color="#64748b" glowColor="rgba(100,116,139,0.2)" />
      </div>

      {/* Detail Cards */}
      <div className="grid grid-cols-2 gap-3">
        {/* GPU Detail */}
        <div className="glass-panel-dark rounded-xl p-3 space-y-1.5">
          <div className="flex items-center justify-between">
            <span className="flex items-center space-x-1.5 text-[9px] text-slate-500 tracking-wider">
              <Zap className="w-3 h-3 text-teal-glow/50" />
              <span>VRAM</span>
            </span>
            <span className="data-readout text-[11px] font-bold">{vramUsed}/{hardware?.gpu.vramTotal || 6}GB</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="flex items-center space-x-1.5 text-[9px] text-slate-500 tracking-wider">
              <Thermometer className="w-3 h-3" style={{ color: tempColor }} />
              <span>TEMP</span>
            </span>
            <span className="text-[11px] font-mono font-bold" style={{ color: tempColor, textShadow: `0 0 6px ${tempColor}40` }}>
              {gpuTemp}°C
            </span>
          </div>
        </div>

        {/* CPU Detail */}
        <div className="glass-panel-dark rounded-xl p-3 space-y-1.5">
          <div className="flex items-center justify-between">
            <span className="flex items-center space-x-1.5 text-[9px] text-slate-500 tracking-wider">
              <Cpu className="w-3 h-3 text-amber-400/50" />
              <span>CORES</span>
            </span>
            <span className="data-readout-amber text-[11px] font-bold">{metrics?.cpu.cores || 16}</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-[9px] text-slate-500 tracking-wider">FREQ</span>
            <span className="text-[11px] font-mono font-bold text-slate-300">
              {metrics?.cpu.freq ? `${metrics.cpu.freq}MHz` : '3.8GHz'}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};
