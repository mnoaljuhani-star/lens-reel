import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { Background, PALETTES } from "../components/Background";
import { Character } from "../components/Character";
import { KineticCard } from "../components/KineticCard";
import { FallingDrops, SparkleBurst } from "../components/Particles";
import { Bottle, NoSign, Tap } from "../components/Props";
import { Sfx } from "../components/Sfx";
import { Layer } from "../components/Stage";
import { combine, flip, hop, land, shake, sp } from "../lib/anim";

const T1 = "نظّفني بالمحلول المخصص بس";
const T2 = "لا موية… ولا ريق!";
const SPLIT = 84;

export const Scene3: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  // Part A — solution drops & happy wiggle
  const bottleIn = sp(f, 6, { damping: 12 });
  const bottleOut = sp(f, SPLIT - 6, { damping: 16 });
  const wiggleEnv = interpolate(f, [26, 32, 74, 80], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const wiggle = Math.sin(f / 2.4) * 6 * wiggleEnv;
  // Part B — crossed-out tap, look at it (side), turn back & shake head
  const tapIn = sp(f, SPLIT + 2, { damping: 10 });
  const noP = interpolate(f, [SPLIT + 14, SPLIT + 26], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const turn = flip(f, SPLIT + 4, 6) - flip(f, SPLIT + 24, 6);
  const head = shake(f, SPLIT + 32, 34, 8);
  const slideX = interpolate(f, [SPLIT - 4, SPLIT + 10], [0, -150], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const pose = combine(
    { y: 0, sx: 1 + Math.abs(wiggle) * 0.006, sy: 1 - Math.abs(wiggle) * 0.006 },
    hop(f, 22, 12, 70),
    land(f, SPLIT + 10, 0.12)
  );

  return (
    <AbsoluteFill>
      <Background palette={PALETTES.aqua} seed="s3" dur={dur} />
      <Layer depth="mid" dur={dur}>
        <Character
          x={540 + slideX}
          footY={1480}
          width={500}
          pose={pose}
          rotate={wiggle}
          tilt={head}
          turn={turn}
          sideFacing={-1}
        />
      </Layer>
      <Layer depth="front" dur={dur}>
        {f < SPLIT + 20 ? (
          <div
            style={{
              position: "absolute",
              left: 640,
              top: 640,
              transformOrigin: "50% 50%",
              transform: `translate(${(1 - bottleIn) * 500 + bottleOut * 600}px, ${(1 - bottleIn) * -300 - bottleOut * 400}px) rotate(${-140 + Math.sin(f / 5) * 4}deg)`,
            }}
          >
            <Bottle size={150} />
          </div>
        ) : null}
        <FallingDrops start={18} end={SPLIT - 8} x={600} y0={830} y1={1010} every={9} color="#4fc0ff" />
        <SparkleBurst x={540} y={1200} at={40} radius={260} count={7} seed="s3s" />
        {f >= SPLIT ? (
          <div
            style={{
              position: "absolute",
              left: 620,
              top: 960,
              width: 380,
              height: 380,
              transform: `scale(${tapIn}) rotate(${(1 - tapIn) * 30}deg)`,
            }}
          >
            <Tap size={380} style={{ position: "absolute", inset: 0, filter: "drop-shadow(0 18px 24px rgba(40,60,120,0.25))" }} />
            <NoSign size={380} progress={noP} style={{ position: "absolute", inset: 0, filter: "drop-shadow(0 8px 16px rgba(200,20,50,0.35))" }} />
          </div>
        ) : null}
      </Layer>
      <Layer depth="ui" dur={dur}>
        <KineticCard text={T1} badge="٢" start={10} top={300} fontSize={66} exitAt={SPLIT - 6} highlight={["بالمحلول", "المخصص"]} />
        <KineticCard text={T2} start={SPLIT + 2} top={330} fontSize={92} wordGap={5} accent="#e8243f" highlight={["موية…", "ريق!"]} />
      </Layer>
      <Sfx at={6} name="whoosh" volume={0.4} />
      <Sfx at={10} name="pop" />
      {[18, 27, 36, 45, 54, 63, 72].map((b) => (
        <Sfx key={b} at={b + 16} name="drip" volume={0.45} />
      ))}
      <Sfx at={22} name="boing" volume={0.4} />
      <Sfx at={SPLIT - 6} name="whoosh" volume={0.5} />
      <Sfx at={SPLIT + 2} name="pop" />
      <Sfx at={SPLIT + 14} name="slam" volume={0.45} />
      <Sfx at={SPLIT + 32} name="boing" volume={0.45} />
    </AbsoluteFill>
  );
};
