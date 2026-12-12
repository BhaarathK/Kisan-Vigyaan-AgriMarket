import React, { useEffect, useRef } from 'react';
import { Mic, Volume2, Cpu } from 'lucide-react';

export function VoiceOrbVisualizer({ state = 'idle', onClick, size = 168 }) {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    let frameId;
    let phase = 0;

    const dpr = window.devicePixelRatio || 1;
    canvas.width = size * dpr;
    canvas.height = size * dpr;
    ctx.scale(dpr, dpr);

    const center = size / 2;
    const baseR = size * 0.3;

    const draw = () => {
      ctx.clearRect(0, 0, size, size);
      phase += state === 'thinking' ? 0.08 : 0.035;

      const pulse = state === 'listening'
        ? Math.sin(phase * 3) * 8
        : state === 'speaking'
          ? Math.sin(phase * 4) * 6
          : Math.sin(phase) * 3;
      const r = baseR + pulse;

      const glow = ctx.createRadialGradient(center, center, r * 0.4, center, center, r * 1.9);
      if (state === 'listening') {
        glow.addColorStop(0, 'rgba(16, 185, 129, 0.55)');
        glow.addColorStop(1, 'rgba(16, 185, 129, 0)');
      } else if (state === 'thinking') {
        glow.addColorStop(0, 'rgba(245, 158, 11, 0.55)');
        glow.addColorStop(1, 'rgba(245, 158, 11, 0)');
      } else if (state === 'speaking') {
        glow.addColorStop(0, 'rgba(14, 165, 233, 0.55)');
        glow.addColorStop(1, 'rgba(14, 165, 233, 0)');
      } else {
        glow.addColorStop(0, 'rgba(5, 150, 105, 0.25)');
        glow.addColorStop(1, 'rgba(5, 150, 105, 0)');
      }
      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.arc(center, center, r * 1.9, 0, Math.PI * 2);
      ctx.fill();

      const core = ctx.createLinearGradient(center - r, center - r, center + r, center + r);
      if (state === 'listening') {
        core.addColorStop(0, '#059669');
        core.addColorStop(1, '#06b6d4');
      } else if (state === 'thinking') {
        core.addColorStop(0, '#d97706');
        core.addColorStop(1, '#ec4899');
      } else if (state === 'speaking') {
        core.addColorStop(0, '#0284c7');
        core.addColorStop(1, '#10b981');
      } else {
        core.addColorStop(0, '#1B4332');
        core.addColorStop(1, '#059669');
      }

      ctx.fillStyle = core;
      ctx.beginPath();
      ctx.arc(center, center, r, 0, Math.PI * 2);
      ctx.fill();

      frameId = requestAnimationFrame(draw);
    };

    draw();
    return () => cancelAnimationFrame(frameId);
  }, [state, size]);

  return (
    <button
      type="button"
      onClick={onClick}
      className="relative flex items-center justify-center cursor-pointer group focus:outline-none"
      style={{ width: size, height: size }}
      aria-label="Kisan Voice Microphone"
    >
      <canvas ref={canvasRef} style={{ width: size, height: size }} />
      <div className="absolute inset-0 flex items-center justify-center text-white pointer-events-none">
        {state === 'thinking' ? (
          <Cpu className="w-8 h-8 animate-spin" />
        ) : state === 'speaking' ? (
          <Volume2 className="w-8 h-8 animate-pulse" />
        ) : (
          <Mic className={`w-8 h-8 ${state === 'listening' ? 'scale-110' : 'group-hover:scale-110'} transition`} />
        )}
      </div>
    </button>
  );
}
