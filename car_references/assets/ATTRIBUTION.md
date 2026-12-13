# Reusable asset attribution

BMW M3 E46 by Márcio Meireles / MMC Works, CC BY 4.0.
Original: https://sketchfab.com/3d-models/bmw-m3-e46-f1b00ff37d504629b10031da32bc7497
License: https://creativecommons.org/licenses/by/4.0/
Credited derivative download: RRG314/WorldExplorer3D commit 1a8b9384b07585e6bbb114b644e53f6026104bb8, app/assets/models/vehicles/racing-fleet/road-bmw-m3-e46.glb.
Modifications here: native camera/scene placement, red paint and dirty/bare-metal material states, physical wheel spin/steer, window aperture preparation, selected repair/damage geometry and contact anchors. All remain subject to visual validation.

Tevy architecture/props/foliage: CC0 1.0, exact model pages and hashes in manifest.json.
Nature Palm Kit: Free Game 3D Assets, CC0 1.0, https://3d.freegameui.net/en/models/nature-palm-kit .
Photographic surface maps and sky: Poly Haven, CC0 1.0; inherited verified source hashes are retained in manifest.json. Original asset photographs only, no generated images or video reference pixels.

Title font is the inherited Luckiest Guy font; its original license is in shared/fonts/LuckiestGuy-LICENSE.txt. Retain that file with public font redistribution. Reference video/soundtrack rights are not conveyed by these asset licenses and those source media are not part of this public reusable asset package.

## One-dollar banknote scans — Video 1 money transition

U.S. Government currency design; scans uploaded by ESEMES to Wikimedia Commons.
Copyright status: **public domain, PD-USGov-money**. These images are not labeled
CC0. Copyright permits reuse, modification and redistribution. Source pages
retain the file history and identify currency-image provisions separately from
copyright status.

- Reverse: https://commons.wikimedia.org/wiki/File:US_one_dollar_bill,_reverse,_series_2009.jpg
  — 1225 × 523 pixels; current crop by Salem Leo, restored by Belbury.
- Obverse: https://commons.wikimedia.org/wiki/File:US_one_dollar_bill,_obverse,_series_2009.jpg
  — 1216 × 519 pixels; current crop by Kameron Chia, restored by Belbury.
- Official currency-image guidance: https://www.uscurrency.gov/media/currency-image-use
- Official nominal note dimensions, 6.14 × 2.61 inches:
  https://www.uscurrency.gov/denominations/1

The original JPEGs are unchanged. The Blender material converts them to
monochrome, selects the real reverse/obverse using Geometry Backfacing, and
flips the back-face U coordinate so that its text remains readable. Only
microscopic paper relief is procedural; visible engraving comes from the
verified scans. No pixels from the reference video are used as textures.
Exact download URLs, byte sizes and SHA256 locks are in manifest.json.
CURRENCY_SOURCE_RECORD.json and CURRENCY_COMMONS_IMAGEINFO.json preserve the
source and copyright evidence. Actual material appearance awaits GitHub QA.

## Cordless drill — Video 1 garage repair

Drill 01 by Fernando Quinn / Poly Haven, **CC0 1.0**.
Original model: https://polyhaven.com/a/Drill_01
License and explicit asset redistribution permission: https://polyhaven.com/license
Original files: https://api.polyhaven.com/files/Drill_01

The original glTF, binary geometry and 1K photographic PBR maps are downloaded
unchanged and locked individually in manifest.json. The source contains 2,926
triangles and is approximately 0.185 m tall. The S11 adapter uses a uniform
scale, fitted pose, structural hand/contact locators and a small shader hue
adjustment toward the observed warm yellow. No video-reference pixels or
new generated imagery are used. Mesh shape, original normal/roughness maps
and rubber/metal detail are retained. Actual F225 import, contact, material
and camera checks on GitHub remain pending; this is not ASSET_READY.

DRILL_SOURCE_RECORD.json records provenance, rights and candidate boundaries.
Source-page preview artwork is for analysis only and is not redistributed.

## Older-design USD100 seller bundle — Video 1 S19/S20/S21

US Government banknote designs, public domain under the source pages' PD-USGov-money / PD-Art markings. These images are not CC0. The selected 1990 small-portrait design matches the observed older-design 100-denomination layout; the exact reference series is unreadable.

- [Obverse](https://commons.wikimedia.org/wiki/File:US_$100_1990_Federal_Reserve_Note_Obverse.jpg): `8358d9a51ddfe8faa4401fc50a0769739e11226e5474ef3d0e6b9daef312012b`; 1160×480 pixels.
- [Reverse](https://commons.wikimedia.org/wiki/File:US_$100_1990_Federal_Reserve_Note_Reverse.jpg): `401f878677744fc77bae6650eb323dba1ff57196001a1a29dc9029f6e21fd7e9`; 621×263 pixels.

Derivatives: native physical paper bundle and pale central strap, muted image saturation, full original obverse/reverse images mapped to the two physical note faces. No reference-video pixels are used as materials. Whole bundle scene scale, thickness and hand depth remain inferred candidates until actual GitHub/contact QA. Source file history and license evidence are retained in CASH_SOURCE_RECORD.json.

## Belfast Sunset (Pure Sky) — coastal late-cloud structure

- Photography: Dimitrios Savva; processing: Greg Zaal; sky edits: Jarod Guest.
- Source: https://polyhaven.com/a/belfast_sunset_puresky
- License: CC0-1.0; asset use and redistribution permitted: https://polyhaven.com/license
- Original 2048×1024 Radiance HDR, 4,563,204 bytes; SHA256 `273003109ca1cfb798ce6b96e09ac8440f763d0ef0c376bbe77492613540b4a3`.
- Downloaded bytes also match the official API MD5 `4bb56d6163ef1c7ec762e4a7ef8ede81`.
- Used only as independently photographed cloud structure; sparse native colour nodes control the observed time lapse. Native image QA remains pending.

## Cloud Layers — persistent S16 lower cloud bank

- Author: Greg Zaal. Source: https://polyhaven.com/a/cloud_layers
- License: CC0-1.0; use and redistribution: https://polyhaven.com/license
- Official 4096 × 2048 Radiance HDR, 27,763,254 bytes; SHA256 `1c2433a73ea245e376f0f57471938c3f2a713c3a6101ef962fa6022389ee7e6f`. Actual GitHub download and header verified in run 49179572027.
- Derivative: native Blender scalar coverage and local log-luminance field, advected through a finite world-space lower cloud bank. Photographed land and horizon are excluded. The upper cirrus layer is a project-authored analytic field. Neither uses reference-video pixels.
- This candidate replaces the earlier S16 rotating/crossfading cloud chain. The previous Belfast source remains retained for traceability and other approved uses; its old S16 appearance is not an acceptance baseline. Native morphology, spectral appearance, packed-image persistence and continuous motion still require QA.
