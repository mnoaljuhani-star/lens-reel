import React from "react";
import { AbsoluteFill } from "remotion";
import { GroupPan, TextShade } from "../components/Backdrop";
import { CtaButton } from "../components/CtaButton";
import { KineticCard } from "../components/KineticCard";
import { UILayer } from "../components/Stage";
import { cardTimes } from "../timeline";

export const INTRO = { title: "عائلة عدسات العين الصناعية", sub: "تعرّف عليها في دقيقة" };
export const OUTRO = { title: "الاختيار يعتمد على فحص عينك واحتياجك", sub: "استشر طبيبك", cta: "احفظ الفيديو وشاركه" };

/** Scene 1: host intro over the group pan. */
export const IntroScene: React.FC<{ i: number; dur: number }> = ({ i, dur }) => (
  <AbsoluteFill>
    <GroupPan dur={dur} />
    <TextShade top={720} />
    <UILayer dur={dur}>
      <KineticCard text={INTRO.title} times={cardTimes(i, INTRO.title)} top={290} fontSize={68} maxWidth={900} accent="#2f7bff" highlight={["الصناعية"]} />
      <KineticCard text={INTRO.sub} times={cardTimes(i, INTRO.sub)} top={540} fontSize={48} maxWidth={860} highlight={["دقيقة"]} />
    </UILayer>
  </AbsoluteFill>
);

/** Scene 8: host outro over the group pan (back the other way) + save & share button. */
export const OutroScene: React.FC<{ i: number; dur: number; ctaAt: number }> = ({ i, dur, ctaAt }) => (
  <AbsoluteFill>
    <GroupPan dur={dur} reverse />
    <TextShade top={720} bottom={520} />
    <UILayer dur={dur}>
      <KineticCard text={OUTRO.title} times={cardTimes(i, OUTRO.title)} top={290} fontSize={60} maxWidth={900} highlight={["فحص", "عينك"]} />
      <KineticCard text={OUTRO.sub} times={cardTimes(i, OUTRO.sub)} top={540} fontSize={56} maxWidth={860} highlight={["طبيبك"]} />
      <CtaButton text={OUTRO.cta} top={1480} at={ctaAt} />
    </UILayer>
  </AbsoluteFill>
);
