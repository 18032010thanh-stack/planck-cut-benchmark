# S11/S12 residual reflection: analytic light contribution probe

**Candidate only. No native render or quality acceptance yet.**

Actual R12D frames219/226/232 retain a bright strip across the windshield and an excessive hood highlight. The source F226 does not contain a comparable strip. The improved ceiling-fixture silhouettes and camera anchor are preserved. The prior native-source mirror-ray calculation identified the middle practical as the only fixture intersecting ideal windshield reflections; narrowing it reduced its area footprint, but did not remove the visible highlight.

The current fixture has two representations: a visible emissive mesh (Principled emission strength3.2) and an analytic Area at the same aperture, offset below it. The middle Area remains110W while its width is only0.091055m and length2.561035m. Its nominal Lambertian power divided by pi times area is about150 radiometric units. This is not directly equivalent to a rendered pixel or RGB emission, but it exposes a substantial mismatch between the visible luminous surface and its lighting proxy. The Blender4.3 manual confirms that Area power is radiant watts distributed across the emitter; consumer electrical watts are not equivalent.

The scoped probe keeps every material, mesh, transform, colour, power, shadow and camera unchanged. Only the six analytic practicals and the explicitly authored diffuse ceiling-return proxy stop contributing to glossy/transmission rays. The original luminous diffuser meshes remain emissive and visible to those paths, so the glass still reflects the real room, fixtures, window and geometry. The window itself and its spill light remain unchanged. There is no global disabling of glass reflection and no roughness or dust edit that could conceal the cause.

This is an explicit artistic separation of diffuse fill from visible emission, not a claim of exact physical luminaire reconstruction. The source's aged glass/paint may still require a material correction. Native226/232 must establish whether the strip diminishes while the readable cracks, cabin, hood and room remain plausible;242 checks the other garage angle. If the expected contribution change fails, inspect actual native light-path behaviour and glass response instead of repeatedly moving correctly positioned fixtures.

The fixture poses, width fit and actual R12D receipts are the project evidence. Official implementation references:

- https://docs.blender.org/manual/en/4.3/render/lights/light_object.html
- https://docs.blender.org/api/4.3/bpy.types.Object.html

All new code executes only on GitHub. Local checks are syntax, scoped import and arithmetic checks. The numeric radiance proxy is not a rendered-light prediction, similarity score, or scene PASS.
