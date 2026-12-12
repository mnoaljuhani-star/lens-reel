import React from "react";
import { interpolate, useCurrentFrame } from "remotion";
import { Character, characterHeight } from "../components/Character";
import { KineticCard } from "../components/KineticCard";
import { Dust, FallingDrops } from "../components/Particles";
import { Sfx } from "../components/Sfx";
import { Shot } from "../components/Shot";
import { combine, flip, hop, shake } from "../lib/anim";
import { LOOKS } from "../looks";
import { cardTimes, spoken, speechEnd } from "../timeline";

const I = 2;
const L = LOOKS[I];
const T1 = "نظّفني بالمحلول المخصص بس";
const T2 = "لا موية… ولا ريق!";

export const Scene3: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const H = characterHeight(L);
  const NO = spoken(I, "لا", 0, 80); // "لا موية"
  const NO2 = spoken(I, "ولا", 0, NO + 14);
  const END = speechEnd(I);
  const DROP_END = NO - 10;
  const env = interpolate(f, [14, 20, DROP_END, DROP_END + 6], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const wiggle = Math.sin(f / 3) * 2.5 * env;
  // turns to the tap (side pose, facing right), turns back, shakes head "no"
  const turn = flip(f, NO - 6, 6) - flip(f, NO2 - 4, 6);
  const head = shake(f, NO2 + 2, Math.max(24, END - NO2 + 8), 7);
  const pose = combine(hop(f, 20, 10, 24));
  const t1 = cardTimes(I, T1);

  return (
    <Shot
      look={L}
      dur={dur}
      world={
        <>
          <Dust color={L.dust} seed="d3" />
          <Character look={L} pose={pose} rotate={wiggle} tilt={head} turn={turn} sideFacing={-1} />
          <FallingDrops start={6} end={DROP_END - 12} x={L.x + 10} y1={L.footY - H * 0.93} fall={520} every={8} spread={70} />
        </>
      }
      ui={
        <>
          <KineticCard text={T1} badge="٢" times={t1} top={300} fontSize={66} exitAt={NO - 8} highlight={["بالمحلول", "المخصص"]} />
          <KineticCard text={T2} times={cardTimes(I, T2)} top={320} fontSize={88} accent="#e5243b" highlight={["موية…", "ريق!"]} />
        </>
      }
    >
      {new Array(Math.max(0, Math.floor((DROP_END - 18) / 8))).fill(0).map((_, k) => (
        <Sfx key={k} at={6 + k * 8 + 13} name="drip" volume={0.3} />
      ))}
      <Sfx at={NO} name="reject" volume={0.5} />
    </Shot>
  );
};
