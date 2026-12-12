import React from "react";
import { FONT } from "../fonts";

type P = { size: number; style?: React.CSSProperties };

/** Shared glossy helpers */
const Shine: React.FC<{ x: number; y: number; rx: number; ry: number; rot?: number; o?: number }> = ({
  x,
  y,
  rx,
  ry,
  rot = 0,
  o = 0.75,
}) => <ellipse cx={x} cy={y} rx={rx} ry={ry} fill="#fff" opacity={o} transform={`rotate(${rot} ${x} ${y})`} />;

export const Soap: React.FC<P> = ({ size, style }) => (
  <svg width={size} height={size * 0.75} viewBox="0 0 200 150" style={style}>
    <defs>
      <linearGradient id="soapBody" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor="#ffd3ea" />
        <stop offset="55%" stopColor="#ff9fcd" />
        <stop offset="100%" stopColor="#e8679f" />
      </linearGradient>
      <linearGradient id="soapTop" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stopColor="#fff0f8" />
        <stop offset="100%" stopColor="#ffb8db" />
      </linearGradient>
      <radialGradient id="foam" cx="35%" cy="30%" r="70%">
        <stop offset="0%" stopColor="#ffffff" />
        <stop offset="100%" stopColor="#e3f1ff" />
      </radialGradient>
    </defs>
    <ellipse cx="100" cy="138" rx="86" ry="10" fill="#7a3d6a" opacity="0.18" />
    <rect x="14" y="52" width="172" height="82" rx="38" fill="url(#soapBody)" />
    <rect x="22" y="48" width="156" height="58" rx="29" fill="url(#soapTop)" />
    <Shine x={60} y={64} rx={30} ry={8} rot={-6} o={0.85} />
    <text x="100" y="92" textAnchor="middle" fontFamily={FONT} fontWeight={800} fontSize="26" fill="#e8679f" opacity="0.6">
      SOAP
    </text>
    {/* foam */}
    {[
      [40, 46, 18],
      [66, 36, 24],
      [98, 40, 20],
      [128, 34, 26],
      [160, 46, 17],
    ].map(([cx, cy, r], i) => (
      <circle key={i} cx={cx} cy={cy} r={r} fill="url(#foam)" stroke="#d6e8ff" strokeWidth="1.5" />
    ))}
  </svg>
);

export const Bottle: React.FC<P> = ({ size, style }) => (
  <svg width={size} height={size * 2} viewBox="0 0 120 240" style={style}>
    <defs>
      <linearGradient id="btlBody" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0%" stopColor="#d6ecff" />
        <stop offset="35%" stopColor="#ffffff" />
        <stop offset="70%" stopColor="#cfe4ff" />
        <stop offset="100%" stopColor="#8fb8ea" />
      </linearGradient>
      <linearGradient id="btlCap" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0%" stopColor="#5aa6ff" />
        <stop offset="45%" stopColor="#9fd0ff" />
        <stop offset="100%" stopColor="#2a6fe0" />
      </linearGradient>
      <linearGradient id="btlLabel" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor="#3b8cff" />
        <stop offset="100%" stopColor="#1c5bd8" />
      </linearGradient>
    </defs>
    {/* nozzle */}
    <path d="M52 6 L68 6 L72 30 L48 30 Z" fill="url(#btlCap)" />
    <rect x="34" y="28" width="52" height="30" rx="8" fill="url(#btlCap)" />
    {/* body */}
    <path d="M30 60 Q30 54 38 54 L82 54 Q90 54 90 60 L104 92 Q110 104 110 120 L110 214 Q110 232 92 232 L28 232 Q10 232 10 214 L10 120 Q10 104 16 92 Z" fill="url(#btlBody)" stroke="#a9c8ee" strokeWidth="2" />
    <rect x="16" y="124" width="88" height="78" rx="12" fill="url(#btlLabel)" />
    <path d="M60 136 C 66 148 74 156 74 166 A14 14 0 0 1 46 166 C 46 156 54 148 60 136 Z" fill="#fff" />
    <rect x="30" y="186" width="60" height="7" rx="3.5" fill="#fff" opacity="0.7" />
    <Shine x={30} y={150} rx={6} ry={50} o={0.7} />
    <Shine x={24} y={100} rx={5} ry={14} rot={20} o={0.9} />
  </svg>
);

