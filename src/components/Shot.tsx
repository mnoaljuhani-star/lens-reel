import React from "react";
import { AbsoluteFill } from "remotion";
import { Look } from "../looks";
import { Camera, ClipPlate, clipFor, Grain, Plate } from "./Plate";
import { UILayer } from "./Stage";

/** Full-scene clip, or photo plate + everything that lives in the photo (character, drops, dust) under one camera,
 *  then grain, then the UI on top. */
export const Shot: React.FC<{
  look: Look;
  dur: number;
  jolt?: number;
  joltAt?: number;
  pullBack?: boolean;
  world: React.ReactNode;
  ui: React.ReactNode;
  children?: React.ReactNode;
}> = ({ look, dur, jolt, joltAt, pullBack, world, ui, children }) => {
  const clip = clipFor(look);
  return (
  <AbsoluteFill style={{ background: "#000" }}>
    <Camera dur={dur} jolt={jolt} joltAt={joltAt} pullBack={pullBack}>
      {clip ? (
        // full-scene clip: the character is already in the footage, so nothing is composited
        <ClipPlate src={clip} />
      ) : (
        <>
          <Plate look={look} />
          {world}
        </>
      )}
    </Camera>
    <Grain />
    <UILayer dur={dur}>{ui}</UILayer>
    {children}
  </AbsoluteFill>
);
};
