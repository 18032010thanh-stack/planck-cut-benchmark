import bpy,ast,math,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
from bpy_extras.object_utils import world_to_camera_view
from mathutils.bvhtree import BVHTree
R=Path('/workspace/scratch/2a63329d9da4/project/V2');S=bpy.context.scene;SOURCE=(R/'build_r08_candidate.py').read_text();T=ast.parse(SOURCE)
for ob in bpy.data.objects:
 if ob.animation_data:ob.animation_data_clear()
for block in list(bpy.data.cameras)+list(bpy.data.armatures):
 if block.animation_data:block.animation_data_clear()
helpers=[n for n in T.body if isinstance(n,ast.FunctionDef)and n.name in ['all_children','vis','arm_target','pose','camera']]
exec(compile(ast.Module(body=helpers,type_ignores=[]),'<candidate helpers>','exec'))
class DummyInput:default_value=None
class DummyMapping:inputs={1:DummyInput()}
def character(name):
 root=bpy.data.objects[name];arm=next(o for o in root.children_recursive if o.type=='ARMATURE');mesh=next(o for o in root.children_recursive if o.type=='MESH'and'outline'not in o.name and len(o.data.vertices)>10000)
 return {'root':root,'arm':arm,'mesh':mesh,'mapping':DummyMapping()}
H,F=character('hero'),character('friend');CAM=S.camera;S.render.resolution_x=360;S.render.resolution_y=640;S.render.resolution_percentage=100
road=bpy.data.objects['four-lane-city-road-12-m'];road.location.y=-11
for o in S.objects:
 if o.type=='EMPTY'and o.parent is None and o.name.startswith('city-sidewalk-guard-fence-12-m'):o.location.y=-5.65
bpy.context.view_layer.update();surfaces=[]
for ob in S.objects:
 if ob.type=='MESH'and ob.get('source_asset')in ['four-lane-city-road-12-m','city-sidewalk-guard-fence-12-m']:
  surfaces.append(BVHTree.FromPolygons([ob.matrix_world@v.co for v in ob.data.vertices],[list(p.vertices)for p in ob.data.polygons]))
def ground(x,y):
 hs=[]
 for tree in surfaces:
  hit=tree.ray_cast(Vector((x,y,5)),Vector((0,0,-1)),10)[0]
  if hit is not None:hs.append(hit.z)
 return max(hs)if hs else 0

def setup(c,xy,yaw,kind='idle'):
 c['root'].location=(*xy,ground(*xy));c['root'].rotation_euler=(0,0,yaw);c['root'].scale=(1,1,1);pose(c,kind,(423-1)/24,2);bpy.context.view_layer.update()
def points(c):
 ob=c['mesh'];names={g.index:g.name for g in ob.vertex_groups};ids={v.index for v in ob.data.vertices if sum(g.weight for g in v.groups if names.get(g.group)in ['head','eye_L','eye_R','jaw'])>.5};ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();pts=[ev.matrix_world@v.co for v in me.vertices];heads=[pts[i]for i in ids];ev.to_mesh_clear();return pts,heads

def screen(pts):
 arr=[world_to_camera_view(S,CAM,p)for p in pts];return [min(v.x for v in arr),min(1-v.y for v in arr),max(v.x for v in arr),max(1-v.y for v in arr)]
forward=Vector((-2.5,-4,0)).normalized();camera_xy=Vector((2.8,-5.5,0));friend_xy=camera_xy+forward*2.25
setup(F,friend_xy.xy,2.43)
for side,x in [('R',-.42),('L',.42)]:arm_target(F,side,(x,-.24,1.10),(1 if side=='L'else-1,-.2,-.3),(0,-.6,.8))
bpy.context.view_layer.update();fp,fh=points(F);pitch=math.radians(44);camera_forward=Matrix.Rotation(.05,3,'Z')@forward;best=None
CAM.location=(*camera_xy.xy,3.5);direction=camera_forward*math.cos(pitch)+Vector((0,0,-math.sin(pitch)));CAM.rotation_euler=direction.to_track_quat('-Z','Y').to_euler();CAM.data.lens=36;bpy.context.view_layer.update()
rot=np.asarray(CAM.matrix_world.to_3x3().transposed());fp_np=np.asarray(fp);fh_np=np.asarray(fh);fp_cam=fp_np@rot.T;fh_cam=fh_np@rot.T
for i in range(2001):
 h=2.5+i*.001;origin=np.asarray([camera_xy.x,camera_xy.y,h])@rot.T;hhc=fh_cam-origin;fpc=fp_cam-origin
 upper=float((hhc[:,1]/-hhc[:,2]).max());lower=float((fpc[:,1]/-fpc[:,2]).min())
 if upper<=0 or lower>=0:continue
 f=(.086*upper+(-.207)*lower)/(upper*upper+lower*lower);err=(.5-f*upper-.414)**2+(.5-f*lower-.707)**2
 if best is None or err<best[0]:best=(err,h,36*f)
