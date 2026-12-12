import React from "react";
import { interpolate, useCurrentFrame, Easing } from "remotion";
import { Character } from "../components/Character";
import { MinimalIcon } from "../components/Icons";
import { clipFor } from "../components/Plate";
import { KineticCard } from "../components/KineticCard";
import { Dust } from "../components/Particles";
import { Sfx } from "../components/Sfx";
import { Shot } from "../components/Shot";
import { FONT } from "../fonts";
import { combine, hop, sp } from "../lib/anim";
import { LOOKS } from "../looks";
import { cardTimes, spoken, speechEnd } from "../timeline";

const I = 5;
const L = LOOKS[I];
const TXT = "التزم بمدة الاستخدام وغيّر العلبة كل ٣ شهور";
const STEPS: [string, string][] = [
  ["١", "شهر"],
  ["٢", "شهرين"],
  ["٣", "شهور"],
];

/** Frosted calendar overlay: the month page flips over 1 → 2 → 3. */
const MonthFlip: React.FC<{ f: number; appearAt: number; flips: number[]; top: number; left: number; width: number }> = ({ f, appearAt, flips, top, left, width }) => {
  const appear = sp(f, appearAt, { damping: 18 });
  const p = (s: number) =>
    interpolate(f, [s, s + 9], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.cubic) });
  const idx = f < flips[0] ? 0 : f < flips[1] ? 1 : 2;
  const cur = f >= flips[0] && f < flips[0] + 9 ? 0 : f >= flips[1] && f < flips[1] + 9 ? 1 : idx;
  const t = f >= flips[0] && f < flips[0] + 9 ? p(flips[0]) : f >= flips[1] && f < flips[1] + 9 ? p(flips[1]) : 0;
  const page = (k: number, extra: React.CSSProperties = {}) => (
    <div
      dir="rtl"
      style={{
        position: "absolute",
        inset: 0,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        gap: 22,
        fontFamily: FONT,
        fontWeight: 800,
        color: "#1d2440",
        borderRadius: 34,
        background: "rgba(255,255,255,0.92)",
        backfaceVisibility: "hidden",
        ...extra,
      }}
    >
      <span style={{ fontSize: 92, lineHeight: 1, color: k === 2 ? "#2363e0" : "#1d2440", paddingTop: 10 }}>{STEPS[k][0]}</span>
      <span style={{ fontSize: 54, paddingTop: 8 }}>{STEPS[k][1]}</span>
    </div>
  );
  return (
    <div
      style={{
        position: "absolute",
        left,
        top,
        width,
        height: 170,
        opacity: appear,
        transform: `translateY(${(1 - appear) * 30}px)`,
        perspective: 900,
      }}
    >
      {/* frosted base with a little binding strip, like a desk calendar */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          borderRadius: 34,
          background: "rgba(255,255,255,0.8)",
          backdropFilter: "blur(24px) saturate(1.4)",
          WebkitBackdropFilter: "blur(24px) saturate(1.4)",
          border: "1.5px solid rgba(255,255,255,0.85)",
          boxShadow: "0 20px 50px rgba(0,0,0,0.16)",
        }}
      />
      {/* page underneath (next) */}
      {page(t > 0 ? cur + 1 : idx)}
      {/* page flipping up and over */}
      {t > 0 ? (
        <div style={{ position: "absolute", inset: 0, transformOrigin: "50% 0%", transform: `rotateX(${t * 180}deg)`, transformStyle: "preserve-3d" }}>
          {page(cur, { boxShadow: "0 10px 24px rgba(0,0,0,0.12)" })}
        </div>
      ) : null}
      <div style={{ position: "absolute", left: 40, right: 40, top: -8, height: 16, borderRadius: 8, background: "rgba(229,72,100,0.9)" }} />
    </div>
  );
};

export const Scene6: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const START = spoken(I, "والتزم", 0, 4);
  const F1 = spoken(I, "العلبة", 0, 50);
  const F2 = spoken(I, "ثلاث", 0, 75);
  const END = speechEnd(I);
  const CHECK = Math.max(F2 + 12, END - 4);
  const pose = combine(hop(f, CHECK + 4, 12, 46), hop(f, CHECK + 22, 10, 26));
  // clips: the character fills the middle, so the month overlay sits beside it on the left
  const CHIP = clipFor(L) ? { left: 50, top: 1060, width: 330, checkX: 215, checkY: 1320 } : { left: 350, top: 640, width: 380, checkX: 790, checkY: 725 };

  return (
    <Shot
      look={L}
      dur={dur}
      world={
        <>
          <Dust color={L.dust} seed="d6" />
          <Character look={L} pose={pose} />
        </>
      }
      ui={
        <>
          <KineticCard text={TXT} badge="٥" times={cardTimes(I, TXT)} top={300} fontSize={62} highlight={["٣", "شهور"]} />
          <MonthFlip f={f} appearAt={START + 4} flips={[F1 - 4, F2 - 4]} top={CHIP.top} left={CHIP.left} width={CHIP.width} />
          <MinimalIcon kind="check" at={CHECK} size={130} x={CHIP.checkX} y={CHIP.checkY} />
        </>
      }
    >
      <Sfx at={F1 - 4} name="flip" volume={0.55} />
      <Sfx at={F2 - 4} name="flip" volume={0.55} />
      <Sfx at={CHECK} name="ding" volume={0.5} />
      <Sfx at={CHECK + 16} name="tap" volume={0.35} />
    </Shot>
  );
};
