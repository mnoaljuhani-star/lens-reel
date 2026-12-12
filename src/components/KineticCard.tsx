import React from "react";
import { interpolate, useCurrentFrame } from "remotion";
import { sp } from "../lib/anim";
import { FONT } from "../fonts";

type Props = {
  text: string;
  start: number;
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
};

/** White rounded card; words pop in one by one (RTL) with spring + slight rotation. */
export const KineticCard: React.FC<Props> = ({
  text,
  start,
  top,
  badge,
  fontSize = 66,
  maxWidth = 940,
  exitAt,
  wordGap = 4,
  color = "#1d2a5c",
  accent = "#2f7bff",
  highlight = [],
  small,
}) => {
  const frame = useCurrentFrame();
  if (frame < start - 1) return null;
  const words = text.split(" ");
  const card = sp(frame, start, { damping: 13, stiffness: 160 });
  const exit = exitAt !== undefined ? sp(frame, exitAt, { damping: 20, stiffness: 200 }) : 0;
  if (exit > 0.995) return null;
  const cardScale = interpolate(card, [0, 1], [0.7, 1]) * (1 - exit * 0.35);
  const cardOpacity = Math.min(1, card * 1.6) * (1 - exit);
  const badgeS = sp(frame, start + 2, { damping: 9, stiffness: 180 });

  return (
    <div
      style={{
        position: "absolute",
        top,
        left: 0,
        right: 0,
        display: "flex",
        justifyContent: "center",
        opacity: cardOpacity,
        transform: `translateY(${(1 - card) * 60 - exit * 40}px) scale(${cardScale}) rotate(${(1 - card) * -4}deg)`,
        transformOrigin: "50% 50%",
      }}
    >
      <div
        dir="rtl"
        style={{
          position: "relative",
          maxWidth,
          background: "linear-gradient(180deg, #ffffff 0%, #f5f8ff 100%)",
          borderRadius: small ? 34 : 48,
          padding: small ? "20px 38px 16px" : badge ? "34px 50px 30px 50px" : "32px 50px 28px",
          boxShadow:
            "0 24px 60px rgba(40,60,140,0.22), 0 6px 16px rgba(40,60,140,0.12), inset 0 -4px 0 rgba(47,123,255,0.08)",
          display: "flex",
          alignItems: "center",
          gap: 26,
        }}
      >
        {badge ? (
          <div
            style={{
              flex: "0 0 auto",
              width: fontSize * 1.55,
              height: fontSize * 1.55,
              borderRadius: "50%",
              background: "radial-gradient(circle at 35% 30%, #6fb2ff 0%, #2f7bff 45%, #1b52d6 100%)",
              boxShadow: "0 10px 22px rgba(30,90,230,0.45), inset 0 3px 6px rgba(255,255,255,0.55)",
              color: "#fff",
              fontFamily: FONT,
              fontWeight: 800,
              fontSize: fontSize * 1.05,
              lineHeight: 1,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              paddingTop: fontSize * 0.12,
              transform: `scale(${badgeS}) rotate(${(1 - badgeS) * 90}deg)`,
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
            const s = sp(frame, start + 4 + i * wordGap, { damping: 10, stiffness: 170 });
            const rot = (i % 2 === 0 ? -1 : 1) * (1 - s) * 14;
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
                  transform: `translateY(${(1 - s) * 34}px) scale(${0.4 + 0.6 * s}) rotate(${rot}deg)`,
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

/** Frame at which the last word of a card has popped (for SFX / timing). */
export const wordFrames = (text: string, start: number, wordGap = 4) =>
  text.split(" ").map((_, i) => start + 4 + i * wordGap);
