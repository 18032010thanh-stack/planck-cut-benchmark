# R13 city: inactive road candidate and metric incompatibility handoff

## Decision and active state

**Do not activate the new traffic helper or apply the road patch yet.** The moderate-speed trial removes the observed van from the entire S22 view. Physical mesh/clock checks do not make that a valid reference reconstruction.

`location_city.py` and `city_facade_refinement.py` were restored byte-for-byte to the current Git baseline `947b0721642c9a1c419a65a53c230f2a27ae153a`. The original visible S22 van, H facades, ego/camera trajectory and smoke remain active. No GitHub commit, dispatch or local Blender execution was performed for this candidate. The new helpers have no caller in the active environment/location graph.

The inactive road-only patch is `CITY_WORLD_R13_ROAD_ONLY_CANDIDATE.patch`. It contains proposed changes to location, facade, environment and distance context. It **does not activate the traffic helper**. Applying it alone would still put the old van on the new sidewalk later in S23; therefore it must remain inactive until the joint camera/traffic/world issue is resolved. The earlier integration patch which activated traffic was removed to avoid accidental application.

## Most useful metric evidence

All values below are pure projections of the locked actual van mesh through the current production camera. These are not segmented measurements from rendered pixels. Source bounding boxes are manual 1080×1920 observations, with roughly 8 px uncertainty and explicit S22 occlusion. Full inputs and camera poses are in `CITY_R13_METRIC_INCOMPATIBILITY.json`; the companion audit has no optimizer.

| Frame | Source roof-to-lowest-tire height / width | Current old-Y-path mesh height / width | Native/source height / width |
|---|---:|---:|---:|
| 500 | 110 / 160 px | 154.95 / 213.96 px | 1.409 / 1.337 |
| 515 | 89 / 126 px | 107.22 / 134.66 px | 1.205 / 1.069 |
| 530 | 80 / 105 px | 74.16 / 86.13 px | 0.927 / 0.820 |

At F500 the height and width factors agree within **5.1%**. A near-uniform error in metric depth or camera height relative to the far road is therefore plausible at that frame. It is premature to identify timing or asset shape as the sole cause. Across the full interval, the current van also has wrong contact position and depth, so no one uniform scale factor has been established.

The proposed branch-tangent yaw adds a separate problem:

| Frame | Inactive branch-path height / width | Native/source height / width | Extra width factor beyond height |
|---|---:|---:|---:|
| 500 | 154.59 / 278.43 px | 1.405 / 1.740 | 1.238 |
| 515 | 135.36 / 231.93 px | 1.521 / 1.841 | 1.210 |
| 530 | 119.93 / 196.31 px | 1.499 / 1.870 | 1.247 |

The added 21–25% width factor means that the inferred branch travel/view direction should not become a fixed truth. A planted-row axis is a useful ground constraint, but it does not by itself prove the van's lane direction or the complete street topology.

At the same matched ground ray, a first-order F500 height reduction of 1.405 would correspond to effective camera height about 3.34 m instead of 2.378 m, or an equivalent far-road level about −0.96 m. This is **an algebraic depth diagnostic, not a fitted correction or evidence of a real slope**. A real road grade is allowed only when independently supported by curb/foot/building observations and connected into one physical world. Height and width factors must then be rechecked together. No ground grade, camera change or negative plant-root patch was applied.

### Exact active anchors

| Quantity | F475 | F500 |
|---|---|---|
| Current van root XYZ, m | (−8.3, 3.791302, 0) | (−8.3, −24.009972, 0) |
| Current van yaw | 0 rad | 0 rad |
| Camera XYZ, m | (1.846161, −0.139956, 1.509239) | (2.120450, 5.376361, 2.378234) |
| Camera target XYZ, m | (−1.145080, 0.089120, 1.055866) | (−0.439522, −4.250238, 1.497817) |
| Lens | 20.279802 mm | 45.295867 mm |
| Shift Y | −0.09197365 | 0 |
| Sensor | Vertical, 36 mm | Vertical, 36 mm |
| Source bbox | (654,578)–(1095,799), partly cropped/occluded | (414,830)–(574,940) |
| Projected active mesh bbox | (651.38,582.98)–(1109.79,789.98) | (634.04,787.46)–(848.00,942.41) |

