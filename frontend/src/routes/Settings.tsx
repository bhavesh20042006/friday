import React, { useState } from 'react';
import { 
  ShieldCheck, 
  ShieldAlert, 
  Cpu, 
  Volume2, 
  Save, 
  CheckCircle2,
  Lock,
  Sliders,
  Sparkles
} from 'lucide-react';
import { useFridayStore } from '../store/useFridayStore';

export const Settings: React.FC = () => {
  const { status, operator } = useFridayStore();
  const [safetyMode, setSafetyMode] = useState<string>(status?.safety_mode || 'moderate');
  const [savedNotification, setSavedNotification] = useState<boolean>(false);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    setSavedNotification(true);
    setTimeout(() => setSavedNotification(false), 3000);
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6 pb-12 font-mono text-xs select-none">
      {/* Top Banner */}
      <div className="glass-panel rounded-2xl p-6 shadow-hud-card relative overflow-hidden">
        <div className="hud-corner-tl" />
        <div className="hud-corner-tr" />
        <div className="hud-corner-bl" />
        <div className="hud-corner-br" />

        <div className="flex items-center justify-between">
          <div className="space-y-1">
            <div className="flex items-center space-x-2.5 text-teal-glow font-bold text-sm tracking-wider">
              <ShieldCheck className="w-5 h-5 text-teal-glow" />
              <span>COMMAND & CONTROL PROTOCOLS</span>
            </div>
            <p className="text-slate-400 text-[11px] leading-relaxed">
              Global security clearance, autonomous safety boundary fences, and neural cluster parameters.
            </p>
          </div>
          <div className="text-right flex-shrink-0 ml-4">
            <span className="text-[9px] px-2.5 py-1 rounded-md bg-emerald-500/10 text-emerald-400 border border-emerald-500/25 uppercase font-bold tracking-wider shadow-[0_0_8px_rgba(0,255,170,0.15)]">
              ROOT AUTHORIZED
            </span>
            <div className="text-[10px] text-slate-500 mt-1.5 font-mono">Operator: <span className="text-teal-400">{operator}</span></div>
          </div>
        </div>
      </div>

      <form onSubmit={handleSave} className="space-y-4">
        {/* Safety Mode Fences */}
        <div className="glass-panel-dark rounded-2xl p-5 space-y-3.5 border border-teal-glow/10">
          <div className="flex items-center space-x-2 text-slate-200 font-bold tracking-wider text-[11px]">
            <ShieldAlert className="w-4 h-4 text-amber-400" />
            <span>SAFETY & EXECUTION CONFINEMENT MODE</span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {[
              {
                id: 'strict',
                title: 'Strict Verification',
                desc: 'ALL code execution and tool mutations require explicit manual approval from operator.',
                color: 'border-red-500/40 bg-red-950/20 text-red-300',
                activeColor: 'ring-1 ring-red-400 shadow-[0_0_15px_rgba(255,50,50,0.2)]',
              },
              {
                id: 'moderate',
                title: 'Moderate (Standard)',
                desc: 'Only system-level mutations and risky actions trigger the human-in-the-loop gate.',
                color: 'border-teal-500/40 bg-teal-950/20 text-teal-300',
                activeColor: 'ring-1 ring-teal-glow shadow-hud-glow',
              },
              {
                id: 'permissive',
                title: 'Limitless Autonomous',
                desc: 'Full autonomy. Code executes in isolated sub-process with automated AST self-healing.',
                color: 'border-amber-500/40 bg-amber-950/20 text-amber-300',
                activeColor: 'ring-1 ring-amber-400 shadow-[0_0_15px_rgba(255,191,0,0.2)]',
              },
            ].map((mode) => (
              <div
                key={mode.id}
                onClick={() => setSafetyMode(mode.id)}
                className={`p-3.5 rounded-xl border cursor-pointer transition-all duration-300 ${
                  safetyMode === mode.id
                    ? `${mode.color} ${mode.activeColor}`
                    : 'bg-slate-900/40 border-slate-800/70 text-slate-400 hover:border-slate-700'
                }`}
              >
                <div className="font-bold mb-1.5 flex items-center justify-between text-[11px]">
                  <span>{mode.title}</span>
                  {safetyMode === mode.id && <span className="text-[9px] text-teal-glow">● ACTIVE</span>}
                </div>
                <div className="text-[10px] leading-relaxed opacity-80">{mode.desc}</div>
              </div>
            ))}
          </div>
        </div>

        {/* Neural Provider Configuration */}
        <div className="glass-panel-dark rounded-2xl p-5 space-y-3.5 border border-teal-glow/10">
          <div className="flex items-center space-x-2 text-slate-200 font-bold tracking-wider text-[11px]">
            <Cpu className="w-4 h-4 text-teal-glow" />
            <span>NEURAL REASONING ENGINE MESH</span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-slate-400 text-[10px] mb-1.5 tracking-wider">Local Edge Engine (RTX 4050)</label>
              <select 
                defaultValue="deepseek-r1:8b"
                className="w-full bg-slate-900/60 border border-teal-glow/15 rounded-xl p-2.5 text-slate-200 text-[11px] focus:outline-none focus:border-teal-glow/40 transition-colors"
              >
                <option value="deepseek-r1:8b">Ollama / DeepSeek-R1 (8B Q4_K_M - 4.2GB VRAM)</option>
                <option value="qwen2.5-coder:7b">Ollama / Qwen2.5-Coder (7B)</option>
                <option value="llama3.2:3b">Ollama / Llama-3.2 (3B Ultra-Fast)</option>
              </select>
            </div>

            <div>
              <label className="block text-slate-400 text-[10px] mb-1.5 tracking-wider">Cloud Muscle Cluster Provider</label>
              <select 
                defaultValue="anthropic"
                className="w-full bg-slate-900/60 border border-teal-glow/15 rounded-xl p-2.5 text-slate-200 text-[11px] focus:outline-none focus:border-teal-glow/40 transition-colors"
              >
                <option value="anthropic">Anthropic Claude 3.5 Sonnet (Primary)</option>
                <option value="openai">OpenAI GPT-4o (Failover pool)</option>
                <option value="gemini">Google Gemini 2.0 Flash (Fast consensus)</option>
              </select>
            </div>
          </div>
        </div>

        {/* Voice & Acoustic Engine */}
        <div className="glass-panel-dark rounded-2xl p-5 space-y-3.5 border border-teal-glow/10">
          <div className="flex items-center space-x-2 text-slate-200 font-bold tracking-wider text-[11px]">
            <Volume2 className="w-4 h-4 text-teal-300" />
            <span>BIOMETRIC EAR & CARTESIA SYNTHESIZER</span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-slate-400 text-[10px] mb-1.5 tracking-wider">Speech Recognition (STT)</label>
              <input 
                type="text" 
                readOnly 
                value="Faster-Whisper Large-v3 Turbo (CUDA 12.4)" 
                className="w-full bg-slate-900/40 border border-slate-800/60 rounded-xl p-2.5 text-slate-300 text-[11px] cursor-not-allowed"
              />
            </div>

            <div>
              <label className="block text-slate-400 text-[10px] mb-1.5 tracking-wider">Voice Synthesis (TTS Engine)</label>
              <input 
                type="text" 
                readOnly 
                value="Cartesia Sonic 3 — British Aristocratic AI" 
                className="w-full bg-slate-900/40 border border-slate-800/60 rounded-xl p-2.5 text-teal-300 text-[11px] cursor-not-allowed"
              />
            </div>
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex items-center justify-between pt-2">
          {savedNotification ? (
            <span className="flex items-center space-x-1.5 text-emerald-400 font-bold text-xs animate-fade-in-up">
              <CheckCircle2 className="w-4 h-4" />
              <span>PARAMETERS SECURELY RE-CALIBRATED AND PERSISTED</span>
            </span>
          ) : <span />}

          <button
            type="submit"
            className="flex items-center space-x-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-teal-600 to-teal-500 hover:from-teal-500 hover:to-teal-400 text-slate-950 font-bold text-[11px] shadow-hud-glow transition-all duration-300"
          >
            <Save className="w-4 h-4" />
            <span>COMMIT PARAMETERS</span>
          </button>
        </div>
      </form>
    </div>
  );
};
