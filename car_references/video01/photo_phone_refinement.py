"""S17/S18: rigid20cm phone and an explicitly retained listing photograph.

The old phone was a camera-parented pixel layout at.55m, translated upward
without approaching the observer. This module reuses the same licensed Tevy
case/metric as S03–S06. Only rigid position/orientation varies. App primitives
are authored on its real front surface; no reference image is a runtime input.

The displayed picture is a retained listing preview, recreated from a fixed
world camera by the existing GitHub auxiliary EXR pass. It is deliberately not
labelled live optical footage from the tilted handheld lens. It never switches
to a different capture camera. The main camera, car, world and currency source
are not changed here. Native frames and a real-speed clip remain acceptance gates.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

SCHEMA = 'V01_R12_S17_S18_RIGID_PHONE_RETAINED_PHOTO_R01'
STATUS = 'CANDIDATE_PENDING_NATIVE_PHONE_ENTRY_UI_CAPTURE_AND_TRANSITION_QA'
REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
UI_PREFIX = 'V01 PHOTO PHONE UI '
SOURCE_CASE_WIDTH_M = .0725898
SOURCE_CASE_HEIGHT_M = .15
UI_FRONT_Y = -.00386
LISTING_CAMERA = {
    'location': (3.295456221921979, -9.62829269801039, 1.2722360189195971),
    'target': (.5676434595989366, -2.1351019225888894, .6310421817333166),
    'lens_mm': 61.5, 'roll': .00371854278300621,
    'sensor_height_mm': 36., 'sensor_fit': 'VERTICAL', 'shift_x': 0., 'shift_y': 0.,
    'role': 'Retained listing photograph from this fixed world vantage; not live handheld optics',
}
# Native case contour + persistent UI points, in main-camera right/up/forward
# coordinates. These are metre poses, never a projected scale deformation.
# F354 is an unseen waist-level approach; F386 continuation is a bounded
# inference under the graphic transition. All other keys use source evidence.
POSE_KEYS = (
    (354., (-.00252151519065793, -.43, .557976171923363),
           (-.5958609215556713, -.017557151062770664, -.050728116979159805)),
    (356., (-.00252151519065793, -.266784069119518, .557976171923363),
           (-.5958609215556713, -.017557151062770664, -.050728116979159805)),
    (358., (.00348823717657149, -.0225226575805236, .332766878147803),
           (-.003571747419424492, -.0021765774424988924, .00650086728825361)),
    (360., (.00420119317016037, -.0136549247032333, .325878886016862),
           (.08101929772398869, .0018067902710475882, .023959419515930763)),
    (382., (.00422388642801204, -.0116257274322754, .304870803409076),
           (.04733002202596378, .004204918626582022, .009678122053208378)),
    (386., (.00422801247489416, -.0112567824746477, .301051152025842),
           (.04120469917177743, .004640941964040284, .007081522514531581)),
)


def _dot(a, b): return sum(x*y for x, y in zip(a, b))
def _add(a, b): return tuple(x+y for x, y in zip(a, b))
def _mul(a, s): return tuple(x*s for x in a)
def _unit(a): return _mul(a, 1./math.sqrt(_dot(a, a)))
def _matmul(a, b): return tuple(tuple(sum(a[i][k]*b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def _euler_matrix(values):
    x, y, z = values
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    return ((cz*cy, cz*sy*sx-sz*cx, cz*sy*cx+sz*sx),
            (sz*cy, sz*sy*sx+cz*cx, sz*sy*cx-cz*sx),
            (-sy, cy*sx, cy*cx))


def sample_pose_frame(frame):
    """Observed entry and subsequent drawn holds, sampled on absolute pairs."""
    if not 335 <= float(frame) <= 392:
        raise ValueError('Photo phone is scoped to absolute frames335–392')
    f = max(354., min(386., float(frame)))
    return 354.+2.*math.floor((f-354.)/2.)


def _sample(keys, frame, column):
    if frame <= keys[0][0]: return tuple(keys[0][column])
    if frame >= keys[-1][0]: return tuple(keys[-1][column])
    for a, b in zip(keys, keys[1:]):
        if frame <= b[0]:
            t = (frame-a[0])/(b[0]-a[0])
            return tuple(x+(y-x)*t for x, y in zip(a[column], b[column]))
    raise RuntimeError('Photo phone pose interval missing')


def phone_pose(frame):
    """Pure rigid world pose; metric remains solely owned by physical_phone."""
    from .photo_return_refinement import basis
    sampled = sample_pose_frame(frame)
    position = _sample(POSE_KEYS, sampled, 1)
    angles = _sample(POSE_KEYS, sampled, 2)
    origin, right, up, forward = basis(frame)
    world = tuple(origin[k]+right[k]*position[0]+up[k]*position[1]+forward[k]*position[2] for k in range(3))
    canonical = tuple((right[k], forward[k], up[k]) for k in range(3))
    rotation = _matmul(canonical, _euler_matrix(angles))
    return {'frame_zero_based': int(frame), 'source_pose_frame': int(sampled),
            'position': world, 'rotation': rotation,
            'camera_basis_position_m': position, 'local_euler_xyz_radians': angles,
            'physical_height_m': .20, 'physical_width_m': SOURCE_CASE_WIDTH_M*4/3,
            'metric_owner': 'physical_phone.build_physical_phone_case',
            'parented_to_camera': False, 'pose_basis': 'Measured camera-relative pose resolved to rigid world coordinates',
            # F387 white is an edit in displayed RGB, owned by the native
            # display-white finishing path, not a phone shader mixture.
            'visible_in_beauty': 356 <= frame <= 387, 'white_mix': 0.,
            'status': STATUS, 'quality_pass': False}


def stored_photo_camera():
    return dict(LISTING_CAMERA)


def ui_local(point, front=0.):
    """Native local metres, before the case owner's sole4/3 metric scale.

    The app has a fixed authored layout. Aspect is set once for the native
    case; neither glyph positions nor its interface scale animate per frame.
    """
    x, y = point
    return ((x-566.)/668.*SOURCE_CASE_WIDTH_M,
            UI_FRONT_Y-front, (1051.-y)/1346.*SOURCE_CASE_HEIGHT_M)


def _emission(name, color, strength=1.):
    import bpy
    material = bpy.data.materials.new(UI_PREFIX+name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()
    output = nodes.new('ShaderNodeOutputMaterial')
    shader = nodes.new('ShaderNodeEmission')
    shader.inputs['Color'].default_value = (*color, 1.)
    shader.inputs['Strength'].default_value = strength
    links.new(shader.outputs[0], output.inputs['Surface'])
    return material


def _build_ui(root):
    import bpy
    from . import common
    objects = []
    white = _emission('white', (1., 1., 1.), 4.)
    black = _emission('black', (.001, .001, .001))
    green = _emission('green', (.003, .035, .008))
    blue = _emission('selected blue', (.035, .19, .80))
    grey = _emission('secondary gray', (.34, .34, .34))
    charcoal = _emission('selector charcoal', (.015, .015, .017))
    battery = _emission('battery pale', (.55, .65, .26))

    def finish(ob):
        ob.parent = root
        ob.visible_shadow = False; ob.visible_glossy = False; ob.visible_diffuse = False
        ob['provenance'] = 'Fixed native vector app layout on real20cm phone; no reference image pixels'
        objects.append(ob)
        return ob

    def polygon(name, points, material, layer=2):
        mesh = bpy.data.meshes.new(UI_PREFIX+name+' mesh')
        mesh.from_pydata([ui_local(p, layer*.000003) for p in points], [], [tuple(range(len(points)))])
        mesh.materials.append(material); mesh.update()
        ob = bpy.data.objects.new(UI_PREFIX+name, mesh)
        bpy.context.scene.collection.objects.link(ob)
        return finish(ob)

    def rounded(name, left, top, width, height, radius, material, layer=2):
        points = []
        for cx, cy, angle in ((left+width-radius, top+radius, -90),
                              (left+width-radius, top+height-radius, 0),
                              (left+radius, top+height-radius, 90),
                              (left+radius, top+radius, 180)):
            for k in range(13):
                a = math.radians(angle+k*90/12)
                points.append((cx+radius*math.cos(a), cy+radius*math.sin(a)))
        return polygon(name, points, material, layer)

    def circle(name, cx, cy, radius, material, layer=2):
        # Use the horizontal design metric for both axes: circles are actual
        # circles on the physical glass, not an animated ellipse compensation.
        ry = radius*(SOURCE_CASE_WIDTH_M/668.)/(SOURCE_CASE_HEIGHT_M/1346.)
        return polygon(name, [(cx+radius*math.cos(k*math.tau/64), cy+ry*math.sin(k*math.tau/64)) for k in range(64)], material, layer)

    def line(name, points, radius, material, layer=3, closed=False):
        # Flat vector strokes, with flat round joins: UI must not become a
        # millimetre-thick bevelled tube protruding through the contact plane.
        local = [ui_local(p, layer*.000003) for p in points]
        width = radius*SOURCE_CASE_WIDTH_M/668.
        vertices, faces = [], []
        pairs = list(zip(local, local[1:]+local[:1])) if closed else list(zip(local, local[1:]))
        for a, b in pairs:
            dx, dz = b[0]-a[0], b[2]-a[2]
            length = math.hypot(dx, dz)
            if length < 1e-12: continue
            nx, nz = -dz/length*width, dx/length*width
            start = len(vertices)
            vertices.extend(((a[0]-nx, a[1], a[2]-nz), (a[0]+nx, a[1], a[2]+nz),
                             (b[0]+nx, b[1], b[2]+nz), (b[0]-nx, b[1], b[2]-nz)))
            faces.append(tuple(range(start, start+4)))
        for p in local:
            start = len(vertices)
            vertices.extend((p[0]+width*math.cos(k*math.tau/16), p[1], p[2]+width*math.sin(k*math.tau/16)) for k in range(16))
            faces.append(tuple(range(start, start+16)))
        data = bpy.data.meshes.new(UI_PREFIX+name)
        data.from_pydata(vertices, [], faces); data.materials.append(material); data.update()
        ob = bpy.data.objects.new(UI_PREFIX+name, data)
        bpy.context.scene.collection.objects.link(ob)
        return finish(ob)

    def text(label, cx, cy, height, material=white, limit=None):
        font = common.REPO/'shared/fonts/Montserrat_700Bold.ttf'
        if not font.is_file(): raise FileNotFoundError('Pinned phone app font missing')
        ob = common.text3d(UI_PREFIX+label, label, (0, 0, 0), height*SOURCE_CASE_HEIGHT_M/1346.,
                           material, rotation=(0, 0, 0), font=font)
        ob.data.extrude = 0.
        bpy.context.view_layer.update()
        desired = height*SOURCE_CASE_HEIGHT_M/1346.
        if ob.dimensions.y > 0: ob.scale = (desired/ob.dimensions.y,)*3
        bpy.context.view_layer.update()
        if limit and ob.dimensions.x > limit*SOURCE_CASE_WIDTH_M/668.:
            ob.scale *= limit*SOURCE_CASE_WIDTH_M/668./ob.dimensions.x
        ob.rotation_euler = (math.pi/2, 0, 0)
        ob.location = ui_local((cx, cy), .000025)
        return finish(ob)

    rounded('top notch', 450, 403, 215, 65, 29, black)
    text('6:39', 344, 439, 25)
    for k in range(3): rounded('cellular bar', 711+k*9, 438-k*4, 4, 8+k*4, 1, white)
    for radius in (10, 17):
        line('wifi arc', [(768+radius*math.cos(a), 446+radius*math.sin(a)) for a in [math.radians(220+i*100/16) for i in range(17)]], 2, white)
    circle('wifi point', 768, 445, 2.6, white)
    rounded('battery', 795, 421, 42, 24, 7, battery)
    text('47', 813, 434, 17, black)
    circle('close green', 300, 533, 33, green)
    line('close slash1', [(289, 522), (311, 544)], 4, white)
    line('close slash2', [(289, 544), (311, 522)], 4, white)
    circle('flash green', 828, 528, 33, green)
    polygon('flash bolt', [(829, 508), (817, 532), (828, 530), (821, 549), (840, 524), (828, 526)], white, 3)
    text('A', 842, 543, 14)
    for radius in (43, 28):
        line('SellRaze hexagon', [(405+radius*math.cos(math.radians(10)+k*math.tau/6), 552+radius*math.sin(math.radians(10)+k*math.tau/6)) for k in range(6)], 4, white, closed=True)
    text('SellRaze', 618, 555, 66, white, 300)
    for cx, cy, angle in ((389, 783, 180), (743, 783, 270), (743, 1128, 0), (389, 1128, 90)):
        line('capture bracket', [(cx+43*math.cos(math.radians(angle+i*90/12)), cy+43*math.sin(math.radians(angle+i*90/12))) for i in range(13)], 2.3, white)
    text('Capture item', 565, 1268, 40, white, 300)
    circle('shutter outer', 574, 1444, 65, white)
    circle('shutter separator', 574, 1444, 60, grey, 3)
    circle('shutter inner', 574, 1444, 55, white, 4)
    for cx, label in ((337, 'UPLOAD'), (821, 'ROTATE')):
        circle(label+' green', cx, 1448, 33, green)
        text(label, cx, 1511, 16, white, 100)
    rounded('upload photograph outline', 320, 1435, 33, 28, 6, white, 3)
    rounded('upload photograph inside', 325, 1440, 23, 18, 3, green, 4)
    circle('upload sun', 341, 1444, 3, white, 5)
    polygon('upload mountain', [(325, 1458), (332, 1448), (338, 1455), (343, 1451), (349, 1458)], white, 5)
    for start in (-75, 105):
        points = [(821+16*math.cos(math.radians(start+i*140/15)), 1448+16*math.sin(math.radians(start+i*140/15))) for i in range(16)]
        line('rotate arrow arc', points, 3.2, white)
        p = points[-1]
        polygon('rotate arrow head', [p, (p[0]-8, p[1]-3), (p[0]-3, p[1]+7)], white, 3)
    rounded('selector border', 401, 1592, 343, 84, 39, grey)
    rounded('selector track', 405, 1596, 335, 76, 35, charcoal, 3)
    rounded('photo selected', 410, 1602, 163, 64, 31, blue, 4)
    text('Photo', 491, 1634, 21, white, 105)
    text('Video', 651, 1634, 21, grey, 105)
    return objects


def _prepare_retained_capture(phone, frame):
    import bpy
    from mathutils import Vector
    from .physical_phone import _mesh_geometry_hash
    scene = bpy.context.scene
    if any(key in scene for key in ('auxiliary_camera', 'auxiliary_image', 'auxiliary_exclude_prefixes')):
        raise RuntimeError('Replace the old S17/S18 phone builder; do not stack auxiliary captures')
    screen = phone['screen']; before = _mesh_geometry_hash(screen.data)
    if screen.data.uv_layers:
        raise RuntimeError('Locked native Tevy screen already has a UV recipe')
    uv = screen.data.uv_layers.new(name='Fixed native listing preview UV')
    for loop in screen.data.loops:
        p = screen.data.vertices[loop.vertex_index].co
        x = 566.+p.x/SOURCE_CASE_WIDTH_M*668.
        y = 1051.-p.z/SOURCE_CASE_HEIGHT_M*1346.
        uv.data[loop.index].uv = ((x-246.)/640., 1.-(y-394.)/1193.)
    material = _emission('native retained listing preview', (1., 1., 1.))
    nodes, links = material.node_tree.nodes, material.node_tree.links
    emission = next(node for node in nodes if node.type == 'EMISSION')
    image = bpy.data.images.new('V01_PHOTO_LISTING_PREVIEW_PENDING_%06d' % frame,
                                width=360, height=640, alpha=False, float_buffer=True)
    image.colorspace_settings.name = 'Linear Rec.709'
    image['provenance'] = 'REQUIRES_GITHUB_NATIVE_SCENE_LINEAR_EXR_FROM_FIXED_LISTING_CAMERA'
    texture = nodes.new('ShaderNodeTexImage'); texture.image = image
    texture.interpolation = 'Linear'; texture.extension = 'EXTEND'
    coords = nodes.new('ShaderNodeUVMap'); coords.uv_map = uv.name
    links.new(coords.outputs['UV'], texture.inputs['Vector'])
    separate = nodes.new('ShaderNodeSeparateXYZ'); links.new(coords.outputs['UV'], separate.inputs[0])
    below = nodes.new('ShaderNodeMath'); below.operation = 'LESS_THAN'; below.inputs[1].default_value = 0.
    links.new(separate.outputs['Y'], below.inputs[0])
    mix = nodes.new('ShaderNodeMixRGB'); mix.inputs[2].default_value = (.001, .001, .001, 1.)
    links.new(below.outputs[0], mix.inputs[0]); links.new(texture.outputs['Color'], mix.inputs[1])
    links.new(mix.outputs[0], emission.inputs['Color'])
    screen.data.materials.clear(); screen.data.materials.append(material)
    for polygon in screen.data.polygons: polygon.material_index = 0
    if before != _mesh_geometry_hash(screen.data):
        raise RuntimeError('App UV/material assignment changed native screen geometry')
    spec = stored_photo_camera()
    data = bpy.data.cameras.new('V01 retained listing photograph camera data')
    camera = bpy.data.objects.new('V01 RETAINED LISTING PHOTOGRAPH CAMERA', data)
    scene.collection.objects.link(camera); camera.location = spec['location']
    camera.rotation_euler = (Vector(spec['target'])-camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.rotation_euler.rotate_axis('Z', spec['roll'])
    data.type = 'PERSP'; data.lens = spec['lens_mm']; data.sensor_fit = 'VERTICAL'
    data.sensor_height = 36.; data.sensor_width = 36.; data.shift_x = 0.; data.shift_y = 0.
    data.dof.use_dof = False; data.clip_start = .025; data.clip_end = 2500.
    camera['role'] = spec['role']; camera['capture_mode'] = 'RETAINED_LISTING_PHOTO'
    camera['image_origin'] = 'OWN_GITHUB_BLENDER_RENDER'
    camera['object_id'] = 'retained_listing_preview_camera'
    camera['coordinate_system'] = 'WORLD_Z_UP_METRES'
    camera['reference_frame_start'] = 356; camera['reference_frame_end'] = 387
    camera['status'] = STATUS
    prefixes = ['V01 HANDHELD PHONE', 'V01 PHONE REAR', UI_PREFIX,
                'Reference title', 'Title yellow', 'Money']
    scene['auxiliary_camera'] = camera.name; scene['auxiliary_image'] = image.name
    scene['auxiliary_exclude_prefixes'] = json.dumps(prefixes)
    scene['photo_phone_capture_mode'] = 'RETAINED_LISTING_PHOTO_FIXED_WORLD_CAMERA'
    scene['photo_phone_native_capture_required'] = True
    # A retained photograph must not acquire a frame-dependent noise seed.
    # Record the native settings, without changing the main render settings.
    if scene.cycles.use_animated_seed or scene.render.use_motion_blur:
        raise RuntimeError('Retained listing preview requires fixed Cycles seed and no motion blur')
    return camera, image, {'mode': 'RETAINED_LISTING_PHOTO', 'fixed_world_camera': spec,
                          'handheld_optical_axis_claimed': False, 'switch_to_live': False,
                          'same_frame_native_EXR_required': True, 'reference_texture_used': False,
                          'capture_scene_contract': {
                              'world': 'Same fixed S17/S18 lookout and photo_return context, authored in F343 world basis',
                              'vehicle': 'Same clean vehicle at(0,0,0), yaw0, spin0, steer.25',
                              'lighting': 'Same golden lighting(progress0) and fixed world-direction sky/solar fields',
                              'auxiliary_compositor': 'Disabled by existing render_auxiliary; excludes main display fades/glare',
                              'exclusion_prefixes': prefixes,
                              'cycles_seed': int(scene.cycles.seed), 'use_animated_seed': False,
                              'motion_blur': False,
                              'proof': 'V01_R12_PHOTO_PHONE_RETAINED_SCENE_AUDIT.json',
                              'cross_frame_native_EXR_pixel_identity_pending': True,
                              'meaning': 'Re-render of one fixed retained photograph, not a live optical feed'},
                          'native_screen_geometry_preserved': before, 'auxiliary_size': [360, 640],
                          'full_resolution_final_auxiliary_quality_pending': True}


def _bind_contacts(phone, frame):
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from .remaining_hand_props import _anchor
    interval = (356, 357) if frame <= 357 else (358, 387)
    root = phone['root']; output = {}

    def hit(mesh, origin, direction):
        tree = BVHTree.FromPolygons([v.co for v in mesh.vertices], [tuple(p.vertices) for p in mesh.polygons])
        point, normal, index, distance = tree.ray_cast(Vector(origin), Vector(direction), .3)
        if point is None: raise RuntimeError('Physical phone contact ray missed its native surface')
        return point, normal, int(index), float(distance)

    point, normal, index, distance = hit(phone['body'].data, (.10, .0005, -.022), (-1., 0., 0.))
    hold = _anchor('phone_hold', point, root, interval, 'Native +X case side surface; future drawn palm/finger contact unapproved')
    shutter = ui_local((574., 1444.))
    touch, touch_normal, face, ray_distance = hit(phone['screen'].data,
                                                 (shutter[0], -.10, shutter[2]), (0., 1., 0.))
    trigger = _anchor('phone_shutter', touch, root, interval, 'Native glass-screen point beneath the actual shutter; future thumb articulation unapproved')
    bpy.context.view_layer.update()
    for name, anchor, obj, p, n, polygon, ray, local_axis in (
        ('phone_hold', hold, phone['body'], point, normal, index, distance, (0., 0., 1.)),
        ('phone_shutter', trigger, phone['screen'], touch, touch_normal, face, ray_distance, (1., 0., 0.))):
        phone['anchors'][name] = anchor
        n = n.normalized()
        tangent = Vector(local_axis); tangent = (tangent-n*tangent.dot(n)).normalized()
        normal_world = (obj.matrix_world.to_3x3().inverted().transposed()@n).normalized()
        tangent_world = (obj.matrix_world.to_3x3()@tangent).normalized()
        if abs(normal_world.dot(tangent_world)) > 1e-6:
            raise RuntimeError('Native phone surface normal/tangent are not orthogonal')
        anchor['native_surface_object'] = obj.name; anchor['native_surface_polygon_index'] = polygon
        anchor['contact_binding_kind'] = 'ACTUAL_NATIVE_SURFACE_RAY_HIT'
        anchor['native_surface_local_m'] = list(p)
        anchor['native_surface_normal_local'] = list(n)
        anchor['native_surface_tangent_local'] = list(tangent)
        anchor['surface_normal_world'] = list(normal_world)
        anchor['surface_tangent_world'] = list(tangent_world)
        anchor['surface_normal_basis'] = 'ACTUAL_NATIVE_PHONE_POLYGON_RAY_HIT_INVERSE_TRANSPOSE'
        output[name] = {'object': obj.name, 'polygon_index': polygon, 'root_local_m': list(p),
                        'local_normal': list(n), 'local_tangent': list(tangent),
                        'normal_world': list(normal_world), 'tangent_world': list(tangent_world),
                        'surface_object_id': obj.name, 'surface_polygon_index': polygon,
                        'surface_normal_basis': anchor['surface_normal_basis'],
                        'ray_distance_native_m': ray,
                        'annotation': 'Native prop surface only; anatomical contact is not approved'}
    bpy.context.view_layer.update()
    for name, record in output.items():
        record['world_m'] = list(phone['anchors'][name].matrix_world.translation)
    return output


def _apply_phone_white_mix(phone, opacity):
    """Match the existing camera-only white wipe despite the nearer real prop.

    An opaque white/surface shader mixture gives the same linear-radiance
    mixture that the existing front white field gave the old.55m phone.
    Transparency would incorrectly leak the already mixed background through.
    """
    import bpy
    if not opacity: return []
    copies = {}; changed = []
    for obj in phone['objects']:
        if obj.type not in {'MESH', 'CURVE', 'FONT'}: continue
        for slot in obj.material_slots:
            source = slot.material
            if source is None: continue
            if source not in copies:
                material = source.copy(); material.name = source.name+' S17 phone wipe only'
                nodes, links = material.node_tree.nodes, material.node_tree.links
                out = next(node for node in nodes if node.type == 'OUTPUT_MATERIAL' and node.is_active_output)
                original = out.inputs['Surface'].links[0].from_socket
                for link in list(out.inputs['Surface'].links): links.remove(link)
                path = nodes.new('ShaderNodeLightPath')
                factor = nodes.new('ShaderNodeMath'); factor.operation = 'MULTIPLY'
                factor.inputs[1].default_value = opacity; links.new(path.outputs['Is Camera Ray'], factor.inputs[0])
                white = nodes.new('ShaderNodeEmission'); white.inputs['Color'].default_value = (1., 1., 1., 1.)
                white.inputs['Strength'].default_value = 1.
                mix = nodes.new('ShaderNodeMixShader'); links.new(factor.outputs[0], mix.inputs[0])
                links.new(original, mix.inputs[1]); links.new(white.outputs[0], mix.inputs[2])
                links.new(mix.outputs[0], out.inputs['Surface']); copies[source] = material
            slot.link = 'OBJECT'; slot.material = copies[source]
        changed.append(obj.name)
    return changed


def build_photo_phone(frame, camera, *, optical_retarget=False):
    """Replace the S17/S18 old `_phone` call. Returns None when not visible.

    Parent integration must consume these actual phone_hold/phone_shutter
    anchors and must not append the old camera-parented approximations.
    """
    import bpy
    from .physical_phone import build_physical_phone_case, _store
    from .photo_return_refinement import basis, LENS_MM
    state = phone_pose(frame)
    if not state['visible_in_beauty']:
        bpy.context.scene['photo_phone_refinement_json'] = json.dumps({'schema': SCHEMA, 'applied': False, 'state': state, 'status': STATUS}, sort_keys=True)
        return None
    if any(obj.name.startswith(('Phone body', 'Phone live camera screen')) for obj in bpy.context.scene.objects):
        raise RuntimeError('The old screen-space phone already exists')
    if camera != bpy.context.scene.camera:
        raise RuntimeError('Photo phone requires the active main camera')
    bpy.context.view_layer.update()
    if optical_retarget:
        from .photo_return_camera_motion import camera_basis, camera_pose, retarget_phone_pose
        state = retarget_phone_pose(frame, state)
        optical_basis = camera_basis(frame)
        origin, right, up, forward = (optical_basis[key] for key in ('origin', 'right', 'up', 'forward'))
        expected_lens = camera_pose(frame)['lens']
    else:
        origin, right, up, forward = basis(frame)
        expected_lens = LENS_MM
    expected = ((right[0], up[0], -forward[0], origin[0]),
                (right[1], up[1], -forward[1], origin[1]),
                (right[2], up[2], -forward[2], origin[2]), (0., 0., 0., 1.))
    if (max(abs(camera.matrix_world[r][c]-expected[r][c]) for r in range(4) for c in range(4)) > 5e-6
            or abs(camera.data.lens-expected_lens) > 1e-5 or camera.data.sensor_fit != 'VERTICAL'
            or abs(camera.data.sensor_height-36.) > 1e-6
            or abs(camera.data.shift_x)+abs(camera.data.shift_y) > 1e-7):
        raise RuntimeError('Photo phone fit requires its matching frozen main camera')
    main_before = [list(row) for row in camera.matrix_world]
    shot = 17 if frame <= 357 else 18
    interval = (356, 357) if shot == 17 else (358, 387)
    phone = build_physical_phone_case(frame, shot, state['position'], state['rotation'], interval=interval)
    capture, image, photo_receipt = _prepare_retained_capture(phone, frame)
    phone['objects'].extend(_build_ui(phone['root']))
    contacts = _bind_contacts(phone, frame)
    white_objects = _apply_phone_white_mix(phone, state['white_mix'])
    phone['camera'] = capture; phone['auxiliary_camera'] = capture; phone['auxiliary_image'] = image
    phone['anchors']['phone_camera'] = capture
    phone['diagnostics']['S17_S18_rigid_photo_phone'] = {
        'schema': SCHEMA, 'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'state': state, 'retained_photo': photo_receipt, 'native_contacts': contacts,
        'phone_white_mix_objects': white_objects, 'white_mix_is_opaque_linear_surface_mixture': bool(white_objects),
        'after387_phone_hidden_before_white_field': True,
        'main_camera_world_matrix_unchanged': main_before == [list(row) for row in camera.matrix_world],
        'main_camera_car_world_source_untouched': True, 'S03_S06_case_logic_unchanged': True,
        'partial_contour_only_79deg_pose_rejected_by_UI': True,
        'phone_F356_contour_component_RMS_px1080': 5.087372443024596,
        'phone_F356_UI_component_RMS_px1080': 4.233800295155009,
        'phone_F358_contour_component_RMS_px1080': 1.2625283887397956,
        'pose_under_hidden_F354_and_money_F386_is_inferred': True,
        'anatomical_grip_contact_pass': False, 'native_frame_quality_pass': False,
        'required_canaries': [354, 356, 358, 360, 383, 387, 390],
        'status': STATUS, 'quality_pass': False}
    if optical_retarget:
        diagnostic = phone['diagnostics']['S17_S18_rigid_photo_phone']
        inherited_keys = ('phone_F356_contour_component_RMS_px1080',
                          'phone_F356_UI_component_RMS_px1080',
                          'phone_F358_contour_component_RMS_px1080')
        diagnostic['inherited_fit_before_optical_retarget'] = {
            key: diagnostic.pop(key) for key in inherited_keys}
        diagnostic['optical_retarget'] = state['optical_retarget']
        diagnostic['native_main_camera_contract'] = {
            'lens_mm': float(camera.data.lens), 'basis': 'fixed_F343_world_optical_zoom',
            'max_abs_matrix_component_error': max(abs(camera.matrix_world[r][c]-expected[r][c])
                                            for r in range(4) for c in range(4)),
            'physical_phone_built_before_native_contact_readback': True}
    if not phone['diagnostics']['S17_S18_rigid_photo_phone']['main_camera_world_matrix_unchanged']:
        raise RuntimeError('Photo phone construction moved the main camera')
    _store(phone)
    bpy.context.scene['photo_phone_refinement_json'] = json.dumps(phone['diagnostics']['S17_S18_rigid_photo_phone'], sort_keys=True)
    return phone
