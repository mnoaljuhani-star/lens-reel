# PARTS.md — low, wide, orange mid-engine supercar (original design)

Coordinates: metres, +X = front of the car, +Y = car's left, Z up. Each part below is its own named object in build.py.

| # | Part | Object name(s) | Shape / how it is built | Material |
|---|------|----------------|-------------------------|----------|
| 1 | Main bodywork (nose, hood, fenders, doors, haunches, tail) | `Body_Shell` | Lofted superellipse cross-sections along the length, fender bulges, Subdivision Surface, boolean cuts for wheel wells, side intakes, front intakes and rear recess | Orange metallic paint + clearcoat |
| 2 | Cabin glass (windshield, side windows, engine-cover glass) | `Glass_Greenhouse` | Lofted teardrop canopy | Tinted glass |
| 3 | Roof panel | `Roof_Panel` | Patch projected onto the canopy | Black gloss (carbon look) |
| 4 | A-pillars | `A_Pillar_L/R` | Curves following the canopy edge | Black gloss |
| 5 | Rear buttresses | `Buttress_L/R` | Patches projected onto canopy flanks | Orange paint |
| 6 | Wheels ×4 | `Wheel_FL/FR/RL/RR` (empties) | Parents for tire, rim, disc, caliper, lug nuts | — |
| 7 | Tires ×4 | `Wheel_xx_Tire` | Lathed profile with sidewall bulge and tread grooves | Rubber |
| 8 | Rims ×4 | `Wheel_xx_Rim`, `Wheel_xx_Spokes`, `Wheel_xx_Hub` | Lathed barrel + lip, 5 twin spokes, centre hub | Graphite metal |
| 9 | Lug nuts | `Wheel_xx_LugNuts` | 5 small lathed nuts | Chrome |
| 10 | Brake discs ×4 | `Wheel_xx_BrakeDisc` | Lathed annulus | Steel |
| 11 | Brake calipers ×4 | `Wheel_xx_Caliper` | Partial-arc lathe | Yellow paint |
| 12 | Headlights L/R | `Headlight_L/R`, `Headlight_DRL_L/R` | Patches projected onto the nose; DRL strip | Clear lens / white emissive |
| 13 | Tail-light bar | `Taillight_Bar` | Full-width strip projected onto the tail | Red emissive |
| 14 | Front splitter | `Front_Splitter` | Extruded plan-view outline | Black gloss |
| 15 | Front intake grilles | `Front_Grille_L/C/R` | Wireframe mesh grids inside boolean openings | Black plastic |
| 16 | Side air intakes L/R | `Side_Intake_Grille_L/R` | Mesh grid inside the scooped boolean recess | Black plastic |
| 17 | Side skirts L/R | `Side_Skirt_L/R` | Lofted strip along the sill | Black gloss |
| 18 | Side mirrors L/R | `Mirror_L/R`, `Mirror_Stalk_L/R`, `Mirror_Glass_L/R` | Teardrop housing, stalk, mirror face | Paint / black / mirror |
| 19 | Rear wing | `Rear_Wing` | Extruded cambered airfoil | Black gloss |
| 20 | Wing endplates + pylons | `Wing_Endplate_L/R`, `Wing_Pylon_L/R` | Extruded plates, tapered struts | Black gloss |
| 21 | Engine-cover louvers | `Engine_Louvers`, `Engine_Vent_Panel` | Slats projected onto the rear deck | Black |
| 22 | Hood vents | `Hood_Vent_L/R` | Slatted patches projected onto the hood | Black |
| 23 | Rear diffuser | `Rear_Diffuser`, `Diffuser_Fin_*` | Upswept plate + vertical fins | Black gloss |
| 24 | Rear grille | `Rear_Grille` | Mesh grid in the rear recess | Black plastic |
| 25 | Exhaust tips | `Exhaust_L/R` | Lathed tubes | Polished metal |
| 26 | Panel gaps (doors, front lid) | `Door_Gap_L/R`, `Front_Lid_Gap` | Thin curves projected onto the body | Black |
| 27 | Door handles | `Door_Handle_L/R` | Small flush blades | Black |
| 28 | Interior: seats, steering wheel, dashboard | `Seat_L/R`, `Steering_Wheel`, `Dashboard` | Beveled/subdivided blocks, lathed rim | Dark leather |
| 29 | Stage | `Studio_Floor`, `Key/Fill/Rim/Kicker` lights, `Camera` | Floor with radial falloff, area lights, front-3/4 camera | — |
