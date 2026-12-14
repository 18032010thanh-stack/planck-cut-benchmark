# S24 fresh ordinary shared-core candidate R22

## Scope and API

`infra/s24_production_profile_r22.py` exposes:

- `enabled_for(request, frame, transition=None, shot_override=None)` — pure, standalone import; false outside F534–622 or for an explicit diagnostic/probe selecting that frame. Malformed ordinary S24 requests fail. A saved V01 request, exact integer frame, supported environment/actor stage, no audit/override/transition, and unchanged 24 fps source identity are required. Actor authority remains the existing independent activation gate.
- `apply(scene, result, frame, request)` — before actors, on a fresh same-frame environment. It runs camera, atmosphere, other debris, front from F587, and foreground wheel from F592 in that order.
- `verify_scene(scene, frame, actual_save_reopen=False)` — repeats all native core checks and returns the bound declaration digest and canonical verified native witness digest.

Root owns `render_job.py` integration and `environment.py` resets. The only new scene keys are `s24_execution_mode_r22` and `s24_production_profile_r22_json`. Every ordinary S24 frame requires its own actual packed/reopened scene; the driver uses a frame-specific `__ordinary_s24_r22__fNNNNNN` snapshot key.

Each existing public `apply_canary` or `apply_diagnostic` remains an explicit diagnostic entry. Each new `apply_production` calls the same private `_apply(..., mode)` geometry core. Camera production additionally receives `request`. A mode is fixed before the first mutation. No ordinary path calls a diagnostic entry then strips flags, reuses diagnostic pixels, or relabels prior native receipts.

## Preserved geometry and evidence

The ordinary mode retains the exact camera pose/lens track, fixed three-family hardware calibration, registered seller/cash metric similarity, source-licensed front and wheel geometry, door rail cut, loose-plate print, complete evaluated plate FONT support, atmosphere field, gravity/contact replay and source trajectories used by the AY/AW candidates. No tolerance is widened.

The offline audit compares against the actual AY source commit `dbbeb1624ede4ccc9b23631e39d9f794c0421655`: 25 whole geometry/contact functions are AST-identical, seven native mutation/contact regions are exact except the explicit mode argument passed to their witness, and 12 underlying math/data files are byte-identical. Existing diagnostic request gates are also AST-identical. The only changes inside these native helpers concern entry authority, receipt schema/mode identity and ordered provenance.

Historical R17 context numeric FAIL, early wheel silhouette holdout, uncertainty about F592's initial airborne phase, inferred front forces, and door-fragment source/motion questions remain recorded. Historical mathematical candidate records retain their original diagnostic status and are identified as math provenance. New ordinary native execution has a separate bound mode and new pixels, with visual, motion, environment and final gates still false.

## Native persistence contract

The execution declaration binds exact frame, GitHub commit/run/attempt, request stage and payload, immutable execution identity, and ordered component state digests. Fresh admission rejects existing profile/camera/debris declarations, diagnostic flags, actor metadata or actor scene declarations, and overrides. The native component chain cannot be reordered, duplicated or changed to another frame/mode through serialization.

The central verifier must be called before save and after actual reopen. Compare `state_sha256` and `native_witness_sha256`. Both receipts include exact execution mode/frame and `actual_native_save_reopen_performed`; only the latter is the intentional phase marker. Root's driver must record actual reopen independently and require it for every frame.

`component_native_receipts` retains every observed helper receipt, including wheel derived-local-matrix entries and phase labels. The existing wheel verifier first checks immutable mesh/UV/normals/material/authored transforms, old/new transform equations and the existing 2e-6 bound. It then canonicalizes only the admitted derived `matrix_local` field. All world pose, camera, physics, geometry and per-vertex BVH contact remain exact. The central witness binds this canonical wheel witness and its actual contact. It does not discard arbitrary nested keys or weaken a native comparison to make hashes match.

The native plate guard still checks all visible MESH and evaluated FONT vertices against unchanged actual pavement. All hardware support, camera, shader, original-mesh, protected-world, front-contact, plate-ray, wheel-radius/scale and source-pinning guards remain active before beauty and after actual reopen.

## Verification and next run

`PREFLIGHT.json` contains 73 negative cases, exact source preservation, and standalone import with PYTHONPATH unset without Blender/NumPy. Dictionary fixtures exercise authority only and are not native evidence. No local Blender or AI render was run.

Root's first full F534–622 ordinary render is continuous candidate evidence. It remains subject to actual source/image review, all contact/motion boundaries, and complete-sequence QA. Successful native execution alone cannot close those quality gates. No old AW/AY diagnostic artifact becomes ordinary assembly-eligible through this refactor.
