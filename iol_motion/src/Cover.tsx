import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import "./fonts";
import { FONT } from "./fonts";

/* Cover for the IOL motion graphic — same identity (navy, soft blue gradient, Tajawal, the
   original characters standing free). Everything important sits inside the 4:5 profile-grid crop
   (y 285–1635). */

const NAVY = "#1c2e5e";
const SUB = "#3d5a8c";
const ACCENT = "#2f7bff";

const Char: React.FC<{ k: string; h: number; x: number; feet: number; rot?: number; dim?: number }> = ({ k, h, x, feet, rot = 0, dim = 1 }) => (
  <>
    <div style={{ position: "absolute", left: x - h * 0.3, top: feet - h * 0.035, width: h * 0.6, height: h * 0.07, borderRadius: "50%", background: "radial-gradient(ellipse, rgba(28,46,94,0.25), rgba(28,46,94,0) 70%)" }} />
    <Img
      src={staticFile(`chars/${k}.png`)}
      style={{ position: "absolute", left: x - h / 2, top: feet - h, width: h, height: h, objectFit: "contain", objectPosition: "50% 100%", transform: `rotate(${rot}deg)`, transformOrigin: "50% 100%", filter: `brightness(${dim}) drop-shadow(0 14px 22px rgba(28,46,94,0.18))` }}
    />
  </>
);

export const Cover: React.FC = () => (
  <AbsoluteFill style={{ background: "linear-gradient(180deg, #f5f8fd 0%, #e9f0f9 45%, #d4e2f3 100%)", overflow: "hidden" }}>
    {/* soft identity circles */}
    <div style={{ position: "absolute", width: 760, height: 760, borderRadius: "50%", right: -330, top: -90, background: "radial-gradient(circle at 40% 40%, rgba(255,255,255,0.9), rgba(255,255,255,0.35) 60%, rgba(255,255,255,0) 72%)" }} />
    <div style={{ position: "absolute", width: 860, height: 860, borderRadius: "50%", left: -480, top: 1180, background: "radial-gradient(circle at 60% 40%, rgba(255,255,255,0.75), rgba(255,255,255,0.25) 60%, rgba(255,255,255,0) 72%)" }} />
    {/* stage glow behind the family */}
    <div style={{ position: "absolute", left: 90, top: 760, width: 900, height: 760, borderRadius: "50%", background: "radial-gradient(ellipse at 50% 55%, rgba(255,255,255,0.95), rgba(255,255,255,0.4) 50%, rgba(255,255,255,0) 72%)" }} />

    <Img src={staticFile("logo_navy.png")} style={{ position: "absolute", right: 50, top: 96, width: 150 }} />

    {/* hook */}
    <div style={{ position: "absolute", left: 0, right: 0, top: 300, display: "flex", justifyContent: "center" }}>
      <div dir="rtl" style={{ height: 72, padding: "0 40px", borderRadius: 36, background: NAVY, color: "#fff", fontFamily: FONT, fontWeight: 800, fontSize: 36, display: "flex", alignItems: "center", paddingTop: 5, boxShadow: "0 10px 24px rgba(28,46,94,0.22)" }}>
        الماء الأبيض
      </div>
    </div>
    <div dir="rtl" style={{ position: "absolute", left: 40, right: 40, top: 392, textAlign: "center", fontFamily: FONT, fontWeight: 800, color: NAVY, lineHeight: 1.18 }}>
      <div style={{ fontSize: 128 }}>أي عدسة</div>
      <div style={{ fontSize: 128 }}>
        تناسب <span style={{ color: ACCENT }}>عينك؟</span>
      </div>
    </div>

    {/* the family: back row, then front row */}
    <Char k="bluelight" h={330} x={300} feet={1150} rot={-3} dim={0.97} />
    <Char k="lal" h={330} x={540} feet={1120} dim={0.97} />
    <Char k="edof" h={330} x={780} feet={1150} rot={3} dim={0.97} />
    <Char k="toric" h={410} x={245} feet={1440} rot={-2} />
    <Char k="multifocal" h={450} x={540} feet={1460} />
    <Char k="monofocal" h={410} x={835} feet={1440} rot={2} />

    {/* "6 types" badge */}
    <div style={{ position: "absolute", right: 70, top: 790, width: 150, height: 150, borderRadius: "50%", background: NAVY, color: "#fff", fontFamily: FONT, fontWeight: 800, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", boxShadow: "0 14px 30px rgba(28,46,94,0.3)", transform: "rotate(8deg)" }}>
      <div style={{ fontSize: 64, lineHeight: 1 }}>٦</div>
      <div style={{ fontSize: 34, lineHeight: 1.1 }}>أنواع</div>
    </div>

    {/* subline */}
    <div dir="rtl" style={{ position: "absolute", left: 0, right: 0, top: 1500, textAlign: "center", fontFamily: FONT, fontWeight: 500, fontSize: 46, color: SUB }}>
      عدسات العين الصناعية… <span style={{ fontWeight: 800, color: NAVY }}>في دقيقة</span>
    </div>
  </AbsoluteFill>
);
