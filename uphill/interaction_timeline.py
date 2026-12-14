"""Read the already-baked environment; never build, evaluate poses, or render."""
import hashlib
import json
from pathlib import Path

import bpy
from mathutils import Vector

from uphill.scene import shot_for

SCHEMA = 'uphill.interaction-timeline/v1'
OWNER = 'uphill.scene.evaluate'


def _vec(value):
    return [float(x) for x in value]


def _mat(value):
    return [float(x) for row in value for x in row]


def _bindings(ctx):
    """Actual named objects plus explicit samples of existing window surfaces."""
    cars, cabin = ctx['cars'], ctx['cabin']
    vehicles = {key:cars[key] for key in ('hero','pickup','skyline')}
    vehicles.update({'traffic_%02d'%i:root for i,root in enumerate(cars['traffic'],1)})
    moving = {root.name:(root,root,'vehicle_root') for root in vehicles.values()}
    anchors = {}

    def anchor(key, obj, vehicle, point=(0,0,0), basis='authored interaction empty'):
        anchors[key] = (obj,vehicle,Vector(point),basis)

    def controls(key, api):
        root = cars[key]
        wheel = api['steering']
        moving[wheel.name] = (wheel,root,'steering_control')
        for hand,obj in api['steering_grips'].items():
            anchor(key+'.steering.'+hand,obj,root)
        for role in ('driver','passenger'):
            for contact,obj in api[role].items():
                anchor(key+'.'+role+'.'+contact,obj,root)
        for edge,obj in api.get('driver_window',{}).items():
            anchor(key+'.driver_window.'+edge,obj,root)

    controls('hero',cabin)
    controls('pickup',cars['pickup_cabin'])
    controls('skyline',cars['skyline_cabin'])
    anchor('hero.gear.grip',cabin['gear_grip'],cars['hero'])
    moving[cabin['gear'].name] = (cabin['gear'],cars['hero'],'gear_control')
    for key,pedal in cabin['pedals'].items():
        foot = next(o for o in pedal.children if o.name=='Pedal.'+key+'.FootAnchor')
        anchor('hero.foot.'+key,foot,cars['hero'])
        moving[pedal.name] = (pedal,cars['hero'],'pedal_control')
    for wheel in cars['hero_wheels']:
        moving[wheel.name] = (wheel,cars['hero'],'road_wheel')
    for puff in ctx['smoke']:
        moving[puff.name] = (puff,None,'smoke_visibility_and_transform')
    # No new Empty or mesh: these targets explicitly reference the existing pane.
    for role,side in [('driver',1),('passenger',-1)]:
        pane = bpy.data.objects['Hero.Glass Front side '+str(side)]
        vertices = [v.co for v in pane.data.vertices]
        points = {'sill':(vertices[0]+vertices[3])*.5,'front':vertices[0],
                  'rear':vertices[3],'top':(vertices[1]+vertices[2])*.5}
        for edge,point in points.items():
            anchor('hero.'+role+'_window.'+edge,pane,cars['hero'],point,
                   'explicit mesh-local sample of existing glazed pane; not an Empty')
    return vehicles,moving,anchors


