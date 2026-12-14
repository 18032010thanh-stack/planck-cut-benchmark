# S14 coupled camera and static world candidate

## R02 native transform repair

AA's F270/F273/F276 candidate failed its native transform guard before image
rendering. `AFFINE_PARENT_REPAIR_R02.md` and its JSON supersede only the R01
transform representation: retain all frozen camera/world parameters, but use
one data-free native parent per registered group to preserve nonuniform scale
followed by existing child rotation. The original 0.0002 matrix limit, source
data and palm support guards remain. Native image/motion acceptance is pending.

## Frozen scope

The one camera solve is retained exactly. No second car or camera fit was performed. Camera parameters relative to the unchanged car are X −0.2330986584 m, Y −9.7222904603 m, Z 1.2508004812 m, heading 0.0197117440 rad, pitch −0.0162383852 rad, roll −0.0002333384 rad and lens 70.4156783728 mm with a 36 mm vertical gate. The existing car/camera −0.18 m shot translation, wheel spin, contact, vehicle geometry and materials remain unchanged.

The native adapter calls the existing pinned `neon_architecture` builder once through a call-observing proxy, then applies 28 fixed object/group transforms. It retains actual mesh data, UVs, material slots, emitting fixture powers, the three global car/ground lights and world texture-coordinate anchor. All six licensed PWA trees retain their height, yaw and uniform scale. Shop/tower placements and architectural dimensions are explicitly inferred. There is no camera-following world, reference raster or new image asset.

## Exact integration

1. For S14's location build, call `neon_registered_context_r14.build_registered_context(common)` instead of `common.build_location('neon_street')`. Do this at the existing location-build stage, before lighting/camera/car creation. The existing `native_neon_architecture` receipt automatically contains the new `registered_context_r14` proof and marks original construction coordinates superseded.
2. In the S14 camera branch, keep `position=(0,-.18*u,0)` and `spin=.18*u/.3208`. Obtain `p=neon_registered_context_r14.camera_pose(frame)` and use `location`, `target`, `lens`, `roll`, `focus`, `shift_y`. The shared `_camera` helper supplies the existing portrait sensor and local optical-axis roll convention.
3. Replace the later S14 hard-coded 5 m DOF block with `receipt['neon_native_depth_of_field']=neon_registered_context_r14.configure_depth_of_field(cam)`. Merely setting the earlier `focus` variable is insufficient because the old later block overwrites it.

## Evidence and limits

The frozen camera diagnostic reduced outer-halo/fog coordinate RMS from 29.80 px to 1.11 px. Independent inner-halo maximum coordinate error is 2.98 px, and source270/source276 optical RMS is 2.51 / 2.72 px. Roof −13.58 px and splitter +12.63 px remain outside their 7 px source uncertainties. World registration does not repair these body residuals.

World authoring uses eleven F273 roof/sign/arch observations. F270/F276 independent source-patch holdouts give 0.255 / 0.385 px coordinate RMS, with minimum normalized correlation 0.917. These short, weak-parallax holdouts verify local screen stability; they do not establish unique scene depth or final architecture quality. F273 anchor placement is calibration, not independent validation.

The paired near-curb top/toe observations imply road-side X −1.15612 m and top Z 0.11786 m under this camera. Sample height spread is 0.01091 m. The single straight curb still has maximum 7.94 px edge residual against 4 px edge uncertainty; this remains open and was not refit. The same closed curb/slab meshes are transformed to meet road Z −0.01 m. Unseen pavement widths are inferred: a 6 m left promenade and a right plaza extending from X 8.2 to 34 m support the retained palm roots. All six exact-source trunk footprints have zero floor gaps and at least 0.452 m support margin in the pure check; native guards repeat these measurements after actual matrix evaluation.

The foreground PWA remains 6.2 m high. Its source trunk is clipped at the left image boundary; a narrow visible remnant is not treated as a measured full trunk diameter. Its visible foot extrema author a fixed root at approximately (−2.02560, 3.50289, 0.11786) m. Remaining tree identities/depths, far corridor bending and rear service wings are inference. Source-specific building detail, colors, foliage density and hidden street topology remain open.

The old 5 m focus would be stale after the dolly/lens change. The new physical focus is 8.52280 m, the harmonic mean of hood/eye depth proxies 7.59368 / 9.71098 m. At retained f/2 and seven blades, estimated defocus is about 1.91 px at both subject proxies and 14.98 px at 200 m. Actual native bokeh and foreground sharpness must decide acceptance.

## Native gate

Minimum canaries: exact frames 270 / 273 / 276, with current source references and side-by-side review. Inspect front car proportions, original mesh/UV preservation, facade occlusion and ground support, clipped foreground trunk, skyline scale, near curb, bokeh and transition continuity. The pure adapter check covers 105 central/shutter camera samples and matches the frozen basis within 1.12e−16. No local Blender or render was run. Native API execution, visual quality and motion remain pending. Do not claim acceptance from the preflight or successful rendering alone.
