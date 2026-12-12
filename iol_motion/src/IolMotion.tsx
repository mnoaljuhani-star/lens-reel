import React from "react";
import { AbsoluteFill, Audio, Easing, Img, interpolate, Sequence, spring, staticFile, useCurrentFrame } from "remotion";
import "./fonts";
import { FONT } from "./fonts";

/* IOL types — motion graphic in the iStent poster identity: navy pills, soft blue gradient,
   white rounded cards, flat navy icons, Tajawal. 1080x1920, 30fps, all content above y=1500. */

export const FPS = 30;
const NAVY = "#1c2e5e";
const SUB = "#3d5a8c";
const BORDER = "#cfdcef";
const RED = "#d1473a";
const GREEN = "#5aa37e";

const INTRO_END = 96;
const BEAT = 66;
const BEAT0 = 90;
const FINAL = BEAT0 + 6 * BEAT; // 486
export const TOTAL = FINAL + 234; // 24 s

const cl = { extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const };
const sp = (f: number, at: number, cfg: { damping?: number; stiffness?: number; mass?: number } = {}) =>
  spring({ frame: f - at, fps: FPS, config: { damping: 14, stiffness: 150, mass: 0.8, ...cfg } });
const ease = (f: number, a: number, b: number, e = Easing.out(Easing.cubic)) => interpolate(f, [a, b], [0, 1], { ...cl, easing: e });
const AR = (n: number) => "٠١٢٣٤٥٦٧٨٩"[n];

type LensType = { name: string; benefit: string; Icon: React.FC<{ f: number; at: number }> };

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
  { name: "أحادية البؤرة", benefit: "رؤية واضحة لمسافة وحدة", Icon: Mono },
  { name: "متعددة البؤر", benefit: "للقريب والمتوسط والبعيد", Icon: Multi },
  { name: "ممتدة البؤرة EDOF", benefit: "مدى رؤية متصل وسلس", Icon: Edof },
  { name: "التوريك Toric", benefit: "تصحّح الاستجماتيزم", Icon: Toric },
  { name: "فلتر الضوء الأزرق", benefit: "تخفف الوهج وتريح العين", Icon: BlueFilter },
  { name: "القابلة للتعديل بالضوء", benefit: "يُضبط نظرها بعد العملية", Icon: Lal },
];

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

