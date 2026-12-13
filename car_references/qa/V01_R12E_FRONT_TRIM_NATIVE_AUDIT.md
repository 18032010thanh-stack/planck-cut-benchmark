# E normal-only front trim — actual native scope audit

Native F52 and F69 arrived from run49171571580, source `53cba86b5f1e12f71c0412df697f2fd89f4ce9f5`. Both PNG hashes were matched to the corresponding receipts. The actual images were inspected. Full receipts and hashes for the bounded component audit are preserved in `V01_R12E_FRONT_TRIM_NATIVE_AUDIT.json`.

The module SHA is the frozen `925e18c7df46f05458df63caf89eae1d42b3ed53c3c025fb6119b574d28d5815`. Native scope is exactly300vertices /592triangles /1,776corners across the four intended islands. Native geometry, topology, UVs, material assignments and smoothing flags are unchanged.

| Gate | Actual F52/F69 |
|---|---|
| Largest unselected native normal vector error |0.000191658, within0.001limit |
| Largest selected native normal encoding error |0.000289820 |
| Opposed selected native corners |0 |
| Moved source vertices |0 |
| Hidden or replaced source faces |0 |

**The bounded normal repair executes as designed. This is not a full fascia visual pass.** The washer cover and painted strip below the headlamp read flatter in E, but the low fog/bumper/intake region still has visible shape/facet differences. Geometry of those original panels was not changed by E. No new roughness, light, camera, or body deformation should be credited to this normal-only result.

The E helper remains frozen. The static front-intake derivative is a separate native canary, with original E corner directions explicitly preserved by evaluated-mesh guards. Real-speed continuity, farther angles and the complete car still require their existing QA gates.