export const Tap: React.FC<P> = ({ size, style }) => (
  <svg width={size} height={size} viewBox="0 0 200 200" style={style}>
    <defs>
      <linearGradient id="chrome" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor="#ffffff" />
        <stop offset="30%" stopColor="#c9d3e3" />
        <stop offset="55%" stopColor="#8a97ad" />
        <stop offset="80%" stopColor="#dfe6f2" />
        <stop offset="100%" stopColor="#7d8aa2" />
      </linearGradient>
      <linearGradient id="chromeV" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0%" stopColor="#7d8aa2" />
        <stop offset="40%" stopColor="#ffffff" />
        <stop offset="100%" stopColor="#8a97ad" />
      </linearGradient>
    </defs>
    <rect x="18" y="70" width="26" height="70" rx="8" fill="url(#chromeV)" />
    <path d="M30 78 L130 78 Q160 78 160 108 L160 124 L136 124 L136 112 Q136 102 126 102 L30 102 Z" fill="url(#chrome)" />
    <rect x="70" y="50" width="20" height="30" rx="6" fill="url(#chromeV)" />
    <rect x="52" y="40" width="56" height="16" rx="8" fill="url(#chrome)" />
    <rect x="132" y="122" width="32" height="10" rx="4" fill="url(#chromeV)" />
    <path d="M148 146 C 153 156 158 162 158 168 A10 10 0 0 1 138 168 C 138 162 143 156 148 146 Z" fill="#6cc6ff" />
    <Shine x={80} y={84} rx={34} ry={3} o={0.9} />
  </svg>
);

/** Red "no" ring with a slash, drawn over things. */
export const NoSign: React.FC<P & { progress?: number }> = ({ size, style, progress = 1 }) => {
  const c = 2 * Math.PI * 86;
  return (
    <svg width={size} height={size} viewBox="0 0 200 200" style={style}>
      <defs>
        <linearGradient id="noRed" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#ff7a7a" />
          <stop offset="100%" stopColor="#e01b3c" />
        </linearGradient>
      </defs>
      <circle cx="100" cy="100" r="86" fill="none" stroke="url(#noRed)" strokeWidth="18" strokeLinecap="round"
        strokeDasharray={c} strokeDashoffset={c * (1 - Math.min(1, progress * 1.4))} transform="rotate(-90 100 100)" />
      <line x1="40" y1="40" x2={40 + 120 * Math.max(0, progress * 1.4 - 0.4)} y2={40 + 120 * Math.max(0, progress * 1.4 - 0.4)}
        stroke="url(#noRed)" strokeWidth="18" strokeLinecap="round" />
    </svg>
  );
};

