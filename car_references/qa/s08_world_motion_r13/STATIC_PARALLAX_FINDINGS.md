# S08: independent source motion exposes a relative camera error

Status: **read-only cause established at F181; no replacement camera or native pass**.

The examined production baseline is commit
`06a153a47146c997b38e84fe0801640e17d84976`. Its S08 F camera module is
SHA-256 `0b66c274c994399929928361dc6ffbcdb4b31d03b32cf093720025bcbba91af4`.
The bank candidate and all T/U production dependencies remain unchanged.

## Independent observation

Traditional SIFT descriptors were matched between exact source frames, in the
left facade region. Mutual ratio matching and a 3 px robust homography selected
consistent pairs. The homography is only a correspondence diagnostic: it is not
a production warp or evidence that the buildings occupy one plane. No current
world positions or current-camera projections were used to select these pairs.
The recorded local diagnostic OpenCV version is **4.11.0**; this does not change
any pinned native render or morph runtime.

Distinctive scaffold intersections, roof corners, and window openings were
also inspected side by side. Five F166 → F156 pairs and six F166 → F181 pairs
are explicitly marked as manually reviewed in `SOURCE_STATIC_MATCHES.json`.
The other pairs remain automatic observations, with the usual risk of repeated
window textures. Source frames are 1080 × 1920, indexed from zero at 24 fps.
The original video hash and all three decoded PNG hashes are recorded in the
data file. Private source-image boards are not included in this repository.

| Source pair | Robust inliers | Image correspondence RMS | Median camera epipolar distance | Manually reviewed subset |
| --- | ---: | ---: | ---: | ---: |
| F166 → F156 | 122 | 1.203 px | 8.814 px | 5 pairs; median 7.281 px, range 6.577–9.470 px |
| F166 → F181 | 79 | 1.293 px | 41.680 px | 6 pairs; median 42.268 px, range 40.467–42.499 px |

The F181 automatic P5–P95 range is 40.128–42.512 px. The source coordinates of
manually inspected pairs carry a 3 px uncertainty at each endpoint; the early
F156 discrepancy is therefore weaker evidence than the large, consistent
F181 discrepancy. Subpixel descriptor coordinates are not subpixel semantic
certainty.

## What this rules out

For each point in F166, the current F camera defines a ray. Every possible
world point on that ray projects onto one epipolar line in F181. Distance from
the observed F181 point to that line is a lower bound on target-image error,
even if each point is allowed its own arbitrary projective depth. Physically
admissible facade depths cannot improve on that lower bound.

The approximately 42 px F181 error therefore cannot be repaired merely by
moving the eight palms, changing facade depths, or choosing a different fixed
F166 backprojection height. The earlier world authoring roundtrip proved
internal consistency at F166; it did not establish correct late parallax.

This identifies a mismatch in the relative camera/lens/trajectory model. It
does **not** uniquely identify pitch as the cause: the matched region is a
narrow band on the left of the image, and no camera metadata is available.
Likewise, the old authored car trajectory is not an observed ground truth.

## Reproduction and next bounded correction

Run:

```bash
python car_references/qa/s08_world_motion_r13/audit_static_parallax.py \
  --output car_references/qa/s08_world_motion_r13/STATIC_PARALLAX_AUDIT.json
```

This reads only frozen numeric source correspondences and the hash-pinned
camera module. It does not require Blender or the source raster images.
Inverse-projection roundtrip error is below 3.5 × 10⁻¹³ px, and synthetic points
at three unfitted depths remain on their epipolar lines within 4.6 × 10⁻¹³ px.
These are checks of the diagnostic, not measures of visual similarity.

A replacement candidate should constrain static source correspondences and
the existing measured car optics, windshield, silhouette and road contacts
together across F156/F166/F181, with a continuous camera/car path. The vehicle
mesh scale, ground contact and measured source uncertainty remain constraints;
the unaccepted old car pose need not be frozen as truth. Background geometry
must remain fixed in world space. Independent intermediate frames must test
the resulting motion before any native acceptance.

No replacement solve, production change, local render, or similarity claim
is part of this report.
