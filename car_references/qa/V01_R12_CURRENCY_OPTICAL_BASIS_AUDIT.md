# R12P currency verification coordinate correction

P native construction failed at383/387 in the pixel/ray/normal invariance check. The old exception omitted the individual numeric errors, so their native magnitudes remain unknown. The scene lifetime fix had already progressed past the former duplicate-camera failure, and F390 built successfully.

Pinned Blender4.3.2 `rna_Object_matrix_local_get` calls `BKE_object_matrix_local_get`, which computes inverse(parent world) multiplied by object world. This reintroduces cancellation from a roughly10m camera translation when verifying a graphic note less than1m from that camera. The old comment that matrix_local avoided that cancellation was incorrect. `rna_Object_matrix_basis_get` instead calls `BKE_object_to_mat4`, returning the native authored transform directly.

Primary source:
- https://github.com/blender/blender/blob/v4.3.2/source/blender/makesrna/intern/rna_object.cc
- https://github.com/blender/blender/blob/v4.3.2/source/blender/blenkernel/intern/object.cc

The native guard now uses matrix_basis with the existing identity parent-inverse requirement plus ordinary unconstrained object-parent checks. Normal directions are compared in the same unchanged optical basis; camera-world identity is checked after the operation. All four numeric thresholds remain unchanged. The production operation is still exactly the original factor0.5 applied to note location and scale. No paper, UV, shader, identity, camera, timeline, or phone changes are introduced by this fix.

The pure float32 reconstruction covers189 visible note states at383–387. It produces zero projected error using direct basis and up to0.0091114px after world reconstruction. This supports the mechanism; it is not a native Mathutils measurement or a claim that every P failed at that exact magnitude. The next native run records the legacy reconstructed pixel error as a diagnostic and detailed component errors if a strict gate still fails.

Required next gate: native383/387, then actual transition canaries and continuous24FPS review. No visual or motion pass yet.
