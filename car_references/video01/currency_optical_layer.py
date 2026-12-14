"""Native scene-linear currency/SOLD optical layer, independent of return zoom.

Source geometry, UVs, material graphs and old camera gates remain native.
Only GitHub Actions may call the capture function. The helper does not
change the shared driver: root must explicitly integrate its build, capture,
packing, title-mask provenance and final beauty guards.
"""
from __future__ import annotations

from array import array
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import sys
import time

SCHEMA = 'V01_R12_NATIVE_CURRENCY_OPTICAL_LAYER_R02_NATIVE_GATE'
STATUS = 'CANDIDATE_REQUIRES_NATIVE_LAYER_COLOR_EDGE_AND_MOTION_QA'
FRAME_RANGE = (383, 402)
ACTIVE_RANGE = (383, 400)
CAMERA_NAME = 'V01 currency independent optical camera R12'
# Blender 4.3.2 stores bNode.name in 64 bytes including its terminator.
# R12Y's 70/74-byte AlphaOver/mask names were silently truncated, so the
# strict native-binding lookup could not find them after save/reopen.
NODE_PREFIX = 'V01 currency FX R12'
DECLARATION = 'currency_optical_layer_json'
CAPTURE_PROPERTY = 'currency_optical_capture_json'
COMPOSITE_PROPERTY = 'currency_optical_composite_json'
LINEAR_PIPELINE = 'SCENE_LINEAR_EXR_TO_COMPOSITOR_ONE_MAIN_VIEW_TRANSFORM'
MASK_PROVENANCE = 'OWN_NATIVE_CRYPTOMATTE_OBJECT_COVERAGE_FROM_SAME_GITHUB_FX_RENDER'
FX_PROVENANCE = 'OWN_GITHUB_NATIVE_CURRENCY_AND_SOLD_SCENE_LINEAR_RENDER'
RAY_FLAGS = ('visible_camera', 'visible_shadow', 'visible_diffuse', 'visible_glossy',
             'visible_transmission', 'visible_volume_scatter')
CABIN_LOCATION = (-.48, -.50, 1.09)
CABIN_TARGET = (.36, -.23, 1.00)


def _new_named_node(tree, node_type, suffix):
    """Create one exact native identity; reject truncation or auto-renaming."""
    name = NODE_PREFIX + suffix
    if len(name.encode('utf-8')) > 63 or tree.nodes.get(name) is not None:
        raise RuntimeError('FX node identity is too long or already exists: ' + name)
    node = tree.nodes.new(node_type)
    node.name = name
    if node.name != name:
        raise RuntimeError('Blender changed the requested FX node identity: ' + name)
    return node


def _frame(frame):
    if isinstance(frame, bool) or not isinstance(frame, int) or not 383 <= frame <= 402:
        raise ValueError('Currency optical layer requires absolute integer F383--402')
    return frame


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def _flat(matrix):
    return [float(v) for row in matrix for v in row]


def _unit(values):
    length = math.sqrt(sum(v*v for v in values))
    return tuple(v/length for v in values)


def _cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def _basis(pose):
    origin = pose['location']
    forward = _unit(tuple(a-b for a,b in zip(pose['target'], origin)))
    right = _unit(_cross(forward, (0.,0.,1.)))
    up = _cross(right, forward)
    c, s = math.cos(pose['roll']), math.sin(pose['roll'])
    r = tuple(a*c+b*s for a,b in zip(right,up))
    u = tuple(a*c-b*s for a,b in zip(up,right))
    return origin, r, u, forward


def source_optics(frame):
    """Old optical gate and world basis; no camera motion is inferred here."""
    frame = _frame(frame)
    if frame <=392:
        from .photo_return_refinement import camera_pose
        old = camera_pose(frame)
        result = {key: old[key] for key in ('location','target','lens','roll','shift_y')}
        result['source'] = 'Inherited S17/S18 photo_return_refinement camera at this frame'
        result['source_module_sha256'] = _sha(Path(__file__).with_name('photo_return_refinement.py'))
    else:
        result = {'location':CABIN_LOCATION,'target':CABIN_TARGET,'lens':24.,'roll':0.,'shift_y':0.,
                  'source':'Inherited S19 cabin camera; environment.py shot19 values locked in numeric QA'}
    # Receipts cross an actual JSON scene-property boundary.  The old camera
    # helpers return tuples; canonicalize the public contract before storing it.
    result['location'] = list(result['location'])
    result['target'] = list(result['target'])
    result.update({'frame_zero_based':frame,'sensor_fit':'VERTICAL','sensor_height':36.,'shift_x':0.,
                   'clip_start':.025,'clip_end':2500.,'DOF_enabled':False,
                   'active_FX':frame <=400,'status':STATUS})
    origin,right,up,forward = _basis(result)
    result['matrix_world'] = [[right[i],up[i],-forward[i],origin[i]] for i in range(3)]+[[0.,0.,0.,1.]]
    return result


def producer_identity():
    return {'module':'car_references.video01.currency_optical_layer',
            'module_sha256':_sha(__file__),'method':'NATIVE_CYCLES_LINEAR_FX_RGBA_PLUS_ACCURATE16_CRYPTOMATTE',
            'status':STATUS}


def _camera_state(camera):
    data = camera.data
    return {'name':camera.name,'matrix_world':_flat(camera.matrix_world),
            'type':data.type,'lens':float(data.lens),'sensor_fit':data.sensor_fit,
            'sensor_height':float(data.sensor_height),'sensor_width':float(data.sensor_width),
            'shift_x':float(data.shift_x),'shift_y':float(data.shift_y),
            'clip_start':float(data.clip_start),'clip_end':float(data.clip_end),
            'DOF':{'use':bool(data.dof.use_dof),'focus_distance':float(data.dof.focus_distance),
                   'aperture_fstop':float(data.dof.aperture_fstop)},
            'scale':list(camera.scale),'parent':camera.parent.name if camera.parent else None}


