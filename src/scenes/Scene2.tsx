import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { Background, PALETTES } from "../components/Background";
import { Character } from "../components/Character";
import { KineticCard } from "../components/KineticCard";
import { Bubbles, SparkleBurst } from "../components/Particles";
import { Soap } from "../components/Props";
import { Sfx } from "../components/Sfx";
import { Layer } from "../components/Stage";
import { combine, hop, land, sp } from "../lib/anim";

const TXT = "اغسل يدينك ونشّفها قبل ما تلمسني";

export const Scene2: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  // rubbing hands: fast small shimmy + squash pulses
  const rubEnv = interpolate(f, [22, 28, 84, 90], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const rub = Math.sin(f * 1.3) * rubEnv;
  const pose = combine(
    { y: 0, sx: 1 + Math.abs(rub) * 0.025, sy: 1 - Math.abs(rub) * 0.02 },
    hop(f, 98, 14, 110)
  );
  const soapIn = sp(f, 8, { damping: 9, stiffness: 150 });
  const soapLand = land(f, 20, 0.22);

  return (
    <AbsoluteFill>
      <Background palette={PALETTES.mint} seed="s2" dur={dur} />
      <Layer depth="mid" dur={dur}>
        <Bubbles start={6} x={540} y={1500} spread={900} rise={1100} count={22} seed="s2a" />
        <Character x={620} footY={1480} width={520} pose={pose} rotate={rub * 3.5} offsetX={rub * 9} />
      </Layer>
      <Layer depth="front" dur={dur}>
        <div
          style={{
            position: "absolute",
            left: 60,
            top: 1300,
            transformOrigin: "50% 100%",
            transform: `translateY(${(1 - soapIn) * -500}px) rotate(${(1 - soapIn) * -40}deg) scale(${soapLand.sx}, ${soapLand.sy})`,
          }}
        >
          <Soap size={310} />
        </div>
        <Bubbles start={14} x={220} y={1320} spread={260} rise={700} count={16} seed="s2b" minSize={24} maxSize={80} />
        <SparkleBurst x={620} y={1250} at={34} radius={200} count={6} seed="s2s" />
      </Layer>
      <Layer depth="ui" dur={dur}>
        <KineticCard text={TXT} badge="١" start={14} top={300} fontSize={66} highlight={["اغسل", "ونشّفها"]} />
      </Layer>
      <Sfx at={8} name="whoosh" volume={0.35} />
      <Sfx at={20} name="boing" volume={0.55} />
      <Sfx at={14} name="pop" />
      <Sfx at={40} name="pop" volume={0.3} />
      <Sfx at={62} name="pop" volume={0.3} />
      <Sfx at={98} name="boing" volume={0.5} />
    </AbsoluteFill>
  );
};
