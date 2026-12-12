import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { FamilyStage, TextShade } from "../components/Backdrop";
import { CtaButton } from "../components/CtaButton";
import { KineticCard } from "../components/KineticCard";
import { UILayer } from "../components/Stage";
import { amplitude, cardTimes } from "../timeline";

/** Same family framing for intro and outro. */
const Family: React.FC<{ i: number; dur: number }> = ({ i, dur }) => {
  const f = useCurrentFrame();
  return <FamilyStage dur={dur} amp={amplitude(i, f)} />;
};

export const INTRO = { title: "عائلة عدسات العين الصناعية", sub: "تعرّف عليها في دقيقة" };
export const OUTRO = { title: "الاختيار يعتمد على فحص عينك واحتياجك", sub: "استشر طبيبك", cta: "احفظ الفيديو وشاركه" };

/** Scene 1: host intro, framed like the outro: the whole family in view with a slow push-in. */
export const IntroScene: React.FC<{ i: number; dur: number }> = ({ i, dur }) => (
  <AbsoluteFill>
    <Family i={i} dur={dur} />
    <TextShade top={720} />
    <UILayer dur={dur}>
      <KineticCard text={INTRO.title} instant top={290} fontSize={58} maxWidth={960} accent="#2f7bff" highlight={["الصناعية"]} />
      <KineticCard text={INTRO.sub} times={cardTimes(i, INTRO.sub)} top={420} fontSize={44} maxWidth={920} highlight={["دقيقة"]} />
    </UILayer>
  </AbsoluteFill>
);


/** Scene 8: host outro with the whole family in view (slow push-in) + save & share button. */
export const OutroScene: React.FC<{ i: number; dur: number; ctaAt: number }> = ({ i, dur, ctaAt }) => (
  <AbsoluteFill>
    <Family i={i} dur={dur} />
    <TextShade top={720} />
    <UILayer dur={dur}>
      <KineticCard text={OUTRO.title} times={cardTimes(i, OUTRO.title)} top={262} fontSize={54} maxWidth={980} highlight={["فحص", "عينك"]} />
      <KineticCard text={OUTRO.sub} times={cardTimes(i, OUTRO.sub)} top={470} fontSize={48} maxWidth={920} highlight={["طبيبك"]} />
      <CtaButton text={OUTRO.cta} top={600} at={ctaAt} />
    </UILayer>
  </AbsoluteFill>
);
