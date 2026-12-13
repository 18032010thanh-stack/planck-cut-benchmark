"""Focused native geometry checks after actual first-risk images. No render."""
import hashlib,json,sys
from pathlib import Path
from types import SimpleNamespace
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'V2/foundation'))
from build_v3 import configure,character_placement,SOURCE_SNAPSHOT
from film_environment import build_environment
from cameras_v3 import install_camera
import film_actors

def setup(shot,frame,actor=False):
    film_actors._SYSTEMS.clear();bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;configure(s,SimpleNamespace(samples=4,width=1080,height=1920))
    env=build_environment(shot,frame);camera=install_camera(s,shot)
    records=film_actors.install_actor_for_frame(s,frame,camera,character_placement(frame),bake=False)if actor else []
    s.frame_set(frame);bpy.context.view_layer.update();return s,env,records

def pixel(s,p):
    q=world_to_camera_view(s,s.camera,Vector(p));return [q.x*1080,(1-q.y)*1920,q.z]

def direction(s,xy):
    x,y=xy;cam=s.camera
    v=Vector(((x/1080-.5)*36*(1080/1920)/cam.data.lens,(.5-y/1920)*36/cam.data.lens,-1)).normalized()
    return cam.matrix_world.to_3x3()@v

def visible_hit(s,origin,d,maximum=200):
    origin=Vector(origin);travelled=0
    for i in range(80):
        h,loc,no,ix,ob,ma=s.ray_cast(bpy.context.evaluated_depsgraph_get(),origin,d,distance=maximum-travelled)
        if not h:return None
        step=(loc-origin).length;travelled+=step
        if ob.hide_render or ob.get('authored_curve') or 'dust'in ob.name or 'glazing'in ob.name:
            origin=loc+d*.003;travelled+=.003;continue
        return {'object':ob.name,'source_asset':ob.get('source_asset',ob.get('asset_id')),
                'world_m':list(loc),'distance_m':travelled}
    return {'skipped_hit_limit':True}

def mesh_tree(root):
    dg=bpy.context.evaluated_depsgraph_get();vv=[];ff=[];nn=[]
    for ob in root.children_recursive:
        if ob.type!='MESH' or ob.hide_render:continue
        ev=ob.evaluated_get(dg);me=ev.to_mesh();base=len(vv)
        vv.extend(ev.matrix_world@v.co for v in me.vertices)
        for p in me.polygons:ff.append(tuple(base+i for i in p.vertices));nn.append(ob.name)
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(vv,ff),nn,vv

out={'status':'GEOMETRY_ONLY_AFTER_ACTUAL_RISK01_REVIEW','rendered':False,
     'source_hashes':{n:hashlib.sha256(v).hexdigest()for n,v in SOURCE_SNAPSHOT.items()}}
s,env,actors=setup('S12',321,True);actor=actors[0]
root=bpy.data.objects['V4 observed cleanup window_equipment'];tree,names,vs=mesh_tree(root)
contacts=[]
for q in actor['grip_world_anchors']:
    p,n,ix,d=tree.find_nearest(Vector(q));qp=pixel(s,q);pp=pixel(s,p)
    contacts.append({'grip_world_m':q,'nearest_world_m':list(p),'nearest_mesh':names[ix],
                     'distance_m':d,'grip_pixel':qp[:2],'surface_pixel':pp[:2],
                     'pixel_gap':sum((a-b)**2 for a,b in zip(qp[:2],pp[:2]))**.5})
out['F321']={'contacts':contacts,'sole_world_m':actor['contact_world_anchor'],
             'base_visible':any('cast lower cabinet'in o.name and not o.hide_render for o in root.children_recursive)}
s.frame_set(322);bpy.context.view_layer.update()
out['F321']['all_window_equipment_absent322']=all(o.hide_render for o in root.children_recursive if o.type=='MESH')
print(json.dumps({'frame321':out['F321']}),flush=True)

s,env,_=setup('S03',36)
background=[]
for xy in [(950,1040),(1000,1040),(1060,1040),(950,1120),(1000,1120),(1060,1120),(1040,1170)]:
    background.append({'pixel':xy,'first_visible_hit':visible_hit(s,s.camera.location,direction(s,xy))})
sun=bpy.data.objects['EX3 afternoon sun'];sunlight=sun.matrix_world.to_3x3()@Vector((0,0,-1));toward=-sunlight
shadows=[]
for y in [1400,1550,1700,1850]:
    for x in [550,700,850,1000]:
        ray=direction(s,(x,y));origin=s.camera.location;g=origin+ray*((0-origin.z)/ray.z)
        shadows.append({'pixel':[x,y],'ground_world_m':list(g),'sun_ray_hit':visible_hit(s,g+Vector((0,0,.012)),toward)})
out['F36']={'background_samples':background,'shadow_geometry_samples':shadows,
            'sunlight_direction':list(sunlight),'sun_angular_radius_radians':sun.data.angle,
            'shadow_limit':'Triangle/leaf-plane intersections establish physical shadow opportunity; alpha softness and actual final shadow require GitHub render.'}
print(json.dumps({'frame36_background':background,'shadow_hits':sum(r['sun_ray_hit']is not None for r in shadows)}),flush=True)

s,env,actors=setup('S11',255,True);car=env['ruin']['wrecks'][0]
out['F255_car_candidates']=[]
for name,pos,yaw in [('risk01',(-1.5,6.8,.026),-1.12),('near_front_reverse',(-.45,2.8,.026),2.65),
                      ('front_right_reverse',(-.10,2.35,.026),2.65)]:
    car.location=pos;car.rotation_euler.z=yaw;bpy.context.view_layer.update()
    tree,nn,vs=mesh_tree(car);px=[pixel(s,v)for v in vs];pp=[p for p in px if p[2]>.025]
    projected=[min(p[0]for p in pp),min(p[1]for p in pp),max(p[0]for p in pp),max(p[1]for p in pp)]
    front=car.matrix_world@Vector((0,-2.0,.5))
    out['F255_car_candidates'].append({'name':name,'position':pos,'yaw':yaw,'projected_bounds_px':projected,
      'bounds_m':[[min(v[i]for v in vs)for i in range(3)],[max(v[i]for v in vs)for i in range(3)]],
      'front_center_pixel':pixel(s,front),
      'hero_sample_rays':[{'pixel':xy,'hit':visible_hit(s,s.camera.location,direction(s,xy),4.0)}
                          for xy in [(524,840),(300,916),(686,880),(512,1168),(492,1330),(688,1424)]]})
print(json.dumps({'frame255':out['F255_car_candidates']}),flush=True)

s,env,_=setup('S17',461)
out['F461']={'camera_position':list(s.camera.location),'lens_mm':s.camera.data.lens,
 'forecourt_samples':[{'pixel':xy,'first_visible_hit':visible_hit(s,s.camera.location,direction(s,xy))}
                      for xy in [(100,1350),(540,1350),(950,1350),(100,1650),(540,1650),(950,1650),(540,1900)]]}
out['proxy_light_visibility']=[{'name':ob.name,'camera':ob.visible_camera,'glossy':ob.visible_glossy,
 'transmission':ob.visible_transmission}for ob in s.objects if ob.type=='LIGHT'and ob.data.type=='AREA']
print(json.dumps({'frame461':out['F461']}),flush=True)
path=ROOT/'audit/evidence/r03/RISK02_ENVIRONMENT_GEOMETRY.json';path.write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'output':str(path),'rendered':False}),flush=True)
