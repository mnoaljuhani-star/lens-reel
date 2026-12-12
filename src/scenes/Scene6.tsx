import React from "react";
import { interpolate, useCurrentFrame, Easing } from "remotion";
import { Character } from "../components/Character";
import { MinimalIcon } from "../components/Icons";
import { KineticCard } from "../components/KineticCard";
import { Dust } from "../components/Particles";
import { Sfx } from "../components/Sfx";
import { Shot } from "../components/Shot";
import { FONT } from "../fonts";
import { combine, hop, sp } from "../lib/anim";
import { LOOKS } from "../looks";

const L = LOOKS[5];
const TXT = "التزم بمدة الاستخدام وغيّر العلبة كل ٣ شهور";
const STEPS: [string, string][] = [
  ["١", "شهر"],
  ["٢", "شهرين"],
  ["٣", "شهور"],
];
const ROLLS = [26, 50];
const CHECK = 74;

/** Frosted counter chip: the number rolls 1 → 2 → 3 months. */
const MonthChip: React.FC<{ f: number }> = ({ f }) => {
  const appear = sp(f, 12, { damping: 18 });
  const roll = (s: number) =>
    interpolate(f, [s, s + 10], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.cubic) });
  const pos = roll(ROLLS[0]) + roll(ROLLS[1]); // 0..2
  const ROW = 120;
  return (
    <div
      style={{
        position: "absolute",
        left: 540 - 190,
        top: 640,
        width: 380,
        height: 150,
        borderRadius: 40,
        background: "rgba(255,255,255,0.8)",
        backdropFilter: "blur(24px) saturate(1.4)",
        WebkitBackdropFilter: "blur(24px) saturate(1.4)",
        border: "1.5px solid rgba(255,255,255,0.85)",
        boxShadow: "0 20px 50px rgba(0,0,0,0.16)",
        opacity: appear,
        transform: `translateY(${(1 - appear) * 30}px)`,
        overflow: "hidden",
      }}
    >
      <div style={{ position: "absolute", left: 0, right: 0, top: 15 - pos * ROW }}>
        {STEPS.map(([n, label], i) => (
          <div
            key={i}
            dir="rtl"
            style={{
              height: ROW,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              gap: 22,
              fontFamily: FONT,
              fontWeight: 800,
              color: "#1d2440",
              opacity: 1 - Math.min(1, Math.abs(pos - i)),
            }}
          >
            <span style={{ fontSize: 96, color: i === 2 ? "#2363e0" : "#1d2440", lineHeight: 1 }}>{n}</span>
            <span style={{ fontSize: 56 }}>{label}</span>
          </div>
        ))}
      </div>
    </div>
  );
};

export const Scene6: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const pose = combine(hop(f, CHECK + 4, 12, 46), hop(f, CHECK + 24, 10, 26));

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
          <KineticCard text={TXT} badge="٥" start={6} top={300} fontSize={62} wordGap={3} highlight={["٣", "شهور"]} />
          <MonthChip f={f} />
          <MinimalIcon kind="check" at={CHECK} size={130} x={540 + 190 + 60} y={715} />
        </>
      }
    >
      <Sfx at={6} name="pop" volume={0.6} />
      <Sfx at={12} name="pop" volume={0.4} />
      <Sfx at={ROLLS[0]} name="click" volume={0.6} />
      <Sfx at={ROLLS[1]} name="click" volume={0.6} />
      <Sfx at={CHECK} name="ding" volume={0.6} />
      <Sfx at={CHECK + 16} name="tap" volume={0.4} />
    </Shot>
  );
};
