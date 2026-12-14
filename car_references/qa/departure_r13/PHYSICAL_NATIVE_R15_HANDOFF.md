# R15 physical clock: runnable F515 native bridge, inactive

## Decision and scope

The three new native modules are ready for a **single F515 diagnostic on GitHub**, after the parent reviews the actual S515 rear-damper R02 result. Nothing is activated in the shared environment, request, render driver or workflow by this handoff. No Blender or OpenVDB conversion was run locally.

This bridge changes real producer inputs, not only labels in an audit: hero, camera, van, Yaris and wheel derivatives use the common physical clock; smoke births, causal speed samples, age, growth, advection and noise use that same clock. The unchanged field is then baked and converted into a fresh VDB. Deposit meshes carry native physical birth/age attributes. Sampled R15 image-space poses remain unchanged.

The authored relation is `physical_tau = 2.5 * (output_frame - 500) / 24`. F515 therefore evaluates at 1.5625 physical seconds. Output remains 24 fps. The factor is an explicit inference, not recovered source editorial timing. The latent interval −0.55…0 seconds is inferred S23 history in the same metric world; it is not an assertion that legacy S22 F499 physically connects to S23 F500. No hidden cut time or actor-specific time warp is added.

The bridge is diagnostic only. World registration, complete physical motion, no-slip, visual similarity and final assembly are all still false/open. The present F515 support test cannot certify traffic history across the full shot.

## Files and integration API

| Module | Responsibility |
|---|---|
| `video01/departure_physical_native_r15.py` | Explicit F515 prebuild contract; licensed asset bindings; common-clock native poses/spins; result metadata; actual saved/reopened witness |
| `video01/departure_physical_native_history_r15.py` | Actual widened tire-low radial-band measurement; road BVH for smoke births, causal samples, deposit centerlines and both ribbon edges; native deposit meshes/time attributes |
| `video01/departure_physical_native_smoke_r15.py` | Fresh pure field → unchanged system Python OpenVDB converter → canonical sidecar → native Volume, packed archive and strict reload/material checks |

The environment must explicitly exclude `legacy_s23_puff_streams`, `refine_departure_smoke`, and `build_departure_tire_deposits` **before they are built**. It records:

```python
from .departure_physical_native_r15 import BUILD_KEY, prebuild_contract
receipt[BUILD_KEY] = prebuild_contract(frame)
```

The new request field is `s23_physical_clock_diagnostic_frames: [515]`. Its stage must be `env_canary`, its builder must be V01 environment, and `save_blend` must be true. It cannot mix with old S23 pose/joint diagnostics, audit mode, shot override or a same-frame component probe. Root retains the chosen production sampling, resolution and render profile.

After the complete normal environment is built, before metadata capture/render:

```python
apply_s23_physical_clock_candidate(scene, result, frame)
```

After **actual save and reopen**, after generic packed-resource/state checks:

```python
metadata['s23_physical_clock_native_persistence'] = (
    verify_s23_physical_clock_candidate(scene, frame)
)
```

This verifier includes the actual R02 damper partition witness. The Scene property `s23_physical_clock_native_json` must be reset between frames. The result keeps `pose_diagnostic_only=True`, `motion_pass=False`, `visual_pass=False` and `ordinary_and_final_assembly_allowed=False`.

`PHYSICAL_NATIVE_R15_INTEGRATION.patch` provides these hooks plus request/assembler gates across exactly five shared files. It is **not applied**. `PHYSICAL_NATIVE_R15_INTEGRATION_PATCH_PROOF.json` records each current snapshot's before/after SHA. The environment patch changes only its function argument, S23 gate/prebuild declaration and one reset property; it does not touch `_crash_atmosphere` or S24. Private before/after snapshots are retained in `research/s23_physical_native_r15/integration_snapshot/`. If concurrent parent edits change the snapshot hashes, inspect the narrow context rather than replacing the complete file.

## What the native guard actually proves

