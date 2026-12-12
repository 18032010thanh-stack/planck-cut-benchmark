#!/usr/bin/env python3
"""Read-only source-model comparison, run with Blender 4.3.2.

The scene file is never saved. Each baseline is freshly imported from the
decoded pristine source. Placement, object scale, duplicate instances, animation
poses, image resampling and datablock names are deliberately excluded.
"""
import argparse
import array
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
parser = argparse.ArgumentParser()
parser.add_argument("--scene", required=True)
parser.add_argument("--output", required=True)
parser.add_argument("--used-manifest", required=True)
args = parser.parse_args(argv)
scene_path = Path(args.scene).resolve()
output = Path(args.output).resolve()
variant_root = Path(args.used_manifest).resolve().parent
used_manifest = json.loads(Path(args.used_manifest).read_text())
source_rows = {row["id"]: row for row in used_manifest["assets"]}


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def stable_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def number(value):
    if isinstance(value, bool) or value is None or isinstance(value, str):
        return value
    if isinstance(value, (int, float)):
        return round(float(value), 7)
    try:
        return [number(x) for x in value]
    except (TypeError, ValueError):
        return {"rna_type": getattr(getattr(value, "bl_rna", None), "identifier", type(value).__name__)}


def surface_signature(mesh):
    # Canonical coordinates and cyclic face vertex sequences ignore reindexing.
    coords = [tuple(round(float(x) * 1000000) for x in vertex.co) for vertex in mesh.vertices]
    vertex_bytes = array.array("q", (x for co in sorted(coords) for x in co)).tobytes()
    face_hashes = []
    for face in mesh.polygons:
        ring = [coords[i] for i in face.vertices]
        if not ring:
            continue
        lowest = min(ring)
        rotations = [tuple(ring[i:] + ring[:i]) for i, point in enumerate(ring) if point == lowest]
        canonical = min(rotations)
        raw = array.array("q", [len(canonical)] + [x for point in canonical for x in point]).tobytes()
        face_hashes.append(hashlib.sha256(raw).digest())
    result = {
        "vertices": len(coords),
        "polygons": len(mesh.polygons),
        "vertex_positions_sha256": hashlib.sha256(vertex_bytes).hexdigest(),
        "face_surfaces_sha256": hashlib.sha256(b"".join(sorted(face_hashes))).hexdigest(),
    }
    result["signature"] = stable_hash(result)
    return result


def material_signature(material):
    if material is None:
        return stable_hash({"material": None})
    if not material.use_nodes or material.node_tree is None:
        return stable_hash({"use_nodes": False, "diffuse": number(material.diffuse_color)})
    node_properties = [
        "operation", "data_type", "blend_type", "gradient_type", "wave_type",
        "bands_direction", "rings_direction", "noise_dimensions", "normalize",
        "feature", "distance", "vector_type", "space", "uv_map", "distribution",
        "interpolation", "extension", "projection", "projection_blend", "use_clamp",
        "clamp_type", "from_instancer", "invert", "mode", "subsurface_method",
    ]
    memo = {}
    visiting = set()

    def visit(node):
        key = node.as_pointer()
        if key in memo:
            return memo[key]
        if key in visiting:
            return {"cycle": node.bl_idname}
        visiting.add(key)
        entry = {"type": node.bl_idname, "mute": node.mute, "properties": {}, "inputs": []}
        for attr in node_properties:
            if hasattr(node, attr):
                entry["properties"][attr] = number(getattr(node, attr))
        if node.type == "TEX_IMAGE":
            # Names, packed bytes and pixel dimensions may change through exact
            # deduplication or diagnostic downsampling. These are not repainting.
            entry["image"] = {
                "present": node.image is not None,
                "colorspace": node.image.colorspace_settings.name if node.image else None,
                "alpha_mode": node.image.alpha_mode if node.image else None,
            }
        if hasattr(node, "color_ramp"):
            entry["color_ramp"] = {
                "interpolation": node.color_ramp.interpolation,
                "mode": node.color_ramp.color_mode,
                "elements": [(number(e.position), number(e.color)) for e in node.color_ramp.elements],
            }
        for socket in node.inputs:
            value = {"socket": socket.name, "type": socket.bl_idname}
            if socket.is_linked:
                value["links"] = [{"output_socket": link.from_socket.name, "node": visit(link.from_node)} for link in socket.links]
            elif hasattr(socket, "default_value"):
                value["default"] = number(socket.default_value)
            entry["inputs"].append(value)
        visiting.remove(key)
        memo[key] = entry
        return entry

    outputs = [node for node in material.node_tree.nodes if node.type == "OUTPUT_MATERIAL" and node.is_active_output]
    return stable_hash({
        "outputs": [visit(node) for node in outputs],
        "use_backface_culling": material.use_backface_culling,
        "surface_render_method": getattr(material, "surface_render_method", None),
    })


def rig_signature(armature):
    return stable_hash([
        {
            "name": bone.name, "parent": bone.parent.name if bone.parent else None,
            "matrix_local": [number(row) for row in bone.matrix_local],
            "head": number(bone.head_local), "tail": number(bone.tail_local),
            "inherit_scale": bone.inherit_scale, "use_deform": bone.use_deform,
        }
        for bone in sorted(armature.bones, key=lambda b: b.name)
    ])


