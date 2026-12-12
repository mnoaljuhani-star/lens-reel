import React from "react";
import { interpolate, useCurrentFrame } from "remotion";
import { Character, characterHeight } from "../components/Character";
import { KineticCard } from "../components/KineticCard";
import { Dust, SoapBubbles } from "../components/Particles";
import { Sfx } from "../components/Sfx";
import { Shot } from "../components/Shot";
import { combine, hop } from "../lib/anim";
import { LOOKS } from "../looks";
import { cardTimes, spoken, speechEnd } from "../timeline";

const I = 1;
const L = LOOKS[I];
const TXT = "اغسل يدينك ونشّفها قبل ما تلمسني";

export const Scene2: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const A = spoken(I, "اغسل", 0, 10);
  const B = spoken(I, "قبل", 0, 70);
  const END = speechEnd(I);
  // rubbing hands while "wash and dry" is said
  const env = interpolate(f, [A - 4, A + 2, B, B + 6], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const rub = Math.sin(f * 1.25) * env;
  const pose = combine({ y: 0, sx: 1 + Math.abs(rub) * 0.012, sy: 1 - Math.abs(rub) * 0.01 }, hop(f, END, 10, 30));
  const H = characterHeight(L);

  return (
    <Shot
      look={L}
      dur={dur}
      world={
        <>
          <Dust color={L.dust} seed="d2" />
          <Character look={L} pose={pose} rotate={rub * 1.6} dx={rub * 3} />
          <SoapBubbles x={L.x} y={L.footY - H * 0.35} start={A} count={6} spread={L.width * 1.2} />
        </>
      }
      ui={<KineticCard text={TXT} badge="١" times={cardTimes(I, TXT)} top={300} fontSize={46} highlight={["اغسل", "ونشّفها"]} />}
    >
      <Sfx at={0} name="water" volume={0.35} />
      <Sfx at={END + 10} name="tap" volume={0.35} />
    </Shot>
  );
};