const Words: React.FC<{ f: number; at: number; text: string; y: number; size: number; color: string; weight?: number; gap?: number; x?: number; w?: number }> = ({ f, at, text, y, size, color, weight = 800, gap = 4, x = 540, w = 1000 }) => (
  <div dir="rtl" style={{ position: "absolute", left: x - w / 2, width: w, top: y - size * 0.7, display: "flex", flexWrap: "wrap", justifyContent: "center", columnGap: size * 0.26 }}>
    {text.split(" ").map((word, i) => {
      const s = sp(f, at + i * gap, { damping: 16, stiffness: 170 });
      return (
        <span key={i} style={{ fontFamily: FONT, fontWeight: weight, fontSize: size, color, lineHeight: 1.4, display: "inline-block", opacity: f < at + i * gap ? 0 : Math.min(1, s * 1.6), transform: `translateY(${(1 - s) * 22}px)` }}>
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
const Intro: React.FC<{ f: number }> = ({ f }) => {
  const out = ease(f, INTRO_END - 12, INTRO_END, Easing.in(Easing.cubic));
  if (f > INTRO_END) return null;
  const letters = "IOL".split("");
  return (
    <AbsoluteFill style={{ opacity: 1 - out, transform: `scale(${1 - out * 0.08}) translateY(${-out * 40}px)` }}>
      <Pill f={f} at={8} y={560} text="الماء الأبيض" w={300} h={78} size={44} />
      <div style={{ position: "absolute", left: 0, right: 0, top: 600, display: "flex", justifyContent: "center", direction: "ltr" }}>
        {letters.map((c, i) => {
          const s = sp(f, 16 + i * 4, { damping: 12, stiffness: 160 });
          return (
            <span key={i} style={{ fontFamily: FONT, fontWeight: 800, fontSize: 260, lineHeight: 1.2, color: NAVY, display: "inline-block", opacity: Math.min(1, s * 1.8), transform: `translateY(${(1 - s) * 70}px) scale(${0.85 + 0.15 * s})` }}>
              {c}
            </span>
          );
        })}
      </div>
      <Words f={f} at={36} text="تعرف على أنواع عدسات العين الصناعية" y={968} size={50} color={SUB} weight={500} gap={3} />
      {TYPES.map((t, i) => {
        const s = sp(f, 50 + i * 4, { damping: 10, stiffness: 180 });
        const x = 540 + (2.5 - i) * 150;
        return (
          <div key={i} style={{ position: "absolute", left: x - 64, top: 1110, width: 128, height: 128, borderRadius: "50%", background: "#fff", border: `3px solid ${BORDER}`, boxShadow: "0 10px 22px rgba(40,70,120,0.10)", transform: `scale(${f < 50 + i * 4 ? 0 : s})` }}>
            <IconSvg size={110} x={64} y={64}>
              <t.Icon f={f} at={50 + i * 4} />
            </IconSvg>
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

const Beat: React.FC<{ f: number; i: number }> = ({ f, i }) => {
  const start = BEAT0 + i * BEAT;
  const lf = f - start;
  if (lf < 0 || lf > BEAT + 12) return null;
  const inP = ease(f, start, start + 16, Easing.out(Easing.back(1.1)));
  const outP = ease(f, start + BEAT - 4, start + BEAT + 10, Easing.in(Easing.cubic));
  const x = (1 - inP) * 900 - outP * 900; // card enters from the right, leaves to the left
  const rot = (1 - inP) * 6 - outP * 6;
  const t = TYPES[i];
  const iconAt = start + 10;
  return (
    <>
      <div style={{ position: "absolute", left: 250 + x, top: 540, width: 580, height: 580, borderRadius: 56, background: "rgba(255,255,255,0.97)", border: `3px solid ${BORDER}`, boxShadow: "0 24px 50px rgba(40,70,120,0.12)", transform: `rotate(${rot}deg)`, opacity: 1 - outP * 0.6 }}>
        <IconSvg size={440} x={290} y={290}>
          <t.Icon f={f} at={iconAt} />
        </IconSvg>
        <div style={{ position: "absolute", right: 34, top: 34, width: 92, height: 92, borderRadius: "50%", background: NAVY, color: "#fff", fontFamily: FONT, fontWeight: 800, fontSize: 54, display: "flex", alignItems: "center", justifyContent: "center", paddingTop: 6, transform: `scale(${sp(f, start + 8, { damping: 9 })})` }}>
          {AR(i + 1)}
        </div>
      </div>
      <div style={{ opacity: 1 - outP, transform: `translateX(${-outP * 120}px)` }}>
        <Words f={f} at={start + 12} text={t.name} y={1215} size={64} color={NAVY} gap={4} />
        <Words f={f} at={start + 20} text={t.benefit} y={1300} size={46} color={SUB} weight={500} gap={3} />
      </div>
    </>
  );
};

const Progress: React.FC<{ f: number }> = ({ f }) => {
  const show = ease(f, BEAT0, BEAT0 + 10) * (1 - ease(f, FINAL - 6, FINAL + 6));
  if (show <= 0) return null;
  const pos = interpolate(f, [BEAT0, FINAL], [0, 6], cl);
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: 1392, display: "flex", justifyContent: "center", gap: 14, opacity: show, direction: "rtl" }}>
      {TYPES.map((_, i) => {
        const active = Math.max(0, 1 - Math.abs(pos - (i + 0.5)) * 1.6);
        return <div key={i} style={{ width: 18 + 30 * active, height: 18, borderRadius: 9, background: active > 0.05 ? NAVY : "rgba(28,46,94,0.22)" }} />;
      })}
    </div>
  );
};

const Final: React.FC<{ f: number }> = ({ f }) => {
  if (f < FINAL) return null;
  const col = [790, 290]; // RTL: first card on the right
  return (
    <>
      <Words f={f} at={FINAL + 2} text="لكل عين عدسة تناسبها" y={372} size={58} color={NAVY} gap={4} />
      {TYPES.map((t, i) => {
        const at = FINAL + 10 + i * 5;
        const s = sp(f, at, { damping: 12, stiffness: 160 });
        const cx = col[i % 2];
        const cy = 540 + Math.floor(i / 2) * 230;
        if (f < at) return null;
        return (
          <div key={i} style={{ position: "absolute", left: cx - 225, top: cy - 100, width: 450, height: 200, borderRadius: 36, background: "rgba(255,255,255,0.97)", border: `3px solid ${BORDER}`, boxShadow: "0 14px 32px rgba(40,70,120,0.10)", transform: `scale(${0.6 + 0.4 * s})`, opacity: Math.min(1, s * 1.5) }}>
            <IconSvg size={150} x={360} y={100}>
              <t.Icon f={f} at={at} />
            </IconSvg>
            <div dir="rtl" style={{ position: "absolute", right: 170, left: 16, top: 0, bottom: 0, display: "flex", alignItems: "center", fontFamily: FONT, fontWeight: 800, fontSize: 36, color: NAVY, lineHeight: 1.25 }}>
              {t.name}
            </div>
          </div>
        );
      })}
      <Solution f={f} at={FINAL + 70} />
      <Pill f={f} at={FINAL + 62} y={1238} text="الحل" w={190} h={66} size={42} />
    </>
  );
};

const Solution: React.FC<{ f: number; at: number }> = ({ f, at }) => {
  if (f < at) return null;
  const p = ease(f, at, at + 18, Easing.out(Easing.back(1.2)));
  const lines = [0, 1, 2].map((i) => ease(f, at + 14 + i * 5, at + 24 + i * 5));
  const tick = ease(f, at + 40, at + 52);
  return (
    <div style={{ position: "absolute", left: 110, top: 1242 + (1 - p) * 60, width: 860, height: 150, borderRadius: 40, background: "rgba(255,255,255,0.97)", border: `3px solid ${BORDER}`, boxShadow: "0 18px 40px rgba(40,70,120,0.10)", opacity: Math.min(1, p * 1.5) }}>
      <svg width={96} height={110} viewBox="0 0 96 110" style={{ position: "absolute", left: 60, top: 20 }}>
        <rect x={10} y={14} width={76} height={90} rx={14} fill="none" stroke={NAVY} strokeWidth={7} />
        <rect x={30} y={6} width={36} height={16} rx={5} fill={NAVY} />
        {lines.map((q, i) => (
          <line key={i} x1={28} y1={44 + i * 18} x2={28 + 40 * q} y2={44 + i * 18} stroke={NAVY} strokeWidth={6} strokeLinecap="round" opacity={q > 0 ? 1 : 0} />
        ))}
        {tick > 0 ? <path d="M 60 84 L 70 94 L 90 70" fill="none" stroke={GREEN} strokeWidth={7} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={60} strokeDashoffset={60 * (1 - tick)} /> : null}
      </svg>
      <Words f={f} at={at + 10} text="اسأل طبيبك أي عدسة تناسبك" y={86} size={46} color={NAVY} gap={4} x={500} w={700} />
    </div>
  );
};

/* ================================================================== main */
export const IolMotion: React.FC = () => {
  const f = useCurrentFrame();
  const logo = ease(f, 2, 16);
  const end = interpolate(f, [TOTAL - 12, TOTAL], [1, 0], cl);
  const headerPill = ease(f, INTRO_END - 6, INTRO_END + 8) * (1 - ease(f, FINAL - 6, FINAL + 4));
  return (
    <AbsoluteFill style={{ background: "#eef3fa" }}>
      <Background f={f} />
      <AbsoluteFill style={{ opacity: end }}>
        <Img src={staticFile("logo_navy.png")} style={{ position: "absolute", left: 540 - 85, top: 70 + (1 - logo) * 14, width: 170, opacity: logo }} />
        {headerPill > 0 ? (
          <div dir="rtl" style={{ position: "absolute", left: 540 - 220, top: 258 - 36, width: 440, height: 72, borderRadius: 36, background: NAVY, color: "#fff", fontFamily: FONT, fontWeight: 800, fontSize: 38, display: "flex", alignItems: "center", justifyContent: "center", paddingTop: 5, opacity: headerPill, transform: `scale(${0.85 + 0.15 * headerPill})` }}>
            أنواع العدسات الصناعية
          </div>
        ) : null}
        <Intro f={f} />
        {TYPES.map((_, i) => (
          <Beat key={i} f={f} i={i} />
        ))}
        <Progress f={f} />
        <Final f={f} />
      </AbsoluteFill>

      <Audio src={staticFile("music.mp3")} volume={(fr) => 0.14 * interpolate(fr, [0, 15, TOTAL - 30, TOTAL], [0, 1, 1, 0], cl)} />
      <Sfx at={8} name="pop" />
      <Sfx at={16} name="whoosh" volume={0.22} />
      {TYPES.map((_, i) => (
        <React.Fragment key={i}>
          <Sfx at={BEAT0 + i * BEAT - 2} name="whoosh" volume={0.22} />
          <Sfx at={BEAT0 + i * BEAT + 8} name="pop" volume={0.28} />
        </React.Fragment>
      ))}
      <Sfx at={BEAT0 + 5 * BEAT + 12} name="shimmer" volume={0.16} />
      <Sfx at={FINAL} name="whoosh" volume={0.22} />
      <Sfx at={FINAL + 62} name="pop" volume={0.3} />
      <Sfx at={FINAL + 110} name="ding" volume={0.3} />
    </AbsoluteFill>
  );
};
