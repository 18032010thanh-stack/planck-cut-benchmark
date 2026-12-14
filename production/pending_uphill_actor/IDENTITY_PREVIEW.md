# Independent native identity preview

`identity_preview.py` prepares one **1080 × 1920** comparison sheet through the existing `ink` and `stage/meshink.py` backend. The nine panels contain seven head/torso states, separate worn/held glasses, and four sleeve samples. Every sample uses the same normalized scale: **one drawing unit = 200 output pixels**. There are no actor poses, film timing, reference pixels, scene assets, or generated images in this utility.

The script remains outside the shared checkout. Its current inputs are the two candidate modules in `production/pending_uphill_actor/`: `uphill_identity_drawings_candidate.py` and `uphill_passenger_candidate.py`. The JSON report records repository HEAD and binds each actual file hash, including any draft source independently of its commit status.

## Exact future GitHub command

After copying this script into `production/pending_uphill_actor/identity_preview.py`, use the current Python 3.11 / `bpy==4.3.0` production environment:

```sh
python -m pip install --disable-pip-version-check -q -r production/requirements.txt
python -u production/pending_uphill_actor/identity_preview.py --repo . --output identity-preview-output --render
```

Upload `identity-preview-output/` as one artifact. No existing film request or workflow should be dispatched by this script. A normal checkout supplies the needed modules; a sparse checkout must retain root `ink.py`, `figure.py`, `edit.py`, `stage/meshink.py`, both candidate modules, this utility, and `production/requirements.txt`.

Outputs from that future command:

- `UPHILL_IDENTITY_PREVIEW.png`: labelled native render, 1080 pixels wide.
- `UPHILL_IDENTITY_CANDIDATE.blend`: packed standalone candidate. Heads, torsos, sleeves, glasses, labels, and panels remain separate editable objects. Source scripts are embedded as Text datablocks. Opening it needs no source imagery or script execution.
- `IDENTITY_PREVIEW_CHECK.json`: source hashes, runtime versions, object/function bindings, projected bounds, topology counts, and output hashes. Its status remains candidate/review pending.

**No local render or GitHub dispatch was performed.** The local invocation used `--check-only`, which writes only the JSON report and never saves an image or blend. Without `--render`, geometry-only checking is also the default.

## API compatibility findings

- **Dependency mismatch:** `uphill/requirements.txt` omits Cairo, Shapely, and Earcut. Use the existing **production** requirements above. `figure` also imports `edit`, whose Pillow/imageio dependencies are already included there; no raster or audio function is invoked.
- **Camera convention:** `meshink` assumes a 540 × 960 drawing plane and a perspective vertical sensor. The utility explicitly sets a 36 mm vertical sensor, 50 mm lens, square pixels, and 1080 × 1920 output. An orthographic camera or inherited Uphill horizontal sensor would produce a misleading comparison.
- **Normalized calls:** each candidate internally scales authored paths by `1/200`. The sheet supplies a uniform outer scale of 100 drawing pixels. No male head/body is substituted for the girl, and no identity is stretched to fit a panel.
- **Static visibility:** `Cel.done()` ordinarily creates visibility keys. The utility clears those keys and exposes all comparison objects at frame 1; it does not create an animation sequence.
- **Accessory contract:** the pickup head never draws glasses. The preview calls the accessory explicitly; `uncovered=True` is used only with the supported soot `reply_454` state. No unsupported clean uncovered face is requested.
- **Native fill contract:** current `meshink` fills only six-digit opaque RGB paths. The candidates satisfy this; the held glasses retain outline lenses instead of relying on ignored alpha fills. No candidate drawing-call incompatibility occurred in the geometry check.

## Check performed and remaining limit

The existing local Blender 4.3.2 built **22 candidate drawing meshes** and 26 editable text labels; all were inside their intended panel bounds, and actual camera projection agreed with the backend convention. No raster material was present. The local scratch dependencies use Earcut 2.0.0, whereas the production requirements pin Earcut 1.0.3; both expose the used `triangulate_float64` API. The report records the exact local versions and does not claim runtime or pixel equivalence to GitHub's Blender 4.3.0 environment.

This verifies that the candidate calls produce native geometry and fit the sheet. Likeness, color, facial construction, clothing, soot appearance, and future prop/hand contact still require the actual rendered preview and later film review. A neutral sheet cannot approve camera fitting or action timing.
