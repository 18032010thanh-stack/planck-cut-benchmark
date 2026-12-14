"""One world-space20cm phone for S03–S07 and S17/S18 correction candidates.

This module is not an environment hook. ``build_physical_phone_case`` is the
sole owner of the metric; callers provide a proper3x3 world rotation and a
world position, and must not scale its result again. It retains the verified
Tevy source body, native whole-component three-lens adaptation and bronze
baseline. S04/S06 may then call the existing portrait refinement once.

``build_s03_s05_phone`` adds only observed S03/S05 poses and the S05 front
capture. That screen consumes a same-frame native GitHub auxiliary render,
never reference footage. Main camera, scene lighting and car are untouched.
No character drawings or contact approval are created here.
"""
from pathlib import Path
import hashlib
import json
import math

from .physical_phone_pose_data import (
    PHONE_POSE_KEYS, S05_THUMB_LOCAL_KEYS, S03_F69_SURFACE_TOUCH_LOCAL,
    FROZEN_PROPOSAL_SHA256, SOURCE_REFERENCE_SHA256,
)

SCHEMA = 'V01_PHYSICAL_PHONE_20CM_CANDIDATE_R02'
PHONE_HEIGHT_M = .20
SOURCE_HEIGHT_M = .15
PHONE_UNIFORM_SCALE = PHONE_HEIGHT_M/SOURCE_HEIGHT_M
PHONE_SOURCE_SHA256 = '9f9c02d87206947a692e5a66c7b8f66fe3bdbd44f345d5ac5af540b9500b75a1'
PHONE_SOURCE_URL = 'https://tevy.dev/models/smartphone'
PHONE_SOURCE_BOUNDS = ((-.0362949, -.00389542, 0.),
                       (.0362949, .00639542, .150000006))
PHONE_INTERVALS = {3: (63, 69), 4: (70, 94), 5: (95, 107), 6: (108, 124),
                   7: (125, 151), 17: (335, 357), 18: (358, 392)}
SCREEN_PLANE_Y = -.0038499999791383743
FRONT_TOUCH_Y = -.00389542
UI_PLANE_Y = -.00388
AUXILIARY_SIZE = (360, 640)
AUXILIARY_LENS_MM = 20.
BODY_NAME = 'V01 HANDHELD PHONE body'
SCREEN_NAME = 'V01 HANDHELD PHONE screen'
UI_PREFIX = 'V01 PHYSICAL PHONE UI '
ASSET_STATUS = 'CANDIDATE_PENDING_NATIVE_PHONE_AND_CHARACTER_CONTACT_QA'


def _linear_sample(keys, frame):
    if frame <= keys[0][0]:
        return tuple(keys[0][1])
    if frame >= keys[-1][0]:
        return tuple(keys[-1][1])
    for a, b in zip(keys, keys[1:]):
        if a[0] <= frame <= b[0]:
            t = (frame-a[0])/(b[0]-a[0])
            return tuple(x+(y-x)*t for x, y in zip(a[1], b[1]))
    raise RuntimeError('Physical-phone sample lacks an absolute-frame interval')


def _validate_pose(position, rotation):
    from mathutils import Matrix, Vector
    if len(position) != 3 or len(rotation) != 3 or any(len(row) != 3 for row in rotation):
        raise ValueError('Physical-phone pose requires xyz and a3x3 world rotation')
    if not all(math.isfinite(float(x)) for x in position):
        raise ValueError('Physical-phone position is not finite')
    if not all(math.isfinite(float(x)) for row in rotation for x in row):
        raise ValueError('Physical-phone rotation is not finite')
    matrix = Matrix(rotation)
    error = max(abs((matrix.transposed()@matrix)[r][c]-(1. if r == c else 0.))
                for r in range(3) for c in range(3))
    if error > 1e-6 or abs(matrix.determinant()-1.) > 1e-6:
        raise ValueError('Physical-phone rotation contains scale, shear or reflection; '
                         f'orthogonality={error:.9g}, determinant={matrix.determinant():.9g}')
    return Vector(position), matrix.to_quaternion()


