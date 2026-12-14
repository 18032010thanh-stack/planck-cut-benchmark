# Hosted Ubuntu22 / Noble container F500 compatibility canary

## Scope and status

Candidate only. No native container render has run at authoring. The existing
production workflow, shared render request, dependency installer, Blender
installer, render driver, scene code, and verification guards are unchanged.
There is no visual pass, motion pass, no-slip pass, or bit-identical hosted24
output claim.

The separate workflow uses one hosted `ubuntu-22.04` job and an official Ubuntu
24.04 job container. This avoids a second plan-job queue while retaining the
existing plan/source/asset checks within one immutable checkout. The separate
request contains only **F500, 720×1280, 32 samples, 4 threads, saved/reopened
scene**, with no component probe or S23 static-pose opt-out. The existing native
volume/contact/wheel/reopen implementation executes normally.

## Files to publish together

- `.github/workflows/car-noble-container-canary.yml`
- `car_references/infra/noble_container_canary.py`
- `car_references/infra/noble_container_canary_request.json`
- This handoff.

The new request is the sole push trigger for the new workflow on the production
branch. `workflow_dispatch` is also declared. Neither trigger reads the shared
batch request. Do not add a broad path trigger or dispatch the full H batch
before this canary is reviewed. No commit, push, or dispatch was performed by
the author.

## Exact base and unchanged renderer

The public Docker registry returned this official `library/ubuntu:24.04` index;
the downloaded index's computed SHA256 equalled its `Docker-Content-Digest`:

- Index: `sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391`.
- Selected Linux/amd64 manifest:
  `sha256:b7521181b30c566b297c6b60a0a59124213353c05552c67c76285ffef2866486`.
- Official image metadata: Ubuntu 24.04, source
  `https://git.launchpad.net/cloud-images/+oci/ubuntu-base`, image creation
  `2026-11-20T00:00:00Z`.
- Workflow uses the immutable index digest, not a moving tag alone.
- Unchanged Blender archive SHA256:
  `4da1c956673c0485e63054e563ee69198cc8f80d8157dd7592dffc8a6a5592e6`.
- Runtime helper additionally requires Blender 4.3.2 build `32f5fdce0a0a`, records
  the executable SHA256, and fails for unresolved Blender/OpenVDB ELF libraries.

The host kernel/CPU and installed Noble package revisions can differ from a
hosted24 VM. The preflight records kernel, CPU architecture, exact package
versions, libc, system Python/SOABI, OpenVDB extension hash/linkage, NumPy,
Blender hash/linkage, Node and ffmpeg versions. Exact same distribution and
Python ABI do not imply pixel-identical output; actual canary evidence is
required.

## Bootstrap and runtime details

The minimal official container retains root, uses an explicit Bash shell,
and asserts Ubuntu 24.04/Noble/amd64 before package installation. It installs
real `sudo` so the existing installer works without modification, plus Git,
CA certificates, curl, xz, zstd, system Python and Node. Checkout/action Node
is supplied by the GitHub runner; system Node is for the existing GLB decoder.

Only the official Ubuntu archive/security sources and the official bundled
archive keyring are used. The initial minimal image has no CA bundle, so this
short bootstrap uses public HTTP archive transport with mandatory GPG signature
verification intact. The existing `setup_dependencies.py` then uses its
unchanged signed HTTPS sources and installs the same F500-specific
`python3-openvdb`, `python3-numpy`, EGL/OpenGL, ffmpeg and asset-codec packages.
No alternate Python, pip OpenVDB wheel, fake sudo, graphics backend, renderer,
lowered samples, guard bypass, privileged container, or local render is added.

Mesa/X11/Wayland/font shared libraries missing from a minimal container are
installed from Noble; preflight `ldd` fails if required dependencies remain
unresolved. Rendering keeps `LIBGL_ALWAYS_SOFTWARE=1`,
`MESA_GL_VERSION_OVERRIDE=4.5`, Cycles CPU, the existing pinned Blender setup
and cache key. `CAR_OPENVDB_PYTHON=/usr/bin/python3` binds OpenVDB to the actual
CPython3.12 Ubuntu extension, separate from Blender Python.

