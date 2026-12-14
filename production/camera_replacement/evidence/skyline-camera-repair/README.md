# Skyline cabin camera candidate, F246–265

Only the `magenta_coupe_anime_cabin` camera changes. The eye moves just inside the
windshield to(.18,−.60,1.10), with28.235493mm lens, target(−.499515,.133641,1.094568),
and−6.155307° roll. Geometry, glass/materials, clip planes and all control anchors stay exact.

The actual E05 camera crossed the front windshield before every sampled cabin/seat
ray, at0.24–0.51m. The candidate directly sees headrest, seatback and steering hub;
its inferred face-space ray reaches no surface until1.437m, beyond the1.007m target.
Nearest opaque surface is the dashboard at165.68mm. Upper-frame rays still exit
through the windshield, preserving an exterior background above the opening.

Wheel right edge435.00→434.28px; upper edge884.93→900.87px; lower edge1513.35→1505.72px.
Headrest center moves(862,826)→(833,876); seatback center moves(838,1178)→(834,1161).
The mirror moves upward and remains cropped on the right; its apparent size changes.

Apply only `skyline_camera_repair.patch`. The patch passed `git apply --check`.
One fixed-eye candidate was fitted and checked using cached E06 native geometry,
without rebuilding the world, drawing actors, rendering, or changing shared source.
Actual scoped-render review remains required.