/** Lens case with R / L cups. level 0..1, liquid colour switches murky → fresh via `fresh` 0..1. */
export const LensCase: React.FC<P & { level: number; levelL?: number; fresh: number; lidOpen?: number }> = ({
  size,
  style,
  level,
  levelL,
  fresh,
  lidOpen = 1,
}) => {
  const mix = (a: number[], b: number[]) => a.map((v, i) => Math.round(v + (b[i] - v) * fresh));
  const top = mix([170, 168, 110], [150, 225, 255]);
  const bot = mix([120, 112, 70], [60, 170, 255]);
  const liquidTop = `rgb(${top.join(",")})`;
  const liquidBot = `rgb(${bot.join(",")})`;
  const cup = (cx: number, label: string, key: string, labelColor: string) => {
    const cupTop = 110;
    const cupBot = 250;
    const h = cupBot - cupTop - 14;
    const lv = label === "L" && levelL !== undefined ? levelL : level;
    const ly = cupBot - 8 - h * lv;
    return (
      <g key={key}>
        <clipPath id={`cupClip-${key}`}>
          <path d={`M${cx - 70} ${cupTop} L${cx + 70} ${cupTop} L${cx + 66} ${cupBot - 20} Q${cx + 64} ${cupBot} ${cx + 44} ${cupBot} L${cx - 44} ${cupBot} Q${cx - 64} ${cupBot} ${cx - 66} ${cupBot - 20} Z`} />
        </clipPath>
        {/* cup glass */}
        <path d={`M${cx - 70} ${cupTop} L${cx + 70} ${cupTop} L${cx + 66} ${cupBot - 20} Q${cx + 64} ${cupBot} ${cx + 44} ${cupBot} L${cx - 44} ${cupBot} Q${cx - 64} ${cupBot} ${cx - 66} ${cupBot - 20} Z`} fill="url(#cupGlass)" stroke="#ffffff" strokeWidth="3" />
        <g clipPath={`url(#cupClip-${key})`}>
          <rect x={cx - 80} y={ly} width={160} height={cupBot - ly + 10} fill={`url(#liq-${key})`} />
          <ellipse cx={cx} cy={ly} rx={70} ry={9} fill={liquidTop} opacity={lv > 0.02 ? 0.95 : 0} />
          <ellipse cx={cx - 20} cy={ly} rx={26} ry={3} fill="#fff" opacity={lv > 0.02 ? 0.6 * fresh : 0} />
        </g>
        <linearGradient id={`liq-${key}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={liquidTop} stopOpacity="0.9" />
          <stop offset="100%" stopColor={liquidBot} stopOpacity="0.95" />
        </linearGradient>
        <ellipse cx={cx} cy={cupTop} rx={70} ry={12} fill="none" stroke="#ffffff" strokeWidth="4" opacity="0.9" />
        <rect x={cx - 60} y={cupTop + 18} width={10} height={90} rx={5} fill="#fff" opacity="0.6" />
        {/* lid */}
        <g transform={`translate(${cx + lidOpen * (label === "R" ? -46 : 46)} ${cupTop - 10 - lidOpen * 62}) rotate(${lidOpen * (label === "R" ? -22 : 22)})`}>
          <ellipse cx={0} cy={6} rx={74} ry={18} fill="url(#lidSide)" />
          <ellipse cx={0} cy={-4} rx={74} ry={18} fill="url(#lidTop)" />
          <ellipse cx={-22} cy={-10} rx={26} ry={5} fill="#fff" opacity="0.7" />
          <text x={0} y={8} textAnchor="middle" fontFamily={FONT} fontWeight={800} fontSize="34" fill={labelColor}>
            {label}
          </text>
        </g>
      </g>
    );
  };
  return (
    <svg width={size} height={size * 0.9} viewBox="0 -60 400 360" style={style}>
      <defs>
        <linearGradient id="cupGlass" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stopColor="#e9f4ff" stopOpacity="0.85" />
          <stop offset="40%" stopColor="#ffffff" stopOpacity="0.55" />
          <stop offset="100%" stopColor="#b9d6f5" stopOpacity="0.85" />
        </linearGradient>
        <linearGradient id="lidTop" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#ffffff" />
          <stop offset="100%" stopColor="#d7e6ff" />
        </linearGradient>
        <linearGradient id="lidSide" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#b8cdf0" />
          <stop offset="100%" stopColor="#8aa6d8" />
        </linearGradient>
        <linearGradient id="bridge" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#ffffff" />
          <stop offset="100%" stopColor="#b9cdee" />
        </linearGradient>
      </defs>
      <ellipse cx="200" cy="268" rx="180" ry="16" fill="#2a3a7a" opacity="0.15" />
      <rect x="150" y="150" width="100" height="56" rx="20" fill="url(#bridge)" stroke="#fff" strokeWidth="3" />
      {cup(100, "R", "r", "#2f7bff")}
      {cup(300, "L", "l", "#ff4f81")}
    </svg>
  );
};

export const Moon: React.FC<P> = ({ size, style }) => (
  <svg width={size} height={size} viewBox="0 0 200 200" style={style}>
    <defs>
      <radialGradient id="moonG" cx="40%" cy="35%" r="70%">
        <stop offset="0%" stopColor="#fffbe0" />
        <stop offset="60%" stopColor="#ffe38a" />
        <stop offset="100%" stopColor="#f5b942" />
      </radialGradient>
      <mask id="crescent">
        <rect width="200" height="200" fill="#fff" />
        <circle cx="132" cy="78" r="70" fill="#000" />
      </mask>
      <radialGradient id="moonGlow">
        <stop offset="0%" stopColor="#fff3b0" stopOpacity="0.55" />
        <stop offset="100%" stopColor="#fff3b0" stopOpacity="0" />
      </radialGradient>
    </defs>
    <circle cx="100" cy="100" r="100" fill="url(#moonGlow)" />
    <circle cx="100" cy="100" r="72" fill="url(#moonG)" mask="url(#crescent)" />
    <ellipse cx="62" cy="96" rx="8" ry="24" fill="#fff" opacity="0.55" transform="rotate(15 62 96)" mask="url(#crescent)" />
  </svg>
);

export const RedX: React.FC<P> = ({ size, style }) => (
  <svg width={size} height={size} viewBox="0 0 200 200" style={style}>
    <defs>
      <linearGradient id="xRed" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stopColor="#ff8a8a" />
        <stop offset="50%" stopColor="#ff2f4f" />
        <stop offset="100%" stopColor="#c4102e" />
      </linearGradient>
    </defs>
    <g transform="rotate(45 100 100)">
      <rect x="78" y="6" width="44" height="188" rx="22" fill="url(#xRed)" stroke="#fff" strokeWidth="8" />
      <rect x="6" y="78" width="188" height="44" rx="22" fill="url(#xRed)" stroke="#fff" strokeWidth="8" />
      <rect x="82" y="82" width="36" height="36" fill="url(#xRed)" />
      <rect x="86" y="20" width="10" height="60" rx="5" fill="#fff" opacity="0.6" />
    </g>
  </svg>
);

export const GreenCheck: React.FC<P & { progress?: number }> = ({ size, style, progress = 1 }) => (
  <svg width={size} height={size} viewBox="0 0 200 200" style={style}>
    <defs>
      <radialGradient id="ckG" cx="35%" cy="30%" r="80%">
        <stop offset="0%" stopColor="#9cf5b8" />
        <stop offset="50%" stopColor="#26c96a" />
        <stop offset="100%" stopColor="#0f9a4c" />
      </radialGradient>
    </defs>
    <circle cx="100" cy="100" r="90" fill="url(#ckG)" stroke="#fff" strokeWidth="8" />
    <ellipse cx="68" cy="52" rx="34" ry="14" fill="#fff" opacity="0.45" transform="rotate(-30 68 52)" />
    <path d="M54 104 L86 136 L148 72" fill="none" stroke="#fff" strokeWidth="20" strokeLinecap="round" strokeLinejoin="round"
      strokeDasharray="160" strokeDashoffset={160 * (1 - progress)} />
  </svg>
);

/** Glossy calendar card (HTML for proper Arabic shaping). `flipT` 0..1 flips the page. */
export const Calendar: React.FC<{
  size: number;
  value: [string, string];
  next?: [string, string];
  flipT?: number;
  style?: React.CSSProperties;
}> = ({ size, value, next, flipT = 0, style }) => {
  const page = ([v, label]: [string, string], extra: React.CSSProperties = {}) => (
    <div
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        top: size * 0.26,
        bottom: 0,
        background: "linear-gradient(180deg,#ffffff 0%,#eef3ff 100%)",
        borderRadius: `0 0 ${size * 0.12}px ${size * 0.12}px`,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        fontFamily: FONT,
        fontWeight: 800,
        color: "#1d2a5c",
        backfaceVisibility: "hidden",
        ...extra,
      }}
    >
      <div style={{ fontSize: size * 0.42, lineHeight: 1, marginTop: size * 0.04 }}>{v}</div>
      <div dir="rtl" style={{ fontSize: size * 0.13, color: "#5a6a9a" }}>{label}</div>
    </div>
  );
  const angle = flipT * 180;
  return (
    <div style={{ position: "relative", width: size, height: size * 1.05, perspective: 1200, ...style }}>
      <div
        style={{
          position: "absolute",
          inset: 0,
          borderRadius: size * 0.12,
          background: "#dfe7fb",
          boxShadow: "0 30px 60px rgba(40,60,140,0.28), 0 8px 18px rgba(40,60,140,0.15)",
        }}
      />
      {/* page underneath = next value */}
      {page(next ?? value)}
      {/* flipping page */}
      {flipT < 1 ? (
        <div
          style={{
            position: "absolute",
            inset: 0,
            transformOrigin: `50% ${size * 0.26}px`,
            transform: `rotateX(${angle}deg)`,
            transformStyle: "preserve-3d",
          }}
        >
          {page(value, { boxShadow: flipT > 0 ? "0 10px 30px rgba(0,0,0,0.15)" : undefined })}
        </div>
      ) : null}
      {/* header */}
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          top: 0,
          height: size * 0.26,
          borderRadius: `${size * 0.12}px ${size * 0.12}px 0 0`,
          background: "linear-gradient(180deg,#ff8aa5 0%,#ff4f81 60%,#e0356a 100%)",
          boxShadow: "inset 0 4px 8px rgba(255,255,255,0.45)",
        }}
      />
      {[0.3, 0.7].map((p) => (
        <div
          key={p}
          style={{
            position: "absolute",
            left: size * p - size * 0.04,
            top: -size * 0.07,
            width: size * 0.08,
            height: size * 0.2,
            borderRadius: size * 0.04,
            background: "linear-gradient(90deg,#8a97ad,#ffffff,#8a97ad)",
          }}
        />
      ))}
    </div>
  );
};

/** Pill CTA button */
export const CTAButton: React.FC<{ text: string; scale: number; glow: number }> = ({ text, scale, glow }) => (
  <div
    dir="rtl"
    style={{
      transform: `scale(${scale})`,
      padding: "30px 64px 24px",
      borderRadius: 999,
      background: "linear-gradient(180deg,#5fa8ff 0%,#2f7bff 50%,#1b52d6 100%)",
      color: "#fff",
      fontFamily: FONT,
      fontWeight: 800,
      fontSize: 56,
      boxShadow: `0 20px 44px rgba(30,90,230,${0.35 + glow * 0.25}), 0 0 ${30 + glow * 40}px rgba(120,180,255,${glow * 0.8}), inset 0 4px 8px rgba(255,255,255,0.5)`,
      display: "flex",
      alignItems: "center",
      gap: 18,
      whiteSpace: "nowrap",
    }}
  >
    <span>{text}</span>
    <span style={{ fontSize: 50 }}>↓</span>
  </div>
);
