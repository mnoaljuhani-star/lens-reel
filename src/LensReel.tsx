import React from "react";
import { AbsoluteFill, Audio, getStaticFiles, interpolate, Sequence, staticFile } from "remotion";
import "./fonts";
import { Sfx } from "./components/Sfx";
import { TransitionWrap } from "./components/Stage";
import { Scene1 } from "./scenes/Scene1";
import { Scene2 } from "./scenes/Scene2";
import { Scene3 } from "./scenes/Scene3";
import { Scene4 } from "./scenes/Scene4";
import { Scene5 } from "./scenes/Scene5";
import { Scene6 } from "./scenes/Scene6";
import { Scene7 } from "./scenes/Scene7";
import { SCENES, TOTAL_FRAMES, TRANS } from "./timeline";

const COMPONENTS = [Scene1, Scene2, Scene3, Scene4, Scene5, Scene6, Scene7];
const RIMS = ["#ffffff", "#bff5e6", "#bfe9ff", "#d9f7ee", "#8f7cff", "#ffd9bf", "#ffc6dc"];

export const LensReel: React.FC = () => {
  // Drop ./assets/music.mp3 in and it is mixed under the SFX automatically.
  const hasMusic = getStaticFiles().some((f) => f.name === "music.mp3");
  return (
    <AbsoluteFill style={{ background: "#dfe9ff" }}>
      {SCENES.map((s, i) => {
        const next = SCENES[i + 1];
        const dur = s.to - s.from + (next ? TRANS : 0);
        const Comp = COMPONENTS[i];
        return (
          <Sequence key={i} from={s.from} durationInFrames={dur} name={`Scene ${i + 1}`}>
            <TransitionWrap id={`s${i}`} enter={s.enter} exit={next?.enter} dur={dur} rim={RIMS[i]}>
              <Comp dur={dur} />
            </TransitionWrap>
          </Sequence>
        );
      })}
      {SCENES.slice(1).map((s, i) => (
        <Sfx key={`t${i}`} at={s.from - 2} name="whoosh" volume={0.55} />
      ))}
      {hasMusic ? (
        <Audio
          src={staticFile("music.mp3")}
          volume={(f) =>
            0.3 * interpolate(f, [0, 15, TOTAL_FRAMES - 30, TOTAL_FRAMES], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })
          }
        />
      ) : null}
    </AbsoluteFill>
  );
};
