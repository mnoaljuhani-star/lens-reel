import React from "react";
import { Composition } from "remotion";
import { LensReel } from "./LensReel";
import { TOTAL_FRAMES } from "./timeline";

export const Root: React.FC = () => (
  <Composition
    id="LensReel"
    component={LensReel}
    durationInFrames={TOTAL_FRAMES}
    fps={30}
    width={1080}
    height={1920}
  />
);
