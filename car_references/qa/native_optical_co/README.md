# CO native optical and cabin canaries

This change requests nine actual native images. It does not grant actor image,
motion, complete-film, or final1080 acceptance.

## S10: retain actual thin-sheet optical behavior

The failed F204 saved scene contains real foreground constant opacity and
unrefracted tinted Fresnel sheets. Treating them as opaque holdouts, ignoring
them, or inferring absence from a bounding box would change the image.
The bounded method renders three native passes from the same saved scene:

1. Original AgX environment with actors invisible only to primary camera rays.
2. Original AgX environment with camera-black actors; original actor materials
   and visibility remain available to shadow and indirect rays.
3. Standard-calibrated actor emission transported through the original native
   constant opacity or explicitly parsed unrefracted tint/Fresnel graphs.
   Actual opaque geometry supplies holdouts.

The final source-color actor contribution is added to the native camera-black
base in display-linear RGB. The original environment is copied exactly where
native actor coverage is zero. The method does not estimate a scalar complement
for colored glass. It rejects refracting glass, volumes, displaced geometry,
unknown foreground shaders and unresolved projection. All three native times,
pass PNG hashes, saved scene identity, runtime restoration and finishing hashes
are checked. Source palette targets and the 0.75/255 roundtrip bound are unchanged.

The actual frozen F204 scene passed the read-only material and complete geometry
proof without mutation. A separate native strong-tint stress fixture converged
to at most one encoded channel level against an independent full Standard
render at4096 samples. Its32-sample version differed by up to7 levels at
stochastic material/coverage boundaries and did not pass that fixture threshold.
Production remains32 samples. Therefore only F204 beauty is requested first;
actual edge, glass, body occlusion and source-color review must follow.

## S22: continuous camera geometry proof

The15 builds passed palette and actor construction but the previous projection
guard rejected leaf geometry behind the camera or crossing its depth-zero plane.
The new proof uses the actual near clip and continuous homogeneous side planes.
It retains the same0.01 screen margin and1e-5 depth margin, checks every relevant
triangle and rejects unresolved overlap. It neither admits leaf transparency nor
uses object-name exceptions. S22 keeps its existing two-pass optical contract.

## S21: bounded environment revision

The original native623 environment review and CE phone correction remain the
baseline. Actual revised F456/F466/F474 environment images were compared with
the source and accepted for actor canaries. The camera/cash change is limited to
F456–474; the other604 environment states remain source-equivalent. The19-frame
revised sequence has not been rendered or reviewed as a new full environment
video. The retained baseline manifest is explicitly labelled as baseline
evidence, and dense actor/cut review remains open.

The separate S21 actor patch changes only supported pressure markers under the
reviewed camera. Source contours, licensed car, contact clearance and numeric
guards remain unchanged. F456/F466/F474 are actual-image canaries.

## Preserved work and next evidence

F453 fills a missing corrected terminal S20 exposure. F454 replaces an older
closed-elbow-ink candidate while keeping that original producer record intact.
All previously valid producers and original failed-job labels remain preserved.
The29-frame S10/S22 build request emits only native preflight evidence; its
success cannot satisfy an image or motion gate.
