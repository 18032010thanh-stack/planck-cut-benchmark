# Car R05 targeted normals release

Stable source: `hero_cars.py`, SHA-256 `7765a856a4436cba399ff6790a819e4f04f5a49a7814e1a1780bcd1faf95ae69`.

R05 changes only painted-body smoothing and custom corner normals after the existing R04 shape corrections. It does not subdivide, weld, relocate vertices, change UVs, alter colors or modify NSX. Independent fresh builds produced identical positions, topology and UV hashes for all 395 mesh objects. Custom normals were present after glTF import; the diagnosis is mixed source smoothing and normals invalidated by body deformation, not loss of normals at import.

The actual F489 probe uses exactly the same immutable room, camera, world and lights as the selected R04 rear-shell probe. The rear triangular shading patches are reduced and the side shoulder highlight is more continuous. Hard panel boundaries remain. This is selection of a targeted shading repair, not a pass for the car or complete scene. F516 has not been rendered under this source revision.

See `CAR_R05_RELEASE.json`, `BLENDER_PAINTED_NORMAL_AUDIT.json`, `NORMALS_R05_GEOMETRY_PRESERVATION.json`, and `integrated_r05_normals/RECEIPT.json`. The original R04 source is preserved under `source_checkpoints`.
