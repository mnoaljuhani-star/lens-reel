import React from "react";
import { interpolate, random, useCurrentFrame } from "remotion";
import { clamp, sp } from "../lib/anim";
import { FONT } from "../fonts";

/** Glossy soap bubbles rising from an area. */
export const Bubbles: React.FC<{
  start: number;
  count?: number;
  x: number;
  y: number;
  spread?: number;
  rise?: number;
  seed?: string;
  minSize?: number;
  maxSize?: number;
}> = ({ start, count = 18, x, y, spread = 400, rise = 900, seed = "b", minSize = 30, maxSize = 120 }) => {
  const frame = useCurrentFrame();
  return (
    <>
      {new Array(count).fill(0).map((_, i) => {
        const r = (k: string) => random(`${seed}-${i}-${k}`);
        const born = start + r("t") * 60;
        const life = 70 + r("l") * 50;
        const t = (frame - born) / life;
        if (t < 0 || t > 1) return null;
        const size = minSize + r("s") * (maxSize - minSize);
        const grow = sp(frame, born, { damping: 8, stiffness: 160 });
        const px = x + (r("x") - 0.5) * spread + Math.sin(frame / 9 + r("p") * 7) * 22;
        const py = y - t * rise * (0.6 + r("v") * 0.6);
        const popping = t > 0.9 ? (t - 0.9) / 0.1 : 0;
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: px - size / 2,
              top: py - size / 2,
              width: size,
              height: size,
              borderRadius: "50%",
              transform: `scale(${grow * (1 + popping * 0.4)})`,
              opacity: 1 - popping,
              background:
                "radial-gradient(circle at 32% 28%, rgba(255,255,255,0.95) 0%, rgba(255,255,255,0.35) 12%, rgba(190,225,255,0.12) 45%, rgba(255,180,240,0.28) 80%, rgba(160,220,255,0.5) 100%)",
              border: "2px solid rgba(255,255,255,0.75)",
              boxShadow: "inset -6px -8px 16px rgba(150,120,255,0.25), 0 6px 18px rgba(80,120,200,0.12)",
            }}
          />
        );
      })}
    </>
  );
};

/** A single glossy drop (SVG). */
export const Drop: React.FC<{ size: number; color?: string; style?: React.CSSProperties }> = ({
  size,
  color = "#5cc8ff",
  style,
}) => (
  <svg width={size} height={size * 1.35} viewBox="0 0 40 54" style={style}>
    <defs>
      <radialGradient id={`dg-${color}`} cx="40%" cy="60%" r="65%">
        <stop offset="0%" stopColor="#ffffff" stopOpacity="0.9" />
        <stop offset="35%" stopColor={color} stopOpacity="0.85" />
        <stop offset="100%" stopColor={color} stopOpacity="1" />
      </radialGradient>
    </defs>
    <path d="M20 2 C 28 16 38 26 38 36 A18 18 0 0 1 2 36 C 2 26 12 16 20 2 Z" fill={`url(#dg-${color})`} />
    <ellipse cx="13" cy="34" rx="4" ry="7" fill="#fff" opacity="0.8" transform="rotate(20 13 34)" />
  </svg>
);

/** Drops falling from (x0,y0) to a target y, one every `every` frames, with splash sparkles. */
export const FallingDrops: React.FC<{
  start: number;
  end: number;
  x: number;
  y0: number;
  y1: number;
  every?: number;
  color?: string;
}> = ({ start, end, x, y0, y1, every = 10, color = "#5cc8ff" }) => {
  const frame = useCurrentFrame();
  const els: React.ReactNode[] = [];
  for (let b = start; b < end; b += every) {
    const i = (b - start) / every;
    const fallDur = 16;
    const t = (frame - b) / fallDur;
    const jitter = (random(`fd-${i}`) - 0.5) * 50;
    if (t >= 0 && t <= 1) {
      const y = y0 + (y1 - y0) * t * t;
      els.push(
        <Drop
          key={`d${i}`}
          size={34}
          color={color}
          style={{
            position: "absolute",
            left: x + jitter - 17,
            top: y - 23,
            transform: `scaleY(${1 + t * 0.35}) scaleX(${1 - t * 0.12})`,
          }}
        />
      );
    }
    // splash
    const st = frame - (b + fallDur);
    if (st >= 0 && st < 14) {
      for (let k = 0; k < 6; k++) {
        const ang = -Math.PI * (0.1 + 0.8 * (k / 5));
        const d = st * 6;
        els.push(
          <div
            key={`s${i}-${k}`}
            style={{
              position: "absolute",
              left: x + jitter + Math.cos(ang) * d - 6,
              top: y1 + Math.sin(ang) * d + st * st * 0.4 - 6,
              width: 12,
              height: 12,
              borderRadius: "50%",
              background: `radial-gradient(circle at 35% 35%, #fff, ${color})`,
              opacity: 1 - st / 14,
            }}
          />
        );
      }
    }
  }
  return <>{els}</>;
};

