import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import { push } from "../lib/anim";
import { TRANS, TransitionType } from "../timeline";

/** UI layer: text follows the camera only slightly so it stays readable. */
export const UILayer: React.FC<{ dur: number; children: React.ReactNode }> = ({ dur, children }) => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{ transform: `scale(${push(frame, dur, 0.012)})`, transformOrigin: "50% 30%" }}>
      {children}
    </AbsoluteFill>
  );
};

/** Scene enter transition (TRANS frames): focus-pull dissolve or whip-pan with directional motion blur. */
export const TransitionWrap: React.FC<{
  id: string;
  enter?: TransitionType;
  exit?: TransitionType;
  dur: number;
  children: React.ReactNode;
}> = ({ id, enter, exit, dur, children }) => {
  const frame = useCurrentFrame();
  const opts = { extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const, easing: Easing.inOut(Easing.cubic) };
  const eIn = interpolate(frame, [0, TRANS], [0, 1], opts);
  const eOut = interpolate(frame, [dur - TRANS, dur], [0, 1], opts);

  const style: React.CSSProperties = {};
  let blurX = 0;
  let blurAll = 0;
  let tx = 0;
  let scale = 1;

  if (enter === "dissolve" && frame < TRANS) {
    style.opacity = eIn;
    blurAll = (1 - eIn) * 14;
    scale = 1 + (1 - eIn) * 0.04;
  }
  if (exit === "dissolve" && frame >= dur - TRANS) {
    blurAll = Math.max(blurAll, eOut * 14);
  }
  if (enter === "whip" && frame < TRANS) {
    tx += (1 - eIn) * 1080;
    blurX = Math.sin(eIn * Math.PI) * 40;
  }
  if (exit === "whip" && frame >= dur - TRANS) {
    tx -= eOut * 1080;
    blurX = Math.max(blurX, Math.sin(eOut * Math.PI) * 40);
  }
  if (tx !== 0 || scale !== 1) style.transform = `translateX(${tx}px) scale(${scale})`;
  const fid = `mb-${id}`;
  if (blurX > 0.5) style.filter = `url(#${fid})`;
  else if (blurAll > 0.3) style.filter = `blur(${blurAll}px)`;

  return (
    <AbsoluteFill>
      <svg width={0} height={0} style={{ position: "absolute" }}>
        <filter id={fid} x="-10%" y="0" width="120%" height="100%">
          <feGaussianBlur stdDeviation={`${blurX.toFixed(1)} 0`} />
        </filter>
      </svg>
      <AbsoluteFill style={{ ...style, overflow: "hidden" }}>{children}</AbsoluteFill>
    </AbsoluteFill>
  );
};
