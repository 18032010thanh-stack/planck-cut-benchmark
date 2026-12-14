"""Static, source-bound clean E46 intake / apron / splitter candidate.

This is a native model correction, not a per-camera warp. Original source
mesh data and source-face IDs remain intact. Only the evaluated lower mouth
annulus and central grille are removed; their replacements have explicit
topology, a source tangent collar, a real tunnel, grille and attached apron.
The evaluated remainder receives its original custom normals through an
exact-topology reference and is checked corner by corner before rendering.

The source model is BMW M3 E46 by Marcio Meireles / MMC Works, CC-BY-4.0.
This derivative does not use reference pixels or image generation. Native
multi-angle GitHub canaries and connected motion must still be reviewed.
"""
from __future__ import annotations

import hashlib
import json
import math
import struct
from pathlib import Path

import numpy as np


SCHEMA = 'V01_R12_STATIC_FRONT_INTAKE_GEOMETRY_V1'
SOURCE_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
DATA_PATH = Path(__file__).with_name('data') / 'clean_front_intake_r12.json'
STATUS = 'CANDIDATE_PENDING_NATIVE_F52_F69_F181_F258_F290_AND_MOTION'
SOURCE_COORDINATE_TOLERANCE_M = 0.000025
NORMAL_ENCODING_TOLERANCE = 0.001
PROTECTED_SOURCE_TRIANGLES = (5479,)


def load_design():
    data = json.loads(DATA_PATH.read_text())
    if data['source_asset_sha256'] != SOURCE_SHA256:
        raise RuntimeError('Front intake design belongs to a different source model')
    if (len(data['removed_source_face_ids']) != 182 or
            len(data['front_vertices']) != 580 or
            len(data['front_triangles']) != 966 or
            len(data['front_outer_indices']) != 27):
        raise RuntimeError('Front intake source-bound topology was changed without re-audit')
    return data


def _unit(vector):
    vector = np.asarray(vector, dtype=float)
    length = np.linalg.norm(vector)
    if length < 1.e-12:
        raise RuntimeError('Degenerate authored front component direction')
    return vector / length


def _triangulate_quad(a, b, c, d):
    return [(a, b, c), (a, c, d)]


def _front_y(shape, x, z):
    u = min(1., max(0., (z-shape['floor_z']) /
                        (shape['upper_z']-shape['floor_z'])))
    return (shape['front_y_floor_center'] * (1-u) +
            shape['front_y_upper_center'] * u + shape['front_bulge_x_squared']*x*x)


def _inward_normals(polygon):
    result = []
    for i, point in enumerate(polygon):
        previous = _unit(point-polygon[i-1])
        following = _unit(polygon[(i+1) % len(polygon)]-point)
        result.append(_unit(np.array([-previous[1]-following[1],
                                     previous[0]+following[0]])))
    return np.asarray(result)


def _clip_line_convex(point, direction, polygon, margin=0.):
    """Clip an infinite 2-D line against a counterclockwise convex opening."""
    low, high = -10., 10.
    for a, b in zip(polygon, np.roll(polygon, -1, axis=0)):
        edge = b-a
        normal = _unit(np.array([-edge[1], edge[0]]))
        base = float(normal @ (point-a))-margin
        slope = float(normal @ direction)
        if abs(slope) < 1.e-12:
            if base < 0:
                return None
            continue
        limit = -base/slope
        if slope > 0:
            low = max(low, limit)
        else:
            high = min(high, limit)
        if low >= high:
            return None
    return point+low*direction, point+high*direction


def _pchip(x, y, query):
    """Shape-preserving source-profile interpolation; NumPy only at runtime."""
    x, y, query = np.asarray(x), np.asarray(y), np.asarray(query)
    h, slope = np.diff(x), np.diff(y)/np.diff(x)
    derivative = np.zeros(len(x))
    for i in range(1, len(x)-1):
        if slope[i-1]*slope[i] > 0:
            w1, w2 = 2*h[i]+h[i-1], h[i]+2*h[i-1]
            derivative[i] = (w1+w2)/(w1/slope[i-1]+w2/slope[i])
    for at, h0, h1, d0, d1 in ((0, h[0], h[1], slope[0], slope[1]),
                                (-1, h[-1], h[-2], slope[-1], slope[-2])):
        value = ((2*h0+h1)*d0-h0*d1)/(h0+h1)
        if value*d0 <= 0:
            value = 0.
        elif d0*d1 < 0 and abs(value) > abs(3*d0):
            value = 3*d0
        derivative[at] = value
    segment = np.clip(np.searchsorted(x, query)-1, 0, len(x)-2)
    interval = h[segment]
    t = (query-x[segment])/interval
    return ((2*t**3-3*t**2+1)*y[segment] +
            (t**3-2*t**2+t)*interval*derivative[segment] +
            (-2*t**3+3*t**2)*y[segment+1] +
            (t**3-t**2)*interval*derivative[segment+1])


def _cylinder_between(a, b, radius, segments=16):
    a, b = np.asarray(a, float), np.asarray(b, float)
    axis = _unit(b-a)
    seed = (0., 0., 1.) if abs(axis[2]) < .9 else (0., 1., 0.)
    right, up = _unit(np.cross(axis, seed)), None
    up = np.cross(axis, right)
    vertices = [center+radius*(math.cos(k*math.tau/segments)*right +
                               math.sin(k*math.tau/segments)*up)
                for center in (a, b) for k in range(segments)]
    faces = []
    for i in range(1, segments-1):
        faces.extend([(0, i+1, i), (segments, segments+i, segments+i+1)])
    for i in range(segments):
        j = (i+1) % segments
        faces.extend(_triangulate_quad(i, j, segments+j, segments+i))
    return np.asarray(vertices), np.asarray(faces, int)


