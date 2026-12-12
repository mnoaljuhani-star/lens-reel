// Per-scene photographic "plate" setup. Tune these after looking at each photo:
// where the surface is (footY), how big the character should be on it, where the
// light comes from, and how to colour-grade the character to sit in the plate.

export type Look = {
  bg: string; // file in assets/
  x: number; // character centre x (px, 1080 wide frame)
  footY: number; // y of the surface contact point (px, 1920 tall frame)
  width: number; // rendered width of the front pose
  /** Direction the light comes FROM, in degrees: 0 = from right, 90 = from top, 180 = from left. */
  lightFrom: number;
  /** Cast shadow: length as a fraction of character height (>0 cast back along the surface,
   *  <0 toward the camera) and skew in degrees (negative = toward the right). */
  shadow: { len: number; skew: number; opacity: number; blur: number };
  /** CSS filter grade applied to the character. */
  grade: string;
  tint: string; // soft-light colour wash over the character
  tintOpacity: number;
  rim: string; // rim light colour
  rimOpacity: number;
  bgBlur: number; // depth-of-field blur on the plate, px
  dust: string; // dust mote colour
  fallback: [string, string]; // gradient if the photo is missing
};

const COOL = "brightness(1.02) contrast(1.04) saturate(0.92) hue-rotate(-4deg)";
const NEUTRAL = "brightness(1) contrast(1.03) saturate(0.95)";
const WARM_NIGHT = "brightness(0.8) contrast(1.06) saturate(0.9) sepia(0.16) hue-rotate(-6deg)";
const WARM_DAY = "brightness(1.02) contrast(1.03) saturate(0.95) sepia(0.12)";

export const LOOKS: Look[] = [
  // 1 — bathroom vanity, morning
  {
    bg: "bg/01.jpg", x: 540, footY: 1460, width: 420, lightFrom: 140,
    shadow: { len: 0.32, skew: -55, opacity: 0.3, blur: 9 },
    grade: COOL, tint: "#bcd6ff", tintOpacity: 0.25, rim: "#fff6e8", rimOpacity: 0.45,
    bgBlur: 3, dust: "#ffffff", fallback: ["#cfe0f2", "#eef1f6"],
  },
  // 2 — sink + soap
  {
    bg: "bg/02.jpg", x: 600, footY: 1460, width: 400, lightFrom: 140,
    shadow: { len: 0.32, skew: -55, opacity: 0.3, blur: 9 },
    grade: COOL, tint: "#c3f0e2", tintOpacity: 0.22, rim: "#ffffff", rimOpacity: 0.45,
    bgBlur: 3, dust: "#ffffff", fallback: ["#cfeee5", "#eef5f3"],
  },
  // 3 — glass shelf, aqua tiles
  {
    bg: "bg/03.jpg", x: 540, footY: 1460, width: 400, lightFrom: 130,
    shadow: { len: 0.3, skew: -50, opacity: 0.3, blur: 9 },
    grade: COOL, tint: "#a9e2ff", tintOpacity: 0.28, rim: "#e8fbff", rimOpacity: 0.5,
    bgBlur: 3, dust: "#e8fbff", fallback: ["#c9e8f6", "#eef6fa"],
  },
  // 4 — counter with lens case on the left
  {
    bg: "bg/04.jpg", x: 760, footY: 1460, width: 360, lightFrom: 150,
    shadow: { len: 0.32, skew: -58, opacity: 0.3, blur: 9 },
    grade: NEUTRAL, tint: "#d8f3ea", tintOpacity: 0.2, rim: "#ffffff", rimOpacity: 0.45,
    bgBlur: 3, dust: "#ffffff", fallback: ["#d6eee7", "#f1f5f4"],
  },
  // 5 — bedroom night, warm lamp
  {
    bg: "bg/05.jpg", x: 520, footY: 1460, width: 400, lightFrom: 160,
    shadow: { len: 0.45, skew: -64, opacity: 0.45, blur: 10 },
    grade: WARM_NIGHT, tint: "#ffb15a", tintOpacity: 0.3, rim: "#ffc27a", rimOpacity: 0.7,
    bgBlur: 4, dust: "#ffd39a", fallback: ["#1b1d3a", "#3a2c48"],
  },
  // 6 — wooden desk, peach morning
  {
    bg: "bg/06.jpg", x: 560, footY: 1460, width: 400, lightFrom: 30,
    shadow: { len: 0.32, skew: 55, opacity: 0.3, blur: 9 },
    grade: WARM_DAY, tint: "#ffd2b0", tintOpacity: 0.28, rim: "#fff0dc", rimOpacity: 0.55,
    bgBlur: 3, dust: "#fff0dc", fallback: ["#f3dccb", "#f8efe8"],
  },
  // 7 — soft pink pedestal
  {
    bg: "bg/07.jpg", x: 540, footY: 1300, width: 420, lightFrom: 90,
    shadow: { len: 0.18, skew: 0, opacity: 0.22, blur: 12 },
    grade: NEUTRAL, tint: "#ffc8dc", tintOpacity: 0.25, rim: "#fff2f6", rimOpacity: 0.5,
    bgBlur: 3, dust: "#fff2f6", fallback: ["#f4d6e2", "#efe6f4"],
  },
];
