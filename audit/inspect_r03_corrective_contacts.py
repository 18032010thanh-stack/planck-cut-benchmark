"""Inspect actual A+B grip/support to visible native mesh; never render."""
import hashlib, json, sys, time
from pathlib import Path
from types import SimpleNamespace
import bpy
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'V2/foundation'))
from build_v3 import build_shot, SOURCE_SNAPSHOT

FRAMES={'S12':[299,300,305,308,321]}
INTENDED={299:'engine',300:'rear_wreck',305:'near_wreck',308:'flywheel',311:'cover',321:'window_equipment'}
ROOTS={'near_wreck':'V2 original sourced wreck 0','rear_wreck':'V2 original sourced wreck 1',
       'engine':'V4 cleanup control engine','cover':'V4 cleanup control cover',
       'lathe':'V2 sourced rear machine group','window_equipment':'V4 observed cleanup window_equipment',
       'flywheel':'V4 cleanup control flywheel'}

def pixel(scene,p):
    v=world_to_camera_view(scene,scene.camera,Vector(p))
    return [v.x*1080,(1-v.y)*1920]

def mesh_tree(objects, depsgraph):
    vertices=[];faces=[];face_names=[]
    for ob in objects:
        if ob.type!='MESH' or ob.hide_render:continue
        ev=ob.evaluated_get(depsgraph);mesh=ev.to_mesh();base=len(vertices)
        vertices.extend(ev.matrix_world@v.co for v in mesh.vertices)
        for p in mesh.polygons:
            faces.append(tuple(base+i for i in p.vertices));face_names.append(ob.name)
        ev.to_mesh_clear()
    if not faces:return None
    return BVHTree.FromPolygons(vertices,faces,all_triangles=False),face_names

def compare(scene,query,tree):
    if tree is None:return {'visible_mesh':False}
    bvh,names=tree;query=Vector(query)
    point,normal,index,distance=bvh.find_nearest(query)
    if point is None:return {'visible_mesh':True,'nearest':None}
    qpx=pixel(scene,query);ppx=pixel(scene,point)
    origin=scene.camera.matrix_world.translation
    direction=(query-origin).normalized()
    hit,_,hit_index,hit_dist=bvh.ray_cast(origin,direction)
    return {'visible_mesh':True,'nearest_mesh':names[index],
            'query_world_m':list(query),'query_pixel_1080':qpx,
            'nearest_world_m':list(point),'distance_m':distance,
            'nearest_pixel_1080':ppx,'nearest_pixel_gap':sum((a-b)**2 for a,b in zip(qpx,ppx))**.5,
            'grip_ray_hits_mesh':hit is not None,
            'grip_ray_first_mesh':names[hit_index] if hit is not None else None,
            'grip_ray_mesh_world_m':list(hit) if hit is not None else None,
            'mesh_depth_minus_grip_m':hit_dist-(query-origin).length if hit is not None else None}

args=SimpleNamespace(samples=4,width=1080,height=1920)
out=ROOT/'qa/r03';out.mkdir(parents=True,exist_ok=True)
report={'status':'NATIVE_CONTACT_INSPECTION_ONLY_NOT_VISUAL_PASS','rendered':False,
        'blender_version':bpy.app.version_string,'source_hashes':{
            n:hashlib.sha256(v).hexdigest() for n,v in SOURCE_SNAPSHOT.items()},
        'frame299_target_note':'Exact-source F299 works on the near engine. Historical state label near_wreck is retained; actual engine mesh is the intended contact target.',
        'frames':[]}
