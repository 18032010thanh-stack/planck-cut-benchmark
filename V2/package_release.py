#!/usr/bin/env python3
"""Plan/verify an allowlisted V2 asset package; bind only a designated native scene.

No archive is created without --native-blend and a successful read-only Blender
identity/bake check. Repository Python source is intentionally not packaged.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

VARIANT_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = VARIANT_ROOT.parent
DEFAULT_OUT = VARIANT_ROOT / "packaging"
DEFAULT_COMMIT = "7f6960b0bd98287b2f62ac92cf829dbed70e754a"


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def safe_archive_path(value):
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError("Unsafe archive path: " + value)
    return str(path)


def make_file(path, archive_path, role):
    path = Path(path).resolve()
    if not path.is_file():
        raise FileNotFoundError(path)
    return {"source_path": str(path), "path": safe_archive_path(archive_path), "role": role, "bytes": path.stat().st_size, "sha256": sha256(path)}


def public_file(record):
    return {key: value for key, value in record.items() if key != "source_path"}


def verify_archive(path, report_path):
    path = Path(path).resolve()
    with zipfile.ZipFile(path) as archive:
        manifest_name = "V2/PACKAGE_MANIFEST.json"
        manifest = json.loads(archive.read(manifest_name))
        expected_names = {item["path"] for item in manifest["files"]} | {manifest_name}
        actual_names = set(archive.namelist())
        if actual_names != expected_names or len(actual_names) != len(archive.namelist()):
            raise ValueError("Unexpected/missing/duplicated archive members")
        verified = []
        for record in manifest["files"]:
            safe_archive_path(record["path"])
            digest = hashlib.sha256()
            size = 0
            with archive.open(record["path"]) as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
                    size += len(chunk)
            if size != record["bytes"] or digest.hexdigest() != record["sha256"]:
                raise ValueError("Archive payload mismatch: " + record["path"])
            verified.append(record["path"])
        models = [row for row in manifest["resources"] if row["kind"] == "model"]
        skies = [row for row in manifest["resources"] if row["kind"] == "environment_sky"]
        assert len(models) == 39 and len({row["id"] for row in models}) == 39
        assert len(skies) == 1
        assert manifest["native_blend"]["status"] == "verified_designated_native_scene"
    report = {"schema": 1, "archive": str(path), "sha256": sha256(path), "bytes": path.stat().st_size, "verified_file_count": len(verified), "models": len(models), "environment_skies": len(skies), "integrity_pass": True, "scope": "Hash/size/allowlist validation only, not visual quality approval."}
    write_json(report_path, report)
    return report


def build_plan(args):
    out = args.output.resolve()
    metadata = out / "metadata"
    metadata.mkdir(parents=True, exist_ok=True)
    assets = VARIANT_ROOT / "assets"
    release = json.loads((VARIANT_ROOT / "RELEASE_CHECKPOINT.json").read_text())
    expected_builder = release["source"]["builder_sha256"]
    expected_face = release["source"]["face_generator_sha256"]
    assert sha256(VARIANT_ROOT / "build.py") == expected_builder, "Canonical builder changed"
    assert sha256(VARIANT_ROOT / "make_face_texture.py") == expected_face, "Canonical face generator changed"
    used = json.loads((VARIANT_ROOT / "USED_ASSET_MANIFEST.json").read_text())["assets"]
    assert len(used) == 39 and len({row["id"] for row in used}) == 39
    locks = {row["id"]: row for row in json.loads((PROJECT_ROOT / "shared/tools/asset_locks_V2.json").read_text())["assets"]}
    catalog_path = assets / "tevy_catalog.json"
    skies_path = assets / "skies.json"
    catalog = {row["slug"]: row for row in json.loads(catalog_path.read_text())["models"]} if catalog_path.exists() else {}
    skies = {row["slug"]: row for row in json.loads(skies_path.read_text())["skies"]} if skies_path.exists() else {}
    derivations = json.loads((VARIANT_ROOT / "ASSET_DERIVATIONS.json").read_text())
    comparison_path = metadata / "MODEL_MODIFICATION_COMPARISON.json"
    comparison = json.loads(comparison_path.read_text())
    assert comparison["embedded_builder_sha256"] == expected_builder
    assert comparison["scene_file_unchanged"] and comparison["counts"]["source_models_compared"] == 39
    measured = {row["id"]: row for row in comparison["models"]}
    files = []
    resources = []

    def add(path, arc, role):
        record = make_file(path, arc, role)
        files.append(record)
        return public_file(record)

    for row in sorted(used, key=lambda value: value["id"]):
        source_id = row["id"]
        lock = locks[source_id]
        original = assets / (source_id + ".glb")
        if sha256(original) != lock["sha256"] or original.stat().st_size != lock["bytes"]:
            raise ValueError("Original does not match locked source: " + source_id)
        original_record = add(original, f"V2/assets/{source_id}.glb", "pristine_original_model")
        decoded_path = assets / "decoded" / (source_id + ".glb")
        conversion = decoded_path.with_suffix(".glb.conversion.json")
        same_as_original = not decoded_path.exists() or sha256(decoded_path) == original_record["sha256"]
        if same_as_original:
            decoded_record = {**original_record, "role": "blender_ready_model", "aliases_original": True}
        else:
            decoded_record = {**add(decoded_path, f"V2/assets/decoded/{source_id}.glb", "blender_ready_decoded_model"), "aliases_original": False}
        source_meta = metadata / "assets" / source_id
        source_meta.mkdir(parents=True, exist_ok=True)
        provider = "Tevy" if row["source_page"].startswith("https://tevy.dev/") else "Grab3D" if source_id in {"mansion", "modern-house"} else "Sketchfab author with documented public mirror"
        provider_record = catalog.get(source_id)
        previous_snapshot = source_meta / "SOURCE_AND_DERIVATION.json"
        if provider_record is None and previous_snapshot.exists():
            provider_record = json.loads(previous_snapshot.read_text()).get("provider_record")
        if provider_record is None and (assets / (source_id + "_manifest.json")).exists():
            provider_record = json.loads((assets / (source_id + "_manifest.json")).read_text())
        measured_row = measured[source_id]
        snapshot = {
            "id": source_id, "name": row["name"], "provider": provider,
            "source_page": row["source_page"], "download_url": lock["url"],
            "original_sha256": lock["sha256"], "original_bytes": lock["bytes"],
            "license": row["license"], "author": lock.get("author"),
            "provider_record": provider_record,
            "changes_in_this_variant": derivations["models"][source_id],
            "measured_modifications": {key: measured_row[key] for key in ["geometry_modified_by_defined_criteria", "material_shader_modified_by_defined_criteria", "rig_modified_by_defined_criteria", "modified_any_defined_category"]},
            "modified_scene_storage": "V2/scene/V2_FREE_ASSET_FINAL.blend once bound; the original/decoded GLBs remain pristine source resources.",
        }
        write_json(source_meta / "SOURCE_AND_DERIVATION.json", snapshot)
        metadata_files = [add(source_meta / "SOURCE_AND_DERIVATION.json", f"V2/metadata/assets/{source_id}/SOURCE_AND_DERIVATION.json", "source_license_derivation_metadata")]
        if conversion.exists():
            receipt = json.loads(conversion.read_text())
            assert receipt["input_sha256"] == lock["sha256"]
            assert receipt["output_sha256"] == decoded_record["sha256"]
            metadata_files.append(add(conversion, f"V2/metadata/assets/{source_id}/CONVERSION_RECEIPT.json", "lossless_geometry_decode_receipt"))
        for suffix in ["_LICENSE.txt", "_LICENSE.json", "_SOURCE.json", "_ATTRIBUTION.txt", "_source.html"]:
            source_file = assets / (source_id + suffix)
            if source_file.exists():
                metadata_files.append(add(source_file, f"V2/metadata/assets/{source_id}/{source_file.name}", "original_provider_or_license_evidence"))
        resources.append({
            "id": source_id, "name": row["name"], "kind": "model",
            "source_url": row["source_page"], "download_url": lock["url"], "license": row["license"],
            "author": lock.get("author"), "original": original_record, "decoded": decoded_record,
            "metadata_files": metadata_files, "derivations": derivations["models"][source_id],
            "measured_modifications": snapshot["measured_modifications"],
        })

    sky = locks["sky-cumulus-towers"]
    sky_path = PROJECT_ROOT / sky["path"]
    assert sha256(sky_path) == sky["sha256"] and sky_path.stat().st_size == sky["bytes"]
    sky_record = add(sky_path, "V2/assets/sky.jpg", "pristine_environment_sky")
    sky_provider = skies.get("cumulus-towers")
    if sky_provider is None and (metadata / "SKY_SOURCE.json").exists():
        sky_provider = json.loads((metadata / "SKY_SOURCE.json").read_text())["provider_record"]
    if sky_provider is None:
        raise ValueError("Missing scoped sky provider/license record")
    sky_meta = {**sky, "source_page": "https://tevy.dev/skies/cumulus-towers", "provider_record": sky_provider, "changes": "Original image pixels retained; world intensity and lighting are authored scene parameters."}
    write_json(metadata / "SKY_SOURCE.json", sky_meta)
    sky_metadata = add(metadata / "SKY_SOURCE.json", "V2/metadata/SKY_SOURCE.json", "sky_source_license_metadata")
    resources.append({"id": sky["id"], "name": sky["name"], "kind": "environment_sky", "source_url": sky_meta["source_page"], "download_url": sky["url"], "license": sky["license"], "original": sky_record, "decoded": None, "metadata_files": [sky_metadata], "derivations": [sky_meta["changes"]]})

    authored_textures = []
    for name in ["hero_face_paint_r07.png", "friend_face_paint_r07.png"]:
        authored_textures.append(add(assets / name, f"V2/assets/{name}", "authored_texture_edit_for_existing_model"))
    add(VARIANT_ROOT / "ASSET_DERIVATIONS.json", "V2/metadata/ASSET_DERIVATIONS.json", "documented_variant_changes")
    add(comparison_path, "V2/metadata/MODEL_MODIFICATION_COMPARISON.json", "measured_source_to_scene_comparison")
    for name in ["CC0-1.0.txt", "CC-BY-4.0.txt", "LICENSE_TEXT_SOURCES.json"]:
        add(metadata / "licenses" / name, "V2/metadata/licenses/" + name, "license_text_or_source_receipt")
    attribution = "V2 third-party model credits\n\n" + (assets / "nissan_gtr_r35_ATTRIBUTION.txt").read_text() + "\nV2-specific changes:\n- " + "\n- ".join(derivations["models"]["nissan_gtr_r35"]) + "\n\n" + (assets / "honda_nsx_1990_ATTRIBUTION.txt").read_text() + "\nV2-specific changes:\n- " + "\n- ".join(derivations["models"]["honda_nsx_1990"]) + "\n\nOther model sources:35 Tevy CC0 models and2 Grab3D CC0 models. The Tevy Cumulus Towers sky is CC0. Source links and per-model changes are in PACKAGE_MANIFEST.json and metadata/assets.\n"
    (metadata / "ATTRIBUTION.txt").write_text(attribution)
    add(metadata / "ATTRIBUTION.txt", "V2/ATTRIBUTION.txt", "combined_third_party_attribution")

    native = {"path": None, "sha256": None, "bytes": None, "status": "pending_root_designated_native_scene"}
    if args.native_blend:
        if not args.blender:
            raise ValueError("--native-blend requires --blender for a read-only identity/bake check")
        native_path = args.native_blend.resolve()
        audit_path = metadata / "NATIVE_BLEND_AUDIT.json"
        command = [str(args.blender.resolve()), "-b", "-t", "4", "-P", str(VARIANT_ROOT / "inspect_native_for_pack.py"), "--", "--scene", str(native_path), "--expected-builder", expected_builder, "--used-manifest", str(VARIANT_ROOT / "USED_ASSET_MANIFEST.json"), "--output", str(audit_path)]
        log = out / "native_scene_pack_audit.log"
        with log.open("w") as stream:
            result = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT)
        if result.returncode != 0 or not audit_path.exists():
            raise RuntimeError("Native scene audit failed; see " + str(log))
        audit = json.loads(audit_path.read_text())
        if not audit["eligible_for_packaging"] or audit["scene_sha256"] != sha256(native_path):
            raise ValueError("Designated native scene did not pass the identity/bake check")
        native = {**add(native_path, "V2/scene/V2_FREE_ASSET_FINAL.blend", "designated_native_full_animation_scene"), "status": "verified_designated_native_scene", "embedded_builder_sha256": audit["embedded_builder_sha256"], "audit": "V2/metadata/NATIVE_BLEND_AUDIT.json"}
        add(audit_path, "V2/metadata/NATIVE_BLEND_AUDIT.json", "native_scene_identity_bake_provenance_check")

    repository_line = args.source_repository_url or "GitHub repository link supplied with the final delivery"
    readme = f"""# V2 — tài nguyên tái sử dụng\n\nGói này chứa đúng39 model nguồn đã dùng,1 sky và2 face atlas chỉnh sửa. Mô hình ứng viên bị loại không được đóng gói.\n\n## File Blender\n\nTrạng thái: {native['status']}. Khi đã bind, mở V2/scene/V2_FREE_ASSET_FINAL.blend bằng Blender4.3.2. Scene native chứa599frame ở24fps, camera, hai rig và animation đã bake; texture được pack. Title, subtitle, impact flash và âm thanh được hoàn thiện ở bước hậu kỳ chung.\n\n## Model gốc và bản sẵn cho Blender\n\nV2/assets chứa GLB gốc vàsky. V2/assets/decoded chứa các GLB cần giải nén meshopt/KTX2 trước khi import. Bản decoded bảo toàn mesh/UV/rig/animation gốc; đây không phải các model đã chỉnh trong scene. Khi decoded giống hệt bản gốc hoặc gốc đã import trực tiếp được, manifest trỏ cùng file để tránh nhân đôi dữ liệu. Các chỉnh sửa tạo hình, shader và rig được lưu trong file Blender native và tái lập bằng source GitHub.\n\nĐể rebuild offline, giải nén thư mục V2/assets vào checkout dự án tương ứng. Mã nguồn: {repository_line}\nCommit render: {args.source_commit}\nBuilder SHA256: {expected_builder}\nFace generator SHA256: {expected_face}\n\nRepository Python source không được nhân đôi trong gói tài nguyên này. Builder được định danh bằng commit render trên. Công cụ kiểm hash/size và đóng gói V2/package_release.py được cung cấp trong source release bổ sung của dự án; các commit bổ sung không thay đổi builder đã đóng băng.\n\n## Giấy phép và thay đổi\n\nHai model xe là CC BY4.0; giữ phần ghi công trong ATTRIBUTION.txt khi chia sẻ. Các model Tevy/Grab3D và sky là CC0. Toàn bộ nguồn, giấy phép và thay đổi từng model ở PACKAGE_MANIFEST.json, metadata/assets và metadata/licenses. Hai face atlas là output chỉnh texture của dự án, không phải tài nguyên bên thứ ba mới.\n\nSo sánh read-only với từng model pristine xác nhận23source model có thay đổi theo các tiêu chí đã công bố:12geometry/component-selection,20shader/material,1rig; các nhóm có chồng nhau. Object placement/scale, instance và pose không tính vào modified-model count. Pixel-only texture changes chưa có số đo nên đểnull; face atlas được khai riêng.\n\nManifest và checksum chỉ xác nhận danh tính/độ toàn vẹn tài nguyên, không chứng nhận độ tương đồng đồ họa của toàn video.\n"""
    (out / "README_PACKAGE.md").write_text(readme)
    add(out / "README_PACKAGE.md", "V2/README_PACKAGE.md", "package_readme")
    paths = [record["path"] for record in files]
    assert len(paths) == len(set(paths)), "Duplicate archive path"
    plan = {
        "schema": 1, "variant": "V2_FREE_ASSET", "frozen_builder_sha256": expected_builder,
        "face_generator_sha256": expected_face, "source_commit": args.source_commit,
        "source_repository_url": args.source_repository_url,
        "status": "ready_for_archive" if args.native_blend else "assets_verified_waiting_for_native_scene",
        "native_blend": native, "resources": resources, "authored_texture_edits": authored_textures,
        "counts": {"used_existing_model_sources": 39, "environment_sky_sources": 1, "authored_model_sources": 0, "authored_face_atlases": 2, "excluded_unused_model_candidates": 18, "modified_models_by_defined_criteria": comparison["counts"], "payload_files": len(files), "payload_bytes": sum(record["bytes"] for record in files)},
        "modification_criteria": comparison["criteria"],
        "source_model_edit_storage": "Modified source geometry/materials/rigs are preserved in the designated native .blend, not overwritten into pristine GLBs.",
        "files": [public_file(record) for record in files],
    }
    write_json(out / "PACKAGE_MANIFEST.json", plan)
    write_json(out / "PACKAGE_LOCAL_INPUTS.json", {"files": files, "note": "Local packaging plan only; absolute source paths are removed from the delivered manifest."})
    if args.archive:
        if not args.native_blend:
            raise ValueError("Refusing archive creation before root designates the native final .blend")
        archive_path = args.archive.resolve()
        archive_path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as archive:
            for record in files:
                path = Path(record["source_path"])
                if sha256(path) != record["sha256"] or path.stat().st_size != record["bytes"]:
                    raise ValueError("Input changed since verification: " + str(path))
                archive.write(path, record["path"])
            archive.write(out / "PACKAGE_MANIFEST.json", "V2/PACKAGE_MANIFEST.json")
        verification = verify_archive(archive_path, out / "ARCHIVE_VERIFICATION.json")
        print(json.dumps(verification, indent=2))
    else:
        print(json.dumps({"status": plan["status"], "models": 39, "sky": 1, "files": len(files), "bytes": plan["counts"]["payload_bytes"], "manifest": str(out / "PACKAGE_MANIFEST.json")}, indent=2))
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--native-blend", type=Path)
    parser.add_argument("--blender", type=Path)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--verify-archive", type=Path)
    parser.add_argument("--source-commit", default=DEFAULT_COMMIT)
    parser.add_argument("--source-repository-url")
    args = parser.parse_args()
    if args.verify_archive:
        print(json.dumps(verify_archive(args.verify_archive, args.output / "ARCHIVE_VERIFICATION.json"), indent=2))
    else:
        build_plan(args)


if __name__ == "__main__":
    main()
