# S24 front shell: semantic initialization and one free-flight trial

## Concrete root cause

The previous contour fits confused which edge of the actual hood was visible. The reference rear vent lies mostly vertically on the image-left side at590–594; the native historical H geometry places it along the upper edge at590/592. The central kidney front enters the reference from the right at596/598. An outer convex envelope cannot determine this identity, and it fills the actual rear concavity and openings.

The new analysis uses two native rear-tip vertices (Object12 indices1267 and1309) and the approximate centre of the real rear-vent cap. The latter is a geometric inference from the actual20-edge opening, not a separately recovered vertex. Source593 measurements are upper rear tip(606,145)±15px, lower rear tip(677,559)±9px, and lower vent-cap centre(784,484)±8px. The source video is decoded at exact zero-based24fps indices; all additional591–598/606 frames used in this pass match the existing PNGs byte-for-byte in decoded RGB.

A finite three-point pose calculation gives four branches. Lupper_1 has the most useful independent vent/outline agreement: COM approximately(2.9383,1.5188,2.3549)m and XYZ rotation(29.638°,25.268°,80.617°). Other branches expose clearly different boundaries. This is a candidate initialization with uncertainty, not an accepted native pose. No native render was requested merely to view it.

A separate caution is necessary at594: the apparent upper point near y375 is an intersection with the title mask, not a recoverable physical rear corner. It was not promoted to a vertex correspondence. The original source emblem at598/606 confirms the nose identity, but the older hand-authored BADGE proxy is not an exact feature of the locked model.

## One changed physical method, rejected

The single new trial keeps metric geometry and the current fixed camera. It combines one gravity9.81m/s² COM path with free rigid tumbling. Inertia comes from analytical integration over the exact6,105 triangle surfaces, under a declared uniform areal-density assumption. Actual sheet thickness, trim mass and component densities are unknown. Screen time equal to physical time is a working assumption, not measured playback metadata. The earlier573 same-hood constraint is suspended while independent full-door geometry is checked.

The integrator conserves kinetic energy to relative3.06e−10 and world angular momentum to3.26e−9 over587–598. These verify its mathematics, not visual quality. Named-feature residuals remain too large:43–77px at592,62–130px at593, and up to78.2px on the598 kidney bounds. Held-out589/591/595/597 also retain visible silhouette/phase errors. The candidate is rejected before production or native rendering. One bounded run took8.64seconds; no repeated tuning of this objective follows.

This failure does not prove every torque-free solution impossible. It establishes that this initializer/objective did not meet its named-feature tolerances, despite conserved dynamics. Preserve the correct semantic observation and exact geometry evidence, resolve the573 door/hood identity, and change the remaining method only from concrete evidence. Current native K/L and cabin results remain the review priority.

No source image, derived image texture, AI image, local Blender render, production mutation or similarity percentage is part of this report. Private comparison and projection boards stay outside the repository.
