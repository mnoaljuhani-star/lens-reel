import React from "react";
import { interpolate, useCurrentFrame } from "remotion";
import { Character } from "../components/Character";
import { KineticCard } from "../components/KineticCard";
import { Dust, FallingDrops } from "../components/Particles";
import { Sfx } from "../components/Sfx";
import { Shot } from "../components/Shot";
import { combine, flip, hop } from "../lib/anim";
import { LOOKS } from "../looks";
import { cardTimes, spoken, speechEnd } from "../timeline";

const I = 3;
const L = LOOKS[I];
const TXT = "محلول جديد كل مرة، لا تعيد استخدام القديم";
// where the lens case sits in photo 04 (fresh solution drops fall into it)
export const CASE = { x: 290, y: 1400 };

export const Scene4: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const NEW = spoken(I, "محلول", 0, 30);
  const OLD = spoken(I, "القديم", 0, 90);
  const END = speechEnd(I);
  // turns to the case (side pose faces left) and leans toward it — "pointing" at it
  const turn = flip(f, 8, 6) - flip(f, OLD + 4, 6);
  const lean = interpolate(f, [14, 24, OLD, OLD + 8], [0, -5, -5, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const pose = combine(hop(f, Math.max(END, OLD + 12), 10, 32));

  return (
    <Shot
      look={L}
      dur={dur}
      world={
        <>
          <Dust color={L.dust} seed="d4" />
          <FallingDrops start={NEW - 6} end={NEW + 40} x={CASE.x} y1={CASE.y} fall={600} every={6} spread={50} seed="d4f" size={13} />
          <Character look={L} pose={pose} turn={turn} tilt={lean} />
        </>
      }
      ui={<KineticCard text={TXT} badge="٣" times={cardTimes(I, TXT)} top={300} fontSize={44} highlight={["جديد"]} />}
    >
      <Sfx at={NEW + 6} name="pour" volume={0.45} />
    </Shot>
  );
};
