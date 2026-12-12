import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import { SheetBackdrop, TextShade } from "../components/Backdrop";
import { KineticCard } from "../components/KineticCard";
import { LensCharacter } from "../components/LensCharacter";
import { Sibling } from "../components/Sibling";
import { UILayer } from "../components/Stage";
import { layoutFor } from "../layout";
import { push } from "../lib/anim";
import { CHAR_SCENES } from "../script";
import { amplitude, cardTimes, FPS, speechEnd, speechStart, TRANS } from "../timeline";

export const TITLE_TOP = 262;
export const LINE_TOP = 378;

const cl = { extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const };
const bump = (f: number, a: number, b: number) => Math.sin(interpolate(f, [a, b], [0, Math.PI], cl));

/** Scenes 2–7: the IOL family. The speaker stands on its own set; the sibling who spoke before
 *  watches from a step behind on the left (leans in, nods along); near the end the next sibling
 *  walks in from the right, the speaker turns to it, and the camera pans over to the newcomer. */
export const CharScene: React.FC<{ i: number; dur: number }> = ({ i, dur }) => {
  const f = useCurrentFrame();
  const c = CHAR_SCENES[i - 1];
  const L = layoutFor(c.key);
  const talkStart = speechStart(i);
  const smallAt = c.small ? cardTimes(i, c.small)[0] - 4 : undefined;
  // slow push-in on set + character together, centred on the character
  const cx = L.char.left + (L.char.w * 1920) / 941 / 2;
  const cam = push(f, dur, 0.045);
  // very slight handheld drift
  const t = f / FPS;
  const hx = Math.sin(t * 0.9) * 4 + Math.sin(t * 2.3 + 1) * 1.5;
  const hy = Math.cos(t * 0.7) * 3 + Math.sin(t * 1.9) * 1.2;
  const hr = Math.sin(t * 0.6 + 2) * 0.15;

  const prev = i > 1 ? CHAR_SCENES[i - 2] : null;
  const next = i < CHAR_SCENES.length ? CHAR_SCENES[i] : null;
  const feetY = L.char.top + (L.char.h * 1920) / 941;
  const backY = feetY - 46; // a step further back on the shelf
  const mid = (talkStart + speechEnd(i)) / 2;

  // previous sibling: leans towards the speaker once it starts, nods along twice
  const prevRot =
    3 * interpolate(f, [talkStart - 4, talkStart + 14], [0, 1], { ...cl, easing: Easing.inOut(Easing.sin) }) +
    1.6 * Math.sin(interpolate(f, [mid - 20, mid - 8], [0, 2 * Math.PI], cl)) +
    1.4 * Math.sin(interpolate(f, [mid + 12, mid + 24], [0, 2 * Math.PI], cl));

  // next sibling walks in (toy-like weight shift from foot to foot, no hopping)
  const enterAt = Math.round(Math.min(Math.max(speechEnd(i) - 40, dur * 0.5), dur - TRANS - 66));
  const WALK = 40;
  const wp = interpolate(f, [enterAt, enterAt + WALK], [0, 1], { ...cl, easing: Easing.out(Easing.cubic) });
  const nextX = interpolate(wp, [0, 1], [1080 + 260, 975]);
  const steps = Math.sin(interpolate(f, [enterAt, enterAt + WALK], [0, 5 * Math.PI], cl));
  const nextRot = 3.2 * steps * (1 - wp * wp) - 3 * bump(f, enterAt + WALK - 6, enterAt + WALK + 30) * 0.8 - 1.5 * wp;
  // speaker turns to the newcomer
  const lean = next ? 3.5 * interpolate(f, [enterAt + 10, enterAt + 30], [0, 1], { ...cl, easing: Easing.inOut(Easing.sin) }) : 0;
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{ transform: `translate(${hx}px, ${hy}px) rotate(${hr}deg) scale(${cam})`, transformOrigin: `${cx}px 62%` }}>
        <SheetBackdrop plate={c.key} offsetX={L.offsetX} />
        {prev ? <Sibling k={prev.key} x={105} y={backY} scale={0.6} rot={prevRot} /> : null}
        {next && f >= enterAt ? <Sibling k={next.key} x={nextX} y={backY} scale={0.6} rot={nextRot} /> : null}
        <LensCharacter
          k={c.key}
          left={L.char.left}
          top={L.char.top}
          w={L.char.w}
          h={L.char.h}
          amp={amplitude(i, f)}
          talkStart={talkStart}
          dur={dur}
          lean={lean}
        />
      </AbsoluteFill>
      <TextShade top={640} />
      <UILayer dur={dur}>
        <KineticCard text={c.title} badge={c.badge} times={cardTimes(i, c.title)} top={TITLE_TOP} fontSize={c.title.length > 30 ? 42 : 48} maxWidth={1000} />
        {/* the small line is spoken last: it takes over the second card's slot (nothing low in the frame) */}
        <KineticCard text={c.line} times={cardTimes(i, c.line)} top={LINE_TOP} fontSize={44} maxWidth={1000} highlight={HIGHLIGHT} exitAt={smallAt === undefined ? undefined : smallAt - 2} />
        {c.small ? (
          <KineticCard text={c.small} times={cardTimes(i, c.small)} top={LINE_TOP} fontSize={44} maxWidth={1000} />
        ) : null}
      </UILayer>
    </AbsoluteFill>
  );
};

const HIGHLIGHT = ["وحدة", "والبعيد", "متصل", "الاستجماتيزم", "الوهج", "بعد", "العملية", "القريب", "والمتوسط", "وسلس"];
