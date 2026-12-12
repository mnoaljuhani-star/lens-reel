import React from "react";
import { interpolate, useCurrentFrame } from "remotion";
import { sp } from "../lib/anim";
import { FONT } from "../fonts";

type Props = {
  text: string;
  start?: number;
  /** per-word pop frames (synced to the voice); overrides start/wordGap */
  times?: number[];
  top: number;
  badge?: string; // Arabic-Indic numeral, e.g. "١"
  fontSize?: number;
  maxWidth?: number;
  exitAt?: number;
  wordGap?: number; // frames between words
  color?: string;
  accent?: string; // highlighted word colour
  highlight?: string[];
  small?: boolean;
  /** show the whole card at once, already settled (no word-by-word build) */
  instant?: boolean;
};

/** White rounded card; words pop in one by one (RTL) with spring + slight rotation. */
export const KineticCard: React.FC<Props> = ({
  text,
  start: startProp = 0,
  times,
  top,
  badge,
  fontSize = 66,
  maxWidth = 860,
  exitAt,
  wordGap = 4,
  color = "#1d2a5c",
  accent = "#2f7bff",
  highlight = [],
  small,
  instant,
}) => {
  const frame = useCurrentFrame();
  const words = text.split(" ");
  const wordAt = (i: number) => (times ? times[i] : startProp + 4 + i * wordGap);
  const start = times ? times[0] - 4 : startProp;
  if (!instant && frame < start - 1) return null;
  const card = instant ? 1 : sp(frame, start, { damping: 18, stiffness: 140 });
  const exit = exitAt !== undefined ? sp(frame, exitAt, { damping: 20, stiffness: 200 }) : 0;
  if (exit > 0.995) return null;
  const cardScale = interpolate(card, [0, 1], [0.9, 1]) * (1 - exit * 0.1);
  const cardOpacity = Math.min(1, card * 1.6) * (1 - exit);
  const badgeS = instant ? 1 : sp(frame, start + 2, { damping: 14, stiffness: 160 });

  return (
    <div
      style={{
        position: "absolute",
        top,
        left: 0,
        right: 0,
        display: "flex",
        justifyContent: "center",
        transform: `translateY(${(1 - card) * 40 - exit * 20}px) scale(${cardScale})`,
        transformOrigin: "50% 50%",
      }}
    >
      <div
        dir="rtl"
        style={{
          position: "relative",
          opacity: cardOpacity, // opacity lives here (not on an ancestor) so backdrop-filter sees the photo
          maxWidth,
          background: "rgba(255,255,255,0.8)",
          backdropFilter: "blur(24px) saturate(1.4)",
          WebkitBackdropFilter: "blur(24px) saturate(1.4)",
          border: "1.5px solid rgba(255,255,255,0.85)",
          borderRadius: fontSize * 0.62,
          padding: `${fontSize * 0.42}px ${fontSize * 0.7}px ${fontSize * 0.32}px`,
          boxShadow:
            "0 20px 50px rgba(0,0,0,0.16), 0 4px 12px rgba(0,0,0,0.08)",
          display: "flex",
          alignItems: "center",
          gap: fontSize * 0.4,
        }}
      >
        {badge ? (
          <div
            style={{
              flex: "0 0 auto",
              width: fontSize * 1.55,
              height: fontSize * 1.55,
              borderRadius: "50%",
              background: "linear-gradient(180deg, #3d86ff 0%, #2363e0 100%)",
              boxShadow: "0 8px 18px rgba(30,90,230,0.3)",
              color: "#fff",
              fontFamily: FONT,
              fontWeight: 800,
              fontSize: fontSize * 1.05,
              lineHeight: 1,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              paddingTop: fontSize * 0.12,
              transform: `scale(${badgeS})`,
            }}
          >
            {badge}
          </div>
        ) : null}
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            justifyContent: badge ? "flex-start" : "center",
            columnGap: fontSize * 0.28,
            rowGap: fontSize * 0.08,
          }}
        >
          {words.map((w, i) => {
            const s = instant ? 1 : sp(frame, wordAt(i), { damping: 15, stiffness: 170 });
            const rot = (i % 2 === 0 ? -1 : 1) * (1 - s) * 5;
            const isHi = highlight.includes(w);
            return (
              <span
                key={i}
                style={{
                  display: "inline-block",
                  fontFamily: FONT,
                  fontWeight: 800,
                  fontSize,
                  lineHeight: 1.35,
                  color: isHi ? accent : color,
                  opacity: Math.min(1, s * 2),
                  transform: `translateY(${(1 - s) * 24}px) scale(${0.75 + 0.25 * s}) rotate(${rot}deg)`,
                }}
              >
                {w}
              </span>
            );
          })}
        </div>
      </div>
    </div>
  );
};

