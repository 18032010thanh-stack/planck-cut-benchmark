"""Read-only R20/R22 comparison, including sampled values of every changed FCurve."""
import bpy, hashlib, json, numpy as np
from pathlib import Path

ROOT = Path('/workspace/scratch/2a63329d9da4')
OUT = ROOT/'project/V1/evidence/exterior_r22'
PATHS = {'R20':ROOT/'project/V1/evidence/release_r20/DREAM_HOUSE_V1.blend',
         'R22':OUT/'probes_cycles/DREAM_HOUSE_V1.blend'}
RANGES = [(12,35),(186,475),(506,531),(582,599)]
SAFE = [f for f in range(1,600) if not any(a<=f<=b for a,b in RANGES)]
CROSS = ('cross lower sleeve','cross shoulder right','cross near forearm',
         'cross far hand','cross gripping hand','cross sleeve shaded edge')
ACTORS = ['HERO_OUTDOOR','HERO_BACK','HERO_RENOVATE','HERO_RENOVATE_BACK',
          'HERO_AT_DOOR','HERO_AT_DOOR_BACK','FRIEND_AT_DOOR','HERO_FINAL','FRIEND_FINAL']

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    return h.hexdigest()

def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def value(v):
    if isinstance(v,(str,int,float,bool)) or v is None:return v
    try:return [value(x) for x in v]
    except TypeError:return str(v)

def action(data):
    a=data.animation_data.action if data and data.animation_data else None
    if not a:return {}
    out={}
    for fc in a.fcurves:
        key=fc.data_path+'#'+str(fc.array_index)
        out[key]={'sha':digest([fc.data_path,fc.array_index,fc.mute,fc.extrapolation,
                   [[*k.co,k.interpolation,*k.handle_left,*k.handle_right] for k in fc.keyframe_points]]),
                  'outside':np.asarray([fc.evaluate(f) for f in SAFE],dtype=np.float32).tolist(),
                  'all':np.asarray([fc.evaluate(f) for f in range(1,600)],dtype=np.float32).tolist()}
    return out

def geometry(data,cache):
    if not data:return None
    if data.as_pointer() in cache:return cache[data.as_pointer()]
    h=hashlib.sha256()
    if isinstance(data,bpy.types.Mesh):
        for prop,col,n,dtype in [('co',data.vertices,3,np.float32),('vertex_index',data.loops,1,np.int32),('loop_total',data.polygons,1,np.int32)]:
            a=np.empty(len(col)*n,dtype=dtype);col.foreach_get(prop,a);h.update(a.tobytes())
    elif isinstance(data,bpy.types.Curve):
        h.update(json.dumps([data.dimensions,data.bevel_depth,data.bevel_resolution,data.resolution_u]).encode())
        for sp in data.splines:
            h.update(json.dumps([sp.type,sp.use_cyclic_u]).encode())
            for p in sp.points:h.update(np.array(p.co,dtype=np.float32).tobytes())
            for p in sp.bezier_points:h.update(np.array([*p.co,*p.handle_left,*p.handle_right],dtype=np.float32).tobytes())
    elif isinstance(data,bpy.types.Light):
        h.update(json.dumps([data.type,data.energy,list(data.color),getattr(data,'size',None),getattr(data,'spot_size',None),getattr(data,'angle',None)]).encode())
    elif isinstance(data,bpy.types.Camera):
        h.update(json.dumps([data.type,data.sensor_fit,data.sensor_width,data.sensor_height,data.clip_start,data.clip_end,
                            data.dof.use_dof,data.dof.aperture_fstop]).encode())
    cache[data.as_pointer()]=h.hexdigest();return h.hexdigest()

