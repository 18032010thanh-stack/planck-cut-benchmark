# K181: actual bounded world field is visually rejected

The GitHub render completed and its artifact/receipt/component bindings pass. **The candidate is not acceptable visually:** conspicuous pale bands run along the top and sides of the sky, following the frozen angular support boundary. No similarity or motion pass is claimed.

## Evidence

- Run `49236129621`, commit `947b0721642c9a1c419a65a53c230f2a27ae153a`, plan `441a4a86914da6eca5c88f282bfeeabfc2c3a7380cc1c26d4fa782530f938f15`.
- Exact frame181, timestamp7.541667s, native720×1280/32samples. PNG SHA256 `8bad92db062489524155a38a04557ca29146f3bf855e27a4479f5a72f617acca`.
- PNG and128.6MB receipt/AOV artifact were selectively downloaded; both API archive SHAs and every ZIP CRC pass. No scene archive was downloaded.
- The actual saved-scene reopening receipt and26 native EXRs were verified. The component producer is the original reviewed `3e2c51c…` capture, not a local re-render. `K181_NATIVE_COMPONENT_ANALYSIS.json` records the actual hashes and decoder.
- Source, immutable F baseline and K were placed beside one another at the exact same frame. The private image containing source pixels remains outside the public repository.

## What improved, and what still fails

The fixed foreground road patch `(200,1000)..(420,1180)` at720×1280 has mean display-coded luminance **38.60** in K versus **39.18** in F, a change of−1.46%. G had fallen to approximately15.81. K therefore avoids G's severe additional road-darkening, while the road remains much darker than source93.52. These display values are diagnostic measurements, not radiance, albedo, or similarity scores.

The broad neutral pale hood is reduced, but its upper area becomes distinctly golden. The native K hood mask contains5,436 verified central-surface pixels. Its marginal energy is86.21% glossy and99.84% WORLD; mean pre-glare linear luminance is0.1903 versus0.07184 in G using the same camera and central mask. These are two separate decompositions. They must not be multiplied together. Neither K nor G has bright/low-chroma pixels under the existing diagnostic threshold; that fact does not establish the reference appearance.

## Root cause of the visible border

The3° **inward** feather blends the bright physical prior into camera-visible directions near the frustum edges. The new shared field then exposes this physical prior to the camera as well as to illumination. At native pixel `(10,100)`, the frozen analytic weight is0.182: K's5×5 mean RGB is `(162,169,170)`, while F is `(60,77,80)`. At `(60,100)`, weight reaches1 and K returns to `(59,77,80)`. The top-edge pair shows the same relationship. The explicit numeric/pixel observations are in `ACTUAL_K181_REVIEW.json`.

This is the predicted field blend appearing in the actual render, not evidence of a denoiser or material error. The prior proof that all ten measured palette directions are on a weight1 plateau protected only those anchors. It did not protect the complete visible sky. The earlier stated risk that the transition could remain visible has now occurred.

A coherent next method would put the entire observed camera union, including shutter samples, on the calibrated plateau, and place a documented inferred angular transition **outside** it before returning exactly to the far prior. That requires changing the earlier constraint that the prior remain exact immediately outside the observed union. Narrowing the inward feather or adjusting gain would not resolve that structural conflict. No next field candidate is implemented here.

K156/K166 and real-speed motion remain pending at this review. S15's separate inward-frustum candidate carries the same structural risk and must be reviewed in actual native images. Geometry/actors, fog optics and front-widebody defects remain independent of this world-field finding.
