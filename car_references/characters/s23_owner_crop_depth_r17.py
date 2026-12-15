"""S23 cropped rear owner bounded in front of the actual native pavement.

F500--501 retain their real visible-sole vertical support construction. From
F502 the source crops the soles while the camera magnifies the held drawing.
The old seller locator depth is not evidence for hidden feet at that position.
This read-only geometry bound preserves every source contour and its camera
projection, moving only the source-cropped actor toward the camera when needed.
It does not move the locator, pavement, camera, car or the buyer in the car.
"""
from __future__ import annotations
import math

SOURCE_SHA256='f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
POLICY='S23_SOURCE_CROPPED_OWNER_ACTUAL_PAVEMENT_BOUND_R17'
CROP_GUARD_Y=968.
MINIMUM_CLEARANCE_M=.005

def _scope(spec):
    frame=spec.get('placement_evidence',{}).get('frame')
    if (type(frame) is not int or not 502<=frame<=533
        or spec.get('source_sha256')!=SOURCE_SHA256
        or spec.get('drawing_id')!='owner_s23_rear_f502'
        or spec.get('reference_frame')!=502
        or spec.get('depth_policy')!=POLICY
        or spec.get('contact_binding_status')!='NO_VISIBLE_SURFACE_CONTACT'):
        raise ValueError('S23 crop bound requires its exact source-cropped owner scope')
    return frame

def prepare(scene,spec):
    import bpy
    from .native_candidate import _point
    from .contact_planes_r02 import _canvas_ray
    from .production_r03 import _anchor,_depth
    from ..video01.s24_metric_camera_r17 import _ground
    frame=_scope(spec);bpy.context.view_layer.update()
    stand=_anchor(scene,'seller_stand');origin=scene.camera.matrix_world.translation.copy()
    old_depth=_depth(scene,stand.matrix_world.translation)
    if not math.isfinite(old_depth) or old_depth<=0:raise RuntimeError('S23 retained seller guide is behind the actual camera')
    ground=_ground(scene)
    stand_height,stand_surface=ground['ray'](stand.matrix_world.translation.x,stand.matrix_world.translation.y)
    if abs(stand_height-stand.matrix_world.translation.z)>.003:
        raise RuntimeError('S23 retained seller guide lost its actual native walk support')
    placement=spec['measured_placement']
    left=max(0.,_point((-15.,750.),placement)[0]);right=min(540.,_point((145.,750.),placement)[0])
    if not left<right:raise RuntimeError('S23 source-cropped owner no longer has visible width')
    samples=[];limits=[]
    from ..video01.s24_metric_camera_r17 import SURFACES
    deps=bpy.context.evaluated_depsgraph_get()
    # Observe the actual first native pavement triangle along each camera ray.
    # A height fixed-point iteration can oscillate across a real curb edge;
    # direct triangle rays and a monotonically decreasing bound cannot do that.
    for i in range(17):
        x=left+(right-left)*i/16;ray=_canvas_ray(scene,(x,CROP_GUARD_Y))
        if ray.z>=-1.e-6:raise RuntimeError('S23 lower crop ray does not meet forward native pavement')
        hits=[]
        for name in SURFACES:
            mesh=scene.objects[name].evaluated_get(deps);inverse=mesh.matrix_world.inverted()
            ok,local,normal,polygon=mesh.ray_cast(inverse@origin,(inverse.to_3x3()@ray).normalized())
            if ok:
                point=mesh.matrix_world@local;hit_depth=_depth(scene,point)
                if hit_depth>0:hits.append((hit_depth,name,point,int(polygon)))
        if not hits:raise RuntimeError('S23 lower crop ray misses every actual native pavement triangle')
        hit_depth,surface,point,polygon=min(hits,key=lambda row:row[0])
        limit=hit_depth-MINIMUM_CLEARANCE_M/-ray.z
        limits.append(limit);samples.append({'canvas':[x,CROP_GUARD_Y],'actual_surface':surface,
            'actual_surface_polygon':polygon,'actual_ground_world_m':list(point),
            'world_ray_z_per_camera_depth_m':float(ray.z),'maximum_camera_depth_m':float(limit)})
    depth=min(old_depth,*limits)
    if not math.isfinite(depth) or depth<=0:raise RuntimeError('S23 source crop has no positive native depth interval')
    for iteration in range(5):
        next_depth=depth
        for sample in samples:
            ray=_canvas_ray(scene,sample['canvas']);p=origin+ray*depth;z,owner=ground['ray'](p.x,p.y)
            gap=p.z-z
            sample.update(actor_visibility_guard_world_m=list(p),actual_pavement_below=owner,vertical_clearance_m=float(gap))
            if gap<MINIMUM_CLEARANCE_M-1.e-6:
                next_depth=min(next_depth,(origin.z-z-MINIMUM_CLEARANCE_M)/-ray.z)
        if next_depth==depth:break
        depth=next_depth
    else:raise RuntimeError('S23 monotonically bounded cropped actor did not clear current native pavement')
    if any(r['vertical_clearance_m']<MINIMUM_CLEARANCE_M-1.e-6 for r in samples):
        raise RuntimeError('S23 bounded lower crop still intersects actual native pavement')
    return {'schema':'S23_CROPPED_OWNER_PAVEMENT_DEPTH_R17','frame':frame,'actor_depth_m':float(depth),
            'retained_seller_guide':stand.name,'retained_seller_guide_world_m':list(stand.matrix_world.translation),
            'old_stand_camera_depth_m':float(old_depth),'uniform_camera_depth_ratio':float(depth/old_depth),
            'actual_pavement_sha256':ground['sha256'],'crop_guard_y_canvas':CROP_GUARD_Y,
            'minimum_clearance_m':MINIMUM_CLEARANCE_M,'visibility_samples':samples,
            'source_projection_contours_palette_and_expression_unchanged':True,
            'source_lower_crop_is_editorial_not_observed_hidden_foot_contact':True,
            'environment_camera_car_and_buyer_moved':False,'hidden_foot_or_gait_contact_claimed':False,
            'native_visual_pass':False,'native_motion_pass':False,'whole_shot_acceptance':False}

