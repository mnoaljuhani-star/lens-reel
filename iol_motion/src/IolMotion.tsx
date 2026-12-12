import React from "react";
import { AbsoluteFill, Audio, Easing, Img, interpolate, Sequence, spring, staticFile, useCurrentFrame } from "remotion";
import "./fonts";
import { FONT } from "./fonts";
import { CHAR_SCENES } from "./script";
import { amplitude, cardTimes, SCENES, speechStart, TOTAL_FRAMES } from "./timeline";

/* IOL types — motion graphic in the iStent poster identity: navy pills, soft blue gradient,
   white rounded cards, Tajawal. 1080x1920, 30fps, all content above y=1500.
   Voiced: 00 host intro, 01–06 each lens speaks, 07 host outro; every scene = its line + 0.4 s,
   words pop with the speech and the speaker reacts to its own voice. */

export const FPS = 30;
const NAVY = "#1c2e5e";
const SUB = "#3d5a8c";
const BORDER = "#cfdcef";
const GREEN = "#5aa37e";

const INTRO_END = SCENES[1].from;
const beatStart = (i: number) => SCENES[i + 1].from;
const beatLen = (i: number) => SCENES[i + 1].len;
const FINAL = SCENES[7].from;
export const TOTAL = TOTAL_FRAMES;
/** absolute frames at which the words of `text` are spoken in scene `sc` */
const sync = (sc: number, text: string) => cardTimes(sc, text).map((t) => SCENES[sc].from + t);
/** loudness 0–1 of scene `sc` at absolute frame f */
const ampAt = (sc: number, f: number) => amplitude(sc, f - SCENES[sc].from);

const cl = { extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const };
const sp = (f: number, at: number, cfg: { damping?: number; stiffness?: number; mass?: number } = {}) =>
  spring({ frame: f - at, fps: FPS, config: { damping: 14, stiffness: 150, mass: 0.8, ...cfg } });
const ease = (f: number, a: number, b: number, e = Easing.out(Easing.cubic)) => interpolate(f, [a, b], [0, 1], { ...cl, easing: e });
/** one type scale for the whole video */
const TYPE = { display: 220, h1: 52, body: 42, label: 34, pill: 36 };
const PILL_H = 72;
/** one size for every "family row" character (intro row and the turn row) */
const ROW_CHAR = 130;
const ROW_STEP = 130;

const AR = (n: number) => "٠١٢٣٤٥٦٧٨٩"[n];

type LensType = { name: string; benefit: string; char: string; Icon: React.FC<{ f: number; at: number }> };

const VariantCtx = React.createContext<"icons" | "characters">("icons");
/** characters stand free on the background (no card or circle around them) */
const useFree = () => React.useContext(VariantCtx) === "characters";
const NO_FRAME: React.CSSProperties = { background: "transparent", border: "none", boxShadow: "none" };

/* ================================================================== lens icons (viewBox 200x200) */
const LensBase: React.FC<{ tint?: string; glow?: number; children?: React.ReactNode }> = ({ tint, glow = 0, children }) => (
  <g>
    {/* haptics: the two C-shaped arms of an IOL */}
    <path d="M 148 62 C 182 30, 172 6, 128 8" fill="none" stroke={NAVY} strokeWidth={7} strokeLinecap="round" />
    <path d="M 52 138 C 18 170, 28 194, 72 192" fill="none" stroke={NAVY} strokeWidth={7} strokeLinecap="round" />
    {glow > 0 ? <circle cx={100} cy={100} r={66 + glow * 10} fill="none" stroke="rgba(77,140,230,0.35)" strokeWidth={10 * glow} /> : null}
    <circle cx={100} cy={100} r={62} fill={tint ?? "url(#lensFill)"} stroke={NAVY} strokeWidth={7} />
    <path d="M 66 80 A 40 40 0 0 1 92 56" fill="none" stroke="rgba(255,255,255,0.85)" strokeWidth={7} strokeLinecap="round" />
    {children}
  </g>
);

const Defs: React.FC = () => (
  <defs>
    <radialGradient id="lensFill" cx="0.4" cy="0.35" r="0.8">
      <stop offset="0" stopColor="#ffffff" />
      <stop offset="1" stopColor="#c8d6ec" />
    </radialGradient>
    <radialGradient id="yellowFill" cx="0.4" cy="0.35" r="0.8">
      <stop offset="0" stopColor="#fff6d6" />
      <stop offset="1" stopColor="#f0cf6a" />
    </radialGradient>
  </defs>
);

