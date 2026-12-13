"""Grounded compact gray traffic car for the actual S23 approach.

The locked CC0 hatchback replaces only the previously identified SUV. Its
native proportions, UVs, mesh faces and wheel pivots are retained. One uniform
world scale and a continuous ground path jointly fit the visible body and tire
contacts in F508/F515/F522/F530/F533. Scale is an inference under the frozen
camera, not a claim about the photographed vehicle's true size or make.

The five-door asset's generic front/side design remains a visual difference.
Actual GitHub F515/F530 and motion are required before ASSET_READY or a pass.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path


VERSION = 'V01_COMPACT_APPROACH_R01'
ASSET_ID = 'hatchback'
SOURCE_SHA256 = 'cda4c23764d292b6feb2e33e386da1cfdff3e2dee831eebb071d7b5c9f1f4009'
SOURCE_PAGE = 'https://tevy.dev/models/hatchback'
SOURCE_URL = 'https://tevy.dev/models/hatchback/v1/lod0.glb'
UNIFORM_SCALE = 1.1473435232618314
NATIVE_DIMENSIONS_M = (2.0299999713897705, 4.099363088607788, 1.4651199296116828)
# XY are in the existing city frame, with road contact Z=0. F500 is a
# continuation before the reliably visible F508 car, not a second reset.
POSE_KEYS = (
    (500,(-.305,-41.449,3.24908)),
    (508,(-1.10674,-34.56057,3.24908)),
    (515,(-1.80785,-28.53335,3.19950)),
    (522,(-2.55071,-23.22157,3.24083)),
    (530,(-2.97446,-15.01387,3.17697)),
    (533,(-3.32373,-12.60027,3.18195)),
)
SOURCE_WHEEL_CENTRES_M = {
    'wheel_FL':(.769999981,-1.220318437,.315999985),
    'wheel_FR':(-.769999981,-1.220318437,.315999985),
    'wheel_RL':(.769999981,1.379681587,.315999985),
    'wheel_RR':(-.769999981,1.379681587,.315999985),
}
SOURCE_WHEEL_RADIUS_M = .31599998474121094
PAINT_LINEAR = (.19,.205,.21,1.)


def _sample(frame):
    """Same shape-preserving cubic convention as the existing street path."""
    keys=POSE_KEYS
    if frame<=keys[0][0]:return keys[0][1]
    if frame>=keys[-1][0]:return keys[-1][1]
    index=next(i for i in range(len(keys)-1) if keys[i][0]<=frame<=keys[i+1][0])
    a,b=keys[index:index+2];duration=b[0]-a[0];t=(frame-a[0])/duration
    def slope(i,d):
        if i==0:return (keys[1][1][d]-keys[0][1][d])/(keys[1][0]-keys[0][0])
        if i==len(keys)-1:return (keys[-1][1][d]-keys[-2][1][d])/(keys[-1][0]-keys[-2][0])
        before=keys[i][0]-keys[i-1][0];after=keys[i+1][0]-keys[i][0]
        left=(keys[i][1][d]-keys[i-1][1][d])/before
        right=(keys[i+1][1][d]-keys[i][1][d])/after
        if left*right<=0:return 0.
        w1,w2=2*after+before,after+2*before
        return (w1+w2)/(w1/left+w2/right)
    return tuple((2*t**3-3*t*t+1)*a[1][d]+(t**3-2*t*t+t)*duration*slope(index,d)
        +(-2*t**3+3*t*t)*b[1][d]+(t**3-t*t)*duration*slope(index+1,d) for d in range(3))


def _wheel_world(name, frame):
    x,y,yaw=_sample(frame);px,py,pz=SOURCE_WHEEL_CENTRES_M[name]
    c,s=math.cos(yaw),math.sin(yaw)
    return (x+UNIFORM_SCALE*(c*px-s*py),y+UNIFORM_SCALE*(s*px+c*py),UNIFORM_SCALE*pz)


def approach_state(frame):
    """Pure absolute-frame pose and each tire's arc-length phase."""
    frame=float(frame)
    if not 500<=frame<=533:return None
    x,y,yaw=_sample(frame)
    before=_sample(max(500.,frame-.02));after=_sample(min(533.,frame+.02))
    heading=math.atan2(after[0]-before[0],-(after[1]-before[1]))
    steer=(heading-yaw+math.pi)%math.tau-math.pi
    steer=max(-.22,min(.22,steer))
    steps=max(1,int(math.ceil((frame-500)*8)))
    times=[500+(frame-500)*i/steps for i in range(steps+1)]
    wheels={}
    for name in SOURCE_WHEEL_CENTRES_M:
        points=[_wheel_world(name,t) for t in times]
        distance=sum(math.dist(a,b) for a,b in zip(points,points[1:]))
        wheels[name]={'centre_world_m':list(points[-1]),'travel_m':distance,
            'roll_about_car_positive_x_radians':distance/(SOURCE_WHEEL_RADIUS_M*UNIFORM_SCALE),
            'steer_about_car_z_radians':steer if name in {'wheel_FL','wheel_FR'} else 0.}
    return {'frame':frame,'location_m':[x,y,0.],'yaw_radians':yaw,
            'uniform_scale':UNIFORM_SCALE,'wheels':wheels,
            'native_dimensions_m':list(NATIVE_DIMENSIONS_M),
            'fitted_dimensions_m':[v*UNIFORM_SCALE for v in NATIVE_DIMENSIONS_M],
            'frame_range':[500,533],
            'status':'CANDIDATE_PENDING_NATIVE_F515_F530_AND_MOTION_QA'}


