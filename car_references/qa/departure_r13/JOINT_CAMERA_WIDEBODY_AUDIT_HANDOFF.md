# Joint camera, source landmarks and fixed widebody hypothesis

Status: **inactive research handoff; no production activation, visual pass or motion pass**.

The original landmark datasets, source GLB, runtime camera/trajectory, old native
receipts and all guards remain untouched by this work. Two explicitly authorized
diagnostics have each run once. The second result is not suitable for wholesale
activation because its held-out front-wheel framing fails visibly.

## Source audit and native mapping

`EGO_OUTLIER_SEMANTIC_AUDIT.json` records all 15 scalar outlier observations from
the first diagnosis. The independent source-only reading at F508/F512 is stored
separately in `EGO_F508_F512_SOURCE_ONLY_AUDIT.json`.

- F508 is the correct rear wheel, but its dark, nearly edge-on rim does not reveal
  a precise cap. The independent inferred centre is approximately (774,1320),
  with X ±8 and Y ±18 pixels. F518 is similarly an inferred dark-rim witness.
- F512 supports a moderate-precision rim centre near (699,1185) ±8 pixels; the
  original (700,1191) ±10 point remains consistent. F515 supports the original
  (754,1117) ±8 point. Neither is an actor, mirror or smoke edge.
- The rounded upper rear-window corners are visible trim regions, but they do
  not identify exact homologous GLB vertices as securely as a lower trim edge.
  The lower F508/F515 junctions and painted roof envelopes remain real evidence.
- F508's front contact is obscured by smoke. F512 shows a broad tread contact
  around X845–897/Y1180–1185. Ambiguous centre identity must not erase the visible
  front wheel from the calibration constraints: its image region is still real.
- Three F500 tire points claimed as silhouette samples lie inside the tire.
  Their shortest source-edge distances are approximately 8.06, 10.20 and
  13.89 pixels, beyond the original ±7 allowance. The new diagnostic used six
  separately recorded, high-contrast left-edge witnesses, not the old points.

Original GLB pivots and the authored cap plane are correctly mapped. Exact
GitHub frame receipts project the native cap onto the actual rendered cap at
F508/F512/F515. The cap face is 0.1025m outward from its pivot; 0.132m is the lip.
A 0.002m cap-plane discrepancy moves at most about 0.55 pixels in these views.

## Widebody evidence and metric hypothesis

Source/native F500/F508/F512/F515 show a bolted rear overfender shoulder and a
large front arch absent from the smooth stock GLB. This is genuine multi-view
shape evidence. It does not directly measure the author's track in metres.

Conditioning on the first camera/pose solution, independent F512 and retained
F515 rim-centre X bounds imply overlapping additional rear offsets of about
0.0858–0.1517m **per side**. The root-approved fixed hypothesis is +0.12m per side,
giving a rear track of 1.7187556529m. It is shared with the inactive derivative
helper through pivot contract
`1015207f7574604ce77a53c8d2c13b570017bbe7882163a36d4a97a528144a5e`.

The front offset is not independently identified. An exploratory +0.06–0.16m
per-side range is physical inference only; this solve leaves the front track
unchanged. Rim/tire diameter, wheelbase, roof and windows are unchanged.

Adding +0.12m alone to the first solution shifts the opposite-side F500 tire
42–55 pixels beyond its corrected source edge. Width must therefore be evaluated
jointly with real vehicle pose and camera. Neither a width-only nor a camera-only
activation is justified.

## Second and final authorized solve in this handoff

`diagnose_widebody_camera_metric_r14.py` made **one** bounded optimizer call:
19 function evaluations, 9.18 seconds. Its result is
`WIDEBODY_CAMERA_METRIC_SINGLE_SOLVE.json`. The script blocks an accidental rerun
while that result exists.

