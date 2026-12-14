# Complete printed plate support repair

AW first606 failed in `s24_other_debris_r19.apply_canary`, before the front/wheel helpers, saving or beauty. Its verified receipt is artifact16801687298 from run49375647979; the archive digest and full traceback stage are recorded in `PREFLIGHT.json`. Zero native frames were produced by that job.

The support solve used the old blank back at localZ−0.004, then appended the reverse blue band at−0.005 and country FONT at−0.006. At the unchanged flat602+ pose, the old solve predicts the newly appended band penetrates the actual pavement by0.975mm. The shared licensed-wheel vertex helper reads only MESH, so it would also miss the reverse FONT underside, predicted1.975mm below support.

The fix finalizes the same back print before settlement and measures every visible evaluated plate MESH and FONT vertex against the existing native ground BVH. It retains the25µm clearance and existing native minimum-gap bound[−2µm,1mm]. It changes only the plate's vertical support translation,2mm above the incomplete old solve in the flat602–622 interval. The camera, XY path, rotation, original dimensions/geometry/UV, materials, and inherited598–602 vertical bridge are unchanged. Added back print inherits the original band's visibility instead of becoming visible before the original plate.

Receipts now identify the actual closest child/vertex, its world coordinate, actual supporting surface and height, all evaluated child counts, and before/after support translation. Converted FONT geometry, materials and authored transforms are bound before and after mapping and in save/reopen verification. Original mesh witnesses and protected-world checks remain in place. Foreground wheel and front assembly remain excluded from this helper's ownership.

Pure validation reproduced the exact omitted-band failure and the2mm correction, checked769 samples598–622 against the fixed slab footprint, checked construction-before-solve ordering and unchanged source functions, and rejected6 malformed/relaxed support cases. No Blender was executed locally.

The inherited landing is still an authored path: the602 support branch contains a3.975mm positional correction and the600–602 descending root velocity reaches3.804m/s before the rest branch. This repair does not claim a force simulation, new landing trajectory, motion acceptance, or visual acceptance. The original authored boundary needs continuous native review; it is not hidden by a relaxed guard. Native evaluated FONT topology, exact BVH clearance, packed/reopened persistence, front/plate occlusion and appearance remain pending the next GitHub canary.

This new freeze supersedes only the other-debris helper entry in historical R19/R20 manifests. Those histories and failed AW receipts remain unchanged. No request, workflow or ordinary production activation is edited here.