start=time.monotonic()
for shot,frames in FRAMES.items():
    scene,receipt=build_shot(shot,args)
    records={r['frame']:r['actors'] for r in receipt['actor_frame_records']}
    for frame in frames:
        scene.frame_set(frame);bpy.context.view_layer.update()
        depsgraph=bpy.context.evaluated_depsgraph_get()
        trees={key:mesh_tree(list(bpy.data.objects[name].children_recursive),depsgraph)
               for key,name in ROOTS.items() if name in bpy.data.objects}
        row={'frame':frame,'shot':shot,'timestamp_seconds':(frame-1)/24,
             'camera':{'position_m':list(scene.camera.location),'lens_mm':scene.camera.data.lens},'actors':[]}
        for actor in records[frame]:
            a={'record':actor,'grips':[],'intended_prop':INTENDED.get(frame)}
            for i,grip in enumerate(actor['grip_world_anchors']):
                candidates={key:compare(scene,grip,tree) for key,tree in trees.items()}
                ordered=sorted((v['distance_m'],k) for k,v in candidates.items() if 'distance_m' in v)
                a['grips'].append({'index':i,'prop_distances':candidates,
                                   'nearest_visible_prop':ordered[0][1] if ordered else None})
            if actor['support_world_anchor']:
                source_ob=bpy.data.objects.get(actor['physical_support_object'])
                # Placement names the original beam. Its restored replacement
                # occupies identical geometry after335 and is the visible mesh.
                support=Vector(actor['support_world_anchor'])
                candidates=[o for o in scene.objects if o.type=='MESH'
                            and 'structural concrete beam' in o.name and not o.hide_render]
                def beam_y(o):
                    ps=[o.matrix_world@Vector(v) for v in o.bound_box]
                    return (min(v.y for v in ps)+max(v.y for v in ps))/2
                ob=min(candidates,key=lambda o:abs(beam_y(o)-support.y)) if candidates else None
                a['beam_support']=compare(scene,support,mesh_tree([ob],depsgraph) if ob else None)
                a['beam_support']['object']=ob.name if ob else None
                a['beam_support']['named_original_is_visible']=not source_ob.hide_render if source_ob else None
                if ob:
                    beam_tree=mesh_tree([ob],depsgraph)
                    a['beam_grips']=[compare(scene,g,beam_tree) for g in actor['grip_world_anchors']]
                roof_tree=mesh_tree([o for o in scene.objects if any(k in o.name.lower()
                    for k in ['roof','ceiling','structural concrete beam'])],depsgraph)
                a['roof_beam_joint_rays']={k:compare(scene,v,roof_tree) for k,v in
                    actor['construction_world_landmarks'].items() if k in {'head','chest','hip','wrist_near','wrist_far'}}
            a['ground_anchor_z']=actor['contact_world_anchor'][2] if actor['contact_world_anchor'] else None
            a['joint_pixel_1080']={k:pixel(scene,v) for k,v in actor['construction_world_landmarks'].items()}
            row['actors'].append(a)
        report['frames'].append(row)
        print(json.dumps({'frame':frame,'actors':len(row['actors']),
          'contacts':[{'intended':a['intended_prop'],
            'grip_gap_m':[g['prop_distances'].get(a['intended_prop'],{}).get('distance_m') for g in a['grips']],
            'nearest_prop':[g['nearest_visible_prop'] for g in a['grips']],
            'support_gap_m':a.get('beam_support',{}).get('distance_m'),
            'beam_grip_gap_m':[g.get('distance_m') for g in a.get('beam_grips',[])]} for a in row['actors']]}),flush=True)
# Scope check for the rigid engine change: compare real old/new mesh rays at
# every actor key263–305, plus later work/removal/flash boundaries.
ENGINE_OLD=(2.30165,7.11397,-.31705)
def engine_trees_for_state(scene):
    engine=bpy.data.objects[ROOTS['engine']]
    side=bpy.data.objects.get('V4 cleanup control near_side_wheel')
    if side is None:
        side=next((o for o in scene.objects if o.get('cleanup_group')=='near_side_wheel' and o.type=='EMPTY'),None)
    # The independent side control is recorded in the native environment.
    if side is None:
        side=next((o for o in scene.objects if o.type=='EMPTY' and 'side wheel' in o.name.lower()),None)
    em=engine.matrix_world.copy();sm=side.matrix_world.copy() if side else None
    rel=em.inverted()@sm if sm is not None else None
    dep=bpy.context.evaluated_depsgraph_get()
    eo=list(engine.children_recursive);so=list(side.children_recursive) if side else []
    new={'engine':mesh_tree(eo,dep),'with_side':mesh_tree(eo+so,dep)}
    scale=engine.scale.copy();old=Matrix.Translation((ENGINE_OLD[0],ENGINE_OLD[1],engine.location.z))@Matrix.Rotation(ENGINE_OLD[2],4,'Z')@Matrix.Diagonal((*scale,1))
    engine.matrix_world=old
    if side:side.matrix_world=old@rel
    bpy.context.view_layer.update();dep=bpy.context.evaluated_depsgraph_get()
    prev={'engine':mesh_tree(eo,dep),'with_side':mesh_tree(eo+so,dep)}
    engine.matrix_world=em
    if side:side.matrix_world=sm
    bpy.context.view_layer.update()
    def bottom(obs):
        return min((o.matrix_world@v.co).z for o in obs if o.type=='MESH' for v in o.data.vertices)
    return new,prev,engine,side,{'engine_world_min_z_m':bottom(eo),'side_world_min_z_m':bottom(so)if so else None,'side_root_name':side.name if side else None,'new_engine_matrix':[list(r)for r in em],'old_engine_matrix':[list(r)for r in old]}
