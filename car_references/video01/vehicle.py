"""Reference-specific E46 preparation, evaluated only by Blender on GitHub.

Asset: BMW M3 E46 by Márcio Meireles / MMC Works, CC BY 4.0.
The source GLB and its pinned download are recorded in the project manifest.
No viewer extraction, reference-image textures, or substitute vehicle is used.

Convention: metres, +Z up, nose -Y, driver's physical left side +X.
glTF +Z front/+Y up converts to this convention on Blender glTF import.
The upstream wheel node names call +X "right"; aliases below use physical sides.
All anchors are model-local and must pass the scene interaction canaries.
"""
from pathlib import Path
import hashlib
import math

import bpy
import bmesh
from mathutils import Vector


ASSET_PATH = Path(__file__).resolve().parents[1] / "assets" / "road-bmw-m3-e46.glb"
ASSET_SHA256 = "8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e"
SOURCE_URL = "https://sketchfab.com/3d-models/bmw-m3-e46-f1b00ff37d504629b10031da32bc7497"
AUTHOR = "Márcio Meireles / MMC Works"


def _empty(name, parent=None, location=(0, 0, 0), size=0.08):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.empty_display_type = 'PLAIN_AXES'
    obj.empty_display_size = size
    obj.parent = parent
    obj.location = location
    obj.hide_render = True
    return obj


