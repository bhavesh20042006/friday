import React, { useEffect, useRef } from 'react';
import { sound } from '../../services/soundEngine';

interface NeuralCoreCanvasProps {
  isThinking?: boolean;
  isSpeaking?: boolean;
  size?: number;
  className?: string;
  onClick?: () => void;
}

interface Point3D {
  x: number;
  y: number;
  z: number;
  baseRadius: number;
  colorIndex: number;
}

export const NeuralCoreCanvas: React.FC<NeuralCoreCanvasProps> = ({
  isThinking = false,
  isSpeaking = false,
  size = 460,
  className = '',
  onClick,
}) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const mouseRef = useRef<{ x: number; y: number; targetX: number; targetY: number }>({
    x: 0,
    y: 0,
    targetX: 0,
    targetY: 0,
  });
  const shockwavesRef = useRef<{ radius: number; maxRadius: number; alpha: number; color: string }[]>([]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    // Handle high DPI display
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = size * dpr;
    canvas.height = size * dpr;
    ctx.scale(dpr, dpr);

    // Generate 3D Fibonacci sphere nodes
    const nodeCount = 280;
    const points: Point3D[] = [];
    const phi = Math.PI * (3 - Math.sqrt(5)); // Golden angle

    for (let i = 0; i < nodeCount; i++) {
      const y = 1 - (i / (nodeCount - 1)) * 2; // y goes from 1 to -1
      const radiusAtY = Math.sqrt(1 - y * y);
      const theta = phi * i;

      const x = Math.cos(theta) * radiusAtY;
      const z = Math.sin(theta) * radiusAtY;

      points.push({
        x,
        y,
        z,
        baseRadius: Math.random() * 1.5 + 1.2,
        colorIndex: i % 3,
      });
    }

    let angleX = 0;
    let angleY = 0;
    let animId: number;
    let lastShockwaveTime = 0;

    const render = (time: number) => {
      ctx.clearRect(0, 0, size, size);

      const centerX = size / 2;
      const centerY = size / 2;
      const sphereRadius = size * 0.34;

      // Mouse smoothing
      mouseRef.current.x += (mouseRef.current.targetX - mouseRef.current.x) * 0.05;
      mouseRef.current.y += (mouseRef.current.targetY - mouseRef.current.y) * 0.05;

      // Speed increases during reasoning or speaking
      const speedMultiplier = isThinking ? 2.4 : isSpeaking ? 1.8 : 1.0;
      angleY += 0.006 * speedMultiplier + mouseRef.current.x * 0.0003;
      angleX += 0.003 * speedMultiplier + mouseRef.current.y * 0.0003;

      // Pulse breathing
      const pulse = Math.sin(time * 0.0025 * speedMultiplier) * (isThinking ? 14 : 7);
      const currentRadius = sphereRadius + pulse;

      // Periodically trigger thinking shockwave
      if (isThinking && time - lastShockwaveTime > 900) {
        lastShockwaveTime = time;
        shockwavesRef.current.push({
          radius: currentRadius * 0.3,
          maxRadius: currentRadius * 1.45,
          alpha: 0.8,
          color: '#FFBF00',
        });
      }

      // Draw background reactor glow
      const reactorGlow = ctx.createRadialGradient(
        centerX, centerY, 0,
        centerX, centerY, currentRadius * 1.3
      );
      if (isThinking) {
        reactorGlow.addColorStop(0, 'rgba(255, 191, 0, 0.22)');
        reactorGlow.addColorStop(0.3, 'rgba(0, 240, 255, 0.15)');
        reactorGlow.addColorStop(0.7, 'rgba(0, 128, 128, 0.06)');
        reactorGlow.addColorStop(1, 'transparent');
      } else {
        reactorGlow.addColorStop(0, 'rgba(0, 240, 255, 0.2)');
        reactorGlow.addColorStop(0.4, 'rgba(0, 128, 128, 0.1)');
        reactorGlow.addColorStop(0.8, 'rgba(0, 80, 100, 0.04)');
        reactorGlow.addColorStop(1, 'transparent');
      }
      ctx.fillStyle = reactorGlow;
      ctx.beginPath();
      ctx.arc(centerX, centerY, currentRadius * 1.3, 0, Math.PI * 2);
      ctx.fill();

      // Render expanding shockwaves
      for (let s = shockwavesRef.current.length - 1; s >= 0; s--) {
        const sw = shockwavesRef.current[s];
        sw.radius += 2.4 * speedMultiplier;
        sw.alpha *= 0.96;

        ctx.strokeStyle = sw.color;
        ctx.globalAlpha = sw.alpha;
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.arc(centerX, centerY, sw.radius, 0, Math.PI * 2);
        ctx.stroke();
        ctx.globalAlpha = 1.0;

        if (sw.radius >= sw.maxRadius || sw.alpha < 0.01) {
          shockwavesRef.current.splice(s, 1);
        }
      }

      // Draw gyroscopic orbital rings
      const drawOrbitRing = (
        tiltAngle: number,
        spinSpeed: number,
        ringR: number,
        color: string,
        dashArray?: number[]
      ) => {
        ctx.save();
        ctx.translate(centerX, centerY);
        ctx.rotate(time * 0.0003 * spinSpeed);
        ctx.scale(1, Math.cos(tiltAngle));

        ctx.strokeStyle = color;
        ctx.lineWidth = 1.2;
        if (dashArray) ctx.setLineDash(dashArray);
        ctx.beginPath();
        ctx.arc(0, 0, ringR, 0, Math.PI * 2);
        ctx.stroke();

        // Little tick mark satellite
        const satAngle = time * 0.001 * spinSpeed;
        const satX = Math.cos(satAngle) * ringR;
        const satY = Math.sin(satAngle) * ringR;
        ctx.fillStyle = color;
        ctx.shadowColor = color;
        ctx.shadowBlur = 8;
        ctx.beginPath();
        ctx.arc(satX, satY, 2.5, 0, Math.PI * 2);
        ctx.fill();
        ctx.shadowBlur = 0;

        ctx.restore();
      };

      const primaryColor = isThinking ? 'rgba(255, 191, 0, 0.4)' : 'rgba(0, 240, 255, 0.45)';
      const secondaryColor = isThinking ? 'rgba(0, 240, 255, 0.25)' : 'rgba(0, 255, 213, 0.3)';

      drawOrbitRing(0.75, 1.2, currentRadius * 1.22, primaryColor, [8, 12]);
      drawOrbitRing(-0.6, -0.9, currentRadius * 1.35, secondaryColor, [14, 18]);
      drawOrbitRing(1.1, 0.6, currentRadius * 1.48, 'rgba(0, 128, 128, 0.2)', [4, 8]);

      // 3D rotation & projection of Fibonacci sphere nodes
      const cosY = Math.cos(angleY);
      const sinY = Math.sin(angleY);
      const cosX = Math.cos(angleX);
      const sinX = Math.sin(angleX);

      interface ProjectedPoint {
        px: number;
        py: number;
        pz: number;
        scale: number;
        alpha: number;
        baseRadius: number;
        colorIndex: number;
      }

      const projected: ProjectedPoint[] = [];

      for (let i = 0; i < points.length; i++) {
        const pt = points[i];

        // Rotate Y
        const x1 = pt.x * cosY + pt.z * sinY;
        const z1 = -pt.x * sinY + pt.z * cosY;

        // Rotate X
        const y2 = pt.y * cosX - z1 * sinX;
        const z2 = pt.y * sinX + z1 * cosX;

        // Perspective scale (z ranges from -1 to 1)
        const scale = (z2 + 2) / 3; // 0.33 to 1.0
        const px = centerX + x1 * currentRadius * scale;
        const py = centerY + y2 * currentRadius * scale;
        const alpha = Math.max(0.12, Math.min(1.0, (z2 + 1) / 2));

        projected.push({
          px,
          py,
          pz: z2,
          scale,
          alpha,
          baseRadius: pt.baseRadius,
          colorIndex: pt.colorIndex,
        });
      }

      // Sort by depth (back to front) for correct blending
      projected.sort((a, b) => a.pz - b.pz);

      // Draw neural filaments between nearby nodes (3D synapses)
      const maxDistance = currentRadius * 0.35;
      const maxConnections = 2;

      ctx.lineWidth = 0.8;
      for (let i = 0; i < projected.length; i += 2) {
        let connCount = 0;
        const p1 = projected[i];
        if (p1.pz < -0.4) continue; // Skip far back to keep clean

        for (let j = i + 1; j < projected.length && connCount < maxConnections; j++) {
          const p2 = projected[j];
          const dx = p1.px - p2.px;
          const dy = p1.py - p2.py;
          const dist = Math.sqrt(dx * dx + dy * dy);

          if (dist < maxDistance) {
            const lineAlpha = (1 - dist / maxDistance) * 0.25 * p1.alpha;
            if (isThinking) {
              ctx.strokeStyle = `rgba(255, 191, 0, ${lineAlpha * 1.5})`;
            } else {
              ctx.strokeStyle = `rgba(0, 240, 255, ${lineAlpha})`;
            }
            ctx.beginPath();
            ctx.moveTo(p1.px, p1.py);
            ctx.lineTo(p2.px, p2.py);
            ctx.stroke();
            connCount++;
          }
        }
      }

      // Draw the glowing nodes
      for (let i = 0; i < projected.length; i++) {
        const pt = projected[i];
        const r = pt.baseRadius * pt.scale * (isThinking ? 1.3 : 1.0);

        let fillStyle = '';
        if (isThinking) {
          fillStyle = pt.colorIndex === 0
            ? `rgba(255, 191, 0, ${pt.alpha})`
            : pt.colorIndex === 1
            ? `rgba(0, 240, 255, ${pt.alpha})`
            : `rgba(255, 230, 150, ${pt.alpha})`;
        } else {
          fillStyle = pt.colorIndex === 0
            ? `rgba(0, 240, 255, ${pt.alpha})`
            : pt.colorIndex === 1
            ? `rgba(0, 255, 213, ${pt.alpha})`
            : `rgba(180, 245, 255, ${pt.alpha})`;
        }

        ctx.fillStyle = fillStyle;
        if (pt.pz > 0.3) {
          ctx.shadowColor = isThinking ? '#FFBF00' : '#00f0ff';
          ctx.shadowBlur = 6 * pt.scale;
        }

        ctx.beginPath();
        ctx.arc(pt.px, pt.py, r, 0, Math.PI * 2);
        ctx.fill();
        ctx.shadowBlur = 0;
      }

      // Central Arc Core singularity
      const coreR = (currentRadius * 0.2) + Math.sin(time * 0.005) * 3;
      const coreGrad = ctx.createRadialGradient(
        centerX, centerY, 0,
        centerX, centerY, coreR
      );
      if (isThinking) {
        coreGrad.addColorStop(0, '#ffffff');
        coreGrad.addColorStop(0.3, '#ffd700');
        coreGrad.addColorStop(0.7, '#FFBF00');
        coreGrad.addColorStop(1, 'rgba(255, 191, 0, 0)');
      } else {
        coreGrad.addColorStop(0, '#ffffff');
        coreGrad.addColorStop(0.3, '#00f0ff');
        coreGrad.addColorStop(0.7, '#008080');
        coreGrad.addColorStop(1, 'rgba(0, 240, 255, 0)');
      }

      ctx.fillStyle = coreGrad;
      ctx.shadowColor = isThinking ? '#FFBF00' : '#00f0ff';
      ctx.shadowBlur = 20;
      ctx.beginPath();
      ctx.arc(centerX, centerY, coreR, 0, Math.PI * 2);
      ctx.fill();
      ctx.shadowBlur = 0;

      animId = requestAnimationFrame(render);
    };

    animId = requestAnimationFrame(render);

    const handleMouseMove = (e: MouseEvent) => {
      const rect = canvas.getBoundingClientRect();
      const mouseX = e.clientX - rect.left - size / 2;
      const mouseY = e.clientY - rect.top - size / 2;
      mouseRef.current.targetX = mouseX;
      mouseRef.current.targetY = mouseY;
    };

    const handleMouseLeave = () => {
      mouseRef.current.targetX = 0;
      mouseRef.current.targetY = 0;
    };

    canvas.addEventListener('mousemove', handleMouseMove);
    canvas.addEventListener('mouseleave', handleMouseLeave);

    return () => {
      cancelAnimationFrame(animId);
      canvas.removeEventListener('mousemove', handleMouseMove);
      canvas.removeEventListener('mouseleave', handleMouseLeave);
    };
  }, [size, isThinking, isSpeaking]);

  const handleClick = () => {
    sound.playClick();
    shockwavesRef.current.push({
      radius: size * 0.1,
      maxRadius: size * 0.55,
      alpha: 1.0,
      color: isThinking ? '#FFBF00' : '#00f0ff',
    });
    if (onClick) onClick();
  };

  return (
    <div className={`relative flex items-center justify-center cursor-pointer group ${className}`}>
      <canvas
        ref={canvasRef}
        style={{ width: `${size}px`, height: `${size}px` }}
        onClick={handleClick}
        className="block select-none"
      />
      {/* Subtle overlay HUD ring metadata */}
      <div className="absolute inset-0 pointer-events-none flex items-center justify-center">
        <div 
          className="rounded-full border border-teal-glow/15 pointer-events-none animate-spin-slow"
          style={{ width: `${size * 0.88}px`, height: `${size * 0.88}px` }}
        />
        <div 
          className="rounded-full border border-teal-500/10 pointer-events-none animate-spin-reverse"
          style={{ width: `${size * 0.76}px`, height: `${size * 0.76}px` }}
        />
      </div>
    </div>
  );
};
