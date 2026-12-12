import React from "react";
import { AbsoluteFill } from "remotion";
import "./fonts";
import { FONT } from "./fonts";
import { Logo } from "./components/Logo";
import { Scene1 } from "./scenes/Scene1";
import { SCENES } from "./timeline";

/** Reel cover: the character in scene 1 (eyes open, smiling) + big "عدستك تكلمك!". */
export const Cover: React.FC = () => (
  <AbsoluteFill>
    <Scene1 dur={SCENES[0].len} cover />
    <Logo fadeIn={false} />
    <div style={{ position: "absolute", left: 0, right: 0, top: 520, display: "flex", justifyContent: "center" }}>
      <div
        dir="rtl"
        style={{
          padding: "40px 64px 30px",
          borderRadius: 56,
          background: "rgba(255,255,255,0.8)",
          backdropFilter: "blur(24px) saturate(1.4)",
          WebkitBackdropFilter: "blur(24px) saturate(1.4)",
          border: "1.5px solid rgba(255,255,255,0.85)",
          boxShadow: "0 24px 60px rgba(0,0,0,0.18)",
          fontFamily: FONT,
          fontWeight: 800,
          fontSize: 128,
          lineHeight: 1.2,
          color: "#1d2440",
        }}
      >
        عدستك <span style={{ color: "#2363e0" }}>تكلمك!</span>
      </div>
    </div>
  </AbsoluteFill>
);
