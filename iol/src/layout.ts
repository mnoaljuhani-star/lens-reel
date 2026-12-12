import chars from "./chars.json";
import { CharKey } from "./script";

/** Sheets are 1672x941; scaled to fill 1920 high and cropped at the sides, centred on the
 *  FRONT pose (its "Front" label), so the character stays in its original spot. */
export const SHEET_W = 1672;
export const SHEET_H = 941;
export const K = 1920 / SHEET_H;

// centre of the "Front" label on each sheet (sheet px) — the name tag covers it
const FRONT_LABEL: Record<CharKey, { x: number; y: number }> = {
  monofocal: { x: 316, y: 775 },
  multifocal: { x: 283, y: 815 },
  edof: { x: 299, y: 750 },
  toric: { x: 325, y: 793 },
  bluelight: { x: 280, y: 808 },
  lal: { x: 304, y: 810 },
};

export const layoutFor = (key: CharKey) => {
  const label = FRONT_LABEL[key];
  const offsetX = Math.min(0, Math.max(1080 - SHEET_W * K, 540 - label.x * K));
  const c = (chars as Record<string, { x: number; y: number; w: number; h: number }>)[key];
  return {
    offsetX,
    char: { left: offsetX + c.x * K, top: c.y * K, w: c.w, h: c.h },
    tag: { x: offsetX + label.x * K, y: label.y * K },
  };
};
