# Rear glazing: bounded transmission candidate

Status: source partition verified; not integrated or rendered yet. This is not a visual or motion pass.

The private exact-frame F500 comparison against the H2 native PNG shows a dark blue/black source rear window, while the native rear window is light grey and reveals the rear seats strongly. This observation alone does not separate reflected sky from transmitted cabin light. Source and native camera/seat geometry also differ.

The existing thin-sheet shader transmits RGB `(0.88, 0.92, 0.95)`. The new helper tests `(0.25, 0.30, 0.34)` on the original rear windscreen and two rear quarter panes only. Those coefficients are an inferred moderate privacy tint, not recovered physical measurements. Fresnel reflection, reflection roughness, IOR and the previously fixed backface compensation stay unchanged. The candidate does not reduce world or sun intensity, alter exposure, hide geometry, or modify front glass and lamp covers.

The locked original mesh contains 421 vertices and 605 triangles. The established open driver-window operation removes 29 vertices and 36 triangles, leaving 392/569. Complete connected rear islands contain 107 vertices and 132 triangles: rear windscreen 53/68, driver quarter 26/32, passenger quarter 28/32. Their original vertices, topology, normals, UVs and all other material assignments remain protected.

`audit_source_partition.py` verifies the source asset hash, complete island partition and exclusion of front glass/lamp islands. Its approximate F500 geometric Fresnel diagnostic has median reflection coefficients about 0.075 on the rear windscreen, 0.162 on the driver quarter and 0.247 on the passenger quarter. These are unweighted triangle values without image visibility; they are not measured native reflection energy. Darker transmission cannot remove the remaining physical reflection term.

## Next native check

Integrate the helper only in a fresh clean-car scene after the ordinary vehicle build. Use F329 and F500: F329 can be compared with the current I still with its identical coastal world, and F500 checks the city rear view. Check the complete car, the rim/edge reflections, rear-seat visibility, lamps and camera cuts, then review the affected motion. If transmission reduction leaves a grey reflection veil, inspect the actual reflected world field instead of repeatedly darkening the glass.

No source video pixel or crop is introduced into the render assets. The source-containing crop remains private analysis.
