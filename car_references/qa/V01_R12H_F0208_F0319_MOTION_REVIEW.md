# R12H F208–319 — direct source/native motion review

**Result: all 112 frames were inspected in order on the exact 24 FPS grid. The environment is not visually accepted.** The edit timing and broad object-motion sequence can be retained, while several large appearance and context differences remain. This review does not accept characters, audio, the entire film, or the later I–Q candidates.

## Evidence and scope

| Item | Identity |
| --- | --- |
| Native source commit | `32db8c57e7504fdb5ba210d3fb77ad794262f3d9` — R12H |
| GitHub run / attempt | `49174104829` / `1` |
| Immutable plan | `bb9e12eb267b15307c9cb43c04bb0f61f25f29bd92f965989e8f5183097ce245` |
| Comparison | `R12H_F0208_F0319_NATIVE_24FPS_COMPARISON.mp4`, source left, native right |
| Comparison SHA256 | `6d4cf3e7fc98fad5e6d31df0837003ad9cd0f084ae8c3d94e8b9a6710d371b8f` |
| Media | 2,381,227 bytes; 1080×960; 112 frames; 24/1 FPS; duration 4.6666667 s; no audio stream |
| Source video SHA256 | `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92` |
| Native frame evidence | Existing hash/decode-verified H index contains all 112 frames, each 540×960 and 24 samples |
| Later source comparison boundary | Q `6682b411b5e07eb15c18cf05691506623e4081b4`; compared read-only to H |

Semantic inspection used VideoTool directly on `sediment://file_000000005de882069a6da6fa6552e65c`. The dense pass requested every native frame at 24 FPS. F208–209 were viewed at 1080×960, F210–319 at a 540×480 presentation, with additional 1080×960 checks of F234/236/238 and F253/258. Every frame, including black transition frames, was actually displayed. The companion JSON records the complete coverage and the native frame hashes inherited from the verified H index. Comparison-local timestamp is `(frame−208)/24`; original-video timestamp is `frame/24`.

The 24 FPS grid preserves the exact temporal spacing; this is a dense visual comparison, not a frame-count-only test. Subpixel shading, final-resolution texture quality and fine motion blur cannot be accepted from this diagnostic resolution/sample count. F319 is the end of this assigned excerpt: S16 continues through F332, so its last 13 frames and its exit are outside this review. The source actors, their silhouettes/shadows and source watermark are excluded from environment defect judgments. Reference pixels remain QA evidence only.

## Continuous sequence findings

| Frames | Shot and observed sequence | What can be preserved | Open visual issue |
| --- | --- | --- | --- |
| 208–217 | S10 dirty-car close view; environment/car held while source actor changes expression | Hold duration and cut alignment; no visible environment texture popping in this interval | Large dirty-state palette, wear coverage and front-panel separation mismatch |
| 218 | Black with persistent title | Exact cut frame | No new timing defect observed |
| 219–232 | S11 garage repair; fade in, small continuous camera drift around the parked dirty car | Broad framing, continuous small drift and duration | Wrong dirty appearance, very strong windshield reflection, ceiling/floor response |
| 233 | Black with title | Exact cut frame | No new timing defect observed |
| 234–246 | S12 detached wheel enters from right, moves left in the source cadence, then holds around F241–246 | Direction, approximate travel and terminal hold; tire remains visually near the floor | Stripped wheel well is much darker/simpler; back wall and bare-metal appearance differ |
| 247–248 | Two black frames with title | Exact two-frame interval | No new timing defect observed |
| 249–261 | S13 low bridge view; car enters sideways, turns toward camera, smoke grows behind/outboard; fade out at end | Broad turn order and smoke onset; car remains readable through the wake | Missing bright foreground footprint and industrial facade; smaller/taller front read; extra fog-lamp hot spots |
| 262–263 | Two black frames with title | Exact two-frame interval | No new timing defect observed |
| 264–276 | S14 frontal neon-street hold; fade in and out | Stable camera/car hold and duration | Front-fascia proportions, weak halo response and environment colour/detail |
| 277–278 | Two black frames with title | Exact two-frame interval | No new timing defect observed |
| 279–290 | S15 campus hold with small continuous relative drift | Timing and lack of visible jump/pop in this interval | Broad white hood sheen, front contour, cooler/cleaner architecture and palm/cloud character |
| 291–292 | Two black frames with title | Exact two-frame interval | No new timing defect observed |
| 293–319 | First 27 frames of S16 coastal rear view; sun descends right/down, source sky progressively warms | Static parked-car/camera relation and sun's broad directional progression | Native sky washes out and cloud structure changes too weakly; rear sheen weakens the source silhouette |

