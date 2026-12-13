# V01 R12 — clean front trim normal candidate

**Candidate only. Native rendering and visual/motion QA are pending.** No local Blender execution or render occurred. The current work is limited to the four source trim islands described below. Mouth/splitter geometry is separate and has not been changed.

## Actual-image diagnosis

The reviewer compared the actual R12A F290 PNG (`artifact_16700016521/frame_000290.png`) against reference F290 through Video Tool at the same timestamp. Reference F52, F69, and F258 were also inspected through Video Tool. Two independent defects must not be combined into an exposure or paint adjustment:

1. The tall, tapered native central mouth and restrained splitter do not yet match the reference front shape. `vehicle.py::_clean_intake_position` deliberately returns the original point because the failed R06B nonlinear map was withdrawn. That unresolved geometry fallback is still current.
2. The scalloped, apparently melted reflection immediately below the headlamps includes **separate painted trim and washer-cover islands**. They are not the 553-vertex bumper island. Earlier hood/fender repair selects large islands, the bumper helper selects the lower bumper, and the door helper selects two doors. These four small front islands were never corrected.

The clean paint source material has no normal or bump texture. Its current clean branch uses uniform base color/roughness/metallic/coat values. Lighting affects highlight placement and strength, but cannot account for the source normal errors below. Existing campus illumination work should remain separate.

## Exact bounded implementation

New module: `video01/clean_front_fascia.py`. API:

```python
proof = refine_clean_front_fascia(vehicle)
```

Call after native vehicle construction and the existing clean-door normal helper. Store the returned proof in the environment receipt, then refresh copied vehicle diagnostics. Dirty and repair states are exact no-ops. No camera, material, vehicle scale, source position, wheel pivot, lamp center, cabin, rear body, ground or contact triangle is changed.

The source is the locked BMW M3 E46 by Marcio Meireles / MMC Works, CC BY 4.0, SHA-256 `8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e`. The helper identifies original body mesh 4 using its exact sourcePart and native topology of 5,889 vertices / 8,117 triangles / 24,351 corners. It then identifies each connected island by vertex count, triangle count and car-local bounds.

| Island | Vertices | Triangles | Raw corner/face P95 | New target P95 | Raw opposed corners | New target opposed |
|---|---:|---:|---:|---:|---:|---:|
| Driver under-headlamp painted strip | 153 | 306 | 61.0308° | 15.9653° | 17 | 0 |
| Passenger under-headlamp painted strip | 97 | 194 | 56.3853° | 14.4204° | 2 | 0 |
| Driver washer cover | 31 | 58 | 54.9037° | 19.8639° | 0 | 0 |
| Passenger washer cover | 19 | 34 | 53.8374° | 15.2770° | 0 | 0 |

Total scope: **300 vertices, 592 triangles, 1,776 corner-normal targets; zero vertices moved and zero faces hidden or replaced**. The method is the existing connected, angle-weighted normal fan with a 35° crease threshold. Both ends of every smooth shared edge receive a continuous fan normal. This is not per-triangle affine normal transport.

Runtime guards compare geometry, topology, UV, materials and smoothing fingerprints before and after; verify the original object matrix; preserve every unselected normal target; bound Blender's encoding error outside the scope at 0.001 vector length; and reject opposed selected corners or unrelated sharp-edge changes. The paired numerical JSON lists exact source vertex and triangle IDs, source bounds, hashes and all four proofs.

## Why the old bumper map stays rejected

Inherited `bumper_root_cause/DIAGNOSIS.json` and `qa/V01_R06B_FRONT_RECOVERY_CANDIDATE.json` document two earlier failures: long/slender source triangles folded under the nonlinear mouth map despite a positive continuous Jacobian, and per-face transported normals split on otherwise smooth shared edges. A recorded edge changed from about 6.60° to 148.07° dihedral. The restored source bumper is a stable baseline, not an accepted reference match. It must not be warped again to hide the design mismatch.

Future mouth work must have its own localized surface/topology plan, actual seam constraints, physical grille/stay attachments, and multi-view proof. Neither this normal candidate nor its arithmetic can approve that pending geometry.

## Required GitHub proof

Canaries: **F52, F69, F258, F290**. Use exact frame/timestamp and equal display scale against the reference. On the native images inspect the headlamp under-trim contour, washer covers, continuity of reflections during the camera move, and retained lamp/fender seams. Do not infer success from reduced angular statistics. F52/F69 need adjacent real-speed frames because a fixed highlight can be plausible while the moving highlight still exposes a faceted surface.

The mouth, splitter, hood badge/detail, source panel proportions, and overall reflectance remain explicit independent visual questions. No similarity percentage, visual pass, motion pass or environment lock is awarded here.
