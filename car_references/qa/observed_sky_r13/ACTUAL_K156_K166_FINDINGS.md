# K156 / K166: same boundary regression confirmed

Both additional native images from run49236129621, commit947b0721642c9a1c419a65a53c230f2a27ae153a and plan441a4a86914da6eca5c88f282bfeeabfc2c3a7380cc1c26d4fa782530f938f15 were downloaded selectively and actually viewed beside their exact source and immutable F baseline. Archive API SHA256/ZIP CRC, PNG-to-frame receipt, source commit/plan and native packed/reopened scene receipts pass. Their camera and car states are exactly equal to F.

The top/side sky bands occur at156 and166 as well as181. Their screen-space shape changes with the camera's traversal of the fixed support, which is a motion risk even before a full-speed clip. The source sky contains no such frame-shaped illumination boundary. These images therefore confirm the structural inward-feather rejection. No static or motion acceptance is claimed.

The fixed foreground road patch remains closer to F than the rejected G replacement, but darkens further by4.84% at156 and3.40% at166. The source / F / K display luminance means are89.10 /45.95 /43.72 at156 and85.78 /47.69 /46.07 at166. Road appearance remains open; these are display-coded comparisons, not albedo or scene-linear illuminance measurements.

The pale neutral hood area becomes warmer/golden in both frames. The candidate improves one symptom while introducing an unacceptable visible boundary, so render success and smaller pale-mask area are insufficient acceptance criteria. Actor occlusion, front body shape, optical details and city geometry remain separate review items.

Exact PNGs are `5b8f52d27b7a73fb5a9821fba0531579bcc9c17a3c51f1ed14d8a9c7c7a25aed` for156 and `f5e09a6b15f24daa814941361f36f76e722fe4ee3449c3d82fa9ecfbb0f503ea` for166. `ACTUAL_K156_K166_REVIEW.json` preserves their complete small numerical/receipt review. Private comparison boards containing source pixels remain outside the public repository. No Blender was executed locally.
