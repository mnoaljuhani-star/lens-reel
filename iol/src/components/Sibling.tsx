import React from "react";
import { Img, staticFile } from "remotion";
import chars from "../chars.json";
import { K } from "../layout";
import { CharKey } from "../script";

const SIZE = chars as Record<string, { w: number; h: number }>;

/** A family member standing a step behind the speaker: the same original cutout, smaller,
 *  with its own contact shadow and a faint reflection on the glass shelf. (x, y) is the point
 *  between its feet. */
export const Sibling: React.FC<{
  k: CharKey;
  x: number;
  y: number;
  scale: number;
  rot?: number;
  dim?: number;
}> = ({ k, x, y, scale, rot = 0, dim = 0.93 }) => {
  const { w, h } = SIZE[k];
  const s = K * scale;
  const W = w * s;
  const H = h * s;
  const src = staticFile(`char_${k}.png`);
  return (
    <div style={{ position: "absolute", left: x - W / 2, top: y - H, width: W, height: H }}>
      {/* contact shadow */}
      <div
        style={{
          position: "absolute", left: W * 0.12, width: W * 0.76, top: H - 22 * scale * 2, height: 44 * scale * 2,
          background: "radial-gradient(ellipse at 50% 50%, rgba(20,40,70,0.38) 0%, rgba(20,40,70,0) 70%)",
        }}
      />
      {/* reflection */}
      <Img
        src={src}
        style={{
          position: "absolute", left: 0, top: H, width: W, height: H,
          transform: `scaleY(-1) rotate(${-rot}deg)`, transformOrigin: "50% 0%", opacity: 0.16,
          WebkitMaskImage: "linear-gradient(0deg, rgba(0,0,0,0) 70%, rgba(0,0,0,1) 100%)",
          maskImage: "linear-gradient(0deg, rgba(0,0,0,0) 70%, rgba(0,0,0,1) 100%)",
          filter: "blur(2px)",
        }}
      />
      <Img
        src={src}
        style={{
          position: "absolute", left: 0, top: 0, width: W, height: H,
          transform: `rotate(${rot}deg)`, transformOrigin: "50% 100%",
          filter: `brightness(${dim}) blur(0.8px) drop-shadow(0 8px 14px rgba(10,30,60,0.18))`,
        }}
      />
    </div>
  );
};
