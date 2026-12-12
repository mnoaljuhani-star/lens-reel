import React from "react";
import { useCurrentFrame } from "remotion";
import { Character, characterHeight } from "../components/Character";
import { MinimalIcon } from "../components/Icons";
import { KineticCard } from "../components/KineticCard";
import { Dust } from "../components/Particles";
import { Sfx } from "../components/Sfx";
import { Shot } from "../components/Shot";
import { combine, hop, sp } from "../lib/anim";
import { LOOKS } from "../looks";

const L = LOOKS[4];
const T1 = "لا تنام وأنا في عينك";
const T2 = "إلا إذا سمح لك طبيبك";
const SLAM = 76;

export const Scene5: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const H = characterHeight(L);
  const asleep = 1 - sp(f, SLAM + 2, { damping: 16, stiffness: 150 });
  const tilt = (-12 + Math.sin(f / 16) * 1.5) * asleep;
  const pose = combine(hop(f, SLAM + 6, 10, 34));

  return (
    <Shot
      look={L}
      dur={dur}
      jolt={14}
      joltAt={SLAM}
      world={
        <>
          <Dust color={L.dust} seed="d5" count={30} />
          <Character look={L} pose={pose} tilt={tilt} breathPeriod={asleep > 0.5 ? 4 : 2.4} />
        </>
      }
      ui={
        <>
          <KineticCard text={T1} badge="٤" start={10} top={300} fontSize={70} highlight={["تنام"]} accent="#e5243b" />
          <KineticCard text={T2} start={SLAM + 22} top={530} fontSize={46} small color="#3d4560" />
          <MinimalIcon kind="x" at={SLAM} size={190} x={L.x + L.width * 0.78} y={L.footY - H * 0.82} />
        </>
      }
    >
      <Sfx at={10} name="pop" volume={0.6} />
      <Sfx at={SLAM} name="thud" volume={0.85} />
      <Sfx at={SLAM + 16} name="tap" volume={0.4} />
      <Sfx at={SLAM + 22} name="pop" volume={0.5} />
    </Shot>
  );
};
