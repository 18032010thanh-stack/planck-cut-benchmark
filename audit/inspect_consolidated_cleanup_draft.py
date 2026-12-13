"""One final non-render check of the consolidated local cleanup corrections.

Counts concern sampled native geometry, never screen pixel area or visual PASS.
The separate historical report preserves the rejected first mound footprint.
"""
import bpy,sys,json,hashlib,time,subprocess,types
from pathlib import Path
from types import SimpleNamespace
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'V2/foundation'),str(ROOT/'qa/r03')]
from build_v3 import build_shot,SOURCE_SNAPSHOT
from silhouette_clearance import inspect_contours,environment_bvh
import film_environment

def hashes():
    return {n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in SOURCE_SNAPSHOT}

def pixels(scene,p):
    q=world_to_camera_view(scene,scene.camera,Vector(p))
    return [q.x*1080,(1-q.y)*1920]

def closest(scene,p,tree):
    p=Vector(p);q,n,i,d=tree[0].find_nearest(p)
    origin=scene.camera.matrix_world.translation;ray=p-origin
    hit,normal,j,t=tree[0].ray_cast(origin,ray.normalized())
    return {'query_world':list(p),'query_pixel':pixels(scene,p),
            'nearest_world':list(q),'distance_m':d,'surface':tree[1][i],
            'first_camera_surface_world':list(hit)if hit is not None else None,
            'camera_surface_minus_query_depth_m':t-ray.length if hit is not None else None,
            'first_camera_surface_name':tree[1][j]if hit is not None else None}

def children(name):
    return [bpy.data.objects[name]]+list(bpy.data.objects[name].children_recursive)

def visible(objects):
    return [o.name for o in objects if o.type in {'MESH','CURVE'} and not o.hide_render]

def blocker_count(report,prefix):
    return sum(n for row in report['curves'] for name,n in row['occluders'].items() if name.startswith(prefix))

def fixture_signature(scene):
    selected=[o for o in scene.objects if any(t in o.name for t in ['pendant','diffuser','suspension'])]
    return [{'name':o.name,'type':o.type,'matrix_world':[round(v,8)for row in o.matrix_world for v in row],
             'hide_render':bool(o.hide_render),
             'materials':[m.name for m in o.data.materials if m]if o.type=='MESH'else None,
             'energy':o.data.energy if o.type=='LIGHT'else None,
             'light_shape':o.data.shape if o.type=='LIGHT'else None,
             'light_size':o.data.size if o.type=='LIGHT'else None,
             'light_size_y':o.data.size_y if o.type=='LIGHT'else None}
            for o in sorted(selected,key=lambda ob:ob.name)]

def reset_environment(module,shot,frame):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    module.build_environment(shot,frame)
    scene=bpy.context.scene;scene.frame_set(frame);bpy.context.view_layer.update()
    return fixture_signature(scene)

start=time.monotonic()
out={'schema':1,'status':'NATIVE_GEOMETRY_EVIDENCE_NOT_VISUAL_PASS','rendered':False,
     'environment_affected_frames':[[283,314],[353,353],[355,366]],
     'character_affected_frames':[[310,314],[352,353]],
     'source_hashes_before':hashes(),'frames':[],
     'limitations':['Sampled evaluated curve vertices are not pixel area.',
                    'Visible-contour clearance does not assert exact floor contact.',
                    'Actual production renders must verify new action readability.']}
scene,receipt=build_shot('S12',SimpleNamespace(samples=4,width=1080,height=1920))
records={r['frame']:r['actors']for r in receipt['actor_frame_records']}
mound=children('V4 cleanup control local_mound')
fly=children('V4 cleanup control flywheel')
lathe=children('V2 sourced rear machine group')
cover=children('V4 cleanup control cover')
for frame in [282,283,299,308,309,310,311,312,313,314,315]:
    scene.frame_set(frame);bpy.context.view_layer.update()
    row={'frame':frame,'shot':'S12','mound_visible_objects':visible(mound)}
    if frame in [308,309,312,313,314]:
        row['actor_records']=records[frame]
        contours=inspect_contours(scene,mound+fly+lathe)
        row['mound_and_machine_contours']=contours
        row['new_mound_occluded_curve_samples']=blocker_count(contours,'R03 retained local flywheel')
    if frame in [310,311]:
        row['actor_records']=records[frame]
        row['cover_and_machine_contours']=inspect_contours(scene,cover+fly+lathe+mound,depth_tolerance_m=.002)
        tree=environment_bvh(cover,bpy.context.evaluated_depsgraph_get())
        row['grip_to_cover']=[closest(scene,p,tree)for p in records[frame][0]['grip_world_anchors']]
        row['exterior_binding']=records[frame][0]['exterior_contact_binding']
        row['explicit_new_arm_curves']=[r for r in row['cover_and_machine_contours']['curves'] if r['shape_label'].startswith('AB tub rim')]
    if frame in [312,313,314]:
        work=bpy.data.objects['R03 retained local flywheel exposed working fragment']
        tree=environment_bvh([work],bpy.context.evaluated_depsgraph_get())
        row['grip_to_working_fragment']=[closest(scene,p,tree)for p in records[frame][0]['grip_world_anchors']]
    out['frames'].append(row)
    print('CHECK S12',frame,flush=True)

