# Read-only F489/F516 camera diagnosis

Evidence: actual reference frames489/516, actual new garage attempt2 PNGs and
`V2/foundation/render_garage_probe.py`. No source scene was mutated and no new
render was launched for this diagnosis. Projection uses vertical36mm sensor,
1080×1920 coordinates and the same camera tracking convention as Blender.
Selected car landmarks are approximate metric proxies, not exact extracted
mesh vertices. All proposals still require actual Blender comparison.

## F489: remove the near window obstruction with camera placement

Current camera `(3.9,2.0,1.75)` is only0.10m inside the +X wall atX4.0.
Keep target `(-1.3,16.0,2.10)` and lens20.5mm; change cameraX to3.55.
This places the nearbyY4.5 window/pilaster beyond the right edge while retaining
the far-room target. A canonical R35 rear outer diffuser proxy moves from
x321 to about437px (reference approximately432); a front outer proxy moves
x723→753px (reference approximately760–790). These broad landmarks support
an inward camera correction before changing car or room dimensions.

## F516: lower the camera and represent the partially raised shutter

Keep cameraXY`(.8,11.3)`, targetXY`(-1.3,0)` and lens21mm. Change cameraZ2.30
to1.50m, targetZ−.20 to.80m. Pitch changes from about−12.27° to−3.49°.
This keeps the R35 roof near928px and brings its near inner front corner near
1558px, compared with reference approximately930 and1570px. The NSX windscreen
proxy falls near968px, close to the reference approximately963px.

The reference visibly exposes green exterior beneath the shutter. Its lower
edge is therefore not a measured floor boundary. Keeping the4.75m aperture and
raising the shutter approximately1.10m projects its lower edge near931px;
the source edge is near930px. The closed exterior state inF135 remains possible
with the same physical assembly. A rolling/sliding state should be explicit;
do not shrink the aperture or shear the shutter to match a projected rectangle.

The proposed camera places the2.3m personnel-door top near811px, versus source
approximately798px. Its bottom is occluded by the car, so the visible dark
rectangle cannot establish a shorter physical door. These two images do not
justify replacing the current room8×18×4.8m hypothesis with a new dimension
claim. Root accepted both bounded camera proposals for the next actual probe.
