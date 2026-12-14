# Bounded driver/U02 color correction

**Recommendation:** retain the frozen environment AgX settings. Use the isolated eight-fill material candidate if compensating the washed skin is desired. The five skin fills recover their existing authored RGB targets numerically; the three positive-emission red fills are approximations and do not remove the orange shift completely. No exact red claim is supported.

## Actual baseline diagnosis

The downloaded gallery and packed blend were inspected. The saved materials contain exactly an Emission node connected to Material Output, at strength1. Their values match `stage/meshink.py:material()`. There is no world lighting in this gallery and no missing shader connection. The view is sRGB / AgX / AgX - Medium Low Contrast, exposure0/gamma1, with no view curve.

The backend maps each authored byte componentx to `((0.088 + 0.92*x) / 1.055)**2.4`. This is a custom lifted/compressed conversion, not the exact piecewise sRGB transfer. It gives nominal zero channels a small positive radiance0.002576. The subsequent AgX view/look compresses and shifts the colors. Local OCIO prediction matches sampled flat regions of the actual PNG to about one8-bit code value: skin approximately(179,147,132), hoodie(188,37,11). The material/backend is executing as written; this is primarily a display-transform interaction.

## One small candidate

`uphill_driver_agx_palette_candidate.py:apply(obj, scene)` replaces only eight named fill slots on explicitly tagged `driver_head`, `driver_outfit` and five U02 hand cels. It copies the original materials and uses explicit scene-linear constants; runtime code needs no OCIO package or new color infrastructure. Shared meshink, original materials, panel/label materials, hair, outlines, whites and scene color management are unchanged. Original hand-versus-head palette differences are retained.

Targets below are the existing authored hex colors, not color samples imported from the source video. Values are predicted display bytes under the bound AgX look.

| Existing fill | Authored target RGB | Baseline RGB | Candidate RGB |
|---|---:|---:|---:|
| `dca286` | (220, 162, 134) | (179, 147, 132) | (220, 162, 134) |
| `dfb19a` | (223, 177, 154) | (178, 156, 144) | (223, 177, 154) |
| `c78e77` | (199, 142, 119) | (170, 135, 120) | (199, 142, 119) |
| `d10000` | (209, 0, 0) | (188, 37, 10) | (191, 37, 6) |
| `dd2b12` | (221, 43, 18) | (193, 62, 33) | (204, 50, 22) |
| `a90000` | (169, 0, 0) | (161, 21, 1) | (163, 14, 5) |
| `e8b1a2` | (232, 177, 162) | (182, 156, 149) | (232, 177, 162) |
| `d9998b` | (217, 153, 139) | (178, 143, 134) | (217, 153, 139) |

The exact inverse for base red`d10000` is approximately scene-linear(0.83355,−0.03709,−0.01052): it requires negative green/blue. This candidate uses ordinary nonnegative emission. The bounded positive fit gives roughly(191,37,6) on screen, with green still about37 levels above target. Raising overall emission does not restore the desired hue. No negative-emission trick, alternate view transform, compositor or separate render pipeline is proposed.

## Scope and checks

- Candidate application was checked in an unsaved scratch load of the existing gallery blend. All eight shader constants, including skin values above1, were accepted. Original materials, geometry/object count and view settings stayed exact; the baseline file hash remained unchanged. No candidate blend or PNG was saved and no render ran.
- `baseline_materials.json` records actual saved nodes/settings; `palette_numeric_evidence.json` records the local OCIO calculation and actual-gallery sample agreement; `material_assignment_check.json` records the bounded assignment check.
- The numeric calculation used the installed Blender4.3.2 config; its baseline prediction agrees with the actual Blender4.3.0 gallery. The config digest is recorded. Constants are valid only for sRGB / AgX / Medium Low Contrast at exposure0/gamma1; the helper rejects another look.
- This is a flat-fill color candidate, not a whole-palette or integrated-actor approval. Existing white fills remain gray under AgX, and glass/reflections/blending can alter the eventual appearance. No environment integration or action timing is added.

If later used in the existing gallery, the insertion point is after the draw helper assigns `obj["drawing_function"]`, passing that one object and its scene to`apply()`. No script, request, workflow or shared source has been changed here. The baseline is preserved.