The original stock-pivot contact/history helper is unchanged. A separate schema requires the exact source E46 and the guarded +0.12 m rear derivative. It measures the real widened tire-low tread band, checks actual steer ownership/radius, and checks native tread Z. It ray-casts against `Sale road continuous surface`; missing support aborts before the expensive converter/render path. No floor, road extension, camera-facing geometry, hidden collider or repair of a failed support result is created.

Every currently visible hero/van/Yaris tire must also hit the existing road. The old static adapter's read-only support measurements are reused, but **a miss now stops this separate bridge**. It does not convert that old measurement into a production pass or change the old guard.

Volume creation retains the unchanged converter SHA, 0.040 m voxel, 3.2 density gain, finite eddy recipe, scattering material and 12-million-voxel budget. The pure field receipt is extended into a separate converter metadata dictionary; it is not relabeled as a pre-existing R12 field. The serialized VDB roundtrip must remain float32-exact. World/index probes, active voxels, peak, field SHA and actual VDB SHA must match.

The VDB is copied to its canonical `volumes/V01_S23_PHYSICAL_F000515_<sha>.vdb` path before the converter temporary directory disappears. The existing generic render driver changes its path to `//volumes/...` before saving. The disk file is the runtime source; packed bytes are an identical archive, not a substitute for the sidecar. Native reload is repeated after temporary removal and after actual scene reopen. The native material must remain the exact three-node explicit density graph, with no double multiplication, emission or hidden color change.

Reopen also compares actual owned geometry/transforms/parents, the preserved world, tire/history support, physical deposit attributes, camera/render settings and R02 evaluated damper partitions. The only permitted setting adjustment is the existing minimum of one volume bounce; larger caller settings are retained.

## Pure verification, with limits

`PHYSICAL_NATIVE_R15_PURE_PROOF.json` records 17 passing checks. It includes failed-closed cases for wrong frames, mixed histories, clock tampering, screen-time smoke age, altered density metadata, motion/full requests, unsaved scenes, and both assemblers.

The actual F515 numeric field has shape 165 × 343 × 28, 247,965 active voxels, peak density 2.8987302780151367 m⁻¹, and SHA:

`fbd1c4ec1465b366814a07843e60d70ca1664a0a9b59bb07410aed1afc5de3c9`

That is exactly the earlier frozen physical-clock bake. Actual camera-point density is zero. These checks establish deterministic input compatibility, not native beauty or smoke quality. An independent source review by the currency agent found no concrete schema/unit/API blocker; it also did not execute Blender or the converter.

The numeric deposit ribbon X maximum is 1.1480331405893087 m against the old road-box prior edge at 1.15 m, leaving only **0.0019668594106911907 m**. Native ray-casts check both ribbon edges. This small margin is evidence that whole-world registration remains necessary; it is not grounds for loosening the native support guard.

## Known world limitation outside this native scope

The current road box prior is X = −17.15…1.15 m. With the fixed-scale R15 Yaris, F500 right rear/front hub X is approximately 2.03150/1.67382 m, and F505 right rear is approximately 1.47312 m. Those positions lie outside that old road. F510 and F515 current hub centers lie within its X span. This is why the first native bridge is scoped to F515, not silently generalized to all 500–533 frames. The candidate road/world must be registered to independent source curb/feet evidence before full-shot support is claimed. No guard retry against the known F500–505 miss is proposed.

The world-registration study follows this runnable handoff. It may change the wrong world layout with evidence; it must not widen an invisible floor merely to retain previously wrong placements.

## Reproduction and next action

Pure verification uses the preserved integration snapshots:

```bash
python car_references/qa/departure_r13/verify_physical_native_bridge_r15.py \
  --integration-snapshot-directory /workspace/scratch/402d7626200e/research/s23_physical_native_r15/integration_snapshot
```

Root should review actual S515 R02, then decide whether to apply the narrow patch and dispatch F515 with the new explicit request field. Native evidence must include PNG, frame receipt, packed resource proof, scene and canonical VDB sidecar. Successful construction is not visual acceptance. Motion render remains a separate later gate, after world support and actual smoke/shape review.
