import React from "react";
import { interpolate, useCurrentFrame } from "remotion";
import { Character } from "../components/Character";
import { KineticCard } from "../components/KineticCard";
import { Dust, FallingDrops } from "../components/Particles";
import { Sfx } from "../components/Sfx";
import { Shot } from "../components/Shot";
import { combine, flip, hop } from "../lib/anim";
import { LOOKS } from "../looks";

const L = LOOKS[3];
const TXT = "محلول جديد كل مرة، لا تعيد استخدام القديم";
// where the lens case sits in photo 04 (fresh drops fall into it)
export const CASE = { x: 290, y: 1400 };

export const Scene4: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  // watch the case (side pose faces left), lean in, turn back, small hop
  const turn = flip(f, 16, 6) - flip(f, 92, 6);
  const lean = interpolate(f, [22, 32, 84, 92], [0, -4, -4, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const pose = combine(hop(f, 102, 12, 40));

  return (
    <Shot
      look={L}
      dur={dur}
      world={
        <>
          <Dust color={L.dust} seed="d4" />
          <FallingDrops start={40} end={86} x={CASE.x} y1={CASE.y} fall={600} every={7} spread={60} seed="d4f" />
          <Character look={L} pose={pose} turn={turn} tilt={lean} />
        </>
      }
      ui={<KineticCard text={TXT} badge="٣" start={8} top={300} fontSize={64} highlight={["جديد"]} />}
    >
      <Sfx at={8} name="pop" volume={0.6} />
      {[0, 1, 2, 3, 4, 5, 6].map((i) => (
        <Sfx key={i} at={40 + i * 7 + 13} name="drip" volume={0.3} />
      ))}
      <Sfx at={113} name="tap" volume={0.45} />
    </Shot>
  );
};
