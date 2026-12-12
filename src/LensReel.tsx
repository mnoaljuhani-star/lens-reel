import React from "react";
import { AbsoluteFill, Audio, getStaticFiles, interpolate, Sequence, staticFile } from "remotion";
import "./fonts";
import { Logo } from "./components/Logo";
import { Sfx } from "./components/Sfx";
import { TransitionWrap } from "./components/Stage";
import { Scene1 } from "./scenes/Scene1";
import { Scene2 } from "./scenes/Scene2";
import { Scene3 } from "./scenes/Scene3";
import { Scene4 } from "./scenes/Scene4";
import { Scene5 } from "./scenes/Scene5";
import { Scene6 } from "./scenes/Scene6";
import { Scene7 } from "./scenes/Scene7";
import { FPS, SCENES, TOTAL_FRAMES, TRANS, VOICE_RATE } from "./timeline";

const COMPONENTS = [Scene1, Scene2, Scene3, Scene4, Scene5, Scene6, Scene7];
const MUSIC_FULL = 0.3; // calm bed between lines
const MUSIC_DUCKED = 0.13; // under the voice — the voice always stays on top

// global [start, end] frames where someone is speaking
const SPEECH = SCENES.filter((s) => s.voice.file).map((s) => [
  s.from + Math.round(s.voice.speech[0] * FPS),
  s.from + Math.round(s.voice.speech[1] * FPS),
]);

const musicVolume = (f: number) => {
  const RAMP = 8;
  let duck = 0;
  for (const [a, b] of SPEECH) {
    duck = Math.max(duck, interpolate(f, [a - RAMP, a, b, b + RAMP], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
  }
  const v = MUSIC_FULL + (MUSIC_DUCKED - MUSIC_FULL) * duck;
  const fade = interpolate(f, [0, 12, TOTAL_FRAMES - 24, TOTAL_FRAMES], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return v * fade;
};

export const LensReel: React.FC = () => {
  const files = getStaticFiles().map((f) => f.name);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      {SCENES.map((s, i) => {
        const next = SCENES[i + 1];
        const dur = s.len + (next ? TRANS : 0);
        const Comp = COMPONENTS[i];
        return (
          <Sequence key={i} from={s.from} durationInFrames={dur} name={`Scene ${i + 1}`}>
            <TransitionWrap id={`s${i}`} enter={s.enter} exit={next?.enter} dur={dur}>
              <Comp dur={dur} />
            </TransitionWrap>
            {s.voice.file && files.includes(s.voice.file) ? <Audio src={staticFile(s.voice.file)} playbackRate={VOICE_RATE} /> : null}
          </Sequence>
        );
      })}
      {SCENES.slice(1).map((s, i) => (
        <Sfx key={`t${i}`} at={s.from - 3} name="whoosh" volume={0.3} />
      ))}
      <Logo />
      {files.includes("music.mp3") ? <Audio src={staticFile("music.mp3")} volume={musicVolume} /> : null}
    </AbsoluteFill>
  );
};
