# Planck Cut - 342 cuts to the Planck length

A 55-second vertical (1080x1920, 30 fps) science Short built entirely from geometry, rendered frame by frame on
GitHub Actions, with narration and synced captions. A watermelon is halved, quartered, cubed and cubed again
until the piece is 1.5e-35 m across - and then the film keeps going, into cells, molecules, the atom, the
nucleus, quarks and the Planck length, while the knife stops being a real object and becomes a diagram.

**The one number: 342 cuts.** 0.32 m / 2^114 = 1.540e-35 m, the same order as the Planck length (1.616e-35 m).

## Deliverables

| What | Where |
| --- | --- |
| Final master (55 s) | Actions artifact `render-final-*` -> `renders/final.mp4` |
| 10 s preview | Actions artifact `render-preview-*` -> `renders/preview.mp4` |
| Contact sheet | Actions artifact, `review/sheet.jpg` |
| Full-res keyframes | Actions artifact, `review/full/*.jpg` |
| Package selection | `reports/00-package-selection.md` |
| Production plan | `reports/01-production-plan.md` |
| Resource consumption + reused/new/modified lists | `reports/02-resources.md` |
| Benchmarks (measured) | `reports/03-benchmarks.md` |
| QA report | `reports/04-qa-report.md` |
| Scientific sources | `reports/05-scientific-sources.md` |
| QA plan (checklist that 04 fills in) | `reports/06-qa-plan.md` |

## Source layout

```
project/
  index.html            the single page the engine photographs
  src/shots.js          the 13 shots: camera, action, HUD, captions
  src/core/wm.js        watermelon, knife, board, juice, the real chopping
  src/core/micro.js     cell / cellulose / molecule / atom / nucleus / quark / foam worlds
  src/core/engine.js    renderer, post chain, still + video loop
tools/capture.mjs       headless Chrome + CDP -> JPEG frames -> ffmpeg
tools/mix.py            narration + procedural SFX -> single bed at -14 LUFS
scripts/voice.py        Kokoro ONNX narration and word timings
.github/workflows/render.yml   the only place frames are rendered
```

## Rendering

Frames are never rendered on the authoring machine. Dispatch the workflow:

```
gh workflow run render.yml -f mode=final -f draft=0 -f res=1
gh run download <run-id>            # renders/final.mp4 + review/ + data/
```

`mode` is one of `stills | check | sheet | preview | final | all`. `runner=hosted-cpu` (default) renders with
SwiftShader on a CPU runner; `runner=self-hosted-gpu` expects a runner labelled `self-hosted,linux,x64,gpu` -
GitHub-hosted runners have no GPU of any kind, see `docs/gpu-rendering.md`.

## Honesty notes

- A knife cannot cut a molecule, an atom or a quark. From stage 09 on, the film says so on screen.
- The Planck length is not a proven smallest length; stage 12 carries `NOT A PROVEN SMALLEST LENGTH`.
- 342 assumes three orthogonal cuts per halving and a 32 cm fruit, both stated in the narration and the HUD.