def export_interaction_timeline(ctx, destination, *, scene_receipt, source_commit, source_hashes):
    """Export all454 baked frames, restore the playhead, and return receipt data."""
    scene, camera = ctx['scene'], ctx['camera']
    if scene.get('actor_free') is not True:
        raise ValueError('Interaction handoff requires the actor-free environment')
    if (scene.frame_start,scene.frame_end)!=(1,454):
        raise ValueError('Expected the complete454-position environment')
    if not camera.animation_data or not camera.animation_data.action:
        raise ValueError('Call bake_timeline once before exporting interaction data')
    vehicles,moving,anchors = _bindings(ctx)
    contract_path = Path(__file__).with_name('REFERENCE_CONTRACT.json')
    contract = json.loads(contract_path.read_text())
    width = scene.render.resolution_x*scene.render.resolution_percentage//100
    height = scene.render.resolution_y*scene.render.resolution_percentage//100
    fps = scene.render.fps/scene.render.fps_base
    document = {
        'schema':SCHEMA,'source_commit':source_commit,'source_hashes':source_hashes,
        'scene':dict(scene_receipt),'source_reference_sha256':contract['source_sha256'],
        'reference_contract_sha256':hashlib.sha256(contract_path.read_bytes()).hexdigest(),
        'actor_free':True,'visual_status':'NOT_REVIEWED','frame_count':454,'fps':fps,
        'frame_origin':'F1=t0; time_seconds=(frame-1)/fps',
        'authoritative_transform_owner':OWNER,'bake_owner':'uphill.scene.bake_timeline',
        'export_method':'scene.frame_set replay of existing bake; no pose evaluation or render',
        'coordinates':{'units':'metres','world_up':'+Z','vehicle_forward':'-Y',
            'vehicle_left':'+X','matrices':'row-major4x4; multiply column vectors',
            'owner_local':'vehicle-root local, including each root scale',
            'parent_local':'actual source object parent local',
            'pixels':'native image; top-left origin; finishing optics not applied',
            'grip_labels':'API target labels, not assignments to an actor hand'},
        'vehicles':{key:{'object':root.name,'parent':root.parent.name if root.parent else None,
            'driver_side':root.get('driver_side'),'forward':'-Y'} for key,root in vehicles.items()},
        'dynamic_objects':{name:{'role':role,'owner':root.name if root else None}
            for name,(obj,root,role) in moving.items()},
        'anchors':{key:{'object':obj.name,'parent':obj.parent.name if obj.parent else None,
            'owner':root.name,'object_local_sample':_vec(point),'basis':basis,
            'contact_status':'potential surface target; no actor contact is asserted'}
            for key,(obj,root,point,basis) in anchors.items()},
        'objects':{obj.name:{'type':obj.type,'parent':obj.parent.name if obj.parent else None,
            'data':obj.data.name if obj.data else None,
            'materials':[slot.material.name if slot.material else None for slot in obj.material_slots]}
            for obj in sorted(scene.objects,key=lambda o:o.name)},
        'occlusion_basis':{'geometry':'the paired blend and its evaluated same-frame native geometry',
            'camera':camera.name,'resolution':[width,height],
            'pixel_aspect':[scene.render.pixel_aspect_x,scene.render.pixel_aspect_y],
            'materials':'Respect saved glazing transmission and smoke volume materials',
            'visibility':'Projected points and object bounds are not visibility or contact tests',
            'finish_owner':'uphill.finish.process_frame; apply the same per-frame finishing once',
            'depth_or_masks_exported':False},
        'control_evidence':{
            'gear':{'source_observed':contract['controls']['gear']['visible_action'],
                'inferred':'Lever angles, travel, late held pose and exact selected gear are not measured from source',
                'gear_index':None,'pose_owner':OWNER},
            'pedals':{'source_observed':'The source contains a footwell insert; source contract says partly inferred',
                'inferred':'All modeled travel amplitudes, depression/release timing and clutch engagement; no foot contact asserted',
                'condition_rule':'Read baked local X angle: zero is modeled rest, nonzero is modeled actuation',
                'pose_owner':OWNER},
            'queue_controls':{'source_observed':'Pickup open-window seating; R34 steering rim/hub and seat are visible',
                'inferred':'Native dimensions and fixed rest poses; no unobserved shifting or pedal action added'},
            'missing_queue_controls':{'pickup':['gear','pedals'],'skyline':['gear','pedals']}},
        'shots':contract['shots'],'frames':[],
    }
    original_frame,original_subframe = scene.frame_current,scene.frame_subframe
    previous_gear = None
    try:
        for frame in range(1,455):
            scene.frame_set(frame)
            depsgraph = bpy.context.evaluated_depsgraph_get()
            cam = camera.evaluated_get(depsgraph)
            view = cam.matrix_world.inverted()
            projection = cam.calc_matrix_camera(depsgraph,x=width,y=height,
                scale_x=scene.render.pixel_aspect_x,scale_y=scene.render.pixel_aspect_y)
            owners = {root.name:root.evaluated_get(depsgraph).matrix_world for root in vehicles.values()}
            record = {'frame':frame,'time_seconds':(frame-1)/fps,'shot':shot_for(frame)[3],
                'objects':{},'anchors':{},'camera':{'object':camera.name,'world_matrix':_mat(cam.matrix_world),
                    'view_matrix':_mat(view),'projection_matrix':_mat(projection),
                    'lens_mm':cam.data.lens,'clip_start':cam.data.clip_start,'clip_end':cam.data.clip_end,
                    'dof':{'enabled':cam.data.dof.use_dof,'focus_distance':cam.data.dof.focus_distance,
                           'fstop':cam.data.dof.aperture_fstop}}}
            for name,(obj,root,role) in moving.items():
                ev = obj.evaluated_get(depsgraph)
                record['objects'][name] = {'world_matrix':_mat(ev.matrix_world),
                    'owner_local_matrix':_mat(owners[root.name].inverted()@ev.matrix_world) if root else None,
                    'parent_local_matrix':_mat(ev.matrix_local),'hide_render':bool(ev.hide_render)}
            for key,(obj,root,point,basis) in anchors.items():
                ev = obj.evaluated_get(depsgraph)
                world = ev.matrix_world@point
                parent = obj.parent.evaluated_get(depsgraph) if obj.parent else None
                clip = projection@view@Vector((*world,1.))
                pixels = [(clip.x/clip.w*.5+.5)*width,(.5-clip.y/clip.w*.5)*height] if abs(clip.w)>1e-12 else None
                record['anchors'][key] = {'world':_vec(world),'owner_local':_vec(owners[root.name].inverted()@world),
                    'parent_local':_vec(parent.matrix_world.inverted()@world) if parent else _vec(world),
                    'native_pixel':pixels,'camera_depth_m':float(-(view@world).z)}
            gear = _vec(ctx['cabin']['gear'].evaluated_get(depsgraph).rotation_euler)
            record['control_conditions'] = {'gear':{'local_euler_radians':gear,'selected_gear':None,
                'pose_changed_since_previous_frame':previous_gear is not None and gear!=previous_gear,
                'source_view':'gear close-up' if record['shot']=='gear_closeup' else 'other shot',
                'evidence':'modeled pose; exact angle and gear selection inferred'},'pedals':{}}
            for key,pedal in ctx['cabin']['pedals'].items():
                angle = float(pedal.evaluated_get(depsgraph).rotation_euler.x)
                record['control_conditions']['pedals'][key] = {'local_x_radians':angle,
                    'condition':'modeled_rest' if abs(angle)<1e-8 else 'modeled_actuated','evidence':'inferred'}
            previous_gear = gear
            document['frames'].append(record)
    finally:
        scene.frame_set(original_frame,subframe=original_subframe)
    destination = Path(destination)
    destination.write_text(json.dumps(document,separators=(',',':'),allow_nan=False)+'\n')
    return {'schema':SCHEMA,'file':destination.name,'sha256':hashlib.sha256(destination.read_bytes()).hexdigest(),
            'frames':454,'anchors':len(anchors),'dynamic_objects':len(moving),'actor_free':True,
            'authoritative_transform_owner':OWNER,'visual_status':'NOT_REVIEWED'}