def _verify_camera(camera, frame):
    expected = source_optics(frame)
    if (camera.type != 'CAMERA' or camera.data.type != 'PERSP' or camera.parent
            or max(abs(a-b) for a,b in zip(_flat(camera.matrix_world),_flat(expected['matrix_world']))) > 5e-6
            or abs(camera.data.lens-expected['lens']) > 1e-6
            or camera.data.sensor_fit != 'VERTICAL' or abs(camera.data.sensor_height-36.) > 1e-6
            or abs(camera.data.shift_x)+abs(camera.data.shift_y) > 1e-7
            or abs(camera.data.clip_start-.025) > 1e-7
            or abs(camera.data.clip_end-2500.) > 1e-3 or camera.data.dof.use_dof
            or max(abs(v-1.) for v in camera.scale) > 1e-7):
        raise RuntimeError('Currency optical camera no longer matches its inherited gate/basis')
    return _camera_state(camera)


def make_currency_camera(frame, main_camera):
    """Build once before the unchanged native money builder; main stays active."""
    import bpy
    from mathutils import Matrix
    frame = _frame(frame); scene = bpy.context.scene
    if scene.frame_current != frame or scene.camera != main_camera:
        raise RuntimeError('FX camera must be built for the active main scene/frame')
    if scene.objects.get(CAMERA_NAME) or scene.get(DECLARATION):
        raise RuntimeError('Currency optical layer may be built only once')
    if (main_camera.data.type != 'PERSP' or main_camera.data.dof.use_dof
            or scene.render.resolution_x*16 != scene.render.resolution_y*9
            or abs(scene.render.pixel_aspect_x-scene.render.pixel_aspect_y) > 1e-7):
        raise RuntimeError('FX source requires the existing sharp portrait perspective gate')
    before = _camera_state(main_camera)
    data = main_camera.data.copy(); data.name = CAMERA_NAME+' data'
    camera = bpy.data.objects.new(CAMERA_NAME,data); scene.collection.objects.link(camera)
    old = source_optics(frame)
    camera.matrix_world = Matrix(old['matrix_world'])
    camera.scale = (1.,1.,1.)
    data.lens = old['lens']; data.sensor_fit = 'VERTICAL'; data.sensor_height = 36.
    data.shift_x = data.shift_y = 0.; data.clip_start = .025; data.clip_end = 2500.
    data.dof.use_dof = False
    camera['optical_role'] = 'Native graphic currency/SOLD capture; independent of main return zoom'
    camera['source_frame_zero_based'] = frame
    camera['schema'] = SCHEMA
    bpy.context.view_layer.update()
    _verify_camera(camera,frame)
    if scene.camera != main_camera or _camera_state(main_camera) != before:
        raise RuntimeError('FX camera construction changed the active main camera')
    return camera


def _mesh_payload(obj):
    mesh = obj.data
    vertices = array('f', [0.])*(len(mesh.vertices)*3)
    mesh.vertices.foreach_get('co',vertices)
    if sys.byteorder != 'little': vertices.byteswap()
    faces = [[int(v) for v in p.vertices] for p in mesh.polygons]
    uv = []
    for layer in mesh.uv_layers:
        values = array('f',[0.])*(len(layer.data)*2); layer.data.foreach_get('uv',values)
        if sys.byteorder != 'little': values.byteswap()
        uv.append({'name':layer.name,'float32_sha256':hashlib.sha256(values.tobytes()).hexdigest()})
    return {'vertices':len(mesh.vertices),'polygons':len(mesh.polygons),'loops':len(mesh.loops),
            'positions_f32le_sha256':hashlib.sha256(vertices.tobytes()).hexdigest(),
            'face_indices_sha256':_hash(faces),'UV':uv,
            'smooth_flags_sha256':_hash([bool(p.use_smooth) for p in mesh.polygons]),
            'material_names':[slot.material.name if slot.material else None for slot in obj.material_slots]}


def _pixel(point, lens):
    depth = -float(point[2]); q = 1920.*lens/36.
    if depth <=0: raise RuntimeError('FX point is behind its camera')
    return (540.+q*point[0]/depth,960.-q*point[1]/depth)


def native_gate_contract(gate, lens, width, height):
    """Check native float32 view-frame output against the independent optics.

    Blender 4.3.2 BKE_camera_view_frame_ex stores facx/facy/depth in float.
    currency_motion then divides the returned float32 components in Python.
    Rebuilding vertices with an ideal double-precision gate changes their
    float32 bytes.  Validate that measured gate, then use it unchanged while
    retaining the exact mesh-byte and face guards below.  Four binary32 ULPs
    cover the short rounded product/quotient chain; this is not a mesh tolerance.
    """
    if (len(gate) != 4 or not all(math.isfinite(v) for v in gate)
            or not math.isfinite(lens) or lens <= 0 or width*16 != height*9):
        raise RuntimeError('Currency requires a finite native 9:16 perspective gate')
    hy = 18./lens; hx = hy*width/height
    ideal = [-hx,hx,-hy,hy]
    bounds = [4.*math.ldexp(1., math.frexp(abs(v))[1]-24) for v in ideal]
    errors = [abs(a-b) for a,b in zip(gate,ideal)]
    if any(error > bound for error,bound in zip(errors,bounds)):
        raise RuntimeError('Native currency gate differs from independent inherited optics: '+
                           json.dumps({'native':list(gate),'ideal':ideal,'errors':errors,'bounds':bounds}))
    return {'native_gate':list(gate),'analytic_gate':ideal,
            'absolute_errors':errors,'analytic_error_limits_4_binary32_ULP':bounds,
            'basis':'Unchanged currency_motion._camera_gate using Camera.view_frame(scene)',
            'independent_check':'PERSP VERTICAL 36mm sensor, verified source lens, square pixels and 9:16',
            'blender_primary_source':'https://github.com/blender/blender/blob/v4.3.2/source/blender/blenkernel/intern/camera.cc',
            'exact_source_mesh_hash_guard_retained':True}


