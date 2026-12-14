# Standalone driver / U02 hand gallery

Status: ready for root to commit; no shared source edit, commit, push or dispatch performed. Local geometry check passed; no local render.

## Commit layout

Copy the files from `ready/` into the repository at their identical relative paths. There are five new files: the standalone script, its request, the separate workflow, and exact byte copies of the two candidate inputs. The existing identity sheet workflow/request and all environment source remain untouched. `workflow.patch` is an apply-ready alternative for the workflow file only; do not apply it after copying that same file.

- `production/pending_uphill_actor/driver_hand_gallery.py`
- `production/pending_uphill_actor/driver_hand_gallery_request.json`
- `production/pending_uphill_actor/uphill-driver-identity/uphill_driver_candidate.py`
- `production/pending_uphill_actor/u02-hand-art/candidate.py`
- `.github/workflows/uphill-driver-hand-gallery.yml`

The candidate input subfolder and leaf names are preserved. Their original scratch paths are recorded in the request. All file hashes are in `commit_files.json`. The candidate source hashes remain:

- Driver: `598cb7b22393bc64d4c9079d750f954fc445a7d77deaa592a7ed5c1603110850`
- Hands: `4bab2b0d0dc8b29c6dfa9b13c023ccf7824ffe5b09792348e98ee9e73b84f9dc`

Request SHA-256: `2ff0f573439c24996f8e8ed3dbf5fb1faad1eae7a95459100c696fc810668f79`. That digest is pinned in the workflow. The request also binds the gallery script, ink/figure/edit/meshink backend and production requirements. It retains the proven identity-preview source hash as its implementation basis. A changed bound file fails before rendering; do not silently substitute another path or candidate.

## One gallery

The12 panels are3 columns ×4 rows: six observed driver faces, five U02 hand states, then one front hoodie torso. The functions are called once per state; there is no inferred animation, interpolation or extra expression. All art uses the same normalized scale:1 unit=200 output pixels. Each panel has its own collection and editable native mesh; labels remain editable Blender font objects. The two candidates' palettes are unchanged, including their existing difference in skin colors.

Render settings:1080×1920, Cycles CPU,8 samples, one frame, emission native paths, **AgX / AgX - Medium Low Contrast**, exposure0/gamma1. The proven vertical36mm sensor /50mm camera stays in place. No environment adapter or meshink calibration change is needed for this independent sheet.

## GitHub operation

The new workflow triggers only when `production/pending_uphill_actor/driver_hand_gallery_request.json` changes on `pip-uphill-environment-20261214`. It uses the existing pinned actions, ubuntu-24.04, Python3.11 and `production/requirements.txt` (bpy4.3.0). It does not dispatch another workflow or touch an environment request. The render guard requires `GITHUB_ACTIONS=true`.

Command executed by that workflow:

```bash
python -u production/pending_uphill_actor/driver_hand_gallery.py --repo . --output driver-hand-gallery-output --render
```

The single artifact `uphill-driver-hand-gallery-<run_id>-<run_attempt>` contains exactly:

1. `UPHILL_DRIVER_HAND_GALLERY.png`
2. `UPHILL_DRIVER_HAND_GALLERY.blend`
3. `UPHILL_DRIVER_HAND_GALLERY_RECEIPT.json`

The blend includes embedded source text and request metadata and opens as editable native objects without executing scripts. The receipt records source/output digests,12 drawing bindings, camera calibration and actual look. It remains `CANDIDATE_VISUAL_REVIEW_PENDING` after rendering.

## Bounded preparation checks

The scratch staging copy contains only the bound drawing/backend files; no Uphill environment module was imported. All12 drawings passed native Cairo/path triangulation and independent projected panel-bound checks. Total art triangles: **4622**. Camera projection error: **0.00011444px**. Static objects have no animation data. No raster texture is present. The workflow patch applies cleanly to the current checkout.

The local check used Blender4.3.2 with the cached native dependencies; GitHub uses the existing pinned production versions. The proven backend API is unchanged. Actual AgX palette appearance and identity/hand quality require inspection of the one resulting PNG; this preparation makes no visual, contact or motion approval.