const Mono: React.FC<{ f: number; at: number }> = ({ f, at }) => {
  const p = ease(f, at + 8, at + 30);
  const dot = sp(f, at + 26, { damping: 8 });
  return (
    <LensBase>
      <circle cx={100} cy={100} r={48 - 40 * p} fill="none" stroke={SUB} strokeWidth={5} opacity={1 - p * 0.9} />
      <circle cx={100} cy={100} r={10 * dot} fill={NAVY} />
    </LensBase>
  );
};

const Multi: React.FC<{ f: number; at: number }> = ({ f, at }) => (
  <LensBase>
    {[16, 30, 44].map((r, i) => {
      const p = ease(f, at + 6 + i * 6, at + 20 + i * 6);
      const c = 2 * Math.PI * r;
      return <circle key={r} cx={100} cy={100} r={r} fill="none" stroke={SUB} strokeWidth={5} strokeDasharray={c} strokeDashoffset={c * (1 - p)} transform="rotate(-90 100 100)" />;
    })}
    <circle cx={100} cy={100} r={5} fill={NAVY} opacity={ease(f, at + 4, at + 10)} />
  </LensBase>
);

const Edof: React.FC<{ f: number; at: number }> = ({ f, at }) => {
  const p = ease(f, at + 6, at + 36, Easing.inOut(Easing.cubic));
  const d = "M 100 100 C 116 80, 142 80, 142 100 C 142 120, 116 120, 100 100 C 84 80, 58 80, 58 100 C 58 120, 84 120, 100 100";
  return (
    <LensBase>
      <path d={d} fill="none" stroke={SUB} strokeWidth={8} strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - p} />
    </LensBase>
  );
};

const Toric: React.FC<{ f: number; at: number }> = ({ f, at }) => {
  const lockAt = at + 28;
  const a = f < lockAt ? interpolate(f, [at + 4, lockAt], [-40, 8], { ...cl, easing: Easing.inOut(Easing.sin) }) : 8 * (1 - sp(f, lockAt, { damping: 8, stiffness: 200 }));
  const flash = interpolate(f, [lockAt, lockAt + 4, lockAt + 18], [0, 1, 0], cl);
  return (
    <LensBase glow={flash}>
      <g transform={`rotate(${a} 100 100)`}>
        {[0, 90, 180, 270].map((d) => {
          const r = (d * Math.PI) / 180;
          return (
            <line key={d} x1={100 + 40 * Math.cos(r)} y1={100 + 40 * Math.sin(r)} x2={100 + 58 * Math.cos(r)} y2={100 + 58 * Math.sin(r)} stroke="#2f7bff" strokeWidth={8} strokeLinecap="round" />
          );
        })}
      </g>
    </LensBase>
  );
};

const BlueFilter: React.FC<{ f: number; at: number }> = ({ f, at }) => {
  const tint = ease(f, at + 4, at + 16);
  return (
    <g>
      {[0, 1, 2].map((i) => {
        const t0 = at + 8 + i * 7;
        const p = ease(f, t0, t0 + 12, Easing.in(Easing.quad));
        const stop = interpolate(f, [t0 + 12, t0 + 20], [1, 0], cl);
        const y = 52 + i * 26;
        if (f < t0) return null;
        return <line key={i} x1={-20} y1={y - 30} x2={-20 + 70 * p} y2={y - 30 + 30 * p} stroke="#2f7bff" strokeWidth={7} strokeLinecap="round" opacity={stop} />;
      })}
      <LensBase tint={tint > 0.5 ? "url(#yellowFill)" : undefined} glow={0}>
        <circle cx={100} cy={100} r={62} fill="#f0cf6a" opacity={0.35 * tint} />
      </LensBase>
      {f > at + 34 ? <circle cx={36} cy={40} r={12 * (1 - ease(f, at + 34, at + 44))} fill="none" stroke="#2f7bff" strokeWidth={4} /> : null}
    </g>
  );
};