All paths remain the existing relative workspace/artifact paths and supplied
`HOME`, `GITHUB_WORKSPACE`, `RUNNER_TEMP` values. The workflow does not assume
hosted VM absolute paths or rewrite HOME. Asset-cache fallback is revalidated
by the existing locked manifest/decoder receipts. JavaScript actions remain
the same 40-character pins as production.

## Evidence and pass boundary

Artifacts are `car-noble-canary-evidence-RUN-ATTEMPT`,
`car-noble-canary-frames-RUN-ATTEMPT`, and
`car-noble-canary-scenes-RUN-ATTEMPT`. Uploads run even after failure.

The preflight binds runtime metadata to run, attempt, source SHA, plan hash,
request hash, workflow hash and helper hash. The postflight requires the
unchanged production driver's technical pass for exactly F500, actual PNG and
scene hashes, a nonempty native VDB with zero float32 round-trip error,
system-Python extension identity, native contact/wheel receipts, packed volume
data after reopen, and SHA-matched bundled volume sidecars. Its additional
receipt binds the runtime, native receipts, PNG, scene and VDB. It never edits
an old native receipt or changes its pass criteria.

Postflight result must be:
`NOBLE_CONTAINER_F500_NATIVE_COMPATIBILITY_PASS_NOT_VISUAL_OR_MOTION_PASS`.
It remains necessary to inspect the actual frame against the comparable native
baseline and inspect the returned runtime/package differences. Existing physical
trajectory risks remain open; a container pass does not approve them.

## Replaying queued F/E2/G without a false source identity

Already queued jobs retain their original `runs-on`; a new workflow does not
change those runs. Do **not** check out an old source SHA while letting plan or
render verification see a different `GITHUB_SHA`. Do not overwrite GitHub's
source identity or relax either SHA guard.

After this native canary passes, the safe replay is a new immutable commit
derived from each desired old production source, adding only the reviewed
container workflow/transport helper. Keep that source's render request,
rendering modules, manifests, profiles, fonts and assets byte-identical.
Before dispatch, produce an explicit tree-diff receipt whose only additions
are the reviewed transport files; record original-source SHA and replay-commit
SHA as distinct values. Checkout the **actual replay commit** and let the
existing plan and renderer bind to its real `GITHUB_SHA`. This is a byte-exact
production-source replay under a new infrastructure commit, not a claim that
the old commit itself acquired a new workflow. New plan/run IDs are expected.

The single-frame workflow in this handoff intentionally cannot run a whole
batch. A later reviewed full workflow can reuse the production job matrix and
original request while moving both plan/render jobs to hosted22/Noble. That
change must follow the compatibility evidence; it is not made here.

## Local verification performed

Passed Python AST parse, YAML parse, Bash syntax for every run step, existing
request validator, exact one-job F500 coverage, existing dependency selector
requiring OpenVDB for F500, and all existing action-pin lengths. Checked the
postflight field schema against the actual R13C native F500 receipt
(`49223444001`, attempt1, source `40329f3cf9b72c92e68cf6056b5bc34881186468`).
Nineteen actual C500 schema/identity checks passed, including the downloaded
PNG SHA256, exact converter module path, contact/wheel fields, reopened packed
volume fields, scene receipt and bundled-sidecar/conversion hash bindings.
The actual scene filename is `VIDEO_01_ENV_V01_S23_F000500.blend`; the sidecar
path is relative under `volumes/`. Scene/VDB bytes were not downloaded for this
local schema check. Calling the new runtime helper locally also failed at its
GitHub-only guard before writing a receipt or invoking Blender.
No local apt, Docker, Blender setup or render was executed. These checks do not
establish native runtime success.

## Primary documentation

- GitHub job containers and explicit shell override:
  https://docs.github.com/en/actions/how-tos/write-workflows/choose-where-workflows-run/run-jobs-in-a-container
- GitHub hosted runner filesystems and supplied path variables:
  https://docs.github.com/en/actions/reference/runners/github-hosted-runners
- Official Ubuntu image:
  https://hub.docker.com/_/ubuntu
- Official manifest API used for the digest verification:
  https://registry-1.docker.io/v2/library/ubuntu/manifests/24.04