def declare_currency_layer(frame, camera, note_objects):
    """Validate source meshes and retain the existing F383--387 depth similarity.

    This replaces the shared-phone-depth compatibility call only in the new
    independent layer. A separate camera pass has no common Z test against
    the phone. SOLD/note ordering is still checked in the FX optical space.
    """
    import bpy
    from . import currency_motion as motion
    frame = _frame(frame); scene = bpy.context.scene
    if scene.get(DECLARATION) or scene.get('photo_phone_currency_layering_json'):
        raise RuntimeError('Currency depth must not be transformed or declared twice')
    bpy.context.view_layer.update(); camera_record = _verify_camera(camera,frame)
    if scene.camera == camera:
        raise RuntimeError('Independent FX camera must not replace the active main camera')
    gate = motion._camera_gate(camera)
    gate_record = native_gate_contract(gate, camera.data.lens,
                                      scene.render.resolution_x, scene.render.resolution_y)
    expected = {}
    for pose in motion.evaluate_money_tracks(frame):
        vertices,faces,uv,location,bounds,depth = motion.project_paper(pose,gate)
        if bounds[2]<0 or bounds[0]>1 or bounds[3]<0 or bounds[1]>1: continue
        expected[pose['id']] = (pose,vertices,faces,uv,location)
    objects = list(note_objects)
    if {ob.get('note_id') for ob in objects} != set(expected) or len(objects) != len(expected):
        raise RuntimeError('Independent FX declaration differs from the unchanged native note tracks')
    factor = .5 if frame <=387 else 1.
    reports = []; all_depths = []
    for ob in objects:
        if (ob.type != 'MESH' or not ob.name.startswith('Money burst bill ')
                or ob.parent != camera or ob.hide_render or not ob.visible_camera or ob.pass_index !=1901
                or ob.constraints or ob.modifiers or ob.parent_type != 'OBJECT'
                or max(abs(ob.matrix_parent_inverse[r][c]-(1. if r==c else 0.)) for r in range(4) for c in range(4))>1e-7
                or any(getattr(ob,k) for k in RAY_FLAGS[1:])):
            raise RuntimeError('FX notes must retain the existing native optical parenting and ray flags')
        if not all(slot.material and slot.material.node_tree.nodes.get('Currency studio native matte emission') for slot in ob.material_slots):
            raise RuntimeError('FX pass requires the existing camera-space native currency studio material')
        pose,vertices,faces,uv,location = expected[ob['note_id']]
        before = _mesh_payload(ob)
        expected_positions = array('f',[float(v) for p in vertices for v in p])
        if sys.byteorder != 'little': expected_positions.byteswap()
        expected_position_hash = hashlib.sha256(expected_positions.tobytes()).hexdigest()
        source_check = {'note_id':int(ob['note_id']),
            'actual_position_sha256':before['positions_f32le_sha256'],
            'expected_position_sha256':expected_position_hash,
            'actual_faces_sha256':before['face_indices_sha256'],
            'expected_faces_sha256':_hash(faces),
            'location_max_error':max(abs(a-b) for a,b in zip(ob.location,location)),
            'rotation_max_error':max(abs(a-b) for a,b in zip(ob.rotation_euler,pose['rotation'])),
            'scale_max_error':max(abs(v-1.) for v in ob.scale)}
        if (source_check['actual_position_sha256'] != source_check['expected_position_sha256']
                or source_check['actual_faces_sha256'] != source_check['expected_faces_sha256']
                or source_check['location_max_error']>1e-7
                or source_check['rotation_max_error']>2e-6
                or source_check['scale_max_error']>1e-7):
            raise RuntimeError('FX native source geometry or pose changed before optical separation: '+
                               json.dumps(source_check,sort_keys=True))
        # Compare actual loop UVs to the unchanged per-vertex source UV array.
        layer = ob.data.uv_layers.get('Verified physical paper UV')
        if layer is None or any(max(abs(layer.data[li].uv[k]-uv[ob.data.loops[li].vertex_index][k]) for k in (0,1))>1e-7
                                for polygon in ob.data.polygons for li in polygon.loop_indices):
            raise RuntimeError('Native note UV correspondence changed')
        old_local = ob.matrix_basis.copy()
        old_points = [old_local@v.co for v in ob.data.vertices]
        if factor !=1.:
            ob.location *= factor; ob.scale *= factor
        bpy.context.view_layer.update()
        new_points = [ob.matrix_basis@v.co for v in ob.data.vertices]
        pixel_error = max(abs(a-b) for p,q in zip(old_points,new_points)
                          for a,b in zip(_pixel(p,camera.data.lens),_pixel(q,camera.data.lens)))
        ray_error = max(abs(a-b) for p,q in zip(old_points,new_points) for a,b in zip(_unit(p),_unit(q)))
        depth = [-float(p.z) for p in new_points]
        if (pixel_error>.005 or ray_error>1e-6 or min(depth)<=camera.data.clip_start*2.
                or _mesh_payload(ob)!=before):
            raise RuntimeError('Inherited optical-centre similarity changed projection, mesh, UV or clipping')
        reports.append({'object':ob.name,'note_id':int(ob['note_id']),'factor':factor,
            'source_mesh':before,'source_geometry_checks':source_check,
            'depth_range_m':[min(depth),max(depth)],
            'projected_vertex_similarity_max_px1080':pixel_error,
            'incoming_ray_similarity_max_error':ray_error,
            'matrix_basis_after':_flat(ob.matrix_basis)})
        all_depths.extend(depth)
    sold = scene.objects.get('Money SOLD foreground stencil')
    expected_sold = motion.evaluate_sold(frame)['visible']
    if bool(sold) != expected_sold:
        raise RuntimeError('Independent SOLD onset/tail differs from the native source timeline')
    sold_record = None
    if sold:
        if sold.type!='MESH' or sold.parent!=camera or sold.hide_render or sold.constraints or sold.modifiers:
            raise RuntimeError('SOLD must remain its existing independent native mesh')
        depths = [-(sold.matrix_basis@v.co).z for v in sold.data.vertices]
        if all_depths and max(depths)>=min(all_depths):
            raise RuntimeError('SOLD no longer lies before all native notes')
        sold_record = {'object':sold.name,'depth_range_m':[min(depths),max(depths)],
                       'source_mesh':_mesh_payload(sold),'matrix_basis':_flat(sold.matrix_basis)}
    if frame>=401 and (objects or sold):
        raise RuntimeError('Native currency/SOLD must be clear from F401')
    result = {'schema':SCHEMA,'frame_zero_based':frame,'status':STATUS,'producer':producer_identity(),
        'enabled':bool(objects or sold),'requires_native_FX_capture':bool(objects or sold),
        'main_beauty_ready':not bool(objects or sold),'source_optics':source_optics(frame),
        'FX_camera':camera_record,'FX_camera_name':camera.name,
        'native_gate_contract':gate_record,
        'notes':[ob.name for ob in objects],'SOLD':sold_record,'native_note_records':reports,
        'retained_old_depth_similarity':factor,'shared_phone_depth_check_replaced_by_separate_optical_layer':True,
        'source_geometry_UV_material_graphs_unchanged':True,
        'white_field_excluded_from_FX_and_retained_in_main':True,
        'material_module_sha256':_sha(Path(__file__).with_name('currency_studio.py')),
        'motion_module_sha256':_sha(Path(__file__).with_name('currency_motion.py')),
        'geometry_basis':'Existing native builder evaluated with inherited gate; no image warp or per-note adjustment',
        'quality_pass':False,'motion_pass':False}
    scene[DECLARATION] = json.dumps(result,sort_keys=True)
    return result


