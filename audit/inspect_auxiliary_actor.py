"""Audit native auxiliary visibility exactly as render_auxiliary; no render."""
from pathlib import Path
import sys,json
import bpy
ROOT=Path(__file__).resolve().parents[1]
for p in (ROOT/'V2/foundation',ROOT/'V2/foundation/art_v3'):sys.path.insert(0,str(p))
from cameras_v3 import install_camera
import film_actors
film_actors._SYSTEMS.clear();bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene;scene.render.resolution_x=1080;scene.render.resolution_y=1920;scene.render.resolution_percentage=100
camera=install_camera(scene,'S08',range(141,186))
film_actors.install_actor_for_frame(scene,155,camera,force_stage='S08_PERFECT')
scene.frame_set(155)
for ob in scene.objects:
    if ob.get('authored_curve') and not ob.hide_render:
        for f in [141,154]:
            ob.hide_render=False;ob.hide_viewport=False
            ob.keyframe_insert('hide_render',frame=f);ob.keyframe_insert('hide_viewport',frame=f)
rows=[]
for f in range(141,162):
    film_actors.install_actor_for_frame(scene,f,camera,force_stage='S08_PERFECT')
    scene.frame_set(f);bpy.context.view_layer.update()
    d=film_actors._SYSTEMS[scene.as_pointer()]['S08_PERFECT'][0]
    vis=[o for o in d.layers if not o.hide_render]
    mouths=[o for o in vis if any(n in str(o.get('shape_label',o.name)) for n in ['warm open grin','grin white teeth','perfect speech'])]
    alt=[o for o in mouths if 'perfect speech' in str(o.get('shape_label',o.name))]
    assert vis and mouths and not alt,(f,[o.name for o in mouths])
    rows.append({'frame':f,'visible_curves':len(vis),'visible_mouth_labels':[o.get('shape_label',o.name) for o in mouths],'alternate_mouths':len(alt)})
path=ROOT/'qa/takeover/auxiliary_actor_visibility.json'
path.write_text(json.dumps({'status':'NATIVE_VISIBILITY_PASS_VISUAL_UNREVIEWED','rendered':False,'frames':rows},indent=2)+'\n')
print(json.dumps({'status':'NATIVE_VISIBILITY_PASS_VISUAL_UNREVIEWED','frames':len(rows),'output':str(path)}))
