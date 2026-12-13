#!/usr/bin/env python3
"""Download only the request's locked assets; optionally decode their GLBs."""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[2]


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def asset_path(root: Path, relative: str) -> Path:
    if not isinstance(relative, str) or Path(relative).is_absolute():
        raise ValueError("Asset path must be repository-relative")
    path = (root / relative).resolve()
    if not path.is_relative_to((root / "car_references/assets").resolve()):
        raise ValueError(f"Asset path must stay below car_references/assets: {relative}")
    return path


def decoded_path(asset: dict, root: Path) -> Path:
    original = asset_path(root, asset["path"])
    return asset_path(root, asset["decoded_path"]) if asset.get("decoded_path") else original.parent / "decoded" / original.name


def validate_manifest(manifest: dict, root: Path) -> None:
    if not isinstance(manifest, dict) or not isinstance(manifest.get("assets"), list):
        raise ValueError("Manifest must contain an assets array, which may be empty")
    ids, paths = set(), set()
    for asset in manifest["assets"]:
        if not isinstance(asset, dict) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", asset.get("id", "")):
            raise ValueError("Each asset requires a filename-safe id")
        if asset["id"] in ids:
            raise ValueError(f"Duplicate asset ID: {asset['id']}")
        ids.add(asset["id"])
        url = urllib.parse.urlsplit(asset.get("url", ""))
        if url.scheme != "https" or not url.netloc or url.username or url.password:
            raise ValueError(f"Asset {asset['id']} requires a public HTTPS source URL")
        if not re.fullmatch(r"[0-9a-f]{64}", asset.get("sha256", "")):
            raise ValueError(f"Asset {asset['id']} requires a lowercase SHA256 lock")
        original = asset_path(root, asset["path"])
        if original in paths:
            raise ValueError(f"Duplicate asset output: {asset['path']}")
        paths.add(original)
        if not isinstance(asset.get("decode", False), bool):
            raise ValueError("decode must be boolean")
        if asset.get("decode"):
            if original.suffix.lower() != ".glb":
                raise ValueError("Only GLB assets support decode:true")
            output = decoded_path(asset, root)
            if output == original or output in paths:
                raise ValueError("Decoded assets must have distinct output paths")
            paths.add(output)
        converter=asset.get("converter")
        if converter is not None:
            if converter != "approach_yaris_png" or asset.get("decode") or original.suffix.lower() != ".gz":
                raise ValueError("Only the locked Yaris gzip-to-native converter is supported")
            output=asset_path(root,asset.get("prepared_path"))
            if output.suffix.lower() != ".glb" or output==original or output in paths:
                raise ValueError("Converted Yaris must use a distinct prepared GLB path")
            paths.add(output)
        if "bytes" in asset and (type(asset["bytes"]) is not int or asset["bytes"] < 1):
            raise ValueError("Optional bytes lock must be a positive integer")


def fetch(asset: dict, root: Path) -> dict:
    start = time.monotonic()
    destination = asset_path(root, asset["path"])
    result = {"id": asset["id"], "path": asset["path"], "source_url": asset["url"],
              "sha256": asset["sha256"], "downloaded": False}
    for field in ("license", "source_page", "author", "attribution_file"):
        if field in asset:
            result[field] = asset[field]
    valid = destination.is_file() and digest(destination) == asset["sha256"]
    if valid and "bytes" in asset:
        valid = destination.stat().st_size == asset["bytes"]
    if not valid:
        destination.parent.mkdir(parents=True, exist_ok=True)
        for attempt in range(3):
            temporary = None
            try:
                with tempfile.NamedTemporaryFile(dir=destination.parent, prefix=destination.name + ".", suffix=".partial", delete=False) as stream:
                    temporary = Path(stream.name)
                    request = urllib.request.Request(asset["url"], headers={"User-Agent": "CarReferenceAssetPreparation/1.0"})
                    with urllib.request.urlopen(request, timeout=45) as response:
                        if urllib.parse.urlsplit(response.url).scheme != "https":
                            raise ValueError("Asset redirect left HTTPS")
                        while block := response.read(1024 * 1024):
                            stream.write(block)
                if "bytes" in asset and temporary.stat().st_size != asset["bytes"]:
                    raise ValueError(f"Deterministic byte-size mismatch for {asset['id']}; no retry")
                if digest(temporary) != asset["sha256"]:
                    raise ValueError(f"Deterministic SHA256 mismatch for {asset['id']}; no retry")
                os.replace(temporary, destination)
                result.update(downloaded=True, download_attempts=attempt + 1)
                break
            except (urllib.error.URLError, TimeoutError) as error:
                if isinstance(error, urllib.error.HTTPError) and error.code < 500 and error.code not in (408, 429):
                    raise
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
            finally:
                if temporary and temporary.exists():
                    temporary.unlink()
    result["bytes"] = destination.stat().st_size
    result["seconds"] = round(time.monotonic() - start, 3)
    return result