def _subtree(root):
    result=[root]
    for obj in result:result.extend(list(obj.children))
    return result


def _mesh_proof(objects, camera, scene):
    import numpy as np
    points=[];vertices=faces=0
    for obj in objects:
        if obj.type!='MESH' or obj.hide_render:continue
        values=np.empty(len(obj.data.vertices)*3,dtype=np.float32)
        obj.data.vertices.foreach_get('co',values)
        matrix=np.asarray(obj.matrix_world,dtype=float)
        points.append(values.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3])
        vertices+=len(obj.data.vertices);faces+=len(obj.data.polygons)
    points=np.concatenate(points)
    camera_inv=np.asarray(camera.matrix_world.inverted(),dtype=float)
    q=points@camera_inv[:3,:3].T+camera_inv[:3,3]
    frame=camera.data.view_frame(scene=scene)
    xs=[p.x/-p.z for p in frame];ys=[p.y/-p.z for p in frame]
    u=(q[:,0]/-q[:,2]-min(xs))/(max(xs)-min(xs))
    v=(max(ys)-q[:,1]/-q[:,2])/(max(ys)-min(ys))
    pixel=np.column_stack((u*1080.,v*1920.))
    return {'projected_full_mesh_bbox_px1080':[*pixel.min(axis=0).tolist(),*pixel.max(axis=0).tolist()],
            'bounds_world_m':[points.min(axis=0).tolist(),points.max(axis=0).tolist()],
            'mesh_vertices':vertices,'mesh_faces':faces,
            'bbox_does_not_subtract_scene_occlusion_or_smoke':True}


