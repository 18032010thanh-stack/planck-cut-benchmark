"""Solve rigid whole-car staging against authored grips; native geometry only."""
import sys,json,math
from pathlib import Path
from types import SimpleNamespace
import bpy
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'V2/foundation'))
from build_v3 import configure,character_placement
from film_environment import build_environment
from cameras_v3 import install_camera
import film_actors

def setup(shot,frame):
    film_actors._SYSTEMS.clear();bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;configure(s,SimpleNamespace(samples=4,width=1080,height=1920))
    env=build_environment(shot,frame);cam=install_camera(s,shot)
    rec=film_actors.install_actor_for_frame(s,frame,cam,character_placement(frame),bake=False)[0]
    s.frame_set(frame);bpy.context.view_layer.update();return s,env,rec

def local_tree(root):
    inv=root.matrix_world.inverted();dg=bpy.context.evaluated_depsgraph_get();vv=[];ff=[];names=[]
    for ob in root.children_recursive:
        if ob.type!='MESH':continue
        ev=ob.evaluated_get(dg);me=ev.to_mesh();base=len(vv)
        vv.extend(inv@ev.matrix_world@v.co for v in me.vertices)
        for p in me.polygons:ff.append(tuple(base+i for i in p.vertices));names.append(ob.name)
        ev.to_mesh_clear()
    lo=[min(v[i]for v in vv)for i in range(3)];hi=[max(v[i]for v in vv)for i in range(3)]
    corners=[Vector((x,y,z))for x in (lo[0],hi[0])for y in (lo[1],hi[1])for z in (lo[2],hi[2])]
    return BVHTree.FromPolygons(vv,ff),names,corners,vv

def sweep(root,grips,yaws,xs,ys,rear=False):
    tree,names,corners,vertices=local_tree(root);scale=root.scale.x;best=[]
    for yaw in yaws:
        r=Matrix.Rotation(yaw,3,'Z');inv=r.transposed()
        cc=[r@(v*scale)for v in corners];mnx=min(v.x for v in cc);mxx=max(v.x for v in cc)
        for x in xs:
            if x+mnx < -3.99 or x+mxx>3.99:continue
            for y in ys:
                pos=Vector((x,y,.025));rows=[];cost=0
                for q in grips:
                    local=(inv@(Vector(q)-pos))/scale;co,no,ix,d=tree.find_nearest(local)
                    if co is None:break
                    world=pos+r@(co*scale);gap=(world-Vector(q)).length
                    cost+=gap*gap
                    if rear and co.y<1.0:cost+=(1.0-co.y)**2
                    rows.append({'distance_m':gap,'mesh':names[ix],'local_point':list(co),'world_point':list(world)})
                if len(rows)!=len(grips):continue
                best.append((cost,{'yaw':yaw,'position':list(pos),'contacts':rows,
                  'bounds_x':[x+mnx,x+mxx]}))
    best.sort(key=lambda p:p[0]);return [{'cost':c,**r}for c,r in best[:5]]

s,env,rec=setup('S12',300);rear=env['ruin']['wrecks'][1]
rear_result=sweep(rear,rec['grip_world_anchors'],[-.95+i*.025 for i in range(19)],
                  [-2.6+i*.05 for i in range(35)],[6.8+i*.05 for i in range(55)],True)
print('REAR',json.dumps(rear_result),flush=True)
rec=film_actors.install_actor_for_frame(s,305,s.camera,character_placement(305),bake=False)[0]
near=env['ruin']['wrecks'][0]
near_result=sweep(near,rec['grip_world_anchors'],[-.40+i*.025 for i in range(27)],
                 [-2.85+i*.025 for i in range(25)],[2.7+i*.025 for i in range(37)])
print('NEAR',json.dumps(near_result),flush=True)

s,env,rec=setup('S11',255);cam=s.camera;cam.animation_data_clear();cam.location=(1.5,8,4.45)
target=Vector((-1.5,.5,-1.15));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
car=env['ruin']['wrecks'][0];car.animation_data_clear();car.location=(-2.3,2.8,.12);car.rotation_euler.z=3.1
bpy.context.view_layer.update()
rec=film_actors.install_actor_for_frame(s,255,cam,character_placement(255),bake=False)[0]
bpy.context.view_layer.update();tree,names,corners,vv=local_tree(car)
ps=[world_to_camera_view(s,cam,car.matrix_world@v)for v in vv]
pp=[p for p in ps if p.z>.025]
row={'camera_position':list(cam.location),'camera_target':list(target),'lens_mm':cam.data.lens,
     'car_position':list(car.location),'car_yaw':car.rotation_euler.z,
     'car_bbox_px':[min(p.x for p in pp)*1080,(1-max(p.y for p in pp))*1920,
                    max(p.x for p in pp)*1080,(1-min(p.y for p in pp))*1920],
     'actor_depth_m':rec['depth_m'],'actor_ground':rec['contact_world_anchor'],'actor_rays':[]}
for xy in [(524,840),(300,916),(686,880),(512,1168),(492,1330),(688,1424)]:
    x,y=xy;local=Vector(((x/1080-.5)*36*(1080/1920)/25,(.5-y/1920)*36/25,-1)).normalized()
    d=cam.matrix_world.to_3x3()@local;fw=cam.matrix_world.to_3x3()@Vector((0,0,-1))
    maxd=rec['depth_m']/d.dot(fw)-.03;origin=cam.location.copy();travelled=0;hit_name=None
    for i in range(50):
        hit,p,no,ix,ob,m=s.ray_cast(bpy.context.evaluated_depsgraph_get(),origin,d,distance=maxd-travelled)
        if not hit:break
        travelled+=(p-origin).length
        if ob.hide_render or ob.get('authored_curve') or 'dust'in ob.name or 'glazing'in ob.name:
            origin=p+d*.004;travelled+=.004;continue
        hit_name=ob.name;break
    row['actor_rays'].append({'pixel':xy,'foreground_obstruction':hit_name})
print('S11',json.dumps(row),flush=True)
out=ROOT/'audit/evidence/r03/CAR_STAGING_NATIVE_CANDIDATES.json'
out.write_text(json.dumps({'rendered':False,'status':'RIGID_CAR_CANDIDATES_REQUIRE_ACTUAL_IMAGE',
 'F300':rear_result,'F305':near_result,'F255':row},indent=2)+'\n')
