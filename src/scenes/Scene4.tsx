import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import { Background, PALETTES } from "../components/Background";
import { Character } from "../components/Character";
import { KineticCard } from "../components/KineticCard";
import { Bubbles, SparkleBurst } from "../components/Particles";
import { Bottle, LensCase } from "../components/Props";
import { Sfx } from "../components/Sfx";
import { Layer } from "../components/Stage";
import { combine, flip, hop, land, sp } from "../lib/anim";

const CUP_R = 30 + 140;
const CUP_L = 30 + 420;
const TXT = "محلول جديد كل مرة، لا تعيد استخدام القديم";

export const Scene4: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const ease = { extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const, easing: Easing.inOut(Easing.quad) };
  const drain = interpolate(f, [22, 50], [0.82, 0], ease);
  const fillR = interpolate(f, [56, 72], [0, 0.82], ease);
  const fillL = interpolate(f, [72, 88], [0, 0.82], ease);
  const fresh = f < 53 ? 0 : 1;
  const level = f < 53 ? drain : fillR;
  const levelL = f < 53 ? drain : fillL;
  // bottle hovers over R cup, then L cup, tilting to pour
  const bIn = sp(f, 44, { damping: 13 });
  const bOut = sp(f, 90, { damping: 16 });
  const bx = interpolate(f, [52, 56, 70, 74], [CUP_R, CUP_R, CUP_R, CUP_L], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const tiltB = interpolate(f, [48, 56, 86, 92], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const curFill = f < 72 ? fillR : fillL;
  const caseIn = sp(f, 4, { damping: 11 });
  const caseLand = land(f, 16, 0.16);
  // character watches (side pose, facing the case on the left), then turns back and hops
  const turn = flip(f, 16, 6) - flip(f, 90, 6);
  const lean = interpolate(f, [22, 30, 84, 90], [0, -6, -6, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const pose = combine(hop(f, 100, 14, 120));
  const pourOn = f >= 56 && f <= 87;

  return (
    <AbsoluteFill>
      <Background palette={PALETTES.mint} seed="s4" dur={dur} />
      <Layer depth="mid" dur={dur}>
        <Character x={830} footY={1480} width={400} pose={pose} turn={turn} tilt={lean} />
      </Layer>
      <Layer depth="front" dur={dur}>
        <div
          style={{
            position: "absolute",
            left: 30,
            top: 990,
            transformOrigin: "50% 100%",
            transform: `translateY(${(1 - caseIn) * 700}px) scale(${caseLand.sx}, ${caseLand.sy})`,
            filter: "drop-shadow(0 22px 30px rgba(30,80,120,0.22))",
          }}
        >
          <LensCase size={560} level={level} levelL={levelL} fresh={fresh} />
        </div>
        {f >= 44 && f < 110 ? (
          <div
            style={{
              position: "absolute",
              left: bx - 75 + 150,
              top: 680,
              transformOrigin: "50% 100%",
              transform: `translate(${(1 - bIn) * 600 + bOut * 700}px, ${(1 - bIn) * -300 - bOut * 300}px) rotate(${-150 * tiltB}deg)`,
            }}
          >
            <Bottle size={130} />
          </div>
        ) : null}
        {pourOn ? (
          <div
            style={{
              position: "absolute",
              left: bx - 8,
              top: 1140,
              width: 16,
              height: 1404 - curFill * 180 - 1140,
              borderRadius: 8,
              background: "linear-gradient(90deg, rgba(120,210,255,0.7), rgba(255,255,255,0.95), rgba(80,180,255,0.8))",
              boxShadow: "0 0 18px rgba(120,210,255,0.6)",
            }}
          />
        ) : null}
        {f < 53 ? (
          <Bubbles start={22} x={300} y={1300} spread={420} rise={160} count={10} seed="murk" minSize={14} maxSize={34} />
        ) : null}
        <SparkleBurst x={300} y={1220} at={86} radius={280} count={10} seed="s4s" />
      </Layer>
      <Layer depth="ui" dur={dur}>
        <KineticCard text={TXT} badge="٣" start={8} top={300} fontSize={64} highlight={["جديد"]} />
      </Layer>
      <Sfx at={4} name="whoosh" volume={0.35} />
      <Sfx at={16} name="boing" volume={0.4} />
      <Sfx at={8} name="pop" />
      <Sfx at={22} name="whoosh" volume={0.3} />
      <Sfx at={56} name="drip" volume={0.5} />
      <Sfx at={66} name="drip" volume={0.5} />
      <Sfx at={76} name="drip" volume={0.5} />
      <Sfx at={86} name="sparkle" volume={0.7} />
      <Sfx at={100} name="boing" volume={0.5} />
    </AbsoluteFill>
  );
};