def _records(anchors):
    import bpy
    bpy.context.view_layer.update()
    return {name: {'object_id': ob.get('object_id', name),
                   'blender_object_name': ob.name,
                   'position_world': list(ob.matrix_world.translation),
                   'matrix_world': [list(row) for row in ob.matrix_world],
                   'parent_object_id': ob.parent.name if ob.parent else None,
                   'coordinate_system': ob.get('coordinate_system', 'WORLD_Z_UP_METRES'),
                   'frame_range': [ob.get('reference_frame_start'), ob.get('reference_frame_end')],
                   'role': ob.get('role'), 'status': ob.get('status', ASSET_STATUS)}
            for name, ob in anchors.items()}


def _store(phone):
    phone['diagnostics']['anchors'] = _records(phone['anchors'])
    phone['root']['handheld_phone_diagnostics_json'] = json.dumps(phone['diagnostics'], sort_keys=True)


def build_physical_phone_case(frame, shot, position, rotation, interval=None):
    """Build one20cm case; ``rotation`` is a proper3x3 WORLD matrix.

    Returns root, objects, anchors, body, screen and diagnostics. This function
    intentionally does not call portrait refinement or create front UI/capture.
    The caller may pass a shot-local interval but must keep the absolute frame.
    """
    import bpy
    from mathutils import Matrix, Vector
    from .remaining_hand_props import _verify, _empty, _adapt_phone_body, _phone_identity, _anchor

    if shot not in PHONE_INTERVALS:
        raise ValueError('The shared physical phone is scoped to S03–S07 and S17/S18')
    if int(frame) != frame:
        raise ValueError('Physical-phone frame is zero-based and integral')
    frame = int(frame)
    interval = tuple(interval or PHONE_INTERVALS[shot])
    if shot == 7 and (interval != PHONE_INTERVALS[7] or not 125 <= frame <= 151):
        raise ValueError('S07 physical phone requires the explicit absolute interval125..151')
    if len(interval) != 2 or not interval[0] <= frame <= interval[1]:
        raise ValueError('Physical phone requested outside its declared interval')
    position, quaternion = _validate_pose(position, rotation)
    if bpy.data.objects.get(BODY_NAME) is not None or bpy.data.objects.get(SCREEN_NAME) is not None:
        raise RuntimeError('An old physical phone already exists; replace its builder, do not double-scale or duplicate it')

    assets = Path(__file__).resolve().parents[1]/'assets'
    _verify(assets/'smartphone.glb', PHONE_SOURCE_SHA256)
    decoded = assets/'decoded'/'smartphone.glb'
    if not decoded.is_file():
        raise FileNotFoundError('Decode the locked Tevy smartphone before construction')
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(decoded))
    imported = list(set(bpy.data.objects)-before)
    meshes = [ob for ob in imported if ob.type == 'MESH']
    if len(meshes) != 2:
        raise RuntimeError('Unexpected locked phone import structure')
    bpy.context.view_layer.update()
    for ob in meshes:
        ob.data.transform(ob.matrix_world)
    body = max(meshes, key=lambda ob: len(ob.data.vertices))
    screen = next(ob for ob in meshes if ob != body)
    bounds = [[min(v.co[k] for v in body.data.vertices) for k in range(3)],
              [max(v.co[k] for v in body.data.vertices) for k in range(3)]]
    if max(abs(bounds[i][k]-PHONE_SOURCE_BOUNDS[i][k]) for i in range(2) for k in range(3)) > .0001:
        raise RuntimeError('Locked phone import axes or metric differ from the audited source')
    diagnostic = _adapt_phone_body(body)
    root = _empty('V01_S%02d_HANDHELD_PHONE_ROOT' % shot, position)
    root.rotation_mode = 'QUATERNION'
    root.rotation_quaternion = quaternion
    root.scale = (PHONE_UNIFORM_SCALE,)*3
    root['object_id'] = 'handheld_phone'
    root['metric_owner'] = 'physical_phone.build_physical_phone_case'
    root['physical_height_m'] = PHONE_HEIGHT_M
    root['uniform_source_scale_applied_once'] = PHONE_UNIFORM_SCALE
    root['asset_license'] = 'CC0-1.0'
    root['asset_source'] = PHONE_SOURCE_URL
    for ob in meshes:
        ob.data.transform(Matrix.Translation((0., 0., -.075)))
        ob.parent = root
        ob.matrix_parent_inverse.identity()
        ob.matrix_basis.identity()
        ob.name = BODY_NAME if ob == body else SCREEN_NAME
        ob['asset_status'] = ASSET_STATUS
    for ob in imported:
        if ob.type != 'MESH':
            bpy.data.objects.remove(ob, do_unlink=True)
    objects = meshes+_phone_identity(root)
    anchors = {name: _anchor(name, point, root, interval, role)
               for name, point, role in (
        ('handheld_phone_top', (0., 0., .075), 'Physical top edge; no anatomical assignment'),
        ('handheld_phone_grip_left', (.034, .0005, -.022), 'Physical +X edge grip candidate; anatomical handedness unapproved'),
        ('handheld_phone_grip_right', (-.034, .0005, -.018), 'Physical -X edge grip candidate; anatomical handedness unapproved'),
        ('handheld_phone_screen_center', (0., FRONT_TOUCH_Y, 0.), 'Outer front touch plane, just ahead of actual emissive screen'),
        ('handheld_phone_rear_center', (0., .00390, 0.), 'Bronze rear surface'),
        ('handheld_phone_lens_center', (.023, .00639542, .13725-.075), 'Upper rear lens optical centre'),
    )}
    bpy.context.view_layer.update()
    metric_height = (bounds[1][2]-bounds[0][2])*PHONE_UNIFORM_SCALE
    if abs(metric_height-PHONE_HEIGHT_M) > 1e-7 or root.parent is not None:
        raise RuntimeError('Phone metric or world-space parenting changed')
    diagnostic.update({
        'schema': SCHEMA, 'source': PHONE_SOURCE_URL, 'license': 'CC0-1.0',
        'source_sha256': PHONE_SOURCE_SHA256, 'reference_sha256': SOURCE_REFERENCE_SHA256,
        'frozen_shared_metric_proposal_sha256': FROZEN_PROPOSAL_SHA256,
        'source_import_bounds': bounds, 'uniform_scene_scale': PHONE_UNIFORM_SCALE,
        'physical_case_height_m': metric_height,
        'physical_case_width_m': (bounds[1][0]-bounds[0][0])*PHONE_UNIFORM_SCALE,
        'physical_maximum_depth_m': (bounds[1][1]-bounds[0][1])*PHONE_UNIFORM_SCALE,
        'metric_owner': root['metric_owner'], 'source_metric_applied_once': True,
        'world_pose': list(position), 'world_rotation_matrix': [list(row) for row in quaternion.to_matrix()],
        'rear_normal_world': list(quaternion@Vector((0., 1., 0.))),
        'frame_zero_based': frame, 'shot': shot, 'frame_range': list(interval),
        'camera_parenting': False, 'automatic_portrait_refinement': False,
        'front_screen_capture_added': False,
        'uncertainties': ['20cm is a consistent inferred production metric, not a measured author unit',
                          'Future anatomical fingers, palm support and actor occlusion need native pose QA'],
        'status': ASSET_STATUS, 'quality_pass': False,
    })
    phone = {'root': root, 'objects': objects, 'anchors': anchors,
             'body': body, 'screen': screen, 'diagnostics': diagnostic}
    _store(phone)
    return phone


