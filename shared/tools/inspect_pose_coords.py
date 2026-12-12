import bpy,json
from mathutils import Vector,Matrix,Quaternion
arms=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
for arm in arms:
 if 'casual-walker'!=arm.get('source_asset'):continue
 out={'name':arm.name,'parent':arm.parent.name if arm.parent else None,'scale':list(arm.scale),'rotation':list(arm.rotation_euler),'matrix_world':[list(x) for x in arm.matrix_world],'bones':[]}
 for name in ['hips','spine','chest','head','upperarm_R','forearm_R','hand_R','upperarm_L','forearm_L','hand_L']:
  b=arm.data.bones.get(name);p=arm.pose.bones.get(name)
  if b:out['bones'].append({'name':name,'rest_head':list(b.head_local),'rest_tail':list(b.tail_local),'length':b.length,'pose_head':list(p.head),'pose_tail':list(p.tail),'pose_location':list(p.location),'pose_rotation':list(p.rotation_quaternion),'parent':b.parent.name if b.parent else None})
 print('POSE_COORDS',json.dumps(out))
