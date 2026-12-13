"""Build-only opening-action and outside-scope signature audit. Never renders."""
import argparse, hashlib, json, math, sys, time
from pathlib import Path
from types import SimpleNamespace
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils.geometry import interpolate_bezier

argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
ap=argparse.ArgumentParser();ap.add_argument('--project',required=True);ap.add_argument('--output',required=True);ap.add_argument('--shots',default='all')
a=ap.parse_args(argv);root=Path(a.project).resolve();sys.path.insert(0,str(root/'V2/foundation'))
import build_v3,film_actors

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def vec(value):return [round(float(x),8) for x in value]

def sample(scene,frame,sub=0,details=False):
    value=frame+sub;whole=math.floor(value)
    scene.frame_set(whole,subframe=value-whole);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    assert abs(scene.frame_current_final-value)<5e-5,(value,scene.frame_current_final)
    active=[];detail=[]
    for ob in scene.objects:
        if ob.type!='CURVE' or not ob.get('authored_curve') or ob.hide_render:continue
        ev=ob.evaluated_get(dg);m=ev.matrix_world
        spl=[];screen=[]
        for sp in ev.data.splines:
            pts=sp.bezier_points
            spl.append({'closed':bool(sp.use_cyclic_u),'points':[[vec(m@p.co),vec(m@p.handle_left),vec(m@p.handle_right)] for p in pts]})
            if details:
                for i,p in enumerate(pts[:len(pts) if sp.use_cyclic_u else len(pts)-1]):
                    q=pts[(i+1)%len(pts)]
                    for c in interpolate_bezier(p.co,p.handle_right,q.handle_left,q.co,9):
                        v=world_to_camera_view(scene,scene.camera,m@c);screen.append((v.x*540,(1-v.y)*960))
        mats=[]
        for mat in ev.data.materials:
            emission=[n for n in mat.node_tree.nodes if n.type=='EMISSION'] if mat.use_nodes else []
            mats.append({'name':mat.name,'diffuse':vec(mat.diffuse_color),'emission':[[vec(n.inputs['Color'].default_value),round(float(n.inputs['Strength'].default_value),8)]for n in emission]})
        record={'label':ob.get('shape_label',ob.name),'role':ob.get('shape_role'),'layer':float(ob.get('drawing_layer',0)),'curves':spl,'matrix_scale':vec(m.to_scale()),'bevel_depth':round(ev.data.bevel_depth,10),'resolution':ev.data.resolution_u,'render_resolution':ev.data.render_resolution_u,'fill_mode':ev.data.fill_mode,'dimensions':ev.data.dimensions,'materials':mats,'shadow':bool(getattr(ob,'visible_shadow',False))}
        active.append(record)
        if details and screen:
            xs=[p[0]for p in screen];ys=[p[1]for p in screen]
            detail.append({'label':record['label'],'role':record['role'],'screen_bbox540':[min(xs),min(ys),max(xs),max(ys)],'source_path':ob.get('source_path'),'parent_group':ob.parent.name if ob.parent else None})
    active.sort(key=lambda x:(x['label'],x['role'],digest(x)))
    roots=[]
    for arts in film_actors._SYSTEMS.get(scene.as_pointer(),{}).values():
        for d in arts:roots.append({'state':d.root.get('art_film_state'),'name':d.root.name,'world':vec(v for row in d.root.matrix_world for v in row),'collection_hidden':[bool(d.collection.hide_render),bool(d.collection.hide_viewport)]})
    cam=scene.camera;camera={'matrix':vec(v for row in cam.matrix_world for v in row),'lens':round(cam.data.lens,8),'sensor':round(cam.data.sensor_width,8),'shift':[round(cam.data.shift_x,8),round(cam.data.shift_y,8)],'fstop':round(cam.data.dof.aperture_fstop,8),'focus':round(cam.data.dof.focus_distance,8),'motion_blur':scene.render.use_motion_blur,'shutter':round(scene.render.motion_blur_shutter,8)}
    active_states=sorted({o.parent.parent.get('art_film_state') for o in scene.objects if o.type=='CURVE' and o.get('authored_curve') and not o.hide_render and o.parent and o.parent.parent and o.parent.parent.get('art_film_state')})
    active_roots=[{k:v for k,v in r.items() if k!='name'}for r in roots if r['state']in active_states]
    row={'frame':frame,'subframe':sub,'visible_curve_count':len(active),'visual_geometry_sha256':digest(active),'root_sha256':digest(roots),'active_root_sha256':digest(active_roots),'camera_sha256':digest(camera),'active_states':active_states,'motion_blur_enabled':bool(scene.render.use_motion_blur)}
    if details:row['layers']=detail
    return row

boundaries={85,86,87,88,89,90,92,93,94,95,97,98,103,104,105,106,107,108,9,10,11,12,14,15,31,32,33,35,36,52,53,54,55,56,63,64,65,66,67,68,69,70,111,112,113,114,115,116,117,118,309,310,311,312,313,314,315,351,352,353,354}
details={85,86,87,88,89,90,92,93,94,95,97,98,103,104,105,106,107,108,1,9,10,11,12,13,14,15,33,35,52,53,54,55,56,67,68,69,111,112,113,114,115,116,117,310,311,312,313,314,315,351,352,353,354}
details.update(range(249,263));details.update([177,178,413]);boundaries.update(range(249,263));boundaries.update([176,177,178,179,248,263,412,413,414])
shots=build_v3.SHOTS if a.shots=='all' else [x for x in build_v3.SHOTS if x[0]in a.shots.split(',')]
out={'schema':2,'project':str(root),'rendered':False,'status':'BUILD_ONLY_SIGNATURES_NOT_VISUAL_APPROVAL','source_sha256':{p:hashlib.sha256(v).hexdigest()for p,v in build_v3.SOURCE_SNAPSHOT.items()},'state_table':film_actors.STATES,'shots':[],'quantization_world_units':1e-8,'expected_correction_union':list(range(10,15))+list(range(33,36))+[53]+list(range(54,69))+list(range(113,118))+list(range(310,315))+[352,353]}
if Path(a.output).exists():
    old=json.loads(Path(a.output).read_text())
    assert old['source_sha256']==out['source_sha256'],'Refuse to mix native source snapshots'
    out['shots']=old['shots']
for shot,start,end in shots:
    if any(x['shot']==shot for x in out['shots']):continue
    before=time.time();scene,meta=build_v3.build_shot(shot,SimpleNamespace(samples=1,width=1080,height=1920));rows=[]
    for f in range(start,end+1):
        rows.append(sample(scene,f,0,f in details))
        # Exposure samples at every authored state boundary, all opening
        # proof boundaries, and each remaining shot's final3 frames.
        state=film_actors.actor_state(f)
        if f in boundaries or f in {state[1],state[2]} or f>=end-2:
            rows.append(sample(scene,f,-.225));rows.append(sample(scene,f,.225))
    record={'shot':shot,'range':[start,end],'cache_order':list(film_actors._SYSTEMS.get(scene.as_pointer(),{})),'native_build_seconds':time.time()-before,'samples':rows}
    out['shots'].append(record);Path(a.output).write_text(json.dumps(out,indent=2)+'\n')
    print('NATIVE_TERMINAL_SHOT',shot,'samples',len(rows),'seconds',round(record['native_build_seconds'],2),flush=True)
print('NATIVE_TERMINAL_SIGNATURES_COMPLETE',a.output,flush=True)
