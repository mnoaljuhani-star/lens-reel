# Action library (per character)

`scripts/actions.py` builds the library with `build_library(info)`, and `build.py --actions` calls it for every character.

- **Naming and storage.** Every action is a real Blender Action named `<character_id>__<action>`. Each has a fake user, so it survives saving and appears in the Action editor of every `.blend` in `characters/` and of `hospital_character_library.blend`.
- **Cadence.** Keys are written **on twos** (every second frame) with CONSTANT interpolation. That is the stop-motion cadence: 12 drawings per second at 24 fps.
- **Face channels.** Facial animation lives in the same action, as keyed rig properties `["fx_<shape key>"]`. Drivers map those onto the head's shape keys. The jaw bone drives `mouth_open`.

| # | Action | Frames | Loop | What it does |
|---|---|---|---|---|
| 1 | `idle_breathing` | 96 | yes | 4 s breath cycle in chest and spine, shoulder rise, head micro-motion, one blink, faint smile |
| 2 | `blink` | 36 | | Both eyes, then the left, then the right |
| 3 | `walk` | 56 | | Two steps per 28-frame cycle with root motion. Planted feet are pinned in world space; heel strike, flat foot and toe-off are keyed on the IK foot, with toe bend, hip bob, sway and counter-rotation |
| 4 | `walk_elderly_slow` | 80 | | Shorter steps (0.17 H), 40-frame cycle, stooped spine, low foot lift, longer double support |
| 5 | `sit_down` | 72 | | Feet stay planted. Hips travel back and down onto a seat at 0.25 H, with a forward lean to counter-balance; hands settle on the thighs |
| 6 | `stand_up` | 72 | | The reverse, with forward weight shift first |
| 7 | `head_turn` | 84 | | Look left, look right, return; the eyes lead |
| 8 | `look_at_character` | 72 | | Chest, neck and head turn 10°, 16° and 18° to the character's right; eyes down-right; smile |
| 9 | `greeting` | 56 | | Open hand rises to the chest, a nod, a happy expression |
| 10 | `wave_goodbye` | 72 | | Arm abducted to 72°, forearm up, palm forward, waving through hand deviation |
| 11 | `conversation` | 120 | | Alternating open-hand gestures, nods, a viseme cycle with jaw, blinks |
| 12 | `hand_over_documents` | 72 | | Right hand from holding to reaching at chest height, then release (open palm) and return |
| 13 | `typing` | 96 | yes | Forearms level, alternating finger taps, gaze down, focused face |
| 14 | `open_door` | 78 | | Reach to the handle, grip, turn the wrist, pull back with a step |
| 15 | `push_wheelchair` | 64 | | Slow walk with both hands locked on the push handles (grip pose) |
| 16 | `adjust_equipment` | 96 | | Both hands at chest height in the operating-equipment pose, small wrist twists, thinking face |
| 17 | `eye_exam` | 96 | | Lean in; the penlight hand (pointing pose) sweeps at the patient's eye level |
| 18 | `adjust_blanket` | 96 | | Bend at the hips, both hands low and forward, tug-and-smooth motion |

## Foot sliding

`measure_foot_slide()` samples the ball of each foot on every keyed frame. Whenever a foot is grounded (ball below 3.5 cm), it records the largest horizontal drift between frames.

Measured on the male doctor rig (`checks/doctor_male/tests.txt`):

| Action | Max foot drift |
|---|---|
| walk | 0.0000 m |
| walk_elderly_slow | 0.0003 m |
| push_wheelchair | 0.0004 m |
| sit_down / stand_up | 0.0000 m |

## Interaction scene

`hospital_interaction_test.blend` holds one action per character, `interaction__<id>`. Each is assembled from the same pose model, so its frames and blends follow the same rules as the library.

## Lip-sync

`actions.lipsync_from_wav(arm, wav, start_frame)` drives the mouth from any 16-bit PCM WAV, Arabic dialogue included. It reads the loudness envelope, sets the jaw from it, and cycles the visemes: open vowels on peaks, MBP on closures. The result goes on its own NLA track. It follows loudness, not phonemes.
