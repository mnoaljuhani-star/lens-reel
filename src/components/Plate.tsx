import React from "react";
import { AbsoluteFill, getStaticFiles, Img, OffthreadVideo, random, staticFile, useCurrentFrame } from "remotion";
import { push } from "../lib/anim";
import { Look } from "../looks";

/** Realistic camera: slow push-in + low-frequency handheld drift. Plate and character share it,
 *  so the character stays locked to the surface it stands on. */
export const Camera: React.FC<{ dur: number; jolt?: number; joltAt?: number; pullBack?: boolean; children: React.ReactNode }> = ({
  dur,
  jolt = 0,
  joltAt = 0,
  pullBack = false,
  children,
}) => {
  const f = useCurrentFrame();
  // slow push-in, or a gentle pull-back (start close, ease out to 1)
  const s = pullBack ? 1.07 - (push(f, dur, 0.07) - 1) : push(f, dur, 0.05);
  let tx = 3.2 * Math.sin(f / 23) + 1.8 * Math.sin(f / 9.7 + 1.3);
  let ty = 2.6 * Math.sin(f / 27 + 0.7) + 1.5 * Math.sin(f / 12.1 + 2.1);
  let rot = 0.16 * Math.sin(f / 31 + 0.4);
  if (jolt > 0 && f >= joltAt) {
    const k = Math.exp(-(f - joltAt) / 5) * jolt;
    tx += (random(`jx${f}`) - 0.5) * 2 * k;
    ty += (random(`jy${f}`) - 0.5) * 2 * k;
    rot += (random(`jr${f}`) - 0.5) * 0.06 * k;
  }
  return (
    <AbsoluteFill
      style={{
        transformOrigin: "50% 62%",
        transform: `translate(${tx}px, ${ty}px) rotate(${rot}deg) scale(${s})`,
      }}
    >
      {children}
    </AbsoluteFill>
  );
};

const has = (name: string) => getStaticFiles().some((s) => s.name === name);

/** Full-scene clip (e.g. generated with Gemini/Veo, character already in it): clips/0N.mp4 */
export const clipFor = (look: Look) => {
  const name = look.bg.replace(/^bg\//, "clips/").replace(/\.\w+$/, ".mp4");
  // lip-synced version (scripts/lipsync.py) when present
  const talk = name.replace(/^clips\//, "clips/talk/");
  if (has(talk)) return talk;
  return has(name) ? name : null;
};

/** Background plate: a moving plate bg/0N.mp4 if present, else the still bg/0N.jpg, else a gradient. */
export const Plate: React.FC<{ look: Look }> = ({ look }) => {
  const video = look.bg.replace(/\.\w+$/, ".mp4");
  const blur = `blur(${look.bgBlur}px)`;
  const fill: React.CSSProperties = { width: "100%", height: "100%", objectFit: "cover", filter: blur };
  return (
    <AbsoluteFill style={{ transform: "scale(1.04)", transformOrigin: "50% 50%" }}>
      {has(video) ? (
        <OffthreadVideo src={staticFile(video)} muted style={fill} />
      ) : has(look.bg) ? (
        <Img src={staticFile(look.bg)} style={fill} />
      ) : (
        <AbsoluteFill style={{ background: `linear-gradient(180deg, ${look.fallback[0]}, ${look.fallback[1]})` }} />
      )}
    </AbsoluteFill>
  );
};

/** Full-scene clips are 3:4 (1080x1440). They sit below the text area; above them, a blurred
 *  extension of the same shot. A soft gradient at the bottom sits under Instagram's caption UI. */
export const CLIP_TOP = 400;
// where the character usually is in a clip (output pixels) — for icons placed next to it
export const CLIP_ANCHOR = { x: 540, headY: 840, footY: 1580, width: 440 };

export const ClipPlate: React.FC<{ src: string }> = ({ src }) => (
  <AbsoluteFill>
    <AbsoluteFill style={{ transform: "scale(1.25)", transformOrigin: "50% 0%" }}>
      <OffthreadVideo
        src={staticFile(src)}
        muted
        style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "50% 0%", filter: "blur(28px) brightness(0.97) saturate(1.05)" }}
      />
    </AbsoluteFill>
    <div
      style={{
        position: "absolute",
        left: 0,
        top: CLIP_TOP,
        width: 1080,
        height: 1440,
        WebkitMaskImage: "linear-gradient(to bottom, transparent 0px, #000 160px, #000 1340px, transparent 1440px)",
        maskImage: "linear-gradient(to bottom, transparent 0px, #000 160px, #000 1340px, transparent 1440px)",
      }}
    >
      <OffthreadVideo src={staticFile(src)} muted style={{ width: "100%", height: "100%" }} />
    </div>
    <AbsoluteFill style={{ background: "linear-gradient(to bottom, rgba(0,0,0,0) 80%, rgba(0,0,0,0.28) 100%)" }} />
  </AbsoluteFill>
);

/** Subtle animated film grain + vignette to glue the composite together. */
export const Grain: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, opacity: 0.07, mixBlendMode: "overlay" }}>
        <filter id="grain">
          <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves={2} seed={f % 30} />
          <feColorMatrix type="saturate" values="0" />
        </filter>
        <rect width="100%" height="100%" filter="url(#grain)" />
      </svg>
      <AbsoluteFill
        style={{ background: "radial-gradient(ellipse 80% 70% at 50% 55%, rgba(0,0,0,0) 60%, rgba(0,0,0,0.22) 100%)" }}
      />
    </AbsoluteFill>
  );
};
