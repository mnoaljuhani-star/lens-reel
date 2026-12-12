# Lens Reel — كيف تحافظ على عدستك (Instagram Reel, 1080×1920 · 30fps)

Remotion (React + TypeScript), built from the script «سيناريو ريل: كيف تحافظ على عدستك».
The character is the original artwork from `assets/character-sheet.png`, cut out with rembg
(`assets/character-front.png`, `assets/character-side.png`) and only ever animated, never redrawn.

## Assets (`assets/` is Remotion's public dir)
- `bg/01.jpg` … `bg/07.jpg` — photoreal plate per scene. Character position, scale, light direction,
  shadow and colour grade per photo live in `src/looks.ts` (a neutral gradient is used if a photo is missing).
- `source/*.mp4` — the Gemini clips as delivered (16:9, burned-in captions). `npm run clips`
  (`scripts/prep_clips.py`) cuts them into the vertical `clips/0N.mp4` below: crop that follows the
  character, caption removed, foreground blur below the feet, x2 upscale.
- `clips/01.mp4` … `clips/07.mp4` (optional) — full-scene clips with the character already in them
  (e.g. Gemini/Veo, 9:16, no text). When a clip exists it replaces the plate + composited character;
  `bg/0N.mp4` (moving plate without the character) is also accepted in place of `bg/0N.jpg`.
- `voice/01.mp3` … `voice/07.mp3` — one voice line per scene (text in `src/script.ts`). Each scene lasts
  its line + at least 0.4s, and the reel is always exactly 30s (spare time is
  shared between scenes; lines that are too long are all sped up a little, pitch kept). On-screen words pop when they are spoken (timing from `scripts/voice_timing.py`).
- `music.mp3` (optional) — mixed in automatically, ducked to 20% under the voice.
- `sfx/` — synthesized by `scripts/make_sfx.py`.

## Commands
- `npm run studio` — preview
- `npm run render` — measure voice + build SFX, then render `out/reel.mp4`
- `npm run cover` — render the cover still `out/cover.png`

In a container without Remotion's browser download, set `REMOTION_BROWSER=/path/to/chrome-headless-shell`.