Source F499→500 is an observed hard cut. No independent elapsed time has been established, and **no hidden time interval is active**.

### What timing does and does not establish

The current model moves the van 27.801 m from F475 to F500 in 1.041667 s: mean 26.689 m/s. The current S22 F475–483 model keys imply 20.472 m/s; those world positions depend on the present camera calibration and are not independent source speed measurements.

The tentative S23 contact-centroid fit puts F500 at (−5.0196, −24.8936, 0). The straight-line lower bound from the current F475 root is 28.872 m, requiring mean 27.717 m/s over the same source interval. Its separate S23 contact fit has speed about 7.935 m/s at F500 and average speeds 7.472 m/s over F500–515 and 6.546 m/s over F515–530. F483 to that same F500 position is already 22.106 m in 0.708333 s.

Conditionally keeping all those inferred endpoint positions/speeds would require at least 54.55 m/s² acceleration in an optimistic straight, one-dimensional accelerate/brake construction, with a 42.61 m/s peak. This bound diagnoses contradictory anchors; it is **not** a suggested animation. Constant 20 m/s travels only 20.833 m over F475–500 and cannot preserve both current endpoint positions. No further trajectory optimizer was run after the conflict was established.

The independent read-only source check is `VAN_S22_INDEPENDENT_READONLY_POINTS.json`:

- F475 and F479 tire-ground contacts are hidden by the ego roof/windshield.
- F483 front tire contact is approximately (16,814), uncertainty ±8 px.
- The same passenger-window corner is approximately (853,608), (468,607), (77,606) at F475/479/483, ±4 px. Pixel displacement alone does not determine world speed.
- The inferred F483 axle-midpoint ground proxy is explicitly not treated as an independently observed contact.

## Preserved road-only work

`city_street_junction_r13.py` supplies one camera-independent, connected, closed road mesh, with a level Z0 top and the unchanged native contact name `Sale road continuous surface`. The construction hypotheses are:

- 11.95 m incoming carriageway, near edge X=1.15 and opposite edge X=−10.8.
- Fixed 24.3907° turn; centreline radius 22.0489 m; measured three-palm row supplies the far branch axis.
- Real curb/sidewalk/parcel volumes and a positive-Y T junction, with no hidden support road or camera-facing plane.
- Preserved road maps/material refinement, original gutter and concrete-joint cues, double-yellow lane placement, and crosswalk.
- Three full licensed small palms with native sidewalk BVH support. Existing two full shadow-casting palms remain on valid support.
- Proposed relocation of three owner-side negative-Y trees that would otherwise fall inside the branch road; one fixed placement for every city shot.
- Proposed curb-mounted negative-Y signal from two source foot rays agreeing within 8.5 cm, and a corner relocation for the cross-street mast.
- A real thin grass layer stops before the cross street; no coplanar garden patch overlaps the new parcel.
- Existing H upper frontage, cream vertical strips and metric depths are preserved in the patch, then made consistent across S19–S24. The obsolete straight distant road extensions and duplicate garden ground are replaced by verified native surfaces, not silently retained under the new road.

The fixed-level road is one bounded candidate, not proof that all source street ground has the same elevation. Its T-junction continuation and north parcel are construction hypotheses requiring S24 holdouts.

### Pure geometry results

`CITY_JUNCTION_R13_GEOMETRY_AND_CONFLICTS.json` records 15/15 geometry checks:

