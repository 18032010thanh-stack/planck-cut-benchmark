# U02/U03 source hand timing

All **39 frames F27–65** were inspected through `video_view` at 24 fps, paginated at 720-pixel short side. Times use `(F−1)/24`. Boundaries below are exact changes between sampled frames; family matching and translucent positions are qualified separately. No new drawings, behavior or code were authored.

## U02: F27–56

| Frames | Opaque view / placement | Existing drawing reuse |
|---|---|---|
| 27–28 | Open hand beside knob; hold | `open_27` |
| 29–30 | Top-down curl over knob | Curled family; **not an exact `curl_51` view** |
| 31–32 | Compact folded fingers pointing left/down | No exact match among the five |
| 33–34 | Broad spread enters over knob | `spread_35` family; F33 trail, F34 settles |
| 35–36 | Same spread shifts slightly up/left | `spread_35` key family |
| 37–38 | Spread flattens left; wrist steps up/left | `spread_35` family only; foreshortening differs |
| 39–40 | Flatter fingers step farther up/left | `spread_35` family only |
| 41–42 | Narrow descending finger/edge view | No exact match among the five |
| 43–44 | Fork with folded foreground fingers, right/down | `fork_43`; **F43 trail, F44 settles** |
| 45–47 | Same fork steps lower, then holds | `fork_43`; F45 blur/ghost attribution uncertain |
| 48–49 | Small C opening, mostly sleeve-occluded | Curl family; **not an exact `curl_51` view** |
| 50–51 | Large exposed curl moves lower/right | `curl_51`; F50 trail, F51 settles |
| 52–53 | Open fan low/right | `open_56` family at different obliquity; F52 trail |
| 54–56 | Tall open fan jumps up/left, then holds | `open_56`; slight settling by F55 |

**Clear prior-position trails:** F31, 33, 37, 39, 41, 43, 50, 52. At F43 a sharp current fork coexists with translucent hand/sleeve positions extending left/up across the knob; the trail is absent at F44. These are visible compositing/motion remnants, not extra hands or established anatomical in-between poses. Opacity was not measured. Four brief views (29–30, 31–32, 41–42, 48–49) remain outside an exact five-drawing match; no variants were added. Broad original holds are therefore superseded, and a generic shake/continuous knob lock is unsupported.

## U03: F57–65

| Frames | Driver console hand | Passenger console-side hand |
|---|---|---|
| 57–58 | Upright open hand; hold | No raised hand visible |
| **59–60** | Changes to compact curl | **First raised open hand**, palm near **(700,1340)** at 1080×1920 |
| **61–65** | Compact; slightly lower/left and partly occluded by passenger forearm | Open palm moves markedly left/up to about **(490,1190)**, then holds |

The driver's opposite hand remains visibly at the upper-left wheel rim throughout. Coordinates are manual visible-silhouette guides, roughly ±20 px, not hidden joints. No passenger hand contact with the driver or controls is established. Exact change frames are **59** and **61**; the move to the larger cross-console gesture must not be delayed or replaced by a single F60 hold. See `timing.json` for compact bounds and source binding.
