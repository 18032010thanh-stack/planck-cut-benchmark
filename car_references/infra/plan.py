#!/usr/bin/env python3
"""Validate one explicit render request and make bounded GitHub job chunks."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess

if __package__:
    from .character_activation import validate_declaration, load_verified_activation
else:
    from character_activation import validate_declaration, load_verified_activation

ROOT = Path(__file__).resolve().parents[2]
STAGES = {"env_canary", "env_motion", "env_full", "actor_canary", "actor_motion", "final"}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def relative_path(value: str, prefix: str = "car_references") -> Path:
    if not isinstance(value, str) or Path(value).is_absolute():
        raise ValueError("Expected a repository-relative path")
    result = (ROOT / value).resolve()
    if not result.is_relative_to((ROOT / prefix).resolve()):
        raise ValueError(f"Path leaves {prefix}: {value}")
    return result


def integer(value, name: str, minimum: int, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be an integer in {minimum}..{maximum}")
    return value


def validate_request(request: dict) -> dict:
    if not isinstance(request, dict):
        raise ValueError("Request must be a JSON object")
    request = dict(request)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}", request.get("request_id", "")):
        raise ValueError("request_id must be a short filename-safe identifier")
    if request.get("stage") not in STAGES:
        raise ValueError(f"stage must be one of {sorted(STAGES)}")
    frames = request.get("frames")
    if not isinstance(frames, list) or not frames:
        raise ValueError("frames must be a nonempty explicit list of zero-based reference frames")
    for frame in frames:
        integer(frame, "frame", 0, 999999)
    if frames != sorted(set(frames)):
        raise ValueError("frames must be unique and sorted; requests never silently reorder or deduplicate")
    validate_declaration(request)
    if "character_method_diagnostic_frames" in request:
        if not __package__:
            import sys
            sys.path.insert(0, str(ROOT))
        from car_references.characters.method_canary import ALLOWED_FRAMES
        method = request["character_method_diagnostic_frames"]
        if (not isinstance(method, list) or not method
                or any(type(v) is not int for v in method)
                or method != sorted(set(method))
                or not set(method).issubset(ALLOWED_FRAMES)
                or not set(method).issubset(frames)
                or request["stage"] != "env_canary"
                or request.get("save_blend") is not True
                or request.get("audit_mode") or request.get("native_shot_overrides")
                or set(method).intersection(request.get("component_probe_frames", []))
                or set(method).intersection(request.get("s07_uv_onset_diagnostic_frames", []))):
            raise ValueError("Character method research requires saved F116/F293/F309/F317/F332/F534/F546/F558/F573/F576/F622 canaries; it is not production or accepted environment footage")
    if "s24_single_camera_diagnostic_frames" in request:
        if __package__:
            from .s24_single_camera_diagnostic_r18 import validate_request as validate_single_camera
        else:
            from s24_single_camera_diagnostic_r18 import validate_request as validate_single_camera
        validate_single_camera(request)
    if "s24_front_bridge_diagnostic_frames" in request:
        if __package__:
            from .front_bridge_diagnostic_r19 import validate_request_scope as validate_front_bridge
        else:
            from front_bridge_diagnostic_r19 import validate_request_scope as validate_front_bridge
        validate_front_bridge(request)
    if "s24_foreground_wheel_bridge_diagnostic_frames" in request:
        if __package__:
            from .foreground_wheel_bridge_diagnostic_r19 import validate_request_scope as validate_wheel_bridge
        else:
            from foreground_wheel_bridge_diagnostic_r19 import validate_request_scope as validate_wheel_bridge
        validate_wheel_bridge(request)
    if "s07_semantic_transition_frames" in request:
        semantic = request["s07_semantic_transition_frames"]
        if (not isinstance(semantic, list) or not semantic
                or any(type(v) is not int for v in semantic)
                or semantic != sorted(set(semantic))
                or not set(semantic).issubset(set(range(144, 152)))
                or not set(semantic).issubset(frames)
                or request.get("audit_mode") or request.get("native_shot_overrides")):
            raise ValueError("Semantic S07/S08 edits require explicit same-frame transition pairs144..151 without shot override or audit substitution")
    if "s07_uv_onset_diagnostic_frames" in request:
        if __package__:
            from .s07_uv_onset_diagnostic_r18 import validate_request as validate_uv_onset
        else:
            from s07_uv_onset_diagnostic_r18 import validate_request as validate_uv_onset
        validate_uv_onset(request)
    if "component_probe_frames" in request:
        probes = request["component_probe_frames"]
        if (not isinstance(probes, list) or probes != sorted(set(probes))
                or any(isinstance(v, bool) or not isinstance(v, int) for v in probes)
                or not set(probes).issubset({181, 290, 515})
                or not set(probes).issubset(frames)
                or request["stage"] != "env_canary"):
            raise ValueError("Component probes require explicit F181/F290/F515 canary frames in this request")
    if "s23_pose_diagnostic_frames" in request:
        diagnostic = request["s23_pose_diagnostic_frames"]
        if (not isinstance(diagnostic, list) or not diagnostic
                or any(isinstance(v, bool) or not isinstance(v, int) for v in diagnostic)
                or diagnostic != sorted(set(diagnostic))
                or not set(diagnostic).issubset({500, 508, 515, 522, 530})
                or not set(diagnostic).issubset(frames)
                or request["stage"] != "env_canary"):
            raise ValueError("Static S23 optics diagnostics require explicit supported canary frames; they are not production motion")
    if "s23_joint_diagnostic_frames" in request:
        joint = request["s23_joint_diagnostic_frames"]
        if (not isinstance(joint, list) or not joint
                or any(isinstance(v, bool) or not isinstance(v, int) for v in joint)
                or joint != sorted(set(joint))
                or not set(joint).issubset({500, 512, 515, 525})
                or not set(joint).issubset(frames)
                or request["stage"] != "env_canary"
                or request.get("s23_pose_diagnostic_frames")
                or request.get("audit_mode")
                or request.get("native_shot_overrides")
                or set(joint).intersection(request.get("component_probe_frames", []))):
            raise ValueError("R15 joint diagnostics require their explicit static canaries without legacy pose, motion, audit or same-frame component-probe substitution")
    if "s23_ground_diagnostic_frames" in request:
        ground = request["s23_ground_diagnostic_frames"]
        if (not isinstance(ground, list) or ground != [515]
                or any(type(v) is not int for v in ground)
                or not set(ground).issubset(frames)
                or not set(ground).issubset(request.get("s23_joint_diagnostic_frames", []))
                or request["stage"] != "env_canary" or request.get("save_blend") is not True
                or request.get("s23_physical_clock_diagnostic_frames")
                or request.get("audit_mode") or request.get("native_shot_overrides")
                or set(ground).intersection(request.get("component_probe_frames", []))):
            raise ValueError("Fixed-ground diagnostics require saved static joint F515 only; physical history and production remain excluded")
    if "s23_physical_clock_diagnostic_frames" in request:
        physical = request["s23_physical_clock_diagnostic_frames"]
        if (not isinstance(physical, list) or physical != [515]
                or any(type(v) is not int for v in physical)
                or not set(physical).issubset(frames)
                or request["stage"] != "env_canary"
                or request.get("save_blend") is not True
                or request.get("s23_pose_diagnostic_frames")
                or request.get("s23_joint_diagnostic_frames")
                or request.get("audit_mode") or request.get("native_shot_overrides")
                or set(physical).intersection(request.get("component_probe_frames", []))):
            raise ValueError("Physical-clock diagnostics require saved F515 only, without production, old pose, audit, transition or same-frame component-probe substitution")
    if "s24_front_flight_diagnostic_frames" in request:
        if __package__:
            from .front_flight_diagnostic_r18 import validate_request_scope
        else:
            from front_flight_diagnostic_r18 import validate_request_scope
        validate_request_scope(request)
    if "s24_front_shell_diagnostic_frames" in request:
        front = request["s24_front_shell_diagnostic_frames"]
        if (not isinstance(front, list) or not front
                or any(type(v) is not int for v in front)
                or front != sorted(set(front))
                or not set(front).issubset({592, 593, 596, 598, 606})
                or not set(front).issubset(frames)
                or request["stage"] != "env_canary"
                or request.get("save_blend") is not True
                or request.get("audit_mode") or request.get("native_shot_overrides")
                or set(front).intersection(request.get("component_probe_frames", []))):
            raise ValueError("R04 front-shell diagnostics require saved explicit supported stills, not production or motion")
    if "s24_metric_camera_diagnostic_frames" in request:
        metric = request["s24_metric_camera_diagnostic_frames"]
        if (not isinstance(metric, list) or not metric
                or any(type(v) is not int for v in metric)
                or metric != sorted(set(metric))
                or not set(metric).issubset({606, 614, 622})
                or not set(metric).issubset(frames)
                or request["stage"] != "env_canary"
                or request.get("save_blend") is not True
                or request.get("audit_mode") or request.get("native_shot_overrides")
                or set(metric).intersection(request.get("component_probe_frames", []))
                or any(set(metric).intersection(request.get(key, [])) for key in request
                       if key.endswith("_diagnostic_frames")
                       and key not in {"s24_metric_camera_diagnostic_frames", "character_method_diagnostic_frames"})):
            raise ValueError("R17 metric camera research requires saved F606/F614/F622 canaries without other same-frame diagnostics, audit, override or production/motion activation")
    integer(request.get("width"), "width", 16, 7680)
    integer(request.get("height"), "height", 16, 7680)
    integer(request.get("samples"), "samples", 1, 4096)
    integer(request.get("max_parallel"), "max_parallel", 1, 20)
    if not isinstance(request.get("save_blend"), bool):
        raise ValueError("save_blend must be boolean")
    request["threads"] = integer(request.get("threads", 4), "threads", 1, 8)
    request["render_timeout_minutes"] = integer(
        request.get("render_timeout_minutes", 40), "render_timeout_minutes", 10, 350
    )
    if request["stage"] in {"env_full", "final"} and "chunk_size" not in request:
        raise ValueError("Full production requires an explicitly calibrated chunk_size")
    limit = 8 if request["stage"] in {"env_canary", "actor_canary"} else 32 if request["stage"] in {"env_motion", "actor_motion"} else 256
    default = 6 if request["stage"] in {"env_canary", "actor_canary"} else 8
    request["chunk_size"] = integer(request.get("chunk_size", default), "chunk_size", 1, limit)
    if "frame_count" in request:
        integer(request["frame_count"], "frame_count", 1, 1000000)
        if frames[-1] >= request["frame_count"]:
            raise ValueError("Requested frame lies outside frame_count")
    if "chunks" in request:
        chunks = request["chunks"]
        if not isinstance(chunks, list) or not chunks:
            raise ValueError("chunks must be a nonempty explicit partition")
        flattened = []
        checked = []
        for chunk in chunks:
            if not isinstance(chunk, dict) or set(chunk) - {"frames", "timeout_minutes", "frame_reservation_seconds"}:
                raise ValueError("Each chunk must declare only frames, timeout and frame reservations")
            values = chunk.get("frames")
            if not isinstance(values, list) or not 1 <= len(values) <= request["chunk_size"]:
                raise ValueError("Explicit chunk length exceeds the calibrated maximum")
            for value in values:
                integer(value, "chunk frame", 0, 999999)
            timeout = integer(chunk.get("timeout_minutes", request["render_timeout_minutes"]),
                              "chunk timeout_minutes", 10, 350)
            reservations = chunk.get("frame_reservation_seconds")
            if (not isinstance(reservations, list) or len(reservations) != len(values)
                    or any(isinstance(v, bool) or not isinstance(v, (int, float))
                           or not math.isfinite(v) or v <= 0 for v in reservations)):
                raise ValueError("Each explicit frame requires a finite positive time reservation")
            # Ten minutes cover setup and output verification/upload. This
            # is capacity planning only; rendering quality never changes.
            if sum(reservations) + 600 > timeout * 60:
                raise ValueError("Chunk reservation leaves insufficient setup/upload headroom")
            flattened.extend(values)
            checked.append({"frames": list(values), "timeout_minutes": timeout,
                            "frame_reservation_seconds": list(reservations)})
        if flattened != frames:
            raise ValueError("Explicit chunks must partition the requested frames exactly, in order")
        if len(checked) > 256:
            raise ValueError("Explicit chunks exceed the 256-job matrix")
        request["chunks"] = checked
    return request


def make_jobs(request: dict) -> list[dict]:
    """Keep adaptive chunks within one immutable source/quality/coverage plan."""
    chunks = request.get("chunks")
    if chunks is None:
        chunks = [{"frames": request["frames"][offset:offset + request["chunk_size"]],
                   "timeout_minutes": request["render_timeout_minutes"]}
                  for offset in range(0, len(request["frames"]), request["chunk_size"])]
    jobs = []
    for number, chunk in enumerate(chunks):
        frames = chunk["frames"]
        jobs.append({"id": f"v01-{number:03d}-{frames[0]:06d}-{frames[-1]:06d}",
                     **chunk})
    if len(jobs) > 256:
        raise ValueError("Request exceeds the 256-job matrix; calibrate larger safe chunks")
    if [frame for job in jobs for frame in job["frames"]] != request["frames"]:
        raise ValueError("Planned coverage differs from the explicit request")
    return jobs


def make_plan(request_path: Path) -> dict:
    request = validate_request(json.loads(request_path.read_text()))
    character_activation = load_verified_activation(ROOT, request)
    manifest_path = relative_path(request["asset_manifest"], "car_references/assets")
    manifest = json.loads(manifest_path.read_text())
    from prepare_assets import validate_manifest
    validate_manifest(manifest, ROOT)
    git_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if os.environ.get("GITHUB_SHA") and git_sha != os.environ["GITHUB_SHA"]:
        raise ValueError("Checked-out commit differs from GITHUB_SHA")
    source_paths = sorted(
        path for path in (ROOT / "car_references").rglob("*")
        if path.is_file() and path.suffix in {".py", ".json", ".md"}
        and "__pycache__" not in path.parts and "assets" not in path.relative_to(ROOT / "car_references").parts
    )
    source_paths += [ROOT / "car_references/infra/setup_blender.sh", ROOT / "shared/tools/render_profile.py", manifest_path,
                    ROOT / "shared/fonts/FONT_MANIFEST.json", ROOT / "shared/fonts/LuckiestGuy-Regular.ttf",
                    ROOT / "shared/fonts/Montserrat_700Bold.ttf"]
    if request.get("character_method_diagnostic_frames") or character_activation:
        source_paths.append(ROOT / "V2/foundation/art_v3/drawing.py")
    source_hashes = {str(path.relative_to(ROOT)): sha256(path) for path in sorted(set(source_paths))}
    decoder_paths = [ROOT / "shared/tools/decode_glb.cjs", ROOT / "car_references/infra/prepare_assets.py"]
    if any(asset.get("converter")=="approach_yaris_png" for asset in manifest["assets"]):
        decoder_paths.append(ROOT / "car_references/infra/prepare_approach_yaris.py")
    decoder_paths += sorted((ROOT / "shared/tools/vendor").glob("*"))
    asset_key_payload = {
        "manifest_sha256": sha256(manifest_path),
        "preparation_source": {str(p.relative_to(ROOT)): sha256(p) for p in decoder_paths if p.is_file()},
    }
    asset_digest = hashlib.sha256(json.dumps(asset_key_payload, sort_keys=True).encode()).hexdigest()
    jobs = make_jobs(request)
    plan = {
        "schema": 1, "request": request, "request_path": str(request_path.relative_to(ROOT)),
        "request_sha256": sha256(request_path), "git_sha": git_sha,
        "source_hashes": source_hashes, "asset_manifest_sha256": sha256(manifest_path),
        "asset_cache_key": f"car-refs-assets-v1-{asset_digest}",
        "asset_count": len(manifest["assets"]), "jobs": jobs,
        "builder_module": "car_references.video01.environment",
        "quality_gate": "EXPLICIT_RENDER_REQUEST_ONLY_NO_VISUAL_ACCEPTANCE",
    }
    if character_activation:
        plan['character_activation'] = character_activation
    plan["plan_id"] = hashlib.sha256(json.dumps(plan, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return plan


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--request", default="car_references/render_request.json")
    parser.add_argument("--output", default="car_render_plan.json")
    args = parser.parse_args()
    plan = make_plan(relative_path(args.request))
    output = ROOT / args.output
    output.write_text(json.dumps(plan, indent=2) + "\n")
    outputs = {
        "matrix": json.dumps({"include": [{"id": job["id"], "timeout_minutes": job["timeout_minutes"]}
                                           for job in plan["jobs"]]}, separators=(",", ":")),
        "parallel": str(plan["request"]["max_parallel"]),
        "timeout": str(plan["request"]["render_timeout_minutes"]),
        "asset_cache_key": plan["asset_cache_key"],
        "has_assets": str(bool(plan["asset_count"])).lower(),
        "request_id": plan["request"]["request_id"],
        # Captured only when this producer job actually executes. A failed
        # render rerun inherits this output from the earlier successful plan;
        # its current GITHUB_RUN_ATTEMPT must not rename the old artifact.
        "plan_artifact_name": "car-plan-{}-{}".format(
            os.environ.get("GITHUB_RUN_ID", "local"), os.environ.get("GITHUB_RUN_ATTEMPT", "0")
        ),
    }
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as stream:
            for key, value in outputs.items():
                stream.write(f"{key}={value}\n")
    print(json.dumps({"request_id": outputs["request_id"], "plan_id": plan["plan_id"],
                      "jobs": len(plan["jobs"]), "frames": len(plan["request"]["frames"]),
                      "assets": plan["asset_count"], "stage": plan["request"]["stage"]}))


if __name__ == "__main__":
    main()
