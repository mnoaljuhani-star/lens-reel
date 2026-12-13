# Materials

All materials are procedural node trees built by `scripts/materials.py`. There are no image textures, so no files can go missing. Every `.blend` is saved with `pack_all` regardless.

| Builder | Used for | Notes |
|---|---|---|
| `porcelain()` | Skin of every character | Principled base with subsurface 0.18 and a satin clear coat 0.22. Blush discs are object-space circles placed at the cheekbones. Elderly characters get procedural age lines on the forehead and around the eyes (`lines=`). |
| `hair()` | Hair, beards, mustaches, brows | Sculpted-resin look: grooves run along each lock's UV direction (`v`), with noise-wavered bands and a bump. Coat and specular are kept low so dark hair stays dark. Grey hair has its own contrast. |
| `fabric()` | Scrubs, coats, gowns, trousers, shawl, slippers, headband, chair upholstery | Woven micro-structure at metric UV scale, sheen, roughness and bump. Optional gown motifs (`plus`, `diamond`, `flower`, `fleur`) tile on staggered cells, randomly thinned. |
| `iris()` | Eyeballs | Painted in unit-radius object space: sclera, striated iris, darker limbal ring, black pupil. |
| `cornea()` | Cornea caps | Transparent and glossy mix, with Fresnel capped at ×0.3 + 0.03 so grazing views keep the iris colour (see `checks/NOTES.md`, cast01). |
| `brushed_metal()` | Stethoscope chest piece, IV stand, door hardware, clips | Anisotropic-looking brushed streaks from stretched noise. |
| `library()` | Shared props | steel, chrome, gold (glasses), rubber_dark, rubber_navy, rubber_white (soles), glass (lenses), plastic_white, plastic_clear (badge sleeve), plastic_blue, pearl (earrings, necklace), mouth, teeth, tongue, lash, paper, ink, card, photo, lanyard, cornea, tablet, screen, wristband, tape, iv_bag, cannula_blue |

`PARTS.md` lists the exact materials assigned to each character's objects (generated from the scene).
