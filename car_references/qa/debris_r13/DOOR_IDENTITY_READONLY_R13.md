# Door identity through the S24 occlusion

**The early mirror-bearing door at572/573 can be identified locally. Its identity with the later red panel is not established by the visible frames.** This is a read-only check; no optimizer, pose change or extra debris was added. Thirteen inspected PNGs at 572–576, 578, 580, 582 and 586–590 were checked against exact zero-based decodes of the locked 24 fps reference. Their hashes and frame times are in DOOR_IDENTITY_READONLY_R13.json.

| Span | What remains visible | Identity conclusion |
|---|---|---|
|572→573|Distinctive black mirror housing, short neck and long pale inner-door trim; mirror centre moves roughly(915,170)→(450,145), uncertainty about20px.|Strong local same-assembly evidence. These approximate witnesses are not rigid pose fits.|
|573→574|A hazy red face and dark underside remain in the upper-left, partly obscured by the title/dust.|Association is plausible, but the mirror/neck or another unique landmark is no longer recoverable. Colour and adjacency are insufficient to make this a hard identity constraint.|
|575→578|A small edge-on brown/red fragment is low-left, then farther right/up.|No unique landmark securely links it to the early door or the later panel. Its apparent reversal does not prove a contact/bounce.|
|586→590|The red panel behind the actor on image-right retains its exposed upper lip, right tip and dark lower band across the five frames.|Strong local tracking of this late panel, but its left/attachment region is occluded; the early-to-late identity remains inferred.|

F573 also shows another separate-looking red region entering the lower-right boundary while the mirror-bearing assembly is visible above the title. This makes red-pixel extents especially unsafe as an identity label. The observation does not assign a new production object.

Use the mirror/neck as the early landmark and the exposed late lip/tip as a local late landmark. Do not equate their bounding-box centres, which shift under cropping, rotation and occlusion. This sparse inspection did not establish a continuously identifiable point across 574–585; it is not proof that the groups are different objects or a completed all-frame feature track. A single hard path linking the two observation groups would silently assume identity and could force an unsupported velocity reversal. Keep that link uncertain and preserve production until evidence supports a bounded physical revision.

Private reference images remain outside the repository. No cross-gap identity pass, native appearance pass or motion pass is claimed.