def _scalar(value):
    if isinstance(value,(str,int,float,bool)) or value is None: return value
    try: return [_scalar(v) for v in value]
    except TypeError: return getattr(value,'name',str(type(value)))


def _tree_state(tree):
    if tree is None: return None
    rows = []
    props = ('mute','operation','blend_type','use_alpha','use_clamp','premul','use_premultiply',
             'glare_type','quality','threshold','size','mix','source','layer','layer_name','matte_id','base_path')
    for node in sorted(tree.nodes,key=lambda n:n.name):
        row = {'name':node.name,'type':node.bl_idname,'select':bool(node.select),
               'inputs':{str(i)+':'+s.identifier:_scalar(s.default_value) for i,s in enumerate(node.inputs) if hasattr(s,'default_value')}}
        row.update({key:_scalar(getattr(node,key)) for key in props if hasattr(node,key)})
        for key in ('image','scene'):
            if hasattr(node,key): row[key] = getattr(getattr(node,key), 'name',None)
        if node.type=='OUTPUT_FILE':
            row['slots'] = [{'path':slot.path,'use_node_format':slot.use_node_format,
                             'save_as_render':slot.save_as_render} for slot in node.file_slots]
            row['format'] = _image_format_state(node.format)
        rows.append(row)
    links = sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in tree.links)
    return {'nodes':rows,'links':links,'active_node':tree.nodes.active.name if tree.nodes.active else None}


def _image_format_state(settings):
    return {key:getattr(settings,key) for key in ('file_format','color_mode','color_depth','exr_codec','color_management')} | {
        'linear_colorspace':settings.linear_colorspace_settings.name}


def _render_state(scene):
    r = scene.render
    return {'camera':scene.camera.name if scene.camera else None,'frame':scene.frame_current,
        'resolution':[r.resolution_x,r.resolution_y,r.resolution_percentage],
        'pixel_aspect':[r.pixel_aspect_x,r.pixel_aspect_y],'fps':[r.fps,r.fps_base],
        'engine':r.engine,'filepath':r.filepath,'film_transparent':r.film_transparent,
        'use_compositing':r.use_compositing,'use_nodes':scene.use_nodes,
        'motion_blur':[r.use_motion_blur,r.motion_blur_shutter,r.motion_blur_position],
        'format':_image_format_state(r.image_settings),
        'view':{'transform':scene.view_settings.view_transform,'look':scene.view_settings.look,
                'exposure':scene.view_settings.exposure,'gamma':scene.view_settings.gamma,
                'display_device':scene.display_settings.display_device},
        'cycles':{key:getattr(scene.cycles,key) for key in ('samples','use_denoising','seed','use_animated_seed',
            'max_bounces','transparent_max_bounces','device')}}


def _layer_state(scene):
    return {layer.name:{key:getattr(layer,key) for key in ('use_pass_object_index','use_pass_cryptomatte_object',
        'use_pass_cryptomatte_material','use_pass_cryptomatte_asset','use_pass_cryptomatte_accurate',
        'pass_cryptomatte_depth')} for layer in scene.view_layers}


