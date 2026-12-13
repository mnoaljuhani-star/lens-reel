# Character analysis: reference sheets to build specs

Project: *A Beautiful Day at the New Hospital*, MAGRABI Health.

## Reference inventory (`references/`)

| File | Character | Notes |
|---|---|---|
| `ref_doctor_male.png` | 01 Male Doctor | 3 views (front, 3/4, profile) |
| `ref_doctor_female.png` | 02 Female Doctor | 6 views plus a face close-up, bun detail, 5 expressions, accessories and hand poses |
| `ref_patient_female_young.png` | 03 Young Female Patient | multi-view sheet |
| `ref_patient_male_young.png` | 04 Young Male Patient | 6 views plus 6 head views, wristband and slipper details |
| `ref_patient_male_young_DUPLICATE.png` | (04 again) | byte-identical (same MD5) to the previous file; treated as the same character |
| `ref_patient_male_elderly.png` | 06 Elderly Male Patient | multi-view sheet |
| `ref_exterior_magrabi.jpg` | environment | building exterior; used for the palette only |

**No reference image was supplied for 05, the Elderly Female Patient.** She is designed from the written brief, in the shared doll language of the other five: silver low bun, blue eyes, age lines, pearls, gown, light-blue textured shawl, wristband, slippers and an optional IV stand. Her spec carries `designed=True`, and every comparison sheet notes that she has no reference to match.

## Method

1. **Proportions.** I measured proportions on the front view of each sheet, as fractions of figure height (top of hair = 0, sole = 1). There were two passes:
   - silhouette width profiles, earlier in this session;
   - 5 % grid overlays, used for the sheets where automatic separation fails.

   `tools/measure.py` holds the automatic profile code. It separates figures by empty columns, and that breaks on sheets with extra panels (expression strips, accessory boxes) or white coats against a light backdrop. In those cases the grid readings below were used instead. The doctor_male row is the only clean automatic measurement.
2. **Identity traits.** These were read off every view and close-up panel, and are listed per character below.
3. **Build values.** Each measurement went into `scripts/specs.py`:
   - `H`: total height in metres;
   - `head_frac`: head height (top of skull to chin) as a fraction of H;
   - body radii, in fractions of H;
   - garment hem heights.

## Measured proportions

Ratios are of figure height. "Hem" is the height of the coat or gown hem above the floor.

| Character | Head (top–chin) | Chin height | Neck (visible) | Shoulder width | Hem | Source |
|---|---|---|---|---|---|---|
| 01 Male Doctor | 0.175 (skull 0.17–0.18) | 0.81 | long and thin, width ≈ 0.027 | 0.17–0.19 | coat 0.31 | silhouette profile |
| 02 Female Doctor | 0.153 (hair included) | 0.81 | long, ≈ 0.07 tall | ≈ 0.17 | coat 0.29 | 5 % grid |
| 03 Young Female Patient | ≈ 0.17 | 0.83 | width ≈ 0.023 | ≈ 0.16 | gown 0.21 | silhouette profile |
| 04 Young Male Patient | 0.144 (curls included) | 0.86 | width ≈ 0.046 | ≈ 0.20 | gown 0.22 | silhouette profile + grid |
| 05 Elderly Female Patient | 0.175 (designed) | (designed) | short | ≈ 0.17 | gown ≈ 0.20 | no reference |
| 06 Elderly Male Patient | ≈ 0.17 | 0.84 | width ≈ 0.032 | ≈ 0.19 | gown 0.23 | silhouette profile |

All six share a stylised doll canon:
- heads of 1/5.5 to 1/7 of the height;
- very long, slender necks (strongest on the doctors);
- narrow sloping shoulders;
- long legs;
- small hands.

The build keeps those ratios rather than normalising them to realistic anatomy.

## Shared face language (all sheets)

- Smooth porcelain skin with a soft satin sheen and round, sharply defined rose-pink blush discs on the cheekbones.
- Large almond eyes: clear iris rings, a dark pupil, a white catch-light, a thick dark upper lash line, separate lashes, and no visible lower lid crease.
- A long, narrow nose with a soft tip, and a small mouth.
- Thin, sharply drawn eyebrows (thicker on the men).
- Ears that are small and set low.

