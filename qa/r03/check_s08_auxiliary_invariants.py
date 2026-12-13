"""Build the actual three auxiliary contexts and hash native state; never render."""
import argparse, hashlib, json, sys
from pathlib import Path
from types import SimpleNamespace
import bpy

p=argparse.ArgumentParser();p.add_argument('--repo',required=True);p.add_argument('--output',required=True)
args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);root=Path(args.repo)
sys.path.insert(0,str(root/'V2/foundation'))
import build_v3,film_actors

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def vec(v):return [round(float(x),7) for x in v]
def native_record(scene,frame,kind):
    scene.frame_set(frame);bpy.context.view_layer.update();visible={}
    for ob in scene.objects:
        if ob.hide_render or ob.type not in {'MESH','CURVE','LIGHT'}:continue
        row={'type':ob.type,'matrix':[vec(x) for x in ob.matrix_world]}
        if ob.type=='MESH':
            row['data']=digest({'vertices':[vec(v.co) for v in ob.data.vertices],
                                'polygons':[[*p.vertices,p.material_index] for p in ob.data.polygons]})
        elif ob.type=='CURVE':
            row['data']=digest([[vec(pt.co)+vec(pt.handle_left)+vec(pt.handle_right) for pt in sp.bezier_points] for sp in ob.data.splines])
            row['bevel']=ob.data.bevel_depth;row['fill']=ob.data.fill_mode
        else:
            row['data']={'type':ob.data.type,'energy':ob.data.energy,'color':vec(ob.data.color)}
        if ob.type!='LIGHT':row['materials']=[m.name if m else None for m in ob.data.materials]
        visible[ob.name]=row
    camera=scene.camera
    state={'objects':visible,'camera':[vec(x) for x in camera.matrix_world],
           'lens':camera.data.lens,'focus':camera.data.dof.focus_distance,
           'aperture':camera.data.dof.aperture_fstop,'dof':camera.data.dof.use_dof,
           'transparent':scene.render.film_transparent,'motion_blur':scene.render.use_motion_blur,
           'samples':scene.cycles.samples,'resolution':[scene.render.resolution_x,scene.render.resolution_y]}
    return {'frame':frame,'kind':kind,'visible_objects':len(visible),'native_state_sha256':digest(state)}
def reset():
    film_actors._SYSTEMS.clear();bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene;build_v3.configure(scene,SimpleNamespace(samples=32,width=1080,height=1920));return scene

rows=[]
# Exact hero setup from build_v3.render_auxiliary, with render/save calls omitted.
scene=reset();camera=build_v3.install_camera(scene,'S08',range(141,186))
scene.frame_start=141;scene.frame_end=161
film_actors.install_actor_for_frame(scene,155,camera,force_stage='S08_PERFECT')
scene.frame_set(155)
for ob in scene.objects:
    if ob.get('authored_curve') and not ob.hide_render:
        for frame in [141,154]:
            ob.hide_render=False;ob.hide_viewport=False
            ob.keyframe_insert('hide_render',frame=frame);ob.keyframe_insert('hide_viewport',frame=frame)
for frame in range(141,162):film_actors.install_actor_for_frame(scene,frame,camera,force_stage='S08_PERFECT')
scene.render.film_transparent=True
rows.extend(native_record(scene,f,'hero_rgba') for f in range(141,162))
scene=reset();build_v3.build_environment('S08',155);build_v3.install_camera(scene,'S08')
rows.append(native_record(scene,155,'park_clean'))
scene=reset();build_v3.build_environment('S07',135);build_v3.install_camera(scene,'S07',range(118,162))
rows.extend(native_record(scene,f,'warehouse_continuing') for f in range(155,162))
result={'schema':1,'source_root':str(root),'native_rendered':False,'contexts':3,'samples':29,
        'note':'This is source-bound native equivalence evidence; no newly rendered image or aesthetic pass is claimed.','rows':rows}
out=Path(args.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'output':str(out),'contexts':3,'samples':len(rows),'native_rendered':False}))
