import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import { push } from "../lib/anim";
import { TRANS, TransitionType } from "../timeline";

const ORIGIN = "50% 58%";

/** Parallax layer: each depth gets its own camera push-in amount and drift. */
export const Layer: React.FC<{ depth: "mid" | "front" | "ui"; dur: number; children: React.ReactNode }> = ({
  depth,
  dur,
  children,
}) => {
  const frame = useCurrentFrame();
  const amt = depth === "mid" ? 0.06 : depth === "front" ? 0.1 : 0.015;
  const drift = depth === "front" ? -interpolate(frame, [0, dur], [0, 24]) : depth === "mid" ? -interpolate(frame, [0, dur], [0, 10]) : 0;
  return (
    <AbsoluteFill style={{ transform: `translateX(${drift}px) scale(${push(frame, dur, amt)})`, transformOrigin: ORIGIN }}>
      {children}
    </AbsoluteFill>
  );
};

const blobPath = (cx: number, cy: number, R: number, f: number) => {
  const pts: string[] = [];
  const N = 80;
  for (let i = 0; i <= N; i++) {
    const a = (i / N) * Math.PI * 2;
    const r = R * (1 + 0.07 * Math.sin(5 * a + f * 0.9) + 0.045 * Math.sin(3 * a - f * 1.3));
    pts.push(`${(cx + Math.cos(a) * r).toFixed(1)} ${(cy + Math.sin(a) * r).toFixed(1)}`);
  }
  return `M${pts.join(" L")} Z`;
};

/** Handles the scene's enter transition (and whip exit) — 12 frames each. */
export const TransitionWrap: React.FC<{
  id: string;
  enter?: TransitionType;
  exit?: TransitionType;
  dur: number;
  rim?: string;
  children: React.ReactNode;
}> = ({ id, enter, exit, dur, rim = "#ffffff", children }) => {
  const frame = useCurrentFrame();
  const eIn = interpolate(frame, [0, TRANS], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.inOut(Easing.cubic),
  });
  const eOut = interpolate(frame, [dur - TRANS, dur], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.inOut(Easing.cubic),
  });

  let style: React.CSSProperties = {};
  let blur = 0;
  let rimEl: React.ReactNode = null;

  if (enter === "circle" && frame < TRANS) {
    const R = eIn * 1350;
    const d = blobPath(540, 1000, R, frame);
    style.clipPath = `path('${d}')`;
    rimEl = (
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
        <path d={d} fill="none" stroke={rim} strokeWidth={28} opacity={0.55 * (1 - eIn)} />
        <path d={blobPath(540, 1000, R * 0.96, frame + 2)} fill="none" stroke="#ffffff" strokeWidth={10} opacity={0.7 * (1 - eIn)} />
      </svg>
    );
  }
  let tx = 0;
  if (enter === "whip" && frame < TRANS) {
    tx += (1 - eIn) * 1080;
    blur = Math.sin(eIn * Math.PI) * 60;
  }
  if (exit === "whip" && frame >= dur - TRANS) {
    tx -= eOut * 1080;
    blur = Math.max(blur, Math.sin(eOut * Math.PI) * 60);
  }
  if (tx !== 0) style.transform = `translateX(${tx}px)`;
  const fid = `mb-${id}`;
  if (blur > 0.5) style.filter = `url(#${fid})`;

  return (
    <AbsoluteFill>
      <svg width={0} height={0} style={{ position: "absolute" }}>
        <filter id={fid} x="-10%" y="0" width="120%" height="100%">
          <feGaussianBlur stdDeviation={`${blur.toFixed(1)} 0`} />
        </filter>
      </svg>
      <AbsoluteFill style={{ ...style, overflow: "hidden" }}>{children}</AbsoluteFill>
      {rimEl}
    </AbsoluteFill>
  );
};
