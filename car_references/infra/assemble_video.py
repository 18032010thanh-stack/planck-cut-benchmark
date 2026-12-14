#!/usr/bin/env python3
"""Assemble Video 1 from verified GitHub frames; certify technical integrity only.

This performs FFmpeg assembly, never Blender rendering. It accepts one immutable
plan and its successful job receipts. Cross-plan reuse requires a separate,
explicitly reviewed integration and is intentionally not inferred here.
"""
from __future__ import annotations

import argparse
import datetime
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_job import png_info
from character_activation import verify_assembly_actor_mode, verify_assembly_frame_actor

FRAME_COUNT = 623
FPS = 24
VIDEO_DURATION = FRAME_COUNT / FPS


def sha(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def command(arguments: list[str]) -> str:
    result = subprocess.run(arguments, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(f"{Path(arguments[0]).name} exited {result.returncode}: {result.stderr[-5000:]}")
    return result.stdout


def load_plan(path: Path) -> dict:
    plan = json.loads(path.read_text())
    identity = dict(plan)
    expected = identity.pop("plan_id")
    actual = hashlib.sha256(json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if actual != expected:
        raise ValueError("Immutable plan identity does not match its contents")
    request = plan["request"]
    if request.get("s24_foreground_wheel_bridge_diagnostic_frames"):
        raise ValueError("Foreground wheel bridge diagnostics cannot enter whole-video assembly")
    if request.get("s24_single_camera_diagnostic_frames") or request.get("s24_front_bridge_diagnostic_frames"):
        raise ValueError("Single S24 camera/front contact diagnostics cannot enter whole-video assembly")
    if request.get("s07_uv_onset_diagnostic_frames"):
        raise ValueError("R18 UV onset diagnostics cannot enter whole-video assembly")
    if request.get("character_method_diagnostic_frames"):
        raise ValueError("Character method research canaries cannot enter whole-video assembly")
    if request.get("s23_pose_diagnostic_frames") or request.get("s23_joint_diagnostic_frames"):
        raise ValueError("Static S23 optics diagnostics cannot enter whole-video assembly")
    if request.get("s23_physical_clock_diagnostic_frames"):
        raise ValueError("Physical-clock diagnostics cannot enter whole-video assembly")
    if request.get("s24_front_shell_diagnostic_frames"):
        raise ValueError("R04 front-shell diagnostics cannot enter whole-video assembly")
    if request.get("s24_front_flight_diagnostic_frames"):
        raise ValueError("R18 flight diagnostics cannot enter whole-video assembly")
    if request.get("s24_metric_camera_diagnostic_frames"):
        raise ValueError("R17 metric camera research has an open context gate and cannot enter whole-video assembly")
    if request["frames"] != list(range(FRAME_COUNT)):
        raise ValueError("Video 1 assembly requires the explicit complete frame list 0..622")
    if request["width"] % 2 or request["height"] % 2:
        raise ValueError("MP4 yuv420p output requires even dimensions")
    return plan


def receipt_paths(inputs: list[Path]) -> list[Path]:
    result = set()
    for path in inputs:
        if path.is_file():
            result.add(path.resolve())
        elif path.is_dir():
            result.update(p.resolve() for p in path.rglob("job_receipt.json"))
        else:
            raise FileNotFoundError(path)
    if not result:
        raise ValueError("No GitHub job receipts were supplied")
    return sorted(result)


def verify_inputs(plan: dict, receipts: list[Path], directory: Path) -> tuple[list[dict], list[dict], dict[int, Path]]:
    request = plan["request"]
    activation = verify_assembly_actor_mode(plan)
    expected = set(range(FRAME_COUNT))
    planned_jobs = {job["id"]: job for job in plan["jobs"]}
    records, job_sources = {}, []
    for path in receipts:
        receipt = json.loads(path.read_text())
        if receipt.get("plan_id") != plan["plan_id"] or receipt.get("git_sha") != plan["git_sha"]:
            raise ValueError(f"Mixed or stale plan/source receipt: {path}")
        if receipt.get("request_id") != request["request_id"]:
            raise ValueError(f"Receipt request identity differs: {path}")
        if not str(receipt.get("status", "")).startswith("TECHNICAL_PASS"):
            raise ValueError(f"Select successful job receipts explicitly before assembly: {path}")
        if not re.fullmatch(r"[1-9][0-9]*", str(receipt.get("run_id", ""))):
            raise ValueError(f"Receipt has no GitHub run identity: {path}")
        if not re.fullmatch(r"[1-9][0-9]*", str(receipt.get("run_attempt", ""))):
            raise ValueError(f"Receipt has no GitHub attempt identity: {path}")
        job = planned_jobs.get(receipt.get("id"))
        if job is None or receipt.get("expected_frames") != job["frames"]:
            raise ValueError(f"Receipt does not belong to the planned job: {path}")
        actual_frames = [entry["frame_zero_based"] for entry in receipt["frames"]]
        if actual_frames != job["frames"] or receipt.get("missing_frames"):
            raise ValueError(f"Job receipt is incomplete or reordered: {path}")
        source = {"job_id": receipt["id"], "run_id": str(receipt["run_id"]),
                  "run_attempt": int(receipt["run_attempt"]), "receipt_sha256": sha(path),
                  "frames": job["frames"]}
        job_sources.append(source)
        for entry in receipt["frames"]:
            frame = entry["frame_zero_based"]
            verify_assembly_frame_actor(entry, activation, frame)
            if entry.get("pose_diagnostic_only") or entry.get("builder_metadata", {}).get("pose_diagnostic_only"):
                raise ValueError("Diagnostic-only native snapshots cannot enter whole-video assembly")
            if "s24_metric_camera_r17" in entry or "s24_metric_camera_r17" in entry.get("builder_metadata", {}):
                raise ValueError("R17 metric camera research metadata cannot enter whole-video assembly")
            if frame in records:
                raise ValueError(f"Ambiguous multiple receipts for frame {frame}; select one verified attempt")
            if frame not in expected:
                raise ValueError(f"Unexpected receipt frame {frame}")
            if (entry["width"], entry["height"], entry["samples"]) != (
                request["width"], request["height"], request["samples"]
            ):
                raise ValueError(f"Mixed image quality at frame {frame}")
            if not math.isclose(float(entry["fps"]), FPS, abs_tol=1e-6, rel_tol=0):
                raise ValueError(f"Incorrect source frame rate at frame {frame}")
            if entry["file"] != f"frame_{frame:06d}.png":
                raise ValueError(f"Noncanonical frame filename in receipt {frame}")
            records[frame] = {**entry, "job_id": receipt["id"], "run_id": source["run_id"],
                              "run_attempt": source["run_attempt"]}
    if set(records) != expected:
        raise ValueError(f"Frame receipt coverage is incomplete: missing {sorted(expected-set(records))[:30]}")
    images = {}
    for path in directory.rglob("frame_*.png"):
        match = re.fullmatch(r"frame_([0-9]{6})\.png", path.name)
        if not match:
            raise ValueError(f"Unexpected frame filename: {path}")
        frame = int(match.group(1))
        if frame in images:
            raise ValueError(f"Ambiguous multiple image files for frame {frame}")
        images[frame] = path.resolve()
    if set(images) != expected:
        raise ValueError(f"PNG coverage differs: missing={sorted(expected-set(images))[:30]}, extra={sorted(set(images)-expected)[:30]}")
    for frame in range(FRAME_COUNT):
        info = png_info(images[frame])
        entry = records[frame]
        if (info["sha256"], info["bytes"], info["width"], info["height"]) != (
            entry["sha256"], entry["bytes"], request["width"], request["height"]
        ):
            raise ValueError(f"Actual PNG does not match immutable GitHub receipt: {frame}")
    return [records[f] for f in range(FRAME_COUNT)], job_sources, images


def probe(path: Path) -> dict:
    return json.loads(command(["ffprobe", "-v", "error", "-count_frames", "-count_packets",
                               "-show_streams", "-show_format", "-of", "json", str(path)]))


def video_stream(metadata: dict) -> dict:
    streams = [s for s in metadata["streams"] if s["codec_type"] == "video"]
    if len(streams) != 1:
        raise ValueError("Expected exactly one video stream")
    return streams[0]


def audio_stream(metadata: dict) -> dict | None:
    streams = [s for s in metadata["streams"] if s["codec_type"] == "audio"]
    if len(streams) > 1:
        raise ValueError("Select media with one intended audio stream; multiple tracks are ambiguous")
    return streams[0] if streams else None


def verify_timeline(path: Path, width: int, height: int, decode: bool = True) -> dict:
    metadata = probe(path)
    stream = video_stream(metadata)
    if (stream["width"], stream["height"]) != (width, height):
        raise ValueError(f"Incorrect video dimensions: {path.name}")
    if int(stream.get("nb_read_frames", -1)) != FRAME_COUNT:
        raise ValueError(f"Video must decode to exactly {FRAME_COUNT} frames: {path.name}")
    if Fraction(stream["avg_frame_rate"]) != FPS or Fraction(stream["r_frame_rate"]) != FPS:
        raise ValueError(f"Video is not exactly 24 FPS: {path.name}")
    if abs(float(stream["duration"]) - VIDEO_DURATION) > 2e-6:
        raise ValueError(f"Incorrect video-stream duration: {path.name}")
    timestamps = json.loads(command([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_frames",
        "-show_entries", "frame=best_effort_timestamp_time", "-of", "json", str(path)
    ]))["frames"]
    if len(timestamps) != FRAME_COUNT or any(
        abs(float(frame["best_effort_timestamp_time"]) - number/FPS) > 2e-6
        for number, frame in enumerate(timestamps)
    ):
        raise ValueError(f"Video timestamps do not preserve the exact zero-based frame grid: {path.name}")
    if decode:
        command(["ffmpeg", "-v", "error", "-xerror", "-i", str(path),
                 "-map", "0:v:0", "-map", "0:a:0?", "-f", "null", "-"])
    return metadata


def audio_packet_hash(path: Path) -> str:
    value = command(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0",
                     "-c:a", "copy", "-f", "hash", "-hash", "sha256", "-"]).strip()
    if not re.fullmatch(r"SHA256=[0-9a-f]{64}", value):
        raise ValueError("Could not obtain an unambiguous original audio packet hash")
    return value.split("=", 1)[1]


def audio_packet_grid(path: Path) -> dict:
    """Bind original encoded audio to exact PTS/DTS/duration and priming data."""
    packets = json.loads(command([
        "ffprobe", "-v", "error", "-select_streams", "a:0", "-show_packets",
        "-show_data_hash", "sha256", "-show_entries",
        "packet=pts,dts,duration,size,data_hash,side_data_list", "-of", "json", str(path)
    ])).get("packets", [])
    if not packets or any(not all(key in p for key in ("pts", "dts", "duration", "size", "data_hash"))
                          for p in packets):
        raise ValueError("Original audio packet timing/data evidence is incomplete")
    blob = json.dumps(packets, sort_keys=True, separators=(",", ":")).encode()
    return {"sha256": hashlib.sha256(blob).hexdigest(), "packets": len(packets),
            "first_pts": packets[0]["pts"], "last_pts": packets[-1]["pts"],
            "last_duration": packets[-1]["duration"],
            "summed_packet_duration_ticks": sum(p["duration"] for p in packets)}


def verify_audio_copy(source: Path, destination: Path, source_metadata: dict, output_metadata: dict) -> dict:
    original = audio_stream(source_metadata)
    copied = audio_stream(output_metadata)
    if original is None or copied is None:
        raise ValueError("Requested original audio stream is absent")
    for field in ("codec_name", "sample_rate", "channels", "nb_read_packets", "time_base"):
        if original.get(field) != copied.get(field):
            raise ValueError(f"Audio passthrough changed {field}")
    expected_hash, actual_hash = audio_packet_hash(source), audio_packet_hash(destination)
    if expected_hash != actual_hash:
        raise ValueError("Audio packet bytes changed; original passthrough did not survive")
    original_grid, copied_grid = audio_packet_grid(source), audio_packet_grid(destination)
    if original_grid != copied_grid:
        raise ValueError("Copied audio changed original PTS/DTS, packet duration, priming or payload")
    start_delta = abs(float(original.get("start_time", 0)) - float(copied.get("start_time", 0)))
    sample_period = 1 / int(original["sample_rate"])
    if start_delta > sample_period:
        raise ValueError("Copied audio starts outside one original audio sample")
    if abs(float(original["duration"]) - float(copied["duration"])) > sample_period:
        raise ValueError("Copied audio truncated or extended the original tail")
    return {"status": "ORIGINAL_PACKET_BYTES_PRESERVED_NOT_LISTENED", "packet_sha256": actual_hash,
            "source_file_sha256": sha(source), "codec": copied["codec_name"],
            "sample_rate": copied.get("sample_rate"), "channels": copied.get("channels"),
            "packet_count": copied.get("nb_read_packets"), "start_time_delta_seconds": start_delta,
            "exact_packet_timing": copied_grid,
            "source_duration_seconds": original.get("duration"), "output_duration_seconds": copied.get("duration"),
            "perceptual_audio_qa": "NOT_PERFORMED"}


def output_summary(path: Path, metadata: dict) -> dict:
    stream = video_stream(metadata)
    return {"file": path.name, "sha256": sha(path), "bytes": path.stat().st_size,
            "frames": int(stream["nb_read_frames"]), "fps": stream["avg_frame_rate"],
            "dimensions": [stream["width"], stream["height"]], "video_duration_seconds": float(stream["duration"]),
            "container_duration_seconds": float(metadata["format"]["duration"])}


def mux_original_audio(video: Path, audio: Path, target: Path) -> None:
    # Mux after frame-limited video encoding so its end cannot trim the
    # original AAC priming/tail packets. Do not use -shortest or -t.
    command(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(audio),
             "-map", "0:v:0", "-map", "1:a:0", "-c", "copy", "-map_metadata", "-1",
             "-map_chapters", "-1", "-movflags", "+faststart", str(target)])


def encode_video(sequence: Path, target: Path, audio: Path | None, crf: int) -> None:
    silent = target.with_name(target.stem + "_silent.mp4") if audio else target
    arguments = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-start_number", "0",
                 "-i", str(sequence / "frame_%06d.png"), "-map", "0:v:0", "-an"]
    arguments += ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-threads", "4",
                  "-pix_fmt", "yuv420p", "-frames:v", str(FRAME_COUNT), "-r", str(FPS),
                  "-map_metadata", "-1", "-map_chapters", "-1", "-movflags", "+faststart", str(silent)]
    command(arguments)
    if audio:
        mux_original_audio(silent, audio, target)