## Per-character identity sheet

### 01 Male Doctor (`doctor_male`, H = 1.80 m)

| Feature | Description |
|---|---|
| Hair | Very dark brown, voluminous, swept back into big rounded waves, with a forelock curl at the temple |
| Facial hair | Short full beard along the jaw joining a chin beard; separate thin waxed mustache |
| Eyes | Blue; thick dark brows |
| Face and neck | Long neck; pink blush |
| Clothing | Knee-length white coat (lapels, two hip patch pockets, chest pocket with pens) over navy V-neck scrubs |
| Accessories | Dark stethoscope around the neck, ID badge on a clip |
| Shoes | White sneakers |
| Default pose in the sheet | Hands in the coat pockets |

### 02 Female Doctor (`doctor_female`, H = 1.70 m)

| Feature | Description |
|---|---|
| Face | Oval face |
| Eyes | Big blue eyes with long lashes; thin arched brows |
| Lips and blush | Red lips; strong blush |
| Hair | Dark brown, centre-parted, swept into a low coiled bun at the nape |
| Jewellery | Pearl stud earrings |
| Clothing | White coat over blue scrubs; trouser hem above the ankle |
| Accessories | Stethoscope, badge on a clip |
| Shoes | White sneakers |
| Expressions in the sheet | Neutral, wink-smile, surprised ("o" mouth), thinking (finger to chin), pensive |

### 03 Young Female Patient (`patient_female_young`, H = 1.64 m)

| Feature | Description |
|---|---|
| Eyes | Blue |
| Hair | Dark, pulled back under a light-blue headband into a low bun |
| Clothing | White short-sleeve gown with a small blue pattern and blue trim |
| Accessories | Wristband |
| Shoes | White slippers |

### 04 Young Male Patient (`patient_male_young`, H = 1.78 m)

| Feature | Description |
|---|---|
| Hair | Dense black curls, taller on top |
| Facial hair | Full short beard and mustache |
| Eyes | Brown |
| Clothing | Pale-blue gown with a small diamond and flower print, short sleeves and side vents; light-blue trousers |
| Accessories | White wristband on the left wrist |
| Shoes | White slippers |

### 05 Elderly Female Patient (`patient_female_elderly`, H = 1.58 m; designed, no reference)

| Feature | Description |
|---|---|
| Hair | Silver, swept into a low bun |
| Eyes | Blue |
| Age signs | Fine forehead and eye lines |
| Jewellery | Pearl necklace and earrings |
| Clothing | Gown with a light-blue textured shawl |
| Accessories | Wristband; IV stand on 5 wheels (the stand has its own parts and travels with her root bone in the interaction scene) |
| Shoes | Slippers |
| Posture | Slightly stooped (spine 8°, neck 6°) |

### 06 Elderly Male Patient (`patient_male_elderly`, H = 1.72 m)

| Feature | Description |
|---|---|
| Hair | Bald crown with silver sides |
| Facial hair | White mustache |
| Eyes | Brown, behind round wire glasses |
| Age signs | Forehead wrinkles |
| Clothing | Blue gown and trousers |
| Accessories | Wristband; IV cannula with tape on the hand |
| Shoes | Grey slippers |

## Known deviations from the references (as built)

These are listed honestly; see `checks/NOTES.md` for the iteration history.

- **Hair:**
  - Hair is sculpted from swept "lock" ribbons over a thickness shell, so it reads as carved resin locks.
  - The reference waves are larger, softer and more continuous; the pompadour still shows the individual lock edges.
- **Lapels:** coat lapels are modelled as separate panels, but they read weakly at full-body distance.
- **Hands:** hands are smaller and thinner than the references.
- **Clothing collisions:** the garments are skinned shells, not simulated cloth. Extreme poses (deep lunge, sitting) can push trousers through the coat skirt in places.
- **Elderly female patient:** there is no reference, so no likeness can be claimed for her.