const Lal: React.FC<{ f: number; at: number }> = ({ f, at }) => {
  const t = (f - at) / FPS;
  const on = ease(f, at + 4, at + 14);
  return (
    <LensBase glow={on * (0.6 + 0.4 * Math.sin(t * 6) ** 2)}>
      {[0, 1, 2].map((i) => {
        const ph = (t * 1.1 + i / 3) % 1;
        const r = 70 + ph * 34;
        const s = 0.5;
        return (
          <path
            key={i}
            d={`M ${100 + r * Math.cos(-s)} ${100 + r * Math.sin(-s)} A ${r} ${r} 0 0 1 ${100 + r * Math.cos(s)} ${100 + r * Math.sin(s)}`}
            fill="none" stroke="#2f7bff" strokeWidth={6} strokeLinecap="round" opacity={on * Math.sin(ph * Math.PI)}
          />
        );
      })}
      {/* small adjustment sliders inside the lens */}
      {[0, 1].map((i) => {
        const x = interpolate(f, [at + 10 + i * 6, at + 30 + i * 6], [i ? 120 : 80, i ? 86 : 116], { ...cl, easing: Easing.inOut(Easing.cubic) });
        return (
          <g key={i}>
            <line x1={72} y1={88 + i * 24} x2={128} y2={88 + i * 24} stroke={SUB} strokeWidth={5} strokeLinecap="round" />
            <circle cx={x} cy={88 + i * 24} r={8} fill={NAVY} />
          </g>
        );
      })}
    </LensBase>
  );
};

const TYPES: LensType[] = [
  { name: "أحادية البؤرة", benefit: "رؤية واضحة لمسافة وحدة", char: "monofocal", Icon: Mono },
  { name: "متعددة البؤر", benefit: "للقريب والمتوسط والبعيد", char: "multifocal", Icon: Multi },
  { name: "ممتدة البؤرة", benefit: "مدى رؤية متصل وسلس", char: "edof", Icon: Edof },
  { name: "التوريك", benefit: "تصحّح الاستجماتيزم", char: "toric", Icon: Toric },
  { name: "فلتر الضوء الأزرق", benefit: "تخفف الوهج وتريح العين", char: "bluelight", Icon: BlueFilter },
  { name: "القابلة للتعديل", benefit: "يُضبط نظرها بعد العملية", char: "lal", Icon: Lal },
];

/** The original lens character (cutout), popping in with a gentle sway — never redrawn. */
const CharArt: React.FC<{ f: number; at: number; k: string; h: number; x: number; y: number; amp?: number }> = ({ f, at, k, h, x, y, amp = 0 }) => {
  const s = sp(f, at, { damping: 11, stiffness: 150 });
  const sway = Math.sin(((f - at) / FPS) * 2.2) * 1.8 * Math.min(1, Math.max(0, (f - at) / 20));
  return (
    <div style={{ position: "absolute", left: x - h / 2, top: y - h / 2, width: h, height: h, display: "flex", alignItems: "flex-end", justifyContent: "center" }}>
      <div style={{ position: "absolute", left: h * 0.08, top: h * 0.06, width: h * 0.84, height: h * 0.84, borderRadius: "50%", background: "radial-gradient(circle at 50% 50%, rgba(255,255,255,0.7), rgba(255,255,255,0.25) 50%, rgba(255,255,255,0) 70%)", transform: `scale(${f < at ? 0 : s})` }} />
      <div style={{ position: "absolute", bottom: -h * 0.02, left: h * 0.22, width: h * 0.56, height: h * 0.07, borderRadius: "50%", background: "radial-gradient(ellipse, rgba(28,46,94,0.22), rgba(28,46,94,0) 70%)", opacity: s }} />
      <Img
        src={staticFile(`chars/${k}.png`)}
        style={{ height: h, width: h, objectFit: "contain", objectPosition: "50% 100%", transform: `rotate(${sway + amp * 1.5 * Math.sin(f * 0.35)}deg) scale(${f < at ? 0 : (0.6 + 0.4 * s) * (1 + 0.035 * amp)})`, transformOrigin: "50% 100%", opacity: Math.min(1, s * 1.6),
          filter: amp > 0.02 ? `drop-shadow(0 0 ${(amp * 18).toFixed(1)}px rgba(80,140,230,${0.25 + 0.4 * amp}))` : undefined }}
      />
    </div>
  );
};

