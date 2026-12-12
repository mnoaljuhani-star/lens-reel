import React from "react";
import { random, useCurrentFrame } from "remotion";

/** Small realistic water drop: clear body, refraction edge, specular highlight. */
const Drop: React.FC<{ size: number; x: number; y: number; stretch: number; opacity: number }> = ({
  size,
  x,
  y,
  stretch,
  opacity,
}) => (
  <div
    style={{
      position: "absolute",
      left: x - size / 2,
      top: y - size / 2,
      width: size,
      height: size * stretch,
      borderRadius: "50% 50% 50% 50% / 60% 60% 40% 40%",
      background:
        "radial-gradient(ellipse at 50% 70%, rgba(255,255,255,0.05) 0%, rgba(210,235,255,0.18) 55%, rgba(120,170,210,0.55) 100%)",
      boxShadow: "inset -1px -2px 2px rgba(255,255,255,0.7), inset 1px 2px 3px rgba(40,80,120,0.35), 0 1px 2px rgba(0,0,0,0.12)",
      opacity,
    }}
  >
    <div
      style={{
        position: "absolute",
        left: size * 0.22,
        top: size * 0.2,
        width: size * 0.22,
        height: size * 0.3,
        borderRadius: "50%",
        background: "rgba(255,255,255,0.95)",
      }}
    />
  </div>
);

/** Drops falling onto a target point (character top, a cup...). Small splash droplets on impact. */
export const FallingDrops: React.FC<{
  start: number;
  end: number;
  x: number;
  y1: number;
  fall?: number;
  every?: number;
  spread?: number;
  seed?: string;
  size?: number;
}> = ({ start, end, x, y1, fall = 420, every = 9, spread = 40, seed = "fd", size = 16 }) => {
  const frame = useCurrentFrame();
  const els: React.ReactNode[] = [];
  const fallDur = 13;
  for (let b = start, i = 0; b < end; b += every, i++) {
    const t = (frame - b) / fallDur;
    const jx = (random(`${seed}-${i}`) - 0.5) * spread;
    const sz = size * (0.8 + random(`${seed}-s${i}`) * 0.5);
    if (t >= 0 && t <= 1) {
      const y = y1 - fall + fall * t * t;
      els.push(<Drop key={`d${i}`} size={sz} x={x + jx} y={y} stretch={1.15 + t * 0.35} opacity={Math.min(1, t * 4)} />);
    }
    const st = frame - (b + fallDur);
    if (st >= 0 && st < 10) {
      for (let k = 0; k < 4; k++) {
        const ang = -Math.PI * (0.15 + 0.7 * (k / 3));
        const d = st * 3.2;
        els.push(
          <Drop
            key={`s${i}-${k}`}
            size={sz * 0.35}
            x={x + jx + Math.cos(ang) * d}
            y={y1 + Math.sin(ang) * d + st * st * 0.35}
            stretch={1}
            opacity={1 - st / 10}
          />
        );
      }
    }
  }
  return <>{els}</>;
};

/** Soft dust motes drifting slowly through the light. */
export const Dust: React.FC<{ color?: string; count?: number; seed?: string; region?: [number, number, number, number] }> = ({
  color = "#ffffff",
  count = 40,
  seed = "dust",
  region = [0, 250, 1080, 1500],
}) => {
  const frame = useCurrentFrame();
  const [x0, y0, x1, y1] = region;
  return (
    <>
      {new Array(count).fill(0).map((_, i) => {
        const r = (k: string) => random(`${seed}-${i}-${k}`);
        const near = r("z"); // depth: near motes are bigger and blurrier
        const size = 2 + near * 7;
        const x = x0 + r("x") * (x1 - x0) + Math.sin(frame / (40 + r("p") * 40) + r("q") * 6) * 30 + frame * (r("v") - 0.3) * 0.4;
        const y = y0 + r("y") * (y1 - y0) + Math.cos(frame / (50 + r("p") * 30) + r("q") * 4) * 22 - frame * 0.12;
        const tw = 0.35 + 0.65 * Math.abs(Math.sin(frame / (25 + r("t") * 30) + r("o") * 9));
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: x,
              top: y,
              width: size,
              height: size,
              borderRadius: "50%",
              background: color,
              opacity: (0.15 + 0.4 * (1 - near)) * tw,
              filter: `blur(${0.5 + near * 2.5}px)`,
              boxShadow: `0 0 ${size * 2}px ${color}`,
            }}
          />
        );
      })}
    </>
  );
};

/** A few real-looking soap bubbles: thin iridescent film, mostly transparent, drifting up. */
export const SoapBubbles: React.FC<{ x: number; y: number; start: number; count?: number; spread?: number; seed?: string }> = ({
  x,
  y,
  start,
  count = 6,
  spread = 260,
  seed = "sb",
}) => {
  const frame = useCurrentFrame();
  return (
    <>
      {new Array(count).fill(0).map((_, i) => {
        const r = (k: string) => random(`${seed}-${i}-${k}`);
        const born = start + r("t") * 50;
        const life = 80 + r("l") * 40;
        const t = (frame - born) / life;
        if (t < 0 || t > 1) return null;
        const size = 22 + r("s") * 46;
        const px = x + (r("x") - 0.5) * spread + Math.sin(frame / 14 + r("p") * 6) * 14;
        const py = y - t * (220 + r("v") * 220);
        const op = Math.min(1, t * 6) * (t > 0.85 ? (1 - t) / 0.15 : 1);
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
              opacity: op * 0.85,
              background:
                "radial-gradient(circle at 50% 50%, rgba(255,255,255,0) 58%, rgba(255,220,250,0.18) 72%, rgba(170,230,255,0.35) 86%, rgba(255,255,255,0.55) 100%)",
              boxShadow: "inset 2px -3px 6px rgba(255,200,120,0.25), inset -2px 3px 6px rgba(120,180,255,0.25)",
            }}
          >
            <div
              style={{
                position: "absolute",
                left: size * 0.22,
                top: size * 0.16,
                width: size * 0.22,
                height: size * 0.14,
                borderRadius: "50%",
                background: "rgba(255,255,255,0.9)",
                transform: "rotate(-30deg)",
              }}
            />
          </div>
        );
      })}
    </>
  );
};
