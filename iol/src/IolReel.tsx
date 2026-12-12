import React from "react";
import { AbsoluteFill, Audio, getStaticFiles, interpolate, Sequence, staticFile } from "remotion";
import "./fonts";
import { Logo } from "./components/Logo";
import { Sfx } from "./components/Sfx";
import { TransitionWrap } from "./components/Stage";
import { CharScene } from "./scenes/CharScene";
import { INTRO, IntroScene, OUTRO, OutroScene } from "./scenes/GroupScene";
import { CHAR_SCENES } from "./script";
import { cardTimes, FPS, SCENES, speechEnd, speechStart, TOTAL_FRAMES, TRANS } from "./timeline";

const MUSIC_FULL = 0.1; // very soft bed between lines
const MUSIC_DUCKED = 0.05; // barely there under the voices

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
  const fade = interpolate(f, [0, 12, TOTAL_FRAMES - 30, TOTAL_FRAMES], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return v * fade;
};

const LAST = SCENES.length - 1;
// the CTA button pops when "احفظ" is spoken (or right after speech when there is no voice)
const ctaAt = () => {
  const t = cardTimes(LAST, "احفظ الفيديو وشاركه")[0];
  return Math.min(t, Math.max(speechEnd(LAST) - 20, 0));
};

/** Global frames at which each card starts (for the soft pop SFX). */
const cardStarts = (i: number): number[] => {
  if (i === 0) return [INTRO.title, INTRO.sub].map((t) => cardTimes(0, t)[0]);
  if (i === LAST) return [OUTRO.title, OUTRO.sub].map((t) => cardTimes(LAST, t)[0]);
  const c = CHAR_SCENES[i - 1];
  return [c.title, c.line, c.small].filter(Boolean).map((t) => cardTimes(i, t as string)[0]);
};

export const IolReel: React.FC = () => {
  const files = getStaticFiles().map((f) => f.name);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      {SCENES.map((s, i) => {
        const next = SCENES[i + 1];
        const dur = s.len + (next ? TRANS : 0);
        const body =
          i === 0 ? <IntroScene i={i} dur={dur} /> : i === LAST ? <OutroScene i={i} dur={dur} ctaAt={ctaAt()} /> : <CharScene i={i} dur={dur} />;
        return (
          <Sequence key={i} from={s.from} durationInFrames={dur} name={`Scene ${i + 1}`}>
            <TransitionWrap id={`s${i}`} enter={s.enter} exit={next?.enter} dur={dur}>
              {body}
            </TransitionWrap>
            {s.voice.file && files.includes(s.voice.file) ? <Audio src={staticFile(s.voice.file)} /> : null}
          </Sequence>
        );
      })}
      {SCENES.slice(1).map((s, i) => (
        <Sfx key={`w${i}`} at={s.from - 4} name="whoosh" volume={0.45} />
      ))}
      {SCENES.flatMap((s, i) => cardStarts(i).map((t, j) => <Sfx key={`p${i}-${j}`} at={s.from + t + 2} name="pop" volume={0.35} />))}
      <Sfx at={SCENES[6].from + speechStart(6)} name="shimmer" volume={0.5} />
      <Sfx at={SCENES[LAST].from + ctaAt() + 2} name="ding" volume={0.55} />
      <Logo />
      {files.includes("music.mp3") ? <Audio src={staticFile("music.mp3")} volume={musicVolume} /> : null}
    </AbsoluteFill>
  );
};
