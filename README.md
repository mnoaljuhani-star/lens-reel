# Lens Reel — contact lens care (Instagram Reel, 1080×1920 · 30fps · 30s)

Remotion (React + TypeScript). The character is the original artwork from `assets/character-sheet.png`,
cut out with rembg (`assets/character-front.png`, `assets/character-side.png`) and animated only with transforms.

- `npm run studio` — preview
- `npm run render` — render to `out/reel.mp4`
- `npm run sfx` — regenerate the synthesized SFX in `assets/sfx/`
- Background plates: `assets/bg/01.jpg` … `07.jpg` (one per scene, 9:16). Placement, scale, light direction,
  shadow and colour grade per photo live in `src/looks.ts`. A neutral gradient is used if a photo is missing.
- Music: drop a file at `assets/music.mp3`; it is mixed in automatically (volume 0.3, fades in and out).

`assets/` is Remotion's public dir. In a container without Remotion's browser download, set
`REMOTION_BROWSER=/path/to/chrome-headless-shell`.
