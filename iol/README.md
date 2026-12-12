# IOL Reel — أنواع عدسات العين الصناعية (Instagram Reel, 1080×1920 · 30fps)

Remotion project, same style as the contact lens reel (frosted-glass kinetic cards, Tajawal ExtraBold,
numbered blue badges, soft shadows, slow push-in, whip-pan transitions, doctor logo top-right).
Output: `out/iol_reel.mp4`.

## Characters and sets
- `assets/sheets/` — the character sheets (references) + `group.png`; `infographic_reference.png` is not shown.
- `npm run cut` (`scripts/cut_characters.py`): crops the FRONT pose of each sheet, removes its background
  with rembg (isnet-general-use) → `assets/char_<type>.png`, writes its position to `src/chars.json`, and
  makes `assets/plates/<type>.png`: the sheet with the front pose and its "Front" label painted out.
  Characters are only cut out and animated, never redrawn.
- Each character scene uses its own plate scaled to fill 1920 high, cropped at the sides around the front
  pose (so no other pose or label is in frame), 2px blur, soft dark gradients behind the cards. The
  cutout is placed back on its exact spot and animated there.
- Scenes 1 and 8: `group.png` full screen with a slow pan (back the other way in scene 8).

## Voice (characters speak about themselves)
- Put `00.mp3 … 07.mp3` in `iol/voice/`: 00 host intro, 01 monofocal, 02 multifocal, 03 EDOF, 04 toric,
  05 blue-light filter, 06 light adjustable, 07 host outro. Lines as spoken go in `src/script.ts`
  (`VOICE_LINES`); keep the on-screen cards (`CHAR_SCENES`) in the same words.
- `scripts/voice_timing.py` measures each line (duration, speech start/end, pauses, per-frame loudness)
  into `src/voice-timing.json` and copies the files to `assets/voice/`. Each scene = its line + 0.4s;
  words pop when spoken; the loudness drives the talking bounce (scale 1→1.04) and soft glow, with a small
  hop when the character starts talking. Without a voice file a scene gets its default length
  (4/5/5/5/5/5/5/6 s = 40 s) and a stand-in talking rhythm.
- Music plays at 30%, ducked to 15% under the voices. SFX: whoosh on transitions, soft pop on cards,
  shimmer in scene 7, ding on the save & share button.

## Commands
- `npm run render` — SFX + voice timing, then render `out/iol_reel.mp4`
- `npm run stills` — one still per scene into `out/stills/`
- `npm run studio` — preview

In a container without Remotion's browser download, set `REMOTION_BROWSER=/path/to/chrome-headless-shell`.
