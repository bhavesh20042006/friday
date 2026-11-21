import React, { useEffect, useRef } from 'react';

interface AudioWaveformCanvasProps {
  isActive?: boolean;
  isSpeaking?: boolean;
  height?: number;
  barCount?: number;
  className?: string;
}

export const AudioWaveformCanvas: React.FC<AudioWaveformCanvasProps> = ({
  isActive = false,
  isSpeaking = false,
  height = 36,
  barCount = 42,
  className = '',
}) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let animId: number;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);

    const resize = () => {
      const width = canvas.parentElement?.clientWidth || 360;
      canvas.width = width * dpr;
      canvas.height = height * dpr;
      ctx.scale(dpr, dpr);
    };

    resize();
    window.addEventListener('resize', resize);

    const render = (time: number) => {
      const width = canvas.width / dpr;
      ctx.clearRect(0, 0, width, height);

      const isLive = isActive || isSpeaking;
      const energy = isSpeaking ? 1.8 : isActive ? 1.4 : 0.35;
      const centerY = height / 2;

      // Draw center reference glow line
      ctx.strokeStyle = isLive ? 'rgba(0, 240, 255, 0.2)' : 'rgba(0, 240, 255, 0.06)';
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(0, centerY);
      ctx.lineTo(width, centerY);
      ctx.stroke();

      // Draw vertical acoustic frequency bars
      const barWidth = Math.max(2, (width / barCount) - 3);
      const gap = (width - barCount * barWidth) / (barCount - 1);

      for (let i = 0; i < barCount; i++) {
        const x = i * (barWidth + gap);
        // Harmonic wave algorithm with multiple sine frequencies
        const freq1 = Math.sin((time * 0.005) + i * 0.28);
        const freq2 = Math.cos((time * 0.003) + i * 0.14);
        const freq3 = Math.sin((time * 0.008) - i * 0.4);

        const normalizedHeight = Math.abs(freq1 * 0.5 + freq2 * 0.3 + freq3 * 0.2);
        const barH = Math.max(3, normalizedHeight * (height * 0.8) * energy);

        const y = centerY - barH / 2;

        const grad = ctx.createLinearGradient(0, y, 0, y + barH);
        if (isSpeaking) {
          grad.addColorStop(0, '#00f0ff');
          grad.addColorStop(0.5, '#00ffd5');
          grad.addColorStop(1, '#008080');
        } else if (isActive) {
          grad.addColorStop(0, '#ff3366');
          grad.addColorStop(0.5, '#ff8099');
          grad.addColorStop(1, '#660022');
        } else {
          grad.addColorStop(0, 'rgba(0, 240, 255, 0.35)');
          grad.addColorStop(1, 'rgba(0, 128, 128, 0.1)');
        }

        ctx.fillStyle = grad;
        ctx.fillRect(x, y, barWidth, barH);
      }

      // Draw a continuous smooth harmonic sine ribbon across the center
      ctx.beginPath();
      ctx.strokeStyle = isLive ? 'rgba(0, 255, 213, 0.7)' : 'rgba(0, 240, 255, 0.25)';
      ctx.lineWidth = 1.2;
      if (isLive) {
        ctx.shadowColor = '#00f0ff';
        ctx.shadowBlur = 6;
      }

      for (let x = 0; x <= width; x += 3) {
        const sineY = centerY + Math.sin((x * 0.035) + (time * 0.004)) * (height * 0.28) * energy;
        if (x === 0) {
          ctx.moveTo(x, sineY);
        } else {
          ctx.lineTo(x, sineY);
        }
      }
      ctx.stroke();
      ctx.shadowBlur = 0;

      animId = requestAnimationFrame(render);
    };

    animId = requestAnimationFrame(render);

    return () => {
      cancelAnimationFrame(animId);
      window.removeEventListener('resize', resize);
    };
  }, [isActive, isSpeaking, height, barCount]);

  return (
    <div className={`w-full overflow-hidden ${className}`}>
      <canvas ref={canvasRef} style={{ width: '100%', height: `${height}px` }} />
    </div>
  );
};
