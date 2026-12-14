"""Native diagnostic: one S24 camera and three fixed inferred hardware groups.

Called after the ordinary environment/cash build, before source actor and
explicit atmosphere/debris bridges. No other debris or common city geometry
is moved here. Licensed airborne parts use the separate rigid basis API;
their contact proof belongs to their bridge. The shared core binds either
an explicit diagnostic or a fresh ordinary R22 candidate before mutation.
Neither mode changes the historical R17 context FAIL or claims acceptance.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import math
import os
from pathlib import Path

from . import s24_camera_basis_r18 as basis
from . import s24_metric_camera_r17 as previous

SCHEMA = 'V01_S24_SINGLE_CAMERA_STATIC_HARDWARE_R18_DIAGNOSTIC'
DECLARATION = 's24_single_camera_r18_json'
HARDWARE = 'S24 rectangular grounded supports'
LENSES = tuple('S24 signal '+color+' '+part
               for color in ('red','dim_warm','unlit') for part in ('hood','lens'))
GROUND_NAMES = (*previous.SURFACES,'Sale opposite sidewalk','Sale opposite curb','Sale cross street')
CONTEXT_PIN = '91bc34750b2fe01f78e9887e2672eb7ac7e5334b4186742081f281ce63215446'
PREVIOUS_PIN = 'c54dd6793d966708c3cb2845f4486e570d27be913502504b71063109926c00a1'
BASIS_PIN = 'ed1ad4fb548a7f2a3274d0405e3445c77c3b97853cd7d04eedab18cacc9271cf'
TOLERANCE = 2e-6


def _sha(value):
    return previous._sha(value)


def _runtime():
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('Single S24 native camera/context executes only in GitHub Blender')


def provenance():
    from . import reaction_world_details as context
    result = basis.verify_source()
    for module,pin in ((context,CONTEXT_PIN),(previous,PREVIOUS_PIN),(basis,BASIS_PIN)):
        actual = hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest()
        if actual != pin:
            raise RuntimeError('Single S24 camera dependency changed: '+Path(module.__file__).name)
        result[Path(module.__file__).name] = actual
    return result


def _ground(scene):
    """Actual unchanged structural surfaces, including the opposite sidewalk."""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    points,faces,owners,records = [],[],[],[]
    for name in GROUND_NAMES:
        obj = scene.objects.get(name)
        if obj is None or obj.type != 'MESH' or obj.hide_render:
            raise RuntimeError('Missing actual S24 hardware support: '+name)
        ev = obj.evaluated_get(deps);mesh = ev.to_mesh()
        try:
            vertices = [ev.matrix_world@v.co for v in mesh.vertices]
            local_faces = [tuple(p.vertices) for p in mesh.polygons]
            records.append({'name':name,'vertices':[list(v) for v in vertices],
                            'faces':local_faces,'matrix_world':previous._matrix(obj)})
            offset = len(points);points.extend(vertices)
            faces.extend(tuple(offset+i for i in p) for p in local_faces)
            owners.extend([name]*len(local_faces))
        finally:
            ev.to_mesh_clear()
    tree = BVHTree.FromPolygons(points,faces,all_triangles=False)
    top = max(p.z for p in points)+2.;bottom = min(p.z for p in points)-2.
    def ray(x,y):
        point,normal,index,_ = tree.ray_cast(Vector((x,y,top)),Vector((0,0,-1)),top-bottom)
        if point is None or normal.z < .25:
            raise RuntimeError('No upward actual ground under S24 hardware footprint')
        return float(point.z),owners[index]
    return {'ray':ray,'sha256':_sha(records),'names':list(GROUND_NAMES)}


def _object_state(obj):
    from .tire_surface_r15 import geometry_signature,material_signature
    if any(m.type != 'BEVEL' for m in obj.modifiers):
        raise RuntimeError('Unexpected modifier on owned static S24 hardware: '+obj.name)
    return {'matrix_world':previous._matrix(obj),'geometry_sha256':geometry_signature(obj.data),
            'materials':[None if s.material is None else [s.material.name,material_signature(s.material)]
                         for s in obj.material_slots],
            'hide_render':bool(obj.hide_render),'parent':obj.parent.name if obj.parent else None,
            'modifiers':[[m.name,m.type,float(m.width),int(m.segments),bool(m.show_render),bool(m.show_viewport)]
                         for m in obj.modifiers]}


def _footprint(vertices,index):
    """Ring inside the real plinth, outside its post and bevel edge."""
    block = vertices[index*8:(index+1)*8]
    center = sum(block[:4],block[0]*0.)/4.
    a = (block[1]-block[0])*.43;b = (block[3]-block[0])*.43
    return [center+a*x+b*y for x,y in ((-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1))]


def _hardware_support(scene,obj,ground):
    """Verify actual evaluated closed plinths contain their ground interface."""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    vertices = [obj.matrix_world@v.co for v in obj.data.vertices]
    deps = bpy.context.evaluated_depsgraph_get();ev = obj.evaluated_get(deps);mesh = ev.to_mesh()
    try:
        evaluated = [ev.matrix_world@v.co for v in mesh.vertices]
        tree = BVHTree.FromPolygons(evaluated,[tuple(p.vertices) for p in mesh.polygons],all_triangles=False)
    finally:
        ev.to_mesh_clear()
    report = {}
    for family,index in (('mast',1),('opposite_signal_post',5),('right_light',9)):
        probes = []
        for point in _footprint(vertices,index):
            height,surface = ground['ray'](point.x,point.y)
            origin = Vector((point.x,point.y,height+.00001))
            up,un,_,ud = tree.ray_cast(origin,Vector((0,0,1)),20.)
            down,dn,_,dd = tree.ray_cast(origin,Vector((0,0,-1)),20.)
            if (up is None or down is None or un.z < .9 or dn.z > -.9
                    or not 0. <= dd <= .5 or up.z <= height or down.z > height+.000025):
                raise RuntimeError('Actual S24 plinth does not meet the actual native support: '+family)
            probes.append({'xy':[float(point.x),float(point.y)],'surface':surface,'ground_z':height,
                           'actual_native_lower_z':float(down.z),'actual_native_upper_z':float(up.z),
                           'lower_surface_gap_m':float(down.z-height)})
        report[family] = {'actual_evaluated_mesh_raycast':True,'probes':probes,
                          'ground_contact_or_embedded_foundation':True}
    return report


def _rebuild_hardware(scene,ground):
    import bpy
    from mathutils import Matrix,Vector
    from .tire_surface_r15 import geometry_signature
    obj = scene.objects.get(HARDWARE)
    if (obj is None or obj.type != 'MESH' or obj.parent or obj.hide_render
            or len(obj.constraints) or len(obj.data.vertices) != 96 or len(obj.data.polygons) != 72
            or obj.get('closed_box_count') != 12
            or previous._matrix_error(previous._matrix(obj),Matrix.Identity(4)) > TOLERANCE):
        raise RuntimeError('Single S24 camera requires the exact twelve-solid hardware recipe')
    if any(tuple(p.vertices) != tuple(8*(i//6)+v for v in
           ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))[i%6])
           for i,p in enumerate(obj.data.polygons)):
        raise RuntimeError('S24 hardware box topology differs from the pinned authored recipe')
    old_state = _object_state(obj);source_mesh = obj.data;source_hash = geometry_signature(source_mesh)
    matrices = {'mast':Matrix(basis.grounded_similarity_matrix(0.)),
                'signal':Matrix(basis.grounded_similarity_matrix(.14)),
                'right_light':Matrix(basis.grounded_similarity_matrix(.14))}
    vertices = []
    for i,v in enumerate(source_mesh.vertices):
        group = 'mast' if i//8 < 3 else 'signal' if i//8 < 8 else 'right_light'
        vertices.append(matrices[group]@v.co)
    # The projected mast moves across the old curb. Rebuild its closed plinth
    # against actual native terrain; never lift or translate the shared road.
    footprint = _footprint(vertices,1)
    ground_values = [ground['ray'](p.x,p.y)[0] for p in footprint]
    post_bottom = max(ground_values)
    old_thickness = vertices[12].z-vertices[8].z
    foundation_bottom = min(ground_values)-.02
    foundation_top = post_bottom+old_thickness
    for i in range(4):vertices[i].z = post_bottom
    for i in range(8,12):vertices[i].z = foundation_bottom
    for i in range(12,16):vertices[i].z = foundation_top
    mesh = source_mesh.copy();mesh.name = source_mesh.name+' R18 fixed support calibration'
    for v,p in zip(mesh.vertices,vertices):v.co = p
    mesh.update();obj.data = mesh
    obj['s24_r18_static_hardware'] = True
    if geometry_signature(source_mesh) != source_hash:
        raise RuntimeError('Single S24 calibration mutated the original hardware datablock')
    lens_before = {};lens_after = {}
    for name in LENSES:
        lens = scene.objects.get(name)
        if lens is None or lens.type != 'MESH' or lens.parent or len(lens.constraints):
            raise RuntimeError('Missing original S24 signal lens/hood identity: '+name)
        lens_before[name] = _object_state(lens)
        lens.matrix_world = matrices['signal']@lens.matrix_world
    bpy.context.view_layer.update()
    for name in LENSES:
        lens_after[name] = _object_state(scene.objects[name])
        if any(lens_before[name][k] != lens_after[name][k] for k in lens_before[name] if k != 'matrix_world'):
            raise RuntimeError('S24 signal mapping changed geometry/material/visibility')
    state = _object_state(obj)
    if old_state['materials'] != state['materials'] or old_state['modifiers'] != state['modifiers']:
        raise RuntimeError('S24 hardware calibration changed its shaders or bevel')
    support = _hardware_support(scene,obj,ground)
    return {'hardware_before':old_state,'hardware_after':state,'original_datablock_unchanged':True,
            'signal_before':lens_before,'signal_after':lens_after,
            'group_matrices':{k:[list(row) for row in m] for k,m in matrices.items()},
            'metric_scale_percent':{'mast':100.*((basis.NEW_CAMERA[2])/(basis.OLD_CAMERA[2])-1.),
                                     'signal':100.*(basis.SELLER_SIMILARITY-1.),
                                     'right_light':100.*(basis.SELLER_SIMILARITY-1.)},
            'mast_base_rebuild':{'post_bottom_z':post_bottom,'foundation_bottom_z':foundation_bottom,
                                 'foundation_top_z':foundation_top,'intentional_burial_below_minimum_support_m':.02,
                                 'visible_upper_mast_and_arm_keep_calibrated_projection':True},
            'support':support,'single_fixed_world_recipe_for_all534_622':True,
            'shared_road_sidewalk_curb_unchanged':True,'source_context_pass':False}


def _apply(scene,result,frame,mode,request=None):
    """One native geometry core, with execution authority fixed before mutation."""
    from car_references.infra import s24_execution_mode_r22 as execution
    _runtime();frame = basis._frame(frame)
    if (frame != int(frame) or result.get('shot_id') != 'V01_S24'
            or int(result.get('frame',frame)) != frame or scene.get(DECLARATION)
            or scene.get('s24_metric_camera_r17_json') or result.get('character_method_canary')
            or result.get('actor_content_included')):
        raise RuntimeError('Single S24 camera requires one clean same-frame environment before actor build')
    frame = int(frame);pins = provenance()
    execution.begin(scene,result,frame,mode,request=request)
    native_schema = execution.schema(SCHEMA,mode)
    import bpy
    from mathutils import Matrix,Vector
    bpy.context.view_layer.update();camera = scene.camera
    old_camera = previous._camera_state(camera);expected = basis.source_camera.camera_pose(frame)
    if (camera.parent or max(abs(a-b) for a,b in zip(camera.location,basis.OLD_CAMERA)) > TOLERANCE
            or abs(camera.data.lens-expected['lens']) > 1e-4
            or camera.data.sensor_fit != 'VERTICAL' or abs(camera.data.sensor_height-36.) > TOLERANCE
            or max(abs(camera.data.shift_x),abs(camera.data.shift_y)) > 1e-8):
        raise RuntimeError('Single S24 camera did not inherit the frozen ordinary camera')
    old_direction = (Vector(expected['target'])-Vector(expected['location'])).normalized()
    if ((camera.matrix_world.to_3x3()@Vector((0,0,-1)))-old_direction).length > TOLERANCE:
        raise RuntimeError('Single S24 camera inherited a different optical direction')
    stands = [o for o in scene.objects if o.get('interaction_id') == 'seller_reaction_stand']
    cash = scene.objects.get('V01_S24_SELLER_CASH_ROOT')
    if len(stands) != 1 or cash is None:
        raise RuntimeError('Single S24 camera requires the existing seller guide and cash')
    stand = stands[0];family = [cash,*cash.children_recursive]
    if abs(stand.matrix_world.translation.z-basis.SELLER_PLANE_Z) > TOLERANCE:
        raise RuntimeError('Seller support plane differs from the declared registration')
    cash_before = previous._mesh_states(family)
    owned = {camera.name,stand.name,HARDWARE,*LENSES,*[o.name for o in family],
             *[o.name for o in camera.children_recursive]}
    protected = {o.name:previous._matrix(o) for o in scene.objects if o.name not in owned}
    camera_children = {o.name:[list(row) for row in o.matrix_local] for o in camera.children_recursive}
    samples = [(stand.name,Vector((0,0,0)))]
    samples.extend((o.name,Vector(p)) for o in family if o.type == 'MESH' for p in o.bound_box)
    before_pixels = [previous._project(scene,camera,scene.objects[name].matrix_world@p) for name,p in samples]
    stand_before = previous._matrix(stand);cash_root_before = previous._matrix(cash)
    inherited_cash = json.loads(cash.get('seller_cash_diagnostics_json','{}'))
    ground = _ground(scene)
    hardware = _rebuild_hardware(scene,ground)
    camera.matrix_world = Matrix(basis.rigid_matrix())@camera.matrix_world
    similarity = Matrix(basis.grounded_similarity_matrix(basis.SELLER_PLANE_Z))
    stand.matrix_world = similarity@stand.matrix_world
    cash.matrix_world = similarity@cash.matrix_world
    bpy.context.view_layer.update()
    cash_after = previous._mesh_states(family)
    guard = previous._require_mesh_states(cash_before,cash_after,'r18_seller_cash_static_registration')
    if any(name not in scene.objects or previous._matrix_error(m,previous._matrix(scene.objects[name])) > TOLERANCE
           for name,m in protected.items()):
        raise RuntimeError('Camera helper moved another world/debris object before its separate bridge')
    if any(previous._matrix_error(m,[list(row) for row in scene.objects[name].matrix_local]) > TOLERANCE
           for name,m in camera_children.items()):
        raise RuntimeError('Camera helper double-transformed an existing parented overlay')
    after_pixels = [previous._project(scene,camera,scene.objects[name].matrix_world@p) for name,p in samples]
    projection_error = max(math.dist(a,b) for a,b in zip(before_pixels,after_pixels))
    if projection_error > .025:
        raise RuntimeError('Single S24 seller/cash source registration changed')
    support_z,surface = ground['ray'](stand.matrix_world.translation.x,stand.matrix_world.translation.y)
    gap = float(stand.matrix_world.translation.z-support_z)
    if abs(gap) > .0001:
        raise RuntimeError('Single S24 seller guide is not on the actual sidewalk')
    after_camera = previous._camera_state(camera)
    if {k:v for k,v in old_camera.items() if k != 'matrix_world'} != {k:v for k,v in after_camera.items() if k != 'matrix_world'}:
        raise RuntimeError('Single S24 camera changed focal track, sensor, shift or DOF')
    cash_record = deepcopy(inherited_cash)
    cash_record.update({'r18_inherited_construction':inherited_cash,
        'r18_grounded_uniform_similarity':basis.SELLER_SIMILARITY,
        'r18_metric_scale_change_percent':100.*(basis.SELLER_SIMILARITY-1.),
        'world_pose':list(cash.matrix_world.translation),
        'obverse_normal_world':list(cash.matrix_world.to_quaternion()@Vector((0,1,0))),
        'uniform_editorial_scene_scale':inherited_cash.get('uniform_editorial_scene_scale',1.)*basis.SELLER_SIMILARITY,
        'source_geometry_uv_and_materials_reused':True,'metric_body_support_validated':False,
        'whole_hand_collision_pass':False})
    for obj in family:
        semantic = obj.get('interaction_id') or obj.get('object_id')
        if semantic == 'seller_cash_grip_left':
            cash_record['cash_pinch_world_m'] = list(obj.matrix_world.translation)
            pixel = previous._project(scene,camera,obj.matrix_world.translation)
            cash_record['pinch_projection_error_canvas_px'] = math.dist(
                [v/2. for v in pixel],cash_record['cash_pinch_canvas_540x960'])
    for name,row in cash_record.get('anchors',{}).items():
        matches = [o for o in family if (o.get('interaction_id') or o.get('object_id')) == name]
        if len(matches) == 1:
            row['position_world'] = list(matches[0].matrix_world.translation)
            row['matrix_world'] = previous._matrix(matches[0])
    cash_record['surface_clearance_behind_fingers_m'] = None
    cash_record['r18_contact_clearance_note'] = 'Actor must remeasure actual cash-to-hand clearance after this explicit5.263665% uniform metric registration.'
    cash['seller_cash_diagnostics_json'] = json.dumps(cash_record,sort_keys=True)
    result['seller_cash_bundle'] = cash_record
    previous._interaction_records(scene,result,{stand.name,*[o.name for o in family]})
    result['camera'] = {'location':list(camera.location),'rotation_euler':list(camera.rotation_euler),
        'rotation_mode':camera.rotation_mode,'rotation_quaternion':None,'lens_mm':float(camera.data.lens),
        'sensor_fit':camera.data.sensor_fit,'sensor_height_mm':float(camera.data.sensor_height),
        'shift_x':0.,'shift_y':0.,'local_optical_axis_roll_radians':0.,'calibration':native_schema}
    result['reaction_camera_refinement'] = basis.contract(frame)
    state = {'schema':native_schema,'frame_zero_based':frame,'provenance':pins,
        **execution.state_fields(scene,frame,mode),
        'retained_basis_contract_is_historical_math_provenance':True,
        'camera_before':old_camera,'camera_after':after_camera,'basis':basis.contract(frame),
        'ground_sha256':ground['sha256'],'ground_names':ground['names'],'hardware':hardware,
        'stand_object':stand.name,'stand_before':stand_before,'stand_after':previous._matrix(stand),
        'cash_object':cash.name,'cash_root_before':cash_root_before,'cash_root_after':previous._matrix(cash),
        'cash_family_world_matrices':{o.name:previous._matrix(o) for o in family},
        'cash_meshes':cash_after,'cash_mesh_preservation':guard,
        'seller_guide_gap_m':gap,'seller_support_surface':surface,
        'seller_cash_maximum_registration_error_px1080':projection_error,
        'other_objects_unchanged_at_camera_helper_application':True,
        'other_object_matrix_count':len(protected),'other_object_matrix_sha256':_sha(protected),
        'separate_debris_atmosphere_bridges_required':True,
        'original_context_holdout_status':'FAIL_BACKGROUND_CONTEXT_STILL_SHIFTS_DO_NOT_PROMOTE',
        'new_context_calibration_pass':False,'ordinary_activation':mode == execution.ORDINARY,
        'native_visual_pass':False,'motion_pass':False,'actor_anatomy_or_foot_contact_pass':False}
    state['state_sha256'] = _sha(state)
    scene[DECLARATION] = json.dumps(state,sort_keys=True,separators=(',',':'),allow_nan=False)
    if mode == execution.DIAGNOSTIC:
        scene['pose_diagnostic_only'] = True;result['pose_diagnostic_only'] = True
    execution.complete(scene,frame,mode,'camera',state['state_sha256'])
    result['s24_single_camera_r18'] = state
    result['s24_single_camera_r18_before_save'] = verify_scene(scene,required=True,mode=mode)
    return state


def apply_canary(scene,result,frame):
    from car_references.infra.s24_execution_mode_r22 import DIAGNOSTIC
    return _apply(scene,result,frame,DIAGNOSTIC)


def apply_production(scene,result,frame,request):
    from car_references.infra.s24_execution_mode_r22 import ORDINARY
    return _apply(scene,result,frame,ORDINARY,request=request)


def verify_scene(scene,required=False,*,mode=None):
    """Owned camera/hardware/cash and actual support survive native reopen."""
    _runtime()
    if not scene.get(DECLARATION):
        if required:raise RuntimeError('Missing single S24 camera diagnostic declaration')
        return None
    provenance();state = json.loads(scene[DECLARATION]);digest = state.pop('state_sha256')
    if _sha(state) != digest:
        raise RuntimeError('Single S24 saved declaration identity changed')
    from car_references.infra import s24_execution_mode_r22 as execution
    mode = execution.verify_state(scene,state['frame_zero_based'],state,digest,'camera',SCHEMA,mode)
    current = previous._camera_state(scene.camera);expected = state['camera_after']
    if (previous._matrix_error(current['matrix_world'],expected['matrix_world']) > TOLERANCE
            or {k:v for k,v in current.items() if k != 'matrix_world'} != {k:v for k,v in expected.items() if k != 'matrix_world'}):
        raise RuntimeError('Single S24 camera changed before beauty or after reopen')
    ground = _ground(scene)
    if ground['sha256'] != state['ground_sha256']:
        raise RuntimeError('Single S24 shared structural ground changed')
    for name,expected in {HARDWARE:state['hardware']['hardware_after'],**state['hardware']['signal_after']}.items():
        obj = scene.objects.get(name)
        if obj is None or _object_state(obj) != expected:
            raise RuntimeError('Single S24 owned hardware geometry/material/pose changed: '+name)
    stand = scene.objects.get(state['stand_object']);cash = scene.objects.get(state['cash_object'])
    if stand is None or cash is None:
        raise RuntimeError('Single S24 registered seller/cash identity disappeared')
    if (previous._matrix_error(previous._matrix(stand),state['stand_after']) > TOLERANCE
            or previous._matrix_error(previous._matrix(cash),state['cash_root_after']) > TOLERANCE):
        raise RuntimeError('Single S24 registered seller/cash root changed')
    previous._require_mesh_states(state['cash_meshes'],previous._mesh_states([cash,*cash.children_recursive]),'r18_saved_cash_verification')
    if any(name not in scene.objects or previous._matrix_error(matrix,previous._matrix(scene.objects[name])) > TOLERANCE
           for name,matrix in state['cash_family_world_matrices'].items()):
        raise RuntimeError('Single S24 registered cash interaction/empty or mesh moved')
    z,surface = ground['ray'](stand.matrix_world.translation.x,stand.matrix_world.translation.y)
    gap = float(stand.matrix_world.translation.z-z)
    if abs(gap) > .0001 or surface != state['seller_support_surface']:
        raise RuntimeError('Single S24 registered seller lost its actual support')
    support = _hardware_support(scene,scene.objects[HARDWARE],ground)
    return {'schema':execution.schema(SCHEMA,mode),'frame_zero_based':state['frame_zero_based'],'state_sha256':digest,
            'execution_mode':mode,'execution_identity_sha256':state['execution_identity_sha256'],
            'ground_sha256':ground['sha256'],'hardware_support':support,
            'seller_guide_gap_m':gap,'seller_cash_geometry_authored_data_preserved':True,
            'old_context_numeric_FAIL_retained':True,'new_context_visual_pass':False,
            'ordinary_activation':mode == execution.ORDINARY,'motion_pass':False,'feet_or_skeleton_pass':False}
