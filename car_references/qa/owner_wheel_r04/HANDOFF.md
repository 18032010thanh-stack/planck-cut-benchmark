# S12 source-complete library R04 and S01 routing handoff

## Runtime API

`owner_wheel_library_r04.get_pose_spec('V01_S12', frame)` returns an explicit state for all 13 frames234–246. The owner router selects it for S12 and retains the S11 implementation. The existing F241 curve factory remains byte-for-byte equivalent; the new library reuses it exactly at F241 and retains its lower leg/shoe through the late states.

S01 now routes to the peer-owned `owner_opening_library_r04.get_pose_spec('V01_S01', frame)` for all0–14. The retained direct S01 foundation functions are unchanged, so the peer's hash check remains valid. Its component transforms are already applied to curves; outer placement remains identity. No second head/camera transform is applied. The peer's own frozen files and manifest must be published with this router if not already in HEAD.

## Source decisions

The observed skull views are235,236,241,244. A uniform fit of the F241 head to the other views did not agree with the source, so the new views are explicit profile drawings. Inside each observed view, the independently fitted source head holds differ by at most0.12468canvas pixels at the tested probes. F234 is darker during the source fade; the source fade is not baked into the palette.

The source changes arms/hands at234/235,236,238,239,241,242,244. The initial F234 arms use a manually observed [12,5] offset from the initial F235 arm key; the upper joins lie beyond the right crop. The deep F236–238 near hand is a visible skin strip, with hidden fingers omitted. F239 reveals a different curl. F242 changes both wrist/hand contours while the head/body/leg hold. F244 raises the skull and straightens both sleeves; the late shoe remains held. These are source drawings and exposure decisions, not recovered metric bones.

Both actual detached-wheel surface bindings are mandatory every frame. F234–235 contain no visible shoes and make no ground contact claim. F236–240 use the observed cropped near sole segment [530,622], referenced to F236. F241–246 use the existing late near sole [486,625.5], with F242 source evidence. The other foot remains outside the image and is not claimed as support.

## Pure verification and limits

The full source library resolves633/633 native shot components and688 actor roles, including74 intentional absence components. Missing source states are zero. This counts drawings/contracts; it does not mean environment or actor production gates have passed.

S12 has257 contours across13frames,85 unique closed filled paths,zero sampled self-crossings,valid eye landmarks inside skin fills,and two declared hand contact bindings in every frame. The first two frames have no shoe groups. The existing S11 and F241 factories are unchanged. Both S01 routed curves and identity placement match the peer library at all15frames. Native support, full hand wrapping/occlusion, shoulder/wrist joins, AgX palette, anatomy and motion remain pending GitHub Blender review.

## Bounded native review scope

One actor canary batch should include235,236,238,239,241,242,244 to cover the distinct geometry/binding states; the full source interval234–246 should be included in the planned motion pass. F234 is checked in motion for the initial crop/hand offset and fade. Do not use parser or source-fit success as a contact or visual pass.
