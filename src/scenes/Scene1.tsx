import React from "react";
import { Easing, interpolate, useCurrentFrame } from "remotion";
import { Character } from "../components/Character";
import { KineticCard } from "../components/KineticCard";
import { Dust } from "../components/Particles";
import { Sfx } from "../components/Sfx";
import { Shot } from "../components/Shot";
import { combine, hop, land } from "../lib/anim";
import { LOOKS } from "../looks";
import { cardTimes, spoken, speechEnd } from "../timeline";

const I = 0;
const L = LOOKS[I];
const T1 = "أنا عدستك!";
const T2 = "خلّني أعلّمك كيف تحافظ عليّ";
const IN = 24; // hops onto the vanity from the right: three small hops

export const Scene1: React.FC<{ dur: number; cover?: boolean }> = ({ dur, cover }) => {
  const live = useCurrentFrame();
  const f = cover ? IN + 16 : live; // cover: settled on the vanity, eyes open, smiling
  const dx = interpolate(f, [0, IN], [560, 0], { extrapolateRight: "clamp", easing: Easing.out(Easing.quad) });
  const hopIn = f < IN ? { y: -40 * Math.abs(Math.sin((Math.PI * f) / 8)), sx: 1, sy: 1.02 } : { y: 0, sx: 1, sy: 1 };
  const W = Math.max(IN + 4, spoken(I, "هلا!"));
  const END = speechEnd(I);
  const pose = combine(hopIn, land(f, IN, 0.07), hop(f, END - 4, 10, 32));
  const waveEnv = interpolate(f, [W, W + 6, W + 26, W + 32], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const wave = Math.sin((f - W) / 3.2) * 3 * waveEnv;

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
        cover ? null : (
          <>
            <KineticCard text={T1} times={cardTimes(I, T1)} top={300} fontSize={100} highlight={["عدستك!"]} />
            <KineticCard text={T2} times={cardTimes(I, T2)} top={520} fontSize={60} />
          </>
        )
      }
    >
      {cover ? null : (
        <>
          {[0, 8, 16].map((a) => (
            <Sfx key={a} at={a + 7} name="tap" volume={0.45} />
          ))}
          <Sfx at={cardTimes(I, T1)[0]} name="pop" volume={0.5} />
          <Sfx at={cardTimes(I, T2)[0]} name="pop" volume={0.5} />
          <Sfx at={END + 6} name="tap" volume={0.35} />
        </>
      )}
    </Shot>
  );
};
