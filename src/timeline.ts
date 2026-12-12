import timing from "./voice-timing.json";
import { VOICE_LINES } from "./script";

export const FPS = 30;
export const TRANS = 10; // soft whip-pan, frames
export const TAIL = 0.4; // minimum seconds after each voice line

export type TransitionType = "dissolve" | "whip";

type VoiceInfo = { file: string | null; duration: number; speech: number[]; silences: number[][] };

export type SceneInfo = {
  from: number;
  len: number; // frames, without the transition overlap
  enter?: TransitionType;
  voice: VoiceInfo;
  words: { w: string; key: string; t: number }[]; // voice words with estimated local frame
};

const TASHKEEL = /[ً-ْـ]/g;
const PUNCT = /[.!؟?،,:…"«»()\-]/g;
const SYNONYMS: Record<string, string> = { "٣": "ثلاث" };

export const normalize = (w: string) => {
  const k = w.replace(TASHKEEL, "").replace(PUNCT, "").trim();
  return SYNONYMS[k] ?? k;
};

const pauseAfter = (w: string) => (/[…]|\.\.\./.test(w) ? 7 : /[.!؟?]$/.test(w) ? 4 : /[،,:]$/.test(w) ? 3 : 0);
const weight = (w: string) => w.replace(TASHKEEL, "").replace(PUNCT, "").length + 1.5;

/** Estimate when each word is spoken: split the line into phrases at punctuation, line the
 *  phrase breaks up with the longest silent gaps measured in the audio, then spread words
 *  inside each phrase by length. */
const estimateWords = (line: string, v: VoiceInfo) => {
  const words = line.split(/\s+/).filter(Boolean);
  const phrases: string[][] = [[]];
  words.forEach((w, i) => {
    phrases[phrases.length - 1].push(w);
    if (pauseAfter(w) > 0 && i < words.length - 1) phrases.push([]);
  });
  const [s0, s1] = v.speech;
  const nB = phrases.length - 1;
  // merge pauses that are almost touching (a breath split in two), then keep the longest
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
    // no usable gaps: proportional, counting a pause after each phrase
    const pw = phrases.map((p) => p.reduce((a, w) => a + weight(w), 0));
    const pauses: number[] = phrases.map((p, i) => (i < nB ? pauseAfter(p[p.length - 1]) : 0));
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

const rawVoices = (timing as { scenes: VoiceInfo[] }).scenes;

/** The reel is always exactly 30s (900 frames), like the first cut.
 *  - Voice lines fit: each scene gets its line + 0.4s, and the spare time is shared out
 *    in proportion, so every scene breathes a little longer.
 *  - Voice lines too long: all lines are sped up by the same small factor (pitch kept)
 *    so they fit; VOICE_RATE says by how much. */
export const TOTAL_FRAMES = 900;
const BUDGET = TOTAL_FRAMES / FPS - rawVoices.length * TAIL; // seconds available for speech
const natural = rawVoices.reduce((a, v) => a + v.duration, 0);
export const VOICE_RATE = Math.max(1, natural / BUDGET);
if (VOICE_RATE > 1.15) {
  console.warn(`Voice lines are ${natural.toFixed(1)}s; sped up x${VOICE_RATE.toFixed(2)} to fit 30s. Consider shorter takes.`);
}
const scaleV = (v: VoiceInfo): VoiceInfo => ({
  ...v,
  duration: v.duration / VOICE_RATE,
  speech: v.speech.map((x) => x / VOICE_RATE),
  silences: v.silences.map((g) => g.map((x) => x / VOICE_RATE)),
});
const voices = rawVoices.map(scaleV);

export const SCENES: SceneInfo[] = (() => {
  const need = voices.map((v) => (v.duration + TAIL) * FPS);
  const k = TOTAL_FRAMES / need.reduce((a, b) => a + b, 0); // >= 1 after the speed-up
  const lens = need.map((n) => Math.round(n * k));
  lens[lens.length - 1] += TOTAL_FRAMES - lens.reduce((a, b) => a + b, 0); // exact 900
  let from = 0;
  return voices.map((v, i) => {
    const s: SceneInfo = { from, len: lens[i], enter: i === 0 ? undefined : "whip", voice: v, words: estimateWords(VOICE_LINES[i], v) };
    from += lens[i];
    return s;
  });
})();


/** Local frame at which `word` (the n-th occurrence) is spoken in scene i. */
export const spoken = (i: number, word: string, n = 0, fallback = 0) => {
  const key = normalize(word);
  const hits = SCENES[i].words.filter((w) => w.key === key);
  return hits[n]?.t ?? fallback;
};

/** End of speech in scene i (local frame). */
export const speechEnd = (i: number) => Math.round(SCENES[i].voice.speech[1] * FPS);

/** Pop-in frames for an on-screen card: each word appears when it is spoken (a little early),
 *  kept in reading order; words not in the voice follow the previous one. */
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
    } else t = prev === -Infinity ? 0 : prev + 4;
    t = Math.max(t, prev + 2, 0);
    prev = t;
    return t;
  });
};
