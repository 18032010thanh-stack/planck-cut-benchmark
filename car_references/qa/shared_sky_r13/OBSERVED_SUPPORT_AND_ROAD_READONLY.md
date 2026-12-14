# S08 observed angular support and road separation — read-only preparation

## Decision before actual G

Keep the production G helper, paint, road material, SUN, gain and exposure unchanged until actual G181 is reviewed against actual F181. The analysis below is a bounded alternative method, **not an implemented candidate or native pass**.

Two independent findings explain why G's entire-upper-hemisphere substitution is risky.

1. The camera sky still uses world-Z colour knots calibrated from ten exact source F166 pixels under the earlier camera. The new F camera uses21.5009mm, so those same pixels now point to different world elevations. The top clear sample moves from Z0.36297 to0.54958 (33.34°); the top cloud sample from0.36971 to0.56351 (34.30°). Palette RGB values were not changed by F. The current palettes repeat their last measured colour from about21.7° all the way to zenith.
2. Replacing every upper direction extrapolates this narrow observed palette over unobserved sky. In the reproduced G quadrature, **81.62% of the signed reduction in upward irradiance lies outside the F-camera view union**, and79.64% lies above the old final colour knot. These two sets overlap; their percentages must not be added.

## Fixed observed support

The union of F-camera frusta over frames144–185, sampled every0.25frame, covers0.55530sr or8.84% of the upper hemisphere on the96×384 quadrature grid. Sampled bounds are azimuth89.53–142.03° and elevation0.30–39.07°. These are sampled bounds, not exact analytic extrema.

This union is only an **upper bound on directly observed sky**: title, actors and architecture obscure some directions. Only the ten sparse F166 measurements directly constrain the colour values. A constant palette above its last knot, interpolation between knots, the licensed panorama's cloud placement and any other supported colours remain inference.

Of1423 old native D hood witnesses recomputed with the F camera,1403 ideal reflection directions fall inside that fixed union. The20 outside directions retain the physical prior in the conservative diagnostic. They are not certified source-sky observations. With a five-degree feather directed inward, the mean hood support is0.9382; median1.0. Rough reflection and actual F181 coverage are still unknown until native data arrives.

## One coherent field to test only if G evidence warrants it

Reproject the same ten measured F166 pixels through the fixed accepted F camera once, preserving their scene-linear RGB values. Build one direction function:

~~~text
L(direction) = prior(direction)
             + support(direction) * (reanchored_colour_field(direction) - prior(direction))
~~~

Support is frozen in world direction for the whole shot; it does not follow the current camera or depend on material, pixel, ray family or output frame. The diagnostic takes the union of frozen source-view frusta and uses an inward five-degree smooth feather. Outside the union, support is exactly zero and physical prior RGB is exactly preserved. The feather is an explicit inference, not measured lighting.

The same resulting field would supply camera, diffuse, glossy, transmission and indirect rays. Existing lower-world radiance and SUN stay unchanged. There is no global normalization, brightness compensation or exposure change.

| Read-only field diagnostic | Upward irradiance | Car front | Driver side | Passenger side |
|---|---:|---:|---:|---:|
| G: old palette over whole upper hemisphere | −65.00% | −25.36% | −19.54% | −39.83% |
| Old palette, limited to fixed view union | −10.64% | 0.00% | −0.385% | −15.50% |
| Reprojected palette, same limited support | −7.78% | 0.00% | −0.123% | −11.71% |

All changes are relative to the old D physical field, unoccluded upper-hemisphere irradiance only. They are not predicted image brightness, visual scores, or actual native transport. Geometry, cloud roughness, indirect bounces and LUT/float32 differences remain native gates. The two limited-support rows diagnose different causes; they are not an optimization sweep.

## Road material is a separate unresolved variable

Actual D181 contains a road colour ramp from linearRGB(0.040,0.018,0.007) to(0.235,0.105,0.043), at input positions0.02 and0.40. Its sourced roughness is remapped to0.82–0.94; metallic0, IOR1.5, specular level0.5 and coat0. The base tint is authored, not a recovered source albedo.

A stricter actual zero-height deck proxy contains332597 pixels. Native DiffuseColor median isRGB(0.111595,0.049938,0.020181), luminance0.060901; p05/p95 luminance0.044692/0.081115. Median view angle is72.90°. In the same actual capture, reconstructed BSDF energy is60.63% glossy and39.37% diffuse, while the separate lightgroup decomposition is85.57% World /14.38% SUN. The decompositions must not be multiplied.

Thus the dark visible road is not explained by albedo alone, despite its low authored base tint. Source encoded RGB cannot uniquely recover albedo or illumination. Keep this material fixed for G, then use the native component result to decide whether a separate material study is justified.

## Reproduction and scope

Run audit_observed_support_readonly.py with the recovered workspace, repository and output paths. Inputs are the pinned actual D component payload/AOVs, licensed cloud HDR, existing spectral evaluator, frozen F camera and ten numeric colour observations. No reference raster is a render input, no local Blender ran, and no production helper was changed.

The JSON includes resource hashes, exact parameter mappings, angular coverage, counterfactual integrals, old native AOV statistics and all uncertainty. Actual F/G images still decide whether this method is needed.