def snapshot(objects, baseline=False):
    meshes = []
    material_hashes = set()
    rig_hashes = set()
    cache = {}
    for ob in objects:
        if ob.type == "MESH":
            if baseline and ob.name.startswith("Icosphere") and len(ob.data.vertices) < 100:
                continue
            key = ob.data.as_pointer()
            if key not in cache:
                cache[key] = surface_signature(ob.data)
            geometry = cache[key]
            slots = [material_signature(slot.material) for slot in ob.material_slots]
            assigned = {slots[p.material_index] for p in ob.data.polygons if p.material_index < len(slots)}
            material_hashes.update(assigned)
            meshes.append({"object": ob.name, "mesh": ob.data.name, **geometry, "assigned_shader_signatures": sorted(assigned)})
        elif ob.type == "ARMATURE":
            rig_hashes.add(rig_signature(ob.data))
    return {
        "meshes": meshes,
        "mesh_objects": len(meshes),
        "unique_surface_signatures": sorted({row["signature"] for row in meshes}),
        "assigned_shader_signatures": sorted(material_hashes),
        "armature_signatures": sorted(rig_hashes),
    }


before_hash = digest(scene_path)
bpy.ops.wm.open_mainfile(filepath=str(scene_path))
embedded = next((t.as_string() for t in bpy.data.texts if "all visible mesh geometry" in t.as_string()), None)
grouped = defaultdict(list)
for ob in bpy.context.scene.objects:
    source = ob.get("source_asset")
    if source:
        grouped[source].append(ob)
scene_snapshots = {source: snapshot(objects) for source, objects in grouped.items() if source in source_rows}
report = {
    "schema": 1,
    "variant": "V2",
    "scene_path": str(scene_path),
    "scene_sha256": before_hash,
    "embedded_builder_sha256": hashlib.sha256(embedded.encode()).hexdigest() if embedded else None,
    "blender_version": bpy.app.version_string,
    "criteria": {
        "geometry": "Local vertex coordinates quantized to1e-6m, cyclic polygon surfaces, and selection/removal of source mesh components. Object placement/scale, duplicated intact meshes and posed deformation are excluded.",
        "material_shader": "Shader graphs reachable from active material outputs, functional node properties and input values, and shaders actually assigned to polygons. Datablock names, exact image bytes and image resampling are excluded. Texture-pixel-only changes are not measured by this category; authored face atlases are separately declared.",
        "rig": "Armature bone hierarchy, rest matrices/head/tail, inherit-scale and deform flags. Pose animation and object transforms are excluded.",
        "counts": "Unique original source models, not scene mesh objects or duplicated instances. A source is counted once if any retained instance meets a change criterion.",
    },
    "models": [],
}
for source in sorted(source_rows):
    row = source_rows[source]
    original = variant_root / "assets" / (source + ".glb")
    decoded = variant_root / "assets" / "decoded" / (source + ".glb")
    baseline_path = decoded if decoded.exists() else original
    assert digest(original) == row["sha256"], source
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(baseline_path))
    baseline = snapshot(list(bpy.context.scene.objects), baseline=True)
    target = scene_snapshots[source]
    original_surfaces = set(baseline["unique_surface_signatures"])
    target_surfaces = set(target["unique_surface_signatures"])
    new_surfaces = target_surfaces - original_surfaces
    missing_surfaces = original_surfaces - target_surfaces
    new_shaders = set(target["assigned_shader_signatures"]) - set(baseline["assigned_shader_signatures"])
    original_rigs = set(baseline["armature_signatures"])
    target_rigs = set(target["armature_signatures"])
    result = {
        "id": source,
        "original_sha256": row["sha256"],
        "baseline_import_path": str(baseline_path),
        "baseline_file_sha256": digest(baseline_path),
        "geometry_vertex_or_surface_edit": bool(new_surfaces),
        "geometry_source_component_selection": bool(missing_surfaces),
        "geometry_modified_by_defined_criteria": bool(new_surfaces or missing_surfaces),
        "material_shader_modified_by_defined_criteria": bool(new_shaders),
        "rig_modified_by_defined_criteria": original_rigs != target_rigs,
        "new_surface_signature_count": len(new_surfaces),
        "removed_original_surface_signature_count": len(missing_surfaces),
        "new_assigned_shader_signature_count": len(new_shaders),
        "original": baseline,
        "scene": target,
    }
    result["modified_any_defined_category"] = any(result[k] for k in ["geometry_modified_by_defined_criteria", "material_shader_modified_by_defined_criteria", "rig_modified_by_defined_criteria"])
    report["models"].append(result)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2))
    print("MODEL_COMPARE", source, result["geometry_modified_by_defined_criteria"], result["material_shader_modified_by_defined_criteria"], result["rig_modified_by_defined_criteria"], flush=True)

report["counts"] = {
    "source_models_compared": len(report["models"]),
    "geometry_modified": sum(row["geometry_modified_by_defined_criteria"] for row in report["models"]),
    "material_shader_modified": sum(row["material_shader_modified_by_defined_criteria"] for row in report["models"]),
    "rig_modified": sum(row["rig_modified_by_defined_criteria"] for row in report["models"]),
    "modified_any_defined_category": sum(row["modified_any_defined_category"] for row in report["models"]),
    "no_changes_detected_under_defined_criteria": sum(not row["modified_any_defined_category"] for row in report["models"]),
    "texture_pixel_only_changes_count": None,
}
report["scene_file_unchanged"] = digest(scene_path) == before_hash
assert report["scene_file_unchanged"]
output.write_text(json.dumps(report, indent=2))
print("COMPARISON_COMPLETE", json.dumps(report["counts"]), flush=True)
