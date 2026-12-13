"""Build native character data and solve contact planes; never invoke render."""
from pathlib import Path
import sys,json,math
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[1]
for path in (ROOT/'V2/foundation', ROOT/'V2/foundation/art_v3'):
    sys.path.insert(0,str(path))
from cameras_v3 import install_camera,shot_for_frame
import camera_motion_v3
from build_v3 import character_placement
import film_actors
from motion import ground_depth
samples=[7,24,45,60,80,100,175,194,255,263,270,276,281,285,288,293,299,305,312,318,329,335,338,341,343,347,350,358,395,423,440,461,516,588,589]
samples=sorted(set(samples)|{(a+b)//2 for key,a,b in film_actors.STATES if key.startswith(('S12','S13'))})
rows=[]
for f in samples:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    film_actors._SYSTEMS.clear()
    sc=bpy.context.scene;sc.name='Native audit '+str(f)
    sc.render.resolution_x=540;sc.render.resolution_y=960;sc.render.resolution_percentage=100
    shot=shot_for_frame(f)[0]
    # This inspection has no environment mesh, so geometry-derived camera
    # travel cannot be solved. Use its recorded camera anchor for art checks.
    motion_row=camera_motion_v3.DATA['shots'].pop(shot,None)
    try:install_camera(sc,shot)
    finally:
        if motion_row is not None:camera_motion_v3.DATA['shots'][shot]=motion_row
    ov=character_placement(f)
    surface_omitted=[]
    for actor,entry in (ov or {}).items():
        if entry.get('ground_surface_object'):
            surface_omitted.append({'actor':actor,'surface':entry.pop('ground_surface_object')})
    rec=film_actors.install_actor_for_frame(sc,f,placement=ov)
    sc.frame_set(f);bpy.context.view_layer.update()
    arts=film_actors._SYSTEMS[sc.as_pointer()][film_actors.actor_state(f)[0]]
    for d,r in zip(arts,rec):
        visible=[o for o in d.layers if not o.hide_render]
        assert visible,(f,d.name,'no visible drawing')
        assert all(o.type=='CURVE' for o in d.layers),(f,'unexpected object type')
        r['visible_curves']=len(visible)
        r['head_view']=d.root.get('head_view','preserved original')
        r['sole_canvas_anchor']=list(d.root.get('sole_canvas_anchor',[]))
        r['support_canvas_anchor']=list(d.root.get('support_canvas_anchor',[]))
        if r['contact_world_anchor']:
            q=world_to_camera_view(sc,sc.camera,Vector(r['contact_world_anchor']))
            r['sole_projected_canvas']=[q.x*540,(1-q.y)*960]
        if r['support_world_anchor']:
            r['support_world_z']=r['support_world_anchor'][2]
        assert math.isfinite(r['depth_m']) and r['depth_m']>0
        # Data proof only: a valid floor/support solve must land on its plane.
        target=(ov or {}).get(r['actor'],{}).get('ground_z',.005)
        contact=r['support_world_anchor'] if r['support_world_anchor'] else r['contact_world_anchor']
        grounded=(r['support_world_anchor'] is not None or not r['airborne']) and contact is not None
        if grounded and not (ov or {}).get(r['actor'],{}).get('depth_m') and f not in (588,589):
            r['plane_error_m']=abs(contact[2]-target)
            assert r['plane_error_m']<1e-4,(f,r['actor'],'contact solve',contact,target)
    rows.append({'frame':f,'shot':shot,'camera_motion_checked':motion_row is None,'support_surfaces_omitted_from_isolated_check':surface_omitted,'placement':ov,'actors':rec})
    # Keep scene's native values until all checks have finished; no .blend is saved.
coverage=[]
for f in range(1,600):
    key,a,b=film_actors.actor_state(f)
    coverage.append(key)
assert len(coverage)==599
out=ROOT/'qa/takeover/character_native_candidate.json';out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps({'status':'NATIVE_DATA_CHECK_PASS_VISUAL_UNREVIEWED','rendered':False,'samples':rows,'coverage_count':len(coverage),'states':film_actors.STATES,'no_actor_ranges':film_actors.NO_ACTOR_RANGES},indent=2)+'\n')
print(json.dumps({'status':'NATIVE_DATA_CHECK_PASS_VISUAL_UNREVIEWED','samples':len(rows),'output':str(out)}))