def _principled(mat):
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    node = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if node is None:
        node = nodes.new('ShaderNodeBsdfPrincipled')
        out = next((n for n in nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if out is None:
            out = nodes.new('ShaderNodeOutputMaterial')
        mat.node_tree.links.new(node.outputs['BSDF'], out.inputs['Surface'])
    return node


def _set(mat, socket, value, unlink=False):
    shader = _principled(mat)
    target = shader.inputs.get(socket)
    if target is not None:
        if unlink:
            for link in list(target.links):
                mat.node_tree.links.remove(link)
        target.default_value = value


def _paint(mat, state):
    _set(mat, 'Base Color', (0.62, 0.006, 0.008, 1), unlink=True)
    _set(mat, 'Metallic', 0.36)
    _set(mat, 'Roughness', 0.18)
    _set(mat, 'Coat Weight', 0.48)
    _set(mat, 'Coat Roughness', 0.12)
    if state == 'clean':
        return
    if state == 'repair':
        # S12 is bare silver bodywork, not the red damaged state in S11.
        _set(mat, 'Base Color', (0.46, 0.45, 0.40, 1), unlink=True)
        _set(mat, 'Metallic', 0.82)
        _set(mat, 'Roughness', 0.39)
        _set(mat, 'Coat Weight', 0.05)
        return
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    tex = nodes.new('ShaderNodeTexCoord')
    grain = nodes.new('ShaderNodeTexNoise')
    grain.name = 'Authored road dirt coverage'
    grain.inputs['Scale'].default_value = 11.0
    grain.inputs['Detail'].default_value = 5.0
    grain.inputs['Roughness'].default_value = 0.8
    links.new(tex.outputs['Object'], grain.inputs['Vector'])
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.name = 'Reference dirty paint state'
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[0].color = (0.53, 0.008, 0.006, 1)
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = (0.68, 0.61, 0.45, 1)
    fine = nodes.new('ShaderNodeTexNoise')
    fine.inputs['Scale'].default_value = 125
    fine.inputs['Detail'].default_value = 2
    links.new(tex.outputs['Object'], fine.inputs['Vector'])
    coverage = nodes.new('ShaderNodeMixRGB')
    coverage.blend_type = 'MIX'
    coverage.inputs[0].default_value = 0.57
    links.new(grain.outputs['Fac'], coverage.inputs[1])
    links.new(fine.outputs['Fac'], coverage.inputs[2])
    links.new(coverage.outputs[0], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], _principled(mat).inputs['Base Color'])
    _set(mat, 'Metallic', 0.08)
    _set(mat, 'Roughness', 0.72)
    _set(mat, 'Coat Weight', 0.06)
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.25
    bump.inputs['Distance'].default_value = 0.003
    links.new(fine.outputs['Fac'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], _principled(mat).inputs['Normal'])


def _open_driver_window(obj):
    """Remove the original front-side glass island; retain windscreen/quarter.

    Component bounds come from the GLB triangle topology, not a screen-space
    cutout. Full windshield spans both signs of X and is therefore excluded.
    """
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    seen, remove = set(), []
    for start in bm.verts:
        if start in seen:
            continue
        stack, component = [start], []
        seen.add(start)
        while stack:
            vert = stack.pop()
            component.append(vert)
            for edge in vert.link_edges:
                other = edge.other_vert(vert)
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        points = [obj.matrix_world @ v.co for v in component]
        lo = [min(p[k] for p in points) for k in range(3)]
        hi = [max(p[k] for p in points) for k in range(3)]
        if (lo[0] > 0.45 and hi[0] < 0.82 and lo[1] > -0.87
                and hi[1] < 0.65 and lo[2] > 0.84):
            remove.extend(component)
    if remove:
        bmesh.ops.delete(bm, geom=remove, context='VERTS')
        bm.to_mesh(obj.data)
        obj.data.update()
    bm.free()
    obj['driver_window_removed_vertices'] = len(remove)
    if not remove:
        raise RuntimeError('Could not identify the original driver-side glass island')


def _damage_painted_body(obj):
    """Move actual panel islands: raised hood seam and hanging front bumper.

    S10 shows intact headlamp glass and a black separation beneath it. These
    edits use the existing hood/bumper geometry; they do not replace the lamp
    with a texture or deform the entire body. The camera canary must validate
    the amount of panel displacement against F211.
    """
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    inv = obj.matrix_world.inverted()
    affected, seen = 0, set()
    for start in bm.verts:
        if start in seen:
            continue
        stack, component = [start], []
        seen.add(start)
        while stack:
            vert = stack.pop()
            component.append(vert)
            for edge in vert.link_edges:
                other = edge.other_vert(vert)
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        points = [obj.matrix_world @ v.co for v in component]
        lo = [min(p[k] for p in points) for k in range(3)]
        hi = [max(p[k] for p in points) for k in range(3)]
        is_hood = (len(component) > 300 and lo[0] < -0.6 and hi[0] > 0.6
                   and lo[1] < -2.1 and -1.0 < hi[1] < -0.7
                   and lo[2] > 0.49 and 0.85 < hi[2] < 1.02)
        is_bumper = (len(component) > 300 and lo[1] < -2.15
                     and hi[1] < -1.7 and hi[2] < 0.56)
        if not (is_hood or is_bumper):
            continue
        for vert in component:
            world = obj.matrix_world @ vert.co
            x, y, z = world
            passenger_weight = max(0, min(1, (0.25 - x) / 1.0))
            front_weight = max(0, min(1, (-y - 0.9) / 1.15))
            if is_hood:
                world.z += 0.085 * passenger_weight * front_weight
                world.y += 0.018 * passenger_weight * front_weight
            else:
                world.z -= 0.095 * passenger_weight
                world.y -= 0.075 * passenger_weight
                world.x -= 0.035 * passenger_weight
                if z > 0.43:
                    world.z -= (0.018 * math.sin(x * 37.0)
                                + 0.011 * math.sin(x * 67.0)) * passenger_weight
            vert.co = inv @ world
            affected += 1
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    obj['dirty_state_displaced_panel_vertices'] = affected
    if not affected:
        raise RuntimeError('Could not identify the original hood/bumper islands')


def _keep_material_faces(obj, indices):
    """Retain requested source material faces and discard orphan vertices."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    remove = [face for face in bm.faces if face.material_index not in indices]
    if remove:
        bmesh.ops.delete(bm, geom=remove, context='FACES')
    loose = [vert for vert in bm.verts if not vert.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def _repair_open_doorway(objects, side):
    """Expose the visible S12 aperture using the original removable panels.

    Evidence: F237/F245 show the near-side open doorway and exposed sill.
    Inference: the door is removed in the stripped-body repair state; its leaf
    is outside the reference crop, so an off-camera opening angle is unknown.
    The unmodified licensed GLB remains pristine.
    """
    removed = 0
    sign = -1 if side == 'right' else 1
    for obj in objects:
        if obj.type != 'MESH':
            continue
        source = obj.get('sourcePart', '')
        is_panels = '/door_' in source or '/glass-side-front_' in source
        is_interior = '/door-interior_' in source
        if not (is_panels or is_interior):
            continue
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        if is_panels:
            seen, remove = set(), []
            for start in bm.verts:
                if start in seen:
                    continue
                stack, component = [start], []
                seen.add(start)
                while stack:
                    vert = stack.pop()
                    component.append(vert)
                    for edge in vert.link_edges:
                        other = edge.other_vert(vert)
                        if other not in seen:
                            seen.add(other)
                            stack.append(other)
                points = [obj.matrix_world @ v.co for v in component]
                lo = [min(p[k] for p in points) for k in range(3)]
                hi = [max(p[k] for p in points) for k in range(3)]
                side_min = min(sign * p.x for p in points)
                if (side_min > 0.50 and lo[1] > -0.87 and hi[1] < 0.65
                        and lo[2] > 0.25 and hi[2] < 1.33):
                    remove.extend(component)
            if remove:
                removed += len(remove)
                bmesh.ops.delete(bm, geom=remove, context='VERTS')
        else:
            # The rough source interior joins front/rear side trim. Remove
            # only the front-door faces, preserving the seat and rear trim.
            remove = []
            for face in bm.faces:
                points = [obj.matrix_world @ v.co for v in face.verts]
                center = sum(points, Vector()) / len(points)
                if (min(sign * p.x for p in points) > 0.60
                        and -0.86 < center.y < 0.52 and center.z < 0.95):
                    remove.append(face)
            if remove:
                bmesh.ops.delete(bm, geom=remove, context='FACES')
                loose = [vert for vert in bm.verts if not vert.link_faces]
                if loose:
                    bmesh.ops.delete(bm, geom=loose, context='VERTS')
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
    if not removed:
        raise RuntimeError('Could not identify the near-side door panel islands')
    return removed


def _remove_repair_wheel(wheel, root, side):
    """Detach only the tire/rim; keep the source rotor/hub fitted to the car."""
    rolling = {i for i, slot in enumerate(wheel.material_slots)
               if slot.material and (slot.material.name.startswith('tire-low')
                                      or slot.material.get('vehicle_component') == 'rim')}
    fixed = set(range(len(wheel.material_slots))) - rolling
    if not rolling or not fixed:
        raise RuntimeError('E46 wheel needs distinct tire/rim and rotor materials')
    detached = wheel.copy()
    detached.data = wheel.data.copy()
    detached.name = 'V01_REPAIR_DETACHED_WHEEL'
    bpy.context.scene.collection.objects.link(detached)
    detached.parent = root
    detached.matrix_parent_inverse.identity()
    detached.location = (-1.10 if side == 'right' else 1.10, -1.12, 0.320332)
    detached.rotation_euler = (0, 0, 0)
    detached['asset_license'] = 'CC-BY-4.0'
    detached['asset_author'] = AUTHOR
    detached['rolling_axis'] = 'local X; wheel stays upright on ground'
    _keep_material_faces(detached, rolling)
    _keep_material_faces(wheel, fixed)
    wheel['repair_tire_and_rim_removed'] = True
    wheel['retained_components'] = 'source brake disc and hub'
    return detached


def _repair_support(root, side):
    """Small visible support under the near sill in S12, not a shop invention."""
    mesh = bpy.data.meshes.new('V01_SILL_SUPPORT_MESH')
    sx, sy, sz = 0.075, 0.12, 0.075
    mesh.from_pydata([(-sx,-sy,-sz),(sx,-sy,-sz),(sx,sy,-sz),(-sx,sy,-sz),
                      (-sx,-sy,sz),(sx,-sy,sz),(sx,sy,sz),(-sx,sy,sz)], [],
                     [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),
                      (2,3,7,6),(3,0,4,7)])
    mesh.update()
    obj = bpy.data.objects.new('V01_SILL_SUPPORT', mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = root
    obj.location = (-0.70 if side == 'right' else 0.70, -0.65, sz)
    mat = bpy.data.materials.new('V01_SUPPORT_CONCRETE')
    _set(mat, 'Base Color', (0.25, 0.24, 0.20, 1))
    _set(mat, 'Roughness', 0.86)
    mesh.materials.append(mat)
    return obj


def _world_bounds(objects):
    points = [obj.matrix_world @ Vector(corner)
              for obj in objects if obj.type == 'MESH'
              for corner in obj.bound_box]
    return ([min(v[k] for v in points) for k in range(3)],
            [max(v[k] for v in points) for k in range(3)])


def build_vehicle(location=(0, 0, 0), yaw=0, state='clean',
                  wheel_spin=0, steer=0, repair_side='right'):
    """Import/adapt the licensed model and return root, wheels and anchors.

    yaw, wheel_spin and steer are radians. The actual render and acceptance of
    all three states belong to GitHub canaries; construction is not ASSET_READY.
    """
    if state == 'bare_metal':
        state = 'repair'
    if state not in {'clean', 'dirty', 'repair'}:
        raise ValueError('Vehicle state must be clean, dirty, repair, or bare_metal')
    if repair_side not in {'left', 'right'}:
        raise ValueError('Repair side must be physical left or right')
    if not ASSET_PATH.is_file():
        raise FileNotFoundError(f'Prepare the pinned E46 asset: {ASSET_PATH}')
    digest = hashlib.sha256(ASSET_PATH.read_bytes()).hexdigest()
    if digest != ASSET_SHA256:
        raise ValueError('E46 source checksum mismatch; refusing substituted asset')
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ASSET_PATH))
    imported = list(set(bpy.data.objects) - before)
    if not imported:
        raise RuntimeError('E46 glTF import returned no objects')
    root = _empty('V01_E46_ROOT')
    root['asset_title'] = 'BMW M3 E46'
    root['asset_author'] = AUTHOR
    root['asset_license'] = 'CC-BY-4.0'
    root['asset_source'] = SOURCE_URL
    root['asset_source_sha256'] = digest
    root['asset_status'] = 'IMPORTED_PENDING_CAMERA_QA'
    root['vehicle_state'] = state
    root['axes'] = 'metres; nose=-Y; up=+Z; driver=+X'
    for obj in imported:
        if obj.parent not in imported:
            matrix = obj.matrix_world.copy()
            obj.parent = root
            obj.matrix_world = matrix
        obj['asset_license'] = 'CC-BY-4.0'
        obj['asset_author'] = AUTHOR
    bpy.context.view_layer.update()
    lo, hi = _world_bounds(imported)
    length = hi[1] - lo[1]
    if not 4.40 < length < 4.58 or not 1.30 < hi[2] - lo[2] < 1.45:
        raise RuntimeError(f'Unexpected E46 import bounds: {lo}, {hi}')
    root['measured_dimensions_m'] = [hi[k] - lo[k] for k in range(3)]
    # Maintain original scale/silhouette, including 1.901m mirror width.
    floor_correction = -lo[2]
    nodes_by_source_name = {}
    for obj in imported:
        stem = obj.name.split('.')[0]
        if '-steer' in obj.name or '-spin' in obj.name:
            stem = obj.name.split('.')[0]
        nodes_by_source_name[stem] = obj
    materials = {mat for obj in imported if obj.type == 'MESH'
                 for mat in obj.data.materials if mat}
    for mat in materials:
        name = mat.name
        if name.startswith('Car_Paint_-_All_Colors') and 'Calipers' not in name:
            _paint(mat, state)
        elif 'Calipers' in name:
            _set(mat, 'Base Color', (0.63, 0.34, 0.008, 1), unlink=True)
            _set(mat, 'Metallic', 0.45)
            _set(mat, 'Roughness', 0.30)
        elif name.startswith('Glass_ext-tinted'):
            _set(mat, 'Base Color', (0.25, 0.31, 0.34, 1), unlink=True)
            _set(mat, 'Transmission Weight', 0.96)
            _set(mat, 'Alpha', 1.0)
            _set(mat, 'Metallic', 0)
            _set(mat, 'Roughness', 0.075)
            _set(mat, 'IOR', 1.45)
        elif name.startswith('Leather_BK') or name.startswith('Momo_leather'):
            _set(mat, 'Base Color', (0.018, 0.021, 0.024, 1), unlink=True)
            _set(mat, 'Metallic', 0)
            _set(mat, 'Roughness', 0.65)
        elif name.startswith('tire-low'):
            _set(mat, 'Roughness', 0.73)
        elif name == 'Glass_-_Clear' or name.startswith('Glass_-_Clear.'):
            _set(mat, 'Emission Color', (1.0, 0.73, 0.22, 1))
            _set(mat, 'Emission Strength', 5.0 if state == 'clean' else 0)
            _set(mat, 'Transmission Weight', 0)
        elif name.startswith('Headlamp_bulb') or name == 'Glass-clear':
            _set(mat, 'Emission Color', (1.0, 0.76, 0.32, 1))
            _set(mat, 'Emission Strength', 3.0 if state == 'clean' else 0)
    for obj in imported:
        if obj.type != 'MESH':
            continue
        source = obj.get('sourcePart', '')
        if '/glass-side-front_' in source:
            _open_driver_window(obj)
        if state == 'dirty' and any(m and m.name.startswith('Car_Paint_-_All_Colors')
                                   and 'Calipers' not in m.name
                                   for m in obj.data.materials):
            _damage_painted_body(obj)
    wheels = {}
    for physical, native in [('front_left', 'front-right'),
                             ('front_right', 'front-left'),
                             ('rear_left', 'rear-right'),
                             ('rear_right', 'rear-left')]:
        spin_obj = nodes_by_source_name.get(native + '-spin')
        steer_obj = nodes_by_source_name.get(native + '-steer')
        if spin_obj is None or steer_obj is None:
            raise RuntimeError(f'Missing native E46 wheel assembly: {native}')
        wheels[physical] = {'spin': spin_obj, 'steer': steer_obj,
                            'radius': float(spin_obj.get('radiusMeters', 0.320332))}
        spin_obj.rotation_mode = 'XYZ'
        steer_obj.rotation_mode = 'XYZ'
        spin_obj.rotation_euler.x = float(wheel_spin)
        steer_obj.rotation_euler.z = float(steer) if physical.startswith('front') else 0
        # Recolour rim slots only; retain the original brake/tire materials.
        for slot in spin_obj.material_slots:
            if slot.material and slot.material.name.startswith('Alu_ext'):
                rim = slot.material.copy()
                rim.name = f'V01_{physical}_{state}_rim'
                rim['vehicle_component'] = 'rim'
                rim_color = ((0.49, 0.47, 0.39, 1) if state in {'dirty', 'repair'}
                             else (0.025, 0.028, 0.033, 1))
                _set(rim, 'Base Color', rim_color, unlink=True)
                _set(rim, 'Metallic', 0.78)
                _set(rim, 'Roughness', 0.27)
                slot.material = rim
    bpy.context.view_layer.update()
    anchor_positions = {
        'seat_driver': (0.345, 0.10, 0.48),
        'seat_passenger': (-0.345, 0.10, 0.48),
        'driver_eye': (0.345, -0.015, 1.075),
        'steering_center': (0.345, -0.4425, 0.882),
        'hand_left': (0.505, -0.452, 0.945),
        'hand_right': (0.185, -0.452, 0.945),
        'door_window_driver': (0.748, -0.05, 0.94),
        'hood': (0.0, -1.53, 0.84),
    }
    for physical, assembly in wheels.items():
        point = root.matrix_world.inverted() @ assembly['steer'].matrix_world.translation
        anchor_positions[physical.replace('front_', 'front_wheel_').replace('rear_', 'rear_wheel_')] = tuple(point)
    anchors = {}
    for name, pos in anchor_positions.items():
        anchors[name] = _empty('V01_ANCHOR_' + name, root, pos)
        anchors[name]['object_id'] = name
        anchors[name]['coordinate_space'] = 'V01_E46_ROOT'
        anchors[name]['status'] = 'MODEL_LOCAL_PENDING_INTERACTION_QA'
    detached = None
    support = None
    # S11 (dirty) retains all wheels. S12 (bare metal) shows the passenger-front
    # wheel removed, then rolled upright toward the empty arch by the owner.
    if state == 'repair':
        root['repair_doorway_removed_vertices'] = _repair_open_doorway(imported, repair_side)
        root['repair_doorway_evidence'] = 'Open aperture observed F237/F245; removed door inferred'
        wheel = wheels['front_' + repair_side]['spin']
        detached = _remove_repair_wheel(wheel, root, repair_side)
        support = _repair_support(root, repair_side)
        imported.extend([detached, support])
        anchors['detached_wheel_top'] = _empty('V01_ANCHOR_detached_wheel_top', root,
            (detached.location.x, detached.location.y, detached.location.z + 0.320332))
        anchors['detached_wheel_top']['coordinate_space'] = 'V01_E46_ROOT'
        anchors['detached_wheel_top']['note'] = 'Update with set_detached_wheel_motion; remains above rolling wheel'
    root.location = (location[0], location[1], location[2] + floor_correction)
    root.rotation_euler.z = yaw
    bpy.context.view_layer.update()
    return {'root': root, 'wheels': wheels, 'anchors': anchors,
            'objects': imported, 'source_sha256': digest,
            'detached_wheel': detached, 'sill_support': support}


def set_vehicle_motion(vehicle, wheel_spin=0, steer=0):
    """Deterministically set rigid wheel animation for a source frame."""
    for physical, assembly in vehicle['wheels'].items():
        assembly['spin'].rotation_euler.x = float(wheel_spin)
        assembly['steer'].rotation_euler.z = float(steer) if physical.startswith('front') else 0


def set_detached_wheel_motion(vehicle, location=None, wheel_spin=0, yaw=0):
    """Roll the S12 wheel while keeping the hand-contact locator at its top."""
    wheel = vehicle.get('detached_wheel')
    if wheel is None:
        raise ValueError('Detached wheel animation requires the repair state')
    if location is not None:
        wheel.location = location
    wheel.rotation_euler = (float(wheel_spin), 0, float(yaw))
    top = vehicle['anchors']['detached_wheel_top']
    top.location = (wheel.location.x, wheel.location.y, wheel.location.z + 0.320332)