These are preservation recommendations for timing and broad motion, not individual shot PASS decisions. The wheel's exact rolling contact and angular phase still require the existing contact/rolling measurements plus final actor interaction. No new camera/path rewrite is justified solely by the remaining car-front silhouette differences.

## Ranked defects and causal separation

### P1 — dirty-state reconstruction, F208–217 and F219–232

The source hood and bumper carry broad pale abraded areas with a coherent damaged-panel read. H keeps much more red hood, irregular grey speckle, an extremely broad dark opening beneath the hood/headlamp region and a comparatively intact polished lamp. The front grille bars, bumper openings and edge silhouettes also differ. This remains visible throughout the holds; it is not a single-frame lighting accident or actor-occlusion complaint.

Primary scope is `vehicle.py` damaged-panel/state functions and `dirty_paint_refinement.py`. Both files are byte-identical between H and Q. The later clean-only `front_intake_geometry.py` branch does not treat this state. Mall appearance/camera changes after H can alter ambient presentation, but do not establish that wear coverage or panel construction is corrected. First compare multiple dirty angles and inspect actual panel identity/seams; preserve chassis, wheel pivots, contacts and the already working timeline. Do not use a global clean-paint or camera adjustment to hide this discrepancy. The parent has assigned a separate dirty-state root-cause investigation after this review.

### P1 — S12 stripped mechanical state and visual separation, F234–246

At F234/236, the source clearly shows a pale formed inner panel, suspension detail and a small suspended dark rotor. H has a largely black wheel well, broad plain cross-members, very weak inner-panel texture and a dark rotor near the floor. The body/fender and floor are also less differentiated. At F241–246 the detached wheel occludes much of this area, so only reviewing the final hold would miss the defect.

`repair_state_refinement.py` already adapts source lining, shock, rotor and caliper and authors a formed-panel interpretation. It is unchanged H→Q. Therefore this review **does not conclude that those parts are absent from the scene**: the failure is their native visual expression, with geometry, surface normals/material assignment and local illumination still to be separated. The plain right wall also needs source-grounded context review in `garage_refinement.py`; actors hide some source area, so hidden architecture cannot be recovered uniquely. Preserve the detached tire/rim, existing floor/path witnesses and observed cadence while auditing the fixed mechanical assembly. Candidate emitter reconciliation preserves diffuse lighting and does not by itself demonstrate a remedy for this dark wheel-well read.

### P1 — S13 foreground and industrial context, F249–261

The source has a broad cool grey illuminated foreground and a tall, layered industrial facade on the left. H has a much darker foreground and a low black retaining shape. This dominates the low camera composition. A fixed-world diffuse footprint/context problem is better supported than an exposure change.

**Already addressed by later source candidates, not visually certified here:** R12I `bridge_lighting_refinement.py` restores the prior camera-side diffuse fill position/power while retaining its non-glossy transport; `bridge_context_refinement.py` builds the visible exterior facade and replaces the low retaining silhouette. The H smoke and motion modules are unchanged in Q. Recheck native F253/258 and all 13 S13 frames after those candidate changes; keep the current broad turning/smoke sequence until that evidence identifies a specific remaining trajectory error.

### P1 — clean front proportions across S13/S14/S15, F253–290

The frontal/near-frontal views consistently read as a larger, taller dark mouth with a thinner lower edge than the source. S14 is particularly clear: roof placement is broadly similar while the native bumper occupies more vertical space. S13 also reads somewhat narrower at the head-on end. These are multi-angle model/material residuals; forcing a lens or yaw change to remove one mouth discrepancy risks worsening the rest of the car/world.

The later clean-only intake retopology is a concrete candidate for part of this issue. Q native construction has passed F181 and F290 according to the received native-audit update; that verifies guards/API execution, not visual improvement. It does not certify every headlamp, kidney grille, bumper or splitter contour. Compare the new native beauty against source at the established multi-angle witnesses before any final clean-front decision.

### P1 — broad clean-body white sheen, especially F279–290

The campus hood and upper front carry a large white reflection that removes considerably more red than the source. Related sheen appears on the rear/roof edge in F293–319. Its persistence through small motion is a foundation-level appearance issue, not an isolated valid sun glint. H alone cannot assign the excess to coat, mesh normals, physical sky, specific light or compositor glow.

