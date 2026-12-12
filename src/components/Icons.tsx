import React from "react";
import { interpolate, useCurrentFrame } from "remotion";

/** Clean minimal icon on a frosted disc: red ✕ or green ✓, drawn with a stroke reveal. */
export const MinimalIcon: React.FC<{
  kind: "x" | "check";
  at: number;
  size: number;
  x: number;
  y: number;
}> = ({ kind, at, size, x, y }) => {
  const f = useCurrentFrame();
  if (f < at) return null;
  const appear = interpolate(f, [at, at + 6], [0, 1], { extrapolateRight: "clamp" });
  const scale = interpolate(f, [at, at + 6, at + 10], [1.18, 0.98, 1], { extrapolateRight: "clamp" });
  const draw = interpolate(f, [at + 2, at + 12], [0, 1], { extrapolateRight: "clamp" });
  const color = kind === "x" ? "#e5243b" : "#1fa35a";
  return (
    <div
      style={{
        position: "absolute",
        left: x - size / 2,
        top: y - size / 2,
        width: size,
        height: size,
        borderRadius: "50%",
        opacity: appear,
        transform: `scale(${scale})`,
        background: "rgba(255,255,255,0.8)",
        backdropFilter: "blur(18px)",
        WebkitBackdropFilter: "blur(18px)",
        boxShadow: "0 18px 40px rgba(0,0,0,0.18), inset 0 0 0 1.5px rgba(255,255,255,0.7)",
      }}
    >
      <svg width={size} height={size} viewBox="0 0 100 100">
        {kind === "x" ? (
          <>
            <path d="M33 33 L67 67" stroke={color} strokeWidth={8} strokeLinecap="round" fill="none" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - Math.min(1, draw * 2)} />
            <path d="M67 33 L33 67" stroke={color} strokeWidth={8} strokeLinecap="round" fill="none" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - Math.max(0, draw * 2 - 1)} />
          </>
        ) : (
          <path d="M30 52 L45 66 L71 36" stroke={color} strokeWidth={8} strokeLinecap="round" strokeLinejoin="round" fill="none" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - draw} />
        )}
      </svg>
    </div>
  );
};
