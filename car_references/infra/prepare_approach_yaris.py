#!/usr/bin/env python3
"""Decode the pinned CC-BY Yaris derivative for native Blender import.

This is an asset codec conversion, not a renderer.  It retains every source
position, normal, UV, triangle, node transform and material.  Only gzip,
meshopt and WebP packaging changes.  The upstream attribution remains in
glTF asset.extras.  No reference-video pixels are inputs.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import zlib

VERSION = "V01_APPROACH_YARIS_CODEC_R01"
GZIP_SHA256 = "3e196d3a273c97acc9ba65bf40cf642c51e9222f4166fe155a89ea13f0879727"
GLB_SHA256 = "b32117a9b048e80186cf9ebc55f90d0be2ba92dd7ccc96037ab5da91f88c550f"
PIXEL_SHA256 = (
    "2913d749ee6bee7fbf6c3bb767e949253b5236b3b5c6b33b243c1196e863b432",
    "7ef791f798027444fac80cbda1b6c65986c189881a5bab0ff393ba3790819765",
    "8069415d0b6145669e49f15b3461ea1d43483ec5505bb6ad766e42b154ac575e",
    "056bd91bda874720bcdb29aa480cac537088504d86f81ef3c7081610130729d3",
    "675188f1c772153fd61237f7699e5819278081ea02c6c5a6d3e3c9437004fc2b",
    "af2560a7b351d62f0c94d446fa410d53dae7322e3f0e3cdc4e2f1e4a40c74acc",
    "b739fad3efcc5f6768c9b62264f63ef5b8fb433bd923e22c65e011715dc70b6c",
)
ROOT = Path(__file__).resolve().parents[2]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def unpack_glb(data):
    if struct.unpack_from("<III", data) != (0x46546C67, 2, len(data)):
        raise ValueError("Invalid glTF2 binary header")
    result = {}
    offset = 12
    while offset < len(data):
        size, kind = struct.unpack_from("<II", data, offset)
        result[kind] = data[offset + 8:offset + 8 + size]
        offset += 8 + size
    if offset != len(data) or set(result) != {0x4E4F534A, 0x004E4942}:
        raise ValueError("Unexpected GLB chunk structure")
    return json.loads(result[0x4E4F534A]), result[0x004E4942]


def pack_glb(document, binary):
    header = json.dumps(document, separators=(",", ":"), ensure_ascii=False).encode()
    header += b" " * (-len(header) % 4)
    binary += b"\0" * (-len(binary) % 4)
    return (struct.pack("<III", 0x46546C67, 2, 28 + len(header) + len(binary))
            + struct.pack("<II", len(header), 0x4E4F534A) + header
            + struct.pack("<II", len(binary), 0x004E4942) + binary)


def png_bytes(width, height, channels, pixels):
    """Fixed filter, channel order and compression; no color/profile edits."""
    if channels not in (3, 4) or len(pixels) != width * height * channels:
        raise ValueError("PNG must retain source RGB or straight RGBA")
    def chunk(kind, payload):
        return struct.pack(">I", len(payload)) + kind + payload + struct.pack(
            ">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)
    stride = width * channels
    scanlines = b"".join(b"\0" + pixels[y * stride:(y + 1) * stride] for y in range(height))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2 if channels == 3 else 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(scanlines, level=9)) + chunk(b"IEND", b""))


def prepare(input_path, output_path):
    from PIL import Image, __version__ as pillow_version, features
    input_path, output_path = Path(input_path), Path(output_path)
    original = input_path.read_bytes()
    if sha(original) != GZIP_SHA256:
        raise ValueError("Yaris gzip differs from pinned public derivative")
    uncompressed = gzip.decompress(original)
    if sha(uncompressed) != GLB_SHA256:
        raise ValueError("Yaris decompressed GLB differs from pinned source")
    decoder = ROOT / "shared/tools/decode_glb.cjs"
    with tempfile.TemporaryDirectory(prefix="yaris_codec_") as temporary:
        raw = Path(temporary) / "source.glb"
        decoded = Path(temporary) / "decoded.glb"
        raw.write_bytes(uncompressed)
        subprocess.run(["node", str(decoder), str(raw), str(decoded)], check=True)
        decoded_bytes = decoded.read_bytes()
        meshopt_proof = json.loads(Path(str(decoded) + ".conversion.json").read_text())
        document, binary = unpack_glb(decoded_bytes)
    if len(document.get("meshes", [])) != 8 or len(document.get("images", [])) != 7:
        raise ValueError("Yaris source structure changed")
    preserved_keys = ("asset", "nodes", "meshes", "accessors", "materials", "scenes", "scene")
    preserved = {key: sha(json.dumps(document.get(key), sort_keys=True).encode())
                 for key in preserved_keys}
    replacements, image_records = {}, []
    for index, image in enumerate(document["images"]):
        if image.get("mimeType") != "image/webp" or "bufferView" not in image:
            raise ValueError("Expected all seven embedded source WebP maps")
        view_id = image["bufferView"]
        view = document["bufferViews"][view_id]
        start, size = view.get("byteOffset", 0), view["byteLength"]
        compressed = binary[start:start + size]
        source = Image.open(io.BytesIO(compressed))
        source.load()
        if source.mode not in {"RGB", "RGBA"}:
            raise ValueError("Unexpected WebP channel interpretation")
        pixels = source.tobytes()
        if sha(pixels) != PIXEL_SHA256[index]:
            raise ValueError("WebP decoded pixels differ from the reviewed pinned map")
        png = png_bytes(*source.size, len(source.mode), pixels)
        reopened = Image.open(io.BytesIO(png)); reopened.load()
        if reopened.mode != source.mode or reopened.size != source.size or reopened.tobytes() != pixels:
            raise ValueError("WebP to PNG changed a decoded pixel/channel")
        if view_id in replacements:
            raise ValueError("Unexpected shared image bufferView")
        replacements[view_id] = png
        image["mimeType"] = "image/png"
        image_records.append({"image": index, "width": source.width, "height": source.height,
            "mode": source.mode, "source_webp_sha256": sha(compressed),
            "decoded_pixels_sha256": sha(pixels), "png_sha256": sha(png),
            "exact_decoded_pixel_roundtrip": True,
            "color_handling": "No gamma, ICC, orientation, swizzle or alpha premultiplication; glTF color-slot semantics retained"})
    packed_binary = bytearray()
    non_image_proofs = []
    for index, view in enumerate(document["bufferViews"]):
        if view.get("buffer", 0) != 0:
            raise ValueError("External source buffers are not permitted")
        old = binary[view.get("byteOffset", 0):view.get("byteOffset", 0) + view["byteLength"]]
        new = replacements.get(index, old)
        packed_binary.extend(b"\0" * (-len(packed_binary) % 4))
        view["byteOffset"] = len(packed_binary)
        view["byteLength"] = len(new)
        packed_binary.extend(new)
        if index not in replacements:
            non_image_proofs.append({"bufferView": index, "sha256": sha(old), "bytes": len(old)})
    for texture in document.get("textures", []):
        extensions = texture.get("extensions", {})
        webp = extensions.pop("EXT_texture_webp", None)
        if webp is None or "source" not in webp:
            raise ValueError("Expected explicit WebP texture source")
        texture["source"] = webp["source"]
        if not extensions:
            texture.pop("extensions", None)
    for key in ("extensionsUsed", "extensionsRequired"):
        if key in document:
            document[key] = [name for name in document[key] if name != "EXT_texture_webp"]
            if not document[key]:
                document.pop(key)
    document["buffers"] = [{"byteLength": len(packed_binary)}]
    for key, digest in preserved.items():
        if sha(json.dumps(document.get(key), sort_keys=True).encode()) != digest:
            raise ValueError("Codec changed source structure: " + key)
    result = pack_glb(document, bytes(packed_binary))
    check, check_bin = unpack_glb(result)
    for record in non_image_proofs:
        view = check["bufferViews"][record["bufferView"]]
        data = check_bin[view["byteOffset"]:view["byteOffset"] + view["byteLength"]]
        if sha(data) != record["sha256"]:
            raise ValueError("Repack changed geometry/UV/normal/accessor bytes")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(result)
    receipt = {"schema": VERSION, "input_sha256": GZIP_SHA256,
        "source_glb_sha256": GLB_SHA256, "output_sha256": sha(result),
        "input_bytes": len(original), "output_bytes": len(result),
        "converter_sha256": sha(Path(__file__).read_bytes()),
        "upstream_decoder_sha256": sha(decoder.read_bytes()),
        "meshopt_decode_output_sha256": meshopt_proof["output_sha256"],
        "counts_preserved": meshopt_proof["counts_preserved"],
        "preserved_structure_sha256": preserved, "non_image_buffers_preserved": non_image_proofs,
        "image_conversions": image_records,
        "codec_versions": {"Pillow": pillow_version, "libwebp": features.version_module("webp"),
                           "zlib": zlib.ZLIB_VERSION},
        "remaining_extensions": check.get("extensionsUsed", []),
        "source_metadata": check["asset"],
        "status": "CODEC_AND_DATA_PASS_ONLY_PENDING_NATIVE_BLENDER_IMPORT_AND_CAMERA_QA"}
    Path(str(output_path) + ".conversion.json").write_text(json.dumps(receipt, indent=2) + "\n")
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    arguments = parser.parse_args()
    result = prepare(arguments.input, arguments.output)
    print(json.dumps({key: result[key] for key in ("schema", "output_sha256", "output_bytes", "status")}))
