import React, { useState } from 'react';
import { 
  Target, 
  Play, 
  Pause, 
  Sparkles, 
  Activity, 
  Brain,
  Plus,
  Radio,
  Clock,
  CheckCircle2
} from 'lucide-react';
import { useFridayStore } from '../../store/useFridayStore';

export const AgiCoreTile: React.FC = () => {
  const { 
    agiGoals, 
    agiThoughts, 
    isAgiThinking, 
    triggerCycle, 
    toggleGoalStatus 
  } = useFridayStore();
  const [newGoalInput, setNewGoalInput] = useState<string>('');

  const handleTriggerCycle = () => {
    triggerCycle();
  };

  const handleAddGoal = (e: React.FormEvent) => {
    e.preventDefault();
    if (newGoalInput.trim()) {
      triggerCycle(newGoalInput);
      setNewGoalInput('');
    }
  };

  const getHorizonBadge = (horizon: string) => {
    switch (horizon) {
      case 'Immediate': 
        return 'bg-amber-500/10 text-amber-300 border-amber-500/25';
      case 'Tactical': 
        return 'bg-teal-500/10 text-teal-300 border-teal-500/25';
      case 'Strategic': 
        return 'bg-blue-500/10 text-blue-300 border-blue-500/25';
      default: 
        return 'bg-slate-800/60 text-slate-400 border-slate-700/50';
    }
  };

  return (
    <div className="h-full flex flex-col space-y-3.5 font-mono">
      {/* Top Controller Bar */}
      <div className="flex items-center justify-between pb-1">
        <div className="flex items-center space-x-2.5">
          <div className="relative">
            <div className="w-2 h-2 rounded-full bg-teal-glow animate-breath" />
            <div className="absolute inset-0 w-2 h-2 rounded-full bg-teal-glow animate-ping opacity-60" />
          </div>
          <span className="text-[11px] font-bold text-slate-200 uppercase tracking-[0.12em]">
            Autonomous Cognitive Loop
          </span>
          <span className="text-[9px] px-2 py-0.5 rounded-md bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-medium tracking-wider">
            600S SYNC
          </span>
        </div>

        <button
          onClick={handleTriggerCycle}
          disabled={isAgiThinking}
          className="flex items-center space-x-1.5 px-3 py-1.5 rounded-xl bg-gradient-to-r from-teal-600/80 to-teal-500/80 hover:from-teal-500 hover:to-teal-400 text-slate-950 text-[10px] font-bold tracking-wider transition-all duration-300 disabled:opacity-40 shadow-hud-glow"
        >
          <Play className="w-3 h-3 fill-current" />
          <span>{isAgiThinking ? 'COMPUTING CYCLE...' : 'FORCE REASONING CYCLE'}</span>
        </button>
      </div>

      {/* Grid: Active Goals (Left) & Thought Stream (Right) */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-3.5 flex-1 min-h-0">
        {/* Active Goals List */}
        <div className="glass-panel-dark rounded-xl p-3 flex flex-col space-y-2 overflow-hidden">
          <div className="flex items-center justify-between text-[11px] font-semibold text-slate-300 pb-2 border-b border-teal-glow/8">
            <span className="flex items-center space-x-1.5">
              <Target className="w-3.5 h-3.5 text-teal-glow" />
              <span>Hierarchical Directives</span>
            </span>
            <span className="text-[9px] text-teal-400/70 font-normal">
              {agiGoals.length} ACTIVE
            </span>
          </div>

          <div className="flex-1 overflow-y-auto space-y-2 pr-1 min-h-0">
            {agiGoals.map((goal) => (
              <div 
                key={goal.id}
                className="p-2.5 rounded-lg bg-slate-900/40 border border-slate-800/70 hover:border-teal-glow/20 transition-all duration-200 group"
              >
                <div className="flex items-center justify-between">
                  <span className={`text-[8px] px-1.5 py-0.5 rounded-md border ${getHorizonBadge(goal.horizon)}`}>
                    {goal.horizon.toUpperCase()}
                  </span>
                  <button 
                    onClick={() => toggleGoalStatus(goal.id)}
                    className="text-slate-500 hover:text-teal-glow p-0.5 transition-colors"
                    title={goal.status === 'active' ? "Pause goal" : "Resume goal"}
                  >
                    {goal.status === 'active' ? (
                      <Pause className="w-3 h-3" />
                    ) : (
                      <Play className="w-3 h-3 fill-current text-teal-400" />
                    )}
                  </button>
                </div>

                <div className="text-[11px] font-bold text-slate-200 mt-1.5 tracking-wide">
                  {goal.title}
                </div>
                <div className="text-[10px] text-slate-400/80 mt-0.5 line-clamp-2 leading-relaxed">
                  {goal.description}
                </div>

                {/* Progress Bar */}
                <div className="mt-2 space-y-1">
                  <div className="flex justify-between text-[9px] text-slate-500">
                    <span>Convergence</span>
                    <span className="text-teal-glow font-bold">{goal.progress}%</span>
                  </div>
                  <div className="h-1 w-full bg-slate-800/80 rounded-full overflow-hidden">
                    <div 
                      className="h-full bg-gradient-to-r from-teal-500 via-teal-400 to-teal-glow rounded-full shadow-[0_0_8px_rgba(0,240,255,0.4)] transition-all duration-700" 
                      style={{ width: `${goal.progress}%` }}
                    />
                  </div>
                </div>
              </div>
            ))}
          </div>

          {/* Quick Directive Input */}
          <form onSubmit={handleAddGoal} className="pt-2 border-t border-teal-glow/8 flex items-center space-x-1.5">
            <input
              type="text"
              value={newGoalInput}
              onChange={(e) => setNewGoalInput(e.target.value)}
              placeholder="Inject new autonomous directive..."
              className="flex-1 bg-slate-900/40 border border-teal-glow/10 rounded-lg px-2.5 py-1 text-[10px] text-slate-200 placeholder-slate-600 focus:outline-none focus:border-teal-glow/30"
            />
            <button
              type="submit"
              disabled={!newGoalInput.trim() || isAgiThinking}
              className="px-2.5 py-1 rounded-lg bg-teal-500/15 border border-teal-500/30 text-teal-300 text-[10px] hover:bg-teal-500/25 transition-all disabled:opacity-40"
            >
              <Plus className="w-3 h-3" />
            </button>
          </form>
        </div>

        {/* Live AGI Cognitive Thought Stream */}
        <div className="glass-panel-dark rounded-xl p-3 flex flex-col space-y-2 overflow-hidden">
          <div className="flex items-center justify-between text-[11px] font-semibold text-slate-300 pb-2 border-b border-teal-glow/8">
            <span className="flex items-center space-x-1.5">
              <Sparkles className="w-3.5 h-3.5 text-amber-400" />
              <span>Cognitive Stream // Deliberation</span>
            </span>
            <div className="flex items-center space-x-1 text-[9px] text-emerald-400">
              <div className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-breath" />
              <span>LIVE</span>
            </div>
          </div>

          <div className="flex-1 overflow-y-auto space-y-2 pr-1 text-[11px] min-h-0">
            {agiThoughts.map((t) => (
              <div 
                key={t.id}
                className="p-2.5 rounded-lg bg-slate-900/40 border border-slate-800/70 hover:border-teal-glow/15 transition-all duration-200 space-y-1"
              >
                <div className="flex items-center justify-between text-[9px] text-slate-500">
                  <span className="text-teal-glow font-bold tracking-wider px-1.5 py-0.2 rounded bg-teal-500/10 border border-teal-500/20">
                    {t.action || 'THOUGHT'}
                  </span>
                  <span className="flex items-center space-x-1">
                    <Clock className="w-2.5 h-2.5" />
                    <span>{t.timestamp}</span>
                  </span>
                </div>
                <p className="text-slate-200 text-[10px] leading-relaxed pt-0.5">{t.thought}</p>
                {t.rationale && (
                  <p className="text-[9px] text-teal-400/70 italic pt-0.5 border-t border-slate-800/50">
                    ↳ Rationale: {t.rationale}
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
