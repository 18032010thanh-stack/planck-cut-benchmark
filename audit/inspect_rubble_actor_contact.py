"""Native-only ray/terrain and sole calibration, using inherited terrain mesh."""
from pathlib import Path
import sys,json,hashlib
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[1]
for p in (ROOT/'V2/foundation',ROOT/'V2/foundation/art_v3'):sys.path.insert(0,str(p))
from cameras_v3 import install_camera
import film_actors
source=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else ROOT.parent/'baseline_native/baseline_s12/V2/V2-005/DREAM_HOUSE_V2_S12.blend'
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
sc.render.resolution_x=540;sc.render.resolution_y=960;sc.render.resolution_percentage=100
name='V2 continuous layered debris terrain'
with bpy.data.libraries.load(str(source),link=False) as (old,new):
    assert name in old.objects,name
    new.objects=[name]
surface=new.objects[0];sc.collection.objects.link(surface);surface.hide_render=False;surface.hide_viewport=False
surface.animation_data_clear();rows=[];active_shot=None
for f in [255,*range(263,283)]:
    shot='S11' if f==255 else 'S12'
    if shot!=active_shot:install_camera(sc,shot);active_shot=shot
    rec=film_actors.install_actor_for_frame(sc,f,placement={'hero':{'ground_surface_object':name,'ground_clearance':.005}})
    r=rec[0];hit=r['surface_contact'];assert hit
    point=Vector(r['contact_world_anchor']);normal=Vector(hit['normal_world']);ground=Vector(hit['surface_world'])
    error=abs((point-ground).dot(normal)-.005);assert error<1e-4,(f,error)
    q=world_to_camera_view(sc,sc.camera,point)
    r['sole_projected_canvas']=[q.x*540,(1-q.y)*960];r['normal_clearance_error_m']=error
    rows.append({'frame':f,'shot':shot,**r})
out=ROOT/'qa/takeover/character_rubble_native_contacts.json'
out.write_text(json.dumps({'status':'EXACT_SUPPORT_MESH_CONTACT_PASS_VISUAL_UNREVIEWED','rendered':False,'surface_source':str(source),'surface_name':name,'surface_vertex_count':len(surface.data.vertices),'surface_provenance':'Inherited terrain geometry preserved in current ruin_v3; only material and fragment staging differ. Exact native mesh includes scanned height detail.','frames':rows},indent=2)+'\n')
print(json.dumps({'status':'EXACT_SUPPORT_MESH_CONTACT_PASS_VISUAL_UNREVIEWED','frames':len(rows),'height_range':[min(r['contact_world_anchor'][2]for r in rows),max(r['contact_world_anchor'][2]for r in rows)],'output':str(out)}))
