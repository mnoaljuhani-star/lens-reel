import React from "react";
import { Composition } from "remotion";
import { IolReel } from "./IolReel";
import { TOTAL_FRAMES } from "./timeline";

export const Root: React.FC = () => (
  <Composition id="IolReel" component={IolReel} durationInFrames={TOTAL_FRAMES} fps={30} width={1080} height={1920} />
);