def _mesh_geometry_hash(mesh):
    record = {'vertices': [list(v.co) for v in mesh.vertices],
              'polygons': [list(p.vertices) for p in mesh.polygons]}
    return hashlib.sha256(json.dumps(record, separators=(',', ':')).encode()).hexdigest()


def _emission(name, color, strength=1.):
    import bpy
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()
    output = nodes.new('ShaderNodeOutputMaterial')
    shader = nodes.new('ShaderNodeEmission')
    shader.inputs['Color'].default_value = (*color, 1.)
    shader.inputs['Strength'].default_value = strength
    links.new(shader.outputs[0], output.inputs['Surface'])
    return material


def _ui_mesh(label, vertices, faces, root, material):
    import bpy
    mesh = bpy.data.meshes.new(UI_PREFIX+label)
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.update()
    ob = bpy.data.objects.new(UI_PREFIX+label, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = root
    ob.visible_shadow = False
    ob['role'] = 'Native small observed camera-interface cue; no reference image pixels'
    return ob


def _ui_ring(label, x, z, radius, width, root, material, count=32):
    vertices = []
    for r in (radius, max(0., radius-width)):
        vertices += [(x+r*math.cos(2*math.pi*i/count), UI_PLANE_Y,
                      z+r*math.sin(2*math.pi*i/count)) for i in range(count)]
    faces = [(i, (i+1) % count, (i+1) % count+count, i+count) for i in range(count)]
    return _ui_mesh(label, vertices, faces, root, material)


def _ui_square(label, x, z, half, root, material):
    p = [(x-half, UI_PLANE_Y, z-half), (x+half, UI_PLANE_Y, z-half),
         (x+half, UI_PLANE_Y, z+half), (x-half, UI_PLANE_Y, z+half)]
    return _ui_mesh(label, p, [(0, 1, 2, 3)], root, material)


def _add_s05_native_capture(phone, frame):
    import bpy
    from mathutils import Matrix, Vector
    from .remaining_hand_props import _anchor
    scene = bpy.context.scene
    if any(key in scene for key in ('auxiliary_camera', 'auxiliary_image', 'auxiliary_exclude_prefixes')):
        raise RuntimeError('S05 physical capture conflicts with an existing auxiliary declaration')
    root, screen = phone['root'], phone['screen']
    mesh = screen.data
    before_geometry = _mesh_geometry_hash(mesh)
    points = [v.co.copy() for v in mesh.vertices]
    lo = tuple(min(p[k] for p in points) for k in range(3))
    hi = tuple(max(p[k] for p in points) for k in range(3))
    if len(points) != 60 or sum(len(p.vertices)-2 for p in mesh.polygons) != 60:
        raise RuntimeError('S05 screen source topology differs from the audited60-vertex surface')
    if max(abs(p.y-SCREEN_PLANE_Y) for p in points) > 1e-7:
        raise RuntimeError('S05 screen is not on the original source front plane')
    if mesh.uv_layers:
        raise RuntimeError('Locked source screen unexpectedly has UV data; inspect before replacing it')
    width, height = hi[0]-lo[0], hi[2]-lo[2]
    crop = (width/height)/(AUXILIARY_SIZE[0]/AUXILIARY_SIZE[1])
    if not 0.8 < crop < 0.84:
        raise RuntimeError('S05 physical screen aspect changed')
    uv_layer = mesh.uv_layers.new(name='V01 Physical Phone Image UV')
    for loop in mesh.loops:
        p = mesh.vertices[loop.vertex_index].co
        u = .5+((p.x-lo[0])/width-.5)*crop
        v = (p.z-lo[2])/height
        uv_layer.data[loop.index].uv = (u, v)

    image = bpy.data.images.new('V01_PHYSICAL_S05_NATIVE_CAPTURE_PENDING_F%06d' % frame,
                               width=AUXILIARY_SIZE[0], height=AUXILIARY_SIZE[1],
                               alpha=False, float_buffer=True)
    image.colorspace_settings.name = 'Linear Rec.709'
    image.generated_color = (.015, .015, .015, 1.)
    image['provenance'] = 'PLACEHOLDER_MUST_BE_REPLACED_BY_SAME_FRAME_GITHUB_NATIVE_EXR'
    material = _emission('V01 physical phone scene-linear native capture', (1., 1., 1.), 1.)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    uv = nodes.new('ShaderNodeUVMap'); uv.uv_map = uv_layer.name
    texture = nodes.new('ShaderNodeTexImage'); texture.image = image
    texture.interpolation = 'Linear'; texture.extension = 'EXTEND'
    shader = next(n for n in nodes if n.type == 'EMISSION')
    links.new(uv.outputs['UV'], texture.inputs['Vector'])
    links.new(texture.outputs['Color'], shader.inputs['Color'])
    material['color_pipeline'] = 'SCENE_LINEAR_EXR_TO_EMISSION_ONE_MAIN_VIEW_TRANSFORM'
    mesh.materials.clear(); mesh.materials.append(material)
    for polygon in mesh.polygons:
        polygon.material_index = 0
    if before_geometry != _mesh_geometry_hash(mesh):
        raise RuntimeError('Adding physical screen UV changed its original geometry')

    # Small visible cues only. The tilted pale quadrilateral in the original
    # lower screen is the thumb, so no invented square app icon is drawn there.
    white = _emission('V01 physical phone native pale camera controls', (.88, .88, .84), 1.4)
    ui = [
        _ui_ring('upper left control', -.026, .055, .0021, .00060, root, white),
        _ui_ring('upper right control', .026, .055, .0021, .00060, root, white),
        _ui_ring('shutter', 0., -.057, .007, .00115, root, white),
        _ui_square('gallery', -.025, -.059, .0022, root, white),
        _ui_ring('flip camera', .025, -.059, .0023, .00065, root, white),
    ]
    phone['objects'].extend(ui)
    interval = PHONE_INTERVALS[5]
    phone['anchors']['phone_shutter'] = _anchor(
        'phone_shutter', (0., UI_PLANE_Y, -.057), root, interval,
        'Actual native shutter surface centre; future thumb presses on outer glass plane')

    bpy.context.view_layer.update()
    rotation = root.rotation_quaternion.to_matrix()
    right = rotation.col[0]
    up = rotation.col[2]
    back = -rotation.col[1]
    data = bpy.data.cameras.new('V01 S05 physical rear-lens capture data')
    capture = bpy.data.objects.new('V01 S05 PHYSICAL REAR LENS CAPTURE', data)
    scene.collection.objects.link(capture)
    capture.location = phone['anchors']['handheld_phone_lens_center'].matrix_world.translation
    capture.rotation_mode = 'QUATERNION'
    capture.rotation_quaternion = Matrix((right, up, back)).transposed().to_quaternion()
    capture.scale = (1., 1., 1.)
    data.type = 'PERSP'; data.lens = AUXILIARY_LENS_MM
    data.sensor_fit = 'VERTICAL'; data.sensor_height = 36.; data.sensor_width = 36.
    data.shift_x = 0.; data.shift_y = 0.; data.clip_start = .005; data.clip_end = 2000.
    data.dof.use_dof = False
    capture['object_id'] = 'phone_camera'
    capture['coordinate_system'] = 'WORLD_Z_UP_METRES'
    capture['reference_frame_start'], capture['reference_frame_end'] = interval
    capture['role'] = 'Physical rear optical camera; -Z follows the phone rear +Y, up follows phone +Z'
    capture['status'] = 'NATIVE_AUXILIARY_CANDIDATE_PENDING_GITHUB_SCREEN_QA'
    phone['anchors']['phone_camera'] = capture
    phone['auxiliary_camera'] = capture
    phone['auxiliary_image'] = image
    prefixes = ['V01 HANDHELD PHONE', 'V01 PHONE REAR', UI_PREFIX, 'Reference title', 'Title yellow']
    scene['auxiliary_camera'] = capture.name
    scene['auxiliary_image'] = image.name
    scene['auxiliary_exclude_prefixes'] = json.dumps(prefixes)
    scene['physical_phone_capture_required'] = True
    scene['physical_phone_capture_frame_zero_based'] = frame

    bpy.context.view_layer.update()
    if scene.camera == capture or capture.parent is not None:
        raise RuntimeError('Physical auxiliary setup replaced the main camera or inherited phone scale')
    alignment = capture.rotation_quaternion@Vector((0., 0., -1.))
    if (alignment-rotation.col[1]).length > 1e-6:
        raise RuntimeError('Physical rear optical axis differs from the phone rear')
    phone['diagnostics']['front_screen_capture_added'] = True
    phone['diagnostics']['front_capture'] = {
        'frame_zero_based': frame, 'origin': 'OWN_GITHUB_BLENDER_RENDER_REQUIRED',
        'existing_driver_function': 'infra.render_job.render_auxiliary',
        'no_driver_edit_required': True, 'source_reference_pixels_used': False,
        'camera_object': capture.name, 'lens_anchor_object': phone['anchors']['handheld_phone_lens_center'].name,
        'camera_position_world_m': list(capture.location),
        'rear_optical_axis_world': list(rotation.col[1]),
        'lens_mm_candidate': AUXILIARY_LENS_MM, 'sensor_height_mm': 36.,
        'capture_width_height': list(AUXILIARY_SIZE),
        'image_color_pipeline': material['color_pipeline'],
        'screen_geometry_before_sha256': before_geometry,
        'screen_geometry_after_sha256': _mesh_geometry_hash(mesh),
        'source_screen_UV_was_absent': True, 'screen_UV_layer': uv_layer.name,
        'UV_horizontal_bounds': [.5-.5*crop, .5+.5*crop], 'UV_vertical_bounds': [0., 1.],
        'physical_screen_aspect': width/height, 'image_horizontal_centre_crop': crop,
        'image_horizontal_mirror': False, 'image_vertical_flip': False,
        'UI_role': 'Native sparse camera controls; observed thumb remains future character geometry',
        'excluded_prefixes': prefixes,
        'future_contact_scope': 'Actual photographer finger edge/foreground occlusion; retain visible car occupants',
        'status': 'PENDING_NATIVE_AUXILIARY_IMAGE_AND_SCREEN_ORIENTATION_QA',
    }


def build_s03_s05_phone(frame, shot=None):
    """Create the separate S03/S05 candidate without touching old scene hooks."""
    from .remaining_hand_props import _pose, _anchor
    if shot is None:
        shot = 3 if 36 <= frame <= 69 else 5 if 95 <= frame <= 107 else None
    if shot not in (3, 5):
        raise ValueError('This wrapper only owns S03 and S05; S04/S06 provide their fitted poses')
    if shot == 3 and frame < 63:
        return {'root': None, 'objects': [], 'anchors': {}, 'body': None, 'screen': None,
                'diagnostics': {'schema': SCHEMA, 'status': 'NOT_VISIBLE_BEFORE_NATIVE_F63',
                                'frame_zero_based': int(frame), 'shot': 3,
                                'visibility_basis': 'AdjacentF60/F62/F63; earlier hidden pocket/hood position unresolved',
                                'quality_pass': False}}
    position, quaternion = _pose(PHONE_POSE_KEYS[shot], frame)
    # Blender4.3.2 slerp falls back to an unnormalized linear blend for nearly
    # aligned quaternions. Unit endpoints alone therefore do not guarantee a
    # rigid interpolated matrix (observed at F64/F65). Normalize the returned
    # rotation, preserving its direction and the strict matrix guard below.
    raw_norm_squared = sum(float(component)**2 for component in quaternion)
    if not math.isfinite(raw_norm_squared) or abs(raw_norm_squared-1.) > 1e-4:
        raise RuntimeError('Physical-phone interpolator returned an invalid unit-rotation candidate')
    quaternion = quaternion.normalized()
    phone = build_physical_phone_case(frame, shot, position, quaternion.to_matrix())
    phone['diagnostics']['unit_rotation_interpolation'] = {
        'raw_quaternion_norm_squared': raw_norm_squared,
        'normalization_after_interpolation': True,
        'matrix_orthogonality_and_determinant_limit_preserved': 1e-6,
        'pose_keys_positions_angles_and_timing_changed': False,
    }
    phone['diagnostics']['reference_pose_keys'] = [row[0] for row in PHONE_POSE_KEYS[shot]]
    phone['diagnostics']['source_rear_toward_viewer_observed'] = shot == 3
    phone['diagnostics']['motion'] = ('Absolute native95→96 lowering, then small rigid pose changes'
                                     if shot == 5 else 'Observed waist pose through66; upright rotation changes at67 and holds through69, with absolute-camera/source-drift translations')
    if shot == 3 and frame == 69:
        phone['anchors']['handheld_phone_observed_finger'] = _anchor(
            'handheld_phone_observed_finger', S03_F69_SURFACE_TOUCH_LOCAL,
            phone['root'], (69, 69), 'Observed source538,1084 intersected with physical rear plane; anatomy unapproved')
    if shot == 5:
        grip = phone['anchors']['handheld_phone_grip_left']
        grip.location = (.034, FRONT_TOUCH_Y, -.035)
        grip['role'] = 'Observed near +X front edge grip; final finger wrap remains unapproved'
        phone['anchors']['handheld_phone_thumb_surface'] = _anchor(
            'handheld_phone_thumb_surface', _linear_sample(S05_THUMB_LOCAL_KEYS, frame),
            phone['root'], PHONE_INTERVALS[5],
            'Observed thumb pixel intersected with physical outer front plane; no thumb art is drawn')
        _add_s05_native_capture(phone, int(frame))
    _store(phone)
    return phone
