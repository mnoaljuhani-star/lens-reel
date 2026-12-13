# RESULT — low, wide, orange mid-engine supercar (original design, no brand, no logos)

![final](final.png)

| | |
|---|---|
| Runs of build.py with a check image | **7** (check_01 … check_07; the 7th also saved model.blend + final.png) |
| Extra diagnostic runs | 5 (side/top debug views and one geometry query while tracking down the missing canopy, before check images included a side view) |
| Minutes, start to finish | **about 17.5** (08:20 → 08:37 UTC, including installing Blender 4.0.2 in this container) |
| Car objects | **93** named mesh/curve objects (+4 wheel empties), plus floor, 4 area lights, 3 softboxes, camera, reflection probe |
| Polygons (car, evaluated, with modifiers) | **79,227** |
| Lines in build.py | **793** |
| Renderer | EEVEE (`BLENDER_EEVEE`, Blender 4.0.2), AgX, baked reflection cubemap |

## How it is built
- Body: lofted superellipse cross-sections (60 stations × 44) driven by smooth curves for width, top, shoulder and floor, with Gaussian fender bulges over each axle; Subdivision Surface; one exact Boolean that cuts the wheel wells, side scoops, front intakes, rear recess and cockpit, giving the cut walls a black material.
- Canopy: a separate lofted teardrop with tumblehome; roof panel, A-pillars and buttresses are projected onto it with BVH ray casts.
- Lights, vents, louvers, door gaps and handles are ray-cast onto the evaluated body so they hug the surface.
- Wheels: lathed tire profile with tread grooves, rim barrel + lip, 10 twin spokes, hub, lug nuts, brake disc, yellow caliper; front wheels steered 12°.

## What I would improve with more time
1. Paint: add more studio reflection (HDR-like gradient world or more softboxes) so the clearcoat reads glossier; it looks slightly flat.
2. Body surfacing: a sharp shoulder character line, a properly shaped front bumper with lip, and rounded arch lips instead of clean cylinder cuts.
3. Rear: more detailed tail (light-bar lens shape, number-plate recess, diffuser strakes visible in a rear 3/4 shot).
4. Interior: real seat shapes, centre console, instrument binnacle, since it shows through the glass.
5. Glass: real refraction with screen-space refraction instead of alpha blend; window frames and a B-pillar seal.
6. Wheels: tire sidewall lettering-free bulge detail, drilled brake discs, wheel-nut centre lock.
