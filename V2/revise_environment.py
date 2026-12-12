from pathlib import Path
p=Path('project/V2/build.py');s=p.read_text()
s=s.replace('existing downloaded CC0 GLB assets','existing downloaded freely licensed GLB assets').replace(" if slug=='spectral':return 'https://github.com/JaronKBragg7337/spectral-gt-rs'", " if slug=='spectral':return 'https://github.com/JaronKBragg7337/spectral-gt-rs'\n if slug=='nissan_skyline_r34':return 'https://sketchfab.com/3d-models/nissan-skyline-r34-gt-r-ff8fb2251dfa4bb9979e7022c5a6666c'")
s=s.replace("o['method']='V2 imported existing CC0 mesh'", "o['method']='V2 imported existing freely licensed mesh';o['asset_license']='CC-BY-4.0' if slug=='nissan_skyline_r34' else 'CC0-1.0'")
s=s.replace("'license':'CC0-1.0','objects'", "'license':'CC-BY-4.0' if slug=='nissan_skyline_r34' else 'CC0-1.0','objects'")
a=s.index("fixture,fiobs=asset('neon-alley-covered-end'")
b=s.index("# Gym/detail assets",a)
s=s[:a]+'''fixture,fiobs=asset('warehouse','clean',(0,1,0),scale=(.20,.45,.45))
for ob in list(fiobs):
 if ob.type=='MESH' and ob.name.split('.')[0] not in ['lights','structure']:
  bpy.data.objects.remove(ob,do_unlink=True);fiobs.remove(ob)
bpy.context.view_layer.update()
for ob in fiobs:
 if ob.type!='MESH':continue
 inv=ob.matrix_world.inverted();bm=bmesh.new();bm.from_mesh(ob.data)
 delete=[f for f in bm.faces if sum((ob.matrix_world@v.co).z for v in f.verts)/len(f.verts)<3.75]
 bmesh.ops.delete(bm,geom=delete,context='FACES')
 for v in bm.verts:
  w=ob.matrix_world@v.co;w.z=4.35+(w.z-4.35)*.20;v.co=inv@w
 bm.to_mesh(ob.data);bm.free()
 if ob.name.startswith('structure'):assign_mat([ob],DARK)
''' +s[b:]
a=s.index("CAR,carobs=asset('spectral'")
b=s.index("if (ASSETS/'convertible.glb').exists():",a)
s=s[:a]+'''CAR,carobs=asset('nissan_skyline_r34','clean',(-1.2,-.6,.03),scale=1.38,rot=math.pi)
# Existing CC-BY Nissan body geometry and UV maps retained; metallic silver repaint.
for o in carobs:
 if o.type=='MESH':
  for slot in o.material_slots:
   m=slot.material
   if not m or not m.use_nodes:continue
   bs=m.node_tree.nodes.get('Principled BSDF')
   if bs:
    color=bs.inputs['Base Color'].default_value
    if color[2]>.25 and color[0]<.05 and color[1]<.15:
     new=m.copy();slot.material=new;nb=new.node_tree.nodes.get('Principled BSDF');nb.inputs['Base Color'].default_value=(.46,.49,.51,1);nb.inputs['Metallic'].default_value=.72;nb.inputs['Roughness'].default_value=.22;nb.inputs['Coat Weight'].default_value=.55
''' +s[b:]
a=s.index("wreck,wrobs=asset('wrecked-sedan'")
s=s[:a]+'''# Reuse the imported warehouse window mesh as the cleaned tall factory windows.
for src in ruobs:
 if src.type=='MESH' and src.name.split('.')[0]=='windows':
  ob=src.copy();ob.data=src.data.copy();ob.name='Clean side windows from abandoned warehouse';GROUPS['clean'].objects.link(ob);ob.parent=None;ob.matrix_world=src.matrix_world.copy();inv=ob.matrix_world.inverted()
  bm=bmesh.new();bm.from_mesh(ob.data)
  bad=[f for f in bm.faces if sum((ob.matrix_world@v.co).x for v in f.verts)/len(f.verts)<3]
  bmesh.ops.delete(bm,geom=bad,context='FACES')
  for v in bm.verts:
   w=ob.matrix_world@v.co;w.x=3.87+(w.x-4.2)*.18;w.z=1.9+(w.z-1.60)*1.6;v.co=inv@w
  bm.to_mesh(ob.data);bm.free()
  for slot in ob.material_slots:
   if slot.material:
    slot.material=pbr('V2 clean industrial window glass',(.055,.075,.09),.18,.4) if 'glass' in slot.material.name else DARK
  ob['derivation']='Copied existing window source, removed opposite wall windows, rescaled tall, cleaned material'

''' +s[a:]
s=s.replace('Every visible mesh derives from the CC0 source recorded', 'Every visible mesh derives from the freely licensed source recorded')
p.write_text(s)
