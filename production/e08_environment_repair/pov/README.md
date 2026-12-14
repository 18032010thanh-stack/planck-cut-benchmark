# U10 driver POV: one bounded camera candidate

**Scope:** the held `driver_pov` camera, F167–193 inclusive (27 output frames).
Only one camera call changes. No production file was edited, no scene was
rendered, and no geometry, controls, vehicle motion, glass or lighting changes
are included. Root's separate glass fix is required for the actual visual check.

## Apply-ready candidate

`pov_camera.patch` replaces the current U10 call with:

```python
_camera_local(c,cars['hero'],
    (0.401083,-0.036466,1.212855),
    (0.696202,-0.915429,0.838249),
    24.595805,math.radians(-11.811228))
```

Relative to the prior eye `(0.39,0.21,1.12)`, the eye moves 24.65 cm forward,
9.29 cm up and 1.11 cm toward driver-left in car-local coordinates. Lens changes
from 27 mm to 24.60 mm. The look direction turns toward driver-left and adds
roll to restore the source's diagonal pillar and lower-right controls.

## Numeric evidence

Source measurements are approximate visual readings of original F167 at
6.916666667 s, viewed through the video tool at 1080×1920. They are not an exact
calibration. Native points use the current actual steering, windshield and
dashboard geometry.

| Landmark, pixels | Source estimate | Baseline projection | Candidate projection |
| --- | --- | --- | --- |
| Wheel badge center | (840,1340) | (491,983) | **(826,1360)** |
| Rim top / bottom | 912 / 1810 | 684 / 1319 | **860 / 1811** |
| Driver pillar foot | (480,940) | (294,819) | **(536,931)** |
| Driver pillar top | (−25,110) | (192,74) | **(22,88)** |
| Speedometer center | (890,1035) | (496,883) | **(783,1044)** |

The candidate rim extends beyond the right edge as in the source. Its full
projected extent is x401–1435, y860–1811. The source's left rim is partly obscured
by the hand, so no invented exact target was assigned to it.

**Remaining limits:** the rim top is approximately 52 pixels too high, the
pillar foot 56 pixels too far right, and the speedometer about 107 pixels left
of the source estimate. The fixed native wheel/cluster relationship prevents
matching every feature with this bounded camera fit. The side-mirror estimate
used for weak guidance is not an identified mesh landmark and must not be
read as verified mirror visibility. No claim of exact building/sign alignment
or visual acceptance is made.

## Non-render checks

- Current native scene was built and evaluated at F167 in Blender 4.3.2.
- Analytic projection includes the actual car grade and Blender's world-up
  camera tracking. Final maximum difference from `world_to_camera_view` is
  **0.00089 pixels** on the checked point set.
- Eight windshield rays were tested while explicitly skipping the thin
  vehicle glass, isolating camera/solid-geometry clearance from the confirmed
  separate glass shading bug. Seven reach city, street or sky without an
  interior solid blocker. The lower-right sample `(850,800)` reaches the
  hero's exterior body/hood after the pane; it does not reach cabin controls.
- `git apply --check` passed. The affected branch is static through F193;
  no camera animation or added motion is proposed.
- Final `blender_projection.json` records actual source commit and file SHAs.
  `projection.json` retains source targets and baseline/candidate values.

This is an implementation candidate for the next actual render, not a rendered
quality approval. Neither source pixels nor reference media are included in
the output implementation.
