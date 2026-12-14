# Actual G181: reject the full upper-sky replacement

The native G181 image suppresses the broad pale hood reflection but makes the road, facades and car front visibly too dark and yellow. This candidate does not pass ENV quality. The source also contains a gray reflection on the hood; simply eliminating a pale area is not the target.

Run **49232110720**, frame **181 / 7.541667 s**, is the transport replay of G run49227830604. The lineage receipt binds all original tracked paths, modes and blobs to **5328090b3fd387ef1c63c1fd4a5d680e661d8d30**; replay commit **c76329792c97a6b1aa525db95a4d6fbc67b95656** adds only the replay workflow. PNG SHA256 is **494470aad1d2cb0a2cdbd1c0b3fde962416b67967edfca7905ac90596ebdc208**. Both downloaded ZIP digests and CRCs pass, PNG matches the job/frame receipts, and all15 packed-image payloads and decoded pixels match after native reopen. No `.blend` was downloaded or executed locally.

The output uses the frozen F camera21.5009098 mm, retained paint D and G helper67e06fd9… . Its720×1280 image and26 native component EXRs come from the same32-sample Cycles render. The EXR decoder and component contract pass; this is technical provenance only.

| Fixed road patch at720×1280, x200:420/y1000:1180 | Median encoded RGB | Median encoded Y |
|---|---:|---:|
| Exact source F181 |139,84,53|93.7448|
| D181, old camera and prior physical field |69,54,41|56.2504|
| G181, F camera and full upper replacement |30,13,1|15.7478|

The rectangle samples different world points after the camera change. D→G is therefore **not an isolated world-only image comparison**. F181 with the same camera and prior world is still unavailable. The large mismatch against the source is sufficient to reject G without attributing every changed pixel to its world field.

Native G road-deck AOVs contain326,046 proxy pixels. Their median DiffuseColor is approximately(.10681,.04781,.01928) scene-linear and median Combined Y is.016684. The road material settings match D after normalizing only three runner-root resource paths. Thus no road-albedo correction was smuggled into this canary. The matched native hood core has5,436 pixels, mean pre-glare Y.071839, glossy energy fraction.73309 and world-light fraction.99579. Zero pixels satisfy the old high-Y/low-chroma diagnostic threshold; this is **not a similarity metric** and does not constitute a pass.

The next bounded candidate keeps the ten measured RGB values, reanchors their elevations to F166 and restricts correction to a fixed union of five world-space view frusta. Outside that support it retains the prior physical field exactly. It must feed one field to camera and all physical rays. SUN, paint, road, exposure and geometry stay fixed for the next causal check. Static source comparison and contiguous144–185 motion remain required.

Machine-readable receipts, hashes and limitations: `ACTUAL_G181_REVIEW.json`. Original-video comparison boards remain private outside the repository.
