# V02 R12 — paused read-only research checkpoint

This is preparation during V01 rendering, not the start of V02 environment production. V01 environment remains the active production gate. No V02 Blender source, asset selection, render, character drawing, or pass status was created.

## Existing documents read

`spec/r12/CHARACTER_AB_AND_V02_SPEC.md`, the handoff source map, and `spec/BASE_REUSE_AUDIT.md` were read before source viewing. They explicitly contain no observed V02 shot breakdown. Reuse remains conditional on actual silhouette, dimensions, camera, and rights; the V01 vehicle cannot be assigned to V02 from its availability alone.

## Source registration and metadata

- Private project input: `05_PRIVATE_INPUT/VIDEO_02_REFERENCE.mp4`.
- Video Tool source reference: `sediment://file_000000004ee08206ada3140bb61a597b`.
- Local ffprobe: 1080 × 1920, 24/1 FPS, 1086 video frames F0000–F1085, video duration 45.250000 s.
- AAC stereo, 44100 Hz, audio/container duration 45.325351 s, 1952 audio packets/frames reported by ffprobe. The audio tail must not be confused with an additional video frame.
- A 0–8 s audio request returned a sample block, but this reviewer runtime reported that audio input is unsupported. No perceptual audio or transcript claim is made.

## Windows actually inspected

Video Tool at 432-pixel short side, sparse 0.5 FPS:

| Window | Exact sampled times | Observed content only |
|---|---|---|
| 0–8 s | 0, 2, 4, 6 s | Opening white car has its hood open and engine-area smoke; orange/red hoodie male with phone in a daytime industrial urban road. Bridge trusses, city towers, billboards, road markings, curb and trees. Cut into a car with vivid magenta bucket seats; hoodie male shown in cabin. Close dashboard view includes analog gauges and a foot/pedal region. |
| 8–16 s | 8, 10, 12, 14 s | Pink exterior rear-wheel close-up; later cockpit with Toyota-emblem wheel, analog gauges, smartphone game, magenta seats. Light-brown-haired illustrated woman in white blouse, dark neck detail and reddish-brown skirt holds a phone and drink while in the right-hand driving position. Frontal cabin view includes the hoodie male behind/to the other side. |

The permanent yellow title is “THAT ONE FRIEND WHO DRIVES LIKE WE RESPAWN:”. Dialogue captions occur separately. Exact shot boundaries, car model, detailed seat arrangement, motion, actor timing, game timing, and audio remain unverified. Sparse samples must not be promoted into a shot registry.

## Immediate risks to carry forward after V01 gate

1. At least two distinct vehicle appearances occur in the observed opening: white hood-open car and pink Toyota-badged main cabin/exterior. Exact asset identity requires complete native source inspection; do not assume the V01 BMW or reuse its interior blindly.
2. Right-hand steering position, magenta bucket seats, dashboard gauge geometry, foot controls, and phone/drink contacts are integral to composition. Build a coherent cabin/contact basis before future actor integration.
3. The phone game is visible in close-up. Its original drawing/animation must be specified from action observations; no video frame is permitted as a render texture.
4. Native illustrated characters have materially different appearance. Preserve the A/A+B method, but do not reuse an incompatible V01 face or distort limbs into the new poses.
5. Camera motion, environment parallax, speedometer/tachometer, wheel rotation, steering, and body motion require time-synchronized analysis. These sparse samples cannot establish their trajectories.

Research paused by the production lead to prioritize actual V01 R12A car-front geometry/normal audit. Resume at 16 s, then revisit cuts and contact/action intervals adaptively. No video frames or audio were copied into the repository.
