"""Non-render native probes for the last R03 engine-base/center-kneel issues.

Changes below exist only in the throwaway Blender process. Production source is
not edited, and the report is geometric evidence rather than a visual approval.
"""
import bpy, hashlib, json, math, sys, time
from pathlib import Path
from types import SimpleNamespace
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'V2/foundation'), str(ROOT/'qa/r03')]
from build_v3 import build_shot, SOURCE_SNAPSHOT, film_actors
from silhouette_clearance import inspect_contours, environment_bvh, contour_part

def px(scene, point):
    q = world_to_camera_view(scene, scene.camera, Vector(point))
    return [q.x*1080, (1-q.y)*1920]

def nearest(scene, point, tree):
    point = Vector(point)
    q, normal, index, distance = tree[0].find_nearest(point)
    return {'distance_m': distance, 'surface': tree[1][index],
            'point_world': list(q), 'point_pixel': px(scene,q),
            'query_world': list(point), 'query_pixel': px(scene,point)}

def actual_points(scene):
    dep = bpy.context.evaluated_depsgraph_get()
    out = []
    for ob in scene.objects:
        if ob.type != 'CURVE' or ob.hide_render or not ob.get('authored_curve'):
            continue
        ev = ob.evaluated_get(dep); mesh = ev.to_mesh()
        out.append((ob.name, contour_part(ob.name), [ev.matrix_world@v.co for v in mesh.vertices]))
        ev.to_mesh_clear()
    return out

def base_intrusions(scene, base):
    inverse = base.matrix_world.inverted()
    low = Vector([min(v.co[i] for v in base.data.vertices) for i in range(3)])
    high = Vector([max(v.co[i] for v in base.data.vertices) for i in range(3)])
    rows = []
    for name, part, points in actual_points(scene):
        if part not in {'shoe_or_sole','leg'}:
            continue
        inside = [p for p in points if all(low[i] < (inverse@p)[i] < high[i] for i in range(3))]
        rows.append({'object': name, 'part': part, 'vertices': len(points),
                     'inside_unbeveled_base_bounds': len(inside)})
    return rows

def state_inspection(scene, frame, records, environment_objects):
    scene.frame_set(frame); bpy.context.view_layer.update()
    dep = bpy.context.evaluated_depsgraph_get(); tree = environment_bvh(environment_objects,dep)
    actor = records[frame][0]
    return {'frame':frame, 'grips':[nearest(scene,g,tree) for g in actor['grip_world_anchors']],
            'contours':inspect_contours(scene,environment_objects),
            'sole_anchor_world':actor['contact_world_anchor']}

started = time.monotonic()
scene, receipt = build_shot('S12',SimpleNamespace(samples=4,width=1080,height=1920))
records = {r['frame']:r['actors'] for r in receipt['actor_frame_records']}
engine = bpy.data.objects['V4 cleanup control engine']
side = bpy.data.objects['V4 cleanup control near_side_wheel']
base = bpy.data.objects['V2 near engine cast base']
machine_objects = list(engine.children_recursive)+list(side.children_recursive)
report = {'status':'UNAPPLIED_NATIVE_CANDIDATES_NOT_VISUAL_PASS','rendered':False,
          'blender_version':bpy.app.version_string,
          'source_hashes':{n:hashlib.sha256(v).hexdigest() for n,v in SOURCE_SNAPSHOT.items()}}
# Explicit dimensions make this comparison reproducible after production
# adopts the candidate; never shrink the already corrected base a second time.
for v in base.data.vertices:
    v.co = (math.copysign(1.65/2,v.co.x), math.copysign(1.45/2,v.co.y), math.copysign(.26/2,v.co.z))
base.location=(0,-.05,.31)
base.modifiers['Manufactured edge radius'].width=.05
bpy.context.view_layer.update()
report['engine_before'] = state_inspection(scene,299,records,machine_objects)
report['engine_before']['base_foot_intrusions'] = base_intrusions(scene,base)
report['engine_before']['base_local_position'] = list(base.location)
report['engine_before']['base_vertices'] = [list(v.co) for v in base.data.vertices]
for v in base.data.vertices:
    v.co = (math.copysign(1.45/2,v.co.x), math.copysign(1.18/2,v.co.y), math.copysign(.145/2,v.co.z))
base.location=(0,0,.2525)
base.modifiers['Manufactured edge radius'].width = .025
bpy.context.view_layer.update()
report['engine_candidate'] = state_inspection(scene,299,records,machine_objects)
report['engine_candidate']['base_foot_intrusions'] = base_intrusions(scene,base)
report['engine_candidate']['base_local_position'] = list(base.location)
report['engine_candidate']['base_vertices'] = [list(v.co) for v in base.data.vertices]
dep = bpy.context.evaluated_depsgraph_get(); ev = base.evaluated_get(dep); mesh=ev.to_mesh()
world=[ev.matrix_world@v.co for v in mesh.vertices];ev.to_mesh_clear()
report['engine_candidate']['base_world_bounds'] = [[min(p[i] for p in world),max(p[i] for p in world)] for i in range(3)]
report['engine_candidate']['source_box_definition'] = {'center':[2.25,8.85,.2525],'dimensions':[1.45,1.18,.145],'bevel':.025}
print('ENGINE_BASE',json.dumps({'before_parts':report['engine_before']['contours']['parts'],
      'after_parts':report['engine_candidate']['contours']['parts'],
      'grips_m':[x['distance_m'] for x in report['engine_candidate']['grips']]}),flush=True)

