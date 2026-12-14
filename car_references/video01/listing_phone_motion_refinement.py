"""S07: one rigid 20cm licensed phone with its fixed native app layout.

The old handset was a screen-space rectangle at .55m. This helper reuses the
same Tevy case and metric owner as S03–S06/S17/S18, then moves the whole device.
The independent same-frame scene capture keeps H's world vantage and uses one
fixed R13 optical crop. It is not parented to the handset and is not claimed
to be the handheld lens view.

Only the new S07 builder may call this module. It must replace the legacy
phone call and camera-parented grip empties, never run after them. Source
frames are measurement evidence only. No reference pixels, local rendering,
new actor drawings or character contact approval are part of this candidate.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

SCHEMA = 'V01_R12_S07_RIGID_LISTING_PHONE_R01'
STATUS = 'CANDIDATE_PENDING_NATIVE_PHONE_UI_CAPTURE_CONTACT_AND_24FPS_QA'
REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
H_SOURCE_COMMIT = '32db8c57e7504fdb5ba210d3fb77ad794262f3d9'
FRAME_RANGE = (125, 151)
MEASURED_POSE_RANGE = (125, 141)
LENS_MM = 52.
UI_PREFIX = 'V01 S07 LISTING PHONE UI '
# Fixed app measurements, expressed in the existing vector design coordinates.
# Only125/129/135 calibrate these values;141 is an optical-distortion holdout.
# These are one authored layout, never per-frame UI compensation or a texture.
CAPTURE_RECT_DESIGN = (246., 394., 886., 1574.6)
NOTCH_DESIGN = (563.3, 434.25, 210., 58.6, 29.)  # centreX/Y, width/height/radius
SHUTTER_CENTER_DESIGN = (569., 1425.75)
SELECTOR_SHIFT_DESIGN = (-3.2, -11.15)
# Camera-right / camera-down / camera-forward coordinates. Rotations are
# Rodrigues vectors applied after native +X/+Y-back/+Z-up -> CV X/Y-down/Z.
# The 4 keys fit the locked native mesh, not independently stretched corners.
POSE_KEYS = (
    (125., (0.003994936, 0.013671700, 0.422729950), (0.116726140, 0.023064490, 0.006207270)),
    (129., (0.003846140, 0.014971770, 0.415147820), (0.112935920, 0.015183570, -0.000451670)),
    (135., (0.003631500, 0.017310450, 0.402536720), (0.105032310, 0.024905530, -0.012297630)),
    (141., (0.003373990, 0.019756660, 0.390909630), (0.124390770, 0.023596240, -0.022535060)),
)


def _dot(a, b): return sum(x*y for x, y in zip(a, b))
def _unit(v):
    n = math.sqrt(_dot(v, v))
    if n < 1e-12: raise ValueError('Degenerate listing-camera basis')
    return tuple(x/n for x in v)
def _cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def _matmul(a, b):
    return tuple(tuple(sum(a[i][k]*b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def _frame(frame):
    if not math.isfinite(float(frame)) or not FRAME_RANGE[0] <= float(frame) <= FRAME_RANGE[1]:
        raise ValueError('S07 listing phone requires absolute frame125..151')
    return float(frame)


def camera_basis(frame):
    """Pure expected H/main-camera basis, including outgoing absolute time."""
    f = _frame(frame); u = (f-125.)/18.
    origin = (3.25+.025*math.sin(u*math.tau), -8.75, .72+.015*math.sin(u*math.pi))
    target = (-.55, 0., .77)
    forward = _unit(tuple(b-a for a, b in zip(origin, target)))
    right = _unit((forward[1], -forward[0], 0.))
    up = _cross(right, forward)
    roll = .006*math.sin(u*math.tau); c, s = math.cos(roll), math.sin(roll)
    return (origin, tuple(c*r+s*v for r, v in zip(right, up)),
            tuple(-s*r+c*v for r, v in zip(right, up)), forward)


def _derivatives(values):
    xs = [row[0] for row in POSE_KEYS]
    hs = [b-a for a, b in zip(xs, xs[1:])]
    ds = [(b-a)/h for a, b, h in zip(values, values[1:], hs)]
    out = []
    for k in range(len(values)):
        if k == 0:
            slope = ((2*hs[0]+hs[1])*ds[0]-hs[0]*ds[1])/(hs[0]+hs[1])
            if slope*ds[0] <= 0: slope = 0.
            elif ds[0]*ds[1] < 0 and abs(slope) > abs(3*ds[0]): slope = 3*ds[0]
        elif k == len(values)-1:
            slope = ((2*hs[-1]+hs[-2])*ds[-1]-hs[-1]*ds[-2])/(hs[-1]+hs[-2])
            if slope*ds[-1] <= 0: slope = 0.
            elif ds[-1]*ds[-2] < 0 and abs(slope) > abs(3*ds[-1]): slope = 3*ds[-1]
        elif ds[k-1]*ds[k] <= 0:
            slope = 0.
        else:
            w1, w2 = 2*hs[k]+hs[k-1], hs[k]+2*hs[k-1]
            slope = (w1+w2)/(w1/ds[k-1]+w2/ds[k])
        out.append(slope)
    return out


def _sample(frame, column):
    """Shape-preserving C1 samples; bounded continuation under the dissolve."""
    result = []
    for axis in range(3):
        values = [row[column][axis] for row in POSE_KEYS]
        slopes = _derivatives(values)
        if frame > POSE_KEYS[-1][0]:
            # Keep the last measured interval's mean velocity through the
            # outgoing layer, instead of inventing the source's optical waves.
            mean = (values[-1]-values[-2])/(POSE_KEYS[-1][0]-POSE_KEYS[-2][0])
            # Blend derivative to mean over two frames, preserving C1 at141.
            dt = frame-POSE_KEYS[-1][0]
            if dt < 2.:
                value = values[-1]+slopes[-1]*dt+(mean-slopes[-1])*dt*dt/4.
            else:
                value = values[-1]+slopes[-1]+mean*(dt-1.)
        else:
            index = next((k for k in range(len(POSE_KEYS)-1) if frame <= POSE_KEYS[k+1][0]), len(POSE_KEYS)-2)
            x0, x1 = POSE_KEYS[index][0], POSE_KEYS[index+1][0]
            h = x1-x0; t = (frame-x0)/h
            value = ((2*t**3-3*t*t+1)*values[index]+(t**3-2*t*t+t)*h*slopes[index]
                     +(-2*t**3+3*t*t)*values[index+1]+(t**3-t*t)*h*slopes[index+1])
        result.append(value)
    return tuple(result)


def _rodrigues(vector):
    angle = math.sqrt(_dot(vector, vector))
    if angle < 1e-14: return ((1., 0., 0.), (0., 1., 0.), (0., 0., 1.))
    x, y, z = (v/angle for v in vector); c = math.cos(angle); s = math.sin(angle); t = 1-c
    return ((t*x*x+c, t*x*y-s*z, t*x*z+s*y),
            (t*x*y+s*z, t*y*y+c, t*y*z-s*x),
            (t*x*z-s*y, t*y*z+s*x, t*z*z+c))


def phone_pose(frame):
    """Pure rigid WORLD pose; scale remains solely owned by physical_phone."""
    f = _frame(frame); position_cv = _sample(f, 1); rotation_cv = _rodrigues(_sample(f, 2))
    origin, right, up, forward = camera_basis(f)
    cv_to_world = tuple((right[k], -up[k], forward[k]) for k in range(3))
    native_to_cv = ((1., 0., 0.), (0., 0., -1.), (0., 1., 0.))
    rotation = _matmul(_matmul(cv_to_world, rotation_cv), native_to_cv)
    position = tuple(origin[k]+sum(cv_to_world[k][j]*position_cv[j] for j in range(3)) for k in range(3))
    return {'frame_zero_based': f, 'position': position, 'rotation': rotation,
            'camera_relative_cv_position_m': position_cv, 'camera_relative_cv_rotvec': _sample(f, 2),
            'physical_height_m': .20, 'physical_width_m': .0725898*4/3,
            'metric_owner': 'physical_phone.build_physical_phone_case',
            'parented_to_camera': False, 'measurement_keys': [row[0] for row in POSE_KEYS],
            'continuation_inferred_under_transition': f > 141.,
            'scale_or_part_deformation_animated': False, 'status': STATUS, 'quality_pass': False}


def project_native(points, frame):
    """Project physical local metres (already20cm metric), never render pixels."""
    state = phone_pose(frame); origin, right, up, forward = camera_basis(frame)
    out = []; focal = 1920.*LENS_MM/36.
    for point in points:
        world = tuple(state['position'][i]+sum(state['rotation'][i][k]*point[k] for k in range(3)) for i in range(3))
        delta = tuple(a-b for a, b in zip(world, origin)); depth = _dot(delta, forward)
        if depth <= 0: raise ValueError('Phone projection behind the camera')
        out.append((540.+focal*_dot(delta, right)/depth, 960.-focal*_dot(delta, up)/depth))
    return out


def _prepare_same_frame_capture(phone, frame, main_camera):
    """Fixed native screen geometry/UV plus an independent world capture."""
    import bpy
    from .physical_phone import _mesh_geometry_hash
    from .photo_phone_refinement import _emission, SOURCE_CASE_WIDTH_M, SOURCE_CASE_HEIGHT_M
    scene = bpy.context.scene
    if any(key in scene for key in ('auxiliary_camera', 'auxiliary_image', 'auxiliary_exclude_prefixes')):
        raise RuntimeError('Replace legacy S07 phone/capture; do not stack producers')
    screen = phone['screen']; before = _mesh_geometry_hash(screen.data)
    if screen.data.uv_layers: raise RuntimeError('Native S07 screen already has a UV owner')
    uv = screen.data.uv_layers.new(name='S07 fixed native app capture UV')
    for loop in screen.data.loops:
        p = screen.data.vertices[loop.vertex_index].co
        x = 566.+p.x/SOURCE_CASE_WIDTH_M*668.
        y = 1051.-p.z/SOURCE_CASE_HEIGHT_M*1346.
        left, top, right, bottom = CAPTURE_RECT_DESIGN
        uv.data[loop.index].uv = ((x-left)/(right-left), 1.-(y-top)/(bottom-top))
    material = _emission('S07 same-frame native listing capture', (1., 1., 1.))
    nodes, links = material.node_tree.nodes, material.node_tree.links
    emission = next(node for node in nodes if node.type == 'EMISSION')
    image = bpy.data.images.new('V01_S07_NATIVE_CAPTURE_PENDING_%06d' % frame, width=360, height=640, alpha=False, float_buffer=True)
    image.colorspace_settings.name = 'Linear Rec.709'
    image['provenance'] = 'REQUIRES_GITHUB_SAME_FRAME_NATIVE_SCENE_LINEAR_EXR_NO_REFERENCE_PIXELS'
    texture = nodes.new('ShaderNodeTexImage'); texture.image = image
    texture.interpolation = 'Linear'; texture.extension = 'EXTEND'
    coord = nodes.new('ShaderNodeUVMap'); coord.uv_map = uv.name
    links.new(coord.outputs['UV'], texture.inputs['Vector'])
    separate = nodes.new('ShaderNodeSeparateXYZ'); links.new(coord.outputs['UV'], separate.inputs[0])
    below = nodes.new('ShaderNodeMath'); below.operation = 'LESS_THAN'; below.inputs[1].default_value = 0.
    links.new(separate.outputs['Y'], below.inputs[0])
    mix = nodes.new('ShaderNodeMixRGB'); mix.inputs[2].default_value = (.001, .001, .001, 1.)
    links.new(below.outputs[0], mix.inputs[0]); links.new(texture.outputs['Color'], mix.inputs[1])
    links.new(mix.outputs[0], emission.inputs['Color'])
    screen.data.materials.clear(); screen.data.materials.append(material)
    for polygon in screen.data.polygons: polygon.material_index = 0
    if before != _mesh_geometry_hash(screen.data): raise RuntimeError('S07 app assignment altered screen mesh')
    capture = bpy.data.objects.new('V01 S07 SAME FRAME LISTING CAMERA', main_camera.data.copy())
    scene.collection.objects.link(capture); capture.matrix_world = main_camera.matrix_world.copy()
    capture.data.dof.use_dof = False
    capture['role'] = 'Independent world camera retaining H same-frame scene photograph optics; not the tilted phone lens'
    capture['object_id'] = 's07_listing_capture_camera'; capture['reference_frame_start'] = 125; capture['reference_frame_end'] = 151
    from .listing_capture_optics_r13 import refine_listing_capture_camera
    capture_optics = refine_listing_capture_camera(capture, main_camera, frame)
    prefixes = ['V01 HANDHELD PHONE', 'V01 PHONE REAR', UI_PREFIX, 'Reference title', 'Title yellow']
    scene['auxiliary_camera'] = capture.name; scene['auxiliary_image'] = image.name
    scene['auxiliary_exclude_prefixes'] = json.dumps(prefixes)
    scene['phone_layout_reference'] = 'S07 native fixed vector app on licensed20cm case; no frame textures'
    scene['phone_screen_bounds_reference_px'] = json.dumps(CAPTURE_RECT_DESIGN)
    from . import common
    font = common.REPO/'shared/fonts/Montserrat_700Bold.ttf'
    scene['phone_font_source'] = str(font.relative_to(common.REPO))
    scene['phone_font_license'] = 'SIL Open Font License1.1; shared/fonts/Montserrat-OFL.txt'
    scene['phone_font_sha256'] = hashlib.sha256(font.read_bytes()).hexdigest()
    if capture.parent is not None: raise RuntimeError('S07 capture camera must remain independent of handset')
    return capture, image, {'mode': 'SAME_FRAME_NATIVE_RECONSTRUCTED_SCENE',
                           'source_commit_optics_basis': H_SOURCE_COMMIT, 'capture_lens_mm': float(capture.data.lens),
                           'fixed_capture_optics_r13': capture_optics,
                           'capture_camera_world_matrix': [list(row) for row in capture.matrix_world],
                           'capture_parent': None, 'handheld_lens_optics_claimed': False,
                           'same_absolute_frame_required': int(frame), 'source_pixels_used': False,
                           'auxiliary_size': [360, 640], 'colorspace': 'Linear Rec.709',
                           'native_screen_geometry_preserved': before, 'exclusion_prefixes': prefixes}


def _fixed_ui(phone):
    """Reuse the existing native app factory without altering S17/S18 code."""
    import bpy
    from .photo_phone_refinement import _build_ui, ui_local, UI_PREFIX as shared_prefix
    from mathutils import Vector
    objects = _build_ui(phone['root'])
    for ob in objects:
        if not ob.name.startswith(shared_prefix) or ob.parent != phone['root']:
            raise RuntimeError('Shared app factory did not create a single-root fixed layout')
        ob.name = UI_PREFIX+ob.name[len(shared_prefix):]
        ob['fixed_layout_owner'] = 'Shared vector factory; fixed source-supported S07 placements only'
    # A static authored notch on the native glass. The shared factory/data and
    # every other shot remain untouched. This is not a scaled handset part.
    notch = next(ob for ob in objects if ob.name == UI_PREFIX+'top notch')
    cx, cy, width, height, radius = NOTCH_DESIGN
    left, top = cx-width/2, cy-height/2
    points = []
    for x, y, angle in ((left+width-radius, top+radius, -90),
                         (left+width-radius, top+height-radius, 0),
                         (left+radius, top+height-radius, 90),
                         (left+radius, top+radius, 180)):
        for k in range(13):
            a = math.radians(angle+k*90/12)
            points.append(ui_local((x+radius*math.cos(a), y+radius*math.sin(a)), .000006))
    if len(notch.data.vertices) != len(points):
        raise RuntimeError('Shared notch topology changed; re-audit fixed S07 layout')
    for vertex, point in zip(notch.data.vertices, points): vertex.co = point
    notch.data.update()
    groups = ((('shutter outer', 'shutter separator', 'shutter inner'),
               (SHUTTER_CENTER_DESIGN[0]-574., SHUTTER_CENTER_DESIGN[1]-1444.)),
              (('selector border', 'selector track', 'photo selected', 'Photo', 'Video'),
               SELECTOR_SHIFT_DESIGN))
    origin = Vector(ui_local((0., 0.)))
    for names, shift in groups:
        translation = Vector(ui_local(shift))-origin
        for name in names:
            ob = next(ob for ob in objects if ob.name == UI_PREFIX+name)
            ob.location += translation
            ob['S07_static_design_translation'] = list(shift)
    selected = next(ob for ob in objects if ob.name == UI_PREFIX+'photo selected')
    label = next(ob for ob in objects if ob.name == UI_PREFIX+'Photo')
    ys = [float(v.co.y) for v in selected.data.vertices]
    if max(ys)-min(ys) > 1e-8 or label.type != 'FONT' or abs(label.data.extrude) > 1e-12:
        raise RuntimeError('S07 Photo label/button no longer has audited flat surfaces')
    # Physical .1mm text/background separation after the sole4/3 scale.
    label.location.y = sum(ys)/len(ys)-.0001/(4/3)
    label['s07_photo_label_depth_clearance_m'] = .0001
    label['s07_photo_label_depth_basis'] = 'Same bounded physical clearance as Q legacy S07 fix, applied after fixed layout'
    return objects, {'layout_reused_from': 'video01/photo_phone_refinement.py:_build_ui',
                     'layout_changed_from_S17_S18_factory': 'Static S07 notch, shutter and selector placements; all fonts, other groups and circle metrics retained',
                     'fixed_notch_design': NOTCH_DESIGN, 'fixed_shutter_center_design': SHUTTER_CENTER_DESIGN,
                     'fixed_selector_translation_design': SELECTOR_SHIFT_DESIGN,
                     'fixed_capture_rect_design': CAPTURE_RECT_DESIGN,
                     'per_frame_UI_adjustments': False, 'source_calibration_frames': [125, 129, 135],
                     'source_optical_distortion_holdout_frame': 141,
                     'Photo_text_selected_surface_clearance_m': .0001,
                     'all_UI_objects_parented_to_case_root': True,
                     'known_source_landmark_residuals_not_hidden': 'F141 optical notch distortion and actual Tevy glass width require native full-pixel review'}


def _bind_contacts(phone, frame):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    import bpy
    from .remaining_hand_props import _anchor
    from .photo_phone_refinement import ui_local
    root = phone['root']; output = {}
    shutter = ui_local(SHUTTER_CENTER_DESIGN)
    requests = (
        ('phone_hold', phone['body'], (.10, .0005, -.022), (-1., 0., 0.), (0., 0., 1.),
         'Actual +X case side; future drawn palm/finger grip unapproved'),
        ('phone_shutter', phone['screen'], (shutter[0], -.10, shutter[2]), (0., 1., 0.), (1., 0., 0.),
         'Actual glass beneath fixed shutter centre; future thumb anatomy unapproved'),
        ('phone_bottom_support', phone['body'], (0., .0005, -.10), (0., 0., 1.), (1., 0., 0.),
         'Actual lower case surface; available support witness, not an asserted finger pose'),
    )
    for name, obj, origin, direction, tangent_axis, role in requests:
        mesh = obj.data
        tree = BVHTree.FromPolygons([v.co for v in mesh.vertices], [tuple(p.vertices) for p in mesh.polygons])
        point, normal, index, distance = tree.ray_cast(Vector(origin), Vector(direction), .3)
        if point is None: raise RuntimeError('S07 contact ray missed actual native surface: '+name)
        normal = normal.normalized(); tangent = Vector(tangent_axis)
        tangent = (tangent-normal*tangent.dot(normal)).normalized()
        ob = _anchor(name, point, root, FRAME_RANGE, role); phone['anchors'][name] = ob
        bpy.context.view_layer.update()
        normal_world = (obj.matrix_world.to_3x3().inverted().transposed()@normal).normalized()
        tangent_world = (obj.matrix_world.to_3x3()@tangent).normalized()
        if abs(normal_world.dot(tangent_world)) > 1e-6: raise RuntimeError('S07 contact frame lost orthogonality')
        fields = {'native_surface_object': obj.name, 'native_surface_polygon_index': int(index),
                  'contact_binding_kind': 'ACTUAL_NATIVE_SURFACE_RAY_HIT',
                  'native_surface_local_m': list(point), 'native_surface_normal_local': list(normal),
                  'native_surface_tangent_local': list(tangent), 'surface_normal_world': list(normal_world),
                  'surface_tangent_world': list(tangent_world),
                  'surface_normal_basis': 'ACTUAL_NATIVE_PHONE_POLYGON_RAY_HIT_INVERSE_TRANSPOSE'}
        for key, value in fields.items(): ob[key] = value
        output[name] = {**fields, 'world_m': list(ob.matrix_world.translation),
                        'ray_distance_native_m': float(distance), 'anatomical_contact_pass': False}
    return output


def build_listing_phone(frame, camera):
    """Replace legacy S07 phone + old grip empties; consume returned anchors.

    Root integration must run this only for shot7, including its same-frame
    outgoing transition component144..151. Environment/infra are untouched by
    this helper. The existing auxiliary EXR pass remains the image producer.
    """
    import bpy
    from .physical_phone import build_physical_phone_case, _store
    f = _frame(frame)
    if int(f) != f: raise ValueError('Native S07 builder requires an integral absolute frame')
    frame = int(f); scene = bpy.context.scene
    if scene.get('shot_id') != 'V01_S07' or scene.get('reference_frame') != frame:
        raise RuntimeError('S07 builder requires matching absolute shot/frame metadata')
    if camera != scene.camera: raise RuntimeError('S07 phone requires the active main camera')
    if any(ob.name.startswith(('Phone body', 'Phone live camera screen', UI_PREFIX)) for ob in scene.objects):
        raise RuntimeError('Replace the old S07 phone, never stack handset builders')
    origin, right, up, forward = camera_basis(frame)
    expected = tuple((right[k], up[k], -forward[k], origin[k]) for k in range(3))+((0., 0., 0., 1.),)
    bpy.context.view_layer.update()
    if (max(abs(camera.matrix_world[r][c]-expected[r][c]) for r in range(4) for c in range(4)) > 5e-6
            or camera.data.type != 'PERSP' or abs(camera.data.lens-LENS_MM) > 1e-5 or camera.data.sensor_fit != 'VERTICAL'
            or abs(camera.data.sensor_height-36.) > 1e-6 or abs(camera.data.shift_x)+abs(camera.data.shift_y) > 1e-7):
        raise RuntimeError('S07 rigid fit requires the frozen H camera optics')
    main_before = [list(row) for row in camera.matrix_world]
    state = phone_pose(frame)
    phone = build_physical_phone_case(frame, 7, state['position'], state['rotation'], interval=FRAME_RANGE)
    capture, image, capture_receipt = _prepare_same_frame_capture(phone, frame, camera)
    ui_objects, ui_receipt = _fixed_ui(phone); phone['objects'].extend(ui_objects)
    contacts = _bind_contacts(phone, frame)
    phone['camera'] = capture; phone['auxiliary_camera'] = capture; phone['auxiliary_image'] = image
    phone['anchors']['phone_camera'] = capture
    phone['diagnostics']['front_screen_capture_added'] = True
    for ob in (phone['body'], phone['screen']):
        ob['actor_occlusion_role'] = 'Actual opaque phone surface; final2Dhand depth/order still pending'
    receipt = {'schema': SCHEMA, 'status': STATUS, 'quality_pass': False,
               'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               'state': state, 'capture': capture_receipt, 'fixed_UI': ui_receipt,
               'native_surface_contacts': contacts,
               'actual_occlusion_meshes': [phone['body'].name, phone['screen'].name],
               'all_phone_UI_under_one_root': all(ob.parent == phone['root'] for ob in ui_objects),
               'metric_applied_only_by_shared_owner': True,
               'main_camera_world_matrix_unchanged': main_before == [list(row) for row in camera.matrix_world],
               'required_native_canaries': [125, 129, 135, 141, 147],
               'required_continuous_scope_after_canaries': [125, 151],
               'unresolved': ['Native beauty/phone silhouette/UI/capture quality',
                              'Optical source waviness/veil from lateS07 is not copied into the rigid case',
                              'F142..151 physical continuation inferred under transition',
                              'Final hands/grip/press/occlusion/anatomy absent',
                              'Full1080x1920 and24FPS acceptance pending']}
    if not receipt['main_camera_world_matrix_unchanged'] or not receipt['all_phone_UI_under_one_root']:
        raise RuntimeError('S07 phone changed protected main camera or separated app parts')
    phone['diagnostics']['S07_rigid_listing_phone'] = receipt
    _store(phone)
    return phone
