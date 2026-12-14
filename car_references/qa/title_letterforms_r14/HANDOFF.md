# Authored title lettering for native verification

The actual S/L title bounds are already close to the reference, but the retained Luckiest Guy lettering is too rounded/slanted and carries about18 percent more black area in the reviewed title region. This change authors one literal title as structured native curve artwork. It does not claim to identify the source font or redistribute a source font binary.

The text is `SELLING YOUR FIRST CAR:`. Fourteen letter designs plus two colon blocks supply21 objects and five compound counters. Repeated letters share the same authored outline. Sparse source layout measurements place each glyph; individual outline vertices are explicit design approximations, not extracted raster contours. The source video, masks and pixel coordinates at contour density are not production inputs.

`video01/title_letterforms_r14.py` constructs cyclic 2D Bezier curves, small rounded corners and opposite winding for counters. `video01/overlay.py` retains the original yellow banner, transparent native Cycles32 render, Standard/sRGB and sharp post-beauty compositing. Only this exact title selects the new artwork; other titles retain the licensed Luckiest Guy fallback. Producer identity includes the new module hash so the existing cache is invalidated.

`audit_geometry.py` checks finite layout inside the banner, authored polygon/sample-curve intersections, opposite counter winding and counter containment. These checks address concrete fill risks and do not replace a Blender fill/appearance check. The first native canaries must inspect O/R/A counters, the unusual tall L/N, lower F/A, spacing and title edge stability. No Blender process was run locally. Native visual and motion acceptance remain open.
