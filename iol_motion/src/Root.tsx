import React from "react";
import { Composition } from "remotion";
import { IolMotion, TOTAL } from "./IolMotion";

export const Root: React.FC = () => (
  <>
    <Composition id="IolMotion" component={IolMotion} durationInFrames={TOTAL} fps={30} width={1080} height={1920} />
    <Composition id="IolMotionCharacters" component={IolMotion} defaultProps={{ variant: "characters" as const }} durationInFrames={TOTAL} fps={30} width={1080} height={1920} />
  </>
);
