# S08 warm road material after actual T review

Actual T166/T181 brightens the previous dark ramp, but the restored diffuse asset produces a gray-green road. The source remains warm reddish-brown. T181's fixed720px crop(200,1000)..(420,1180) has mean display RGB(61.77,65.75,56.35), versus reference(139.15,84.08,52.62). The same native26-pass capture is verified and decoded; it is not a new local render.

The candidate changes the road reflectance to a warm weathered-concrete interpretation. Three bounded RGB parameters were estimated using the T diffuse direct/indirect transport, the remaining native radiance and the retained AgX Medium High Contrast forward transform. The estimate matches only the aggregate crop colour. It is not a source albedo measurement or prediction of the fresh native result: indirect bounce and the later X camera/field can differ.

The licensed diffuse texture remains the spatial variation source. An explicit dot product with Rec.709 weights feeds the retained two-point ramp at0.02/0.4. The endpoints become(0.585279,0.174009,0.074039) and(0.877919,0.261014,0.111058), all passive reflectances below1. The smaller relative contrast is a declared material inference to reduce the excessively strong texture streaks. No video pixels or mask enter production; no emission, light, exposure, mesh, camera, bump, roughness or UV/mapping is changed.

Call `apply_warm_road_material(frame)` immediately after the exact T road helper, scoped to shot8. The helper verifies the exclusive deck owner, known original ramp and T active texture link before adding one explicit luminance node and reactivating the ramp with the new colours. The old T helper remains frozen and continues to verify texture hashes and physical shader parameters.

Native166/181 must check tone, contrast, contact and reflected bounce on the car, including the X camera/field changes. Do not accept the algebraic colour agreement as visual quality. The native motion check remains required.