export const Sparkle: React.FC<{ x: number; y: number; size: number; at: number; color?: string; life?: number }> = ({
  x,
  y,
  size,
  at,
  color = "#ffffff",
  life = 26,
}) => {
  const frame = useCurrentFrame();
  const t = (frame - at) / life;
  if (t < 0 || t > 1) return null;
  const s = Math.sin(t * Math.PI);
  return (
    <svg
      width={size}
      height={size}
      viewBox="-50 -50 100 100"
      style={{
        position: "absolute",
        left: x - size / 2,
        top: y - size / 2,
        transform: `scale(${s}) rotate(${t * 90}deg)`,
        filter: `drop-shadow(0 0 ${size / 6}px ${color === "#ffffff" ? "#9fd8ff" : color})`,
      }}
    >
      <path d="M0 -50 C 6 -10 10 -6 50 0 C 10 6 6 10 0 50 C -6 10 -10 6 -50 0 C -10 -6 -6 -10 0 -50 Z" fill={color} />
    </svg>
  );
};

export const SparkleBurst: React.FC<{ x: number; y: number; at: number; radius?: number; count?: number; seed?: string; color?: string }> = ({
  x,
  y,
  at,
  radius = 220,
  count = 9,
  seed = "sb",
  color,
}) => (
  <>
    {new Array(count).fill(0).map((_, i) => {
      const r = (k: string) => random(`${seed}-${i}-${k}`);
      const a = (i / count) * Math.PI * 2 + r("a");
      const d = radius * (0.4 + r("d") * 0.6);
      return (
        <Sparkle
          key={i}
          x={x + Math.cos(a) * d}
          y={y + Math.sin(a) * d}
          size={40 + r("s") * 60}
          at={at + Math.floor(r("t") * 18)}
          color={color}
        />
      );
    })}
  </>
);

export const Zzz: React.FC<{ x: number; y: number; start: number; end: number }> = ({ x, y, start, end }) => {
  const frame = useCurrentFrame();
  const els: React.ReactNode[] = [];
  for (let b = start, i = 0; b < end; b += 16, i++) {
    const t = (frame - b) / 55;
    if (t < 0 || t > 1) continue;
    const size = 50 + t * 70;
    els.push(
      <div
        key={i}
        style={{
          position: "absolute",
          left: x + t * 170 + Math.sin(t * 7) * 20,
          top: y - t * 300,
          fontFamily: FONT,
          fontWeight: 800,
          fontSize: size,
          color: "#ffffff",
          opacity: Math.sin(t * Math.PI),
          transform: `rotate(${-15 + t * 20}deg)`,
          textShadow: "0 0 24px rgba(160,180,255,0.9), 0 6px 12px rgba(20,20,80,0.4)",
        }}
      >
        Z
      </div>
    );
  }
  return <>{els}</>;
};

export const Heart: React.FC<{ size: number; color?: string; style?: React.CSSProperties }> = ({
  size,
  color = "#ff5d8f",
  style,
}) => (
  <svg width={size} height={size} viewBox="0 0 100 92" style={style}>
    <defs>
      <radialGradient id={`hg-${color}`} cx="35%" cy="30%" r="80%">
        <stop offset="0%" stopColor="#ffd1e0" />
        <stop offset="45%" stopColor={color} />
        <stop offset="100%" stopColor="#d81b60" />
      </radialGradient>
    </defs>
    <path
      d="M50 88 C 20 66 2 50 2 28 C 2 13 14 2 28 2 C 38 2 46 8 50 16 C 54 8 62 2 72 2 C 86 2 98 13 98 28 C 98 50 80 66 50 88 Z"
      fill={`url(#hg-${color})`}
    />
    <ellipse cx="27" cy="24" rx="11" ry="7" fill="#fff" opacity="0.7" transform="rotate(-30 27 24)" />
  </svg>
);

export const RisingHearts: React.FC<{ start: number; count?: number; seed?: string }> = ({
  start,
  count = 16,
  seed = "h",
}) => {
  const frame = useCurrentFrame();
  return (
    <>
      {new Array(count).fill(0).map((_, i) => {
        const r = (k: string) => random(`${seed}-${i}-${k}`);
        const born = start + r("t") * 90;
        const t = (frame - born) / 80;
        if (t < 0 || t > 1) return null;
        const size = 50 + r("s") * 70;
        const x = 120 + r("x") * 840 + Math.sin(t * 8 + r("p") * 6) * 30;
        const y = 1550 - t * 1050;
        const pop = sp(frame, born, { damping: 8 });
        return (
          <Heart
            key={i}
            size={size}
            color={i % 3 === 0 ? "#ff7aa8" : i % 3 === 1 ? "#ff4f81" : "#ff9ec4"}
            style={{
              position: "absolute",
              left: x,
              top: y,
              opacity: clamp(interpolate(t, [0, 0.1, 0.8, 1], [0, 1, 1, 0])),
              transform: `scale(${pop}) rotate(${Math.sin(t * 6) * 14}deg)`,
              filter: "drop-shadow(0 8px 14px rgba(220,40,100,0.3))",
            }}
          />
        );
      })}
    </>
  );
};
