"""Inspect native drawn contour clearance without rendering.

The result counts sampled evaluated mesh vertices, not pixel area. It catches
occluded shoes and head edges that a single joint-center camera ray can miss.
It is supporting evidence; actual GitHub pictures still decide visual quality.
"""
from collections import Counter
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view


def environment_bvh(objects, depsgraph):
    vertices, faces, names = [], [], []
    for ob in objects:
        if ob.type != 'MESH' or ob.hide_render:
            continue
        ev = ob.evaluated_get(depsgraph)
        mesh = ev.to_mesh()
        offset = len(vertices)
        vertices.extend(ev.matrix_world @ v.co for v in mesh.vertices)
        for polygon in mesh.polygons:
            faces.append(tuple(offset + i for i in polygon.vertices))
            names.append(ob.name)
        ev.to_mesh_clear()
    return (BVHTree.FromPolygons(vertices, faces, all_triangles=False), names) if faces else None


def contour_part(name):
    name = name.lower()
    # "flywheel" contains "heel" but names a prop, not a supporting foot.
    if any(word in name for word in ('shoe', 'sole', 'foot', 'toe')) or ('heel' in name and 'wheel' not in name):
        return 'shoe_or_sole'
    if any(word in name for word in ('leg', 'thigh', 'shin', 'knee')):
        return 'leg'
    if any(word in name for word in ('head', 'hair', 'crown', 'skull', 'nape')):
        return 'head'
    if any(word in name for word in ('hand', 'palm', 'finger', 'wrist')):
        return 'hand'
    if any(word in name for word in ('torso', 'hood', 'neck')):
        return 'torso_or_neck'
    return 'other'


def inspect_contours(scene, environment_objects, max_samples_per_curve=256, depth_tolerance_m=0.01):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    tree = environment_bvh(environment_objects, depsgraph)
    origin = scene.camera.matrix_world.translation.copy()
    width = scene.render.resolution_x * scene.render.resolution_percentage / 100
    height = scene.render.resolution_y * scene.render.resolution_percentage / 100
    records = []
    for ob in scene.objects:
        if ob.type != 'CURVE' or ob.hide_render or not ob.get('authored_curve'):
            continue
        ev = ob.evaluated_get(depsgraph)
        mesh = ev.to_mesh()
        points = [ev.matrix_world @ v.co for v in mesh.vertices]
        ev.to_mesh_clear()
        if not points:
            continue
        count = len(points)
        if count <= max_samples_per_curve:
            indices = set(range(count))
        else:
            indices = {round(i * (count - 1) / (max_samples_per_curve - 1))
                       for i in range(max_samples_per_curve)}
        # Explicit extrema prevent uniformly spaced sampling from missing the
        # lowest sole point or the furthest forehead contour.
        for axis in range(3):
            indices.add(min(range(count), key=lambda i: points[i][axis]))
            indices.add(max(range(count), key=lambda i: points[i][axis]))
        blockers, margins, examples = Counter(), [], []
        for index in sorted(indices):
            p = points[index]
            ray = p - origin
            if tree is None or ray.length == 0:
                continue
            hit, _, polygon, distance = tree[0].ray_cast(origin, ray.normalized())
            margin = ray.length - distance if hit is not None else 0
            if hit is not None and margin > depth_tolerance_m:
                name = tree[1][polygon]
                blockers[name] += 1
                margins.append(margin)
                if len(examples) < 6:
                    pixel = world_to_camera_view(scene, scene.camera, p)
                    examples.append({'world_m': list(p),
                                     'pixel': [pixel.x * width, (1 - pixel.y) * height],
                                     'occluder': name, 'depth_margin_m': margin})
        label = ob.get('shape_label', ob.name)
        records.append({'object': ob.name, 'shape_label': label, 'part': contour_part(label),
                        'evaluated_vertex_count': count, 'sample_count': len(indices),
                        'occluded_samples': sum(blockers.values()),
                        'occluders': dict(blockers),
                        'maximum_depth_margin_m': max(margins, default=0),
                        'examples': examples})
    parts = {}
    for row in records:
        part = parts.setdefault(row['part'], {'samples': 0, 'occluded_samples': 0, 'occluders': Counter()})
        part['samples'] += row['sample_count']
        part['occluded_samples'] += row['occluded_samples']
        part['occluders'].update(row['occluders'])
    for part in parts.values():
        part['occluders'] = dict(part['occluders'])
    return {'frame': scene.frame_current, 'rendered': False,
            'method': 'Evaluated authored-curve mesh vertex samples, including 3D extrema, ray-tested against visible prop meshes.',
            'limitation': 'Counts are sampled geometry vertices, not screen pixel area or a visual approval.',
            'depth_tolerance_m': depth_tolerance_m,
            'parts': parts, 'curves': records}
