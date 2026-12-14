# R12H isolated phone rotation recovery

## Observed failure

GitHub Actions run 49174104829, job 151276307884 failed while constructing frame 64, before any PNG was produced for its 64–79 chunk. The preserved native log reports a proper-rotation matrix rejection. The old guard did not record the numeric native matrix errors; the numeric reconstruction below is not a substitute for that missing measurement.

## Root cause and correction

Pinned Blender 4.3.2 primary sources show that `Quaternion.slerp` calls `interp_qt_qtqt`; the small-angle fallback in `interp_dot_slerp` uses linear weights when the absolute quaternion dot product is at least `1 - 1e-4`. The interpolated quaternion is not subsequently normalized. `Quaternion.to_matrix` then passes this raw quaternion to `quat_to_mat3`. Nearby S03 pose keys therefore require explicit unit normalization before the rigid rotation check.

- https://github.com/blender/blender/blob/v4.3.2/source/blender/blenlib/intern/math_rotation.c
- https://github.com/blender/blender/blob/v4.3.2/source/blender/python/mathutils/mathutils_Quaternion.cc

The wrapper now checks finite raw norm and a 1e-4 sanity bound, normalizes the interpolated quaternion, and keeps the original 1e-6 orthogonality/determinant limits. Pose keys, framing, timing, mesh, materials and the shared prop interpolation routine remain unchanged. Errors now report the actual matrix values. This is a numerical proper-rotation correction, not a visual style change.

## Evidence and scope

The accompanying pure Python audit reconstructs the pinned C interpolation with float32 operations plus SciPy key conversion. Twenty integer S03/S05 samples were inspected. It predicts the old failure at frames 64 and 65 and a maximum corrected orthogonality error 3.5762786865234375e-7 and determinant error 4.76837158203125e-7. It is not native Mathutils execution. Native recovery is required.

Recovery branches from the exact H tree, commit 32db8c57e7504fdb5ba210d3fb77ad794262f3d9. Only the phone wrapper, recovery request, branch allowlist and evidence files differ. Render only the missing frames 64–79, as two chunks of eight, at the original H profile: 540×960, Cycles24,24FPS. Later P visual candidates are not mixed into this baseline recovery. All H successful frames remain preserved. A combined H diagnostic must identify both immutable producers explicitly; it must not claim one unchanged source or final quality.

No local Blender execution or rendering. No visual, motion, whole-environment or final acceptance is granted by this evidence.
