# Pickup soot refinement — independent sheet candidate

Prepared from the actual `identity_02` sheet and the previously inspected source F454. The actual sheet's opaque angular polygons read as separate flat patches. The source burn reads as irregular, grainy shading. This is one bounded native2D candidate addressing that difference.

Apply `identity_soot.patch`. It modifies only the pickup's soot branches in `uphill_identity_drawings_candidate.py`, adds `uphill_soot_material.py`, and makes `identity_preview.py` assign those materials to soot-tagged objects. No shared file was changed by this preparation.

## What changes

- Forehead/cheek, cap-band and jersey/sleeve deposits use curved authored coverage masks in place of the largest sawtooth contours.
- Fixed native Noise Texture fields provide broad deposit variation and approximately1–3 px grain at this sheet scale. Color ramps supply charcoal/brown/gray/green variation appropriate to each substrate.
- Porous transparent/emission mixes reveal the existing skin, cap and garment artwork beneath the deposits. Generated coordinates are flattened to2D; there is no time input, animated seed or texture sliding between copies of a drawing.
- Worn glasses receive a grainy opaque haze inside the existing lens contours. Their white frame geometry stays sharp. The removed glasses retain sparse porous grime and open lens space.

The helper replaces only five reserved soot fill tags on objects explicitly drawn with `soot=True`. It does not change the shared meshink recorder or its material factory. The clean pickup, girl and passenger drawings, expressions, eye/mouth contours, clothing silhouettes, controls, sheet placement, labels, camera and color management remain unchanged. No extra expression or acting loop is introduced.

## Concrete checks and limits

`STRUCTURE_CHECK.json` records the single no-render Blender check. Nine clean drawing call sequences are identical to the original. Six soot variants retain identical non-soot commands after masking out the changed deposits/lens fill: facial features, frame strokes, clothing and registrations are preserved. All five procedural materials instantiate successfully; the assignment changes no vertices or unrelated material slot. No Image Texture node or material animation is present.

This is **structure checked, visual review pending**. No local image, scene integration, actor animation, Master release or GitHub write was performed. The check constructs a material test quad and compares drawing commands; it does not claim that the finished sheet has been visually approved. The later single independent GitHub sheet render should judge deposit density, grain readability, and mask edges.

`candidate_source_sha256.json` supplies the four drawing/preview source hashes for a later independent request, including the new helper. The existing workflow also pins the request JSON's own SHA, so root must update that pin when deliberately preparing the next sheet request. No new request or workflow was activated here.

All new coverage paths and procedural nodes are authored native content. No raster mask, reference pixel, downloaded texture, image generation or copied source audio is used.
