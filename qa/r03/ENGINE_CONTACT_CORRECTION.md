# Final native check of integrated corrective batch

**Native geometry constraints pass; actual Risk04 visual verification remains required.** Official Blender4.3.2 built the integrated scenes without rendering in37.56s. All dependency hashes were unchanged during inspection.

## Inherited F299 defect and physical correction

The first integrated check exposed the inherited engine gap: wrist anchors were366.618/300.309mm from the nearest visible engine surface. Preserved Risk01 evidence had the same defect (approximately363/294mm), so this was not caused by the new downward-looking head. All other candidate props were farther away.

The intact engine moved fromXY(2.30165,7.11397), yaw−.31705 toXY(2.354,6.800), yaw−.055. Its scale.792995 and rootZ−.137 remain unchanged; actual lowest engine vertex staysZ.005739m. The separately removable hand wheel follows the saved engine-relative matrix. No authored limb, hand, body proportion, contact drawing, mesh shape or removal event was altered.

A closer10mm candidate was rejected because it obscured torso and knees. The accepted candidate places both wrist construction anchors within24.014mm of real cooling ribs while preserving clear head/chest/hip/knee rays. This is a physical construction check, not a substitute for visible-palm review.

## Final measurements

| Frame | Intended actual mesh | Wrist/grip gaps mm | Floor anchorZ m |
|---|---|---|---|
| F0299 | engine | 22.688 / 24.014 | 0.005000 |
| F0300 | rear_wreck | 6.031 / 8.817 | 0.005000 |
| F0305 | near_wreck | 18.324 / 14.296 | 0.005000 |
| F0308 | flywheel | 4.640 / 5.272 | 0.005000 |
| F0321 | window_equipment | 19.184 / 15.664 | 0.005000 |

Every actor key263–305 and later308/310/311/313/314/321 was compared against old/new real engine geometry; S13 frame366 was built separately. There are **zero newly blocked core-joint rays**. F305 after the new down-head remains effectively unchanged from its accepted18/14mm contacts.

## Visibility and dependency scope

| Frame | Engine visible | Separate hand wheel visible |
|---|---|---|
| 310 | True | True |
| 311 | True | False |
| 313 | True | False |
| 314 | False | False |
| 321 | False | False |
| 365 | False | False |
| 366 | True | False |
| 367 | False | False |

Engine transformation can affect direct appearance, shadows, reflections and bounce in185–313 and the existing single-frame return366. The side wheel is affected through310. Combined with the new cast-base material, the conservative invalidation scope is185–321 **plus366**. Changes to S09 focus and S20 camera/chair have their separately documented full-shot scopes. Old renders must not be relabeled with the new source hash.

## Evidence

- `qa/r03/corrective_batch_native_contacts.json` — final detailed contacts, actual nearest meshes, pixel projections, core-joint before/after rays, visibility events and full dependency hashes.
- `qa/r03/corrective_batch_native_contacts_pre_engine.json` — first integrated run preserving the failing F299 measurements.
- `qa/r03/risk02_native_contacts.json` — preserved earlier Risk02 contact report.
- `qa/r03/f299_engine_stage.patch` — scoped applied source delta.
- `qa/r03/f299_engine_contact_candidates.json` — constrained rigid-stage candidate evidence.
- `audit/inspect_r03_corrective_contacts.py` / `audit/solve_r03_f299_engine.py` — reproducible native checks; neither invokes rendering.

Final report SHA256: `dbf73ef6cf0f534213cd252d1638fcd5a2e9b4565491e65754ee4a2ded4293b9`. Frozen environment module SHA256: `7eab802abf16aacb1c54eddcc012a888f8131fa877446b8695aba308de986f8f`.
