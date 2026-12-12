import React from "react";
import { interpolate, useCurrentFrame } from "remotion";
import { Character } from "../components/Character";
import { KineticCard } from "../components/KineticCard";
import { Dust } from "../components/Particles";
import { Sfx } from "../components/Sfx";
import { Shot } from "../components/Shot";
import { combine, hop } from "../lib/anim";
import { LOOKS } from "../looks";

const L = LOOKS[1];
const TXT = "اغسل يدينك ونشّفها قبل ما تلمسني";

export const Scene2: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  // rubbing hands: a small, quick shimmy
  const env = interpolate(f, [22, 28, 84, 90], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const rub = Math.sin(f * 1.25) * env;
  const pose = combine({ y: 0, sx: 1 + Math.abs(rub) * 0.012, sy: 1 - Math.abs(rub) * 0.01 }, hop(f, 100, 12, 40));

  return (
    <Shot
      look={L}
      dur={dur}
      world={
        <>
          <Dust color={L.dust} seed="d2" />
          <Character look={L} pose={pose} rotate={rub * 1.6} dx={rub * 3} />
        </>
      }
      ui={<KineticCard text={TXT} badge="١" start={14} top={300} fontSize={66} highlight={["اغسل", "ونشّفها"]} />}
    >
      <Sfx at={14} name="pop" volume={0.6} />
      <Sfx at={111} name="tap" volume={0.45} />
    </Shot>
  );
};
