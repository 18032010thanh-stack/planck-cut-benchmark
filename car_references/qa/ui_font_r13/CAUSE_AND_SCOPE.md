# Actual UI glyph fill defect and licensed outline repair

Actual R141 shows large missing regions in the lower leg of R and small false holes in z/other glyphs. The exact retained font rasterizes correctly with FreeType. Its R contains three overlapping contours, which normalize to two outer/hole contours with a nonzero fill operation. This matches Blender's documented historical limitation in filling self-intersecting/overlapping font outlines. It is a supported cause, pending confirmation in native 4.3.2 canaries, not a claim that moving the screen layer would fix it.

Primary sources:

- https://projects.blender.org/blender/blender/issues/42071
- https://projects.blender.org/blender/blender/pulls/152964
- https://fonttools.readthedocs.io/en/latest/ttLib/removeOverlaps.html

The candidate keeps the retained typeface design, exact advances/side bearings, kerning and UI object transforms, text size, layer depth, materials and camera. Only native font outlines are replaced by an OFL-licensed derivative with a distinct family name. No renderer upgrade or rasterized text is introduced. The original Montserrat font remains intact for unrelated uses.

The FontTools operation initially rounded seven unrelated glyph side bearings by one unit; the original metrics were restored explicitly. Advance widths never changed. FreeType coverage checks at 40/100/200 pixels have mean absolute coverage changes below 0.47/255 inside the union of glyph pixels. These are vector-preparation checks; Blender has not been run locally and native appearance has not passed.

Required native checks: 125/141 for the large listing UI, plus a visible S18 phone view. Check the R counter/leg, z/e/47, all remaining labels, geometry size/spacing, title ordering, native auxiliary-image pipeline and subsequent full motion. The already retained Photo label depth fix remains unchanged.
