import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import { Background, PALETTES } from "../components/Background";
import { Character } from "../components/Character";
import { KineticCard } from "../components/KineticCard";
import { SparkleBurst } from "../components/Particles";
import { Sfx } from "../components/Sfx";
import { Layer } from "../components/Stage";
import { combine, hop, land } from "../lib/anim";

const T1 = "أنا عدستك!";
const T2 = "خلّني أعلّمك كيف تحافظ عليّ";

export const Scene1: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const LAND = 18;
  // jump-in arc from bottom-left
  const t = Math.min(1, f / LAND);
  const x = 140 + 400 * Easing.out(Easing.quad)(t);
  const airY = interpolate(t, [0, 1], [760, 0]) - 520 * 4 * t * (1 - t);
  const pose =
    f < LAND
      ? { y: airY, sx: 0.9, sy: 1.14 }
      : combine(land(f, LAND, 0.24), hop(f, 66, 14, 90));
  const spin = f < LAND ? interpolate(t, [0, 1], [-25, 0]) : 0;
  // wave: playful rocking from the feet
  const waveEnv = interpolate(f, [28, 34, 56, 62], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const wave = Math.sin((f - 28) / 2.6) * 7 * waveEnv;

  return (
    <AbsoluteFill>
      <Background palette={PALETTES.sky} seed="s1" dur={dur} />
      <Layer depth="mid" dur={dur}>
        <Character x={x} footY={1480} width={540} pose={pose} rotate={spin + wave} float={f > LAND + 6} />
      </Layer>
      <Layer depth="front" dur={dur}>
        <SparkleBurst x={540} y={1180} at={LAND} radius={330} seed="s1b" />
      </Layer>
      <Layer depth="ui" dur={dur}>
        <KineticCard text={T1} start={20} top={300} fontSize={104} highlight={["عدستك!"]} />
        <KineticCard text={T2} start={42} top={520} fontSize={62} wordGap={4} />
      </Layer>
      <Sfx at={0} name="whoosh" volume={0.6} />
      <Sfx at={LAND} name="boing" volume={0.7} />
      <Sfx at={20} name="pop" />
      <Sfx at={42} name="pop" />
      <Sfx at={61} name="boing" volume={0.4} />
    </AbsoluteFill>
  );
};
