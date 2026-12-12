import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { Background, PALETTES } from "../components/Background";
import { Character } from "../components/Character";
import { KineticCard } from "../components/KineticCard";
import { SparkleBurst } from "../components/Particles";
import { Calendar, GreenCheck } from "../components/Props";
import { Sfx } from "../components/Sfx";
import { Layer } from "../components/Stage";
import { combine, hop, sp } from "../lib/anim";

const TXT = "التزم بمدة الاستخدام وغيّر العلبة كل ٣ شهور";
const PAGES: [string, string][] = [
  ["١", "شهر"],
  ["٢", "شهرين"],
  ["٣", "شهور"],
];
const FLIPS = [24, 48];
const CHECK = 72;

export const Scene6: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const fl = (s: number) => interpolate(f, [s, s + 12], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const idx = f < FLIPS[0] + 12 ? 0 : f < FLIPS[1] + 12 ? 1 : 2;
  const flipT = idx === 0 ? fl(FLIPS[0]) : idx === 1 ? fl(FLIPS[1]) : 1;
  const calIn = sp(f, 4, { damping: 11 });
  const pulse = 1 + 0.06 * Math.max(0, Math.sin(((f - (FLIPS[1] + 12)) / 10) * Math.PI)) * (f > FLIPS[1] + 12 && f < FLIPS[1] + 22 ? 1 : 0);
  const check = sp(f, CHECK, { damping: 8, stiffness: 180 });
  const checkDraw = interpolate(f, [CHECK + 4, CHECK + 14], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const pose = combine(hop(f, CHECK + 4, 14, 140), hop(f, CHECK + 26, 12, 80));
  const watch = interpolate(f, [10, 20], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <AbsoluteFill>
      <Background palette={PALETTES.peach} seed="s6" dur={dur} />
      <Layer depth="mid" dur={dur}>
        <Character x={790} footY={1480} width={420} pose={pose} tilt={-5 * watch} />
      </Layer>
      <Layer depth="front" dur={dur}>
        <div
          style={{
            position: "absolute",
            left: 90,
            top: 880,
            transform: `translateY(${(1 - calIn) * 600}px) rotate(${(1 - calIn) * -20 - 4}deg) scale(${pulse})`,
          }}
        >
          <Calendar size={380} value={PAGES[idx]} next={PAGES[Math.min(2, idx + 1)]} flipT={idx < 2 ? flipT : 0} />
          {f >= CHECK ? (
            <div style={{ position: "absolute", left: 290, top: -70, transform: `scale(${check}) rotate(${(1 - check) * -60}deg)` }}>
              <GreenCheck size={160} progress={checkDraw} style={{ filter: "drop-shadow(0 12px 20px rgba(10,120,60,0.35))" }} />
            </div>
          ) : null}
        </div>
        <SparkleBurst x={330} y={1110} at={CHECK + 4} radius={300} count={9} seed="s6s" color="#ffe066" />
      </Layer>
      <Layer depth="ui" dur={dur}>
        <KineticCard text={TXT} badge="٥" start={6} top={300} fontSize={62} wordGap={3} highlight={["٣", "شهور"]} />
      </Layer>
      <Sfx at={4} name="whoosh" volume={0.35} />
      <Sfx at={6} name="pop" />
      <Sfx at={FLIPS[0]} name="whoosh" volume={0.45} />
      <Sfx at={FLIPS[1]} name="whoosh" volume={0.45} />
      <Sfx at={CHECK} name="ding" volume={0.8} />
      <Sfx at={CHECK + 4} name="boing" volume={0.5} />
      <Sfx at={CHECK + 26} name="boing" volume={0.35} />
    </AbsoluteFill>
  );
};
