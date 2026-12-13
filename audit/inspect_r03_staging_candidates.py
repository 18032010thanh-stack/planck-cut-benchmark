"""Non-render diagnostics for two specific staging hypotheses; no scene save."""
import hashlib,json,sys
from pathlib import Path
from types import SimpleNamespace
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'V2/foundation'))
from build_v3 import configure,character_placement,SOURCE_SNAPSHOT
from film_environment import build_environment
from cameras_v3 import install_camera
import film_actors

def pixel(s,p):
    q=world_to_camera_view(s,s.camera,Vector(p));return [q.x*1080,(1-q.y)*1920]

def tree(obs):
    dg=bpy.context.evaluated_depsgraph_get();vs=[];fs=[];names=[]
    for ob in obs:
        if ob.type!='MESH' or ob.hide_render:continue
        ev=ob.evaluated_get(dg);m=ev.to_mesh();base=len(vs)
        vs.extend(ev.matrix_world@v.co for v in m.vertices)
        for p in m.polygons:fs.append(tuple(base+i for i in p.vertices));names.append(ob.name)
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(vs,fs),names,vs

def nearest(s,query,t):
    bvh,names,_=t;q=Vector(query);co,normal,ix,d=bvh.find_nearest(q)
    origin=s.camera.matrix_world.translation;ray=(q-origin).normalized()
    hit,_,hi,hd=bvh.ray_cast(origin,ray)
    qp=pixel(s,q);cp=pixel(s,co)
    return {'distance_m':d,'mesh':names[ix],'query_world':list(q),'point_world':list(co),
            'query_pixel':qp,'point_pixel':cp,'pixel_gap':sum((a-b)**2 for a,b in zip(qp,cp))**.5,
            'ray_mesh':names[hi]if hit is not None else None,
            'ray_depth_minus_grip_m':hd-(q-origin).length if hit is not None else None}

def setup(shot,frame):
    film_actors._SYSTEMS.clear();bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;configure(s,SimpleNamespace(samples=4,width=1080,height=1920))
    env=build_environment(shot,frame);cam=install_camera(s,shot)
    rec=film_actors.install_actor_for_frame(s,frame,cam,character_placement(frame),bake=False)[0]
    s.frame_set(frame);bpy.context.view_layer.update()
    return s,env,rec

out={'status':'NUMERICAL_STAGING_HYPOTHESES_NOT_VISUAL_PASS','rendered':False,
     'source_hashes':{n:hashlib.sha256(v).hexdigest()for n,v in SOURCE_SNAPSHOT.items()}}
s,env,actor=setup('S12',321)
root=bpy.data.objects['V4 observed cleanup window_equipment']
out['F321']={'actor':actor,'candidates':[]}
for label,xy in [('current',(3.02,9.9)),('prior_XY_keep_current_yaw_scale',(2.60960,8.17675))]:
    root.location.x,root.location.y=xy;bpy.context.view_layer.update()
    t=tree(root.children_recursive);px=[pixel(s,p)for p in t[2]]
    out['F321']['candidates'].append({'candidate':label,'location':list(root.location),
      'scale':list(root.scale),'yaw':root.rotation_euler.z,
      'projected_bounds_px':[min(p[0]for p in px),min(p[1]for p in px),max(p[0]for p in px),max(p[1]for p in px)],
      'contacts':[nearest(s,q,t)for q in actor['grip_world_anchors']]})

s,env,actor=setup('S13',341)
slab=bpy.data.objects['RESTORED V2 continuous clean ceiling']
out['F341']={'actor':actor,'ceiling_candidates':[],'beam_section_projections':[]}
for label,end in [('current_70_percent',12.6),('ends_on_near_structural_beam',9.25)]:
    slab.scale.y=end/18;slab.location.y=end/2;bpy.context.view_layer.update()
    t=tree([slab]);joints={k:nearest(s,v,t) for k,v in actor['construction_world_landmarks'].items()
      if k in {'head','neck','chest','hip','wrist_near','wrist_far'}}
    out['F341']['ceiling_candidates'].append({'candidate':label,'end_y':end,
      'underside_edge_px':[pixel(s,(x,end,4.8))for x in (-4,0,4)],'joint_queries':joints})
# Identical camera/top/support location; vary only physical section depth in Z.
# No beam geometry is changed. These corner projections separate camera from
# section thickness and give a range for private source-edge measurement.
for zdepth in (.30,.45,.55,.60):
    for ydepth in (.30,.60):
        corners=[(0,y,4.8-z)for y in (9.25-ydepth/2,9.25+ydepth/2) for z in (0,zdepth)]
        px=[pixel(s,p)for p in corners]
        out['F341']['beam_section_projections'].append({'height_m':zdepth,'fore_aft_m':ydepth,
          'center_x_vertical_span_px':max(p[1]for p in px)-min(p[1]for p in px),
          'center_x_edges_px':px})
path=ROOT/'audit/evidence/r03/STAGING_CANDIDATES_F321_F341.json'
path.write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'output':str(path),'rendered':False,
 'drill_candidates':[{'name':r['candidate'],'bbox':r['projected_bounds_px'],
   'gaps':[c['distance_m']for c in r['contacts']]}for r in out['F321']['candidates']],
 'roof_candidates':[{'end_y':r['end_y'],'head_ray_depth':r['joint_queries'].get('head',{}).get('ray_depth_minus_grip_m'),
   'edge':r['underside_edge_px']}for r in out['F341']['ceiling_candidates']],
 'beam_sections':out['F341']['beam_section_projections']}),flush=True)
