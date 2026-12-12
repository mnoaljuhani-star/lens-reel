// Render one still per scene (mid-speech) into out/stills/ for checking.
import { execSync } from "node:child_process";
import fs from "node:fs";
const t = JSON.parse(fs.readFileSync(new URL("../src/voice-timing.json", import.meta.url)));
fs.mkdirSync("out/stills", { recursive: true });
let from = 0;
const frames = t.scenes.map((s) => {
  const len = Math.round((s.duration + 0.4) * 30);
  const f = from + Math.round(len * 0.78);
  from += len;
  return f;
});
const extra = process.argv.slice(2).map(Number);
for (const [i, f] of [...frames.map((f, i) => [i + 1, f]), ...extra.map((f) => [`f${f}`, f])]) {
  execSync(`npx remotion still src/index.ts IolReel out/stills/scene${i}.png --frame=${f} --log=error`, { stdio: "inherit" });
}
