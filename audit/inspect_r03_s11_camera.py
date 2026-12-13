"""Compare S11 camera visibility using physical rays, no image rendering."""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
for p in [ROOT/'V2/foundation',ROOT/'V2/candidatecar_v3',ROOT/'shared/tools']:
    sys.path.insert(0,str(p))
from film_environment import build_cleanup

bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.render.engine='CYCLES';s.render.resolution_x=540;s.render.resolution_y=960
env=build_cleanup('S11');s.frame_set(255);bpy.context.view_layer.update()
camdata=bpy.data.cameras.new('S11 geometry camera');camera=bpy.data.objects.new(camdata.name,camdata);s.collection.objects.link(camera);s.camera=camera
camdata.sensor_fit='VERTICAL';camdata.sensor_height=36;camdata.lens=25;camdata.clip_start=.025
terrain=bpy.data.objects['V2 continuous layered debris terrain']

def ray(x,y):
    # 540x960 frame, vertical sensor36, no shift/roll in these candidates.
    v=Vector(((x/540-.5)*36*(540/960)/25,(.5-y/960)*36/25,-1)).normalized()
    return camera.matrix_world.to_3x3()@v

samples={'forehead':(262,420),'near_hand':(150,458),'far_hand':(343,440),
         'chest':(256,584),'hip':(246,665),'front_knee':(344,712),'grounded_knee':(215,830)}
rows=[]
for label,pos,target in [('old',(.3,9,4.6),(-3.9,.2,.65)),
                         ('candidate',(1.5,8,3.5),(-3.7,.5,.8)),
                         ('candidate_front',(1.5,6.7,3.6),(-3.7,.5,.8))]:
    camera.location=pos;camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update()
    direction=ray(215,830)
    hit,p,n,ix=terrain.ray_cast(terrain.matrix_world.inverted()@camera.location,terrain.matrix_world.to_3x3().inverted()@direction)
    if not hit:rows.append({'camera':label,'error':'ground ray misses terrain'});continue
    ground=terrain.matrix_world@p;forward=camera.matrix_world.to_3x3()@Vector((0,0,-1));depth=(ground-camera.location).dot(forward)
    row={'camera':label,'position':list(pos),'target':list(target),'ground_world':list(ground),'camera_depth':depth,'samples':{}}
    for name,xy in samples.items():
        d=ray(*xy);point=camera.location+d*(depth/d.dot(forward));maximum=(point-camera.location).length-.035
        origin=camera.location.copy();travelled=0;block=None
        for k in range(20):
            result=s.ray_cast(bpy.context.evaluated_depsgraph_get(),origin,d,distance=max(0,maximum-travelled))
            h,loc,no,idx,ob,matrix=result
            if not h:break
            travelled+=(loc-origin).length
            if ob.hide_render or 'dust'in ob.name or 'glazing'in ob.name:
                origin=loc+d*.006;travelled+=.006;continue
            block={'object':ob.name,'world':list(loc),'distance':travelled};break
        row['samples'][name]={'target_world':list(point),'blocked_by':block}
    rows.append(row)
out=ROOT/'audit/evidence/r03/S11_CAMERA_RAYS.json';out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps({'status':'RAY_GEOMETRY_ONLY_NOT_VISUAL_PASS','rendered':False,'sample_landmarks':'Approximate current drawing screen locations; exact new A+B pose must be rechecked','rows':rows},indent=2)+'\n')
print(json.dumps({'output':str(out),'rows':rows}),flush=True)