/** Flat icon or character, depending on the variant. */
const Art: React.FC<{ t: LensType; f: number; at: number; size: number; x: number; y: number; amp?: number }> = ({ t, f, at, size, x, y, amp = 0 }) => {
  const v = React.useContext(VariantCtx);
  if (v === "characters") return <CharArt f={f} at={at} k={t.char} h={size * 1.05} x={x} y={y} amp={amp} />;
  return (
    <IconSvg size={size} x={x} y={y} style={{ transform: `scale(${1 + 0.035 * amp})`, filter: amp > 0.02 ? `drop-shadow(0 0 ${(amp * 16).toFixed(1)}px rgba(80,140,230,0.5))` : undefined }}>
      <t.Icon f={f} at={at} />
    </IconSvg>
  );
};

const IconSvg: React.FC<{ size: number; children: React.ReactNode; x: number; y: number; style?: React.CSSProperties }> = ({ size, children, x, y, style }) => (
  <svg width={size} height={size} viewBox="-30 -10 260 220" style={{ position: "absolute", left: x - size / 2, top: y - size / 2, overflow: "visible", ...style }}>
    <Defs />
    {children}
  </svg>
);

/* ================================================================== shared pieces */
const Background: React.FC<{ f: number }> = ({ f }) => {
  const t = f / FPS;
  return (
    <AbsoluteFill style={{ background: "linear-gradient(180deg, #f5f8fd 0%, #e9f0f9 45%, #d4e2f3 100%)", overflow: "hidden" }}>
      <div style={{ position: "absolute", width: 760, height: 760, borderRadius: "50%", right: -330 + Math.sin(t * 0.35) * 22, top: -90 + Math.cos(t * 0.3) * 18, background: "radial-gradient(circle at 40% 40%, rgba(255,255,255,0.9), rgba(255,255,255,0.35) 60%, rgba(255,255,255,0) 72%)" }} />
      <div style={{ position: "absolute", width: 860, height: 860, borderRadius: "50%", left: -480 + Math.cos(t * 0.28) * 20, top: 1180 + Math.sin(t * 0.33) * 20, background: "radial-gradient(circle at 60% 40%, rgba(255,255,255,0.75), rgba(255,255,255,0.25) 60%, rgba(255,255,255,0) 72%)" }} />
    </AbsoluteFill>
  );
};

const Pill: React.FC<{ f: number; at: number; y: number; text: string; w: number; h: number; size: number; x?: number }> = ({ f, at, y, text, w, h, size, x = 540 }) => {
  if (f < at) return null;
  const s = sp(f, at, { damping: 11, stiffness: 170 });
  return (
    <div dir="rtl" style={{ position: "absolute", left: x - w / 2, top: y - h / 2, width: w, height: h, borderRadius: h / 2, background: NAVY, color: "#fff", fontFamily: FONT, fontWeight: 800, fontSize: size, display: "flex", alignItems: "center", justifyContent: "center", paddingTop: size * 0.12, transform: `scale(${s})`, boxShadow: "0 10px 24px rgba(28,46,94,0.22)", zIndex: 3 }}>
      {text}
    </div>
  );
};

const Words: React.FC<{ f: number; at: number; text: string; y: number; size: number; color: string; weight?: number; gap?: number; x?: number; w?: number; times?: number[]; fade?: number }> = ({ f, at, text, y, size, color, weight = 800, gap = 4, x = 540, w = 1000, times, fade = 1 }) => (
  <div dir="rtl" style={{ position: "absolute", left: x - w / 2, width: w, top: y - size * 0.7, display: "flex", flexWrap: "wrap", justifyContent: "center", columnGap: size * 0.26, opacity: fade }}>
    {text.split(" ").map((word, i) => {
      const t0 = times ? times[i] : at + i * gap;
      const s = sp(f, t0, { damping: 16, stiffness: 170 });
      return (
        <span key={i} style={{ fontFamily: FONT, fontWeight: weight, fontSize: size, color, lineHeight: 1.4, display: "inline-block", opacity: f < t0 ? 0 : Math.min(1, s * 1.6), transform: `translateY(${(1 - s) * 22}px)` }}>
          {word}
        </span>
      );
    })}
  </div>
);

const Sfx: React.FC<{ at: number; name: string; volume?: number }> = ({ at, name, volume = 0.3 }) => (
  <Sequence from={at} durationInFrames={60} layout="none">
    <Audio src={staticFile(`sfx/${name}.wav`)} volume={volume} />
  </Sequence>
);

