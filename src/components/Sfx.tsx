import React from "react";
import { Audio, Sequence, staticFile } from "remotion";

export type SfxName = "pop" | "whoosh" | "boing" | "ding" | "slam" | "drip" | "sparkle";

export const Sfx: React.FC<{ at: number; name: SfxName; volume?: number }> = ({ at, name, volume = 0.8 }) => (
  <Sequence from={Math.max(0, Math.round(at))} durationInFrames={60} layout="none">
    <Audio src={staticFile(`sfx/${name}.wav`)} volume={volume} />
  </Sequence>
);
