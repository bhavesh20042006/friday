import React from 'react';
import { 
  Cpu, 
  Cloud, 
  ShieldCheck, 
  Zap, 
  Gauge, 
  Radio, 
  Network 
} from 'lucide-react';
import { useFridayStore } from '../../store/useFridayStore';

export const EdgeCloudTile: React.FC = () => {
  const { hardware } = useFridayStore();

  const localTps = hardware ? hardware.edgeCloud.localTps : 34.6;
  const cloudLatency = hardware ? hardware.edgeCloud.cloudLatencyMs : 142;
  const failover = hardware ? hardware.edgeCloud.failoverStatus : 'nominal';

  return (
    <div className="h-full flex flex-col justify-between space-y-4 font-mono">
      {/* Topology Header */}
      <div className="flex items-center justify-between text-xs pb-2">
        <span className="flex items-center space-x-1.5 text-teal-glow/80 font-semibold tracking-wider">
          <Network className="w-3.5 h-3.5" />
          <span>MESH TOPOLOGY</span>
        </span>
        <span className="flex items-center space-x-1.5 text-[9px] px-2 py-0.5 rounded-md bg-emerald-500/8 text-emerald-400 border border-emerald-500/15 font-medium tracking-wider">
          <div className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-breath" />
          <span>SYNCHRONIZED</span>
        </span>
      </div>

      {/* Visual Connection Diagram */}
      <div className="relative flex items-center justify-between px-2">
        {/* Local Node */}
        <div className="w-[42%] glass-panel rounded-xl p-3 text-center space-y-2 relative group">
          <div className="absolute top-2 right-2">
            <div className="w-2 h-2 rounded-full bg-emerald-400 animate-breath" />
          </div>
          <div className="w-10 h-10 mx-auto rounded-xl bg-gradient-to-br from-teal-600/20 to-teal-900/30 border border-teal-glow/15 flex items-center justify-center">
            <Cpu className="w-5 h-5 text-teal-glow" />
          </div>
          <div className="text-[11px] font-bold text-slate-200 tracking-wider">LOCAL EDGE</div>
          <div className="text-[9px] text-teal-400/70">RTX 4050</div>
          <div className="text-[8px] text-slate-500">DeepSeek-R1</div>
        </div>

        {/* Animated Connection Path */}
        <div className="flex-1 flex flex-col items-center justify-center px-2 space-y-1">
          <svg width="60" height="24" viewBox="0 0 60 24" className="overflow-visible">
            <line x1="0" y1="8" x2="60" y2="8" stroke="rgba(0,240,255,0.3)" strokeWidth="1" className="connection-line" />
            <line x1="0" y1="16" x2="60" y2="16" stroke="rgba(0,240,255,0.15)" strokeWidth="1" className="connection-line" style={{ animationDirection: 'reverse' }} />
            {/* Arrow head */}
            <polygon points="55,5 60,8 55,11" fill="rgba(0,240,255,0.4)" />
            <polygon points="5,13 0,16 5,19" fill="rgba(0,240,255,0.2)" />
          </svg>
          <span className="text-[7px] uppercase tracking-[0.2em] text-slate-500">DUAL-BUS</span>
        </div>

        {/* Cloud Node */}
        <div className="w-[42%] glass-panel rounded-xl p-3 text-center space-y-2 relative group">
          <div className="absolute top-2 right-2">
            <div className="w-2 h-2 rounded-full bg-blue-400/60" />
          </div>
          <div className="w-10 h-10 mx-auto rounded-xl bg-gradient-to-br from-blue-600/15 to-blue-900/20 border border-blue-500/15 flex items-center justify-center">
            <Cloud className="w-5 h-5 text-blue-400" />
          </div>
          <div className="text-[11px] font-bold text-slate-200 tracking-wider">CLOUD</div>
          <div className="text-[9px] text-blue-400/70">Multi-Model</div>
          <div className="text-[8px] text-slate-500">Claude-3.5</div>
        </div>
      </div>

      {/* Metric Readouts */}
      <div className="grid grid-cols-2 gap-3">
        <div className="glass-panel-dark rounded-xl p-3 space-y-1.5">
          <div className="flex items-center space-x-1.5 text-[9px] text-slate-500 tracking-wider">
            <Zap className="w-3 h-3 text-teal-glow/60" />
            <span>LOCAL TPS</span>
          </div>
          <div className="data-readout text-xl font-bold">
            {typeof localTps === 'number' ? localTps.toFixed(1) : localTps}
          </div>
          <div className="text-[8px] text-emerald-400/60 tracking-wider">tok/s • zero egress</div>
        </div>

        <div className="glass-panel-dark rounded-xl p-3 space-y-1.5">
          <div className="flex items-center space-x-1.5 text-[9px] text-slate-500 tracking-wider">
            <Radio className="w-3 h-3 text-blue-400/60" />
            <span>CLOUD RTT</span>
          </div>
          <div className="text-xl font-bold text-blue-400" style={{ textShadow: '0 0 8px rgba(96,165,250,0.3)' }}>
            {Math.round(cloudLatency)}
          </div>
          <div className="text-[8px] text-slate-500 tracking-wider">ms • TLS 1.3</div>
        </div>
      </div>

      {/* Failover Status */}
      <div className="flex items-center justify-between px-2 py-1.5 rounded-lg bg-slate-900/30 border border-slate-800/40">
        <span className="text-[9px] text-slate-500 tracking-wider flex items-center space-x-1.5">
          <ShieldCheck className="w-3 h-3 text-emerald-400/60" />
          <span>FAILOVER</span>
        </span>
        <span className={`text-[9px] font-semibold tracking-wider ${
          failover === 'nominal' ? 'text-emerald-400' : failover === 'degraded' ? 'text-amber-400' : 'text-red-400'
        }`}>
          {failover.toUpperCase()}
        </span>
      </div>
    </div>
  );
};
