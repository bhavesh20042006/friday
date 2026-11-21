import React, { useState, useRef, useEffect } from 'react';
import { 
  Send, 
  Mic, 
  Terminal, 
  ShieldAlert, 
  Code2, 
  Volume2, 
  Check, 
  X,
  Bot,
  Brain,
  Copy,
  CheckCheck,
  Sparkles
} from 'lucide-react';
import { useFridayStore } from '../../store/useFridayStore';
import { sound } from '../../services/soundEngine';
import { AudioWaveformCanvas } from '../Hologram/AudioWaveformCanvas';

export const ChatConsoleTile: React.FC = () => {
  const { 
    messages, 
    sendChatMessage, 
    isAgiThinking, 
    isSpeaking,
    isVoiceActive,
    safetyApprovalPending, 
    approveAction,
    speak,
    runCoT
  } = useFridayStore();

  const [inputVal, setInputVal] = useState<string>('');
  const [isRecording, setIsRecording] = useState<boolean>(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const handleCopy = (id: string, text: string) => {
    try {
      navigator.clipboard.writeText(text);
      sound.playClick();
      setCopiedId(id);
      setTimeout(() => setCopiedId(null), 2000);
    } catch (err) {
      console.error("Failed to copy text:", err);
    }
  };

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

  const handleSpeak = (text: string) => {
    sound.playChirp();
    speak(text);
  };

  return (
    <div className="h-full flex flex-col font-mono">
      {/* Chat Header */}
      <div className="px-4 py-3 border-b border-teal-glow/8 flex items-center justify-between flex-shrink-0 select-none">
        <div className="flex items-center space-x-2.5">
          <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-teal-600/30 to-teal-900/40 border border-teal-glow/20 flex items-center justify-center shadow-hud-glow">
            <Terminal className="w-3.5 h-3.5 text-teal-glow" />
          </div>
          <div>
            <h3 className="text-[11px] font-mono font-semibold tracking-[0.1em] text-slate-200 uppercase">Neural Console</h3>
            <p className="text-[9px] font-mono text-slate-500 tracking-wider">ENCRYPTED QUANTUM LINK</p>
          </div>
        </div>

        {/* Biometric verification badge */}
        <div className="flex items-center space-x-1.5 px-2 py-1 rounded-md bg-emerald-500/10 border border-emerald-500/20">
          <div className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-breath" />
          <span className="text-[9px] font-mono text-emerald-400 font-bold tracking-wider">ROOT VERIFIED</span>
        </div>
      </div>

      {/* Messages Stream */}
      <div className="flex-1 overflow-y-auto px-4 py-3 space-y-3 min-h-0 select-text">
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
              {/* Bot/System Avatar */}
              {!isUser && (
                <div className={`w-7 h-7 rounded-lg flex items-center justify-center flex-shrink-0 mt-0.5 border select-none ${
                  isSystem 
                    ? 'bg-amber-950/40 border-amber-500/25' 
                    : 'bg-gradient-to-br from-teal-600/25 to-teal-900/40 border-teal-glow/20'
                }`}>
                  {isSystem ? (
                    <ShieldAlert className="w-3.5 h-3.5 text-amber-400" />
                  ) : (
                    <Bot className="w-3.5 h-3.5 text-teal-glow" />
                  )}
                </div>
              )}

              {/* Message Bubble */}
              <div
                className={`max-w-[82%] rounded-2xl px-3.5 py-2.5 text-[12px] leading-relaxed transition-all relative group select-text ${
                  isUser
                    ? 'message-bubble-user rounded-tr-sm text-slate-100'
                    : isSystem
                    ? 'bg-amber-950/20 border border-amber-500/20 rounded-tl-sm text-amber-200/90'
                    : 'message-bubble-bot rounded-tl-sm text-slate-200'
                }`}
              >
                {/* Sender & Timestamp */}
                <div className="flex items-center justify-between text-[9px] mb-1.5 gap-4 select-none">
                  <span className={`font-mono font-semibold tracking-wider ${
                    isUser ? 'text-teal-400/80' : isSystem ? 'text-amber-400/80' : 'text-teal-glow/80'
                  }`}>
                    {isUser ? 'OPERATOR' : isSystem ? 'SYSTEM' : 'F.R.I.D.A.Y.'}
                  </span>
                  <div className="flex items-center space-x-2">
                    <span className="text-slate-500 font-mono text-[8px]">{m.timestamp}</span>
                    <button
                      onClick={() => handleCopy(m.id, m.content)}
                      title="Copy full message text"
                      className="opacity-70 group-hover:opacity-100 transition-opacity text-slate-400 hover:text-teal-glow p-1 rounded hover:bg-slate-800/60 flex items-center space-x-1 cursor-pointer"
                    >
                      {copiedId === m.id ? (
                        <>
                          <CheckCheck className="w-3.5 h-3.5 text-emerald-400" />
                          <span className="text-[9px] text-emerald-400 font-sans">Copied!</span>
                        </>
                      ) : (
                        <Copy className="w-3.5 h-3.5" />
                      )}
                    </button>
                  </div>
                </div>

                <div className="whitespace-pre-wrap select-text cursor-text font-sans text-[13px] leading-relaxed selection:bg-teal-500 selection:text-black">
                  {m.content}
                </div>

                {/* Intent & Confidence tags */}
                {isBot && (m.intent || m.confidence) && (
                  <div className="flex items-center space-x-2 mt-2 select-none">
                    {m.intent && (
                      <span className="text-[9px] font-mono px-1.5 py-0.5 rounded-md bg-teal-500/10 text-teal-400/80 border border-teal-500/15">
                        {m.intent}
                      </span>
                    )}
                    {m.confidence && (
                      <span className="text-[9px] font-mono text-emerald-400/70">
                        {(m.confidence * 100).toFixed(0)}% conf
                      </span>
                    )}
                  </div>
                )}

                {/* Execution Result */}
                {m.executionResult && (
                  <div className="mt-2.5 bg-slate-950/70 p-2.5 rounded-lg border border-teal-glow/10 font-mono text-[10px] select-text">
                    <div className="text-[9px] uppercase text-slate-500 mb-1 flex items-center justify-between select-none">
                      <div className="flex items-center space-x-1">
                        <Code2 className="w-3 h-3 text-teal-400" />
                        <span>Execution Output</span>
                      </div>
                      <button
                        onClick={() => handleCopy(`${m.id}-code`, m.executionResult || '')}
                        className="text-slate-400 hover:text-teal-300 p-0.5 cursor-pointer"
                        title="Copy code"
                      >
                        <Copy className="w-3 h-3" />
                      </button>
                    </div>
                    <pre className="overflow-x-auto text-emerald-300/90 select-text cursor-text font-mono text-[11px] selection:bg-emerald-500 selection:text-black">
                      {m.executionResult}
                    </pre>
                  </div>
                )}

                {/* TTS Vocalize Button */}
                {isBot && (
                  <div className="mt-2 flex justify-end">
                    <button
                      onClick={() => handleSpeak(m.content)}
                      title="Vocalize with Cartesia Sonic"
                      className="text-slate-600 hover:text-teal-glow p-1 rounded-md hover:bg-slate-800/40 transition-all duration-200"
                    >
                      <Volume2 className="w-3 h-3" />
                    </button>
                  </div>
                )}
              </div>

              {/* User Avatar */}
              {isUser && (
                <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-teal-500 to-teal-700 text-white flex items-center justify-center font-bold text-[10px] flex-shrink-0 mt-0.5 shadow-lg">
                  BK
                </div>
              )}
            </div>
          );
        })}

        {/* Dynamic Typing / Reasoning Indicator */}
        {isAgiThinking && (
          <div className="flex items-start space-x-2.5 message-enter">
            <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-teal-600/25 to-teal-900/40 border border-teal-glow/20 flex items-center justify-center flex-shrink-0">
              <Brain className="w-3.5 h-3.5 text-teal-glow animate-pulse" />
            </div>
            <div className="message-bubble-bot rounded-2xl rounded-tl-sm px-4 py-3 flex items-center space-x-2">
              <span className="text-[10px] text-teal-glow font-bold tracking-wider">CORTEX SYNTHESIZING</span>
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

      {/* Human-In-The-Loop Safety Approval Banner */}
      {safetyApprovalPending && (
        <div className="mx-4 mb-3 bg-amber-950/30 border border-amber-500/25 rounded-xl p-3 text-xs space-y-2.5 animate-fade-in-up">
          <div className="flex items-center justify-between">
            <span className="flex items-center space-x-1.5 text-amber-300 font-mono font-semibold text-[11px] tracking-wider">
              <ShieldAlert className="w-4 h-4 text-amber-400" />
              <span>APPROVAL REQUIRED</span>
            </span>
            <span className="text-[9px] px-1.5 py-0.5 rounded-md bg-amber-500/10 border border-amber-500/20 text-amber-400 font-mono animate-glow-pulse">
              GATE ARMED
            </span>
          </div>
          <p className="text-slate-400 text-[11px] font-mono leading-relaxed">
            &quot;{safetyApprovalPending.task}&quot;
          </p>
          <div className="flex items-center space-x-2">
            <button
              onClick={() => { sound.playClick(); approveAction(true); }}
              className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-emerald-600/80 hover:bg-emerald-500 text-white font-bold text-[10px] font-mono tracking-wider transition-all duration-200 shadow-lg shadow-emerald-900/30"
            >
              <Check className="w-3 h-3" />
              <span>APPROVE</span>
            </button>
            <button
              onClick={() => { sound.playClick(); approveAction(false); }}
              className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-red-600/60 hover:bg-red-500 text-white font-bold text-[10px] font-mono tracking-wider transition-all duration-200"
            >
              <X className="w-3 h-3" />
              <span>VETO</span>
            </button>
          </div>
        </div>
      )}

      {/* Quick Action Suggestion Chips */}
      <div className="px-4 pb-2 flex items-center space-x-1.5 overflow-x-auto flex-shrink-0">
        {[
          { label: '⚡ Diagnostics', action: () => handleQuickDirective("Run system diagnostics and verify RTX 4050 tensor memory.") },
          { label: '🧠 Deep CoT', action: () => handleDeepCoTDirective("Optimize edge-cloud hybrid inference pipeline for minimum latency.") },
          { label: '🌐 World Graph', action: () => handleQuickDirective("Query Epistemic World-Model graph for all connected nodes.") },
          { label: '🛡️ Self-Heal', action: () => handleQuickDirective("Audit self-healing AST repair logs.") },
        ].map((chip) => (
          <button
            key={chip.label}
            onClick={chip.action}
            className="px-2.5 py-1.5 rounded-lg bg-slate-900/60 border border-slate-800/60 hover:border-teal-glow/30 text-slate-400 hover:text-teal-300 text-[10px] font-mono whitespace-nowrap transition-all duration-200 hover:bg-slate-800/40"
          >
            {chip.label}
          </button>
        ))}
      </div>

      {/* Input Area with Integrated Waveform */}
      <div className="px-4 pb-4 pt-2 border-t border-teal-glow/8 flex-shrink-0">
        {/* Real-time Audio Waveform Ribbon */}
        <div className="mb-2 px-1">
          <AudioWaveformCanvas
            isActive={isRecording}
            isSpeaking={isSpeaking}
            height={20}
            barCount={32}
          />
        </div>

        <form onSubmit={handleSend} className="flex items-center space-x-2">
          {/* Mic Trigger */}
          <button
            type="button"
            onClick={toggleMic}
            title={isRecording ? "Listening... Click to stop" : "Speak to F.R.I.D.A.Y."}
            className={`p-2.5 rounded-xl border transition-all duration-300 flex-shrink-0 ${
              isRecording
                ? 'bg-red-500/20 border-red-500/50 text-red-400 shadow-[0_0_15px_rgba(255,50,50,0.25)]'
                : 'bg-slate-900/50 border-slate-800/70 hover:border-teal-glow/30 text-slate-500 hover:text-teal-glow'
            }`}
          >
            <Mic className={`w-4 h-4 ${isRecording ? 'animate-pulse text-red-400' : ''}`} />
          </button>

          {/* Text Input */}
          <input
            type="text"
            value={inputVal}
            onChange={(e) => setInputVal(e.target.value)}
            placeholder={isRecording ? "Listening via Faster-Whisper..." : "Command F.R.I.D.A.Y. Cognitive Core..."}
            className="flex-1 bg-slate-900/40 border border-teal-glow/10 rounded-xl px-4 py-2.5 text-[12px] font-mono text-slate-100 placeholder-slate-600 focus:border-teal-glow/40 transition-all duration-300"
          />

          {/* Transmit Button */}
          <button
            type="submit"
            disabled={!inputVal.trim() || isAgiThinking}
            className="px-4 py-2.5 rounded-xl bg-gradient-to-r from-teal-600 to-teal-500 hover:from-teal-500 hover:to-teal-400 text-slate-950 font-bold text-[10px] font-mono tracking-wider transition-all duration-300 disabled:opacity-30 disabled:cursor-not-allowed shadow-hud-glow flex items-center space-x-1.5 flex-shrink-0"
          >
            <Send className="w-3.5 h-3.5 fill-current" />
            <span>TRANSMIT</span>
          </button>
        </form>
      </div>
    </div>
  );
};
