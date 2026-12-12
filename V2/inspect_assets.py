import bpy,json,os
root=os.path.dirname(__file__)+'/assets'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=root+'/decoded/casual-walker.glb')
for o in bpy.context.scene.objects:
 print('OBJ',o.name,o.type,tuple(o.location),tuple(o.rotation_euler),tuple(o.dimensions))
 if o.type=='ARMATURE':
  for b in o.data.bones: print('BONE',b.name,tuple(b.head_local),tuple(b.tail_local),b.parent.name if b.parent else None)
 if o.type=='MESH':
  print('mesh minmax',min(v.co.z for v in o.data.vertices),max(v.co.z for v in o.data.vertices))
  print('GROUPS',[(g.index,g.name) for g in o.vertex_groups])
  print('MATS',[m.name for m in o.data.materials]);print('MODS',[(m.type,m.name) for m in o.modifiers])
print('IMAGES',[(im.name,tuple(im.size)) for im in bpy.data.images])
