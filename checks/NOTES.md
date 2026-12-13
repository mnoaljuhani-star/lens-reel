# Check notes: render, inspect, compare, correct

Every image named here sits in `checks/<character>/`.
- **Inspected** means I opened the rendered PNG and looked at it next to the reference turnaround in `references/`.
- **Overwritten** means an early head-test image was replaced by the next run, so only my written notes on it survive.

## Pilot: doctor_male (reference `references/ref_doctor_male.png`)

### Head iterations (head-only test renders: front, three-quarter, side, back, face close-up)

| # | Image | What I saw vs the reference | Change made |
|---|-------|-----------------------------|-------------|
| 1 | overwritten | Eyeballs floated about 1 m above the head (a units bug). The beard strap covered the whole side of the jaw. Hair read as separate ribbons, and the temple curls looked like headphones. The ears were tiny flaps. | Eyeball location now uses `M @ (c*s)`. The beard field takes surface normals. |
| 2 | overwritten | Irises rendered grey, because the shader thresholds were in head units on a scaled object. The normal-based beard covered everything below the nose. | Eyeballs built at unit radius and scaled, so the iris and pupil are fractions of the radius. The jaw strap became a distance band around an explicit jaw curve. |
| 3 | overwritten | Hard steps where shell edges met the skin. Brows looked like tubes. Ears were thin slivers. The mustache was invisible. | Shell offsets smoothed by Laplacian averaging, with boundary vertices sunk under the skin. |
| 4 | `head_iter04.png` | The cornea bulged out past the lids, giving a glass-bead look. The goatee was a hard rectangle. Lock start caps stuck out at the temples. | Solid sculpted ears (helix rim, antihelix, concha, lobe). Lids and cornea radii reordered so the cornea stays under the lids. Locks now start below the skin. |
| 5–6 | overwritten | The eyes became thin slits, because face skin still spanned the opening. | Tried pushing the skin behind the eyeball. That made a stretched membrane across the eye. |
| 7 | overwritten | A hole was cut in the skin, but the lid ring rendered behind it. Cause: the eye frame was recomputed by a ray that passed through the new hole. | Eye frames are stored before the hole is cut. The carve now uses the same lid radius as the lids (1.13 r). |
| 8–9 | `head_iter09.png` | **First usable doll eye**: almond lids, upper lash line, separate lashes, a blue iris with striations, a pupil and a corneal highlight. Remaining problems: the lower lid is puffy, the lashes are too long for this male character, the brows are tube-like, the goatee has holes, and the pompadour front still reads as overlapping plates rather than one smooth wave. | Lower-lid puff reduced. Lashes shortened. Brows use a flat superellipse section. The pupil is pure black. The goatee mask no longer depends on the normal. |
