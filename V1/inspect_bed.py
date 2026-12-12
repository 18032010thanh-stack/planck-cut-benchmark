import bpy
s=bpy.context.scene;s.frame_set(555)
for ob in s.objects:
 if ob.get('provenance')=='rumpled-single-bed':
  for c in ob.children_recursive:
   if c.type=='MESH':
    print('BED_OBJECT',c.name)
    for ma in c.data.materials:
     n=ma.node_tree.nodes.get('Principled BSDF');print(ma.name,list(n.inputs['Base Color'].default_value),[(l.from_node.name,l.from_socket.name)for l in n.inputs['Base Color'].links])
