import React from "react";
import { Img, interpolate, staticFile, useCurrentFrame } from "remotion";

/** Doctor's logo, fixed in the top-right corner for the whole reel. White mark with a soft
 *  shadow so it reads on light bathrooms and the dark bedroom alike. */
export const Logo: React.FC<{ fadeIn?: boolean }> = ({ fadeIn = true }) => {
  const f = useCurrentFrame();
  const o = fadeIn ? interpolate(f, [4, 18], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 1;
  return (
    <Img
      src={staticFile("logo.png")}
      style={{
        position: "absolute",
        right: 44,
        top: 120,
        width: 190,
        opacity: o * 0.95,
        filter: "drop-shadow(0 2px 6px rgba(0,0,0,0.45)) drop-shadow(0 0 14px rgba(0,0,0,0.25))",
      }}
    />
  );
};