def verify_geometry(scene,drawing,spec):
    import bpy
    from ..video01.s24_metric_camera_r17 import _ground
    _scope(spec);bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get();ground=_ground(scene)
    camera=scene.camera;inverse=camera.matrix_world.inverted();corners=camera.data.view_frame(scene=scene)
    xmin,xmax=min(p.x/-p.z for p in corners),max(p.x/-p.z for p in corners)
    ymin,ymax=min(p.y/-p.z for p in corners),max(p.y/-p.z for p in corners)
    records=[];minimum=float('inf');samples=0
    for obj in drawing.layers:
        if obj.hide_render:continue
        ev=obj.evaluated_get(deps);mesh=ev.to_mesh()
        try:
            points=[ev.matrix_world@v.co for v in mesh.vertices]
            visible=[]
            for point in points:
                local=inverse@point
                if local.z>=0 or not (xmin<=local.x/-local.z<=xmax and ymin<=local.y/-local.z<=ymax):continue
                height,surface=ground['ray'](point.x,point.y);gap=float(point.z-height)
                visible.append(gap);samples+=1;minimum=min(minimum,gap)
            if visible:
                records.append({'object':obj.name,'part':obj.get('character_part'),'visible_native_vertices':len(visible),'minimum_actual_pavement_clearance_m':min(visible)})
                if min(visible)<.001:raise RuntimeError('S23 visible native actor geometry intersects actual pavement: '+obj.name)
        finally:ev.to_mesh_clear()
    if not samples:raise RuntimeError('S23 cropped owner has no native visible geometry')
    return {'schema':'S23_VISIBLE_NATIVE_OWNER_PAVEMENT_GUARD_R17','frame':_scope(spec),
            'actual_visible_native_vertices':samples,'minimum_actual_pavement_clearance_m':minimum,
            'objects':records,'all_source_visible_native_geometry_above_pavement':True,
            'source_image_mask_or_ground_occluder_added':False,'hidden_sole_contact_claimed':False,
            'image_round_pass':False,'motion_round_pass':False}
