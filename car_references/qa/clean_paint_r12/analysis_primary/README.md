# Primary source basis for the offline component processor

These are unchanged source files fetched from the official Blender **v4.3.2**
and FFmpeg **n7.1.6** tags. `SOURCE_INDEX.json` records the original raw URL,
byte count and SHA-256 for every retained file. The analysis program verifies
those hashes before reporting a result. Failed lookups were not retained or
used as evidence.

## Cycles pass reconstruction

`cycles_pass.cpp` defines `include_albedo` as false by default. For Diffuse,
Glossy and Transmission Direct/Indirect it chooses the corresponding Color
pass as `divide_type`. Color itself is sample-normalized without exposure;
the light passes receive exposure. Volume Direct/Indirect do not have a
Color divisor.

`cycles_pass_accessor.cpp` selects the light-path conversion for noisy passes
with a color divisor. Denoised passes take a different path, and light-group
Combined does not support denoising. `cycles_film_read.h`, function
`film_get_pass_pixel_light_path`, divides by the accumulated color and applies
exposure; the sample scale cancels in that division. Therefore the exported
Color must be multiplied back into each normalized Direct/Indirect pair.

The component sum used by the processor is:

```
DiffuseColor * (DiffuseDirect + DiffuseIndirect)
+ GlossyColor * (GlossyDirect + GlossyIndirect)
+ TransmissionColor * (TransmissionDirect + TransmissionIndirect)
+ VolumeDirect + VolumeIndirect + Emission + Environment
```

Its target is **Noisy Image**. The processor reports the residual rather than
assuming numerical closure, especially for transparent backgrounds, shadow
catchers, zero-color channels, filtering and floating-point storage. It does
not mistake a noisy/denoised difference for a missing physical light source.

`cycles_film_light_passes.h` writes light-group contributions separately from
the BSDF partition, including directly visible background/emission and
transport that encounters those emitters later. The WORLD/SUN/OTHER sum is a
second reconstruction of the same total. It is never added to the BSDF sum;
no cross-light/coat decomposition is inferred from their marginal fractions.

## Position, Normal and direction limits

`cycles_film_data_passes.h` writes Position only for sample zero and writes
the shader's average normal into the Normal pass. `cycles_pass.cpp` disables
sample filtering for Position but not Normal. Thus Position is an unfiltered
first-sample hit, while Normal is averaged. Under motion blur they need not
refer to the recorded central mesh/camera pose. The 5 mm hood surface test
rejects off-surface hits and reports how many it rejected; an empty hood mask
is an unresolved measurement condition, not permission to enlarge a mask.

`cycles_blender_light.cpp` transfers the actual SunLight angle unchanged.
The RNA source `blender_rna_light.cc` defines it as the apparent angular
diameter. The central SUN direction comes from the light object's +Z axis
(opposite its emitted -Z direction). Reflection alignment is a diagnostic
candidate only; broad glossy lobes and a sample-averaged normal do not justify
declaring a highlight visually correct.

## Exact float decoder

`ffmpeg_exr_n7.1.6.c`, in its FLOAT pixel path, copies the incoming uint32
pattern when no transfer function is selected and gamma equals one. The
processor uses `-apply_trc gamma -gamma 1`; here `gamma` selects the
unspecified/null TRC branch, not a display gamma curve. It requests
`+gbrapf32le`, which disables pixel-format conversion. The independently
written ZIP16 fixture proves the actual installed decoder's bit-preserving
behavior, channel order, scanline/chunk ordering and alpha behavior. It
includes negative values, values above one, NaN payloads, infinities, signed
zero and subnormals. No FFmpeg encoder is used to manufacture that proof.

## Licenses

Blender's retained Cycles sources carry Apache-2.0 notices; the Blender RNA
source carries GPL-2.0-or-later. Complete license texts already retained by
this project are in `../blender432_source/Apache-2.0.txt`,
`../blender432_source/GPL-2.0-or-later.txt` and
`../blender432_source/COPYING-Blender-GPL.txt`.

The FFmpeg EXR decoder carries LGPL-2.1-or-later. Its complete upstream
license text is retained here as `FFmpeg-LGPL-2.1.txt`. Copyright/license
headers in all source files remain intact. These source copies document
diagnostic behavior; they are not compiled or substituted into Blender or
FFmpeg.