| Quantity | Result | Interpretation |
|---|---:|---|
| Focal length | 42.0745mm, constant | Candidate, not recovered author metadata |
| Camera height | 2.22547m | Candidate under fixed metric asset hypothesis |
| Horizon at F515 | 834.810px | Consistent with the independent facade-row range |
| Camera translation F500–533 | 1.13978m | A weak direction is selected by physical priors |
| Corrected F500 tire error | maximum 2.4115px | All six source-edge witnesses within 4px |
| Static tracking RMS | 0.3183px over 34 frames | Six fitted timestamps; others are temporal checks |
| Inferred static depths | 66.99 /73.42 /115.87 /62.46m | Finite, plausible, same teal facade plane |
| Inferred wall-cap height | 2.8726m | Physical candidate, no 3km wall |
| Inferred teal underside height | 6.6910m | Physical candidate |
| Ground feet | all8 scalar bounds satisfied | Same fixed Z0.14 points |
| Active parameter bounds | none | Does not imply unique identification |

The prior solution's 3000m depth was excluded. Two teal points now share one
vertical facade plane. A physical small-translation prior and explicit depth
ranges replace independent unbounded scene depths. Constant-focal pure rotation
is not exact in the source: static ray separations change nonuniformly. However,
the translation's marginal data-only singular values are approximately 1.398 and
0.0000368. One translation/depth direction remains poorly identified. The
reported metre values must not be described as recovered ground truth.

## Material failure that prevents activation

The second fit satisfies 57/64 fitted ego scalar bounds, but this is **not an
image-similarity score**. It excludes ambiguous cap centres and absolute front
contacts from its objective. The front-wheel image region then fails:

| Frame | Front-ground X residual | Other relevant failure |
|---|---:|---|
|508|−107.75px|Inferred rear rim X−37.48px; roof+10.83px |
|512|−109.60px|Reliable rear rim X−8.92px; roof+9.91px |
|515|−60.75px|Lower rear-window X+6.33px |
|518|−43.23px|Inferred rear rim Y−11.44px |

A plausible front-track change cannot account for all of these offsets. A
separate **no-solve** ground-ray check, preserving the new camera and metric
wheelbase, gives central body-yaw proxies near−0.856rad at F512 and−1.053rad at
F515, versus the fitted−0.581/−0.806. The broad image uncertainties still admit
the original 2.743m cap-to-front-contact horizontal baseline; there is no basis
here for stretching the wheelbase. The immediate methodological error is allowing
ambiguous *point centres* to remove reliable *visible contact regions* completely.

## Bounded next integration proposal

Keep the +0.12m symmetric derivative hypothesis and finite camera/world prior
package inactive. Preserve all original roof/window structure, wheel diameter
and wheelbase. Any next joint camera/true-pose candidate must retain the visible
front-tread intervals and front-body silhouette as image-region constraints,
while using rounded-window contours as contours instead of forcing arbitrary
vertex-to-point correspondences. The existing second-solve poses must not be
silently interpolated into production or sent as an accepted whole-car canary.

The derivative's native geometry can be tested separately in an existing clean
S22 camera context; that tests the physical binding and flare without asserting
that the failed S23 pose fit is correct. A later joint native canary must bind the
same camera, true body pose, derivative pivots, per-wheel rolling, actual ground
contacts and smoke/history. No static opt-out or weakened old guard is proposed.

No additional optimizer was run after the material front-region failure was
identified. The decision to change the fitting method is returned to the root.

## Private review images

All files below are under the private scratch folder
`/workspace/scratch/402d7626200e/departure_r13_work/joint_camera_review/`.
Reference pixels are not included in Git.

- `PRIVATE_QUARTER_SOURCE_NATIVE_F500.png`, F508, F512 and F515: exact image
  coordinate comparisons, source 1080/native 720. The native side is explicitly
  displayed 1.5× nearest; it is not a metric normalized shape comparison.
- `PRIVATE_SOURCE_QUARTER_FULLRES_F500.png`, F508, F512 and F515: original
  full-resolution source crops. Native raw crops are separate files.
- `PRIVATE_NATIVE_CAP_IDENTITY_F508.png`, F512 and F515: receipt-based native
  cap projection on the actual GitHub PNG, with resolution conversion explicit.
- `PRIVATE_F500_TIRE_CONTOUR.png`: old samples shown on the actual source.
- `PRIVATE_F515_STATIC_IDENTITY.png`: semantic identity of the static scene
  points used to constrain physically plausible depth.

