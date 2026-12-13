# R12I bridge actual-review correction

Parent32db8c57e7504fdb5ba210d3fb77ad794262f3d9. Scope onlyS13 source249–261; two720×1280/Cycles32 bridge canaries253/258. V01 environment remains NOT PASS.

Actual R12D253/256/258 shows road foreground much too dark although glass reflection and smoke ordering improved. The previous change moved the original8×8m diffuse fill from(7,-1,7),1350W to(-2,-1,7),780W. The new candidate restores the original footprint/power, retaining the new warm-neutral colour and disabling glossy/transmission/volume visibility. Thus the removed white softbox reflection is not deliberately restored. Unoccluded rectangle quadrature indicates5.3–6.6 times more direct diffuse illumination at sampled near-deck points; this is not a rendered-light prediction. Native comparison remains required, including glass/car highlights.

The low black retaining rectangle also has the wrong height and angle for the source layered industrial exterior. Two roof-line observations constrain a finite main exterior, with a rear service block providing the second silhouette. Native authored walls, window jambs/glazing, floor ledges and roof railings replace only the old left-wall objects. The inferred buildings stay over3.7m outside the8.8m driving corridor; no hidden interiors or reference textures. The source roof heights/world dimensions are ambiguous, so these are plausible physical candidates, not recovered author geometry.

The fixed camera, whole vehicle, motion, wheel contacts, bridge deck/source UVs, portal girders, moon/halo, world sky and smoke source remain unchanged. All untouched shots retainR12G/H producers. Native253/258 must improve road and left-facade appearance; then inspect all13frames at24FPS. Render success/numeric fit are not acceptance.

## Independent S24 world candidate in the same scoped dispatch

The same commit includes the separately reviewed, frozen `reaction_world_details.py` module and three native canaries534/558/609. Its source SHA256 is91bc34750b2fe01f78e9887e2672eb7ac7e5334b4186742081f281ce63215446. Its hook executes only after the frozen G camera in S24. It changes native tree placement/shaft lengths, real traffic-support geometry, visible exterior detail and a local paving material copy; it does not modify camera, effects, contact support locations or S19–23. The public WORLD_DETAILS_NOTE records all inferences, preserved systems and pending native guards. R12D full eleven-frame audit is also preserved in this commit.

The first complete623-frame R12H diagnostic has been observed queued in GitHub run49174104829 at commit32db8c57e7504fdb5ba210d3fb77ad794262f3d9; this is an older-source motion baseline, not an acceptance of these later I changes.
