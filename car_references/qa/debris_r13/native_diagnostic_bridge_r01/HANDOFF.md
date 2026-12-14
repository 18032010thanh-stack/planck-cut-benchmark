# R04 native rigid-shell diagnostic bridge

The original licensed hood/kidney candidate is preserved in U, with the narrow float32 camera-lens encoding amendment. It still fails the pre-contact force audit and some held-out contours. This bridge makes it reviewable in actual Blender on GitHub, without treating a still image as accepted motion.

The explicit request field is `s24_front_shell_diagnostic_frames`. Only saved `env_canary` frames592/593/596/598/606 are allowed. The first batch uses592/593/596/606. Ordinary frames do not invoke the adapter. Both video assemblers reject this request and the existing `pose_diagnostic_only` metadata; there is no route to final assembly from these snapshots.

After the ordinary S24 base scene is built, `infra/front_shell_diagnostic_r04.apply_diagnostic()` applies the fixed rigid pose to the existing source fragment. It changes no camera, mesh shape/scale, other fragment, world geometry or atmospheric setting. The current V atmosphere remains the base, so any atmospheric difference from old I594 cannot be attributed to this pose adapter. The real front anchor and interaction metadata are refreshed. The existing front/plate occlusion witness is regenerated after598.

Before saving, the bridge records actual source vertex/topology hashes, native world matrices, camera values, material bindings, lowest vertex, and genuine sidewalk BVH contact where the contact phase is active. After actual save/reopen it independently reads and compares that witness, without reapplying the pose. The generic packed resources and scene signature remain required. This is a source/geometry/persistence proof, not a physical-motion pass or a claim to have measured real film masses.

The requested native views test592 held-out timing,593 corrected semantic orientation,596 unresolved front-side shape, and606 stable actual support. Original footage and source-containing comparison boards stay private. Preserve the previous candidate and its failed force results; do not widen source uncertainty to label the stills accepted. After reviewing them, resolve the remaining motion/shape cause before a long sequence is dispatched.