def state_fingerprint(scene):
    """Fingerprint authored state touched or protected by the extra capture.

    Render Result, renderer caches and timing are intentionally excluded.
    They are transient outputs, not authored scene state.
    """
    import bpy
    bpy.context.view_layer.update()
    objects = []
    for ob in sorted(scene.objects,key=lambda v:v.name):
        objects.append({'name':ob.name,'type':ob.type,'hide_render':bool(ob.hide_render),
            'ray_flags':{key:bool(getattr(ob,key)) for key in RAY_FLAGS if hasattr(ob,key)},
            'matrix_world':_flat(ob.matrix_world),'matrix_basis':_flat(ob.matrix_basis),
            'parent':ob.parent.name if ob.parent else None,'pass_index':int(ob.pass_index),
            'data':ob.data.name if ob.data else None,
            'material_names':[slot.material.name if slot.material else None for slot in ob.material_slots]})
    state = {'render':_render_state(scene),'objects':objects,
        'cameras':[_camera_state(ob) for ob in sorted(scene.objects,key=lambda v:v.name) if ob.type=='CAMERA'],
        'view_layers':_layer_state(scene),'active_view_layer':bpy.context.view_layer.name,
        'compositor':_tree_state(scene.node_tree),
        'world':{'name':scene.world.name,'nodes':_tree_state(scene.world.node_tree)} if scene.world else None}
    return {'sha256':_hash(state),'object_count':len(objects),'camera_count':len(state['cameras']),
            'compositor_sha256':_hash(state['compositor']),'world_sha256':_hash(state['world']),
            'visibility_sha256':_hash([(r['name'],r['hide_render'],r['ray_flags']) for r in objects]),
            'render_state_sha256':_hash(state['render']),'view_layers_sha256':_hash(state['view_layers'])}


def _read_declaration(scene,frame):
    frame = _frame(frame)
    value = json.loads(scene.get(DECLARATION,'{}'))
    if value.get('schema')!=SCHEMA or value.get('frame_zero_based')!=frame:
        raise RuntimeError('Missing or stale independent currency declaration')
    if value.get('producer')!=producer_identity():
        raise RuntimeError('Independent currency helper changed after scene construction')
    return value


def _packed_image(scene,path,name,*,linear,frame,provenance):
    import bpy
    if bpy.data.images.get(name): raise RuntimeError('Native FX image identity already exists')
    image = bpy.data.images.load(str(path),check_existing=False); image.name = name
    image.colorspace_settings.name = 'Linear Rec.709' if linear else 'Non-Color'
    image.alpha_mode = 'PREMUL' if linear else 'NONE'
    image.use_view_as_render = False
    width = int(scene.render.resolution_x*scene.render.resolution_percentage/100)
    height = int(scene.render.resolution_y*scene.render.resolution_percentage/100)
    if list(image.size)!=[width,height] or (linear and (not image.is_float or image.channels!=4)):
        raise RuntimeError('Native FX output decoded with the wrong dimensions or channel type')
    values = array('f',[0.])*len(image.pixels); image.pixels.foreach_get(values)
    if len(values)!=width*height*4 or any(not math.isfinite(v) for v in values):
        raise RuntimeError('Native FX output has nonfinite/incomplete pixels')
    if linear:
        alpha = values[3::4]
        if min(alpha)<-1e-6 or max(alpha)>1.000001 or max(alpha)<=0. or min(alpha)>=1e-6:
            raise RuntimeError('Native FX RGBA has invalid or empty transparency')
        statistics = {'alpha_range':[min(alpha),max(alpha)],
            'nonzero_alpha_pixels':sum(v>0 for v in alpha),'fractional_alpha_pixels':sum(0<v<1 for v in alpha),
            'RGB_min':min(min(values[k::4]) for k in range(3)),
            'RGB_max':max(max(values[k::4]) for k in range(3)),
            'zero_alpha_RGB_abs_max':max((abs(values[4*i+k]) for i,a in enumerate(alpha)
                if a==0. for k in range(3)),default=0.)}
    else:
        red,green,blue = values[0::4],values[1::4],values[2::4]
        if red!=green or red!=blue or min(red)<0. or max(red)>1. or max(red)<=0.:
            raise RuntimeError('Native FX Cryptomatte is not finite unit equal-channel data')
        statistics = {'mask_min':min(red),'mask_max':max(red),'nonzero_pixels':sum(v>0 for v in red),
                      'fractional_coverage_pixels':sum(0<v<1 for v in red)}
    if sys.byteorder!='little': values.byteswap()
    decoded_hash = hashlib.sha256(values.tobytes()).hexdigest()
    image.pack(); digest = _sha(path)
    if not image.packed_file or hashlib.sha256(image.packed_file.data).hexdigest()!=digest:
        raise RuntimeError('Packed native FX image bytes differ from their rendered artifact')
    image['provenance'] = provenance
    image['color_pipeline'] = LINEAR_PIPELINE if linear else 'NATIVE_CRYPTOMATTE_DATA_NO_DISPLAY_TRANSFORM'
    image['source_frame_zero_based'] = frame; image['source_artifact_sha256'] = digest
    if linear: image['source_exr_sha256'] = digest
    return image,{'name':image.name,'sha256':digest,'bytes':Path(path).stat().st_size,
        'width':width,'height':height,'format':'OPEN_EXR' if linear else 'PNG',
        'channel_type':'FLOAT32' if linear else 'UINT8_RAW_COVERAGE',
        'colorspace':image.colorspace_settings.name,'alpha_mode':image.alpha_mode,
        'is_float':bool(image.is_float),'packed_payload_sha256':digest,
        'decoded_float32_sha256':decoded_hash,'statistics':statistics,
        'color_pipeline':image['color_pipeline'],'view_transform_baked':False,
        'source_frame_zero_based':frame}


