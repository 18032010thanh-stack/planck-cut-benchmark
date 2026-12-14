# Confirmed two-sided thin-pane Fresnel defect

Status: ray/node/math diagnosis only; no source edits or rendering.

## Cause

The actual E06 hero, pickup and Skyline glass materials use the same graph:
Transparent BSDF in Mix Shader input1, a fully metallic Principled BSDF in input2,
and a Fresnel node with constant IOR1.46 controlling the mix. Principled transmission
is0 and roughness0.035. The Fresnel normal input is unconnected.

Blender4.3.0 Cycles reciprocates the Fresnel IOR on a back-facing hit. Its dielectric
calculation returns1 when eta²−1+cos²(theta)≤0. With constant IOR1.46, backfaces
therefore use eta≈0.68493 and enter total internal reflection above43.2302°. That is
inappropriate for the modeled zero-thickness air-to-air panes, whose Transparent
branch does not bend or trace the ray through a glass volume.

## Actual F60 evidence

At pixel(700,825), the first hit is Hero.Glass Windshield at1.33704m, with outward
normal(0,−.555361,.831610), viewed from its backface at53.3701°. The current factor
is1.0, so straight transparency receives zero weight. Continuing that ray straight
hits no further opaque hero surface; reflecting it hits Glovebox. Other sampled
F60 window rays at48.44–58.74° also return1.0 and reflect toward floor/dashboard.

Pixels above approximatelyy720 really do hit the opaque roof, and(300,850) hits
Driver.Back. Those composition obstructions coexist with the material defect.
Correcting the glass restores a transmissive forward aperture but does not move
those surfaces. Exterior-world visibility was not rerendered.

## Smallest coherent graph correction

Retain the existing two shader branches, tint and roughness. Replace only the
constant Fresnel IOR input with:

    IOR_input = 1.46 + Backfacing * (1 / 1.46 - 1.46)

Add a Geometry node and a Math MULTIPLY_ADD node. Connect Geometry.Backfacing to
Math input0; set input1 to(1/1.46−1.46) and input2 to1.46; connect Math.Value to
Fresnel.IOR. Cycles then uses effective eta1.46 on either side of the pane.

Float32 evaluation verifies the compensated reciprocal returns exactly the same
representable eta1.4600000381469727 for front and back faces. This preserves the
existing front-face Fresnel law, unlike replacing it with a Schlick approximation.
At the measured F60 angles, reflection becomes4.92–7.68%, with the remainder
assigned to the existing tinted transparent branch. Grazing reflections remain.

## Prior camera repairs

F66: the historical top ray at81.62° was back-facing, returned1.0, and reflected
onto the roof. The22mm forward camera move was primarily a pane-avoidance
workaround and should be reevaluated after the global shader correction. Earlier
seat/wheel framing and steering-column clearance work remain useful. Even the
corrected physical Fresnel response remains44.14% at that grazing ray.

F246: the original headrest ray hits the windshield front face at0.47107m. Its
geometric angle is67.31° and the approximate reflection weight13.33%; eta>1 means
this ray cannot enter the TIR branch. Smooth shading can alter that percentage,
not its front-face classification. The latest camera repair also changes aperture
framing and preserves wheel/seat placement; it is not solely a TIR workaround.

F375: some upper-pane rays cross the same critical angle. For example(300,150)
returns1.0 and reflects onto Steering column. Its large gear/small-wheel composition
is a separate issue being handled by the composition agent.

## Source and evidence binding

A change to vehicles.py/material construction is global and changes the native
source closure. The previous camera/launch-only reuse proof does not establish
equality across that material change. A corrected source/audit binding is needed
before treating output as the new environment master.

Primary source files are saved alongside this report, with URLs and SHA256 values
in TWO_SIDED_GRAPH_MATH.json:

- https://github.com/blender/blender/blob/v4.3.0/intern/cycles/kernel/svm/fresnel.h
- https://github.com/blender/blender/blob/v4.3.0/intern/cycles/kernel/closure/bsdf_util.h

GLASS_RAY_DIAGNOSIS.json records actual node links, first hits, angles and reflected
versus straight ray destinations. TWO_SIDED_GRAPH_MATH.json evaluates the proposed
correction at those exact measured angles. No shader or camera was changed.