def _point_on_front(x, z, vertices, triangles):
    matches = []
    target = np.array([x, z], float)
    for index, face in enumerate(triangles):
        points = vertices[face]
        a, b, c = points[:, [0, 2]]
        matrix = np.column_stack([b-a, c-a])
        determinant = np.linalg.det(matrix)
        if abs(determinant) < 1.e-12:
            continue
        u, v = np.linalg.solve(matrix, target-a)
        if min(1-u-v, u, v) >= -1.e-7:
            point = points[0]*(1-u-v)+points[1]*u+points[2]*v
            normal = _unit(np.cross(points[1]-points[0], points[2]-points[0]))
            matches.append((float(point[1]), index, point, normal, [1-u-v, u, v]))
    if not matches:
        raise RuntimeError('Splitter stay missed the actual new native bumper surface')
    return min(matches, key=lambda row: row[0])[1:]


def geometry_components(data):
    """Return deterministic native meshes and car-local contact evidence.

    This function uses no Blender API and can be independently checked without
    rendering. All coordinates are metres in the unchanged E46 root space.
    """
    parts = {}
    front = np.asarray(data['front_vertices'], float)
    front_faces = np.asarray(data['front_triangles'], int)
    hole_ids = data['front_hole_indices']
    hole = front[hole_ids]
    polygon = hole[:, [0, 2]]
    inward = _inward_normals(polygon)
    vertices, faces = list(front), [tuple(row) for row in front_faces]
    previous = list(hole_ids)
    radius = .0035
    for angle in (math.pi/6, math.pi/3, math.pi/2):
        offset, depth = radius*math.sin(angle), radius*(1-math.cos(angle))
        ring = hole.copy()
        ring[:, [0, 2]] += inward*offset
        ring[:, 1] += depth
        current = list(range(len(vertices), len(vertices)+len(ring)))
        vertices.extend(ring)
        for i in range(len(ring)):
            j = (i+1) % len(ring)
            faces.extend(_triangulate_quad(previous[i], previous[j], current[j], current[i]))
        previous = current
    back = hole.copy()
    back[:, [0, 2]] += inward*.010
    back[:, 1] += .110
    current = list(range(len(vertices), len(vertices)+len(back)))
    vertices.extend(back)
    for i in range(len(back)):
        j = (i+1) % len(back)
        faces.extend(_triangulate_quad(previous[i], previous[j], current[j], current[i]))
    parts['painted_intake_and_tunnel'] = (np.asarray(vertices), np.asarray(faces, int), 'paint')

    # Fine real diamond mesh sits 9 mm behind the 110 mm deep tunnel.
    back_polygon = back[:, [0, 2]]
    gv, gf = [], []
    wire_width, wire_depth, pitch = .00115, .0012, .011
    for sign in (-1, 1):
        direction = _unit(np.array([1., float(sign)]))
        perpendicular = np.array([-direction[1], direction[0]])
        projected = back_polygon @ perpendicular
        for offset in np.arange(math.floor(projected.min()/pitch)*pitch,
                                projected.max()+pitch, pitch):
            clipped = _clip_line_convex(perpendicular*offset, direction,
                                       back_polygon, margin=.0015)
            if clipped is None:
                continue
            a, b = clipped
            corners = [a-perpendicular*wire_width/2, b-perpendicular*wire_width/2,
                       b+perpendicular*wire_width/2, a+perpendicular*wire_width/2]
            start = len(gv)
            for depth in (0., wire_depth):
                gv.extend((x, _front_y(data['shape'], x, z)+.119+depth, z)
                          for x, z in corners)
            for quad in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1),
                         (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
                gf.extend(_triangulate_quad(*(start+i for i in quad)))
    parts['diamond_grille'] = (np.asarray(gv), np.asarray(gf, int), 'grille')
    radiator = [(x, _front_y(data['shape'], x, z)+.155, z) for x, z in back_polygon]
    radiator.append(np.asarray(radiator).mean(0))
    center = len(radiator)-1
    parts['recessed_radiator'] = (np.asarray(radiator), np.asarray(
        [(center, i, (i+1) % center) for i in range(center)], int), 'radiator')

    # The apron joins the exact original lower boundary. No top seam is
    # inferred from the old coarse splitter's offset sampling.
    seam = np.array([row['position'] for row in data['apron_source_boundary']])
    apron_bottom = seam.copy()
    for i, point in enumerate(seam):
        tangent = seam[min(i+1, len(seam)-1)]-seam[max(0, i-1)]
        outward = _unit(np.array([tangent[1], -tangent[0], 0.]))
        apron_bottom[i] = point+outward*.032
        apron_bottom[i, 2] = .143
    av, af, n = np.vstack([seam, apron_bottom]), [], len(seam)
    for i in range(n-1):
        af.extend(_triangulate_quad(i, n+i, n+i+1, i+1))
    parts['attached_lower_apron'] = (av, np.asarray(af, int), 'paint')

    # A 12 mm thick plate with a 2 mm native edge chamfer. Its visible deck is
    # measured from the actual apron, not a hidden, rearward source edge.
    profile = np.array([row['position'] for row in data['splitter_source_profile']])
    xs = np.linspace(profile[0, 0], profile[-1, 0], 101)
    ys = _pchip(profile[:, 0], profile[:, 1], xs)
    centerline = np.column_stack([xs, ys, np.full(len(xs), .143)])
    tangent = np.column_stack([np.ones(len(xs)), np.gradient(ys, xs), np.zeros(len(xs))])
    outward = np.column_stack([tangent[:, 1], -tangent[:, 0], np.zeros(len(xs))])
    outward /= np.linalg.norm(outward, axis=1)[:, None]
    overhang = .145-.065*(np.abs(xs)/max(abs(xs)))**1.5
    inner, outer = centerline-outward*.035, centerline+outward*overhang[:, None]
    rings = []
    for points, z in ((inner, .143), (outer-outward*.002, .143),
                      (outer, .141), (outer, .133),
                      (outer-outward*.002, .131), (inner, .131)):
        row = points.copy(); row[:, 2] = z; rings.append(row)
    sv, sf, n = np.concatenate(rings), [], len(xs)
    for row in range(6):
        following = (row+1) % 6
        for i in range(n-1):
            sf.extend(_triangulate_quad(row*n+i, following*n+i,
                                       following*n+i+1, row*n+i+1))
    for i in range(1, 5):
        sf.extend([(0, (i+1)*n, i*n),
                   (n-1, i*n+n-1, (i+1)*n+n-1)])
    parts['grounded_front_splitter'] = (sv, np.asarray(sf, int), 'carbon')

    contacts = []
    for side in (-1, 1):
        x = side*.33658
        face, upper, normal, barycentric = _point_on_front(x, .40718, front, front_faces)
        # The lower anchor lies inside the top deck, not on the edge chamfer.
        lower = np.array([x, np.interp(x, outer[:, 0], outer[:, 1])+.014, .143])
        upper_end = upper+normal*.002
        lower_end = lower+np.array([0., 0., .002])
        rv, rf = _cylinder_between(upper_end, lower_end, .003)
        parts[f'splitter_stay_{side}'] = (rv, rf, 'steel')
        wv, wf = _cylinder_between(upper, upper_end, .009, 24)
        parts[f'upper_stay_mount_{side}'] = (wv, wf, 'steel')
        wv, wf = _cylinder_between(lower, lower_end, .009, 24)
        parts[f'lower_stay_mount_{side}'] = (wv, wf, 'steel')
        contacts.append({'physical_side': 'left' if side > 0 else 'right',
                         'upper_front_patch_triangle': int(face),
                         'upper_barycentric': [float(v) for v in barycentric],
                         'upper_surface_point_car_m': upper.tolist(),
                         'upper_surface_normal_car': normal.tolist(),
                         'lower_splitter_surface_point_car_m': lower.tolist(),
                         'rod_endpoints_car_m': [upper_end.tolist(), lower_end.tolist()],
                         'mount_thickness_m': .002, 'rod_radius_m': .003})
    proof = {'source_face_replacement_count': 182,
             'source_outer_seam_vertices': len(data['front_outer_indices']),
             'mouth_shape_m': data['shape'], 'bevel_radius_m': radius,
             'tunnel_depth_m': .110, 'grille_wire_width_m': wire_width,
             'grille_wire_depth_m': wire_depth, 'grille_pitch_m': pitch,
             'splitter_thickness_m': .012, 'splitter_ground_clearance_car_m': .131,
             'splitter_profile_outward_offset_range_m': [float(min(overhang)), float(max(overhang))],
             'splitter_plate_bounds_car_m': [sv.min(0).tolist(), sv.max(0).tolist()],
             'apron_source_boundary_vertices': len(seam),
             'apron_source_boundary_car_m': seam.tolist(),
             'apron_splitter_contact_car_m': apron_bottom.tolist(),
             'stays_and_mounts': contacts,
             'geometry_frame_or_camera_dependent': False,
             'component_counts': {name: {'vertices': len(v), 'triangles': len(f)}
                                  for name, (v, f, _) in parts.items()}}
    return parts, proof


def _mesh_snapshot(mesh):
    mesh.update()
    return {'vertices': [tuple(v.co) for v in mesh.vertices],
            'edges': [tuple(edge.vertices) for edge in mesh.edges],
            'sharp_edges': [bool(edge.use_edge_sharp) for edge in mesh.edges],
            'polygons': [tuple(poly.vertices) for poly in mesh.polygons],
            'loops': [list(poly.loop_indices) for poly in mesh.polygons],
            'smooth': [bool(poly.use_smooth) for poly in mesh.polygons],
            'materials': [int(poly.material_index) for poly in mesh.polygons],
            'normals': np.array([normal.vector[:] for normal in mesh.corner_normals], float),
            'uv': {layer.name: np.array([value.uv[:] for value in layer.data], float)
                   for layer in mesh.uv_layers}}


def _evaluated_face_replacement(obj, selected, label, vehicle):
    """Delete only evaluated faces and prove surviving topology/normals.

    Blender 4.3 stores custom loop normals outside ordinary named attributes.
    Their preservation by Delete Geometry is therefore not assumed. A hidden
    exact-survivor-topology carrier transfers the captured native directions;
    a real evaluated-mesh audit checks every surviving face, UV and corner.
    """
    import bpy
    from .body_normal_refinement import _mesh_fingerprints

    if obj.modifiers:
        raise RuntimeError('Front intake source acquired an unaudited earlier modifier: '+obj.name)
    mesh = obj.data
    selected = set(selected)
    if not selected or min(selected) < 0 or max(selected) >= len(mesh.polygons):
        raise RuntimeError('Invalid evaluated front source-face scope')
    before = _mesh_fingerprints(mesh)
    snapshot = _mesh_snapshot(mesh)
    survivor_ids = [i for i in range(len(mesh.polygons)) if i not in selected]
    survivor_loops = [li for fi in survivor_ids for li in snapshot['loops'][fi]]
    mask_name, face_name = 'r12_'+label+'_remove', 'r12_'+label+'_source_face'
    if mesh.attributes.get(mask_name) or mesh.attributes.get(face_name):
        raise RuntimeError('Front replacement face attributes already exist')
    mask = mesh.attributes.new(mask_name, 'BOOLEAN', 'FACE')
    mask.data.foreach_set('value', [i in selected for i in range(len(mesh.polygons))])
    source_ids = mesh.attributes.new(face_name, 'INT', 'FACE')
    source_ids.data.foreach_set('value', list(range(len(mesh.polygons))))

    carrier_mesh = bpy.data.meshes.new('R12 '+label+' surviving custom-normal reference')
    carrier_mesh.from_pydata(snapshot['vertices'], snapshot['edges'],
                             [snapshot['polygons'][i] for i in survivor_ids])
    carrier_mesh.update()
    if ([tuple(edge.vertices) for edge in carrier_mesh.edges] != snapshot['edges'] or
            [tuple(poly.vertices) for poly in carrier_mesh.polygons] !=
            [snapshot['polygons'][i] for i in survivor_ids]):
        raise RuntimeError('Normal-reference topology differs from the deterministic surviving topology')
    for edge, sharp in zip(carrier_mesh.edges, snapshot['sharp_edges']):
        edge.use_edge_sharp = sharp
    for poly, fi in zip(carrier_mesh.polygons, survivor_ids):
        poly.use_smooth = snapshot['smooth'][fi]
    carrier_mesh.normals_split_custom_set(snapshot['normals'][survivor_loops].tolist())
    carrier_mesh.update()
    carrier = bpy.data.objects.new('V01_R12_'+label.upper()+'_NORMAL_REFERENCE_ONLY', carrier_mesh)
    bpy.context.scene.collection.objects.link(carrier)
    carrier.parent = obj.parent
    carrier.matrix_parent_inverse = obj.matrix_parent_inverse.copy()
    carrier.matrix_basis = obj.matrix_basis.copy()
    carrier.hide_render = True
    carrier.hide_set(True)
    carrier['sourcePart'] = 'R12_normal_reference_only/'+label
    carrier['normal_reference_only'] = True
    carrier['derivation'] = 'Invisible exact-survivor-topology custom-normal transfer reference; not a visible cloned car'
    carrier['asset_license'] = 'CC-BY-4.0'
    vehicle['objects'].append(carrier)

    group = bpy.data.node_groups.new('R12 '+label+' evaluated face removal', 'GeometryNodeTree')
    group.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    group.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    input_node = group.nodes.new('NodeGroupInput')
    output_node = group.nodes.new('NodeGroupOutput')
    attribute = group.nodes.new('GeometryNodeInputNamedAttribute')
    attribute.data_type = 'BOOLEAN'; attribute.inputs['Name'].default_value = mask_name
    delete = group.nodes.new('GeometryNodeDeleteGeometry')
    delete.domain = 'FACE'; delete.mode = 'ONLY_FACE'
    group.links.new(input_node.outputs['Geometry'], delete.inputs['Geometry'])
    group.links.new(attribute.outputs['Attribute'], delete.inputs['Selection'])
    group.links.new(delete.outputs['Geometry'], output_node.inputs['Geometry'])
    modifier = obj.modifiers.new('R12 '+label+' evaluated face-only replacement', 'NODES')
    modifier.node_group = group
    transfer = obj.modifiers.new('R12 '+label+' preserve every surviving custom normal', 'DATA_TRANSFER')
    transfer.object = carrier
    transfer.use_object_transform = True
    transfer.use_loop_data = True
    transfer.data_types_loops = {'CUSTOM_NORMAL'}
    transfer.loop_mapping = 'TOPOLOGY'
    transfer.mix_mode = 'REPLACE'; transfer.mix_factor = 1.

    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    result = evaluated.to_mesh(preserve_all_data_layers=True, depsgraph=depsgraph)
    try:
        if (len(result.vertices) != len(snapshot['vertices']) or
                len(result.edges) != len(snapshot['edges']) or
                len(result.polygons) != len(survivor_ids) or
                len(result.loops) != len(survivor_loops)):
            raise RuntimeError('Evaluated front deletion changed vertices, edges or unrelated topology')
        actual_ids = result.attributes.get(face_name)
        if actual_ids is None or [int(value.value) for value in actual_ids.data] != survivor_ids:
            raise RuntimeError('Evaluated front source-face identity or ordering was lost')
        position_error = float(np.max(np.linalg.norm(
            np.array([v.co[:] for v in result.vertices])-snapshot['vertices'], axis=1)))
        if position_error > 1.e-7:
            raise RuntimeError('Evaluated front replacement moved a source vertex')
        if [tuple(edge.vertices) for edge in result.edges] != snapshot['edges']:
            raise RuntimeError('Evaluated front replacement reordered source edges')
        for poly, fi in zip(result.polygons, survivor_ids):
            if (tuple(poly.vertices) != snapshot['polygons'][fi] or
                    poly.material_index != snapshot['materials'][fi] or
                    bool(poly.use_smooth) != snapshot['smooth'][fi]):
                raise RuntimeError('Evaluated front replacement changed a surviving source face')
        if set(layer.name for layer in result.uv_layers) != set(snapshot['uv']):
            raise RuntimeError('Evaluated front replacement lost a source UV layer')
        uv_error = 0.
        for layer in result.uv_layers:
            actual = np.array([value.uv[:] for value in layer.data])
            uv_error = max(uv_error, float(np.max(np.abs(actual-snapshot['uv'][layer.name][survivor_loops]))))
        if uv_error > 1.e-7:
            raise RuntimeError('Evaluated front replacement changed a surviving UV corner')
        normal_after = np.array([normal.vector[:] for normal in result.corner_normals], float)
        normal_error = float(np.max(np.linalg.norm(
            normal_after-snapshot['normals'][survivor_loops], axis=1)))
        if normal_error > NORMAL_ENCODING_TOLERANCE:
            raise RuntimeError('Evaluated front replacement changed an unrelated native normal: '+str(normal_error))
        protected = {str(fi): {'vertices': list(snapshot['polygons'][fi]),
                              'positions_object_m': [snapshot['vertices'][vi]
                                                     for vi in snapshot['polygons'][fi]],
                              'survives_exactly': fi in survivor_ids}
                     for fi in PROTECTED_SOURCE_TRIANGLES if label == 'body'}
        if any(not row['survives_exactly'] for row in protected.values()):
            raise RuntimeError('A protected source contact triangle was removed')
        native_counts = [len(result.vertices), len(result.polygons), len(result.loops)]
    finally:
        evaluated.to_mesh_clear()
    if before != _mesh_fingerprints(mesh):
        raise RuntimeError('Front replacement changed original source mesh data')
    original_normal_error = float(np.max(np.abs(
        np.array([normal.vector[:] for normal in mesh.corner_normals])-snapshot['normals'])))
    if original_normal_error != 0.:
        raise RuntimeError('Front replacement changed original source custom normals')
    return {'object': obj.name, 'original_counts': [len(mesh.vertices), len(mesh.polygons), len(mesh.loops)],
            'evaluated_counts': native_counts, 'removed_original_face_ids': sorted(selected),
            'surviving_source_faces': len(survivor_ids),
            'original_data_fingerprints_preserved': before,
            'original_mesh_data_and_custom_normals_unchanged': True,
            'evaluated_position_max_error_m': position_error,
            'evaluated_uv_max_error': uv_error,
            'evaluated_unselected_corner_normal_max_vector_error': normal_error,
            'normal_limit': NORMAL_ENCODING_TOLERANCE,
            'normal_transfer_mapping': 'Exact surviving topology, not nearest face',
            'normal_carrier': carrier.name, 'normal_carrier_render_hidden': True,
            'protected_source_contacts': protected}, snapshot


def _source_guards(body, vehicle, data):
    root = vehicle['root']
    to_car = root.matrix_world.inverted() @ body.matrix_world
    points = np.array([tuple(to_car @ vertex.co) for vertex in body.data.vertices])
    maximum = 0.
    for row in data['removed_source_faces']:
        face = body.data.polygons[row['face']]
        if list(face.vertices) != row['vertices']:
            raise RuntimeError('Front retopology source-face winding or indices changed')
        maximum = max(maximum, float(np.max(np.linalg.norm(
            points[list(face.vertices)]-row['positions_car_m'], axis=1))))
    for row in data['apron_source_boundary']+data['splitter_source_profile']:
        maximum = max(maximum, float(np.linalg.norm(points[row['source_vertex']]-row['position'])))
    if maximum > SOURCE_COORDINATE_TOLERANCE_M:
        raise RuntimeError('Front retopology source surface does not match the locked model: '+str(maximum))
    return to_car, maximum


def _select_grille(vehicle):
    root = vehicle['root']
    matches = [obj for obj in vehicle['objects'] if obj.type == 'MESH' and
               '/front-bumper-grill_' in obj.get('sourcePart', '')]
    if len(matches) != 1:
        raise RuntimeError('Front retopology requires one original lower grille object')
    obj = matches[0]
    to_car = root.matrix_world.inverted() @ obj.matrix_world
    points = [to_car @ v.co for v in obj.data.vertices]
    source_points, source_faces, import_contract = grille_import_topology_contract()
    actual_counts = {'vertices':len(obj.data.vertices), 'faces':len(obj.data.polygons)}
    if actual_counts != {'vertices':19984, 'faces':16124}:
        raise RuntimeError('Validated original grille counts differ from its source contract: '+
                           json.dumps(actual_counts,sort_keys=True))
    native_faces = [tuple(int(v) for v in poly.vertices) for poly in obj.data.polygons]
    def cycle(face):
        return min(tuple(face),tuple(face[1:])+tuple(face[:1]),tuple(face[2:])+tuple(face[:2]))
    native_keys = [tuple(sorted(face)) for face in native_faces]
    original_keys = {tuple(sorted(int(v) for v in face)) for face in source_faces}
    original_orientations = {cycle(tuple(int(v) for v in face)) for face in source_faces}
    if (len(set(native_keys)) != len(native_keys) or set(native_keys) != original_keys or
            any(len(face)!=3 or cycle(face) not in original_orientations for face in native_faces)):
        raise RuntimeError('Native grille does not preserve every unique source triangle and winding')
    position_error = float(np.linalg.norm(np.asarray([tuple(p) for p in points])-
                                          source_points,axis=1).max())
    if position_error > SOURCE_COORDINATE_TOLERANCE_M:
        raise RuntimeError('Native grille vertices differ from the pinned source: '+str(position_error))
    chosen = {i for i, p in enumerate(points) if abs(p.x) < .39 and
              -2.16 < p.y < -2.06 and .21 < p.z < .44}
    faces = [poly.index for poly in obj.data.polygons if any(i in chosen for i in poly.vertices)]
    if (len(chosen) != 9752 or len(faces) != 5644 or
            any(not set(obj.data.polygons[i].vertices) <= chosen for i in faces)):
        raise RuntimeError('Central grille source scope differs from its audited region: '+
                           json.dumps({'vertices':len(chosen),'faces':len(faces)},sort_keys=True))
    import_contract.update(native_unique_triangles_preserved=True,
                           native_source_vertex_max_error_m=position_error,
                           native_counts=actual_counts,
                           selected_original_vertices=len(chosen),
                           selected_original_faces=len(faces))
    obj['front_intake_import_topology_contract']=json.dumps(import_contract,sort_keys=True)
    return obj, faces


def grille_import_topology_contract():
    """Read the locked original GLB, accounting for its four duplicate faces.

    Blender4.3.2's glTF importer calls Mesh.validate(), which removes duplicate
    polygons. All four duplicate pairs are outside the selected central grille.
    The runtime guard compares the complete unique native triangle set and
    oriented source faces, not just a relaxed total-count bound.
    """
    path=Path(__file__).resolve().parents[1]/'assets/road-bmw-m3-e46.glb'
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA256:
        raise RuntimeError('Grille import contract requires the pinned licensed source')
    size=struct.unpack_from('<I',raw,12)[0]
    gltf=json.loads(raw[20:20+size]);binary=raw[28+size:]
    nodes=[n for n in gltf['nodes'] if '/front-bumper-grill_' in
           n.get('extras',{}).get('sourcePart','')]
    if len(nodes)!=1:
        raise RuntimeError('Original GLB grille identity is ambiguous')
    primitives=gltf['meshes'][nodes[0]['mesh']]['primitives']
    if len(primitives)!=1:
        raise RuntimeError('Original GLB grille primitive layout changed')
    primitive=primitives[0]
    def accessor(index):
        a=gltf['accessors'][index];view=gltf['bufferViews'][a['bufferView']]
        dtype={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]
        count={'SCALAR':1,'VEC3':3}[a['type']];width=np.dtype(dtype).itemsize
        return np.ndarray((a['count'],count),dtype=dtype,buffer=binary,
            offset=view.get('byteOffset',0)+a.get('byteOffset',0),
            strides=(view.get('byteStride',width*count),width)).copy()
    points=accessor(primitive['attributes']['POSITION'])[:,[0,2,1]]*[1,-1,1]
    faces=accessor(primitive['indices']).reshape(-1,3)
    seen={};duplicates=[]
    for index,face in enumerate(faces):
        key=tuple(sorted(int(v) for v in face))
        if key in seen:
            duplicates.append({'first_source_face':seen[key],'duplicate_source_face':index,
                               'vertex_ids':list(key)})
        else:seen[key]=index
    expected_pairs=[(15278,15279),(15294,15295),(15396,15397),(15996,15997)]
    if (len(points)!=19984 or len(faces)!=16128 or len(seen)!=16124 or
            [(r['first_source_face'],r['duplicate_source_face']) for r in duplicates]!=expected_pairs):
        raise RuntimeError('Locked original grille duplicate topology differs')
    selected=(np.abs(points[:,0])<.39)&(points[:,1]>-2.16)&(points[:,1]<-2.06)&(points[:,2]>.21)&(points[:,2]<.44)
    if any(selected[faces[row['duplicate_source_face']]].any() for row in duplicates):
        raise RuntimeError('A source duplicate unexpectedly overlaps the central replacement')
    proof={'schema':'PINNED_GLB_GRILLE_UNIQUE_TOPOLOGY_BLENDER432',
           'source_sha256':SOURCE_SHA256,'source_vertices':len(points),
           'source_raw_triangles':len(faces),'source_unique_triangles':len(seen),
           'four_duplicate_source_pairs':duplicates,'duplicates_outside_replaced_region':True,
           'source_unique_topology_sha256':hashlib.sha256(json.dumps(sorted(seen)).encode()).hexdigest(),
           'importer_source':'https://github.com/blender/blender/blob/v4.3.2/scripts/addons_core/io_scene_gltf2/blender/imp/mesh.py',
           'validation_source':'https://github.com/blender/blender/blob/v4.3.2/source/blender/blenkernel/intern/mesh_validate.cc'}
    return points,faces,proof


def source_seam_corner_bindings(data):
    """Bind patch vertices to immutable source face/vertex/corner identities.

    Exact serialized design positions establish this correspondence once.
    Native world-to-car float arithmetic must never be used as a rounded
    lookup key: its residual depends on the car's rigid placement even when
    all original source vertices and normals remain unchanged.
    """
    rows = data['removed_source_faces']
    if [row['face'] for row in rows] != data['removed_source_face_ids']:
        raise RuntimeError('Front seam source-face identity/order changed')
    by_position = {}
    for row in rows:
        if len(row['vertices']) != 3 or len(row['positions_car_m']) != 3:
            raise RuntimeError('Front seam requires the original source triangles')
        for corner, (vertex, position) in enumerate(zip(row['vertices'], row['positions_car_m'])):
            key = tuple(position)
            by_position.setdefault(key, []).append((row['face'], vertex, corner))
    boundary = data['front_outer_indices']
    if len(set(boundary)) != 27 or len(data['source_boundary_positions']) != 27:
        raise RuntimeError('Front seam boundary identity set changed')
    result = {}
    for index, expected in zip(boundary, data['source_boundary_positions']):
        position = tuple(data['front_vertices'][index])
        if position != tuple(expected):
            raise RuntimeError('Front seam vertex moved away from its exact source design boundary')
        matches = by_position.get(position)
        if not matches:
            raise RuntimeError('Front seam has no exact serialized source-corner identity')
        result[index] = tuple(matches)
    return result


def _new_part(name, vertices, faces, material, root, body, body_snapshot, to_car, data):
    import bpy
    from .vehicle import AUTHOR, SOURCE_URL, _connected_crease_corner_normals
    mesh = bpy.data.meshes.new('R12 native '+name+' mesh')
    mesh.from_pydata(vertices.tolist(), [], faces.tolist()); mesh.update()
    mesh.materials.append(material)
    for poly in mesh.polygons:
        poly.use_smooth = True
    crease = 55. if name == 'painted_intake_and_tunnel' or 'splitter' in name else 35.
    normals, normal_proof = _connected_crease_corner_normals(
        vertices.tolist(), faces.tolist(), crease_degrees=crease)
    normals = np.asarray(normals)
    seam_loops = 0
    seam_binding_proof = None
    if name == 'painted_intake_and_tunnel':
        normal_matrix = to_car.to_3x3().inverted().transposed()
        from mathutils import Vector
        bindings = source_seam_corner_bindings(data)
        boundary = set(bindings)
        candidates = {}
        for patch_vertex, source_corners in bindings.items():
            options = []
            for source_face, source_vertex, source_corner in source_corners:
                poly = body.data.polygons[source_face]
                if poly.vertices[source_corner] != source_vertex:
                    raise RuntimeError('Front seam native source face/corner identity changed')
                li = poly.loop_indices[source_corner]
                face_normal = _unit(normal_matrix @ poly.normal)
                direction = _unit(normal_matrix @ Vector(body_snapshot['normals'][li]))
                options.append((face_normal, direction))
            candidates[patch_vertex] = options
        for fi, face in enumerate(faces):
            geom = _unit(np.cross(vertices[face[1]]-vertices[face[0]], vertices[face[2]]-vertices[face[0]]))
            for corner, vi in enumerate(face):
                if vi not in boundary:
                    continue
                options = candidates.get(vi)
                if not options:
                    raise RuntimeError('Retopology seam has no exact native source-normal correspondence')
                normal = max(options, key=lambda row: float(row[0] @ geom))[1]
                if normal @ geom < 0:
                    raise RuntimeError('Source tangent collar normal opposes a replacement seam face')
                normals[fi, corner] = normal; seam_loops += 1
        seam_binding_proof = {
            'basis':'EXACT_SERIALIZED_SOURCE_FACE_VERTEX_CORNER_IDENTITIES',
            'boundary_vertices':len(bindings),
            'source_corner_candidates':sum(len(rows) for rows in bindings.values()),
            'bindings_sha256':hashlib.sha256(json.dumps(bindings,sort_keys=True).encode()).hexdigest(),
            'runtime_rounded_coordinate_lookup':False,
        }
    mesh.normals_split_custom_set(normals.reshape((-1, 3)).tolist()); mesh.update()
    actual = np.array([n.vector[:] for n in mesh.corner_normals])
    error = float(np.max(np.linalg.norm(actual-normals.reshape((-1, 3)), axis=1)))
    if error > NORMAL_ENCODING_TOLERANCE:
        raise RuntimeError('New front component normal encoding exceeded its bounded tolerance')
    obj = bpy.data.objects.new('V01_R12_'+name.upper(), mesh)
    bpy.context.scene.collection.objects.link(obj); obj.parent = root
    obj.matrix_parent_inverse.identity(); obj.matrix_basis.identity()
    obj['asset_source'] = SOURCE_URL; obj['asset_author'] = AUTHOR
    obj['asset_license'] = 'CC-BY-4.0'; obj['source_sha256'] = SOURCE_SHA256
    obj['derivation'] = 'Static source-bound native intake, apron or splitter derivative; original source data preserved'
    obj['front_intake_candidate'] = SCHEMA
    normal_proof.update({'source_seam_custom_normal_corners': seam_loops,
                         'source_seam_identity_binding': seam_binding_proof,
                         'native_encoding_max_vector_error': error})
    return obj, normal_proof


def refine_front_intake_geometry(vehicle):
    """Apply after all source contacts, normal helpers and cabin bindings.

    Dirty/repair states are exact no-ops. This helper deliberately contains no
    frame/camera input. Rebuilt scenes evaluate exactly the same derivative.
    """
    root = vehicle['root']
    state = root.get('vehicle_state')
    if state != 'clean':
        return {'schema': SCHEMA, 'state': state, 'status': 'SKIPPED_NON_CLEAN', 'vehicle_mutated': False}
    if vehicle.get('source_sha256') != SOURCE_SHA256:
        raise RuntimeError('Front geometry candidate requires the locked licensed E46')
    module_sha = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    data_sha = hashlib.sha256(DATA_PATH.read_bytes()).hexdigest()
    diagnostics = vehicle.setdefault('diagnostics', {})
    old = diagnostics.get('front_intake_geometry')
    if old:
        if old['module_sha256'] != module_sha or old['design_data_sha256'] != data_sha:
            raise RuntimeError('Rebuild before applying a different front geometry revision')
        return old
    import bpy
    from .body_normal_refinement import _select_source_body
    from .vehicle import _source_material_name
    from . import common

    data = load_design()
    body, selection = _select_source_body(vehicle['objects'])
    to_car, source_error = _source_guards(body, vehicle, data)
    grille, grille_faces = _select_grille(vehicle)
    original_objects = list(vehicle['objects'])
    replacements = [obj for obj in original_objects
                    if obj.name.startswith('V01_AUTHORED_FRONT_SPLITTER') or
                    obj.name.startswith('V01_AUTHORED_SPLITTER_STAY_')]
    if len(replacements) != 3 or any(obj.hide_render for obj in replacements):
        raise RuntimeError('Cannot isolate the three prior authored clean splitter objects')
    body_proof, body_snapshot = _evaluated_face_replacement(
        body, data['removed_source_face_ids'], 'body', vehicle)
    grille_proof, _ = _evaluated_face_replacement(grille, grille_faces, 'grille', vehicle)
    paint = next((mat for mat in body.data.materials if mat and
                  _source_material_name(mat) == 'Car_Paint_-_All_Colors'), None)
    if paint is None:
        raise RuntimeError('New front derivative cannot reuse the current native clean paint')
    materials = {
        'paint': paint,
        'carbon': bpy.data.materials.get('V01_AUTHORED_SPLITTER_GRAPHITE'),
        'steel': bpy.data.materials.get('V01_AUTHORED_SPLITTER_STAYS'),
        'grille': common.mat('R12 real recessed intake diamond metal', (.034, .037, .040), .48, .55),
        'radiator': common.mat('R12 recessed intake radiator', (.006, .007, .008), .88, .05),
    }
    if any(material is None for material in materials.values()):
        raise RuntimeError('Front derivative is missing an existing physical splitter material')
    parts, geometry_proof = geometry_components(data)
    authored, normal_records = [], {}
    for name, (vertices, faces, material_name) in parts.items():
        obj, normal_proof = _new_part(name, vertices, faces, materials[material_name],
                                     root, body, body_snapshot, to_car, data)
        authored.append(obj); normal_records[name] = normal_proof
    # Only after the new model and native source-preservation guards succeed
    # do the old authored plate/stays leave the render. Original source grille
    # side sections, all lamps, chassis and other source faces remain visible.
    for obj in replacements:
        obj.hide_render = True
        obj['superseded_by_front_geometry_candidate'] = SCHEMA
    vehicle['objects'].extend(authored)
    for row in geometry_proof['stays_and_mounts']:
        for role, point in (('upper', row['upper_surface_point_car_m']),
                            ('lower', row['lower_splitter_surface_point_car_m'])):
            key = 'splitter_'+row['physical_side']+'_'+role
            anchor = common.locator('V01_R12_CONTACT_'+key, point, root)
            anchor['coordinate_space'] = 'V01_E46_ROOT'
            anchor['native_contact'] = json.dumps(row, sort_keys=True)
            anchor['status'] = 'PHYSICAL_CANDIDATE_PENDING_NATIVE_QA'
            vehicle['anchors'][key] = anchor
    bpy.context.view_layer.update()
    proof = {'schema': SCHEMA, 'status': STATUS, 'state': state,
             'module_sha256': module_sha, 'design_data_sha256': data_sha,
             'source_sha256': SOURCE_SHA256, 'source_selection': selection,
             'source_car_coordinate_max_error_m': source_error,
             'source_coordinate_limit_m': SOURCE_COORDINATE_TOLERANCE_M,
             'body_evaluated_preservation': body_proof,
             'grille_evaluated_preservation': grille_proof,
             'grille_import_topology_contract': json.loads(grille['front_intake_import_topology_contract']),
             'geometry': geometry_proof, 'component_normal_records': normal_records,
             'new_native_objects': [obj.name for obj in authored],
             'superseded_authored_objects': [obj.name for obj in replacements],
             'camera_world_lights_optics_wheels_actor_contacts_unchanged': True,
             'all_original_source_mesh_data_preserved': True,
             'normal_only_helper_E_unchanged': True,
             'reference_pixels_or_ai_used': False,
             'visual_pass': False, 'motion_pass': False,
             'limits': ['Native multi-angle canaries must show an improvement without seam/fold regressions',
                        'The remaining absolute S15 camera/model residual is not hidden by a frame-specific deformation',
                        'The original source arrays remain intact; evaluated masks are tracked explicitly',
                        'Geometry is identical in every clean state scene; dirty and repair states are unchanged']}
    diagnostics['front_intake_geometry'] = proof
    root['vehicle_diagnostics_json'] = json.dumps(diagnostics, sort_keys=True, allow_nan=False)
    return proof
