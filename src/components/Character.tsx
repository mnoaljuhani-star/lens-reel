import React from "react";
import { Img, staticFile, useCurrentFrame } from "remotion";
import { breathe, floatY, Pose } from "../lib/anim";

// Source cut-outs (pixel sizes) — both cropped from the same sheet, so they share scale.
const FRONT = { w: 453, h: 454 };
const SIDE = { w: 206, h: 493 };

export type CharacterProps = {
  x: number; // centre x
  footY: number; // floor line y
  width: number; // rendered width of the FRONT pose
  pose?: Pose; // hop / squash
  rotate?: number; // deg, around feet
  tilt?: number; // deg, around body centre (lean / sleepy tilt)
  turn?: number; // 0 = front, 1 = side (flip animation in between)
  sideFacing?: 1 | -1; // side image faces left by default; -1 mirrors to face right
  offsetX?: number;
  opacity?: number;
  float?: boolean;
  breathPeriod?: number;
  shadowOpacity?: number;
};

export const Character: React.FC<CharacterProps> = ({
  x,
  footY,
  width,
  pose = { y: 0, sx: 1, sy: 1 },
  rotate = 0,
  tilt = 0,
  turn = 0,
  sideFacing = 1,
  offsetX = 0,
  opacity = 1,
  float = true,
  breathPeriod = 1.8,
  shadowOpacity = 0.28,
}) => {
  const frame = useCurrentFrame();
  const k = width / FRONT.w;
  const showSide = turn >= 0.5;
  const img = showSide ? SIDE : FRONT;
  const w = img.w * k;
  const h = img.h * k;
  // flip: squash X to 0 and back while swapping the image
  const flipScale = Math.max(0.02, Math.abs(Math.cos(turn * Math.PI)));
  const mirror = showSide ? sideFacing : 1;
  const b = breathe(frame, breathPeriod);
  const fy = float ? floatY(frame, 9) - 9 : 0;
  const lift = -pose.y - fy; // height above floor
  const shadowScale = Math.max(0.35, 1 - lift / 420);

  return (
    <>
      {/* soft contact shadow */}
      <div
        style={{
          position: "absolute",
          left: x + offsetX - width * 0.42,
          top: footY - 26,
          width: width * 0.84,
          height: 52,
          borderRadius: "50%",
          background: "radial-gradient(ellipse at center, rgba(40,50,110,0.55) 0%, rgba(40,50,110,0) 70%)",
          opacity: opacity * shadowOpacity * 2 * shadowScale,
          transform: `scale(${shadowScale})`,
          filter: "blur(6px)",
        }}
      />
      <div
        style={{
          position: "absolute",
          left: x + offsetX - w / 2,
          top: footY - h + pose.y + fy,
          width: w,
          height: h,
          opacity,
          transformOrigin: "50% 100%",
          transform: `rotate(${rotate}deg) scale(${pose.sx * flipScale * mirror}, ${pose.sy * b})`,
        }}
      >
        <div style={{ width: "100%", height: "100%", transform: `rotate(${tilt}deg)`, transformOrigin: "50% 70%" }}>
          <Img
            src={staticFile(showSide ? "character-side.png" : "character-front.png")}
            style={{ width: "100%", height: "100%", filter: "drop-shadow(0 18px 24px rgba(60,70,140,0.18))" }}
          />
        </div>
      </div>
    </>
  );
};
