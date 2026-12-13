# R03 last production correction — complete body clearance

## Why the wrist-only gate was insufficient

Risk04 actual F0299 showed feet hidden inside the engine plinth despite22.7/24.0mm wrist-to-rib distances. F0314 showed flywheel and stand crossing head, hands, knee and shoe contours despite some joint-center rays remaining clear. Neither frame passed visual QA. Actual-frame SHA256 values and observations are in `qa/r03/round3_environment_actual.json`.

The correction uses the existing authored shapes and full contour sampling. No AI image, reference-pixel substitution, local rendering or prop teleport is involved.

## F0299: correct the physical engine foot

The old cast base at(2.25,8.8,.31),dimensions1.65×1.45×.26m extended forward into the kneeling footprint and up through the engine body. Its front wasY8.075 and topZ.44; the body beginsY8.30/Z.325.

The corrected foot at(2.25,8.85,.2525),dimensions1.45×1.18×.145m,bevel.025 retains bottomZ.18 and meets the body underside atZ.325. It keeps a realistic flange around the body, rather than a broad projecting slab. In the staged scene its world bounds areX1.755318–2.952682,Y6.302326–7.297675,Z.005739–.120723m. The engine block, cooling ribs, dial housing, root stage, side wheel and all removal events are unchanged.

The native contour check changes138/760 blocked leg samples and178/936 blocked shoe samples to zero. Head697, hands371, torso1127 and other contours1211 remain clear. No evaluated shoe/leg vertices fall within the corrected base bounds. Both hand distances remain22.688 and24.014mm to unchanged cooling ribs. Counts describe sampled evaluated geometry, not visible pixel area.

Root applied the scoped patch in `audit/drafts/R03_ENGINE_BASE_CLEARANCE.patch`; resulting `ruin_v3.py` SHA256 is`fb3479f88e7ed7313e9a35a3dabdbcf143651d15abaf72d5efd3c29f9e89e718`.

Conservative visible/lighting invalidation is185–313 plus366. The base is absent314 onward except the existing one-frame366 return. No141–161 main or auxiliary scene contains this interior prop.

## F0312–0314: move the whole drawing onto the clear working floor

The flywheel is stationary in exact source307–315 and later323. Its stage already supports verified308/309 wrist contact, so the prop must remain unchanged. The source312–314 hands are low in the debris/work area in front-left of the black machine; direct gripping of the upright column is not established.

A scoped placement override preserves the complete kneelright drawing, uniform proportions and its on-screen width/height:

```python
if 312 <= frame <= 314:
    return {'hero': {'offset_px': (0, 8)}}
```

The offset uses the existing540×960 design canvas. Ground binding recomputes depth from9.018646m to8.133559m and retains the sole anchor atZ.005m; the whole native silhouette moves16.02pixels down with no horizontal displacement. The actor now occupies the clear floor in front of the wheel, instead of intersecting its projected head/knee region. The smaller+6canvas candidate still left114 sampled critical contour points blocked, so+8 was the smallest tested full-clear candidate.

With the accepted candidate, all sampled groups against flywheel+lathe are clear: head397,hands198,legs396,shoes498,torso737,other936. The inspector asserts that evaluated vertices actually follow the proposed matrix; it uses the builder's existing actor-module instance and clears animation only in the disposable inspection process. Earlier duplicate-module probe results were rejected and replaced.

This is a clearance result, not a shaft-contact claim. The two wrists remain179.5/144.3mm from the column; source evidence does not require that column to be the work target. The artwork's lowest ink contour remains about12.7mm below the nominal floor despite the construction anchor at+.005m; no exact all-shoe-floor pass is claimed. Actual production images remain the visual gate.

Only312–314 is affected by this placement override. Flywheel, lathe,308/309 and366 stay unchanged. The held source pose and camera allow one coherent override for the full interval; no per-frame jump of the prop is introduced.

## Evidence and production scope

`qa/r03/last_batch_body_clearance_candidates.json` binds the loaded source bytes, candidate matrices, world/pixel landmarks, complete sampled contour findings and base intrusion checks. During the final probe, only`ruin_v3.py` changed on disk because root applied the exact same base candidate; its loaded pre-change source hash is retained. The center candidate uses unchanged actor/camera/prop code.

`audit/probe_r03_body_clearance_candidates.py` is a non-render inspector. Its base dimensions are set explicitly so it can be rerun after integration without shrinking an already corrected base again.

Combined environment/placement invalidation is185–314 plus366. The separately owned F0303–0305 fresh sleeve and exterior-lip depth binding, F0069 correction and finishing hash are tracked by their owners. The next images should come from the affected production ranges, followed by whole-scene and full-video QA; no additional small render loop is requested here.
