import React from "react";
import { AbsoluteFill, interpolate, random, useCurrentFrame } from "remotion";
import { Background, PALETTES } from "../components/Background";
import { Character } from "../components/Character";
import { KineticCard } from "../components/KineticCard";
import { Zzz } from "../components/Particles";
import { Moon, RedX } from "../components/Props";
import { Sfx } from "../components/Sfx";
import { Layer } from "../components/Stage";
import { combine, hop, sp } from "../lib/anim";

const T1 = "لا تنام وأنا في عينك";
const T2 = "إلا إذا سمح لك طبيبك";
const SLAM = 76;

export const Scene5: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const asleep = 1 - sp(f, SLAM + 2, { damping: 9, stiffness: 200 });
  const sleepRock = Math.sin(f / 14) * 3;
  const tilt = (-20 + sleepRock) * asleep;
  const pose = combine(hop(f, SLAM + 4, 12, 110));
  const xIn = sp(f, SLAM, { damping: 12, stiffness: 260, mass: 0.7 });
  const xScale = interpolate(xIn, [0, 1], [3.2, 1]);
  // screen shake
  const sh = f >= SLAM ? Math.max(0, 1 - (f - SLAM) / 18) : 0;
  const shX = (random(`shx${f}`) - 0.5) * 50 * sh;
  const shY = (random(`shy${f}`) - 0.5) * 50 * sh;
  const moonIn = sp(f, 4, { damping: 14 });
  const dim = interpolate(f, [SLAM, SLAM + 4, SLAM + 10], [0, 0.35, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <AbsoluteFill style={{ transform: `translate(${shX}px, ${shY}px)` }}>
      <AbsoluteFill style={{ transform: "scale(1.06)" }}>
        <Background palette={PALETTES.night} seed="s5" dur={dur} stars />
      </AbsoluteFill>
      <Layer depth="mid" dur={dur}>
        <div style={{ position: "absolute", left: 700, top: 600, transform: `translateY(${(1 - moonIn) * -300}px) rotate(${Math.sin(f / 30) * 4}deg)` }}>
          <Moon size={280} />
        </div>
        <Character
          x={500}
          footY={1480}
          width={520}
          pose={pose}
          tilt={tilt}
          breathPeriod={asleep > 0.5 ? 3.2 : 1.8}
          float={asleep < 0.5}
          shadowOpacity={0.4}
        />
        {f < SLAM + 6 ? <Zzz x={700} y={1000} start={6} end={SLAM - 10} /> : null}
      </Layer>
      <Layer depth="front" dur={dur}>
        {f >= SLAM ? (
          <div
            style={{
              position: "absolute",
              left: 540 - 260,
              top: 1180 - 260,
              transform: `scale(${xScale}) rotate(${(1 - xIn) * -30}deg)`,
              opacity: Math.min(1, xIn * 3),
              filter: "drop-shadow(0 20px 30px rgba(120,0,20,0.45))",
            }}
          >
            <RedX size={520} />
          </div>
        ) : null}
      </Layer>
      <AbsoluteFill style={{ background: "#ff2f4f", opacity: dim, mixBlendMode: "screen" }} />
      <Layer depth="ui" dur={dur}>
        <KineticCard text={T1} badge="٤" start={10} top={300} fontSize={70} highlight={["تنام"]} accent="#e8243f" />
        <KineticCard text={T2} start={SLAM + 22} top={540} fontSize={46} small color="#4a5a8a" />
      </Layer>
      <Sfx at={10} name="pop" />
      <Sfx at={SLAM} name="slam" volume={0.9} />
      <Sfx at={SLAM + 4} name="boing" volume={0.5} />
      <Sfx at={SLAM + 22} name="pop" volume={0.6} />
    </AbsoluteFill>
  );
};
