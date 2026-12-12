# Native opening motion: integration checkpoint

The active final remains V2. This module reuses the unchanged new `exteriors_v3` house geometry and the frozen E rear drawing. It does not restore any rejected V1 character or house model.

## Observed sequence and implementation

| Shot | Source observation | Native implementation |
| --- | --- | --- |
| S01, 1–11 | Empty plot at1; cottage emerges with compressed height at3; settles by7. | House-only scale and visibility keys. The road, trees, and camera remain stable. Scale at3 is90% in plan and68% in height; this is a visual reconstruction, not an original curve. |
| S03, 36–53 | Cottage at36; camera changes39–42; mansion underside appears from above at40 and drops across41; mansion is on the ground at42. The hero changes from a large cropped rear view to a smaller complete head. | Two physical houses. The mansion root is translated in Z, and its measured plinth bottom projects to.04H at40/.293H at41. Cottage visibility ends at41. Camera interpolates existing measured F7→F45 hypotheses. Existing small rear drawing is remapped with native root placement. |
| S05, 69–85 | Mansion holds69–70, then travels to the right in the picture while the modern house arrives from the left; facade settles by79. | Mansion lotX+24m, modern lotX0; native camera travels left during71–78. Both houses persist. A single road avoids coplanar duplicates. The source's exact metric camera trajectory is not recoverable uniquely. |

## Root hooks

- `build_opening_sequence(shot, frame)` builds and keys the complete shot, then evaluates `frame`.
- `opening_camera_spec(shot, frame)` returns `position`, `target`, `lens`, `status` for the existing per-frame camera baker.
- `opening_actor_placement(shot, frame)` returns the S03 `hero.source_bbox/canvas_bbox` override; it returns `None` for the other two shots. Merge this into `build_v3.character_placement` for36–53. This does not modify E source or the24/194/588 artwork.

The root owns lighting, final material assignments, camera-key persistence, source embedding, blur, captions, and audio. The old label 'whip at41' is contradicted by direct source40–42 inspection and must not drive a post effect.

## Evidence and limits

`NATIVE_KEY_CHECK.json` records the actual Blender4.3.2 no-render check. It builds real house geometry and authored rear characters and keys every shot frame. The diagnostic alone skips textured street context to avoid redundant RAM/render cost. No scene is saved by this check. This is a native construction/projection gate, not a visual pass or replay persistence test.

Actual integrated36/41/73 images are still required. The S05 path is a coherent spatial reconstruction; exact parallax and the motion blur must be reviewed in a clip. S01 subtle finite-ground drift remains below current reconstruction confidence; no claim of exact original camera recovery is made.
