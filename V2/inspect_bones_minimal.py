import bpy
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath='/workspace/scratch/2a63329d9da4/project/V2/assets/decoded/casual-walker.glb')
a=next(o for o in bpy.data.objects if o.type=='ARMATURE')
for b in a.data.bones:
 if b.name in ['hips','spine','spine1','chest','upperarm_L','thigh_L','calf_L','foot_L','toe_L']:print(b.name,list(b.head_local),list(b.tail_local),b.length)
