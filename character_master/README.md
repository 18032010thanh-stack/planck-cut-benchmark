# Character & Motion Master — candidate catalog

This index makes the existing native drawing APIs discoverable alongside the support-local action library. It adds no new rendered samples and grants no visual approval. The current production is still being corrected against the reference.

## Apply a sample

1. Read the shot reference contract and identify the actual action, view, expression, contact role and held exposure.
2. Select a character identity and a compatible head/hand drawing in `catalog.json`. Keep the view and thumb relationship explicit. Use the original `ink`/`figure` entrypoint while a `stage.meshink.Cel` records native geometry. Do not use the raster `ink.begin/finish` helpers for production.
3. For physical actions, sample `motion_master.action_templates`, rigidly place it in the support/object coordinate frame, then solve with strict limb lengths. The shot adapter owns final roots and target transforms; reference measurements are review targets, not a competing joint controller.
4. Render on GitHub. Review the complete exposure sequence with its actual prop, lighting and occlusion. A successful solver or file hash does not grant a visual pass.
5. Freeze only entries whose evidence supports their actual status and domain. A shot-specific variant remains shot-specific until its reuse has been demonstrated.

## Identity and scope

The red-hoodie host and green-polo guest are distinct profiles. Their hair, face, skin, clothing and expression choices are not a generic character to copy into Uphill. Reuse the drawing method, anatomy, contacts and validated motion logic; develop Uphill identities from its own reference.

`catalog.json` records candidate heads, hands and visemes. `motion_master/library_v02.json` records the support-local motion candidates and their known domains. Native source files remain executable and editable; private source video pixels are not distribution assets.

After Dream House passes its complete QA, a release manifest must pin the exact source files, evidence, rendering inputs and approved/restricted entries. Uphill additions receive a separate version and must not overwrite that frozen Dream House release.
