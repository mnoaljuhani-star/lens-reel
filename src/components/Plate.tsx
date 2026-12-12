import React from "react";
import { AbsoluteFill, getStaticFiles, Img, random, staticFile, useCurrentFrame } from "remotion";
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

export const Plate: React.FC<{ look: Look }> = ({ look }) => {
  const has = getStaticFiles().some((s) => s.name === look.bg);
  return (
    <AbsoluteFill style={{ transform: "scale(1.04)", transformOrigin: "50% 50%" }}>
      {has ? (
        <Img
          src={staticFile(look.bg)}
          style={{ width: "100%", height: "100%", objectFit: "cover", filter: `blur(${look.bgBlur}px)` }}
        />
      ) : (
        <AbsoluteFill style={{ background: `linear-gradient(180deg, ${look.fallback[0]}, ${look.fallback[1]})` }} />
      )}
    </AbsoluteFill>
  );
};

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
