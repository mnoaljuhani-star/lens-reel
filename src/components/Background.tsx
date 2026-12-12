import React from "react";
import { AbsoluteFill, random, useCurrentFrame } from "remotion";
import { push } from "../lib/anim";

export type Palette = { top: string; bottom: string; glow: string; bokeh: string[] };

export const PALETTES: Record<string, Palette> = {
  sky: { top: "#cfe6ff", bottom: "#f7eaff", glow: "#ffffff", bokeh: ["#9fd0ff", "#ffc8e8", "#ffffff", "#c9b8ff"] },
  mint: { top: "#c9f5ea", bottom: "#e6f0ff", glow: "#ffffff", bokeh: ["#8fe8d0", "#b5d8ff", "#ffffff", "#ffe2a8"] },
  aqua: { top: "#bfe9ff", bottom: "#eef7ff", glow: "#ffffff", bokeh: ["#7fd3ff", "#a7f0ff", "#ffffff", "#d0c4ff"] },
  lilac: { top: "#e2d6ff", bottom: "#fbeefa", glow: "#ffffff", bokeh: ["#c3b0ff", "#ffc6e6", "#ffffff", "#a6dcff"] },
  night: { top: "#141a4a", bottom: "#3b2d73", glow: "#6c5fd1", bokeh: ["#5a63d8", "#8a6ce0", "#b6c2ff", "#3f88d8"] },
  peach: { top: "#ffe3cf", bottom: "#ffeef6", glow: "#ffffff", bokeh: ["#ffc59e", "#ffb6d6", "#ffffff", "#b8e6ff"] },
  rose: { top: "#ffd6e6", bottom: "#e9e2ff", glow: "#ffffff", bokeh: ["#ff9ec8", "#c9b4ff", "#ffffff", "#ffd2a6"] },
};

export const Background: React.FC<{ palette: Palette; seed: string; dur: number; stars?: boolean }> = ({
  palette,
  seed,
  dur,
  stars,
}) => {
  const frame = useCurrentFrame();
  const scale = push(frame, dur, 0.03); // far layer: smallest push (parallax)
  const bokeh = new Array(14).fill(0).map((_, i) => {
    const r = (k: string) => random(`${seed}-${i}-${k}`);
    const size = 80 + r("s") * 260;
    const x = r("x") * 1080;
    const y = 120 + r("y") * 1700;
    const drift = Math.sin(frame / 45 + r("p") * 6) * 18;
    return (
      <div
        key={i}
        style={{
          position: "absolute",
          left: x - size / 2 + drift,
          top: y - size / 2 - frame * (0.15 + r("v") * 0.25),
          width: size,
          height: size,
          borderRadius: "50%",
          background: palette.bokeh[i % palette.bokeh.length],
          opacity: 0.25 + r("o") * 0.35,
          filter: `blur(${10 + r("b") * 26}px)`,
        }}
      />
    );
  });
  const starEls = stars
    ? new Array(60).fill(0).map((_, i) => {
        const r = (k: string) => random(`star-${i}-${k}`);
        const tw = 0.4 + 0.6 * Math.abs(Math.sin(frame / (8 + r("t") * 10) + r("p") * 9));
        const s = 2 + r("s") * 5;
        return (
          <div
            key={`s${i}`}
            style={{
              position: "absolute",
              left: r("x") * 1080,
              top: r("y") * 1300,
              width: s,
              height: s,
              borderRadius: "50%",
              background: "#fff",
              opacity: tw,
              boxShadow: `0 0 ${s * 3}px #fff`,
            }}
          />
        );
      })
    : null;
  return (
    <AbsoluteFill style={{ transform: `scale(${scale})`, transformOrigin: "50% 55%" }}>
      <AbsoluteFill style={{ background: `linear-gradient(180deg, ${palette.top} 0%, ${palette.bottom} 100%)` }} />
      <AbsoluteFill
        style={{
          background: `radial-gradient(ellipse 70% 45% at 50% 62%, ${palette.glow}aa 0%, ${palette.glow}00 70%)`,
        }}
      />
      {starEls}
      {bokeh}
      {/* soft floor */}
      <div
        style={{
          position: "absolute",
          left: -200,
          right: -200,
          top: 1440,
          height: 700,
          background: stars
            ? "linear-gradient(180deg, rgba(20,16,60,0) 0%, rgba(20,16,60,0.55) 40%)"
            : "linear-gradient(180deg, rgba(255,255,255,0) 0%, rgba(255,255,255,0.55) 35%, rgba(255,255,255,0.35) 100%)",
        }}
      />
    </AbsoluteFill>
  );
};
