import React, { useState } from 'react';
import { 
  GitFork, 
  Play, 
  CheckCircle2, 
  Clock, 
  Cpu, 
  Code2, 
  Lightbulb, 
  Compass, 
  RefreshCw,
  Sparkles,
  ArrowRight
} from 'lucide-react';
import { useFridayStore } from '../../store/useFridayStore';
import { CoTStep } from '../../types';

export const CoTPipelineTile: React.FC = () => {
  const { cotExecution, isExecutingCoT, runCoT } = useFridayStore();
  const [customProblem, setCustomProblem] = useState<string>('');
  const [selectedStep, setSelectedStep] = useState<CoTStep | null>(null);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (customProblem.trim()) {
      runCoT(customProblem);
      setCustomProblem('');
    }
  };

  const currentSteps = cotExecution?.steps || [];
  const activeStep = selectedStep || currentSteps[0];

  const getStepIcon = (type: CoTStep['type']) => {
    switch (type) {
      case 'observe': return <Compass className="w-3.5 h-3.5 text-teal-400" />;
      case 'hypothesize': return <Lightbulb className="w-3.5 h-3.5 text-amber-400" />;
      case 'reason': return <GitFork className="w-3.5 h-3.5 text-teal-glow" />;
      case 'execute': return <Code2 className="w-3.5 h-3.5 text-blue-400" />;
      case 'verify': return <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />;
      case 'conclude': return <CheckCircle2 className="w-3.5 h-3.5 text-teal-300" />;
      default: return <Cpu className="w-3.5 h-3.5 text-slate-400" />;
    }
  };

  return (
    <div className="h-full flex flex-col space-y-3.5 font-mono">
      {/* Top Reasoning Directive Bar */}
      <form onSubmit={handleSubmit} className="flex items-center space-x-2">
        <div className="relative flex-1">
          <input
            type="text"
            value={customProblem}
            onChange={(e) => setCustomProblem(e.target.value)}
            placeholder="Input directive for multi-horizon CoT reasoning DAG..."
            className="w-full bg-slate-900/40 border border-teal-glow/10 rounded-xl px-3.5 py-2 text-[11px] text-slate-100 placeholder-slate-600 focus:outline-none focus:border-teal-glow/40 transition-all duration-300"
          />
        </div>
        <button
          type="submit"
          disabled={isExecutingCoT}
          className="flex items-center space-x-1.5 px-4 py-2 rounded-xl bg-gradient-to-r from-teal-600 to-teal-500 hover:from-teal-500 hover:to-teal-400 text-slate-950 text-[10px] font-bold tracking-wider transition-all duration-300 disabled:opacity-40 shadow-hud-glow flex-shrink-0"
        >
          {isExecutingCoT ? (
            <>
              <RefreshCw className="w-3 h-3 animate-spin" />
              <span>REASONING...</span>
            </>
          ) : (
            <>
              <Play className="w-3 h-3 fill-current" />
              <span>ENGAGE COT</span>
            </>
          )}
        </button>
      </form>

      {/* Main Interactive Flow Pipeline */}
      <div className="flex-1 glass-panel-dark rounded-xl p-4 flex flex-col justify-between relative overflow-hidden min-h-0">
        {/* Subtle Watermark */}
        <div className="absolute right-4 bottom-2 text-[8px] font-mono text-teal-500/20 uppercase tracking-[0.2em] pointer-events-none">
          CoT DAG // LangGraph Multi-Hop Reasoner
        </div>

        {/* Steps Flow Ribbon */}
        <div className="flex items-center space-x-2 overflow-x-auto pb-3 pt-1 z-10">
          {currentSteps.map((step, idx) => {
            const isSelected = activeStep?.id === step.id;
            return (
              <React.Fragment key={step.id}>
                {/* Node Card */}
                <div
                  onClick={() => setSelectedStep(step)}
                  className={`min-w-[145px] p-2.5 rounded-xl border cursor-pointer transition-all duration-300 select-none ${
                    isSelected
                      ? 'bg-teal-950/60 border-teal-glow/50 shadow-hud-glow ring-1 ring-teal-glow/30'
                      : 'bg-slate-900/40 border-slate-800/80 hover:border-teal-glow/20'
                  }`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-[8px] text-slate-500 tracking-wider">STAGE 0{step.stepNumber}</span>
                    <span className="text-[9px] text-emerald-400 font-bold">{step.confidence}%</span>
                  </div>
                  <div className="flex items-center space-x-1.5">
                    {getStepIcon(step.type)}
                    <div className="text-[11px] font-bold text-slate-200 truncate">{step.title}</div>
                  </div>
                  <div className="mt-2 flex items-center justify-between text-[9px] text-slate-500">
                    <span className="capitalize text-teal-400/80">{step.type}</span>
                    <span className="flex items-center space-x-1">
                      <Clock className="w-2.5 h-2.5" />
                      <span>{step.durationMs}ms</span>
                    </span>
                  </div>
                </div>

                {/* Connector Arrow */}
                {idx < currentSteps.length - 1 && (
                  <div className="flex items-center justify-center text-teal-500/40 px-0.5">
                    <ArrowRight className="w-3.5 h-3.5 animate-pulse" />
                  </div>
                )}
              </React.Fragment>
            );
          })}
        </div>

        {/* Selected Step Inspection Panel */}
        {activeStep && (
          <div className="mt-2 glass-panel rounded-xl p-3 z-10 space-y-2 border border-teal-glow/15">
            <div className="flex items-center justify-between border-b border-teal-glow/8 pb-2">
              <div className="flex items-center space-x-2">
                <span className="text-[11px] font-bold text-teal-glow uppercase tracking-wider">
                  Stage 0{activeStep.stepNumber}: {activeStep.title}
                </span>
                <span className="text-[8px] px-1.5 py-0.5 rounded-md bg-teal-500/10 text-teal-300 border border-teal-500/20 uppercase">
                  {activeStep.type}
                </span>
              </div>
              <div className="text-[9px] text-slate-400">
                Confidence: <span className="text-emerald-400 font-bold">{activeStep.confidence}%</span> • Latency: <span className="text-teal-300 font-bold">{activeStep.durationMs}ms</span>
              </div>
            </div>

            <p className="text-[11px] text-slate-300/90 leading-relaxed">
              {activeStep.detail}
            </p>

            {activeStep.codeSnippet && (
              <div className="mt-2 bg-slate-950/80 p-2.5 rounded-lg border border-teal-glow/10 font-mono text-[10px] text-teal-300/90 overflow-x-auto">
                <div className="text-[8px] uppercase text-slate-500 mb-1 flex items-center space-x-1 tracking-wider">
                  <Code2 className="w-3 h-3 text-teal-400" />
                  <span>Synthesized Abstract Syntax Tree (AST)</span>
                </div>
                <pre className="text-emerald-300/90">{activeStep.codeSnippet}</pre>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
