# U22/U23 bounded camera and launch repair

Status: apply-ready scratch candidate; projection evidence only. Parent owns applying, scope proof and the targeted render.

## Apply

Apply `u22_u23_camera_and_launch.patch` to `uphill/scene.py`. It passes `git apply --check` against the current checkout at `daefa0ee14f57ee25eb1bb68a2e4afa869dab2b9` with the existing U23 curve already present. Only `evaluate()` changes; `hero_y()` and all construction functions remain identical. Do not replace the full shared file with the scratch copy, because parent owns concurrent opening/reaction changes.

Exact base/candidate SHA-256 values are in `final_binding.json`. The geometric fit used E06 source commit `737e1aab3d330730a2f4befe2941b16c7b578d56`, decoded native scene assets and `E06_PROJECTION_ONLY.blend`; it did not use the old E04 geometry.

## Exact scopes and motion

| Item | Changed frames | Behavior |
|---|---:|---|
| Camera | 380–418 (39) | Close low rear-quarter baseline, followed by the continuous widening/upward curve. Original shake and roll retained. |
| Hero root translation and derived wheel spin | 381–396 (16) | y increases from 0 at380 to +0.20 m at393, then holds through396. Existing road-following z changes by up to −0.032 m. |
| Override code guard | 380–397 | F380 remains exactly0; F397 reconnects exactly to the existing −29.4 m. |
| Hero rotation/flight, construction, queue, smoke and control-local transforms | None | Existing evaluation remains. Parent must allow derived world transforms of hero-attached objects in the narrow proof. |

The explicit y override is immediately after `y=hero_y(frame)` inside `evaluate()`. Source F393–396 retains a close, slightly enlarged car through the flash/smear; F397 abruptly becomes distant. This supports a held/slight rollback followed by a one-exposure departure. The exact +0.20 m rollback and inferred camera parameters are geometric interpretations, not tracked measurements. Existing F397 flight/tilt are retained, so the distant smear can still differ in silhouette.

## Camera

Baseline eye `(-0.440146, 4.621407, 0.236642)`, target `(-1.910475, -3.230849, 0.661164)`, lens `47.076637 mm`, base roll0. There is no hidden camera tracking of the hero. The original x/z shake and roll start at391 unchanged.

| Key frame | Lens mm | Added upward pitch |
|---:|---:|---:|
| 397 | 47.076637 | 0° |
| 400 | 44.408961 | 0.6° |
| 406 | 38.759764 | 1.4° |
| 412 | 33.738257 | 2.0° |
| 418 | 30.129048 | 2.5° |

Linear interpolation retains the previous U23 timing and focal ratios atop the corrected baseline. F398 is continuous with397. F419 returns to its existing reaction shot.

## Projection evidence and accepted residual

Coordinates below are at720×1280; source positions were manually estimated from the original video. See `camera_fit.json` for full precision. These are geometric projections and do not establish rendered occlusion, tone, smoke or visual approval.

| F380 landmark | Approximate source | Native projection |
|---|---:|---:|
| 190 E badge | (490,605) | (482,595) |
| Near taillamp | (475,665) | (479,667) |
| Rear star badge | (661,610) | (675,592) |
| Road crest centerline | (190,579) | (166,578) |
| Near rear wheel | (286,724) | (334,729) |
| Near front wheel | (255,590) | (267,643) |
| Exhaust outlet, unchanged | (545,846) | (822,841), outside right |

The broad marquee projects to x294–563/y70–432; the approximate visible source bounds are x276–635/y128–437, with the upper header obscuring part of the source. Its breadth remains approximate. The foreground pickup front wheel projects to x589–1272/y940–2059, intentionally cropped at the right/bottom. Source wheel left/top were estimated near625/860, so this foreground crop remains a modest difference for the targeted render to expose.

The native exhaust is on the far side of the authored car; the source outlet reads on the near side. Bringing that unchanged outlet into frame required an unacceptable half-size car composition. Parent explicitly chose the close rear silhouette, street and pickup foreground and accepted the pipe residual. The exhaust geometry is not altered.

## Checks performed

- Python syntax compilation passed.
- AST comparison identifies `evaluate()` as the sole changed definition.
- Patch applies cleanly to the current checkout.
- E06 no-render projection fit is retained as evidence; no local render or remote dispatch was run by this task.

This patch replaces the previously planned398–418-only camera repair with380–418. The combined opening/reaction/launch repair remains parent-owned; there is no reason to rerender unaffected frames for the retained pipe asset difference.
