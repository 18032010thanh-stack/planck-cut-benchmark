"""Read-only projection of the locked E46 front parts through actual receipts.

No Blender, camera fit, mesh change, image warp, or production asset is made.
The optional private overlays label exact geometry on existing native PNGs.
Use --case FRAME,RECEIPT,PNG; --capture selects the phone capture PNG for141.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import struct

import numpy as np

ASSET_SHA = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
REF_SHA = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
PART_IDS = {'front_fender_positive_x': 9, 'front_fender_negative_x': 10,
            'hood': 7, 'roof': 14}
OPTICS = np.array([[.587156711, -1.90783494, .63213345],
                   [-.58744849, -1.90733133, .63223564],
                   [.63207491, -2.05668203, .34189561],
                   [-.63103257, -2.05714910, .34023855]])


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def source(path):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != ASSET_SHA:
        raise ValueError('Requires the exact attributed E46 source')
    length = struct.unpack_from('<I', raw, 12)[0]
    gltf = json.loads(raw[20:20+length]); binary = raw[28+length:]

    def acc(index):
        a = gltf['accessors'][index]; v = gltf['bufferViews'][a['bufferView']]
        dtype = {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']]
        width = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        size = np.dtype(dtype).itemsize
        return np.ndarray((a['count'], width), dtype=dtype, buffer=binary,
            offset=v.get('byteOffset', 0)+a.get('byteOffset', 0),
            strides=(v.get('byteStride', size*width), size)).copy()

    def primitive(node_index, primitive_index=0):
        p = gltf['meshes'][gltf['nodes'][node_index]['mesh']]['primitives'][primitive_index]
        pts = acc(p['attributes']['POSITION'])[:, [0, 2, 1]]*[1., -1., 1.]
        return pts, acc(p['indices']).reshape(-1, 3).astype(int)

    body, triangles = primitive(4)
    assert gltf['nodes'][4]['name'] == 'Object_12'
    assert (len(body), len(triangles)) == (5889, 8117)
    parent = list(range(len(body)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i

    for tri in triangles:
        for i in tri[1:]:
            parent[find(int(i))] = find(int(tri[0]))
    groups = {}
    for i in range(len(body)):
        groups.setdefault(find(i), []).append(i)
    groups = list(groups.values())
    parts = {}
    for name, cid in PART_IDS.items():
        ids = np.asarray(groups[cid], int)
        faces = triangles[np.isin(triangles[:, 0], ids)]
        edges, counts = np.unique(np.sort(np.concatenate(
            (faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]])), axis=1),
            axis=0, return_counts=True)
        parts[name] = {'points': body[ids], 'indices': ids,
                       'boundary': body[edges[counts == 1]], 'faces': len(faces)}
    tires = {}
    for physical, node in [('front_left', 37), ('front_right', 39)]:
        pp = gltf['meshes'][gltf['nodes'][node]['mesh']]['primitives']
        matches = [i for i, p in enumerate(pp)
                   if gltf['materials'][p['material']]['name'] == 'tire-low']
        assert len(matches) == 1
        pts, faces = primitive(node, matches[0]); tires[physical] = pts
    return parts, tires


def camera_project(points, record):
    pose = record['builder_metadata']['vehicle_transform']; yaw = pose['yaw_radians']
    c, s = math.cos(yaw), math.sin(yaw)
    rotation = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    world = np.asarray(points) @ rotation.T + pose['location']
    camera = record['camera']; matrix = np.asarray(camera['matrix_world']).reshape(4, 4)
    assert camera['shift_x'] == camera['shift_y'] == 0 and camera['type'] == 'PERSP'
    relative = (world-matrix[:3, 3]) @ matrix[:3, :3]
    assert np.min(-relative[:, 2]) > camera['clip_start']
    focal = 1920*camera['lens']/36
    uv = np.column_stack((540+focal*relative[:, 0]/-relative[:, 2],
                          960-focal*relative[:, 1]/-relative[:, 2]))
    return uv


def bbox(uv):
    return np.r_[uv.min(axis=0), uv.max(axis=0)].tolist()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--asset', required=True)
    p.add_argument('--case', action='append', required=True)
    p.add_argument('--output', required=True)
    p.add_argument('--private-overlays')
    args = p.parse_args(); parts, tires = source(args.asset)
    rows = []
    for case in args.case:
        frame, receipt_path, image_path = case.split(',', 2); frame = int(frame)
        record = json.loads(Path(receipt_path).read_text())[0]
        assert record['frame_zero_based'] == frame
        assert record['builder_metadata']['vehicle_diagnostics']['source_sha256'] == ASSET_SHA
        assert record['builder_metadata']['reference_sha256'] == REF_SHA
        capture = frame == 141
        expected = record['sha256']
        main_camera = record['camera']
        if capture:
            aux = record['auxiliary']
            expected = aux['preview']['sha256']
            # Auxiliary capture has its own explicitly recorded camera; the
            # main camera films the phone display and is not interchangeable.
            record = dict(record, camera=aux['source_camera'])
        assert sha(image_path) == expected, 'Actual PNG/receipt binding failed'
        item = {'frame_zero_based': frame, 'timestamp_seconds': frame/24,
                'source': record['source'], 'receipt_sha256': sha(receipt_path),
                'png_sha256': sha(image_path), 'is_phone_auxiliary_capture': capture,
                'camera': record['camera'], 'vehicle_transform':
                record['builder_metadata']['vehicle_transform'], 'parts': {}}
        if capture:
            item['main_phone_framing_camera_not_used_for_projection'] = main_camera
            item['main_vs_capture_matrix_max_absolute_difference'] = float(np.max(np.abs(
                np.array(main_camera['matrix_world'])-record['camera']['matrix_world'])))
        overlays = []
        colors = {'front_fender_positive_x': '#ffdd00', 'front_fender_negative_x': '#00ffff',
                  'hood': '#ff72ff', 'roof': '#88ff88'}
        for name, part in parts.items():
            uv = camera_project(part['points'], record)
            item['parts'][name] = {'source_body_component_id': PART_IDS[name],
                'source_vertex_count': len(part['points']), 'source_face_count': part['faces'],
                'car_bounds_m': bbox(part['points']), 'projected_vertex_bounds_pixels': bbox(uv),
                'bounds_are_not_visibility_masks': True}
            for edge in part['boundary']:
                overlays.append((camera_project(edge, record), colors[name]))
        item['front_tires'] = {}
        for name, points in tires.items():
            wheel = record['builder_metadata']['vehicle_diagnostics']['wheels'][name]
            matrix = np.array(wheel['local_matrix'])
            evaluated = points @ matrix[:3, :3].T+matrix[:3, 3]
            uv = camera_project(evaluated, record)
            # Actual ring/cap plane in the already evaluated wheel frame.
            side = 1. if name == 'front_left' else -1.
            cap = np.array([side*.1025, 0, 0]) @ matrix[:3, :3].T+matrix[:3, 3]
            pose = record['builder_metadata']['vehicle_transform']; yaw = pose['yaw_radians']
            c, s = math.cos(yaw), math.sin(yaw)
            root_rotation = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
            cap_world = root_rotation @ cap+pose['location']
            cap_normal_world = root_rotation @ matrix[:3, 0]*side
            to_camera = np.asarray(record['camera']['matrix_world']).reshape(4, 4)[:3, 3]-cap_world
            face_cosine = float(abs(np.dot(cap_normal_world, to_camera/np.linalg.norm(to_camera))))
            item['front_tires'][name] = {'source_vertices': len(points),
                'wheel_local_matrix_from_actual_receipt': matrix.tolist(),
                'projected_vertex_bounds_pixels': bbox(uv),
                'cap_centre_pixels': camera_project([cap], record)[0].tolist(),
                'cap_offset_m': .1025, 'cap_offset_is_derived_rim_contract': True,
                'absolute_cap_plane_normal_dot_view': face_cosine,
                'dot_view_is_not_measured_source_ellipse_ratio': True}
            overlays += [(uv[::20], '#ffffff')]
        optics = camera_project(OPTICS, record)
        item['actual_source_optic_centres_pixels'] = optics.tolist()
        item['outer_halo_centre_horizontal_span_pixels'] = float(abs(optics[0, 0]-optics[1, 0]))
        both = np.concatenate([parts[k]['points'] for k in PART_IDS if 'fender' in k])
        box = bbox(camera_project(both, record)); item['front_fender_union_vertex_bounds'] = box
        item['front_fender_width_over_outer_halo_horizontal_span'] = (
            (box[2]-box[0])/item['outer_halo_centre_horizontal_span_pixels'])
        rows.append(item)
        if args.private_overlays:
            from PIL import Image, ImageDraw
            out = Path(args.private_overlays); out.mkdir(parents=True, exist_ok=True)
            image = Image.open(image_path).convert('RGB').resize((1080, 1920))
            draw = ImageDraw.Draw(image)
            for uv, color in overlays:
                if len(uv) == 2:
                    draw.line([tuple(v) for v in uv], fill=color, width=2)
                else:
                    for x, y in uv:
                        draw.ellipse((x-1, y-1, x+1, y+1), fill=color)
            for x, y in optics:
                draw.ellipse((x-5, y-5, x+5, y+5), outline='white', width=2)
            draw.text((15, 790), f'Actual native F{frame}: exact licensed geometry projection; no fit', fill='white')
            image.crop((0, 770, 1080, 1580)).save(out/f'PRIVATE_NATIVE_EXACT_FRONT_F{frame:06d}.png')
    fender_points = np.concatenate([parts[k]['points'] for k in PART_IDS if 'fender' in k])
    span = float(fender_points[:, 0].max()-fender_points[:, 0].min())
    report = {'schema': 'V01_R13_FRONT_WIDEBODY_READONLY_EXACT_SOURCE_PROJECTION',
        'status': 'DIAGNOSTIC_ONLY_NO_CANDIDATE_OR_ACCEPTANCE', 'locked_asset_sha256': ASSET_SHA,
        'reference_video_sha256': REF_SHA, 'author': 'Marcio Meireles / MMC Works',
        'license': 'CC-BY-4.0', 'front_fender_width_m': span,
        'outer_halo_centre_car_x_span_m': float(abs(OPTICS[0, 0]-OPTICS[1, 0])),
        'parallel_headon_width_ratio': span/abs(OPTICS[0, 0]-OPTICS[1, 0]),
        'parallel_ratio_limit': 'Diagnostic under a head-on, zero-roll parallel projection; not a universal perspective-camera bound.',
        'front_track_offset_inferred_m': None, 'camera_fitted': False,
        'source_geometry_changed': False, 'local_Blender_executed': False,
        'native_quality_pass': False, 'motion_pass': False, 'rows': rows}
    Path(args.output).write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({'frames': [r['frame_zero_based'] for r in rows],
        'front_fender_width_m': span, 'parallel_width_ratio': report['parallel_headon_width_ratio'],
        'current_projection_width_ratios': {r['frame_zero_based']:
        r['front_fender_width_over_outer_halo_horizontal_span'] for r in rows}}))


if __name__ == '__main__':
    main()
