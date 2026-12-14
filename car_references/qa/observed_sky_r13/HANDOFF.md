# Bounded common S08 sky: native canary handoff

**G181 is rejected.** Its broad pale hood disappears, but the road and facades become much too dark and yellow. The new helper is an isolated candidate; no production hook has been changed in this handoff.

## Integration

For component shot8 only, replace the call to `refine_sunset_shared_radiance` with `refine_sunset_observed_field` from `video01/sunset_observed_field_r13.py`, immediately after the existing `refine_clean_reflection_environment`. Store its returned receipt under `sunset_observed_field_r13`. Do not run both sky candidates: the new helper explicitly rejects a world containing the G nodes. Keep the G file and its native evidence as historical diagnostics.

Include `video01/data/sunset_observed_field_r13.json` with the new helper. Its SHA256 is `7317dd83dc0e110c197a217dcada803821fa408c06cacea309422eab7e944f2f`. The F camera helper is pinned to `0b66c274c994399929928361dc6ffbcdb4b31d03b32cf093720025bcbba91af4`; the ten source RGB values and their endpoint copies must remain unchanged. The component producer/analyzer pin does not need to change: this edits the production world, which the existing probe fingerprints without altering.

The graph adds **53 nodes** and replaces only `Mix Shader → World Output`. The active output receives one Background directly. A reachable-graph guard rejects any active Light Path node. Camera, diffuse, glossy, transmission and indirect rays therefore use the same angular field. The previous physical and camera subgraphs remain unchanged and auditable. Existing mesh, material, image, object, SUN, camera, compositor and exposure guards remain active.

## Bounded hypothesis

For unit world direction d, the common radiance is `P(d) × (1−w(d)) + C(d) × w(d)`. P is the complete retained physical field, including its existing lower-world transition. C uses the same licensed cloud coverage/detail and the same ten numeric RGB colours, with their world-Z knots reprojected once through F166. The weight is a union of five frozen frusta at144/156/166/181/185, an inward angular smoothstep, and the retained horizon gate. No frame-following support, per-material weighting, per-ray routing, source raster, extra asset, gain normalization or exposure change is used.

**Feather is3°**, the largest whole-degree width below the smallest measured-anchor margin after a conservative2e−6 dot-product inset. The minimum is3.529731°. Both float64 and float32 emulation put all ten observed directions on the unit-weight plateau. This changes an inferred angular transition; no rendered RGB was fitted. The old5° proposal mixed physical prior into two measured directions and was rejected before integration.

| Numeric check | Result |
|---|---:|
| Five-frustum solid angle,192×768 grid |0.555769762 sr|
| Dense165-frustum quarter-frame union |0.555854983 sr|
| Omitted outer-corner area |0.0000852212 sr, about0.0153% of dense support|
| Support outside dense union |0 samples|
| Maximum dense-versus-five feather weight difference |0.126559|
| Hemisphere mean feather weight difference |0.0000205053|
| Maximum float64-versus-float32 support error |0.00000228159|
| Float32 positive support outside dense union |0 samples|
| Python scalar-versus-vectorized support error |3.33e−16|
| Checked true outer-boundary directions |1,262|

The five-frustum representation is an **inner approximation**, not an exact dense union. The largest feather difference occurs at a small unobserved corner. All omitted directions retain P. The inward smoothstep has zero derivative at its endpoints; the complete field is continuous where its inherited fields are continuous, with interior gradient changes at palette knots and min/max joins.

Unoccluded upper-hemisphere quadrature predicts Y changes of **−8.15% upward,0% front,−0.14% driver side,−12.10% passenger side and−24.90% rear**, relative to the retained prior. The rejected G method reduced upward irradiance by about65%. There is no compensating gain. Two quadrature resolutions differ by at most0.263% in candidate directional Y.

Of the1,423 previously pale D hood witnesses reprojected through the F camera,1,403 lie inside support and1,325 are on the unit plateau;20 retain P. For the entire actual G native hood core,3,865 of5,436 ideal reflection directions fall inside support and3,393 are on the plateau. The whole hood is therefore **not fully covered**. Native Position and Normal passes under motion blur do not predict a rough reflection pixel.

## Required native decision

Run156/166/181 with the frozen F camera, current paint, SUN, road and exposure unchanged; capture the existing component probe at181. Check native data/helper hashes, exact ten-colour copies, active output routing,53 new nodes, packed reopen and protected-property receipts. Compare exact source frames, the same-camera prior F frame when available, rejected G181 and the new result.

The primary risks are a bright transition near top/side screen boundaries, remaining hood directions outside support, passenger/rear illumination loss and the already-dark prior road. The licensed cloud shape remains an approximation. Ten unit-support directions do not promise exact displayed source RGB because cloud coverage/detail still mix the palettes. Any clear edge band, dark-road regression or newly implausible lighting rejects the candidate even if the pale hood improves. Contiguous144–185 motion remains open after static canaries.

## Reproduction and evidence

`python car_references/qa/observed_sky_r13/audit_bounded_field.py --workspace /workspace/scratch/402d7626200e --output car_references/qa/observed_sky_r13/BOUNDED_FIELD_NUMERIC_AUDIT.json`

The audit reads the locked licensed HDR and previously verified native receipts/AOVs, executes no Blender and performs no render. Its report includes all ten anchor margins, data/helper/source hashes, support parity, outside-prior equality, numerical continuity, energy bounds and actual G hood provenance. `../shared_sky_r13/ACTUAL_G181_REVIEW.json` and `ACTUAL_G181_FINDINGS.md` preserve the rejection evidence. Numeric contract pass is not visual or motion acceptance.
