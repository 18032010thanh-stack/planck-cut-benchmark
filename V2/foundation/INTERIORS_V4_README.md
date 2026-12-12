# Selected interior module for the single V2 film

The current `interiors_v3.py` contains the selected V4 implementation. Its filename and group API remain stable for the scene adapter. SHA-256: `72eb64343084ea0116fa85b7fa1d9e931b0c62cf78dfc785af394f00615fe672`.

The R03 source is retained in `source_checkpoints`. `INTERIORS_V3_ASSETS.blend` remains an R03 diagnostic asset export; it is not a V4 final file. Rebuild the final packed scene from the selected module and the cache below.

## Runtime inputs

The selected source set contains eleven CC0 models: rumpled-single-bed, office-desk, desktop-monitor, office-chair, bookshelf-speaker, smartphone, lying-book-stack, potted-houseplant, power-rack, weight-bench and dumbbell-rack. Exact source metadata is embedded as `SOURCE` and copied to `INTERIOR_V4_SELECTED_SOURCES.json`. Runtime import paths are `V2/assets/decoded/<slug>.glb`. The module does not depend on the old film's 42-asset lock.

The required derived cloth cache is `derived_assets/bed_duvet_simulation_v4.npz`, 67,108 bytes, SHA-256 `975def934d622f37956ea73e8f9dadad9edd0f451389a990e0d8fe0d265be720`. It contains a real 52-frame Blender cloth simulation, not a reference image. The editable source and simulation receipt are beside it. The build fits this geometry to the imported mattress, creates a continuous soft duvet surface, and preserves the low black platform and four observed pillows. No cloth simulation must be rerun during production rendering.

The teal monitor/phone wallpaper is generated from an original analytic folded-surface function, then packed as an image. It is an approximation to the reference's color and visual rhythm; no reference pixels or generated AI image are used.

## API and coordinates

`build_bed(col=None)`, `build_desk(col=None)` and `build_gym(col=None)` return `root`, `objects`, `anchors` and `source_models`. `build_interiors()` returns all three groups. The module adds no room, camera, world or lights.

Coordinates are metres, Z up, floor Z=0, and object fronts point toward -Y. The bed head is +Y. Root names remain `V3 BED ANCHOR`, `V3 DESK ANCHOR` and `V3 GYM ANCHOR`. Collections remain `INTERIOR_V3_BED`, `INTERIOR_V3_DESK` and `INTERIOR_V3_GYM`.

Desk anchors include the chair, monitor, phone and table. Gym anchors include cage, bench, dumbbell rack and optional wall pullup. The pullup bar must be placed against the actual wall by the scene adapter; its diagnostic local position is not a wall placement guarantee. To place the desk against the room's +X wall with the chair inside, rotate the desk root by -pi/2 around Z.

## Actual verification and scope

The selected bed's Blender probe is `interiors_v4_probe/frame_0555.png`. Its receipt records source hash `ce44f675…`; later edits affect chair shading/creases and explicit source metadata, not the selected bed geometry. It is not falsely labelled an exact whole-module freeze image.

The promoted module's exact Blender desk/chair probe is `interiors_v4_chair_verified/frame_0574.png`, with matching source snapshot and full SHA in its receipt. Chair cushions now have a smooth padded contour rather than the heavily wrinkled pillow edge. The arms have a restrained black surface. The chair remains an authored approximation to the reference's upholstery segmentation and arm-pad curvature.

These object-only probes use diagnostic cameras and lighting. Room composition, integrated lighting, continuity, animation and the complete video have not passed on this evidence. `INTERIORS_V4_RELEASE.json` binds the selected code, cache, observed images and limitations.
