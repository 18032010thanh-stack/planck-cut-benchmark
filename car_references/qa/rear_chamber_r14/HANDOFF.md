# Rear chamber R14 — one passive material candidate

**Frozen, inactive, native appearance pending.** Actual S329 improves the two pale upper bands and removes the dominant exposed reflector grid. Its lower chambers are nevertheless almost black/purple. This candidate preserves the new chamber geometry and substitutes only the material on the existing 168 lower backing triangles.

## Evidence and cause

The exact S329 source is `93a4b46468901eb02efbdb79498ad7e7a9a92ae0`, run `49261551868`. PNG/receipt artifact sizes, SHA256 and full ZIP CRC were verified. Native PNG SHA256 is `f958b760a25a23b7aae7034b4558b3f752e5a03233c3865c33501e2fdec3ada5`. The original reference is zero-based frame329 at13.708333s, whose full1080×1920 PNG SHA256 is `54fa79d48d475553541d293b90aa51a0208fbf75ff0fbaa5eccc0046f64a9835`. Original-containing comparison boards stay private.

`ACTUAL_S329_REAR_CHAMBER_REVIEW.json` records the actual visual rejection. In interior semantic witnesses, source lower red reads aboutRGB51/11/18, Q19/6/10 and S11/7/12. These patches are not world-aligned radiometric measurements. The geometry and camera differ from the reference, and these numbers do not constitute a full-image similarity score.

The new S lower backing is an opaque Principled surface with base color(.28,.018,.012), roughness.32, behind the retained smoked cover. It blocks the original red internals. The locked CC BY4.0 GLB instead supplies `Glass_-_Red_-_Rough_0.4` on its red frame/chamber: base color(1,.0027362,0), roughness.4, metallic0, opaque and nonemissive. The separate source LED shapes use another high-red material, so the newly authored dark backing is a material departure from both original red interiors.

The pure source audit reconstructs the unchanged S insert rule and reproduces its263 outer-white,79 inner-white and168 lower triangles. At two lower witnesses, the intersection order is source cover → new backing → source red internals. Cover-to-backing distances are1.1906mm and1.1827mm; no duplicate exterior cover lies before the backing on those rays. This is a scoped triangle-intersection check, not a local render or a complete scene lighting calculation.

For a path crossing the neutral.45 cover on entry and exit, the simple red diffuse coefficient falls from the source1×.45²=.2025 to.28×.45²=.0567 before Fresnel and illumination. Reusing the source red material restores that material coefficient. It does not add energy, emission or an exposure correction, and the ratio is **not** a prediction of final pixel brightness.

## One change

`video01/rear_chamber_material_r14.py` provides:

```python
refine_rear_chamber_material(vehicle)
```

Call it immediately after the unchanged `build_rear_chamber_diffusers(vehicle)`. The contextual `INTEGRATION.patch` adds only that import/call and receipt entry to the clean-car branch. It has not been applied by this agent. Root owns the integration.

The helper reuses the existing native donor material directly by replacing material-slot1 on the existing backing mesh. It creates no material, mesh or light and edits no material node graph. It checks the exact S construction module SHA, source asset SHA, source owner/topology,342 white versus168 lower faces, direct passive donor/backing shader contracts, and all existing material graphs. Geometry/UV/corner normals, all original material assignments, white slot, scene camera/world/lights and object transforms are checked unchanged around the one slot-pointer mutation.

The donor is the existing177-vertex/294-face `Object_264/tail-light-frame_130/GLTF_SceneRootNode/root/Sketchfab_model`. Reusing its rough red material for a continuous equivalent molded backing is an explicit construction inference. It does not claim the reference's exact lamp chemistry has been recovered.

## White ribs stay open

The18mm pitch projects to9.21–9.50pixels at the tested actual720-wide F329 rays. The ribs are not subpixel. However, the existing sine bump has only.25mm distance at.35 strength, a small-slope bound of about1.75°, and the outer cover still scatters light. This can explain weak visible relief without changing the established band sizes. The current candidate leaves the white material, ribs, cover and extent untouched so that lower-red response can be evaluated independently. The pale bands still look too flat/blue-gray compared with the source.

## Checks and useful native frames

Python syntax, locked GLB/source-camera correspondence, pure source triangle counts and `git apply --check` pass. No local Blender, native shader evaluation or render was run. The native constructor/API guards still need to execute on GitHub.

Render329 and32 with the same production scene settings. Compare329 against the exact reference and actual Q/S baseline, checking lower redness while preserving the new upper band organization. Frame32 tests whether the material becomes implausibly bright or saturated under its different lighting. Verify the receipt names the locked donor, only one replaced slot and168 affected triangles, with no graph or geometry mutations. A successful render alone is not acceptance.

Rear glazing, body/camera mismatch, high cirrus, ground, white-rib appearance and full motion remain open. Q/S were not an isolated single-file pair: the full report lists protected values and the cause report identifies metadata differences from other simultaneous helpers. These changes are not attributed to the lamp material.

## Distribution

The original model is BMW M3 E46 by Márcio Meireles/MMC Works, CC BY4.0, source SHA256 `8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e`; attribution URL is preserved in the helper/receipt. The helper and numerical reports contain no reference image pixels. Actual full-frame and lamp-crop comparisons remain private.
