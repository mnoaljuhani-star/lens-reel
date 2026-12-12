import React from "react";
import { useCurrentFrame } from "remotion";
import { Character, characterHeight } from "../components/Character";
import { MinimalIcon } from "../components/Icons";
import { CLIP_ANCHOR, clipFor } from "../components/Plate";
import { KineticCard } from "../components/KineticCard";
import { Dust } from "../components/Particles";
import { Sfx } from "../components/Sfx";
import { Shot } from "../components/Shot";
import { combine, hop, sp } from "../lib/anim";
import { LOOKS } from "../looks";
import { cardTimes, spoken } from "../timeline";

const I = 4;
const L = LOOKS[I];
const T1 = "لا تنام وأنا في عينك";
const T2 = "إلا إذا سمح لك طبيبك";

export const Scene5: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const H = characterHeight(L);
  // the ✕ lands in the pause after "…في عينك", just before "إلا"
  const EXCEPT = spoken(I, "إلا", 0, 90);
  const SLAM = Math.max(spoken(I, "عينك…", 0, 60) + 8, EXCEPT - 10);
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
          <KineticCard text={T1} badge="٤" times={cardTimes(I, T1)} top={300} fontSize={70} highlight={["تنام"]} accent="#e5243b" />
          <KineticCard text={T2} times={cardTimes(I, T2)} top={530} fontSize={46} small color="#3d4560" />
          {clipFor(L) ? (
            <MinimalIcon kind="x" at={SLAM} size={170} x={CLIP_ANCHOR.x + 350} y={CLIP_ANCHOR.headY - 60} />
          ) : (
            <MinimalIcon kind="x" at={SLAM} size={190} x={L.x + L.width * 0.78} y={L.footY - H * 0.82} />
          )}
        </>
      }
    >
      <Sfx at={SLAM} name="thud" volume={0.8} />
      <Sfx at={SLAM + 16} name="tap" volume={0.35} />
    </Shot>
  );
};
