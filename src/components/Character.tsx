import React from "react";
import { Img, staticFile, useCurrentFrame } from "remotion";
import { breathe, Pose } from "../lib/anim";
import { Look } from "../looks";

// Source cut-outs (pixel sizes) — both cropped from the same sheet, so they share scale.
const FRONT = { w: 453, h: 454, file: "character-front.png" };
const SIDE = { w: 206, h: 493, file: "character-side.png" };

export type CharacterProps = {
  look: Look;
  pose?: Pose; // small hops / squash
  rotate?: number; // deg, around the feet
  tilt?: number; // deg, around the body
  turn?: number; // 0 = front, 1 = side (quick flip in between)
  sideFacing?: 1 | -1; // side image faces left; -1 mirrors it to face right
  dx?: number; // x offset from the look's anchor
  opacity?: number;
  breathPeriod?: number;
};

export const Character: React.FC<CharacterProps> = ({
  look,
  pose = { y: 0, sx: 1, sy: 1 },
  rotate = 0,
  tilt = 0,
  turn = 0,
  sideFacing = 1,
  dx = 0,
  opacity = 1,
  breathPeriod = 2.4,
}) => {
  const frame = useCurrentFrame();
  const k = look.width / FRONT.w;
  const img = turn >= 0.5 ? SIDE : FRONT;
  const w = img.w * k;
  const h = img.h * k;
  const flipScale = Math.max(0.02, Math.abs(Math.cos(turn * Math.PI)));
  const mirror = turn >= 0.5 ? sideFacing : 1;
  const b = breathe(frame, breathPeriod);
  const lift = Math.max(0, -pose.y);
  const x = look.x + dx;
  const src = staticFile(img.file);
  const cssDeg = 90 - look.lightFrom; // gradient pointing toward the light
  const mask: React.CSSProperties = {
    position: "absolute",
    inset: 0,
    WebkitMaskImage: `url(${src})`,
    WebkitMaskSize: "100% 100%",
    maskImage: `url(${src})`,
    maskSize: "100% 100%",
  };
  const shadowFade = Math.max(0, 1 - lift / 160);

  return (
    <>
      {/* long cast shadow (stays on the surface, fades when the character lifts off) */}
      <div
        style={{
          position: "absolute",
          left: x - w / 2,
          top: look.footY - h,
          width: w,
          height: h,
          transformOrigin: "50% 100%",
          // len > 0: cast back along the surface (away from the camera); len < 0: toward the camera
          transform: `skewX(${look.shadow.skew}deg) scale(${flipScale * mirror * pose.sx}, ${look.shadow.len})`,
          opacity: look.shadow.opacity * shadowFade * opacity,
          filter: `brightness(0) blur(${look.shadow.blur}px)`,
          mixBlendMode: "multiply",
          // fade the shadow out with distance from the feet
          WebkitMaskImage: "linear-gradient(to top, #000 0%, rgba(0,0,0,0.55) 45%, rgba(0,0,0,0) 100%)",
          maskImage: "linear-gradient(to top, #000 0%, rgba(0,0,0,0.55) 45%, rgba(0,0,0,0) 100%)",
        }}
      >
        <Img src={src} style={{ width: "100%", height: "100%" }} />
      </div>
      {/* contact shadow (ambient occlusion under the feet) */}
      <div
        style={{
          position: "absolute",
          left: x - look.width * 0.3,
          top: look.footY - 12,
          width: look.width * 0.6,
          height: 24,
          borderRadius: "50%",
          background: "radial-gradient(ellipse at center, rgba(10,10,20,0.7) 0%, rgba(10,10,20,0.25) 45%, rgba(10,10,20,0) 72%)",
          opacity: opacity * Math.max(0.15, 1 - lift / 90),
          transform: `scaleX(${Math.max(0.6, 1 - lift / 300)})`,
          filter: "blur(3px)",
          mixBlendMode: "multiply",
        }}
      />
      <div
        style={{
          position: "absolute",
          left: x - w / 2,
          top: look.footY - h + pose.y,
          width: w,
          height: h,
          opacity,
          transformOrigin: "50% 100%",
          transform: `rotate(${rotate}deg) scale(${pose.sx * flipScale * mirror}, ${pose.sy * b})`,
        }}
      >
        <div style={{ position: "absolute", inset: 0, transform: `rotate(${tilt}deg)`, transformOrigin: "50% 80%" }}>
          <Img src={src} style={{ width: "100%", height: "100%", filter: look.grade }} />
          {/* colour wash so the character takes on the room's light */}
          <div style={{ ...mask, background: look.tint, opacity: look.tintOpacity, mixBlendMode: "soft-light" }} />
          {/* rim light from the light source side */}
          <div
            style={{
              ...mask,
              background: `linear-gradient(${cssDeg * mirror}deg, rgba(0,0,0,0) 55%, ${look.rim} 100%)`,
              opacity: look.rimOpacity,
              mixBlendMode: "screen",
            }}
          />
        </div>
      </div>
    </>
  );
};

export const characterHeight = (look: Look) => (454 * look.width) / 453;
