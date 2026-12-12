# IOL Reel — أنواع عدسات العين الصناعية (Instagram Reel, 1080×1920 · 30fps)

A family story: the four IOL characters (monofocal, multifocal, EDOF, toric) are siblings. Each one speaks about itself on its own set while
the sibling before it watches from a step behind (leans in, nods along); near the end the next sibling
walks in, the speaker turns to it, and the camera whip-pans over to the newcomer. No hops or bounces;
siblings have their own contact shadow, shelf reflection and slight depth blur, and the camera drifts
very slightly like a handheld shot.

Remotion project, same style as the contact lens reel (frosted-glass kinetic cards, Tajawal ExtraBold,
numbered blue badges, soft shadows, slow push-in, whip-pan transitions, doctor logo top-right).
Output: `out/iol_reel.mp4`.

## Characters and sets
- `assets/sheets/` — the character sheets (references) + `group.png` (six characters, no longer shown); `infographic_reference.png` is not shown.
- `npm run cut` (`scripts/cut_characters.py`): crops the FRONT pose of each sheet, removes its background
  with rembg (isnet-general-use) → `assets/char_<type>.png`, writes its position to `src/chars.json`, and
  makes `assets/plates/<type>.png`: the sheet with the front pose and its "Front" label painted out.
  Characters are only cut out and animated, never redrawn.
- Each character scene uses its own plate scaled to fill 1920 high, cropped at the sides around the front
  pose (so no other pose or label is in frame), 2px blur, soft dark gradients behind the cards. The
  cutout is placed back on its exact spot and animated there.
- The first and last scenes share one framing: the four original front-pose cutouts standing together
  on the glass shelf of the monofocal set (two behind, two in front), with a slow push-in. The intro title is on screen from frame 0.

## Voice (characters speak about themselves)
- `iol/voice/00.mp3 … 07.mp3` (mapped from the uploaded files by their names): 00 host intro, 01 monofocal, 02 multifocal, 03 EDOF, 04 toric,
  07 host outro (05 blue-light filter and 06 light adjustable were dropped from the reel and are not used). Lines as spoken go in `src/script.ts`
  (`VOICE_LINES`); keep the on-screen cards (`CHAR_SCENES`) in the same words.
- `scripts/voice_timing.py` measures each line (duration, speech start/end, pauses, per-frame loudness)
  into `src/voice-timing.json` and writes loudness-normalised copies to `assets/voice/`. Each scene lasts its line + 0.4s. Words pop
  when spoken; the voice volume drives a subtle scale (1→1.035), a soft glow and a gentle lean while the
  character talks (no hops). Without a voice file a scene gets a default length and a stand-in rhythm.
- Voices are normalised to about −15 LUFS; the music is very soft: 10% between lines, 5% under the voices. SFX: whoosh on transitions, soft pop on cards,
  shimmer in scene 7, ding on the save & share button.

## Commands
- `npm run render` — SFX + voice timing, then render `out/iol_reel.mp4`
- `npm run stills` — one still per scene into `out/stills/`
- `npm run studio` — preview

In a container without Remotion's browser download, set `REMOTION_BROWSER=/path/to/chrome-headless-shell`.
