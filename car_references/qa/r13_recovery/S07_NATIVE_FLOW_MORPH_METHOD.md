# S07–S08: native-render optical-flow morph diagnostic

## Decision

Preserve the existing rigid physical phone, same-frame screen capture, UI and camera motion. A **classical bidirectional optical-flow morph between the native outgoing and incoming components** is a concrete candidate for the editorial transition. It is not yet a selected production method. The original editing algorithm has not been recovered.

Exact source141/143/145/147/149/151 review is recorded in `S07_TRANSITION_READONLY_DIAGNOSIS.json`. At145 the notch and upper border have local smearing/contraction while lower rails and portions of the header remain. At147 most of the header has disappeared but a small sharp letter remnant and lower frame sections survive. A rigid camera/phone projection plus a scalar blend cannot itself create those local shape changes. Incoming sky and buildings contaminate local pixel brightness, so these observations do not identify a new numeric opacity curve. The phone geometry should not be distorted to imitate an editorial effect.

## A bounded first comparison

Use the current L147 **title-free native S07 and S08 component PNGs at the same absolute frame**, once their immutable source/plan/quality and SHA chain are verified. Keep the current incoming weight0.64, the same output size, display transform and title finishing. Compare the current uniform composite with one native-pixel morph at the same weight. This isolates the operator without another Blender render or an unmeasured alpha change. Historical R12S147 components have the old incoming scene and are not a substitute for the current comparison.

This single frame is only a method screen. If useful, require native components at145/147/149 and then continuous141–151 at24fps, with explicit endpoint/onset review. Current range144–151 may start later than the observed143 overlap; that timing question remains separate from the first operator comparison.

## Proposed deterministic operator

1. Read only the two verified native component images. Estimate dense flow in both directions, A→B and B→A, using classical OpenCV DIS. The matching input can be grayscale; color samples remain the original native display RGB. No reference video, reference crop, generative model or learned weights enter the finishing process.
2. Form forward/backward consistency and photometric-validity diagnostics from those native images and vectors. They describe correspondence uncertainty; they are not authored masks matching the reference. UI characters, flat sky, double car images and disocclusions can have no reliable correspondence. Do not hide those failures by painting an opacity mask.
3. For incoming fraction `u`, forward-warp A by `u * flow_A_to_B` and B by `(1-u) * flow_B_to_A`. Use normalized bilinear splatting into the intermediate image and the global weights`1-u`/`u`. A forward field cannot simply be passed to an inverse sampler with an assumed sign. If an inverse-map implementation is used, solve its mapping explicitly.
4. Use the measured flow validity/coverage to reject unsupported transport. A hole fallback may use the original native A/B blend; it must be recorded. No generative fill or copied reference pixels are allowed. If the unsupported region retains the original UI ghost, this is a failed diagnostic, not a reason to erase the UI by hand.
5. Composite the unchanged title once, after the image transition, as the current pipeline does. Preserve the existing display RGB finishing domain for this comparison; do not simultaneously change OCIO, exposure, phone material or UI depth.

The exact consistency threshold and regularization should be frozen from native vector diagnostics before a quality comparison, not fitted through masks drawn on reference frames. Endpointu0 andu1 must reproduce A andB exactly. Native outputs and field artifacts must remain available for independent review.

For a clip, use A_n/B_n from each absolute frame; do not interpolate two held endpoint stills and thereby freeze the car/camera motion. Independent cross-component fields can flicker. Review temporal field consistency, preferably transported through native-image temporal flow, before introducing any temporal regularization. Do not median-filter vectors at fixed pixels without accounting for the camera/phone movement.

## Why not use FFmpeg minterpolate as a drop-in?

FFmpeg documents `minterpolate` as frame-rate conversion with motion-compensated block interpolation. It also documents that scene changes can produce arbitrary motion vectors; its default scene-change handling replaces interpolated frames with duplicates. Disabling that check across two different scenes would force matching without proving valid correspondences. It can be a diagnostic baseline, but it does not by itself supply this same-frame, auditable two-component morph contract. [Official FFmpeg filter documentation](https://ffmpeg.org/ffmpeg-filters.html#minterpolate).

## Minimal isolated GitHub dependency

OpenCV DIS is in the core video module, with a medium preset, patch matching, mean normalization and variational refinement. It does not require contrib modules or a trained model. [OpenCV4.10 DIS API](https://docs.opencv.org/4.10.0/de/d4f/classcv_1_1DISOpticalFlow.html). OpenCV documents its general sampling functions as destination-to-source mappings, which is why the field direction must be handled explicitly. [OpenCV4.10 geometric transforms](https://docs.opencv.org/4.10.0/da/d54/group__imgproc__transform.html).

An isolated candidate dependency is `opencv-python-headless==4.10.0.84`, using the published x86-64 Linux wheel:

`opencv_python_headless-4.10.0.84-cp37-abi3-manylinux_2_17_x86_64.manylinux2014_x86_64.whl`

Official PyPI reports49.9MB and SHA256`377d08a7e48a1405b5e84afcbe4798464ce7ee17081c1c23619c8b398ff18295`. [Exact release files](https://pypi.org/project/opencv-python-headless/4.10.0.84/#files). The existing Noble canary already records system Python3.12, NumPy1.26.4 and FFmpeg6.1.1. The proposed wheel's native import/runtime compatibility still needs a GitHub preflight; it has not been installed or executed here. Use an isolated target and the existing NumPy where available; do not upgrade the locked OpenVDB/Blender Python environment. No GUI, CUDA, model checkpoint, SciPy or OpenCV-contrib dependency is needed for the proposed operator itself.

## Acceptance and provenance

Retain the two native component PNGs and their source/plan/frame/quality receipts. Record the finishing helper SHA, exact wheel/binary version, all algorithm parameters, RGB domain, displacement-field hashes, consistency/coverage summaries and output SHA. Verify endpoint identity, finite bounded sample values, deterministic replay and title-once behavior. Record local fold/compression and invalid-flow areas rather than claiming every image pixel has a physical correspondence.

Visual checks must compare the notch, frame rails, individual header fragments, Capture item, shutter, main car silhouette/lamps/rims, skyline and road together. A lower UI ghost is not progress if the morph bends the car or tears the scene more than the source. A single still cannot establish the motion result. Two unsuccessful bounded revisions should trigger reconsidering the transition representation, not escalating flow strength or hiding errors with masks.

No implementation, dependency installation, production source edit, workflow dispatch or local Blender render was performed for this method note.
