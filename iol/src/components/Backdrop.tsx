import React from "react";
import { AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame, Easing } from "remotion";
import { push } from "../lib/anim";
import { K, layoutFor, SHEET_H, SHEET_W } from "../layout";
import { Sibling } from "./Sibling";

/** Soft dark gradients behind the text cards (top, and bottom when there is a bottom card). */
export const TextShade: React.FC<{ top?: number; bottom?: number }> = ({ top = 620, bottom = 0 }) => (
  <AbsoluteFill style={{ pointerEvents: "none" }}>
    {top > 0 ? (
      <div
        style={{
          position: "absolute", left: 0, right: 0, top: 0, height: top,
          background: "linear-gradient(180deg, rgba(6,16,36,0.42) 0%, rgba(6,16,36,0.22) 55%, rgba(6,16,36,0) 100%)",
        }}
      />
    ) : null}
    {bottom > 0 ? (
      <div
        style={{
          position: "absolute", left: 0, right: 0, bottom: 0, height: bottom,
          background: "linear-gradient(0deg, rgba(6,16,36,0.42) 0%, rgba(6,16,36,0.2) 55%, rgba(6,16,36,0) 100%)",
        }}
      />
    ) : null}
  </AbsoluteFill>
);

/** The character's own sheet as the set: scaled to fill 1080x1920, sides cropped around the
 *  front pose, very light 2px blur. Uses the clean plate (front pose painted out) because the
 *  animated cutout is placed back on that exact spot. The push-in scales the set and the
 *  character together (see CharScene). */
export const SheetBackdrop: React.FC<{ plate: string; offsetX: number }> = ({ plate, offsetX }) => (
  <AbsoluteFill style={{ overflow: "hidden", background: "#9fb4cc" }}>
    <Img
      src={staticFile(`plates/${plate}.png`)}
      style={{ position: "absolute", left: offsetX, top: 0, width: SHEET_W * K, height: SHEET_H * K, filter: "blur(2px)" }}
    />
  </AbsoluteFill>
);

/** Whole family in view: the four original front-pose cutouts standing together on the glass
 *  shelf of the monofocal set (its clean plate), two in a back row and two in front, with a
 *  slow push-in. The family leans in gently with the host's voice. */
export const FamilyStage: React.FC<{ dur: number; amp?: number }> = ({ dur, amp = 0 }) => {
  const f = useCurrentFrame();
  const { offsetX } = layoutFor("monofocal");
  const s = 1 + 0.06 * interpolate(f, [0, dur], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.sin) });
  const sway = (ph: number) => Math.sin(f / 22 + ph) * 0.8 + amp * 1.2;
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <AbsoluteFill style={{ transform: `scale(${s})`, transformOrigin: "540px 1150px" }}>
        <SheetBackdrop plate="monofocal" offsetX={offsetX} />
        {/* back row, between the front pair */}
        <Sibling k="toric" x={405} y={1290} scale={0.42} rot={sway(0.4)} dim={0.9} />
        <Sibling k="edof" x={680} y={1290} scale={0.42} rot={-sway(1.3)} dim={0.9} />
        {/* front row */}
        <Sibling k="multifocal" x={220} y={1470} scale={0.5} rot={sway(2.1)} dim={0.97} />
        <Sibling k="monofocal" x={858} y={1470} scale={0.52} rot={-sway(3.0)} dim={0.97} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
