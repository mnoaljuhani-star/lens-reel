import React from "react";
import { Audio, Sequence, staticFile } from "remotion";

export type SfxName = "pop" | "whoosh" | "ding" | "drip" | "tap" | "thud" | "water" | "pour" | "flip" | "reject";

// all effects are kept light so the voice stays the loudest thing in the mix
const SFX_GAIN = 0.35;

export const Sfx: React.FC<{ at: number; name: SfxName; volume?: number }> = ({ at, name, volume = 0.8 }) => (
  <Sequence from={Math.max(0, Math.round(at))} durationInFrames={90} layout="none">
    <Audio src={staticFile(`sfx/${name}.wav`)} volume={volume * SFX_GAIN} />
  </Sequence>
);
