import React from "react";
import { interpolate, useCurrentFrame } from "remotion";
import { Character } from "../components/Character";
import { KineticCard } from "../components/KineticCard";
import { Dust } from "../components/Particles";
import { Sfx } from "../components/Sfx";
import { Shot } from "../components/Shot";
import { FONT } from "../fonts";
import { combine, hop, sp } from "../lib/anim";
import { LOOKS } from "../looks";

const L = LOOKS[6];
const TXT = "عيونك تستاهل الاهتمام";
const CTA = "احفظ الفيديو وشاركه";
const BTN = 48;

export const Scene7: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const env = interpolate(f, [14, 20, 44, 50, 104, 110, 128, 134], [0, 1, 1, 0, 0, 1, 1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const wave = Math.sin(f / 3.2) * 3 * env;
  const pose = combine(hop(f, 66, 12, 40));
  const btn = sp(f, BTN, { damping: 16, stiffness: 150 });
  const pulse = f > BTN + 20 ? 1 + 0.018 * Math.sin(((f - BTN - 20) / 22) * Math.PI * 2) : 1;

  return (
    <Shot
      look={L}
      dur={dur}
      world={
        <>
          <Dust color={L.dust} seed="d7" count={50} />
          <Character look={L} pose={pose} rotate={wave} />
        </>
      }
      ui={
        <>
          <KineticCard text={TXT} start={10} top={300} fontSize={84} wordGap={6} accent="#e0407a" highlight={["الاهتمام"]} />
          <div
            style={{
              position: "absolute",
              left: 0,
              right: 0,
              top: 1410,
              display: "flex",
              justifyContent: "center",
            }}
          >
            <div
              dir="rtl"
              style={{
                opacity: btn,
                transform: `translateY(${(1 - btn) * 30}px) scale(${(0.92 + 0.08 * btn) * pulse})`,
                padding: "28px 64px 22px",
                borderRadius: 999,
                background: "linear-gradient(180deg, #3d86ff 0%, #2363e0 100%)",
                color: "#fff",
                fontFamily: FONT,
                fontWeight: 800,
                fontSize: 54,
                boxShadow: "0 18px 40px rgba(20,70,200,0.35), inset 0 1px 0 rgba(255,255,255,0.4)",
                whiteSpace: "nowrap",
              }}
            >
              {CTA}
            </div>
          </div>
        </>
      }
    >
      <Sfx at={10} name="pop" volume={0.6} />
      <Sfx at={BTN} name="pop" volume={0.6} />
      <Sfx at={BTN + 2} name="ding" volume={0.45} />
      <Sfx at={77} name="tap" volume={0.4} />
    </Shot>
  );
};
