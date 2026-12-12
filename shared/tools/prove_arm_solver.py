import bpy,json,math,hashlib,collections
from mathutils import Vector,Matrix
arm=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE' and o.parent and o.parent.name=='hero')
arm.animation_data_clear()
def reset():
 for b in arm.pose.bones:b.matrix_basis=Matrix.Identity(4)
 bpy.context.view_layer.update()
def solve(side,wrist,hint,method):
 upper=arm.pose.bones['upperarm_'+side];fore=arm.pose.bones['forearm_'+side];hand=arm.pose.bones['hand_'+side]
 shoulder=arm.data.bones[upper.name].head_local.copy();w=Vector(wrist);delta=w-shoulder;l1=upper.bone.length;l2=fore.bone.length;dist=max(.02,min(delta.length,l1+l2-.005));axis=delta.normalized();w=shoulder+axis*dist
 hint=Vector(hint);perp=(hint-axis*hint.dot(axis)).normalized();a=(l1*l1-l2*l2+dist*dist)/(2*dist);h=math.sqrt(max(.00001,l1*l1-a*a));elbow=shoulder+axis*a+perp*h
 desired={}
 for b,a0,a1 in [(upper,shoulder,elbow),(fore,elbow,w),(hand,w,w+Vector((1 if side=='R' else -1,0,0))*hand.bone.length)]:
  rd=(b.bone.tail_local-b.bone.head_local).normalized();q=rd.rotation_difference((a1-a0).normalized())@b.bone.matrix_local.to_quaternion();M=Matrix.Translation(a0)@q.to_matrix().to_4x4();desired[b.name]=M
  if method=='basis':
   b.matrix_basis=b.bone.convert_local_to_pose(M,b.bone.matrix_local,parent_matrix=desired.get(b.parent.name,b.parent.matrix),parent_matrix_local=b.parent.bone.matrix_local,invert=True)
  else:
   b.matrix=M
   if method=='updates':bpy.context.view_layer.update()
 bpy.context.view_layer.update()
 return {'side':side,'method':method,'upper_tail_fore_head_gap':(upper.tail-fore.head).length,'fore_tail_hand_head_gap':(fore.tail-hand.head).length,'wrist_target_error':(hand.head-w).length,'upper_head_error':(upper.head-shoulder).length}
results=[]
for method in ['original','updates','basis']:
 reset()
 for side,wrist,hint in [('R',(.14,-.28,1.23),(-1,-.2,-.3)),('L',(-.14,-.25,1.19),(1,-.2,-.3))]:results.append(solve(side,wrist,hint,method))
print('ARM_SOLVER_PROOF',json.dumps(results))
images=[]
for i in bpy.data.images:
 if i.source=='VIEWER':continue
 images.append({'name':i.name,'size':list(i.size),'channels':i.channels,'float_estimate_bytes':i.size[0]*i.size[1]*max(i.channels,4)*4,'source_path':i.filepath,'packed':bool(i.packed_file)})
scene={'objects':len(bpy.data.objects),'meshes':len(bpy.data.meshes),'meshvertices':sum(len(m.vertices) for m in bpy.data.meshes),'meshpolygons':sum(len(m.polygons) for m in bpy.data.meshes),'materials':len(bpy.data.materials),'images':images,'image_float_bytes':sum(i['float_estimate_bytes'] for i in images),'lights':[(o.name,o.data.type,o.hide_render) for o in bpy.context.scene.objects if o.type=='LIGHT']}
print('SCENE_MEMORY_AUDIT',json.dumps(scene))
