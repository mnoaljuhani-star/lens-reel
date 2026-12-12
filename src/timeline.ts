// Scene cut points (frames @30fps). Each scene keeps rendering TRANS frames past
// its cut so the next scene can wipe / whip over it.
export const FPS = 30;
export const TRANS = 12;

export type TransitionType = "dissolve" | "whip";

export const SCENES = [
  { from: 0, to: 90 }, // 1  0–3s
  { from: 90, to: 210, enter: "dissolve" as TransitionType }, // 2  3–7s
  { from: 210, to: 360, enter: "whip" as TransitionType }, // 3  7–12s
  { from: 360, to: 480, enter: "dissolve" as TransitionType }, // 4 12–16s
  { from: 480, to: 630, enter: "whip" as TransitionType }, // 5 16–21s
  { from: 630, to: 750, enter: "dissolve" as TransitionType }, // 6 21–25s
  { from: 750, to: 900, enter: "whip" as TransitionType }, // 7 25–30s
];

export const TOTAL_FRAMES = 900;
