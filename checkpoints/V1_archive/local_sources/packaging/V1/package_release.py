#!/usr/bin/env python3
"""Verify the V1 used-asset allowlist and package only a designated native film.

Plan mode creates manifests only. --archive requires a native .blend supplied by
the parent agent and a read-only Blender identity/animation audit. No repository
source, reference frames, unused assets, or diagnostic .blend is archived.
"""
import argparse
import hashlib
import json
import struct
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
COMMIT = "7f6960b0bd98287b2f62ac92cf829dbed70e754a"
REPOSITORY = "https://github.com/18032010thanh-stack/planck-cut-benchmark"
BUILDER_SHA = "143f48e505e89b6e73e30c65d9325dc08d463fcf874012f91b162ebdc3e82620"


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def safe_path(path):
    p = PurePosixPath(path)
    if p.is_absolute() or ".." in p.parts:
        raise ValueError("Unsafe archive path: " + str(path))
    return str(p)


def inspect_glb(path):
    with Path(path).open("rb") as stream:
        header = stream.read(12)
        magic, version, length = struct.unpack("<4sII", header)
        if magic != b"glTF" or version != 2 or length != Path(path).stat().st_size:
            raise ValueError("Invalid GLB header: " + str(path))
        n, kind = struct.unpack("<II", stream.read(8))
        if kind != 0x4E4F534A:
            raise ValueError("GLB does not begin with JSON: " + str(path))
        document = json.loads(stream.read(n).decode("utf-8").rstrip(" \0\r\n\t"))
    external = []
    for category in ("buffers", "images"):
        for index, row in enumerate(document.get(category, [])):
            uri = row.get("uri", "")
            if uri and not uri.startswith("data:"):
                external.append({"kind": category, "index": index, "uri": uri})
    return {
        "external_file_dependencies": external,
        "embedded_images": len(document.get("images", [])),
        "meshes": len(document.get("meshes", [])),
        "materials": len(document.get("materials", [])),
        "extensions_used": document.get("extensionsUsed", []),
    }


def verify_archive(path, output):
    with zipfile.ZipFile(path) as archive:
        manifest_name = "V1/PACKAGE_MANIFEST.json"
        manifest = json.loads(archive.read(manifest_name))
        expected = {r["path"] for r in manifest["files"]} | {manifest_name}
        actual = archive.namelist()
        if len(actual) != len(set(actual)) or set(actual) != expected:
            raise ValueError("Unexpected, missing or duplicated archive members")
        for row in manifest["files"]:
            h, size = hashlib.sha256(), 0
            with archive.open(safe_path(row["path"])) as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    h.update(block)
                    size += len(block)
            if size != row["bytes"] or h.hexdigest() != row["sha256"]:
                raise ValueError("Archive payload mismatch: " + row["path"])
        if len(manifest["resources"]) != 16:
            raise ValueError("V1 model allowlist was not preserved")
        if manifest["native_blend"]["status"] != "verified_designated_native_scene":
            raise ValueError("The archive has no verified designated native scene")
    report = {
        "schema": 1, "archive": str(path), "sha256": sha256(path),
        "bytes": Path(path).stat().st_size, "verified_payload_files": len(manifest["files"]),
        "models": 16, "integrity_pass": True,
        "scope": "Hash, size and allowlist integrity; visual quality remains a separate review.",
    }
    write_json(output, report)
    return report


def find_project_root(explicit=None):
    if explicit is not None:
        candidate = Path(explicit).resolve()
        if not (candidate / "V1/build.py").is_file():
            raise ValueError("--project-root must contain V1/build.py and shared/tools")
        return candidate
    for ancestor in [HERE, *HERE.parents]:
        for candidate in [ancestor, ancestor / "project"]:
            if (candidate / "V1/build.py").is_file() and (candidate / "shared/tools/asset_locks_V1.json").is_file():
                return candidate
    raise ValueError("Cannot locate project root; pass --project-root PATH containing V1 and shared")


