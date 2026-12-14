"""Read-only, bounded native proof for a rigid change of S24 camera basis.

An off-screen pivot is a poorly conditioned perspective witness near the
camera plane. All object matrices and all evaluated-geometry bounds must
still preserve their world and camera coordinates within the existing 2um
limit. Potentially visible geometry additionally keeps the 0.025px limit,
using a conservative bound over its entire box, not just its pivot.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import math
from pathlib import Path
import struct

SCHEMA = 'S24_RIGID_NATIVE_GEOMETRY_CAMERA_REGISTRATION_R23'
METRIC_LIMIT = 2e-6
PIXEL_LIMIT = .025
WIDTH, HEIGHT = 1080., 1920.


def _sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def _matrix(value):
    if (not isinstance(value, (tuple, list)) or len(value) != 4
            or any(not isinstance(row, (tuple, list)) or len(row) != 4 for row in value)):
        raise ValueError('Rigid registration requires a finite affine 4x4 matrix')
    rows = [[float(v) for v in row] for row in value]
    if any(not math.isfinite(v) for row in rows for v in row) or rows[3] != [0., 0., 0., 1.]:
        raise ValueError('Rigid registration requires a finite affine 4x4 matrix')
    return rows


def _mul(a, b):
    return [[sum(a[i][k]*b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def _point(matrix, xyz):
    return [sum(matrix[i][j]*xyz[j] for j in range(3))+matrix[i][3] for i in range(3)]


def _inverse(matrix):
    # Double precision proof arithmetic over the recorded native float values.
    rows = [list(row)+[float(i == j) for j in range(4)] for i, row in enumerate(matrix)]
    for column in range(4):
        pivot = max(range(column, 4), key=lambda i: abs(rows[i][column]))
        if abs(rows[pivot][column]) < 1e-12:
            raise ValueError('Singular camera matrix cannot prove native registration')
        rows[column], rows[pivot] = rows[pivot], rows[column]
        scale = rows[column][column]
        rows[column] = [v/scale for v in rows[column]]
        for i in range(4):
            if i != column:
                factor = rows[i][column]
                rows[i] = [x-factor*y for x, y in zip(rows[i], rows[column])]
    return [row[4:] for row in rows]


def _error(a, b):
    return max(abs(x-y) for ra, rb in zip(a, b) for x, y in zip(ra, rb))


def _frustum(value):
    keys = ('left', 'right', 'bottom', 'top', 'near', 'far')
    if set(value) != set(keys) or any(not math.isfinite(float(value[k])) for k in keys):
        raise ValueError('Native perspective frustum is missing or nonfinite')
    f = {k: float(value[k]) for k in keys}
    if not (f['left'] < 0 < f['right'] and f['bottom'] < 0 < f['top']
            and 0 < f['near'] < f['far']):
        raise ValueError('Unsupported native perspective frustum')
    return f


def _planes(p, f):
    x, y, z = p; depth = -z
    return [depth-f['near'], f['far']-depth,
            x-f['left']*depth, f['right']*depth-x,
            y-f['bottom']*depth, f['top']*depth-y]


def _pixel(p, f):
    depth = -p[2]
    if depth <= 0:
        return None
    return [WIDTH*(p[0]/depth-f['left'])/(f['right']-f['left']),
            HEIGHT*(f['top']-p[1]/depth)/(f['top']-f['bottom'])]


def _geometry_box(bounds):
    if (not isinstance(bounds, list) or len(bounds) != 2
            or any(not isinstance(p, list) or len(p) != 3 for p in bounds)
            or any(not math.isfinite(float(v)) for p in bounds for v in p)
            or any(a > b for a, b in zip(*bounds))):
        raise ValueError('Evaluated geometry needs its complete finite local bounds')
    return [list(p) for p in itertools.product(*zip(*bounds))]


def measure(before, after, camera_before, camera_after, rigid, frustum):
    """Pure proof; recorded native geometry and camera matrices are inputs.