def encode_comparison(reference: Path, render: Path, target: Path, width: int, height: int,
                      audio_input: int | None, crf: int) -> None:
    silent = target.with_name(target.stem + "_silent.mp4") if audio_input is not None else target
    filters = (f"[0:v:0]trim=start_frame=0:end_frame={FRAME_COUNT},setpts=N/({FPS}*TB),"
               f"scale={width}:{height}:flags=lanczos,setsar=1[reference];"
               f"[1:v:0]trim=start_frame=0:end_frame={FRAME_COUNT},setpts=N/({FPS}*TB),setsar=1[render];"
               "[reference][render]hstack=inputs=2[comparison]")
    arguments = ["ffmpeg", "-v", "error", "-y", "-i", str(reference), "-i", str(render),
                 "-filter_complex", filters, "-map", "[comparison]", "-an"]
    arguments += ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-threads", "4",
                  "-pix_fmt", "yuv420p", "-frames:v", str(FRAME_COUNT), "-r", str(FPS),
                  "-map_metadata", "-1", "-map_chapters", "-1", "-movflags", "+faststart", str(silent)]
    command(arguments)
    if audio_input is not None:
        mux_original_audio(silent, render if audio_input == 1 else reference, target)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--receipts", required=True, action="append", type=Path,
                        help="Job receipt file or directory; repeat for separate artifact directories")
    parser.add_argument("--frames", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--kind", choices=("environment", "final"), default="environment")
    parser.add_argument("--audio", type=Path, help="User-supplied original audio or MP4; copied without re-encoding")
    parser.add_argument("--reference", type=Path, help="Actual Video 1 reference, used only for diagnostic comparison")
    parser.add_argument("--comparison", type=Path)
    parser.add_argument("--crf", type=int, default=17)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    if not 0 <= args.crf <= 28:
        parser.error("--crf must be 0..28")
    if args.comparison and not args.reference:
        parser.error("--comparison requires --reference")
    if args.output.suffix.lower() != ".mp4":
        parser.error("--output must name an MP4 file")
    comparison = args.comparison or args.output.with_name(args.output.stem + "_COMPARE.mp4")
    if args.reference and comparison.suffix.lower() != ".mp4":
        parser.error("--comparison must name an MP4 file")
    if args.reference and comparison.resolve() == args.output.resolve():
        parser.error("Video and comparison outputs must be different files")
    protected_inputs = {p.resolve() for p in [args.plan, args.audio, args.reference] if p is not None}
    for target in [args.output] + ([comparison] if args.reference else []):
        if target.resolve() in protected_inputs:
            parser.error(f"Output would overwrite a supplied input: {target}")
        if target.exists() and not args.overwrite:
            parser.error(f"Output already exists; select another path or --overwrite: {target}")
        target.parent.mkdir(parents=True, exist_ok=True)
    receipt_path = args.output.with_suffix(".receipt.json")
    report = {"schema": 1, "kind": args.kind, "status": "RUNNING", "visual_status": "NOT_REVIEWED",
              "motion_status": "NOT_REVIEWED", "final_status": "NOT_PASS", "perceptual_audio_qa": "NOT_PERFORMED",
              "intentional_black_frames_allowed": True, "assembler_sha256": sha(Path(__file__)),
              "started_utc": datetime.datetime.now(datetime.timezone.utc).isoformat()}
    started = time.monotonic()
    try:
        plan = load_plan(args.plan)
        request = plan["request"]
        verify_assembly_actor_mode(plan, args.kind)
        if args.kind == 'final' and args.audio is None:
            raise ValueError('Final Video1 requires the original audio source for lossless packet-copy muxing')
        records, sources, images = verify_inputs(plan, receipt_paths(args.receipts), args.frames)
        report.update(plan_id=plan["plan_id"], plan_file_sha256=sha(args.plan), git_sha=plan["git_sha"],
                      request_id=request["request_id"], width=request["width"], height=request["height"],
                      samples=request["samples"], frames=FRAME_COUNT, fps=FPS, job_sources=sources,
                      frame_sources=records, crf=args.crf,
                      encoding="libx264 medium yuv420p; no frame interpolation")
        report["frame_set_sha256"] = hashlib.sha256(json.dumps(
            [{"frame": f["frame_zero_based"], "sha256": f["sha256"]} for f in records],
            sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        audio_metadata = probe(args.audio) if args.audio else None
        if args.audio and audio_stream(audio_metadata) is None:
            raise ValueError("Supplied audio source has no audio stream")
        reference_metadata = None
        if args.reference:
            reference_metadata = probe(args.reference)
            source_video = video_stream(reference_metadata)
            if source_video["width"] * request["height"] != source_video["height"] * request["width"]:
                raise ValueError("Reference and render aspect ratios differ; comparison would deform the image")
            reference_metadata = verify_timeline(args.reference, source_video["width"], source_video["height"], decode=False)
            report["reference"] = {"sha256": sha(args.reference), "frames": FRAME_COUNT, "fps": FPS,
                                   "use": "DIAGNOSTIC_COMPARISON_ONLY_NOT_PRODUCTION_TEXTURE"}
        with tempfile.TemporaryDirectory(prefix="car-video-assembly-", dir=args.output.parent) as temporary:
            temporary = Path(temporary)
            sequence = temporary / "frames"
            sequence.mkdir()
            for frame, image in images.items():
                (sequence / f"frame_{frame:06d}.png").symlink_to(image)
            working_video = temporary / "video.mp4"
            encode_video(sequence, working_video, args.audio, args.crf)
            metadata = verify_timeline(working_video, request["width"], request["height"])
            if args.audio:
                report["audio"] = verify_audio_copy(args.audio, working_video, audio_metadata, metadata)
            elif audio_stream(metadata) is not None:
                raise ValueError("Unexpected audio was inserted into the silent environment video")
            else:
                report["audio"] = {"status": "OMITTED_AS_REQUESTED", "perceptual_audio_qa": "NOT_PERFORMED"}
            working_video.replace(args.output)
            report["video"] = output_summary(args.output, metadata)
            receipt_path.write_text(json.dumps(report, indent=2) + "\n")
            if args.reference:
                selected_audio = 1 if args.audio else 0 if audio_stream(reference_metadata) else None
                working_comparison = temporary / "comparison.mp4"
                encode_comparison(args.reference, args.output, working_comparison, request["width"], request["height"],
                                  selected_audio, args.crf)
                compared = verify_timeline(working_comparison, 2*request["width"], request["height"])
                if selected_audio is not None:
                    audio_source = args.output if selected_audio == 1 else args.reference
                    source_metadata = metadata if selected_audio == 1 else reference_metadata
                    report["comparison_audio"] = verify_audio_copy(audio_source, working_comparison, source_metadata, compared)
                elif audio_stream(compared) is not None:
                    raise ValueError("Unexpected audio in silent comparison")
                if comparison.parent.resolve() == temporary.parent.resolve():
                    working_comparison.replace(comparison)
                else:
                    # Final comparison may be a different mounted output directory.
                    shutil.copy2(working_comparison, comparison)
                report["comparison"] = {**output_summary(comparison, compared),
                    "left": "ORIGINAL_REFERENCE", "right": "GITHUB_BLENDER_RENDER",
                    "alignment": "reference frame n and render frame n at n/24 seconds; no temporal interpolation"}
        report["status"] = "TECHNICAL_PASS_VISUAL_AND_MOTION_NOT_REVIEWED"
    except Exception as error:
        report["status"] = "FAILED_ASSEMBLY_VALID_OUTPUTS_PRESERVED"
        report["error"] = repr(error)
    finally:
        report["ended_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        report["wall_seconds"] = round(time.monotonic() - started, 3)
        receipt_path.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"status": report["status"], "receipt": str(receipt_path),
                      "video": report.get("video"), "comparison": report.get("comparison"),
                      "error": report.get("error")}))
    raise SystemExit(0 if report["status"].startswith("TECHNICAL_PASS") else 1)


if __name__ == "__main__":
    main()