def refine_approaching_car(camera, frame):
    """Run once after city/traffic creation and the actual camera exists."""
    state=approach_state(frame)
    if state is None:return {'status':'SKIPPED_OUTSIDE_S23','scene_mutated':False,'frame':int(frame)}
    import bpy
    from mathutils import Vector,Quaternion
    from . import common as C
    scene=bpy.context.scene
    if any(obj.get('approach_car_refinement')==VERSION for obj in scene.objects):
        raise RuntimeError('Compact approach already applied')
    old=[obj for obj in scene.objects if obj.name.startswith('Sale distant approaching dark SUV')
         and obj.get('asset_id')=='suv' and obj.type=='EMPTY']
    if len(old)!=1:raise RuntimeError('Expected exactly one identified legacy S23 SUV root')
    retired=_subtree(old[0]);retired_set=set(retired)
    bpy.context.view_layer.update()
    preserved=[(obj,tuple(v for row in obj.matrix_world for v in row))
               for obj in scene.objects if obj not in retired_set]
    entry=C._entry(ASSET_ID);path=C.REPO/entry['path']
    actual_sha=hashlib.sha256(path.read_bytes()).hexdigest()
    if actual_sha!=SOURCE_SHA256 or entry['sha256']!=SOURCE_SHA256:
        raise RuntimeError('Hatchback source differs from the pinned reviewed CC0 asset')
    root,objects=C.import_asset(ASSET_ID,state['location_m'],scale=UNIFORM_SCALE,
                               yaw=state['yaw_radians'],name='Sale reference approaching gray hatchback')
    if max(abs(a-b) for a,b in zip(root['native_dimensions'],NATIVE_DIMENSIONS_M))>.025:
        raise RuntimeError('Hatchback import dimensions differ from decoded source inspection')
    root['approach_car_refinement']=VERSION
    root['reference_motion']='Source F508-F533 compact approach; grounded continuous absolute-frame path'
    root['world_scale_inference']='One uniform factor under the frozen S23 camera; no per-axis or per-frame resize'
    root['asset_ready']=False
    bpy.context.view_layer.update()
    inverse=root.matrix_world.inverted();copied={};wheel_records=[]
    wheel_objects={obj.name.split('.')[0]:obj for obj in objects
                   if obj.name.split('.')[0] in SOURCE_WHEEL_CENTRES_M}
    if len(wheel_objects)!=4:raise RuntimeError('Hatchback must retain all four original source wheel pivots')
    for name,wheel in wheel_objects.items():
        centre=inverse@wheel.matrix_world.translation
        if (centre-Vector(SOURCE_WHEEL_CENTRES_M[name])).length>.005:
            raise RuntimeError('Hatchback wheel pivot differs from the locked native source')
        relative=inverse.to_3x3()@wheel.matrix_world.to_3x3()
        axis=(relative@Vector((1,0,0))).normalized()
        if abs(axis.x)<.99:raise RuntimeError('Hatchback wheel local X is not its source transverse axle')
        sign=1. if axis.x>0 else -1.
        base=wheel.matrix_basis.to_quaternion()
        turn_axis=wheel.parent.matrix_world.to_3x3().inverted()@(root.matrix_world.to_3x3()@Vector((0,0,1)))
        turn=Quaternion(turn_axis.normalized(),state['wheels'][name]['steer_about_car_z_radians'])
        angle=state['wheels'][name]['roll_about_car_positive_x_radians']*sign
        wheel.rotation_mode='QUATERNION'
        wheel.rotation_quaternion=turn@base@Quaternion((1,0,0),angle)
        wheel_records.append({'source_pivot':name,'object':wheel.name,'local_axle_sign':sign,
            'native_car_local_centre_m':list(centre),'local_spin_radians':angle,**state['wheels'][name]})
    for obj in objects:
        if obj.type!='MESH':continue
        for slot in obj.material_slots:
            material=slot.material
            if not material or material.name.split('.')[0] not in {'paint','paint_body'}:continue
            if material not in copied:
                clone=material.copy();clone.name='Approaching compact gray paint'
                shader=clone.node_tree.nodes.get('Principled BSDF') if clone.use_nodes else None
                if shader is None:raise RuntimeError('Hatchback paint lacks its native Principled shader')
                for link in list(shader.inputs['Base Color'].links):clone.node_tree.links.remove(link)
                shader.inputs['Base Color'].default_value=PAINT_LINEAR
                shader.inputs['Roughness'].default_value=.30
                shader.inputs['Metallic'].default_value=.12
                if 'Coat Weight' in shader.inputs:shader.inputs['Coat Weight'].default_value=.45
                copied[material]=clone
            slot.link='OBJECT';slot.material=copied[material]
    retired_names=[obj.name for obj in retired]
    # Avoid a source-template cache pointing at removed objects if another
    # caller later requests the legacy asset within this same scene.
    cached=C._templates.get('suv')
    if cached and cached[0] in retired_set:C._templates.pop('suv')
    for obj in reversed(retired):
        mesh=obj.data if obj.type=='MESH' else None
        bpy.data.objects.remove(obj,do_unlink=True)
        if mesh and mesh.users==0:bpy.data.meshes.remove(mesh)
    bpy.context.view_layer.update()
    for obj,matrix in preserved:
        if tuple(v for row in obj.matrix_world for v in row)!=matrix:
            raise RuntimeError('Approach replacement changed another scene object transform')
    proof=_mesh_proof(objects,camera,scene)
    # The source faceted tires can have a sub-centimetre geometric gap after
    # rolling; their exact centre-to-road distance remains the source radius.
    if proof['bounds_world_m'][0][2]<-.005:
        raise RuntimeError('Approaching hatchback geometry penetrates the road')
    receipt={'schema':VERSION,'status':state['status'],
        'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'source_asset_id':ASSET_ID,'source_sha256':actual_sha,'source_page':SOURCE_PAGE,
        'license':'CC0-1.0','pinned_url':SOURCE_URL,'root_object':root.name,
        'state':state,'native_proof':proof,'native_wheel_pivots':wheel_records,
        'retired_legacy_object_ids':retired_names,'retired_legacy_asset':'suv',
        'preserved_other_object_pose_count':len(preserved),'uniform_native_mesh_proportions_preserved':True,
        'mesh_geometry_or_uv_edits':False,'source_images_used_as_reference_texture':False,
        'paint_linear_rgba':list(PAINT_LINEAR),'cloned_paint_materials':len(copied),
        'limits':['Generic five-door/front styling differs from the source compact car.',
                  'World scale and between-frame path are inferred under the unchanged camera.',
                  'Source F508 is partly cropped/occluded; F530-F533 lower tires are partly hidden by smoke.',
                  'Native render, packed reopen and actual approach motion remain required.']}
    root['approach_car_diagnostics_json']=json.dumps(receipt,sort_keys=True)
    return receipt
