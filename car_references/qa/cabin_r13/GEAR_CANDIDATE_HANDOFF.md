# Gear-only dielectric candidate handoff

The cause report and active native graph evidence are in GEAR_MATERIAL_READONLY_CAUSE.md/.json. The independent retained D181 payload matches the helper baseline; GEAR_CANDIDATE_NATIVE_BASELINE_AUDIT.json records that check. This is not execution of the new helper in Blender.

## Integration API

```python
from .gear_material_r13 import refine_gear_knob_material
receipt['gear_material_r13'] = refine_gear_knob_material(vehicle)
```

Call after the locked vehicle has been built and before the final receipt is serialized. This isolated module contains no production hook; root owns that integration. The first canary scope is the S19 cabin at frames 401, 410 and 422 with the preserved F camera. Keep the candidate local to the genuine Object_192 gear slot; do not apply Plastic_int_matt rules across the interior. The helper can operate with the existing vehicle dictionary without any new asset or environment dependency.

It verifies the exact asset hash, original sourcePart, single gear object/slot, native two-node graph and baseline Principled inputs. It clones the material graph, changes only Metallic from 1 to 0 and Roughness from 1 to .35, then checks that the original graph, gear geometry/normals/UV/transform/mesh material slots and every non-gear object binding remain unchanged. The slot override uses OBJECT ownership to preserve the source mesh material binding. The helper also records the candidate on the root and in vehicle diagnostics. A changed baseline must produce a diagnostic failure, not a relaxed guard.

## Interpretation and required native decision

Metallic=0 is the bounded dielectric correction for the semantic plastic knob. Roughness=.35 is a single inferred satin/polished candidate supported qualitatively by the source's small glints and weak broader reflection band; it is not an estimated coating parameter. Base color, IOR, specular level, coat, transmission, camera, world, lights and geometry stay fixed. No exposure compensation, emissive patch or shift marking is added.

Retrieve PNGs and receipts only for 401/410/422. Verify the runtime before/after input receipt and mesh/material isolation, then compare only source-visible cap surfaces to exact F frames. Assess whether the small local glints and a broader low-level reflection emerge without turning the cap grey or changing surrounding cabin response. Preserve actor occlusion context. Missing shift marks, cap faceting and housing/lining details remain separate open defects, even if the material response improves. All three stills plus the eventual connected 393–422 sequence are required before a motion/appearance acceptance.

No local Blender was executed. No native candidate image exists yet. No visual pass, motion pass or similarity percentage is asserted.
