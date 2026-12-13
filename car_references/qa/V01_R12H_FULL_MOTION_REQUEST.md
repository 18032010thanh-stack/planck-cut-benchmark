# R12H first complete current V01 motion diagnostic

## Purpose and source scope

The latest production source is the R12G integrated candidate33c333e0321d4af6748cdf200135451bd624a9bc. This request changes no scene/source/asset. Earlier R07 is the only recovered complete623-frame diagnostic and predates phone, paint, lighting, world, camera and effect corrections. There is no accepted current full-motion baseline and no shot pass; the complete current timeline therefore needs an independent first full playback review. Existing verified canary frames/receipts are retained.

This is an environment diagnostic only. No final actors are introduced. V02 environment production and both character stages remain locked. Static image canaries are not a substitute for this required continuity check. Conversely this lower-resolution motion run cannot certify final1080 quality.

## Execution

All623 zero-based frames0–622,24FPS,540×960,Cycles24 CPU samples.39 contiguous chunks of up to16frames,maximum20 free GitHub runners,4threads each.60-minute job ceiling; each ordinary/phone/effect frame has100/110/140 seconds capacity reservation plus600seconds per chunk for setup/output. Reservations never lower quality. Native build/render/reopen only on GitHub. Each chunk preserves its initial blend plus per-frame receipts and frame hashes. Only failed/missing or materially revised scopes may be retried.

## Review requirements

Assemble exact623-frame/25.958333second silent environment MP4 and synchronized reference comparison. Review all24 scenes at24FPS, including15 deliberate black frames, short holds, phone auxiliary view consistency, money/title occlusion, detached wheel phase/contact, drift and tire smoke, coast timelapse, preimpact534–559, exactflash560, and debris/support through622. Inspect actual affected sequences before claiming any motion pass.

Known unresolved issues include front fascia model proportions, source-context/world detail, several road/garage radiometric mismatches, mall poster asset, final actor support/occlusion, and the still-unreviewed G sky/cabin/smoke/camera candidates. These remain explicit defects regardless of render success. The three complete QA rounds and final-resolution environment lock are still pending.

Raw reference footage/audio are private user inputs, not committed textures. Public source contains only independently licensed assets, authored native geometry/shaders and non-pixel measurements. Comparison deliverables may use the supplied reference for private user review.