- Road: 368 vertices, 366 faces, 91 top polygons; one connected watertight volume; no overlapping coplanar base-surface tops.
- Road geometry SHA256: `6397e47414da6d7bf306873945327ec01b5e8d6750b8c16eb1ad3d04d9af3be4`.
- Frozen ego swept tire patches and actual source body triangles below curb height +5 mm stay supported, minimum lateral clearance 0.2886 m over F475–533 at 1/8-frame sampling.
- A loose full-height rectangular ego box overhangs the curb by up to 0.1535 m around F505.75–509.75. The road was not widened to make that proxy pass. Actual low body/tire checks pass, while later added native pieces still need runtime collision review.
- Small-palm foot residual up to 8.67 px across F500/515/530; this is not a pixel match. Inferred canopy sizes remain native-review items.
- F475 opposite curb projects near y738 within the broad source y730–760 band, versus old y699. This is a soft manual cue, not a full world-calibration pass.
- H frontage and cream tower stay outside the new road; original ego/camera/smoke source hashes remain unchanged.

## Inactive traffic experiment retained for evidence

`city_traffic_motion_r13.py` uses one shared frame/24 clock, constant van speed8.5 m/s, a smooth fixed street turn, and per-wheel distance from each actual hub path. There is no time gap, special cut pose or separate hidden bridge. It is **unsuitable for activation under the current camera** because the van is wholly outside the left edge in F475/479/483.

The physical-only checks are 12/12, without any visual pass:

| Quantity | Van | Yaris |
|---|---:|---:|
| Speed | 8.5 m/s | 12.983–20.981 m/s |
| Max rear acceleration | 4.104 m/s², lateral | 5.849 m/s² |
| Max longitudinal acceleration magnitude | Numerical zero | 5.829 m/s² |
| Max lateral acceleration | 4.104 m/s² | 0.773 m/s² |
| Max root acceleration | 4.267 m/s² | 5.846 m/s² |
| Actual full source-hull minimum curb clearance | 0.347 m | 0.655 m |
| Minimum forward wheel speed | 8.174 m/s | 12.929 m/s |

The closest conservative ego/traffic footprint separation is 0.706 m, between the van and Yaris at F513.5. Wheel-phase derivative error is below 1e−9 m/s. Rear kinematic side-slip is numerically zero because heading follows the rear path; **this is not an assertion of exact tire no-slip**. The van retains its original anisotropic scale, and its elliptical tire shape needs native review. The existing 4.70 m inferred Yaris scale and its strong acceleration remain open.

## Native review gate and next bounded action

Before applying the road patch, jointly resolve camera metric depth/relative ground height, van view/heading, and cut staging while preserving the visible S22 van. Use exact F475/479/483 and F500/515/530 source content; do not substitute the old inferred world keys for source observations. Any cinematic time ellipsis must be coherent for the whole world and hero, with the original video/audio clock unchanged; none is currently installed.

Once a coherent candidate exists, the bounded native set is **F475/F500/F515/F530**, plus shared-world holdouts **F401/F606**. Use actual native source/material/road BVH/save-reopen guards. The complete F492–536 24 fps motion diagnostic remains independent and must be assessed before changing the frozen hero trajectory. Successful rendering alone is not visual acceptance.

The actual F508–511 board confirms the old black curb gap and wrong opposite-street direction are visible. The replacement closed curb/road topology addresses that structural defect. The four-frame board does not prove the new road, van or full departure motion accepted; new native motion and same-frame images are still required.

## Reproduction

From the repository root, without Blender:

```bash
python car_references/qa/departure_r13/audit_city_junction_r13.py DECODED_VAN_GLB E46_GLB
python car_references/qa/departure_r13/audit_city_traffic_r13.py DECODED_VAN_GLB PREPARED_YARIS_GLB
python car_references/qa/departure_r13/audit_city_metric_incompatibility_r13.py DECODED_VAN_GLB
git apply --check car_references/qa/departure_r13/CITY_WORLD_R13_ROAD_ONLY_CANDIDATE.patch
```

Known local locked inputs:

- `/workspace/scratch/3b41a2ea166a/production/car_references/assets/decoded/kei-van.glb`
- `/workspace/scratch/3b41a2ea166a/research/assets/road-bmw-m3-e46.glb`
- `/workspace/scratch/3b41a2ea166a/research/assets/prepared/yaris_2020_alacars_candidate.glb`

The freeze manifest lists exact artifact hashes and baseline source hashes. Source reference images and private comparison boards are not included in the public candidate patch.