Every point of an unchanged mesh lies in its evaluated local bounding box.
Both world and camera-coordinate differences are affine in that local point,
so their componentwise extrema occur at the eight box corners. For a visible
point, x/depth and y/depth are bounded by the actual camera frustum. These
bounds give the conservative pixel limit below, including faces that cross
the image while all their original vertices are outside it.
"""
    c0, c1, d = map(_matrix, (camera_before, camera_after, rigid))
    frustum = _frustum(frustum)
    inv0, inv1 = _inverse(c0), _inverse(c1)
    report = {'schema': SCHEMA, 'matrix_and_coordinate_limit_m': METRIC_LIMIT,
              'pixel_limit_px1080': PIXEL_LIMIT,
              'native_camera_rigid_matrix_error': _error(c1, _mul(d, c0)),
              'objects': {}, 'failures': []}
    rotation = [row[:3] for row in d[:3]]
    gram_error = max(abs(sum(rotation[k][i]*rotation[k][j] for k in range(3))-float(i == j))
                     for i in range(3) for j in range(3))
    determinant = (rotation[0][0]*(rotation[1][1]*rotation[2][2]-rotation[1][2]*rotation[2][1])
                   -rotation[0][1]*(rotation[1][0]*rotation[2][2]-rotation[1][2]*rotation[2][0])
                   +rotation[0][2]*(rotation[1][0]*rotation[2][1]-rotation[1][1]*rotation[2][0]))
    if gram_error > 1e-12 or abs(determinant-1.) > 1e-12:
        report['failures'].append('basis_is_not_scale_one_proper_rigid_transform')
    if report['native_camera_rigid_matrix_error'] > METRIC_LIMIT:
        report['failures'].append('actual_camera_did_not_follow_same_rigid_basis')
    if not before or set(before) != set(after):
        report['failures'].append('native_family_roster_changed_or_empty')
    for name in sorted(set(before) & set(after)):
        old, new = before[name], after[name]
        immutable = ('type', 'parent', 'hide_render', 'local_evaluated_geometry_sha256',
                     'evaluated_vertex_count', 'local_bounds')
        changed = [key for key in immutable if old.get(key) != new.get(key)]
        if changed:
            report['failures'].append({'object': name, 'immutable_fields_changed': changed})
        w0, w1 = _matrix(old['world']), _matrix(new['world'])
        q0, q1 = _mul(inv0, w0), _mul(inv1, w1)
        corners = _geometry_box(old['local_bounds'])
        source = [_point(q0, p) for p in corners]
        mapped = [_point(q1, p) for p in corners]
        camera_errors = [max(abs(a[i]-b[i]) for a, b in zip(source, mapped)) for i in range(3)]
        desired = _mul(d, w0)
        world_errors = [max(abs(_point(desired, p)[i]-_point(w1, p)[i]) for p in corners) for i in range(3)]
        both_boxes = source+mapped
        excluded_planes = [i for i in range(6) if all(_planes(p, frustum)[i] < 0 for p in both_boxes)]
        minimum_depth = max(frustum['near'], min(-p[2] for p in both_boxes))
        # The same separating plane must exclude both before and after boxes.
        # This also protects a sliver newly inside the image after roundoff.
        # Otherwise use a conservative bound even when no vertex is on screen.
        pixel_bound = None
        if not excluded_planes:
            denominator = minimum_depth-camera_errors[2]
            if denominator <= 0:
                report['failures'].append({'object': name, 'unbounded_visible_projection': True})
            else:
                horizontal = WIDTH/(frustum['right']-frustum['left'])*(
                    camera_errors[0]+max(abs(frustum['left']), abs(frustum['right']))*camera_errors[2])/denominator
                vertical = HEIGHT/(frustum['top']-frustum['bottom'])*(
                    camera_errors[1]+max(abs(frustum['bottom']), abs(frustum['top']))*camera_errors[2])/denominator
                pixel_bound = math.hypot(horizontal, vertical)
                if pixel_bound > PIXEL_LIMIT:
                    report['failures'].append({'object': name, 'visible_geometry_pixel_bound': pixel_bound})
        origin0, origin1 = _point(q0, [0., 0., 0.]), _point(q1, [0., 0., 0.])
        pixel0, pixel1 = _pixel(origin0, frustum), _pixel(origin1, frustum)
        row = {'world_matrix_error': _error(w1, desired),
               'complete_geometry_world_coordinate_error_m': world_errors,
               'complete_geometry_camera_coordinate_error_m': camera_errors,
               'evaluated_vertex_count': old['evaluated_vertex_count'],
               'whole_box_separating_frustum_planes': excluded_planes,
               'potentially_visible_geometry_pixel_error_upper_bound_px1080': pixel_bound,
               'old_origin_camera_xyz_m': origin0, 'new_origin_camera_xyz_m': origin1,
               'old_origin_pixel_px1080': pixel0, 'new_origin_pixel_px1080': pixel1,
               'origin_inside_before_frustum': all(v >= 0 for v in _planes(origin0, frustum)),
               'origin_inside_after_frustum': all(v >= 0 for v in _planes(origin1, frustum)),
               'origin_inside_unclipped_frustum': any(all(v >= 0 for v in _planes(p, frustum)) for p in (origin0, origin1)),
               'origin_pixel_error_px1080': math.dist(pixel0, pixel1) if pixel0 and pixel1 else None}
        if max(row['world_matrix_error'], *world_errors, *camera_errors) > METRIC_LIMIT:
            report['failures'].append({'object': name, 'metric_registration_exceeds_2um': True})
        if row['origin_inside_unclipped_frustum'] and (
                row['origin_pixel_error_px1080'] is None or row['origin_pixel_error_px1080'] > PIXEL_LIMIT):
            report['failures'].append({'object': name, 'visible_origin_registration_failed': True})
        report['objects'][name] = row
    report['pass'] = not report['failures']
    return report


def capture(scene, piece, anchor=None):
    """Snapshot the original evaluated geometry; never change a native object."""
    import bpy
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    objects = [piece, *piece.children_recursive] + ([anchor] if anchor is not None else [])
    result = {}
    for obj in sorted(objects, key=lambda o: o.name):
        if obj.type not in ('EMPTY', 'MESH', 'FONT') or obj.constraints or obj.parent_type != 'OBJECT' or obj.parent_bone:
            raise RuntimeError('Unsupported native debris family transform: '+obj.name)
        positions = [(0., 0., 0.)]; digest = None; count = 0
        if obj.type in ('MESH', 'FONT'):
            evaluated = obj.evaluated_get(deps); mesh = evaluated.to_mesh()
            try:
                positions = [tuple(float(v) for v in vertex.co) for vertex in mesh.vertices]
                if not positions:
                    raise RuntimeError('Native debris evaluated geometry is empty: '+obj.name)
                h = hashlib.sha256()
                for point in positions: h.update(struct.pack('<3d', *point))
                for polygon in mesh.polygons:
                    indices = tuple(polygon.vertices)
                    h.update(struct.pack('<I', len(indices)))
                    h.update(struct.pack('<'+'I'*len(indices), *indices))
                digest, count = h.hexdigest(), len(positions)
            finally:
                evaluated.to_mesh_clear()
        bounds = [[min(p[i] for p in positions) for i in range(3)],
                  [max(p[i] for p in positions) for i in range(3)]]
        result[obj.name] = {'type': obj.type, 'parent': obj.parent.name if obj.parent else None,
                            'hide_render': bool(obj.hide_render),
                            'world': [list(row) for row in obj.matrix_world],
                            'local_evaluated_geometry_sha256': digest,
                            'evaluated_vertex_count': count, 'local_bounds': bounds}
    return result


def native_record(scene, key, frame, before, after, legacy_origin_error):
    from .s24_camera_basis_r18 import rigid_matrix
    from .s24_single_camera_r18 import DECLARATION as CAMERA_KEY
    camera = scene.camera
    if camera.data.type != 'PERSP':
        raise RuntimeError('Rigid source registration requires its actual perspective camera')
    inherited = json.loads(scene[CAMERA_KEY])
    corners = [tuple(float(v) for v in p) for p in camera.data.view_frame(scene=scene)]
    if any(p[2] >= 0 for p in corners):
        raise RuntimeError('Native camera view-frame does not point down negative Z')
    frustum = {'left': min(p[0]/-p[2] for p in corners),
               'right': max(p[0]/-p[2] for p in corners),
               'bottom': min(p[1]/-p[2] for p in corners),
               'top': max(p[1]/-p[2] for p in corners),
               'near': float(camera.data.clip_start), 'far': float(camera.data.clip_end)}
    inputs = {'before': before, 'after': after,
              'camera_before': inherited['camera_before']['matrix_world'],
              'camera_after': [list(row) for row in camera.matrix_world],
              'rigid': [list(row) for row in rigid_matrix()], 'frustum': frustum}
    measurement = measure(**inputs)
    root = measurement['objects'].get('V01_CRASH_'+key, {})
    if root.get('origin_inside_unclipped_frustum') and (
            legacy_origin_error is None or not math.isfinite(legacy_origin_error) or legacy_origin_error > PIXEL_LIMIT):
        measurement['failures'].append('visible_origin_exceeded_original_analytical_source_pixel_limit')
        measurement['pass'] = False
    record = {'schema': SCHEMA, 'frame': frame, 'piece': key,
              'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'native_inputs': inputs, 'measurement': measurement,
              'legacy_analytical_origin_error_px1080': legacy_origin_error,
              'legacy_origin_pixel_limit_px1080': PIXEL_LIMIT,
              'legacy_origin_pixel_limit_applies': root.get('origin_inside_unclipped_frustum'),
              'geometry_pose_camera_visibility_changed_by_guard': False,
              'source_visual_pass': False, 'motion_pass': False}
    record['state_sha256'] = _sha(record)
    if not measurement['pass']:
        print('R23_RIGID_REGISTRATION_FAILURE '+json.dumps(record, sort_keys=True, allow_nan=False), flush=True)
        raise RuntimeError('Rigid native geometry/camera registration failed: '+key)
    return record


def verify_record(record):
    row = dict(record); digest = row.pop('state_sha256', None)
    if (digest != _sha(row) or row.get('schema') != SCHEMA
            or row.get('module_sha256') != hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
            or row.get('geometry_pose_camera_visibility_changed_by_guard') is not False):
        raise RuntimeError('Saved rigid-registration proof or source changed')
    measurement = measure(**row['native_inputs'])
    if not measurement['pass'] or measurement != row['measurement']:
        raise RuntimeError('Saved native registration no longer proves its complete evaluated geometry')
    root = measurement['objects']['V01_CRASH_'+row['piece']]
    raw = row['legacy_analytical_origin_error_px1080']
    if root['origin_inside_unclipped_frustum'] and (raw is None or not math.isfinite(raw) or raw > PIXEL_LIMIT):
        raise RuntimeError('Saved visible source pivot failed its unchanged pixel limit')
    return digest
