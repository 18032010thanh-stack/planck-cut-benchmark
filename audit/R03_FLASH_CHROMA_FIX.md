# R03 — measured white-flash chroma correction

## Actual failure and root cause

Risk04 F0366 native PNG `255bbcf218614a77f96cacc39925a5bbf8ff9e24565634ba40337b5223328324` contains a red hoodie. The original finished diagnostic turned its selected red pixels nearly gray: median RGB194,193,191, versus the mathematically expected239.33,177.67,170.33 for the measured2/3 wash toward RGB252. Source title yellow remained pale yellow, while the original finished title became almost neutral.

The production overlay/ASS chain supplies subsampled YUV420. The full-frame FFmpeg drawbox blends a shared chroma sample repeatedly for its covered luma pixels. A white wash therefore removes much more chroma than the requested alpha. A direct native-frame probe reproduced the failure.

## Narrow correction

Only `shared/tools/post_effects.py` changed: `flash_filters` now prefixes the nonempty measured flash chain with `format=rgb24`. Each packed-RGB pixel receives one blend. The alpha table, frame enables, white target, typography ordering, dissolve and high-five effects are unchanged. Empty excerpt flash ranges still return an empty string.

Post source SHA256: `9563e2cff94807dbbc388aecc50fefded10ce0e9179ae15df444e868c2639a0c`.

## Verification

The actual same-frame finished MP4 was regenerated from the identical GitHub PNG through the unchanged diagnostic helper. Its SHA256 is `6ec0ad9d10425314ffb3e922989a0b779f5649407e8eb2bc80768dc0f671267c`. Visual inspection confirms pale-yellow title, pale-red hoodie and brown machine detail under the white wash. Before/after and expected channel measurements are retained in `qa/r03/flash_chroma_native_validation.json`. The prior failed PNG, MP4, receipt and encode evidence were preserved separately.

The existing bounded599-frame effects regression passes: actor/background dissolve stages, title wash ordering, exact RGB252 white frames364–365, high-five repeated pairs, normal color return598 and599-frame length. This is a technical regression only; it is not labeled a Blender-rendered clip. All non-flash function ASTs in the production module remain identical.

## Honest nonflash scope

The full final pipeline runs the RGB format conversion before conditional flash filters. On native F0161 and F0599 through the normal overlay and final YUV420 conversion, mean absolute RGB channel differences outside a flash are1.05 and1.12/255; p99 differences are2 and3. Sparse saturated chroma edges reach50/255. Interior yellow title shifts253,253,0 to252,252,0. These are color conversion/resampling differences, so the entire final encoded output is not claimed to be pixel-identical outside the flash range. Short diagnostic ranges with no renovation flash do not insert this conversion.

No native render dependency changed. The active c73 native variant is untouched, and already verified Risk04 d8 native PNGs retain their identity. The final finishing closure must bind the new post-production hash. No Blender rerender is required for this correction.
