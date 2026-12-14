# Four brief U02 hand views

Companion to the unchanged five-function U02 candidate. Exactly four standalone functions draw only the additional visible hand views. They reuse the existing `ink.p`/transform construction, opaque `ink.SK`/`ink.SH`/`ink.K` palette and 6.5-unit outline convention. The outlines are separately authored because rotating the five earlier drawings does not reproduce these projections. No wider hand library or action engine is added.

**Source binding:** original Uphill video SHA-256 `83bf8e41a40a04378efabce14014fd713410a3f96b446dd6a15f9d14c9e589a8`. Source F27–65 was already inspected sequentially with paginated `video_view`, 24 fps, 720-pixel short side. This addition uses only F29 (1.166667 s), F31 (1.250000 s), F41 (1.666667 s) and F48 (1.958333 s); their observed two-frame exposures are recorded below. Curves are manual candidates, not a claim of pixel-exact tracing or approved native output.

| Function / observed exposure | Visible requirement | Placement / trail limit |
|---|---|---|
| `over_knob_29`, F29–30 | Top-down curl with hanging finger contours and an open central aperture. | Left/down from the preceding open hand, over the knob. Keep the opening; contact depth and near/far order remain unresolved. |
| `folded_31`, F31–32 | Short folded fingers pointing left/down and a compact palm. | Lower and more horizontal across the knob. F31's translucent prior position is not painted into this opaque drawing; F32 settles. |
| `edge_down_41`, F41–42 | Narrow high-wrist projection with two dominant downward contours. | Above the knob. Do not add hidden digits to complete a generic hand. F41 has a trail; F42 settles. |
| `cuff_curl_48`, F48–49 | Small upper arch and lower finger beside a large sleeve cuff. | Cuff covers joining anatomy. Draw these two visible pieces once and retain sleeve occlusion; no complete hidden back-hand is invented. |

**Units/origin:** 200 drawing units = 1 normalized unit; +X right, +Y down. Origin is the midpoint of the visible cuff junction, explicitly not a measured hidden wrist joint. `LANDMARKS` records normalized cuff endpoints, visible ends and open-region guides. Approximate source guides at 1080×1920 are cuff origins F29 `(732,803)`, F31 `(786,935)`, F41 `(564,611)`, F48 `(627,905)`, using about 2.25 source pixels per authored unit. These are manual placement guides (about ±25 px); external placement/scale owns their eventual projection. No native lever or actor anchoring is provided, and `exact_contact` remains null.

Current ink palette is `SK=e8b1a2`, `SH=d9998b`, `K=060206`, matching the existing U02 candidate. No new skin or color-management policy is introduced. Functions do not draw the lever, sleeve, motion trail, other hand, or any raster image. Do not pass eight-digit alpha fills to imitate the source trail.

Only command-level syntax, path arity, opaque colors and transform balance are checked. No Cairo/Blender render, surface-contact validation, actor integration or production edits occur. The original five drawing functions are preserved byte-for-byte. Environment and Dream/Character Master gates remain ahead of use.
