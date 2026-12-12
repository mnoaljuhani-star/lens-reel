import React from "react";
import { Composition, Still } from "remotion";
import { Cover } from "./Cover";
import { LensReel } from "./LensReel";
import { TOTAL_FRAMES } from "./timeline";

export const Root: React.FC = () => (
  <>
    <Composition id="LensReel" component={LensReel} durationInFrames={TOTAL_FRAMES} fps={30} width={1080} height={1920} />
    <Still id="Cover" component={Cover} width={1080} height={1920} />
  </>
);