err,h,lens=best;CAM.location=(*camera_xy.xy,h);CAM.data.lens=lens;bpy.context.view_layer.update();friend_box=screen(fp);friend_head=screen(fh)
# Solve hero XY to head center .20 and head top .47, using actual deformed mesh.
hero_xy=Vector((2.55,-6.9));yaw=-.713
for iteration in range(8):
 setup(H,hero_xy,yaw);hp,hh=points(H);box=screen(hh);val=Vector(((box[0]+box[2])/2-.175,box[1]-.47));cols=[]
 for axis in [0,1]:
  shifted=[p+Vector((.01 if axis==0 else 0,.01 if axis==1 else 0,0))for p in hh];bb=screen(shifted);vv=Vector(((bb[0]+bb[2])/2-.175,bb[1]-.47));cols.append((vv-val)/.01)
 jac=Matrix(((cols[0][0],cols[1][0]),(cols[0][1],cols[1][1])));step=jac.inverted()@val;hero_xy-=step
setup(H,hero_xy,yaw);hp,hh=points(H)
# Place vertical right edge of an existing gallery-wall at image(.17,.53),worldZ1.45.
vf=CAM.data.view_frame(scene=S);xx=min(v.x for v in vf)+.18*(max(v.x for v in vf)-min(v.x for v in vf));yy=min(v.y for v in vf)+(1-.53)*(max(v.y for v in vf)-min(v.y for v in vf));ray=CAM.matrix_world.to_3x3()@Vector((xx,yy,vf[0].z));edge=CAM.location+ray*((2.8-CAM.location.z)/ray.z);right=CAM.matrix_world.to_3x3()@Vector((1,0,0));width=2.2;center=edge-right*(width/2);center.z=0
s15={'camera_location':list(CAM.location),'camera_target':list(CAM.location+(camera_forward*math.cos(pitch)+Vector((0,0,-math.sin(pitch))))*4),'lens_mm':CAM.data.lens,'friend_root':list(F['root'].location),'friend_head_bbox':friend_head,'friend_body_bbox':friend_box,'hero_root':list(H['root'].location),'hero_head_bbox':screen(hh),'hero_body_bbox':screen(hp),'pillar_right_edge_world':list(edge),'pillar_center':list(center),'pillar_width':width,'pillar_rotation_z':math.atan2(right.y,right.x),'pillar_edge_top_bottom':[screen([Vector((edge.x,edge.y,z))])for z in[0,2.8,4.8]],'friend_lower_grips_local':[[-.42,-.24,1.10],[.42,-.24,1.10]]}
# Existing S16 front-shot base, local lower remote grip. Solve look target x/z
# for hero head centre .78 and top .32; height/scale camera remains source-reasonable.
setup(H,(1.8,-6.1),-1.0);bpy.context.view_layer.update();hp,hh=points(H);CAM.location=(1.8,-8.2,1.900151);CAM.data.lens=48;target=Vector((1.30,-6.1,1.60))
for iteration in range(12):
 CAM.rotation_euler=(target-CAM.location).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update();box=screen(hh);val=Vector(((box[0]+box[2])/2-.78,box[1]-.32));cols=[]
 for axis in [0,2]:
  tt=target.copy();tt[axis]+=.002;CAM.rotation_euler=(tt-CAM.location).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update();bb=screen(hh);vv=Vector(((bb[0]+bb[2])/2-.78,bb[1]-.32));cols.append((vv-val)/.002)
 jac=Matrix(((cols[0][0],cols[1][0]),(cols[0][1],cols[1][1])));step=jac.inverted()@val;target.x-=step.x;target.z-=step.y
CAM.rotation_euler=(target-CAM.location).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update();vf=CAM.data.view_frame(scene=S);xx=min(v.x for v in vf)+.31*(max(v.x for v in vf)-min(v.x for v in vf));yy=min(v.y for v in vf)+(1-.66)*(max(v.y for v in vf)-min(v.y for v in vf));ray=(CAM.matrix_world.to_3x3()@Vector((xx,yy,vf[0].z))).normalized();shoulder=H['arm'].matrix_world@H['arm'].pose.bones['upperarm_R'].head;near=CAM.location+ray*(shoulder-CAM.location).dot(ray);delta=(near-shoulder).length;goal=near-ray*math.sqrt(max(0,.55*.55-delta*delta));local=H['arm'].matrix_world.inverted()@goal;arm_target(H,'R',local,(-1,-.2,-.3),(0,-.1,1));bpy.context.view_layer.update();hand=H['arm'].matrix_world@H['arm'].pose.bones['hand_R'].head
s16={'camera_location':list(CAM.location),'camera_target':list(target),'lens_mm':CAM.data.lens,'hero_root':list(H['root'].location),'hero_yaw':-1.0,'hero_head_bbox':screen(hh),'hero_body_bbox':screen(hp),'remote_wrist_world':list(hand),'remote_wrist_screen':screen([hand]),'right_grip_local':list(local),'hand_axis_local':list(H['arm'].matrix_world.to_3x3().inverted()@(-(CAM.matrix_world.to_3x3()@Vector((1,0,0)))+Vector((0,0,.20)))),'wrist_target_error_m':(hand-goal).length,'shoulder_to_target_m':(goal-shoulder).length}
report={'source_sha256':hashlib.sha256(SOURCE.encode()).hexdigest(),'scene':bpy.data.filepath,'builder_executed':False,'scene_saved':False,'rendered':False,'s15':s15,'s16':s16};(R/'S15_S16_PROJECTION_PLAN.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