def blocked(scene,p,tree):
    if tree is None:return False
    bvh,_=tree;p=Vector(p);origin=scene.camera.matrix_world.translation;d=p-origin;hit,_,_,t=bvh.ray_cast(origin,d.normalized())
    return hit is not None and t<d.length-.015
scope={'new_critical_occlusions':[],'frame_records':[],'visibility_events':[],'potentially_affected_frames':[[185,313],[366,366]],'side_wheel_potentially_affected_frames':[[185,310]],'engine_scale_and_z_preserved':True}
scene.frame_set(299);bpy.context.view_layer.update();new,prev,engine,side,geometry=engine_trees_for_state(scene);scope['geometry']=geometry
for f in list(range(263,306))+[308,310,311,313,314,321]:
    scene.frame_set(f);bpy.context.view_layer.update();engine_visible=any(o.type=='MESH'and not o.hide_render for o in engine.children_recursive);side_visible=side is not None and any(o.type=='MESH'and not o.hide_render for o in side.children_recursive)
    typ='with_side'if side_visible else'engine';rn=[]
    for actor in records[f]:
        for joint,p in actor['construction_world_landmarks'].items():
            if joint not in {'head','chest','hip','knee_near','knee_far'}:continue
            was=blocked(scene,p,prev[typ])if engine_visible else False;now=blocked(scene,p,new[typ])if engine_visible else False
            record={'joint':joint,'previous_blocked':was,'now_blocked':now};rn.append(record)
            if now and not was:scope['new_critical_occlusions'].append({'frame':f,**record})
    scope['frame_records'].append({'frame':f,'engine_visible':engine_visible,'side_visible':side_visible,'core_joint_ray_comparison':rn})
for f in [310,311,313,314,321]:
    scene.frame_set(f);bpy.context.view_layer.update();scope['visibility_events'].append({'frame':f,'engine_visible':any(o.type=='MESH'and not o.hide_render for o in engine.children_recursive),'side_visible':side is not None and any(o.type=='MESH'and not o.hide_render for o in side.children_recursive)})
scene,receipt366=build_shot('S13',args);scene.frame_set(366);bpy.context.view_layer.update();new,prev,engine,side,geom366=engine_trees_for_state(scene);scope['flash366_geometry']=geom366
records366={r['frame']:r['actors'] for r in receipt366['actor_frame_records']}
rr=[]
for actor in records366[366]:
    for joint,p in actor['construction_world_landmarks'].items():
        if joint not in {'head','chest','hip','knee_near','knee_far'}:continue
        was=blocked(scene,p,prev['engine']);now=blocked(scene,p,new['engine']);rec={'joint':joint,'previous_blocked':was,'now_blocked':now};rr.append(rec)
        if now and not was:scope['new_critical_occlusions'].append({'frame':366,**rec})
    scope['flash366_grip_to_engine']=[compare(scene,p,new['engine'])for p in actor['grip_world_anchors']]
scope['frame_records'].append({'frame':366,'engine_visible':True,'side_visible':False,'core_joint_ray_comparison':rr})
for f in [365,366,367]:
    scene.frame_set(f);bpy.context.view_layer.update();scope['visibility_events'].append({'frame':f,'engine_visible':any(o.type=='MESH'and not o.hide_render for o in engine.children_recursive),'side_visible':side is not None and any(o.type=='MESH'and not o.hide_render for o in side.children_recursive)})
report['engine_stage_scope_check']=scope
report['inspection_seconds']=time.monotonic()-start
report['source_unchanged_during_inspection']=all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in report['source_hashes'].items())
path=out/'corrective_batch_native_contacts.json';path.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'output':str(path),'seconds':report['inspection_seconds'],'rendered':False}),flush=True)