def build_plan(args):
    project = find_project_root(args.project_root)
    variant = project / "V1"
    out = args.output.resolve()
    meta = out / "metadata"
    meta.mkdir(parents=True, exist_ok=True)
    checkpoint = json.loads((variant / "RELEASE_CHECKPOINT.json").read_text())
    inventory = json.loads((HERE / "RELEASE_INVENTORY.json").read_text())
    if inventory["builder_sha256"] != BUILDER_SHA:
        raise ValueError("Release inventory does not belong to frozen builder")
    metrics = inventory["inventory"]
    source_rows = json.loads((variant / "assets_manifest.json").read_text())
    used = {r["slug"]: r for r in source_rows if r.get("status") == "used"}
    if set(used) != set(metrics["imported_unique_asset_ids"]) or len(used) != 16:
        raise ValueError("Used-source catalog does not match the actual R20 build inventory")
    if checkpoint["builder_sha256"] != BUILDER_SHA or sha256(variant / "build.py") != BUILDER_SHA:
        raise ValueError("Canonical V1 source changed after native freeze")
    locks = {r["id"]: r for r in json.loads((project / "shared/tools/asset_locks_V1.json").read_text())["assets"]}
    authoring = json.loads((HERE / "AUTHORING_CATALOG.json").read_text())
    edits = {r["id"]: r for r in authoring["modified_original_models"]}
    if len(edits) != 8 or set(edits) != set(metrics["modified_imported_original_models"]):
        raise ValueError("Modified model definitions do not match the frozen source")
    if [r["builder_group_name"] for r in authoring["authored_groups"]] != metrics["authored_model_groups"]:
        raise ValueError("Authored group definitions do not match the frozen source")

    files, resources, dependency_report = [], [], []

    def add(path, archive_path, role):
        path = Path(path).resolve()
        if not path.is_file():
            raise FileNotFoundError(path)
        record = {"source_path": str(path), "path": safe_path(archive_path), "role": role,
                  "bytes": path.stat().st_size, "sha256": sha256(path)}
        files.append(record)
        return {k: v for k, v in record.items() if k != "source_path"}

    for source_id, row in sorted(used.items()):
        lock = locks[source_id]
        original_path = project / lock["path"]
        if sha256(original_path) != lock["sha256"] or original_path.stat().st_size != lock["bytes"]:
            raise ValueError("Original hash/size mismatch: " + source_id)
        original = add(original_path, lock["path"], "pristine_original_model")
        original_inspection = inspect_glb(original_path)
        decoded_path = project / lock.get("decoded_path", lock["path"])
        alias = decoded_path == original_path or sha256(decoded_path) == original["sha256"]
        decoded = {**original, "aliases_original": True} if alias else {
            **add(decoded_path, lock["decoded_path"], "blender_ready_decoded_model"),
            "aliases_original": False,
        }
        decoded_inspection = inspect_glb(decoded_path)
        if original_inspection["external_file_dependencies"] or decoded_inspection["external_file_dependencies"]:
            raise ValueError("Unpackaged external GLB resource dependency: " + source_id)
        dependency_report.append({"id": source_id, "original": original_inspection, "decoded": decoded_inspection})
        source_page = "https://tevy.dev/models/" + source_id if lock["license"] == "CC0-1.0" else lock["source_page"]
        source_dir = meta / "assets" / source_id
        source_dir.mkdir(parents=True, exist_ok=True)
        derivation = edits.get(source_id)
        snapshot = {
            "id": source_id, "name": row["name"], "provider": "Tevy" if lock["license"] == "CC0-1.0" else "Sketchfab author; documented public download mirror",
            "author": lock.get("author"), "source_url": source_page,
            "download_url": lock["url"], "license": lock["license"],
            "original_sha256": lock["sha256"], "original_bytes": lock["bytes"],
            "provider_record": row,
            "changes_in_this_variant": derivation or {"modifications": "Geometry, UV and materials retained. Placement, rotation, uniform scale, duplication and film visibility are scene setup; excluded from modified-model count."},
            "modified_scene_storage": "V1/scene/V1_HYBRID_FINAL.blend when bound. Pristine source and compatibility-decoded GLBs are not overwritten with V1 edits.",
        }
        write_json(source_dir / "SOURCE_AND_DERIVATION.json", snapshot)
        metadata_files = [add(source_dir / "SOURCE_AND_DERIVATION.json", f"V1/metadata/assets/{source_id}/SOURCE_AND_DERIVATION.json", "source_license_derivation_metadata")]
        conversion = decoded_path.with_suffix(".glb.conversion.json")
        if not alias:
            receipt = json.loads(conversion.read_text())
            if receipt["input_sha256"] != original["sha256"] or receipt["output_sha256"] != decoded["sha256"]:
                raise ValueError("Decode provenance hash chain failed: " + source_id)
            if receipt["input_bytes"] != original["bytes"] or receipt["output_bytes"] != decoded["bytes"]:
                raise ValueError("Decode provenance size chain failed: " + source_id)
            metadata_files.append(add(conversion, f"V1/metadata/assets/{source_id}/CONVERSION_RECEIPT.json", "lossless_geometry_decode_receipt"))
        for suffix in ("_SOURCE.json", "_LICENSE.json", "_ATTRIBUTION.txt"):
            evidence = variant / "assets" / (source_id + suffix)
            if evidence.is_file():
                metadata_files.append(add(evidence, f"V1/metadata/assets/{source_id}/{evidence.name}", "original_provider_license_evidence"))
        resources.append({"id": source_id, "name": row["name"], "kind": "model",
                          "source_url": source_page, "download_url": lock["url"],
                          "license": lock["license"], "author": lock.get("author"),
                          "original": original, "decoded": decoded,
                          "metadata_files": metadata_files,
                          "derivations": snapshot["changes_in_this_variant"]})

    filtered = {"schema": 1, "variant": "V1", "assets": [used[k] for k in sorted(used)], "source_builder_sha256": BUILDER_SHA}
    write_json(meta / "USED_ASSET_MANIFEST.json", filtered)
    add(meta / "USED_ASSET_MANIFEST.json", "V1/metadata/USED_ASSET_MANIFEST.json", "used_only_source_inventory")
    deps = {"schema": 1, "external_glb_file_dependencies": [], "glb_audits": dependency_report,
            "environment_sky": {"kind": "procedural_shader", "external_file": None, "description": "Blender world noise/color-ramp shader, authored in V1 build.py; no HDRI or sky photograph is loaded."},
            "other_texture_sources": "All third-party texture pixels are embedded in the allowlisted GLBs. Concrete, aging, screen wallpaper, grass and toon colors are authored procedural materials.",
            "native_packed_image_check": "Pending root-designated native .blend; verified separately on actual final file."}
    write_json(meta / "EXTERNAL_DEPENDENCY_AUDIT.json", deps)
    add(meta / "EXTERNAL_DEPENDENCY_AUDIT.json", "V1/metadata/EXTERNAL_DEPENDENCY_AUDIT.json", "asset_external_dependency_audit")
    for name in ("AUTHORING_CATALOG.json", "AUTHORED_GROUPS.csv", "MODIFIED_MODELS.csv", "AUTHORING_TABLES.md", "RELEASE_INVENTORY.json"):
        add(HERE / name, "V1/metadata/" + name, "authored_and_modified_group_definitions")
    for name in ("CC0-1.0.txt", "CC-BY-4.0.txt", "LICENSE_TEXT_SOURCES.json"):
        add(HERE / "licenses" / name, "V1/metadata/licenses/" + name, "license_text_or_source_receipt")
    for receipt in json.loads((HERE / "licenses/LICENSE_TEXT_SOURCES.json").read_text()):
        p = HERE / "licenses" / receipt["file"]
        if sha256(p) != receipt["sha256"] or p.stat().st_size != receipt["bytes"]:
            raise ValueError("License text receipt mismatch")

    credits = ["V1 Hybrid — third-party model credits", ""]
    for source_id in ("nissan_gtr_r35", "honda_nsx_1990"):
        credits.extend([(variant / "assets" / (source_id + "_ATTRIBUTION.txt")).read_text().strip(), "V1-specific changes: " + edits[source_id]["modifications"], ""])
    credits += ["Other sources: 14 Tevy models, CC0-1.0. Per-model source links and changes are recorded in PACKAGE_MANIFEST.json and metadata/assets.",
                "Authored geometry groups, shaders, camera, lighting and choreography are project-created V1 work. No reference frame is used as a render substitute or texture."]
    (out / "ATTRIBUTION.txt").write_text("\n".join(credits) + "\n")
    add(out / "ATTRIBUTION.txt", "V1/ATTRIBUTION.txt", "combined_third_party_attribution")
    links = {"repository": args.source_repository_url, "commit": args.source_commit,
             "immutable_tree": args.source_repository_url + "/tree/" + args.source_commit,
             "builder": args.source_repository_url + "/blob/" + args.source_commit + "/V1/build.py",
             "builder_sha256": BUILDER_SHA, "repository_source_in_archive": False}
    write_json(out / "SOURCE_LINKS.json", links)
    add(out / "SOURCE_LINKS.json", "V1/SOURCE_LINKS.json", "pinned_repository_source_links")

    native = {"path": None, "sha256": None, "bytes": None, "status": "pending_root_designated_native_scene"}
    if args.native_blend:
        if not args.blender:
            raise ValueError("--native-blend requires --blender for a read-only replay audit")
        native_path = args.native_blend.resolve()
        if variant / "evidence" in native_path.parents:
            raise ValueError("Refusing a V1 diagnostic/evidence .blend as a final deliverable")
        audit_path = meta / "NATIVE_BLEND_AUDIT.json"
        command = [str(args.blender.resolve()), "-b", "-t", "4", "--disable-autoexec", "-P", str(HERE / "inspect_native_for_pack.py"), "--", "--scene", str(native_path), "--expected-builder", BUILDER_SHA, "--used-manifest", str(meta / "USED_ASSET_MANIFEST.json"), "--output", str(audit_path)]
        if args.replay:
            command += ["--replay", "--replay-dir", str(out / "replay_diagnostics")]
        with (out / "native_pack_audit.log").open("w") as stream:
            result = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT)
        if result.returncode or not audit_path.is_file():
            raise RuntimeError("Native audit failed; see native_pack_audit.log")
        audit = json.loads(audit_path.read_text())
        if not audit["eligible_for_packaging"] or audit["scene_sha256"] != sha256(native_path):
            raise ValueError("Designated native scene failed identity/bake/replay validation")
        native = {**add(native_path, "V1/scene/V1_HYBRID_FINAL.blend", "designated_native_full_animation_scene"),
                  "status": "verified_designated_native_scene", "embedded_builder_sha256": audit["embedded_builder_sha256"],
                  "audit": "V1/metadata/NATIVE_BLEND_AUDIT.json"}
        add(audit_path, "V1/metadata/NATIVE_BLEND_AUDIT.json", "native_identity_animation_visibility_audit")

    readme = f"""# V1 Hybrid — tài nguyên tái sử dụng

Gói này chứa đúng 16 model nguồn đã dùng: 14 model Tevy CC0 và 2 model xe CC BY 4.0. Bản Blender chứa 23 nhóm thiết kế tự dựng cùng 8 model nguồn đã chỉnh sửa. Định nghĩa nhóm và phần sửa được khai rõ trong metadata/AUTHORING_TABLES.md; số mesh object không được dùng thay cho số asset.

## File Blender

Trạng thái: {native['status']}. Khi đã bind, mở `V1/scene/V1_HYBRID_FINAL.blend` bằng Blender 4.3.2. File được kiểm tra read-only ở 1080×1920, 24 fps, frame 1–599, Cycles 32 samples; camera, control rig, biểu cảm và visibility dùng keyframe đã bake, không cần chạy builder để phát animation. Asset và texture được pack. File native giữ các geometry/shader đã chỉnh; title, subtitle, impact flash và âm thanh được ghép trong hậu kỳ chung.

## Tài nguyên nguồn

16 GLB gốc và 15 GLB giải nén tương thích Blender được giữ riêng. NSX import trực tiếp nên không nhân đôi. Decoded GLB giữ geometry, UV, skin và animation nguồn; các chỉnh sửa V1 nằm trong `.blend` và builder, không được ghi đè vào GLB pristine. Không cần HDRI ngoài: bầu trời, concrete, aging và screen wallpaper được tạo bằng shader procedural. Metadata kiểm tra không có file ảnh/buffer ngoài bị thiếu trong GLB.

Để rebuild offline, giải nén `V1/assets` vào checkout dự án. Mã nguồn đã chốt:
{links['immutable_tree']}

Builder SHA256: `{BUILDER_SHA}`. Repository source không được nhân đôi trong gói tài nguyên. Các ứng viên không dùng, ảnh/video tham chiếu, render diagnostic và `.blend` low-resolution không nằm trong gói.

## Nguồn và giấy phép

Giữ phần ghi công hai model xe trong `ATTRIBUTION.txt` khi tái phân phối. Nguồn chính, mirror đã kiểm, giấy phép, hash, receipt giải nén và thay đổi từng model nằm trong `PACKAGE_MANIFEST.json` và `metadata/assets`. `metadata/licenses` chứa CC0 và CC BY 4.0 cùng receipt nguồn văn bản.

Manifest, hash và kiểm tra replay xác nhận danh tính/tính toàn vẹn và khả năng phát scene. Chúng không thay thế đánh giá độ tương đồng đồ họa toàn video.
"""
    (out / "README_PACKAGE.md").write_text(readme)
    add(out / "README_PACKAGE.md", "V1/README_PACKAGE.md", "package_readme")
    paths = [r["path"] for r in files]
    if len(paths) != len(set(paths)):
        raise ValueError("Duplicate archive path")
    excluded = [r["slug"] for r in source_rows if r.get("status") != "used"]
    plan = {
        "schema": 1, "variant": "V1_HYBRID", "frozen_builder_sha256": BUILDER_SHA,
        "source_commit": args.source_commit, "source_repository_url": args.source_repository_url,
        "status": "ready_for_archive" if args.native_blend else "assets_verified_waiting_for_native_scene",
        "native_blend": native, "resources": resources,
        "external_resources": {"environment_sky_sources": 0, "external_image_files": 0, "procedural_world": True},
        "counts": {"used_existing_model_sources": 16, "cc0_models": 14, "cc_by_models": 2,
                   "original_glbs": 16, "distinct_decoded_glbs": 15, "imported_instances": metrics["imported_instance_count"],
                   "authored_model_groups": 23, "modified_models_by_defined_criteria": authoring["counts"],
                   "excluded_unused_model_candidates": len(excluded), "payload_files": len(files),
                   "payload_bytes": sum(r["bytes"] for r in files)},
        "modification_criteria": authoring["definitions"],
        "source_model_edit_storage": "Modified source geometry/materials and authored additions are preserved in the designated native .blend, not overwritten into pristine GLBs.",
        "excluded_ids": sorted(excluded),
        "files": [{k: v for k, v in r.items() if k != "source_path"} for r in files],
        "checks": {"original_hashes_and_sizes_match_lock": True, "decoded_hash_chains_match_receipts": True,
                   "used_allowlist_matches_actual_build": True, "external_glb_dependencies_missing": False,
                   "canonical_builder_matches_native_request": True,
                   "native_identity_and_replay": "passed" if args.native_blend else "pending"},
        "generated_utc": datetime.now(timezone.utc).isoformat(),
    }
    write_json(out / "PACKAGE_MANIFEST.json", plan)
    write_json(out / "PACKAGE_LOCAL_INPUTS.json", {"files": files, "note": "Local only. Absolute paths are removed from delivered manifest."})
    if args.archive:
        if not args.native_blend:
            raise ValueError("Refusing archive creation before root designates the final native .blend")
        archive_path = args.archive.resolve()
        archive_path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as archive:
            for row in files:
                p = Path(row["source_path"])
                if p.stat().st_size != row["bytes"] or sha256(p) != row["sha256"]:
                    raise ValueError("Input changed after preflight: " + str(p))
                archive.write(p, row["path"], compress_type=zipfile.ZIP_STORED if p.suffix == ".blend" else zipfile.ZIP_DEFLATED)
            archive.write(out / "PACKAGE_MANIFEST.json", "V1/PACKAGE_MANIFEST.json")
        report = verify_archive(archive_path, out / "ARCHIVE_VERIFICATION.json")
        print(json.dumps(report, indent=2))
    else:
        print(json.dumps({"status": plan["status"], "counts": plan["counts"], "excluded": sorted(excluded), "manifest": str(out / "PACKAGE_MANIFEST.json")}, indent=2))
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    parser.add_argument("--project-root", type=Path, help="Checkout root containing V1/ and shared/. Autodetected in both scratch/project and a standalone checkout.")
    parser.add_argument("--source-commit", default=COMMIT)
    parser.add_argument("--source-repository-url", default=REPOSITORY)
    parser.add_argument("--native-blend", type=Path)
    parser.add_argument("--blender", type=Path)
    parser.add_argument("--replay", action="store_true", help="Render two low-resolution checks from the loaded native scene only; no builder is run")
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--verify-archive", type=Path)
    args = parser.parse_args()
    if args.verify_archive:
        print(json.dumps(verify_archive(args.verify_archive, args.output / "ARCHIVE_VERIFICATION.json"), indent=2))
    else:
        build_plan(args)


if __name__ == "__main__":
    main()
