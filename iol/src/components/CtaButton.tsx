import React from "react";
import { useCurrentFrame } from "remotion";
import { FONT } from "../fonts";
import { sp } from "../lib/anim";

/** Blue call-to-action button with a soft breathing pulse. */
export const CtaButton: React.FC<{ text: string; top: number; at: number }> = ({ text, top, at }) => {
  const f = useCurrentFrame();
  if (f < at - 1) return null;
  const s = sp(f, at, { damping: 12, stiffness: 150 });
  const pulse = 1 + 0.025 * Math.max(0, Math.sin(((f - at - 15) / 30) * Math.PI * 1.6));
  return (
    <div style={{ position: "absolute", top, left: 0, right: 0, display: "flex", justifyContent: "center" }}>
      <div
        dir="rtl"
        style={{
          transform: `scale(${(0.7 + 0.3 * s) * pulse})`,
          opacity: Math.min(1, s * 1.8),
          background: "linear-gradient(180deg, #3d86ff 0%, #2363e0 100%)",
          borderRadius: 999,
          padding: "30px 66px 22px",
          boxShadow: "0 18px 40px rgba(30,90,230,0.4), inset 0 1px 0 rgba(255,255,255,0.4)",
          color: "#fff",
          fontFamily: FONT,
          fontWeight: 800,
          fontSize: 54,
          lineHeight: 1.2,
        }}
      >
        {text}
      </div>
    </div>
  );
};
