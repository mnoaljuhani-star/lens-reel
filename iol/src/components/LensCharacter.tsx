import React from "react";
import { Easing, Img, interpolate, staticFile, useCurrentFrame } from "remotion";
import { CharKey } from "../script";
import { K } from "../layout";
import { combine, hop, Pose, sp, FPS } from "../lib/anim";

type Props = {
  k: CharKey;
  left: number;
  top: number;
  w: number;
  h: number;
  /** loudness 0–1 for the current frame (drives the talking bounce + glow) */
  amp: number;
  talkStart: number;
  dur: number;
};

const clampOpts = { extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const };

/** The original cutout, placed exactly where the front pose is on its sheet, animated on top
 *  of the clean plate. All coordinates inside are sheet px of the cutout (scaled by K). */
export const LensCharacter: React.FC<Props> = ({ k, left, top, w, h, amp, talkStart, dur }) => {
  const f = useCurrentFrame();
  const src = staticFile(`char_${k}.png`);

  // ---- body motion
  let x = 0;
  let rot = 0;
  let pose: Pose = { y: 0, sx: 1, sy: 1 };
  if (k === "monofocal") {
    // hops in from the right in two hops, then lands on its spot
    const p1 = hop(f, 2, 13, 70);
    const p2 = hop(f, 15, 13, 50);
    x = interpolate(f, [2, 15, 28], [300, 140, 0], clampOpts);
    pose = f < 15 ? p1 : p2;
  }
  // small hop when it starts talking
  const talkHop = hop(f, talkStart - 1, 11, 22);
  pose = combine(pose, f >= talkStart - 6 ? talkHop : { y: 0, sx: 1, sy: 1 });
  if (k === "edof") {
    // nudges its glasses: two little head tilts
    rot = -2.4 * Math.sin(interpolate(f, [talkStart + 6, talkStart + 26], [0, Math.PI], clampOpts)) +
      1.6 * Math.sin(interpolate(f, [talkStart + 50, talkStart + 68], [0, Math.PI], clampOpts));
  }
  if (k === "bluelight") {
    // relaxed, cool sway
    rot = 1.6 * Math.sin((f / FPS) * Math.PI * 0.7);
  }
  if (k === "lal") pose = { ...pose, y: pose.y + Math.sin((f / FPS) * Math.PI * 0.8) * 3 };

  // talking: subtle 1 → 1.04 bounce + soft glow from the voice loudness
  const talk = 1 + 0.04 * amp;
  const glow = amp * 22;
  const sx = pose.sx * talk;
  const sy = pose.sy * talk;

  return (
    <div style={{ position: "absolute", left, top, width: w, height: h, transform: `scale(${K})`, transformOrigin: "0 0" }}>
      {k === "lal" ? <LalWaves f={f} amp={amp} /> : null}
      <div
        style={{
          position: "absolute",
          inset: 0,
          transform: `translate(${x}px, ${pose.y}px) rotate(${rot}deg) scale(${sx}, ${sy})`,
          transformOrigin: "50% 100%",
          filter: glow > 0.3 ? `drop-shadow(0 0 ${glow.toFixed(1)}px rgba(120,190,255,${0.35 + amp * 0.4}))` : undefined,
        }}
      >
        <Img src={src} style={{ position: "absolute", inset: 0, width: w, height: h }} />
        {k === "multifocal" ? <HeartPulse src={src} w={w} h={h} f={f} /> : null}
        {k === "edof" ? <Glint src={src} w={w} h={h} f={f} at={talkStart + 8} rect={[92, 168, 260, 100]} /> : null}
        {k === "bluelight" ? <Glint src={src} w={w} h={h} f={f} at={talkStart + 10} rect={[30, 180, 300, 100]} strong /> : null}
        {k === "bluelight" ? <Glint src={src} w={w} h={h} f={f} at={dur - 40} rect={[30, 180, 300, 100]} strong /> : null}
        {k === "toric" ? <ToricAxis f={f} at={talkStart + 4} /> : null}
        {k === "monofocal" ? <Twinkle f={f} at={34} x={34} y={262} /> : null}
      </div>
    </div>
  );
};

/** The blue heart (its own pixels, cropped from the cutout) pulsing gently with a soft glow. */
const HeartPulse: React.FC<{ src: string; w: number; h: number; f: number }> = ({ src, w, h, f }) => {
  const [rx, ry, rw, rh] = [118, 335, 140, 115];
  const beat = (t: number) => Math.exp(-((t % 1) * 9)) + 0.6 * Math.exp(-(((t + 0.78) % 1) * 9));
  const b = beat(f / FPS / 1.1);
  const s = 1 + 0.06 * b;
  return (
    <div
      style={{
        position: "absolute",
        left: rx,
        top: ry,
        width: rw,
        height: rh,
        backgroundImage: `url(${src})`,
        backgroundSize: `${w}px ${h}px`,
        backgroundPosition: `${-rx}px ${-ry}px`,
        transform: `scale(${s})`,
        transformOrigin: "50% 55%",
        WebkitMaskImage: "radial-gradient(ellipse 48% 46% at 50% 55%, #000 62%, transparent 100%)",
        maskImage: "radial-gradient(ellipse 48% 46% at 50% 55%, #000 62%, transparent 100%)",
        filter: `drop-shadow(0 0 ${4 + 10 * b}px rgba(60,140,255,${0.25 + 0.45 * b}))`,
      }}
    />
  );
};

