# S15 absolute-camera investigation — rejected production fits

## Decision

No new absolute campus camera, lens distortion, car scale, or campus world geometry was applied by this investigation. Production remains on `campus_relative_motion.py`. Its F285 anchor is itself a candidate, not a user-approved world lock. The unresolved absolute discrepancy is retained as a P1; lack of an accepted solution is not a pass.

Root and the camera agent agreed to preserve the evidenced current poses for a bounded **static multi-angle model** canary instead of forcing an uncertain optics-only fit into production. The model correction is in `front_intake_geometry.py`; it is independent of these rejected fits.

## Evidence

Reference279–290 was inspected at exactF/24 through Video Tool; native A F279/F285/F290 receipts and images were also inspected. At F290 the near fog is already close: native≈(303.94,849.48) at720-wide, source≈(301–306,847–849). The near and far halos, glass, and roof do not share the same residual. Several inherited “ring-center” tracks were patch centers, not proven optical centers. The far fog is partially obscured. All manually estimated centers retain uncertainty.

Four windshield corners were taken from the exact GLB windshield island, not a body bounding box:

| Corner | Car-local metres |
|---|---|
| Top far | (−0.501097,−0.225500,1.279437) |
| Top near | (+0.501097,−0.225500,1.279437) |
| Bottom far | (−0.700367,−0.854767,0.884190) |
| Bottom near | (+0.709979,−0.844496,0.884628) |

The inherited sourceF290 glass observations were TL(388,908),TR(569,908),BL(291,980),BR(581,986) at1080×1920. Their semantic correspondences still need native multi-angle verification. The straight source pole nearx534–535 appears close to vertical overy580–900; a curved tower outline is not a valid straight vertical constraint. No exact real-world campus identity or metric building dimensions were established.

## Rejected or unselected hypotheses

| Hypothesis | Numeric behavior | Why it was not applied |
|---|---|---|
|18mm optics-only pose | Car-camera height≈2.43–2.62m; thinner projected intake | Glass/roof move about150–210pixels above reference. The fit solves the wrong subset. |
| Free lens +7car pins | Lens≈11.6–12.2mm; roll≈0.023–0.053rad; RMS≈5.7–6.6pixels | Pin centers and world-line evidence are insufficient to justify such a large FOV change. |
|18mm +7car pins | Height≈1.50m; roll≈0.025rad; RMS≈8.65pixels | Near lower glass remains≈21pixels off; inferred roof/base alignment differs≈1.7m in worldXY if treated as one vertical corner. That architectural correspondence is unproven. |
| Three-frame joint world/camera fit |18mm, F285height≈1.539m, roll≈0.0266rad, shift_y≈−0.1196 | Lower-glass residual remains≈21.8pixels. World points are reconstructed from uncertain reference correspondences; it is not independent validation. |
| Alternative14/16mm joint fits | Numerically plausible car residuals | Same ambiguity. Not evidence of a recovered physical camera. |
| Radial projection family | Fitted projection parameter≈0.35–0.56 can reduce car residuals | No corroborating multi-line optical-distortion evidence. No compositor distortion is applied. |

The old all-campus-pin fit inherited world coordinates generated from the old camera. Treating these as independent measurements overconstrains the problem in favor of the old camera. One rejected version also drove vehicleYtranslation to its0.8m bound. None of this authorizes lifting, scaling or tilting the car away from its wheel contacts.

## Preserved research

`qa/s15_camera_r12_rejected/` contains four diagnostic scripts and four full result JSONs. They are records of rejected or unselected hypotheses, not alternate production modules. Source video SHA256 is `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`; GLB SHA256 is `8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e`.

These scripts refer only to the authorized project scratch inputs from the investigation. They do not fetch external private data and are not automatically executed by production. Further absolute calibration should resume only with additional independent constraints, such as verified native source landmarks and consistent building/pole lines across several frames. Repeating the same free pin fits is not progress.