def nodetree(tree):
    if not tree:return None
    rows=[]
    for n in tree.nodes:
        row={'name':n.name,'type':n.bl_idname,'inputs':[(i.identifier,value(i.default_value)) for i in n.inputs if hasattr(i,'default_value')]}
        for attr in ['operation','blend_type','noise_dimensions','normalize','distance','feature','distribution','interpolation','extension','projection','attribute_name']:
            if hasattr(n,attr):row[attr]=value(getattr(n,attr))
        if hasattr(n,'image') and n.image:
            im=n.image;row['image']=[im.name,list(im.size),im.colorspace_settings.name,
                                  hashlib.sha256(im.packed_file.data).hexdigest() if im.packed_file else im.filepath]
        if hasattr(n,'color_ramp'):row['ramp']=[n.color_ramp.interpolation,[(e.position,list(e.color))for e in n.color_ramp.elements]]
        rows.append(row)
    return digest([sorted(rows,key=lambda r:r['name']),sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier)for l in tree.links)])

def classify(name):
    if name.startswith(('broken roof panel','jagged roof opening','R21 retained concrete shard')):return 'ruin_roof'
    if name.startswith(CROSS):return 'S02_contour'
    if name.startswith('S15 warehouse door reveal'):return 'S15_occluder'
    if 'neck bridge' in name:return 'green_neck_bridge'
    return 'existing'

before={k:sha(p)for k,p in PATHS.items()};snap={}
for revision,path in PATHS.items():
    bpy.context.preferences.filepaths.use_scripts_auto_execute=False
    bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False,load_ui=False)
    sc=bpy.context.scene;sc.frame_set(1);bpy.context.view_layer.update();gc={};objects={}
    for ob in sc.objects:
        objects[ob.name]={'type':ob.type,'parent':ob.parent.name if ob.parent else None,
          'basis':[list(r)for r in ob.matrix_basis],'parent_inverse':[list(r)for r in ob.matrix_parent_inverse],
          'action':action(ob),'data_action':action(ob.data),'geometry':geometry(ob.data,gc),
          'materials':[s.material.name if s.material else None for s in ob.material_slots],
          'hide_render':ob.hide_render,'modifiers':[(m.type,m.name)for m in ob.modifiers]}
    mats={m.name:nodetree(m.node_tree)for m in bpy.data.materials}
    checks={};cross_active={};added_visible={}
    special=[o for o in sc.objects if classify(o.name) in {'green_neck_bridge','S15_occluder'} or o.name.startswith('R21 retained concrete shard')]
    cross_groups=[o for o in sc.objects if o.name.endswith(' crossed arm pose')]
    for f in range(1,600):
        sc.frame_set(f);bpy.context.view_layer.update()
        for ob in special:
            if ob.type in {'MESH','CURVE'} and not ob.hide_render:added_visible.setdefault(ob.name,[]).append(f)
        for ob in cross_groups:
            if max(abs(x)for x in ob.scale)>.01 and any(not c.hide_render for c in ob.children_recursive if c.type in {'MESH','CURVE'}):cross_active.setdefault(ob.name,[]).append(f)
        if f in SAFE:
            checks[f]={'camera_matrix':[list(r)for r in sc.camera.matrix_world],'camera_lens':sc.camera.data.lens,
                       'lights':{o.name:[list(r)for r in o.matrix_world]for o in sc.objects if o.type=='LIGHT'}}
    snap[revision]={'objects':objects,'materials':mats,'world':nodetree(sc.world.node_tree),'outside_checks':checks,
                   'cross_active':cross_active,'new_mesh_visible_frames':added_visible,
                   'sources':sorted({o.get('provenance')for o in sc.objects if o.get('provenance')}),
                   'actor_descendants':sum(o.type in {'MESH','CURVE'}for root in ACTORS for o in sc.objects[root].children_recursive)}