/** A light glint sliding across a region, masked to the character's own pixels. */
const Glint: React.FC<{ src: string; w: number; h: number; f: number; at: number; rect: number[]; strong?: boolean }> = ({
  src, w, h, f, at, rect, strong,
}) => {
  const [rx, ry, rw, rh] = rect;
  const p = interpolate(f, [at, at + 16], [-0.4, 1.4], { ...clampOpts, easing: Easing.inOut(Easing.quad) });
  if (f < at || f > at + 16) return null;
  const pos = p * 100;
  return (
    <div
      style={{
        position: "absolute",
        left: rx,
        top: ry,
        width: rw,
        height: rh,
        background: `linear-gradient(115deg, transparent ${pos - 14}%, rgba(255,255,255,${strong ? 0.85 : 0.7}) ${pos}%, transparent ${pos + 14}%)`,
        WebkitMaskImage: `url(${src})`,
        maskImage: `url(${src})`,
        WebkitMaskSize: `${w}px ${h}px`,
        maskSize: `${w}px ${h}px`,
        WebkitMaskPosition: `${-rx}px ${-ry}px`,
        maskPosition: `${-rx}px ${-ry}px`,
        WebkitMaskRepeat: "no-repeat",
        mixBlendMode: "screen",
      }}
    />
  );
};

/** Glowing guide over the toric axis marks: turns a little, then locks onto the marks with a flash. */
const ToricAxis: React.FC<{ f: number; at: number }> = ({ f, at }) => {
  const cx = 190;
  const cy = 234;
  const lockAt = at + 30;
  const a = interpolate(f, [at, at + 14, lockAt], [0, -16, 9], { ...clampOpts, easing: Easing.inOut(Easing.sin) });
  const settle = f < lockAt ? a : 9 * (1 - sp(f, lockAt, { damping: 9, stiffness: 180 }));
  const show = interpolate(f, [at - 4, at + 2], [0, 1], clampOpts) * interpolate(f, [lockAt + 16, lockAt + 34], [1, 0.25], clampOpts);
  const flash = interpolate(f, [lockAt + 2, lockAt + 6, lockAt + 22], [0, 1, 0], clampOpts);
  if (show <= 0.01) return null;
  const r0 = 92;
  const r1 = 150;
  return (
    <svg width={400} height={480} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
      <defs>
        <filter id="axglow" x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur stdDeviation="4" result="b" />
          <feMerge>
            <feMergeNode in="b" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
      </defs>
      <g transform={`rotate(${settle} ${cx} ${cy})`} opacity={show} filter="url(#axglow)">
        {[0, 90, 180, 270].map((d) => (
          <line
            key={d}
            x1={cx + r0 * Math.cos((d * Math.PI) / 180)}
            y1={cy + r0 * Math.sin((d * Math.PI) / 180)}
            x2={cx + r1 * Math.cos((d * Math.PI) / 180)}
            y2={cy + r1 * Math.sin((d * Math.PI) / 180)}
            stroke="#4da3ff"
            strokeWidth={7}
            strokeLinecap="round"
          />
        ))}
      </g>
      {flash > 0.01 ? (
        <circle cx={cx} cy={cy} r={150 + flash * 8} fill="none" stroke="rgba(120,190,255,0.9)" strokeWidth={5 * flash} opacity={flash} filter="url(#axglow)" />
      ) : null}
    </svg>
  );
};

/** Glowing blue waves that pulse out of the lens (light-adjustable) + a soft halo. */
const LalWaves: React.FC<{ f: number; amp: number }> = ({ f, amp }) => {
  const cx = 165;
  const cy = 226;
  const t = f / FPS;
  return (
    <svg width={520} height={520} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
      <defs>
        <filter id="lalglow" x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur stdDeviation="6" result="b" />
          <feMerge>
            <feMergeNode in="b" />
            <feMergeNode in="b" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
        <radialGradient id="halo">
          <stop offset="70%" stopColor="rgba(120,190,255,0)" />
          <stop offset="88%" stopColor="rgba(120,190,255,0.55)" />
          <stop offset="100%" stopColor="rgba(120,190,255,0)" />
        </radialGradient>
      </defs>
      <circle cx={cx} cy={cy} r={175} fill="url(#halo)" opacity={0.45 + 0.35 * Math.sin(t * Math.PI * 1.4) ** 2 + amp * 0.2} />
      <g filter="url(#lalglow)">
        {[0, 1, 2].map((i) => {
          const ph = (t * 0.9 + i / 3) % 1; // waves travel outward
          const r = 168 + ph * 70;
          const o = Math.sin(ph * Math.PI) * (0.7 + 0.3 * amp);
          const span = 0.55;
          return (
            <path
              key={i}
              d={`M ${cx + r * Math.cos(-span)} ${cy + r * Math.sin(-span)} A ${r} ${r} 0 0 1 ${cx + r * Math.cos(span)} ${cy + r * Math.sin(span)}`}
              fill="none"
              stroke="#5fb0ff"
              strokeWidth={7}
              strokeLinecap="round"
              opacity={o}
            />
          );
        })}
      </g>
    </svg>
  );
};

/** Tiny four-point star twinkle (after the thumbs-up landing). */
const Twinkle: React.FC<{ f: number; at: number; x: number; y: number }> = ({ f, at, x, y }) => {
  const s = interpolate(f, [at, at + 6, at + 18], [0, 1, 0], clampOpts);
  if (s <= 0.01) return null;
  return (
    <svg width={60} height={60} style={{ position: "absolute", left: x - 30, top: y - 30, overflow: "visible" }}>
      <path
        d="M30 4 L34 26 L56 30 L34 34 L30 56 L26 34 L4 30 L26 26 Z"
        fill="#fff"
        transform={`translate(30 30) scale(${s}) rotate(${s * 40}) translate(-30 -30)`}
        style={{ filter: "drop-shadow(0 0 6px rgba(120,190,255,0.9))" }}
      />
    </svg>
  );
};

