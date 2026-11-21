import React from 'react';
import { 
  ShieldCheck, 
  FileCode2, 
  CheckCircle, 
  GitCommit,
  Terminal
} from 'lucide-react';
import { useFridayStore } from '../../store/useFridayStore';

export const SelfHealingTile: React.FC = () => {
  const { selfHealingLogs } = useFridayStore();

  return (
    <div className="h-full flex flex-col space-y-3 font-mono">
      <div className="flex items-center justify-between text-xs pb-2 border-b border-teal-glow/8">
        <span className="flex items-center space-x-1.5 text-emerald-400 font-semibold tracking-wider text-[11px]">
          <ShieldCheck className="w-3.5 h-3.5" />
          <span>AST HEALING WATCHER</span>
        </span>
        <span className="flex items-center space-x-1.5 text-[9px] px-2 py-0.5 rounded-md bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-medium tracking-wider">
          <div className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-breath" />
          <span>ACTIVE</span>
        </span>
      </div>

      <div className="flex-1 overflow-y-auto space-y-2.5 pr-1 min-h-0">
        {selfHealingLogs.map((log) => (
          <div
            key={log.id}
            className="p-2.5 rounded-xl bg-slate-900/40 border border-slate-800/70 space-y-2 text-[11px] hover:border-teal-glow/20 transition-all duration-300 group"
          >
            <div className="flex items-center justify-between text-[9px]">
              <span className="text-teal-glow font-bold flex items-center space-x-1.5">
                <FileCode2 className="w-3 h-3 text-teal-400" />
                <span className="truncate max-w-[170px]">{log.component}</span>
              </span>
              <span className="text-slate-500">{log.timestamp}</span>
            </div>

            <div className="text-[10px] text-red-300/90 bg-red-950/20 px-2.5 py-1.5 rounded-lg border border-red-500/20 leading-relaxed font-mono">
              {log.error}
            </div>

            <div className="text-[10px] text-emerald-300/90 flex items-start space-x-1.5 pt-0.5">
              <CheckCircle className="w-3.5 h-3.5 text-emerald-400 flex-shrink-0 mt-0.5" />
              <span>{log.resolution}</span>
            </div>

            {log.patchDiff && (
              <div className="mt-1.5 bg-slate-950/80 p-2 rounded-lg border border-teal-glow/10 font-mono text-[9px] text-slate-300 overflow-x-auto">
                <div className="flex items-center space-x-1 text-[8px] text-slate-500 mb-1">
                  <Terminal className="w-2.5 h-2.5 text-teal-400" />
                  <span className="uppercase tracking-wider">Automated AST Patch</span>
                </div>
                <pre className="text-teal-300/80">{log.patchDiff}</pre>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};
