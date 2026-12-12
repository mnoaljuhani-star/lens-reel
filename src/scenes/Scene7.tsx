import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { Background, PALETTES } from "../components/Background";
import { Character } from "../components/Character";
import { KineticCard } from "../components/KineticCard";
import { RisingHearts, SparkleBurst } from "../components/Particles";
import { CTAButton } from "../components/Props";
import { Sfx } from "../components/Sfx";
import { Layer } from "../components/Stage";
import { combine, hop, sp } from "../lib/anim";

const TXT = "عيونك تستاهل الاهتمام";
const CTA = "احفظ الفيديو وشاركه";
const BTN = 48;

export const Scene7: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const waveEnv = interpolate(f, [14, 20, 44, 50, 100, 106, 128, 134], [0, 1, 1, 0, 0, 1, 1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const wave = Math.sin(f / 2.6) * 7 * waveEnv;
  const pose = combine(hop(f, 66, 14, 130));
  const btn = sp(f, BTN, { damping: 9, stiffness: 160 });
  const pulse = f > BTN + 20 ? 1 + 0.04 * Math.sin(((f - BTN - 20) / 18) * Math.PI * 2) : 1;
  const glow = f > BTN + 20 ? 0.5 + 0.5 * Math.sin(((f - BTN - 20) / 18) * Math.PI * 2) : 0;

  return (
    <AbsoluteFill>
      <Background palette={PALETTES.rose} seed="s7" dur={dur} />
      <Layer depth="mid" dur={dur}>
        <RisingHearts start={4} count={18} seed="s7h" />
        <Character x={540} footY={1340} width={500} pose={pose} rotate={wave} />
      </Layer>
      <Layer depth="front" dur={dur}>
        <SparkleBurst x={540} y={1080} at={66} radius={340} count={10} seed="s7s" />
      </Layer>
      <Layer depth="ui" dur={dur}>
        <KineticCard text={TXT} start={10} top={300} fontSize={86} wordGap={6} accent="#ff3f7f" highlight={["الاهتمام"]} />
        <div style={{ position: "absolute", left: 0, right: 0, top: 1405, display: "flex", justifyContent: "center", opacity: Math.min(1, btn * 2) }}>
          <CTAButton text={CTA} scale={btn * pulse} glow={glow} />
        </div>
      </Layer>
      <Sfx at={10} name="pop" />
      <Sfx at={BTN} name="pop" />
      <Sfx at={BTN + 2} name="ding" volume={0.6} />
      <Sfx at={66} name="boing" volume={0.5} />
    </AbsoluteFill>
  );
};
