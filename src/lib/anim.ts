import { interpolate, spring, Easing } from "remotion";

export const FPS = 30;
export const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));

/** Bouncy spring starting at `delay`. */
export const sp = (
  frame: number,
  delay = 0,
  config: { damping?: number; stiffness?: number; mass?: number } = {}
) =>
  spring({
    frame: frame - delay,
    fps: FPS,
    config: { damping: 11, stiffness: 140, mass: 0.8, ...config },
  });

/** Idle breathing: scale 1 → 1.02 loop. */
export const breathe = (frame: number, period = 1.8) =>
  1 + 0.01 * (1 - Math.cos((frame / FPS) * ((2 * Math.PI) / period)));

/** Gentle float offset in px. */
export const floatY = (frame: number, amp = 10, period = 2.6) =>
  Math.sin((frame / FPS) * ((2 * Math.PI) / period)) * amp;

export type Pose = { y: number; sx: number; sy: number };

/**
 * Hop with anticipation, stretch in the air and a damped squash on landing.
 * `start` is the takeoff frame.
 */
export const hop = (frame: number, start: number, dur = 16, height = 140): Pose => {
  const ant = 5;
  if (frame < start - ant) return { y: 0, sx: 1, sy: 1 };
  if (frame < start) {
    const p = (frame - (start - ant)) / ant;
    const s = Math.sin(p * Math.PI * 0.5) * 0.14;
    return { y: 0, sx: 1 + s * 0.7, sy: 1 - s };
  }
  const t = (frame - start) / dur;
  if (t <= 1) {
    const y = -height * 4 * t * (1 - t);
    const st = 0.12 * Math.abs(1 - 2 * t);
    return { y, sx: 1 - st * 0.6, sy: 1 + st };
  }
  return land(frame, start + dur);
};

/** Damped squash after a landing at frame `at`. */
export const land = (frame: number, at: number, amount = 0.2): Pose => {
  const u = (frame - at) / FPS;
  if (u < 0) return { y: 0, sx: 1, sy: 1 };
  const s = amount * Math.exp(-u * 7) * Math.cos(u * 26);
  return { y: 0, sx: 1 + s * 0.75, sy: 1 - s };
};

export const combine = (...poses: Pose[]): Pose =>
  poses.reduce((a, b) => ({ y: a.y + b.y, sx: a.sx * b.sx, sy: a.sy * b.sy }), {
    y: 0,
    sx: 1,
    sy: 1,
  });

/** Head shake: rotate ±deg, decaying. */
export const shake = (frame: number, start: number, dur = 30, deg = 8) => {
  const t = frame - start;
  if (t < 0 || t > dur) return 0;
  const env = Math.sin((t / dur) * Math.PI);
  return Math.sin(t * 0.85) * deg * env;
};

/** Flip progress (0 → 1) for a quick turn starting at `start`. */
export const flip = (frame: number, start: number, dur = 8) =>
  interpolate(frame, [start, start + dur], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.inOut(Easing.cubic),
  });

/** Slow camera push-in for a layer. */
export const push = (frame: number, dur: number, amount: number) =>
  1 + amount * interpolate(frame, [0, dur], [0, 1], {
    extrapolateRight: "clamp",
    easing: Easing.inOut(Easing.sin),
  });

export const fadeInOut = (frame: number, a: number, b: number, c: number, d: number) =>
  interpolate(frame, [a, b, c, d], [0, 1, 1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
