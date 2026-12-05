# 01 · Production plan

## Logline and the one idea

A watermelon is 32 cm across. If you keep halving the piece on three axes, how many cuts until the piece is the size of
the Planck length? The film answers with one number, **342** (114 halvings per axis), and spends its runtime showing
*what that means physically* as it falls through eleven orders of scale — and where the knife stops being a real object
and becomes a diagram.

## The model (computed, not invented)

```
size(k) = 0.32 m / 2^k          cuts(k) = 3k          k = halvings along each of three orthogonal axes
k = 0   → 32.0 cm      0 cuts   whole fruit
k = 1   → 16.0 cm      3 cuts   half
k = 6   →  5.0 mm     18 cuts   plant-cell scale (watermelon parenchyma cells are 100–400 µm)
k = 11  → 156 µm      33 cuts
k = 19  → 610 nm      57 cuts   cellulose microfibril (3–5 nm wide chains, ~0.5 nm per chain)
k = 30  → 298 pm      90 cuts   molecule (C–C bond 0.154 nm, water O–H 0.0958 nm)
k = 31  → 149 pm      93 cuts   atom (covalent radii 0.066–0.076 nm)
k = 48  → 1.14 fm    144 cuts   nucleus (≈1e-14 m across, 100 000× smaller than the atom)
k = 52  → 71 am      156 cuts   proton (charge radius 0.8414 fm) — quarks are point-like within <1e-19 m
k = 114 → 1.54e-35 m 342 cuts   Planck length is 1.616255e-35 m
```

0.32 / 2^114 = 1.540e-35 m, i.e. **the same order of magnitude as the Planck length** — that is the honest version of
the hook, and the film says so on screen ("NOT A PROVEN SMALLEST LENGTH") rather than claiming a hard floor.

## Structure (13 shots, one narration line each)

| # | stage | scale shown | what happens | transition in |
|---|---|---|---|---|
| 01 | whole fruit | 32.0 cm | tabletop, warm key light, knife settles above the fruit | cut from black |
| 02 | halved | 16.0 cm | the blade really passes through; the two halves separate, seeds and juice on the cut face; camera swings to the kept half | dissolve |
| 03 | three axes | 16 → 8 → 4 cm | the half is cubed and halved on x, y and z; each cut is a real knife stroke and a real split; kept piece drops back onto the board | zoom-blur |
| 04 | 8× each cut | 4 cm → 5 mm | rapid halving montage, camera locked to the kept piece, counter ticking | whip |
| 05 | plant cells | 156 µm | packed translucent cells, red vacuole, nucleus, drifting droplets | zoom-blur |
| 06 | cellulose | 610 nm | bundles of translucent-fibre walls, gel matrix | zoom-blur |
| 07 | molecules | 298 pm | water and sucrose, ball-and-stick with real bond angles | zoom-blur |
| 08 | atoms | 149 pm | nucleus → pull back to show the atom is almost entirely empty | zoom-blur |
| 09 | nucleus | 1.14 fm | 34 packed nucleons, translucent envelope | zoom-blur |
| 10 | quarks | 71 am | one proton, three quarks and gluon helices (labelled an illustration) | zoom-blur |
| 11 | beyond the atom | — | "no knife can cut any of this"; drifting foam, nested wire cubes | zoom-blur |
| 12 | Planck length | 1.54e-35 m | quantum-foam lattice, deep violet, the number on screen | zoom-blur |
| 13 | 342 cuts | — | close-up of the foam, the model's own limit stated | dissolve |

Colour arc carries the meaning: warm kitchen → red flesh → teal cells → gold cellulose → blue molecules →
violet quantum. Exactly one piece is cut at a time and exactly one piece is kept, so the scale story never resets.

## Visual system

- **Geometry, not textures**: rind and flesh are 1024² canvases drawn at build time (stripes, cell dapple, moisture
  beads, pith ring). No image files are downloaded, so CI needs no asset cache.
- **Real cutting**: the melon is one lumpy ellipsoid drawn three times with per-material clipping planes (uncut cap
  above the blade, left half, right half). `setCut(0..1)` walks the blade down; the cut face is a separate textured
  disc with a pith ring and instanced seeds that only exists below the blade line.
- **The look**: ACES tone mapping, PMREM room environment, GTAO contact shadows, BokehPass depth of field, UnrealBloom,
  vignette + grain. Every shot declares its own `{ bloom, focus, aperture, exposure, vignette, grain, ao }`.
- **HUD**: stage index + name (top left), live scale + `CUTS n / 342` (top right), a hairline ruler. No boxes.
- **Captions**: the engine's own Inter Black captions, 1–3 words, one yellow word, timed from Whisper word stamps.

## Sound

Kokoro-82M (`am_michael`, speed 1.05) for narration; `mix.py` builds the music bed and every SFX procedurally with
numpy/scipy from the cue list the film itself emits (`OP.cues()`), so audio and picture cannot drift apart.

## Pipeline (all of it on GitHub Actions)

```
voice.py → words.py → capture.mjs cues → mix.py → capture.mjs <mode>
   narration   word stamps    sound cues    mix.wav     stills | sheet | check | video
```

`workflow_dispatch` modes: `stills` (12 full-res keyframes), `check` (boot + every 0.25 s + caption dump),
`sheet` (contact sheet every 0.5 s), `preview` (short quiet draft MP4), `final` (full 1650-frame MP4),
`all`. Artifacts: MP4s, JPEGs, `lines.json`, `words.json`, `cues.json`. Nothing is rendered on the local machine —
local work is code and still inspection only.

## Risks and how they are handled

| risk | handling |
|---|---|
| CPU-only runner, no GPU | headless Chrome + SwiftShader (`SOFTWARE_GL=1`); measured ~5–6 s per 1080×1920 frame, 1650 frames ≈ 2.5 h, inside the 330 min job timeout |
| the knife cannot cut atoms | the film says it: shot 11 states the model stops being physical, and shots 10–13 carry "HYPOTHETICAL ILLUSTRATION" |
| Planck length misused as a hard minimum | on-screen note "NOT A PROVEN SMALLEST LENGTH", plus 1.54e-35 stated as an order-of-magnitude match |
| narration length outside 50–55 s | `script.json` has `outro`/`gap` knobs; duration is printed by the workflow before rendering |
| caption/word drift | `Wd()` throws if a sync word is missing, so a rewrite fails at boot instead of silently desyncing |
