"""Data-only S12 contact ledger. No render and no reference raster in scene."""
from pathlib import Path
import sys,json,hashlib
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[1]
for p in (ROOT/'V2/foundation',ROOT/'V2/foundation/art_v3'):sys.path.insert(0,str(p))
from cameras_v3 import install_camera
from build_v3 import character_placement
import film_actors
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
sc.render.resolution_x=540;sc.render.resolution_y=960;sc.render.resolution_percentage=100
install_camera(sc,'S12');rows=[]
for f in range(263,336):
    placement=character_placement(f);surface_omitted=[]
    for actor,entry in (placement or {}).items():
        if entry.get('ground_surface_object'):surface_omitted.append(entry.pop('ground_surface_object'))
    rec=film_actors.install_actor_for_frame(sc,f,placement=placement);sc.frame_set(f);bpy.context.view_layer.update()
    assert len(rec)==1
    actor=rec[0];actor['grips_canvas_evaluated']=[];actor['support_surfaces_omitted_from_isolated_check']=surface_omitted
    for p in actor['grip_world_anchors']:
        q=world_to_camera_view(sc,sc.camera,Vector(p));actor['grips_canvas_evaluated'].append([q.x*540,(1-q.y)*960])
    if actor['contact_world_anchor']:
        q=world_to_camera_view(sc,sc.camera,Vector(actor['contact_world_anchor']));actor['sole_canvas_evaluated']=[q.x*540,(1-q.y)*960]
        if not actor['airborne']:
            target=(character_placement(f)or{}).get('hero',{}).get('ground_z',.005)
            assert abs(actor['contact_world_anchor'][2]-target)<1e-4,(f,actor['contact_world_anchor'])
    actor['prop_cue']=film_actors.S12_PROP_CUES.get(actor['state'],'roof beam')
    assert actor['depth_m']>0
    rows.append({'frame':f,**actor})
files=['drawing.py','poses.py','views.py','film_actors.py','motion.py','expressions_dialogue.py']
output={'status':'NATIVE_CONTACT_LEDGER_VALID_VISUAL_UNREVIEWED','rendered':False,'frames':rows,'source_sha256':{p:hashlib.sha256((ROOT/'V2/foundation/art_v3'/p).read_bytes()).hexdigest()for p in files}}
out=ROOT/'qa/takeover/character_s12_native_contacts.json';out.write_text(json.dumps(output,indent=2)+'\n')
print(json.dumps({'status':output['status'],'frames':len(rows),'states':len(set(r['state']for r in rows)),'output':str(out)}))
