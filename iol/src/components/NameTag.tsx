import React from "react";
import { useCurrentFrame } from "remotion";
import { FONT } from "../fonts";
import { sp } from "../lib/anim";

/** Small frosted pill with the lens name, under the character. */
/** Centred on (x, y): where the sheet's (removed) "Front" label was, under the feet. */
export const NameTag: React.FC<{ text: string; x: number; y: number; at: number }> = ({ text, x, y, at }) => {
  const f = useCurrentFrame();
  const s = sp(f, at, { damping: 14, stiffness: 170 });
  if (f < at - 1) return null;
  return (
    <div style={{ position: "absolute", left: x, top: y, transform: "translate(-50%, -50%)" }}>
      <div
        dir="rtl"
        style={{
          opacity: Math.min(1, s * 1.8),
          transform: `translateY(${(1 - s) * 16}px) scale(${0.85 + 0.15 * s})`,
          background: "rgba(255,255,255,0.92)",
          backdropFilter: "blur(18px) saturate(1.4)",
          WebkitBackdropFilter: "blur(18px) saturate(1.4)",
          border: "1.5px solid rgba(255,255,255,0.95)",
          borderRadius: 999,
          boxSizing: "border-box",
          padding: "12px 32px 7px",
          whiteSpace: "nowrap",
          boxShadow: "0 10px 26px rgba(10,40,90,0.18)",
          fontFamily: FONT,
          fontWeight: 800,
          fontSize: 38,
          color: "#1f5fd6",
          display: "flex",
          alignItems: "center",
          gap: 12,
        }}
      >
        <span style={{ width: 12, height: 12, borderRadius: 6, background: "#2f7bff", display: "inline-block", marginTop: -4 }} />
        {text}
      </div>
    </div>
  );
};
