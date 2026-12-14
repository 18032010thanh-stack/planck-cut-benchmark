# S15 F290: camera sky versus physical reflection field

Status: read-only diagnosis from actual R13D image/receipt and existing source-bound R12Q component analysis. No production edits, local Blender, new runner, raw EXR download, or fit.

## Conclusion

S15 retains the same kind of camera/physical **angular RGB mismatch** implicated in S08. Camera rays see the authored teal clear-sky / cream-cloud palette; physical rays retain Kloof HDR plus Nishita and the campus warm multiplier. The existing coherence helper shares **cloud coverage as a scalar**, not the camera branch RGB. Directional alignment of SUN and Nishita is already correct and does not prove that their surrounding sky fields agree.

There are two separable hood features. The small bright patch close to the windshield is a SUN/glare feature. The broader pale reflection outside that cone has historical WORLD support. Treating either feature as evidence that the entire upper hemisphere must be dimmed would combine distinct mechanisms.

## Evidence and scope

Actual D290 source `5868b5f35edd556f4e98f82bd76e2453ed03632f`, run 49224353182, has no `clean_paint_component_probe`. Its native PNG is `2dc818810942fad5c023d2efcc48ee13a759591365afb4a791d1b68d24e3a5d8`. The private same-frame source/B/D board was visually inspected. B and D remain close; the pale hood and compact glint remain visibly different from the source. This is not a quantitative D AOV attribution.

The existing Q probe (source `6682b411b5e07eb15c18cf05691506623e4081b4`, run 49183610489) recorded:

| Native Q region | Pixels | WORLD fraction of linear Y | SUN fraction | Glossy fraction |
|---|---:|---:|---:|---:|
| Entire accepted hood | 17,310 | 28.43% | 71.57% | 94.84% |
| SUN reflected-ray cone at most 2 degrees | 90 | 1.18% | 98.82% | 99.93% |
| Display-pale hood outside 10-degree SUN cone | 2,110 | 87.27% | 12.73% | 91.65% |

BSDF and light-origin columns are separate marginal decompositions; they are not multiplied. The broad selection uses the actual native PNG, encoded-sRGB luminance at least .65 and channel ratio at least .65, plus the native hood mask. The Q spatial overlay was inspected. It visibly separates the narrow cyan glint from the wider magenta pale area. Q predates D coat/IOR and physical-environment changes, so no table entry is labeled as current D energy.

The Q broad-mask ideal reflected rays have world azimuth median 106.08 degrees (5–95%: 98.69–114.20), elevation median 27.46 degrees (14.63–41.34), and centroid direction `(-.243293, .852538, .462587)`. SUN is azimuth 92.56, elevation 32.14 degrees. Q and D have equal camera, vehicle-transform and campus-appearance metadata; these rays are useful prior support, not a new D per-pixel measurement. Finite roughness extends beyond each ideal ray.

## Existing graph and numerical audit

D has the retained physical HDR/Nishita mixture at strength .42, campus multiplier `(2.47, 1.9, 1.216)`, and coherent weather factor `(.5 + coverage) * 1.296915172681241` above a smooth horizon gate. Its camera branch still uses a separate altitude-dependent clear RGB palette, cream cloud RGB and solar halo/core. Camera graph preservation hashes agree. No glossy-only routing is present.

The previous numerical evaluation already warns against substituting the visible RGB field across the entire upper hemisphere: even after preserving upward irradiance, north-facing irradiance fell **47.48%**. The old broad reflected-ray median radiance ratio was .148; that is an unbounded prior candidate, **not** a new proposal or a native measurement. The currently implemented coverage-scalar method was much narrower: its fixed 20-degree world cone median ratio was .585 and north-facing irradiance changed -13.79% relative to Q. This still cannot make the RGB fields identical.

## Bounded next direction

Preserve SUN direction/energy, coat/IOR, normals, geometry and exposure. If a later physical field change is required, constrain the source-supported angular cloud/clear structure around the broad hood reflection sector, include its finite roughness neighborhood, and test road and facade irradiance in every cardinal direction. Keep a separate exclusion/diagnostic for the compact solar feature. The actual G181 road darkening and the existing -47.48% numerical holdout both reject a whole-upper-field replacement based only on hood improvement or upward energy.

A future native component probe at F290 would be needed to state current energy fractions or approve a new physical field. This short task does not request or dispatch that render. Actual D still fails visual matching; no new quality pass is claimed.

Source-bound hashes, exact historical fractions, directions, limitations, and evidence file names are in `S15_D290_READONLY_CAUSE_AUDIT.json`. All source-pixel comparisons remain private.
