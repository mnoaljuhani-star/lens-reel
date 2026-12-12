import React from "react";
import { Easing, interpolate, useCurrentFrame } from "remotion";
import { Character } from "../components/Character";
import { KineticCard } from "../components/KineticCard";
import { Dust } from "../components/Particles";
import { Sfx } from "../components/Sfx";
import { Shot } from "../components/Shot";
import { combine, hop, land } from "../lib/anim";
import { LOOKS } from "../looks";

const L = LOOKS[0];
const T1 = "أنا عدستك!";
const T2 = "خلّني أعلّمك كيف تحافظ عليّ";
const IN = 30; // three small hops in from the right

export const Scene1: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const dx = interpolate(f, [0, IN], [620, 0], { extrapolateRight: "clamp", easing: Easing.out(Easing.quad) });
  const hopIn = f < IN ? { y: -42 * Math.abs(Math.sin((Math.PI * f) / 10)), sx: 1, sy: 1.02 } : { y: 0, sx: 1, sy: 1 };
  const pose = combine(hopIn, land(f, IN, 0.07), hop(f, 72, 12, 38));
  const waveEnv = interpolate(f, [38, 44, 58, 64], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const wave = Math.sin((f - 38) / 3.2) * 3 * waveEnv;

  return (
    <Shot
      look={L}
      dur={dur}
      world={
        <>
          <Dust color={L.dust} seed="d1" />
          <Character look={L} dx={dx} pose={pose} rotate={wave} />
        </>
      }
      ui={
        <>
          <KineticCard text={T1} start={20} top={300} fontSize={100} highlight={["عدستك!"]} />
          <KineticCard text={T2} start={42} top={520} fontSize={60} />
        </>
      }
    >
      {[0, 10, 20].map((a) => (
        <Sfx key={a} at={a + 9} name="tap" volume={0.5} />
      ))}
      <Sfx at={20} name="pop" volume={0.6} />
      <Sfx at={42} name="pop" volume={0.6} />
      <Sfx at={83} name="tap" volume={0.4} />
    </Shot>
  );
};
