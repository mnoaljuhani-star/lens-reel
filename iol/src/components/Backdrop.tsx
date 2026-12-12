import React from "react";
import { AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame, Easing } from "remotion";
import { push } from "../lib/anim";
import { K, SHEET_H, SHEET_W } from "../layout";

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

/** Whole family in view: the group image fitted so all six characters (heads to shoes) are
 *  inside the frame, on a soft blurred copy of itself that fills 9:16, with a slow push-in. */
export const GroupFit: React.FC<{ dur: number; top: number }> = ({ dur, top }) => {
  const f = useCurrentFrame();
  const W = 1000 / (1310 / SHEET_W); // the six span ~1310 of the 1672px sheet → fit them into 1000px
  const H = (W * SHEET_H) / SHEET_W;
  const left = 540 - (845 / SHEET_W) * W; // group centre (sheet x ≈ 845) on the frame centre
  const s = 1 + 0.06 * interpolate(f, [0, dur], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.sin) });
  const groupCY = top + (440 / SHEET_H) * H;
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#9fb4cc" }}>
      <Img
        src={staticFile("sheets/group.png")}
        style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover", transform: "scale(1.15)", filter: "blur(40px) brightness(0.95)" }}
      />
      <AbsoluteFill style={{ transform: `scale(${s})`, transformOrigin: `540px ${groupCY}px` }}>
        <Img
          src={staticFile("sheets/group.png")}
          style={{
            position: "absolute", left, top, width: W, height: H, filter: "blur(1px)",
            WebkitMaskImage: "radial-gradient(ellipse 62% 64% at 50% 50%, #000 72%, transparent 100%)",
            maskImage: "radial-gradient(ellipse 62% 64% at 50% 50%, #000 72%, transparent 100%)",
          }}
        />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/** Group image full screen with a slow Ken Burns pan across it, lightly blurred. */
export const GroupPan: React.FC<{ dur: number; reverse?: boolean }> = ({ dur, reverse }) => {
  const f = useCurrentFrame();
  const p = interpolate(f, [0, dur], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.sin) });
  const H = 1920 * 1.06;
  const W = (SHEET_W / SHEET_H) * H;
  const a = -(W * 0.2);
  const b = -(W * 0.78 - 1080);
  const x = reverse ? interpolate(p, [0, 1], [b, a]) : interpolate(p, [0, 1], [a, b]);
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#9fb4cc" }}>
      <Img
        src={staticFile("sheets/group.png")}
        style={{
          position: "absolute", height: H, width: W, top: (1920 - H) / 2, left: x,
          transform: `scale(${push(f, dur, 0.04)})`, filter: "blur(2px)",
        }}
      />
    </AbsoluteFill>
  );
};