flywheel=bpy.data.objects['V4 cleanup control flywheel'];lathe=bpy.data.objects['V2 sourced rear machine group']
props=list(flywheel.children_recursive)+list(lathe.children_recursive)
report['center_before']=state_inspection(scene,314,records,props)
center_root=bpy.data.objects[records[314][0]['drawing_root']]
# Keep the baked file untouched. Only this throwaway in-memory state is freed
# from its location/scale keys so dependency evaluation cannot restore the old
# matrix after a candidate override.
center_root.animation_data_clear()
d = film_actors._SYSTEMS[scene.as_pointer()]['S12_KNEEL_CENTER'][0]
baseline_points=[p for _,_,points in actual_points(scene) for p in points]
baseline_pixels=[px(scene,p) for p in baseline_points]
baseline_bounds=[min(p[i] for p in baseline_pixels) for i in range(2)]+[max(p[i] for p in baseline_pixels) for i in range(2)]
report['center_candidates']=[]
for dy in [0,2,4,6,8,10,12]:
    for dx in [-10,-8,-6,-4,-2,0,2]:
        src,dst,offset,scale=film_actors._pose_placement(d,'S12_KNEEL_CENTER',314,{'offset_px':(dx,dy)})
        sole=d.root['sole_canvas_anchor']
        anchor=film_actors._remap_point(sole,src,dst,True)
        anchor=(anchor[0]+offset[0],anchor[1]+offset[1])
        depth=film_actors.ground_depth(scene,anchor,.005)
        d.root.matrix_world=film_actors._screen_matrix(d,scene.camera,scene,depth,src,dst,offset,scale)
        bpy.context.view_layer.update()
        grips=d.root['grip_canvas_anchors']
        row={'depth_m':depth,
             'grip_world_anchors':[list(d.root.matrix_world@Vector(((grips[i]-270)*d.unit,(480-grips[i+1])*d.unit,0))) for i in range(0,len(grips),2)],
             'construction_world_landmarks':film_actors.world_landmarks(d),
             'contact_world_anchor':list(d.root.matrix_world@Vector(((sole[0]-270)*d.unit,(480-sole[1])*d.unit,0)))}
        bpy.context.view_layer.update(); dep=bpy.context.evaluated_depsgraph_get()
        clearance=inspect_contours(scene,props,max_samples_per_curve=96)
        parts=clearance['parts']; critical=sum(parts.get(p,{}).get('occluded_samples',0) for p in ['head','leg','shoe_or_sole'])
        flytree=environment_bvh(list(flywheel.children_recursive),dep)
        points=actual_points(scene); allpoints=[p for _,_,pp in points for p in pp]
        projected=[px(scene,p) for p in allpoints]
        bounds=[min(p[i] for p in projected) for i in range(2)]+[max(p[i] for p in projected) for i in range(2)]
        actual_offset=[bounds[i]-baseline_bounds[i] for i in range(2)]
        if abs(actual_offset[0]-2*dx)>.1 or abs(actual_offset[1]-2*dy)>.1:
            raise RuntimeError('Evaluated contours did not follow the candidate root '+str((dx,dy,actual_offset)))
        candidate={'offset_canvas_px':[dx,dy],'depth_m':row['depth_m'],'grips':[nearest(scene,g,flytree) for g in row['grip_world_anchors']],
                   'joint_world':row['construction_world_landmarks'],'joint_pixels':{k:px(scene,p) for k,p in row['construction_world_landmarks'].items()},
                   'sole_anchor_world':row['contact_world_anchor'],'actual_art_min_z_m':min(p.z for p in allpoints),
                   'contours':clearance,'critical_occluded_samples':critical,
                   'actual_art_bounds_px':bounds,'actual_contour_offset_native_px':actual_offset,
                   'offset_native_px_magnitude':2*math.hypot(dx,dy)}
        report['center_candidates'].append(candidate)
ranked=sorted(report['center_candidates'],key=lambda r:(r['critical_occluded_samples'],r['offset_native_px_magnitude']))
report['center_top_candidates']=[{k:v for k,v in r.items() if k not in ['contours','joint_world']} for r in ranked[:12]]
report['source_unchanged_during_probe']=all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in report['source_hashes'].items())
report['elapsed_seconds']=time.monotonic()-started
path=ROOT/'qa/r03/last_batch_body_clearance_candidates.json';path.write_text(json.dumps(report,indent=2)+'\n')
print('CENTER_BEST',json.dumps([{'offset':r['offset_canvas_px'],'occluded':r['critical_occluded_samples'],
      'parts':r['contours']['parts'],'grip_gaps':[g['distance_m'] for g in r['grips']], 'depth':r['depth_m']} for r in ranked[:8]]),flush=True)
print('SAVED',path,'seconds',report['elapsed_seconds'],flush=True)
