# Check notes

- check_01: Reads as a supercar already, but a side softbox is in frame and blows out the left half; the canopy glass is a white glare blob (bloom + softbox reflection) so the cabin shape is lost; floor too bright. Side-intake grille sticks out like a cage. Light probe type name wrong for 4.0 ('CUBE').
- check_02: Glare fixed, but the canopy (glass + roof) is missing: spline() assumed ascending keys and the canopy tables are descending, so the canopy was flat and buried. Side-intake grid sits outside the shallow front of the scoop; floor shows a hard key-light hotspot.
- check_03: Canopy now present and the boolean walls are black, so wheel wells and intakes read correctly. Wrong: there is no cockpit opening, so the "interior" seen through the glass is solid orange body and the canopy reads as a clear bubble; hood vents look like flat grey decals; wing too high; headlights barely visible.
- check_04: Cockpit opening + smoked headlight lenses + louvered hood vents work; it reads as a supercar. Wrong: key-light glare streak on the canopy/wing hides the black roof and makes the glass look clear; camera a little high, so the car looks less low and wide than it is.
- check_05: Lower camera gives a better low, wide stance. Still wrong: the big overhead softbox reflects as a white wash over the canopy and wing, hiding the black roof.
- check_06: Thin strip softboxes fixed the canopy: dark tinted glass, A-pillars and roof visible, crisp highlight line. Reads as a low, wide orange mid-engine supercar at a glance -> stop. Minor left: paint looks slightly flat (few reflections), tail lights not visible from this angle.
- check_07: final run (same build) - saves model.blend and final.png.