def decode(asset: dict, root: Path) -> dict:
    original = asset_path(root, asset["path"])
    output = decoded_path(asset, root)
    proof_path = Path(str(output) + ".conversion.json")
    valid = False
    if output.is_file() and proof_path.is_file():
        try:
            proof = json.loads(proof_path.read_text())
            valid = proof["input_sha256"] == asset["sha256"] and proof["output_sha256"] == digest(output)
        except (KeyError, ValueError):
            valid = False
    if not valid:
        subprocess.run(["node", str(root / "shared/tools/decode_glb.cjs"), str(original), str(output)], check=True)
    proof = json.loads(proof_path.read_text())
    if proof["input_sha256"] != asset["sha256"] or proof["output_sha256"] != digest(output):
        raise ValueError(f"Decoded identity mismatch: {asset['id']}")
    return {"decoded_path": str(output.relative_to(root)), "decoded_sha256": proof["output_sha256"],
            "decoded_bytes": output.stat().st_size, "conversion_receipt": str(proof_path.relative_to(root))}


def prepare_locked_converter(asset: dict, root: Path) -> dict:
    """One declared codec conversion; no arbitrary manifest commands are run."""
    if asset.get("converter") != "approach_yaris_png":
        raise ValueError("Unsupported asset converter")
    original=asset_path(root,asset["path"])
    output=asset_path(root,asset["prepared_path"])
    proof_path=Path(str(output)+".conversion.json")
    converter=root/"car_references/infra/prepare_approach_yaris.py"
    decoder=root/"shared/tools/decode_glb.cjs"
    def valid():
        if not output.is_file() or not proof_path.is_file():return False
        try:
            proof=json.loads(proof_path.read_text())
            return (proof["input_sha256"]==asset["sha256"]
                    and proof["output_sha256"]==digest(output)
                    and proof["converter_sha256"]==digest(converter)
                    and proof["upstream_decoder_sha256"]==digest(decoder)
                    and len(proof["image_conversions"])==7
                    and all(x.get("exact_decoded_pixel_roundtrip") is True for x in proof["image_conversions"]))
        except (KeyError,ValueError):return False
    if not valid():
        subprocess.run(["/usr/bin/python3",str(converter),str(original),str(output)],check=True)
    if not valid():raise ValueError("Yaris prepared asset or codec proof identity differs")
    proof=json.loads(proof_path.read_text())
    return {"converter":asset["converter"],"prepared_path":str(output.relative_to(root)),
            "prepared_sha256":proof["output_sha256"],"prepared_bytes":output.stat().st_size,
            "conversion_receipt":str(proof_path.relative_to(root)),
            "native_visual_ready":False}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default="car_references/assets/manifest.json")
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--receipt", default="car_output/receipts/asset_preparation.json")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.plan:
        plan = json.loads(args.plan.read_text())
        args.manifest = plan["request"]["asset_manifest"]
    manifest_path = asset_path(ROOT, args.manifest)
    manifest = json.loads(manifest_path.read_text())
    validate_manifest(manifest, ROOT)
    if args.plan and digest(manifest_path) != plan["asset_manifest_sha256"]:
        raise ValueError("Asset manifest changed after the plan was frozen")
    receipt_path = ROOT / args.receipt
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    receipt = {"schema": 1, "manifest_path": args.manifest, "manifest_sha256": digest(manifest_path),
               "run_id": os.environ.get("GITHUB_RUN_ID"), "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
               "git_sha": os.environ.get("GITHUB_SHA"), "started_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
               "status": "RUNNING", "assets": [], "failures": []}

    def save():
        receipt["elapsed_seconds"] = round(time.monotonic() - started, 3)
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")

    if not manifest["assets"]:
        receipt.update(status="NO_ASSETS_DECLARED_NO_DOWNLOAD", downloaded=0)
        save()
        print(json.dumps({"status": receipt["status"], "assets": 0, "receipt": str(receipt_path.relative_to(ROOT))}))
        return
    save()
    records = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, min(8, args.workers))) as pool:
        futures = {pool.submit(fetch, asset, ROOT): asset for asset in manifest["assets"]}
        for future in concurrent.futures.as_completed(futures):
            asset = futures[future]
            try:
                records[asset["id"]] = future.result()
                print(json.dumps({"id": asset["id"], "status": "ORIGINAL_HASH_VERIFIED"}), flush=True)
            except Exception as error:
                receipt["failures"].append({"id": asset["id"], "phase": "download", "error": repr(error)})
            receipt["assets"] = [records[a["id"]] for a in manifest["assets"] if a["id"] in records]
            save()
    if not receipt["failures"]:
        for asset in manifest["assets"]:
            if not asset.get("decode") and not asset.get("converter"):
                continue
            try:
                records[asset["id"]].update(prepare_locked_converter(asset,ROOT)
                                           if asset.get("converter") else decode(asset, ROOT))
            except Exception as error:
                receipt["failures"].append({"id": asset["id"], "phase": "decode", "error": repr(error)})
            save()
    receipt["status"] = "FAILED_ASSET_PREPARATION" if receipt["failures"] else "LOCKED_ASSETS_PREPARED_NOT_VISUAL_READY"
    receipt["downloaded"] = sum(bool(a["downloaded"]) for a in receipt["assets"])
    receipt["ended_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    save()
    print(json.dumps({"status": receipt["status"], "assets": len(receipt["assets"]), "downloaded": receipt["downloaded"]}))
    if receipt["failures"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