# Compare actual evaluated fixtures outside S13 against the frozen base
# film_environment module. New mound geometry is intentionally out of this
# fixture-only assertion. S12 is a cleanup shot; S18 is a finished-room shot.
scene.frame_set(321);bpy.context.view_layer.update()
candidate_s12=fixture_signature(scene)
baseline_raw=subprocess.check_output(['git','show','HEAD:V2/foundation/film_environment.py'],cwd=ROOT)
baseline=types.ModuleType('frozen_environment_fixture_baseline')
baseline.__file__=str(ROOT/'V2/foundation/film_environment.py')
exec(compile(baseline_raw,baseline.__file__,'exec'),baseline.__dict__)
baseline_s12=reset_environment(baseline,'S12',321)
baseline_s18=reset_environment(baseline,'S18',489)
candidate_s18=reset_environment(film_environment,'S18',489)
out['outside_S13_fixture_invariance']={
    'baseline_film_environment_sha256':hashlib.sha256(baseline_raw).hexdigest(),
    'scope':'Actual evaluated housing/diffusers/suspension transforms, material names, visibility and area-light shape/size/energy. New mound is not included in this assertion.',
    'S12_F321':{'unchanged':candidate_s12==baseline_s12,'baseline':baseline_s12,'candidate':candidate_s12},
    'S18_F489':{'unchanged':candidate_s18==baseline_s18,'baseline':baseline_s18,'candidate':candidate_s18}}
print('FIXTURE INVARIANCE',candidate_s12==baseline_s12,candidate_s18==baseline_s18,flush=True)

scene,receipt=build_shot('S13',SimpleNamespace(samples=4,width=1080,height=1920))
records={r['frame']:r['actors']for r in receipt['actor_frame_records']}
mound=children('V4 cleanup control local_mound')
fly=children('V4 cleanup control flywheel')
lathe=children('V2 sourced rear machine group')
engine=children('V4 cleanup control engine')
floors=[o for o in scene.objects if o.type=='MESH' and ('foundation floor' in o.name or o.get('r03_dirty_floor_layer'))]
for frame in list(range(352,368)):
    scene.frame_set(frame);bpy.context.view_layer.update()
    row={'frame':frame,'shot':'S13','mound_visible_objects':visible(mound),
         'floor_candidates':[{'name':o.name,'hide_render':bool(o.hide_render),'materials':[m.name for m in o.data.materials if m]} for o in floors]}
    pendants=[o for o in scene.objects if o.type=='MESH' and o.name.startswith('RESTORED V2 pendant housing')]
    lamps=[o for o in scene.objects if o.type=='LIGHT' and 'pendant illumination'in o.name]
    row['pendant_events']=[]
    for lamp in lamps:
        housing=min(pendants,key=lambda o:((o.location.x-lamp.location.x)**2+(o.location.y-lamp.location.y)**2))
        corners=[world_to_camera_view(scene,scene.camera,housing.matrix_world@Vector(v))for v in housing.bound_box]
        on_screen=(max(v.x for v in corners)>=0 and min(v.x for v in corners)<=1 and max(v.y for v in corners)>=0 and min(v.y for v in corners)<=1 and min(v.z for v in corners)>0)
        row['pendant_events'].append({'housing':housing.name,'light':lamp.name,'world_xy':[housing.location.x,housing.location.y],
            'visible':not housing.hide_render,'housing_projects_inside_canvas':on_screen,
            'housing_center_pixel':pixels(scene,housing.matrix_world.translation),
            'energy':lamp.data.energy,'energy_keys_constant':all(k.interpolation=='CONSTANT'for fc in lamp.data.animation_data.action.fcurves for k in fc.keyframe_points)})
    row['visible_on_screen_pendants']=sum(e['visible']and e['housing_projects_inside_canvas']for e in row['pendant_events'])
    row['pre_install_illumination_violations']=[e for e in row['pendant_events']if e['energy']>0 and not e['visible']]
    row['visible_restored_conduits']=[o.name for o in scene.objects if o.name.startswith('RESTORED')and'conduit'in o.name and not o.hide_render]
    if frame==366:
        row['actor_records']=records[frame]
        row['new_mound_contours']=inspect_contours(scene,mound)
        row['all_old_equipment_contours']=inspect_contours(scene,mound+fly+lathe+engine)
    out['frames'].append(row)
    print('CHECK S13',frame,flush=True)

out['source_hashes_after']=hashes()
out['source_stable_during_check']=out['source_hashes_before']==out['source_hashes_after']
out['elapsed_seconds']=time.monotonic()-start
path=ROOT/'qa/r03/consolidated_cleanup_native.json'
path.write_text(json.dumps(out,indent=2)+'\n')
print('REPORT',path,'source_stable',out['source_stable_during_check'],'seconds',out['elapsed_seconds'],flush=True)
