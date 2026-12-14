# One mountable-curb feasibility candidate

This is an inactive, finite-geometry candidate and one declared C2 wheel
clearance envelope. It is not an accepted suspension simulation or a native
motion result. The frozen Z ground, original R15 camera/XY path, all licensed
vehicle meshes and the R02 damper helper are unchanged. No arch was cut and
no ordinary render hook was added.

## Source evidence and construction inference

The independent source-only read is
`INDEPENDENT_SOURCE_503_506_508_BOUNDARY_READ.json`. At F503 it identifies a
narrow dark boundary from approximately (255,1485) to (470,1860), separating
beige pavement and salmon/pink ground, with 10 px perpendicular uncertainty.
It does not reliably separate the top and toe or measure curb height. F506
and F508 are increasingly occluded. A 14 cm vertical concrete box was thus
an earlier scene inference, not an independently recovered source object.

The one replacement profile keeps a 14 cm upper pavement height for this
comparison. Its fixed shoulder is X=1.085 m, toe X=0.735 m, ramp width 35 cm,
upper beige strip width 20 cm and concrete bottom Z=-0.035 m. The first and
last 7 cm of the ramp round smoothly; the middle slope is 0.5, or 26.565°.
The analytic height is C2 at the toe, both slope joins and shoulder. This
regularity concerns the concrete construction profile, not the contact
envelope of a rotating triangulated tire.

The finite mesh has 140 ramp intervals, a maximum height approximation
error of 8.36 micrometres, two incident faces per edge, outward winding and
positive volume 3.049375 m³ over Y=-20 to22.5 m. Road must end at its actual
toe during a native installation; an underlying invisible road floor is
explicitly prohibited. The exported geometry is only the straight section
needed for this bounded assessment, not a completed city junction adapter.

To preserve the observed beige/salmon boundary at the shoulder, the ramp
uses a salmon/pink concrete-gutter material interpretation. This is an
explicit colour/construction inference. The actual toe projects 63–121 px
away from that joint and must remain visible as real surface geometry in
a native render. It is not hidden, alpha-masked or declared invisible.

The fixed upper-joint perpendicular residuals are:

| Frame | Residuals at the source samples | Measurement qualification |
| --- | --- | --- |
| 500 | -11.20, -9.71, +0.61 px | Earlier nonblind annotation, ±12 px X; equivalent perpendicular bound 10.53 px |
| 503 | +11.58, +1.68 px | Independent source-only segment, ±10 px perpendicular |

The most difficult points slightly exceed the respective bounds. These
are retained residuals. No frame-dependent curb or camera adjustment was
used to force them to zero. The source does not uniquely distinguish this
profile from a shallower pavement transition.

## Exact tire and support calculation

`audit_mountable_profile_r15.py` uses all 1,545 triangles of the exact locked
rear-left tire, its fixed +0.12 m track and unchanged spin. It clips every
source edge at every actual mesh-profile breakpoint. The maximum of
surface-height-minus-tire-Z over each resulting linear triangle patch gives
the exact minimum vertical clearance for that wheel pose. It does not use
a hub, bbox or deposited ribbon as a substitute for the tire surface.

The 481 samples span F500–515 at 1/32-frame spacing. The minimum lift first
becomes positive at F500.6875 and returns to zero after F509.34375. It is
6.28 mm at501, 62.25 mm at502, 114.74 mm at503, 139.72 mm at504, and
116.55 mm at508. The peak remains effectively 140 mm: a mountable ramp
softens entry but cannot remove the height of the upper pavement.

The raw exact minimum envelope still produces 137.12 m/s² in a finite
difference at the final contact switch near F509.34375. It also contains
small rotating-mesh facet fluctuations. That quantity is already measured
in the common physical clock τ=2.5(f-500)/24 and must not be divided again.
It is not used as an authored suspension path or labelled physically valid.

## One bounded C2 clearance envelope

The helper contains exactly one authored quintic-rise/plateau/quintic-fall
envelope: frame knots 500.20, 503.65, 507.00, 510.35; peak lift 141 mm.
It shares the existing physical clock and preserves F500 and F515 exactly.
Its checked maximum speed is 0.758 m/s and acceleration 6.684 m/s². It does
not penetrate the concrete at any of the 481 exact-source checks.

This curve is a conservative clearance candidate, not a spring/damper/tire
force solution. Its maximum positive tire/surface gap is 23.19 mm, and
114 sampled points exceed 5 mm. Those intervals are explicitly labelled
airborne or unloaded; the helper never converts them into support receipts
or smoke/deposit contact births. At F504 the gap is 1.284 mm; at F508 it is
1.730 mm. The candidate therefore supplies useful static wheel
heights for those two native checks while preserving the F515 anchor.

## Integration boundary

Pure APIs, from `video01.city_mountable_curb_profile_r15`:

- `finite_geometry()` returns a closed load-bearing concrete extrusion,
  material semantics and geometry hash.
- `actual_mesh_height(x)` evaluates that exact piecewise-planar top.
- `wheel_lift_state(frame)` returns the single C2 rear-left height,
  vertical velocity and acceleration in the existing physical clock.
- `contract()` declares all inferred dimensions and inactive limitations.

Do not directly apply the wheel height while leaving the car body and
suspension unchanged. The stock quarter lip already intersects at20 mm
relative jounce, as recorded in `ARCH_CLEARANCE_READONLY_R15.md`; the finite
added flare intersects at60 mm in that probe. A bounded chassis/relative
travel compromise and exact source-face clearance are still required.
The other three tire supports, damper mounts and any suspension joints
must be checked after that compromise is authored.

A native adapter must replace real road/curb/walk geometry consistently,
verify the highest structural surface at tire/contact points after reopen,
retain the existing pose/diagnostic gates, and emit contact-loss intervals
instead of spawning smoke or deposits on unsupported locations. The frozen
physical bridge and old road-box guard are not sufficient for this profile.

No profile variant, vehicle mesh cut, camera/path solver, native render or
GitHub mutation was performed by this bundle. Suggested next native views
remain F504 and F508 after the bounded chassis/arch question is resolved;
F515 remains an unchanged actor anchor. No visual or full-motion pass is
claimed.
