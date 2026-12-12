import timing from "./voice-timing.json";
import { VOICE_LINES } from "./script";

export const FPS = 30;
export const TRANS = 10; // whip-pan, frames
export const TAIL = 0.4; // seconds after each voice line

export type TransitionType = "dissolve" | "whip";

type VoiceInfo = { file: string | null; duration: number; speech: number[]; silences: number[][]; amp: number[] };

export type SceneInfo = {
  from: number;
  len: number;
  enter?: TransitionType;
  voice: VoiceInfo;
  words: { w: string; key: string; t: number }[];
};

const TASHKEEL = /[ً-ْـ]/g;
const PUNCT = /[.!؟?،,:…"«»()\-]/g;
const SYNONYMS: Record<string, string> = {};

export const normalize = (w: string) => {
  const k = w.replace(TASHKEEL, "").replace(PUNCT, "").trim();
  return SYNONYMS[k] ?? k;
};

const pauseAfter = (w: string): number => (/[…]|\.\.\./.test(w) ? 7 : /[.!؟?]$/.test(w) ? 4 : /[،,:]$/.test(w) ? 3 : 0);
const weight = (w: string) => w.replace(TASHKEEL, "").replace(PUNCT, "").length + 1.5;

/** Estimate when each word is spoken: phrase breaks (punctuation) are lined up with the longest
 *  silent gaps in the audio, words inside a phrase are spread by length. */
const estimateWords = (line: string, v: VoiceInfo) => {
  const words = line.split(/\s+/).filter(Boolean);
  const phrases: string[][] = [[]];
  words.forEach((w, i) => {
    phrases[phrases.length - 1].push(w);
    if (pauseAfter(w) > 0 && i < words.length - 1) phrases.push([]);
  });
  const [s0, s1] = v.speech;
  const nB = phrases.length - 1;
  const merged: number[][] = [];
  for (const g of [...v.silences].sort((x, y) => x[0] - y[0])) {
    const last = merged[merged.length - 1];
    if (last && g[0] - last[1] < 0.1) last[1] = g[1];
    else merged.push([...g]);
  }
  const gaps = merged
    .filter(([a, b]) => a > s0 + 0.05 && b < s1 - 0.05)
    .sort((a, b) => b[1] - b[0] - (a[1] - a[0]))
    .slice(0, nB)
    .sort((a, b) => a[0] - b[0]);
  let segs: number[][];
  if (gaps.length === nB) {
    segs = phrases.map((_, i) => [i === 0 ? s0 : gaps[i - 1][1], i === nB ? s1 : gaps[i][0]]);
  } else {
    const pw = phrases.map((p) => p.reduce((a, w) => a + weight(w), 0));
    const pauses = phrases.map((p, i) => (i < nB ? pauseAfter(p[p.length - 1]) : 0));
    const total = pw.reduce((a, b) => a + b, 0) + pauses.reduce((a, b) => a + b, 0);
    let acc = s0;
    segs = phrases.map((_, i) => {
      const len = ((s1 - s0) * pw[i]) / total;
      const seg = [acc, acc + len];
      acc += len + ((s1 - s0) * pauses[i]) / total;
      return seg;
    });
  }
  const out: { w: string; key: string; t: number }[] = [];
  phrases.forEach((p, i) => {
    const [a, b] = segs[i];
    const tw = p.reduce((x, w) => x + weight(w), 0);
    let acc = 0;
    p.forEach((w) => {
      out.push({ w, key: normalize(w), t: Math.round((a + ((b - a) * acc) / tw) * FPS) });
      acc += weight(w);
    });
  });
  return out;
};

const voices = (timing as { scenes: VoiceInfo[] }).scenes;

/** The reel runs one minute. Each scene lasts at least its voice line + 0.4s; spare time is
 *  shared out in proportion so the family moments (nods, walk-ins) get room to breathe. If the
 *  lines together are longer than a minute, the reel simply runs longer. */
export const TARGET_FRAMES = 60 * FPS;
export const SCENES: SceneInfo[] = (() => {
  const need = voices.map((v) => (v.duration + TAIL) * FPS);
  const total = need.reduce((a, b) => a + b, 0);
  const k = Math.max(1, TARGET_FRAMES / total);
  const lens = need.map((n) => Math.round(n * k));
  if (k > 1) lens[lens.length - 1] += TARGET_FRAMES - lens.reduce((a, b) => a + b, 0);
  let from = 0;
  return voices.map((v, i) => {
    const len = lens[i];
    const s: SceneInfo = { from, len, enter: i === 0 ? undefined : "whip", voice: v, words: estimateWords(VOICE_LINES[i], v) };
    from += len;
    return s;
  });
})();

export const TOTAL_FRAMES = SCENES.reduce((a, s) => a + s.len, 0);

export const speechStart = (i: number) => Math.round(SCENES[i].voice.speech[0] * FPS);
export const speechEnd = (i: number) => Math.round(SCENES[i].voice.speech[1] * FPS);

/** Loudness 0–1 at local frame f of scene i. Measured from the voice file; with no file a
 *  syllable-like stand-in over the speech window keeps the preview alive. */
export const amplitude = (i: number, f: number) => {
  const v = SCENES[i].voice;
  if (v.file) {
    const k = Math.floor(f);
    return k >= 0 && k < v.amp.length ? v.amp[k] : 0;
  }
  const a = speechStart(i);
  const b = speechEnd(i);
  if (f < a || f > b) return 0;
  const t = (f - a) / FPS;
  const ramp = Math.min(1, (f - a) / 4, (b - f) / 6);
  const syl = Math.abs(Math.sin(t * Math.PI * 4.3)) * (0.65 + 0.35 * Math.sin(t * 2.1 + 1));
  return Math.max(0, ramp) * (0.25 + 0.75 * syl);
};

/** Pop-in frames for a card: each word appears when it is spoken (slightly early), in reading
 *  order; words not in the voice follow the previous one. */
export const cardTimes = (i: number, text: string, lead = 3) => {
  const used = new Set<number>();
  const vw = SCENES[i].words;
  let prev = -Infinity;
  return text.split(" ").map((w) => {
    const key = normalize(w);
    const idx = vw.findIndex((x, j) => !used.has(j) && x.key === key);
    let t: number;
    if (idx >= 0) {
      used.add(idx);
      t = vw[idx].t - lead;
    } else t = prev === -Infinity ? speechStart(i) : prev + 4;
    t = Math.max(t, prev + 2, 0);
    prev = t;
    return t;
  });
};
