import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { SheetBackdrop, TextShade } from "../components/Backdrop";
import { KineticCard } from "../components/KineticCard";
import { LensCharacter } from "../components/LensCharacter";
import { NameTag } from "../components/NameTag";
import { UILayer } from "../components/Stage";
import { layoutFor } from "../layout";
import { push } from "../lib/anim";
import { CHAR_SCENES } from "../script";
import { amplitude, cardTimes, speechStart } from "../timeline";

export const TITLE_TOP = 250;
export const LINE_TOP = 392;

/** Scenes 2–7: one lens on its own sheet, speaking about itself. */
export const CharScene: React.FC<{ i: number; dur: number }> = ({ i, dur }) => {
  const f = useCurrentFrame();
  const c = CHAR_SCENES[i - 1];
  const L = layoutFor(c.key);
  const talkStart = speechStart(i);
  // slow push-in on set + character together, centred on the character
  const cx = L.char.left + (L.char.w * 1920) / 941 / 2;
  const cam = push(f, dur, 0.045);
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{ transform: `scale(${cam})`, transformOrigin: `${cx}px 62%` }}>
        <SheetBackdrop plate={c.key} offsetX={L.offsetX} />
        <LensCharacter
          k={c.key}
          left={L.char.left}
          top={L.char.top}
          w={L.char.w}
          h={L.char.h}
          amp={amplitude(i, f)}
          talkStart={talkStart}
          dur={dur}
        />
        <NameTag text={c.tag} x={L.tag.x} y={L.tag.y} at={-30} />
      </AbsoluteFill>
      <TextShade top={600} bottom={c.small ? 300 : 0} />
      <UILayer dur={dur}>
        <KineticCard text={c.title} badge={c.badge} times={cardTimes(i, c.title)} top={TITLE_TOP} fontSize={c.title.length > 30 ? 44 : 52} maxWidth={900} />
        <KineticCard text={c.line} times={cardTimes(i, c.line)} top={LINE_TOP} fontSize={46} maxWidth={940} highlight={HIGHLIGHT} />
        {c.small ? (
          <KineticCard text={c.small} times={cardTimes(i, c.small)} top={Math.round(L.tag.y + 64)} fontSize={40} maxWidth={900} color="#2a3a6a" />
        ) : null}
      </UILayer>
    </AbsoluteFill>
  );
};

const HIGHLIGHT = ["وحدة", "والبعيد", "متصل", "الاستجماتيزم", "الوهج", "بعد", "العملية", "القريب", "والمتوسط", "وسلس"];
