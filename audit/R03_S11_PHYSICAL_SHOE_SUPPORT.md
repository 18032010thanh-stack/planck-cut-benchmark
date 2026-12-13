# R03 S11 physical shoe support closure

## Cause and scope

The freshly drawn 249–250 clasp/forward-leg pose initially used a terrain-only ray at canvas (360,780). The mesh terrain lay behind loose photographed fragments at the visible front shoe. Native geometry identified splinters 155/193/199 and dense rubble as real shoe/ink occluders; the ink also penetrated the terrain by up to 16.1 mm. Car geometry was not the cause. No environment mesh was moved or deleted.

A simple 81.6 mm normal offset from the terrain would have cleared the image but would have described an unsupported foot. That derived numerical candidate was rejected. The fix instead binds an existing outer-sole ink point to the exposed top of the actual splinter 155. The drawing paths and screen projection are unchanged.

## Applied binding

Only frames 249–250 use canvas anchor (374.9775838852,776.1539840698), support mesh `V2 photographed splinter 155`, and 3 mm normal clearance. Actual mesh ray hit world (0.0139835114,6.0477318764,0.5634189844), normal (-0.2287741750,0.1836187989,0.9560055733). The contact is world (0.0151772499,6.0492997169,0.5665409565), camera depth 4.1542301472 m. Relative to the initial 4.3021514224 m depth, the entire drawing moves uniformly along camera rays; no limb is stretched or rotated.251–262 retain the existing terrain knee anchor and depth exactly.

## Final native evidence

Official Blender 4.3.2, no rendering: 249 and 250 each tested 24,926 evaluated authored-curve vertices, including filled contours and ink, against all visible environment meshes. Both have zero blocked vertices at a 2 mm camera-depth tolerance. New folded-shoe contours at 251,253 and 262 also have zero blockers. The later knee's pre-existing terrain/splinter contact samples remain recorded as occluded; this report does not relabel all later body vertices as clear.

The unchanged static S11 mesh/matrix/visibility signature permits one cached environment BVH for all five checked frames. Maximum projection change from the uniform depth move is 0.000286103 px. The inspected source remained stable throughout the 40.1 second check. Actual repaired GitHub footage remains mandatory for appearance and action approval.

## Evidence identity

- `qa/r03/final_repair_evidence/s11_fixed_support_native.json`: SHA256 `3b67912f6053431ba702ef83654e72ef3957d710f4b82c099fba72ffc161c361`.
- `qa/r03/inspect_s11_fixed_support.py`: SHA256 `7dbd9cff1069c9ff96b1a27f5e98b0e65aa5430424f653403b0fcc140f6b1825`.
- `qa/r03/final_repair_evidence/s11_ink_support_candidate.json`: SHA256 `78ba9e5f8f583108f4ac5112d7669dd43fd1da5550a812a07adcc2d698e8a4f3`.
- `qa/r03/final_repair_evidence/s11_outer_support_candidate.json`: SHA256 `99cc0a293bcd7b9e0d77434b4e4667f7ffe4186f448310e486c26b7d16215ed6`.
- `qa/r03/final_repair_evidence/s11_new_shoes_native.json`: SHA256 `81a57aa940ff2943cd6506c781d3e12bee30931dbe803ecf185f32116765e229`.

The initial new-shoes diagnostic observed concurrent unrelated character-expression file edits and is retained as a historical failure diagnosis only. The final fixed-support report above is the source-stable closure evidence. The outer-support numerical report is retained for derivation and explicitly superseded by the physically grounded ink-support binding.

Final checked source hashes:

- `V2/foundation/art_v3/terminal_actions.py`: `750bff5f6717300db11ddd852d8890aa7c7df936f4dba110f107b7d55683089c`.
- `V2/foundation/art_v3/film_actors.py`: `dd1d59b37e3b9b97ed0eff28f282379b3c8bf07492211b8085a4c13a8a79e209`.
