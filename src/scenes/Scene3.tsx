import React from "react";
import { interpolate, useCurrentFrame } from "remotion";
import { Character, characterHeight } from "../components/Character";
import { MinimalIcon } from "../components/Icons";
import { KineticCard } from "../components/KineticCard";
import { Dust, FallingDrops } from "../components/Particles";
import { Sfx } from "../components/Sfx";
import { Shot } from "../components/Shot";
import { combine, flip, hop, shake } from "../lib/anim";
import { LOOKS } from "../looks";

const L = LOOKS[2];
const T1 = "نظّفني بالمحلول المخصص بس";
const T2 = "لا موية… ولا ريق!";
const SPLIT = 84;
const DROPS = [16, SPLIT - 12] as const;

export const Scene3: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const H = characterHeight(L);
  const env = interpolate(f, [28, 34, 74, 80], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const wiggle = Math.sin(f / 3) * 2.5 * env;
  // part B: look at the ✕ (side, facing right), turn back, shake head
  const turn = flip(f, SPLIT + 16, 6) - flip(f, SPLIT + 34, 6);
  const head = shake(f, SPLIT + 42, 30, 6);
  const pose = combine(hop(f, 24, 10, 26));

  return (
    <Shot
      look={L}
      dur={dur}
      world={
        <>
          <Dust color={L.dust} seed="d3" />
          <Character look={L} pose={pose} rotate={wiggle} tilt={head} turn={turn} sideFacing={-1} />
          <FallingDrops start={DROPS[0]} end={DROPS[1]} x={L.x + 10} y1={L.footY - H * 0.93} fall={520} every={8} spread={70} />
        </>
      }
      ui={
        <>
          <KineticCard text={T1} badge="٢" start={10} top={300} fontSize={66} exitAt={SPLIT - 6} highlight={["بالمحلول", "المخصص"]} />
          <KineticCard text={T2} start={SPLIT + 2} top={320} fontSize={88} wordGap={5} accent="#e5243b" highlight={["موية…", "ريق!"]} />
          <MinimalIcon kind="x" at={SPLIT + 10} size={150} x={L.x + L.width * 0.82} y={L.footY - H * 0.75} />
        </>
      }
    >
      <Sfx at={10} name="pop" volume={0.6} />
      {[0, 1, 2, 3, 4, 5, 6].map((i) => (
        <Sfx key={i} at={DROPS[0] + i * 8 + 13} name="drip" volume={0.35} />
      ))}
      <Sfx at={SPLIT + 2} name="pop" volume={0.6} />
      <Sfx at={SPLIT + 10} name="thud" volume={0.6} />
    </Shot>
  );
};