def render_currency_capture(scene,frame,output,*,plan_id,git_sha,shot,title_visible=True):
    """Capture RGBA+note Cryptomatte in one GitHub render, restoring all state.

    Call after the existing phone auxiliary capture and before the ordinary
    same-beauty mask setup or .blend packing/reopening. The main image is
    rendered only after install_currency_composite() below.
    """
    import bpy
    from ..infra import money_occlusion
    frame = _frame(frame); declaration = _read_declaration(scene,frame)
    if os.environ.get('GITHUB_ACTIONS')!='true':
        raise RuntimeError('Native FX rendering is restricted to GitHub Actions')
    if tuple(bpy.app.version)!=(4,3,2):
        raise RuntimeError('Native FX candidate requires pinned Blender4.3.2 API verification')
    if (scene!=bpy.context.scene or scene.frame_current!=frame or scene.render.engine!='CYCLES'
            or not scene.use_nodes or not scene.render.use_compositing
            or scene.render.resolution_percentage!=100):
        raise RuntimeError('FX capture requires the active native Cycles frame/compositor')
    if scene.get(CAPTURE_PROPERTY) or scene.get(COMPOSITE_PROPERTY):
        raise RuntimeError('Native FX capture/composite must not run twice')
    if not isinstance(shot,str) or not re.fullmatch(r'[A-Za-z0-9_]+',shot):
        raise ValueError('Unsafe native FX shot identifier')
    if not plan_id or not re.fullmatch(r'[0-9a-f]{40}',git_sha):
        raise ValueError('Native FX capture needs the immutable plan and exact Git commit')
    if not declaration['enabled']:
        if declaration['notes'] or declaration['SOLD']:
            raise RuntimeError('Empty FX declaration contains visible geometry')
        return {'schema':SCHEMA,'enabled':False,'frame_zero_based':frame,
                'clear_source_frame':True,'additional_scene_renders':0,'status':STATUS}
    if any(node.name.startswith((money_occlusion.NODE_PREFIX,NODE_PREFIX)) for node in scene.node_tree.nodes):
        raise RuntimeError('Prepare independent FX before installing any main-beauty currency mask/composite')
    camera = scene.objects.get(declaration['FX_camera_name'])
    if camera is None: raise RuntimeError('Independent FX camera missing')
    camera_record = _verify_camera(camera,frame)
    names = declaration['notes']; sold = declaration['SOLD']
    visible_names = set(names+([sold['object']] if sold else []))
    for name in visible_names:
        ob = scene.objects.get(name)
        if ob is None or ob.hide_render or ob.parent!=camera:
            raise RuntimeError('Declared FX geometry changed before capture')
    output = Path(output).resolve(); directory = output/'receipts'/'currency_fx'
    directory.mkdir(parents=True,exist_ok=True)
    path = directory/('frame_%06d_%s_linear.exr'%(frame,shot))
    if path.exists(): raise RuntimeError('Refusing to overwrite an undeclared existing FX artifact')
    before = state_fingerprint(scene)
    original_camera = scene.camera; original_render = _render_state(scene)
    original_layers = _layer_state(scene)
    original_hide = [(ob,bool(ob.hide_render)) for ob in scene.objects]
    tree = scene.node_tree; original_nodes = set(tree.nodes)
    original_active_node = tree.nodes.active
    original_node_selection = [(node,bool(node.select)) for node in tree.nodes]
    original_links = [(link.from_socket,link.to_socket) for link in tree.links]
    sinks = [(node,bool(node.mute)) for node in tree.nodes if node.type=='OUTPUT_FILE']
    composites = [node for node in tree.nodes if node.type=='COMPOSITE']
    if len(composites)!=1: raise RuntimeError('FX capture expects the existing single main Composite output')
    composite = composites[0]
    incoming = [(link.from_socket,link.to_socket) for link in composite.inputs['Image'].links]
    composite_mute = bool(composite.mute)
    mask_proof = None; render_seconds = None; start = time.monotonic()
    try:
        for ob,_ in original_hide:
            ob.hide_render = ob.name not in visible_names and ob!=camera
        for node,_ in sinks: node.mute = True
        scene.camera = camera; scene.render.film_transparent = True
        settings = scene.render.image_settings
        settings.file_format = 'OPEN_EXR'; settings.color_mode = 'RGBA'; settings.color_depth = '32'
        settings.exr_codec = 'ZIP'; settings.color_management = 'OVERRIDE'
        settings.linear_colorspace_settings.name = 'Linear Rec.709'
        scene.render.filepath = str(path)
        raw = _new_named_node(tree, 'CompositorNodeRLayers', ' temporary raw FX Combined')
        raw.scene = scene; raw.layer = bpy.context.view_layer.name
        for link in list(composite.inputs['Image'].links): tree.links.remove(link)
        tree.links.new(raw.outputs['Image'],composite.inputs['Image']); composite.mute = False
        if names:
            mask_proof = money_occlusion.prepare_money_occlusion(scene,output,frame,names,shot='FX_'+shot)
        bpy.context.view_layer.update()
        render_start = time.monotonic(); bpy.ops.render.render(write_still=True)
        render_seconds = time.monotonic()-render_start
        if not path.is_file() or not path.stat().st_size:
            raise RuntimeError('GitHub Blender did not create native FX scene-linear RGBA')
        if mask_proof and not (output/mask_proof['file']).is_file():
            raise RuntimeError('Native FX render did not create its matching note-only Cryptomatte')
    finally:
        for ob,hidden in original_hide: ob.hide_render = hidden
        scene.camera = original_camera; scene.render.film_transparent = original_render['film_transparent']
        scene.render.filepath = original_render['filepath']
        settings = scene.render.image_settings; saved = original_render['format']
        for key in ('file_format','color_mode','color_depth','exr_codec','color_management'):
            setattr(settings,key,saved[key])
        settings.linear_colorspace_settings.name = saved['linear_colorspace']
        for node in list(tree.nodes):
            if node not in original_nodes: tree.nodes.remove(node)
        for link in list(composite.inputs['Image'].links): tree.links.remove(link)
        for a,b in incoming: tree.links.new(a,b)
        composite.mute = composite_mute
        tree.nodes.active = original_active_node
        for node,selected in original_node_selection: node.select = selected
        for node,muted in sinks: node.mute = muted
        for name,values in original_layers.items():
            layer = scene.view_layers[name]
            for key,value in values.items(): setattr(layer,key,value)
            layer.update()
        bpy.context.view_layer.update()
        after = state_fingerprint(scene)
        if before!=after:
            raise RuntimeError('FX capture failed to restore authored camera/visibility/compositor/render/world state: '
                               +json.dumps({'before':before,'after':after},sort_keys=True))
        if sorted((a.node.name,a.identifier,b.node.name,b.identifier) for a,b in original_links) != sorted(
                (l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in tree.links):
            raise RuntimeError('FX capture changed an original compositor link')
    image, image_record = _packed_image(scene,path,'V01_OWN_BLENDER_CURRENCY_FX_LINEAR_F%06d'%frame,
                                       linear=True,frame=frame,provenance=FX_PROVENANCE)
    image_record['file'] = str(path.relative_to(output))
    mask_image = None; mask_record = None; title_proof = None
    if mask_proof:
        mask_path = output/mask_proof['file']
        mask_image,mask_record = _packed_image(scene,mask_path,'V01_OWN_BLENDER_CURRENCY_NOTE_MASK_F%06d'%frame,
                linear=False,frame=frame,provenance=MASK_PROVENANCE)
        mask_record['file'] = mask_proof['file']
        algorithm = mask_proof['producer']
        title_proof = {**mask_proof,'enabled':bool(title_visible),'frame_zero_based':frame,'shot':shot,
            'object_index':1901,'object_names':list(names),'source_plan_id':plan_id,'source_commit':git_sha,
            'run_id':os.environ['GITHUB_RUN_ID'],'run_attempt':os.environ['GITHUB_RUN_ATTEMPT'],
            'width':scene.render.resolution_x,'height':scene.render.resolution_y,
            'samples':scene.cycles.samples,'source_camera':camera_record,
            'producer':producer_identity(),'cryptomatte_algorithm_producer':algorithm,
            'provenance':MASK_PROVENANCE,'additional_scene_renders':1,
            'mask_additional_renders_beyond_FX':0,'same_native_FX_render_as_RGBA':True,
            'FX_RGBA_sha256':image_record['sha256'],'mask_sha256_at_capture':mask_record['sha256'],
            'SOLD_excluded_from_selected_ids':True,'main_composite_binding_required':True,
            'status':'NATIVE_FX_MASK_CAPTURED_REQUIRES_MAIN_LINEAR_COMPOSITE_BINDING'}
    record = {'schema':SCHEMA,'enabled':True,'frame_zero_based':frame,'shot':shot,'producer':producer_identity(),
        'source_plan_id':plan_id,'source_commit':git_sha,'run_id':os.environ['GITHUB_RUN_ID'],
        'run_attempt':os.environ['GITHUB_RUN_ATTEMPT'],'source_camera':camera_record,
        'main_camera_preserved':_camera_state(original_camera),'RGBA':image_record,'note_mask':mask_record,
        'title_occlusion_setup':title_proof,'FX_object_names':sorted(visible_names),
        'state_before':before,'state_after':after,'capture_state_restored_exact':True,
        'capture_compositor':'Raw Combined to EXR32; independent note Cryptomatte branch only; no fade/glare/display bake',
        'glare_in_capture':False,'AgX_baked_into_capture':False,'white_field_in_capture':False,
        'additional_scene_renders':1,'render_seconds':round(render_seconds,4),
        'total_seconds':round(time.monotonic()-start,4),
        'expected_native_generated_images':[image.name]+([mask_image.name] if mask_image else []),
        'denoising_preserved':scene.cycles.use_denoising,
        'denoising_limit':'Separated renderer denoising and subpixel coverage can differ from a joint full-scene render; native edge/color QA is required.',
        'status':STATUS,'quality_pass':False,'motion_pass':False}
    for loaded in (image,mask_image):
        if loaded:
            loaded['source_plan_id']=plan_id; loaded['source_commit']=git_sha
            loaded['source_run_id']=os.environ['GITHUB_RUN_ID']; loaded['source_run_attempt']=os.environ['GITHUB_RUN_ATTEMPT']
    scene[CAPTURE_PROPERTY] = json.dumps(record,sort_keys=True)
    return record


def install_currency_composite(scene,frame,capture):
    """Insert premultiplied FX before existing fade/glare; hide only FX meshes.

    These are intentional persistent changes for the packed beauty scene.
    Temporary capture mutations were already restored and fingerprinted.
    """
    import bpy
    frame = _frame(frame); declaration = _read_declaration(scene,frame)
    if not declaration['enabled']:
        if capture.get('enabled'): raise RuntimeError('Empty source has a nonempty FX capture')
        return {'schema':SCHEMA,'enabled':False,'frame_zero_based':frame,'main_beauty_ready':True,
                'additional_scene_renders':0,'status':STATUS}
    if (scene.get(COMPOSITE_PROPERTY) or capture.get('schema')!=SCHEMA
            or capture.get('frame_zero_based')!=frame or not capture.get('capture_state_restored_exact')
            or not scene.get(CAPTURE_PROPERTY) or json.loads(scene[CAPTURE_PROPERTY])!=capture):
        raise RuntimeError('FX compositor requires the fresh matching restored native capture')
    if state_fingerprint(scene)!=capture['state_after']:
        raise RuntimeError('Authored scene changed between FX capture and installation')
    image = bpy.data.images.get(capture['RGBA']['name'])
    if (image is None or image.colorspace_settings.name!='Linear Rec.709' or image.alpha_mode!='PREMUL'
            or not image.is_float or not image.packed_file
            or hashlib.sha256(image.packed_file.data).hexdigest()!=capture['RGBA']['sha256']):
        raise RuntimeError('FX compositor image is not its exact packed scene-linear premultiplied RGBA')
    tree = scene.node_tree; fade = tree.nodes.get('Reference fade')
    if fade is None or fade.type!='EXPOSURE' or len(fade.inputs['Image'].links)!=1:
        raise RuntimeError('Expected the existing Reference fade beauty entry point')
    previous = fade.inputs['Image'].links[0]
    if previous.from_node.type!='R_LAYERS' or previous.from_socket.name!='Image':
        raise RuntimeError('Unexpected beauty entry chain; refusing a guessed FX insertion position')
    source = previous.from_socket
    original_links = {(l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in tree.links}
    removed = (previous.from_node.name,previous.from_socket.identifier,previous.to_node.name,previous.to_socket.identifier)
    image_node = _new_named_node(tree, 'CompositorNodeImage', ' packed linear RGBA')
    image_node.image = image
    over = _new_named_node(tree, 'CompositorNodeAlphaOver', ' premultiplied over main Combined')
    over.inputs[0].default_value = 1.; over.premul = 0.; over.use_premultiply = False
    tree.links.new(source,over.inputs[1]); tree.links.new(image_node.outputs['Image'],over.inputs[2])
    tree.links.new(over.outputs['Image'],fade.inputs['Image'])
    mask_node = None
    if capture['note_mask']:
        mask = bpy.data.images.get(capture['note_mask']['name'])
        if mask is None or not mask.packed_file or hashlib.sha256(mask.packed_file.data).hexdigest()!=capture['note_mask']['sha256']:
            raise RuntimeError('Packed note-only mask differs from the FX capture')
        mask_node = _new_named_node(tree, 'CompositorNodeImage', ' packed note mask for title finishing')
        mask_node.image = mask
        mask_node.label = 'DATA ONLY: native note Cryptomatte; consumed by the separate title finishing step'
    hidden = []
    for name in capture['FX_object_names']:
        ob = scene.objects.get(name)
        if ob is None or ob.hide_render:
            raise RuntimeError('FX geometry vanished or was hidden before main exclusion')
        ob.hide_render = True; hidden.append(name)
    after_links = {(l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in tree.links}
    expected_added = {(source.node.name,source.identifier,over.name,over.inputs[1].identifier),
        (image_node.name,image_node.outputs['Image'].identifier,over.name,over.inputs[2].identifier),
        (over.name,over.outputs['Image'].identifier,fade.name,fade.inputs['Image'].identifier)}
    if after_links != (original_links-{removed})|expected_added:
        raise RuntimeError('FX installation altered unrelated compositor links')
    if _camera_state(scene.camera)!=capture['main_camera_preserved']:
        raise RuntimeError('FX compositor changed the corrected main camera')
    if image.users<1 or (mask_node and mask_node.image.users<1):
        raise RuntimeError('Packed FX resources are not referenced by the saved native scene')
    result = {'schema':SCHEMA,'enabled':True,'frame_zero_based':frame,'producer':producer_identity(),
        'main_beauty_ready':True,'RGBA_sha256':capture['RGBA']['sha256'],
        'note_mask_sha256':capture['note_mask']['sha256'] if capture['note_mask'] else None,
        'main_camera':_camera_state(scene.camera),'FX_camera':capture['source_camera'],
        'hidden_from_main_beauty_only':hidden,'nodes':[image_node.name,over.name]+([mask_node.name] if mask_node else []),
        'new_beauty_order':'Main native Combined -> premultiplied FX AlphaOver -> unchanged Reference fade -> unchanged Glare -> Composite -> one AgX/display transform -> existing display fade -> title masked by FX note Cryptomatte',
        'alpha_equation_scene_linear':'C = C_FX_premultiplied + (1 - alpha_FX) * C_main',
        'premultiply_conversion':False,'display_images_composited':False,
        'SOLD_vs_notes':'Native FX geometry depth; SOLD before all notes',
        'title_mask':'Native note-only Cryptomatte16; combined FX alpha is never a title mask',
        'expected_native_generated_images':capture['expected_native_generated_images'],
        'capture_provenance_sha256':_hash(capture),'status':STATUS,'quality_pass':False,'motion_pass':False}
    scene[COMPOSITE_PROPERTY] = json.dumps(result,sort_keys=True)
    declaration.update({'main_beauty_ready':True,'requires_native_FX_capture':False,
                        'captured_RGBA_sha256':capture['RGBA']['sha256'],
                        'main_composite_binding_sha256':_hash(result)})
    scene[DECLARATION] = json.dumps(declaration,sort_keys=True)
    if capture['title_occlusion_setup']:
        scene['native_title_occlusion_producer'] = json.dumps(capture['title_occlusion_setup'],sort_keys=True)
    scene['native_snapshot_finishing'] = 'Packed native linear FX composite plus separate accurate16 note Cryptomatte title mask; verify exact capture/reopen provenance before beauty'
    return result