a,b=snap['R20'],snap['R22'];common=set(a['objects'])&set(b['objects']);changes=[];violations=[]
for name in sorted(common):
    oa,ob=a['objects'][name],b['objects'][name];changed=[];act_changes=[]
    for field in oa:
        if field not in {'action','data_action'} and oa[field]!=ob[field]:changed.append(field)
    for field in ['action','data_action']:
        da,db=oa[field],ob[field]
        for key in sorted(set(da)|set(db)):
            if key not in da or key not in db:
                act_changes.append({'owner':field,'curve':key,'added_or_removed':True})
                violations.append({'object':name,'field':field,'curve':key,'reason':'FCurve missing from one revision'})
                continue
            if da[key]['sha']!=db[key]['sha']:
                fa=np.asarray(da[key]['all']);fb=np.asarray(db[key]['all'])
                frames=(np.flatnonzero(fa!=fb)+1).tolist();outside=[f for f in frames if f in SAFE]
                act_changes.append({'owner':field,'curve':key,'changed_frames':frames,'outside_changed_frames':outside})
                if outside:violations.append({'object':name,'field':field,'curve':key,'outside_changed_frames':outside})
    if changed or act_changes:
        row={'object':name,'class':classify(name),'changed_static_fields':changed,'changed_fcurves':act_changes};changes.append(row)
        unexpected=[f for f in changed if not (f=='geometry' and classify(name)in {'ruin_roof','S02_contour'})]
        if unexpected:violations.append({'object':name,'unexpected_static_fields':unexpected})

added=sorted(set(b['objects'])-set(a['objects']));removed=sorted(set(a['objects'])-set(b['objects']))
for name in added:
    if classify(name) not in {'ruin_roof','green_neck_bridge','S15_occluder'}:violations.append({'unexpected_added':name})
    outside=[f for f in b['new_mesh_visible_frames'].get(name,[])if f in SAFE]
    if outside:violations.append({'new_object':name,'visible_outside_scope':outside})
if removed:violations.append({'unexpected_removed':removed})
material_changed=[m for m in sorted(set(a['materials'])|set(b['materials']))if a['materials'].get(m)!=b['materials'].get(m)]
report={'schema':2,'source_sha256':sha(ROOT/'project/V1/build_repair_r22_candidate.py'),'base_scene_sha256':before['R20'],
 'candidate_scene_sha256':before['R22'],'planned_selective_ranges':RANGES,'unchanged_frame_count':len(SAFE),
 'files_unchanged_after_read':all(sha(p)==before[k]for k,p in PATHS.items()),'no_builder_executed':True,
 'base_object_count':len(a['objects']),'candidate_object_count':len(b['objects']),'common_objects':len(common),
 'added_objects':added,'removed_objects':removed,'changed_common_objects':changes,'scope_violations':violations,
 'changed_material_node_graphs':material_changed,'world_node_graph_unchanged':a['world']==b['world'],
 'all_outside_camera_and_light_samples_identical':a['outside_checks']==b['outside_checks'],
 'new_mesh_visible_frames':b['new_mesh_visible_frames'],'front_cross_group_active_frames':b['cross_active'],
 'inactive_cross_geometry_note':'Existing front cross groups are collapsed to scale0.001 outside their active S02 pose; they are not separately hide_render-muted. This pre-existing design is reported rather than described as geometric absence.',
 'source_models_identical':a['sources']==b['sources'],'source_model_count':len(b['sources']),
 'actor_mesh_curve_descendants':b['actor_descendants'],
 'spatial_and_indirect_scope':{'ruin_roof_center_x':100,'exterior_center_x':45,'ruin_old_roof_hidden_after':342,
   'roof_rng':'Independent random.Random(210287); asserted global RNG state unchanged in builder',
   'materials':'Existing materials reused; none intentionally edited','lights':'No changed light source or light action',
   'new_neck':'Only two green character instances; existing per-object visibility baking hides their descendants with actor',
   'door_reveal':'New physical slab, visible414–432 only; no global facade mutation'},
 'exact_S02_patch_sha256':sha(OUT/'S02_CONTOUR_PATCH.txt')}
report['unaffected_action_camera_material_checks_pass']=not violations and not material_changed and report['world_node_graph_unchanged']and report['all_outside_camera_and_light_samples_identical']and report['source_models_identical']
(OUT/'R20_R22_SCOPE_AUDIT.json').write_text(json.dumps(report,indent=2)+'\n')
print('R22_SCOPE_AUDIT',json.dumps({k:v for k,v in report.items()if k not in {'changed_common_objects','new_mesh_visible_frames'}}),flush=True)