/* ================================================================== scenes */
const INTRO_A = "عائلة عدسات العين الصناعية";
const INTRO_B = "تعرّف عليها في دقيقة";

const Intro: React.FC<{ f: number }> = ({ f }) => {
  const out = ease(f, INTRO_END - 12, INTRO_END, Easing.in(Easing.cubic));
  if (f > INTRO_END) return null;
  const letters = "IOL".split("");
  const amp = ampAt(0, f);
  const free = useFree();
  return (
    <AbsoluteFill style={{ opacity: 1 - out, transform: `scale(${1 - out * 0.08}) translateY(${-out * 40}px)` }}>
      <Pill f={f} at={6} y={540} text="الماء الأبيض" w={280} h={PILL_H} size={TYPE.pill} />
      <div style={{ position: "absolute", left: 0, right: 0, top: 600, display: "flex", justifyContent: "center", direction: "ltr" }}>
        {letters.map((c, i) => {
          const s = sp(f, 12 + i * 4, { damping: 12, stiffness: 160 });
          return (
            <span key={i} style={{ fontFamily: FONT, fontWeight: 800, fontSize: TYPE.display, lineHeight: 1.2, color: NAVY, display: "inline-block", opacity: Math.min(1, s * 1.8), transform: `translateY(${(1 - s) * 70}px) scale(${0.85 + 0.15 * s})` }}>
              {c}
            </span>
          );
        })}
      </div>
      <Words f={f} at={0} times={sync(0, INTRO_A)} text={INTRO_A} y={930} size={TYPE.h1} color={NAVY} />
      <Words f={f} at={0} times={sync(0, INTRO_B)} text={INTRO_B} y={1004} size={TYPE.body} color={SUB} weight={500} />
      {/* the family: six avatars that pop in and bounce along with the narration */}
      {TYPES.map((t, i) => {
        const at = 30 + i * 5;
        const s = sp(f, at, { damping: 10, stiffness: 180 });
        const x = 540 + (2.5 - i) * ROW_STEP;
        const bob = amp * 0.1 * Math.max(0, Math.sin(f * 0.42 - i * 0.9));
        return (
          <div key={i} style={{ position: "absolute", left: x - 64, top: 1150, width: 128, height: 128, borderRadius: "50%", background: "#fff", border: `3px solid ${BORDER}`, boxShadow: "0 10px 22px rgba(40,70,120,0.10)", ...(free ? NO_FRAME : {}), transform: `scale(${f < at ? 0 : s * (1 + bob)}) translateY(${-bob * 60}px)` }}>
            <Art t={t} f={f} at={at} size={free ? ROW_CHAR : 110} x={64} y={free ? 56 : 64} />
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

const Beat: React.FC<{ f: number; i: number }> = ({ f, i }) => {
  const start = beatStart(i);
  const len = beatLen(i);
  const lf = f - start;
  if (lf < 0 || lf > len + 12) return null;
  const sc = i + 1;
  const inP = ease(f, start, start + 16, Easing.out(Easing.back(1.1)));
  const outP = i < 5 ? ease(f, start + len - 4, start + len + 10, Easing.in(Easing.cubic)) : ease(f, start + len - 4, start + len + 8);
  const x = (1 - inP) * 900 - outP * 900; // card enters from the right, leaves to the left
  const rot = (1 - inP) * 6 - outP * 6;
  const t = TYPES[i];
  const c = CHAR_SCENES[i];
  const amp = ampAt(sc, f);
  const smallAt = c.small ? sync(sc, c.small)[0] - 4 : undefined;
  const lineFade = smallAt === undefined ? 1 : 1 - ease(f, smallAt - 2, smallAt + 6);
  const free = useFree();
  return (
    <>
      <div style={{ position: "absolute", left: 250 + x, top: 470, width: 580, height: 580, borderRadius: 56, background: "rgba(255,255,255,0.97)", border: `3px solid ${BORDER}`, boxShadow: `0 24px 50px rgba(40,70,120,0.12), 0 0 ${amp * 40}px rgba(80,140,230,${amp * 0.35})`, transform: `rotate(${rot}deg)`, opacity: 1 - outP * 0.6, ...(free ? NO_FRAME : {}) }}>
        <Art t={t} f={f} at={start + 8} size={free ? 560 : 470} x={290} y={free ? 290 : 300} amp={amp} />
        <div style={{ position: "absolute", right: 34, top: 34, width: 92, height: 92, borderRadius: "50%", background: NAVY, color: "#fff", fontFamily: FONT, fontWeight: 800, fontSize: TYPE.h1, display: "flex", alignItems: "center", justifyContent: "center", paddingTop: 6, transform: `scale(${sp(f, start + 8, { damping: 9 })})` }}>
          {AR(i + 1)}
        </div>
      </div>
      <div style={{ opacity: 1 - outP, transform: `translateX(${-outP * 120}px)` }}>
        <Words f={f} at={0} times={sync(sc, c.title)} text={c.title} y={1135} size={TYPE.h1} color={NAVY} />
        <Words f={f} at={0} times={sync(sc, c.line)} text={c.line} y={1215} size={TYPE.body} color={SUB} weight={500} fade={lineFade} />
        {c.small ? <Words f={f} at={0} times={sync(sc, c.small)} text={c.small} y={1215} size={TYPE.body} color={SUB} weight={500} /> : null}
      </div>
    </>
  );
};

/** The family row: one avatar per lens. The speaker grows and glows with its voice, the ones
 *  who have spoken stay lit, and the next one hops when its turn is coming. */
const Avatars: React.FC<{ f: number }> = ({ f }) => {
  const show = ease(f, INTRO_END - 4, INTRO_END + 10) * (1 - ease(f, FINAL - 6, FINAL + 4));
  if (show <= 0) return null;
  const cur = Math.max(0, Math.min(5, SCENES.findIndex((s) => f >= s.from && f < s.from + s.len) - 1));
  const free = useFree();
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: 1330, height: 140, display: "flex", justifyContent: "center", alignItems: "center", gap: ROW_STEP - 92, direction: "rtl", opacity: show }}>
      {TYPES.map((t, i) => {
        const active = i === cur;
        const done = i < cur;
        const amp = active ? ampAt(i + 1, f) : 0;
        const grow = active ? sp(f, beatStart(i), { damping: 12 }) : 0;
        const nextHop = i === cur + 1 ? Math.max(0, Math.sin(interpolate(f, [beatStart(cur) + beatLen(cur) - 26, beatStart(cur) + beatLen(cur) - 12], [0, Math.PI], cl))) : 0;
        const size = 92;
        return (
          <div key={i} style={{ position: "relative", width: size, height: size, borderRadius: "50%", background: "#fff", border: `${active ? 5 : 3}px solid ${active ? NAVY : BORDER}`, boxShadow: active ? `0 8px 20px rgba(28,46,94,0.25), 0 0 ${amp * 26}px rgba(80,140,230,0.6)` : "0 6px 14px rgba(40,70,120,0.08)", transform: `scale(${1 + 0.28 * grow + 0.06 * amp}) translateY(${-nextHop * 26}px)`, opacity: active || done ? 1 : 0.5, overflow: free ? "visible" : "hidden", ...(free ? { ...NO_FRAME, borderRadius: 0 } : {}) }}>
            <Art t={t} f={f} at={INTRO_END - 10} size={free ? ROW_CHAR : 80} x={size / 2 - 3} y={free ? size / 2 - 10 : size / 2 - 1} amp={free ? amp : 0} />
            {free && active ? <div style={{ position: "absolute", left: size / 2 - 14, bottom: -16, width: 28, height: 8, borderRadius: 4, background: NAVY }} /> : null}
          </div>
        );
      })}
    </div>
  );
};

const OUT_A = "الاختيار يعتمد على فحص عينك واحتياجك";
const OUT_B = "استشر طبيبك";
const OUT_C = "احفظ الفيديو وشاركه";

const Final: React.FC<{ f: number }> = ({ f }) => {
  if (f < FINAL) return null;
  const col = [790, 290]; // RTL: first card on the right
  const amp = ampAt(7, f);
  const bTimes = sync(7, OUT_B);
  const cTimes = sync(7, OUT_C);
  const free = useFree();
  return (
    <>
      <Words f={f} at={0} times={sync(7, OUT_A)} text={OUT_A} y={330} size={TYPE.h1} color={NAVY} w={1000} />
      {TYPES.map((t, i) => {
        const at = FINAL + 6 + i * 5;
        const s = sp(f, at, { damping: 12, stiffness: 160 });
        const cx = col[i % 2];
        const cy = 520 + Math.floor(i / 2) * 215;
        // the family reacts to the host: a ripple of small pulses
        const pulse = amp * 0.05 * Math.max(0, Math.sin(f * 0.4 - i * 0.8));
        if (f < at) return null;
        if (free) {
          const fx = [850, 540, 230][i % 3]; // RTL
          const fy = 560 + Math.floor(i / 3) * 330;
          return (
            <div key={i} style={{ position: "absolute", left: fx - 160, top: fy - 160, width: 320, height: 330, transform: `scale(${(0.6 + 0.4 * s) * (1 + pulse)})`, opacity: Math.min(1, s * 1.5) }}>
              <Art t={t} f={f} at={at} size={250} x={160} y={130} amp={pulse * 8} />
              <div dir="rtl" style={{ position: "absolute", left: 0, right: 0, top: 262, textAlign: "center", fontFamily: FONT, fontWeight: 800, fontSize: TYPE.label, color: NAVY, lineHeight: 1.2 }}>
                {t.name}
              </div>
            </div>
          );
        }
        return (
          <div key={i} style={{ position: "absolute", left: cx - 225, top: cy - 95, width: 450, height: 190, borderRadius: 36, background: "rgba(255,255,255,0.97)", border: `3px solid ${BORDER}`, boxShadow: "0 14px 32px rgba(40,70,120,0.10)", transform: `scale(${(0.6 + 0.4 * s) * (1 + pulse)})`, opacity: Math.min(1, s * 1.5) }}>
            <Art t={t} f={f} at={at} size={150} x={360} y={95} amp={pulse * 8} />
            <div dir="rtl" style={{ position: "absolute", right: 170, left: 16, top: 0, bottom: 0, display: "flex", alignItems: "center", fontFamily: FONT, fontWeight: 800, fontSize: TYPE.label, color: NAVY, lineHeight: 1.25 }}>
              {t.name}
            </div>
          </div>
        );
      })}
      <Pill f={f} at={bTimes[0] - 8} y={1172} text="الحل" w={170} h={PILL_H} size={TYPE.pill} />
      <Solution f={f} at={bTimes[0] - 6} times={bTimes} />
      <CtaButton f={f} at={cTimes[0] - 4} />
    </>
  );
};

const Solution: React.FC<{ f: number; at: number; times: number[] }> = ({ f, at, times }) => {
  if (f < at) return null;
  const p = ease(f, at, at + 18, Easing.out(Easing.back(1.2)));
  const lines = [0, 1, 2].map((i) => ease(f, at + 14 + i * 5, at + 24 + i * 5));
  const tick = ease(f, at + 30, at + 42);
  return (
    <div style={{ position: "absolute", left: 160, top: 1176 + (1 - p) * 60, width: 760, height: 140, borderRadius: 40, background: "rgba(255,255,255,0.97)", border: `3px solid ${BORDER}`, boxShadow: "0 18px 40px rgba(40,70,120,0.10)", opacity: Math.min(1, p * 1.5) }}>
      <svg width={96} height={110} viewBox="0 0 96 110" style={{ position: "absolute", left: 56, top: 15 }}>
        <rect x={10} y={14} width={76} height={90} rx={14} fill="none" stroke={NAVY} strokeWidth={7} />
        <rect x={30} y={6} width={36} height={16} rx={5} fill={NAVY} />
        {lines.map((q, i) => (
          <line key={i} x1={28} y1={44 + i * 18} x2={28 + 40 * q} y2={44 + i * 18} stroke={NAVY} strokeWidth={6} strokeLinecap="round" opacity={q > 0 ? 1 : 0} />
        ))}
        {tick > 0 ? <path d="M 60 84 L 70 94 L 90 70" fill="none" stroke={GREEN} strokeWidth={7} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={60} strokeDashoffset={60 * (1 - tick)} /> : null}
      </svg>
      <Words f={f} at={0} times={times} text={OUT_B} y={80} size={TYPE.h1} color={NAVY} x={440} w={560} />
    </div>
  );
};

const CtaButton: React.FC<{ f: number; at: number }> = ({ f, at }) => {
  if (f < at) return null;
  const s = sp(f, at, { damping: 11, stiffness: 160 });
  const pulse = 1 + 0.025 * Math.max(0, Math.sin(((f - at - 15) / 30) * Math.PI * 1.6));
  return (
    <div style={{ position: "absolute", top: 1356, left: 0, right: 0, display: "flex", justifyContent: "center" }}>
      <div dir="rtl" style={{ transform: `scale(${(0.7 + 0.3 * s) * pulse})`, opacity: Math.min(1, s * 1.8), background: "linear-gradient(180deg, #2b4583 0%, #1c2e5e 100%)", borderRadius: 999, padding: "24px 60px 16px", boxShadow: "0 16px 34px rgba(28,46,94,0.35)", color: "#fff", fontFamily: FONT, fontWeight: 800, fontSize: TYPE.body }}>
        {OUT_C}
      </div>
    </div>
  );
};

/* ================================================================== main */
export const IolMotion: React.FC<{ variant?: "icons" | "characters" }> = ({ variant = "icons" }) => (
  <VariantCtx.Provider value={variant}>
    <Motion />
  </VariantCtx.Provider>
);

// music: very soft bed, lower still under the voices
const MUSIC_FULL = 0.06;
const MUSIC_DUCKED = 0.03;
const SPEECH = SCENES.filter((s) => s.voice.file).map((s) => [s.from + Math.round(s.voice.speech[0] * FPS), s.from + Math.round(s.voice.speech[1] * FPS)]);
const musicVolume = (fr: number) => {
  let duck = 0;
  for (const [a, b] of SPEECH) duck = Math.max(duck, interpolate(fr, [a - 8, a, b, b + 8], [0, 1, 1, 0], cl));
  return (MUSIC_FULL + (MUSIC_DUCKED - MUSIC_FULL) * duck) * interpolate(fr, [0, 15, TOTAL - 30, TOTAL], [0, 1, 1, 0], cl);
};

const Motion: React.FC = () => {
  const f = useCurrentFrame();
  const logo = ease(f, 2, 16);
  const end = interpolate(f, [TOTAL - 10, TOTAL], [1, 0.9], cl);
  const headerPill = ease(f, INTRO_END - 6, INTRO_END + 8) * (1 - ease(f, FINAL - 6, FINAL + 4));
  return (
    <AbsoluteFill style={{ background: "#eef3fa" }}>
      <Background f={f} />
      <AbsoluteFill style={{ opacity: end }}>
        <Img src={staticFile("logo_navy.png")} style={{ position: "absolute", right: 50, top: 96 + (1 - logo) * 12, width: 150, opacity: logo }} />
        {headerPill > 0 ? (
          <div dir="rtl" style={{ position: "absolute", left: 540 - 220, top: 300 - 36, width: 440, height: PILL_H, borderRadius: PILL_H / 2, background: NAVY, color: "#fff", fontFamily: FONT, fontWeight: 800, fontSize: TYPE.pill, display: "flex", alignItems: "center", justifyContent: "center", paddingTop: 5, opacity: headerPill, transform: `scale(${0.85 + 0.15 * headerPill})` }}>
            أنواع العدسات الصناعية
          </div>
        ) : null}
        <Intro f={f} />
        {TYPES.map((_, i) => (
          <Beat key={i} f={f} i={i} />
        ))}
        <Avatars f={f} />
        <Final f={f} />
      </AbsoluteFill>

      {SCENES.map((s, i) =>
        s.voice.file ? (
          <Sequence key={i} from={s.from} durationInFrames={s.len + 10} layout="none">
            <Audio src={staticFile(s.voice.file)} />
          </Sequence>
        ) : null,
      )}
      <Audio src={staticFile("music.mp3")} volume={musicVolume} />
      <Sfx at={6} name="pop" volume={0.2} />
      {TYPES.map((_, i) => (
        <React.Fragment key={i}>
          <Sfx at={beatStart(i) - 2} name="whoosh" volume={0.18} />
          <Sfx at={beatStart(i) + 8} name="pop" volume={0.2} />
        </React.Fragment>
      ))}
      <Sfx at={beatStart(5) + speechStart(6)} name="shimmer" volume={0.12} />
      <Sfx at={FINAL - 2} name="whoosh" volume={0.18} />
      <Sfx at={sync(7, OUT_C)[0]} name="ding" volume={0.22} />
    </AbsoluteFill>
  );
};