Keep this separate from the front contour. The frozen paint-component probe has now passed Q native API construction for F181/F290, but actual EXR captures and component energy analysis were still pending when this review was frozen. Do not reduce coat or exposure on the strength of the beauty image alone. Garage-specific duplicate emitter reflections are a different, more narrowly identified mechanism.

### P1 — S16 temporal sky readability, F293–319

The source sun visibly descends diagonally right/down while white wisps and darker cloud areas move through a sky that becomes strongly amber/orange. H retains the sun's broad direction; it is **not a frozen sun**. The excessively broad pale sky, low cloud contrast and weak distinction between cloud and clear sky make the native progression read much more static. The rear body remains bright red/white edged where the source develops a stronger dark silhouette and warm flare.

Later M/P/Q source includes scoped glare isolation and `layered_cloud_refinement.py`. Those changes replace the old cloud chain and are **candidates**, not evidence that this H defect survives unchanged in Q. The cloud candidate itself documents an unresolved early spectral limitation: a bounded scalar cannot reproduce all orange/brown cloud shadows and desaturated white cloud edges. Preserve the new native construction/packing proof, then inspect actual F300/309/329 plus the full F293–332 motion. This excerpt alone cannot judge the late cloud-bank exit, dusk colour or the shot's cut.

### P2 — local lighting and context details requiring bounded checks

| Scope | Direct observation | Likely code / next distinction | Later candidate status |
| --- | --- | --- | --- |
| S11 F220–232 | Native windshield has a very strong white practical reflection; ceiling grid/seams and floor texture are more hard-edged than source | `garage_refinement.py` and actual emissive surface versus Area proxy contributions | `garage_emitter_reconciliation.py` is new after H and keeps actual diffuser reflection while removing redundant glossy/transmission proxy contribution. No native beauty acceptance from this review. New support-guide Empties are not an appearance fix. |
| S13 F257–259, strongest F258 | Each native fog recess can show a second small hot spot; source reads as one dominant luminous fog lamp per side | `bridge_lighting_refinement.py` positions SPOT proxies near already emissive fog-cover geometry; test whether the additional spot is a reflected light image versus another visible surface. Geometry duplication is **not proven** here. | Proxy positions and fog materials are unchanged H→Q; front retopology may change adjacent reflections, so inspect new beauty before patching. |
| S13 F249–261 | Native moon has a harder, flatter disc and cloud field is broader/less filamentary; source bridge/sky separation is richer | Moon texture/halo and inherited cloud field; separate from the diffuse foreground repair | I corrects foreground/context, not all lunar/cloud detail. |
| S14 F264–276 | Source has brighter warm halo rings, softer/more varied pastel sky and richer facade detail; H has colder dark sky and simpler large facades | `location_city.py`, clean optic materials and environment lighting, with actor region excluded | Those location/material source files are unchanged H→Q; intake/caliper candidates are narrower. |
| S15 F279–290 | Source architecture/ground is warmer and textured, palm has denser brown lower fronds, clouds are thinner and more broken; H has clean pale blocks and a sparse green palm | `location_campus.py`, inherited asset/sky selection and fixed-world illumination. Do not solve with an arbitrary camera warp. | Campus and relative-motion helper files are byte-identical H→Q. Broad clean-paint probe is separate. |
| S16 F293–319 | Native rear lamp/bumper/roof-edge appearance differs; clear rear dark silhouette in source is weakened | Retained clean hardware materials plus lighting/sky; source engraving and exact lamp internals not inferred here | No rear-geometry rewrite is justified by this review alone. |

## Preservation and next gates

1. Keep the exact observed cut frames: 218, 233, 247–248, 262–263, 277–278 and 291–292. Keep S10/S14 holds and the broad S11/S15 drift. Do not rerender accepted timing merely to recount frames.
2. Preserve the S12 wheel's travel/cadence and working contact data while diagnosing the fixed wheel well. Do not mistake a visually close final wheel position for full mechanical/actor acceptance.
3. Use already queued/new native canaries for bridge context/light, front retopology and S16 sky/glare. H is the before-image, not a verdict on source changes it never rendered.
4. Investigate the dirty state across several views before a scoped candidate. Keep dirty/repair dependencies explicit and leave clean-paint/AOV and mall camera/appearance work separate.
5. After visual candidates improve, verify complete affected ranges at 24 FPS and final resolution. This is one independent review round; it is not the required three completed acceptance rounds or a 90% similarity claim.

The companion JSON stores issue IDs, exact evidence frames/times, H→Q module hashes, coverage, native-frame provenance and explicit unresolved gates. Only these two QA files were authored for this task; no production, renderer, frozen processor or Git state was modified.
