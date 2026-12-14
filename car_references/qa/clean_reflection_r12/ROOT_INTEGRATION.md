# Root integration contract

This document proposes hooks only. The agent did not edit `environment.py`, `common.py`, `vehicle.py`, infrastructure, request files or Git.

## Hook

Import the standalone module in `video01/environment.py`:

```python
from .clean_reflection_environment_refinement import refine_clean_reflection_environment
```

For S08, call **after** both `refine_sunset_sky(camera)` and `refine_sunset_physical_sky(frame)`. For S15, call **after** `refine_day_light(shot, frame)` and `refine_campus_appearance(frame)`. A common call immediately after those existing branches is valid:

```python
clean_reflection_environment = refine_clean_reflection_environment(frame)
```

Add the returned dictionary to existing environment metadata under `clean_reflection_environment`. There is no new Scene ID property to reset. The optional JSON property is stored on the freshly rebuilt World only.

The helper has two explicit modes:

| Mode | Scope | Purpose |
|---|---|---|
| `coherent` | Default, fixed for every included frame in the shot | Lower-aerosol sky plus shared fixed-world cloud structure |
| `aerosol_only` | Explicit diagnostic variant, never selected automatically | Factor isolation on the same source/geometry/paint/SUN |

The helper imports `bpy` only for integer frames 144–185 or 279–290. All other integer frames return a no-op receipt. Passing a fractional/non-finite/bool frame or an unknown mode raises. Applying twice to one World raises. Old graph differences, a changed cloud hash/mapping/coverage, a missing camera/physical split, a changed SUN or a changed atmospheric baseline raise; guards do not silently substitute values.

## What changes in the graph

The old camera graph and all original node values remain intact. The helper creates 7 S08 or 9 S15 world nodes: a copied lower-dust Nishita, optional two copied S15 mixing stages, cloud contrast, clear offset, neutral gain, RGB multiplication, horizon gate and final blend. Count this from actual receipt; the source list is authoritative if counting changes during review.

Exactly one existing link is replaced: the incoming physical Background Color. The final blend's first colour is that original source, preserving the lower hemisphere. The original physical Background Strength, active output, volume link and existing camera-ray split remain unchanged. No Light Path node is added.

Runtime guards compare the existing node values/internal links (allowing only the declared old-link removal), the camera sky ancestry fingerprint, object transforms/data/material-slot identities and ray flags, material graphs, compositor graph, mesh/material/image membership, camera optics, SUN energy/colour/angle and view settings. The code writes no geometry or material datablock.

## Resources

No new file-backed/generated image is created. The helper validates and reuses the existing CC0 Cloud Layers 2k HDR. The S15 copy reuses the existing capped/tinted Kloofendal source. Existing normal `pack_all` plus resource verification/save/reopen covers both. Native receipt must retain source hashes; do not infer resource success from this source audit.

## Canary proposal

Render coherent **181 and 290** with existing same-render paint-component capture. If one isolated extra factor is justified, render aerosol-only **181** using a distinct request/receipt/output identity on that exact same source. Root decides how to express that diagnostic mode in its request; this package does not change infrastructure or dispatch it.

Holdout checklist and numerical tradeoffs are in `REFLECTION_ENVIRONMENT_CANDIDATE.md`. Native proof is pending. Do not label this module or its returned source-level guards a visual pass.
