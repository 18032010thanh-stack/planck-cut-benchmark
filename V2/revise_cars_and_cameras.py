from pathlib import Path
p=Path('project/V2/build.py');s=p.read_text()
s=s.replace("if slug=='nissan_gtr_r35':return", "if slug=='honda_nsx_1990':return 'https://sketchfab.com/3d-models/honda-nsx-1990-1cc15628a00a4739a6b6c01128927c8d'\n if slug=='nissan_gtr_r35':return")
s=s.replace("if slug=='nissan_gtr_r35' else 'CC0-1.0'", "if slug in ['nissan_gtr_r35','honda_nsx_1990'] else 'CC0-1.0'")
s=s.replace("CONC=concrete('V2 concrete edited shader',(.43,.44,.43),23)", "CONC=concrete('V2 concrete edited shader',(.21,.22,.22),23)")
s=s.replace("FLOOR=concrete('V2 polished concrete',(.58,.58,.56),18,.43)", "FLOOR=concrete('V2 polished concrete',(.39,.40,.39),18,.43)")
s=s.replace("new.node_tree.nodes.get('Principled BSDF');nb.inputs['Base Color'].default_value=(.46,.49,.51,1);nb.inputs['Metallic'].default_value=.72;nb.inputs['Roughness'].default_value=.22;nb.inputs['Coat Weight'].default_value=.55", "new.node_tree.nodes.get('Principled BSDF');nb.inputs['Base Color'].default_value=(.28,.30,.32,1);nb.inputs['Metallic'].default_value=.72;nb.inputs['Roughness'].default_value=.32;nb.inputs['Coat Weight'].default_value=.3")
s=s.replace("else 400", "else 200")
s=s.replace("w.z=1.9+(w.z-1.60)*1.6", "w.z=.95+(w.z-1.60)*2.5")
s=s.replace("(0,18,0),scale=(.78,.78,.72)", "(0,12,0),scale=(.9,.9,.82)")
s=s.replace("(0,21,0),scale=(1.35,1.15,.75)", "(0,19,0),scale=(1.35,1.15,.75)")
s=s.replace("hs.inputs['Value'].default_value=1.7", "hs.inputs['Value'].default_value=3.1")
s=s.replace("hero((-1.0,-3.6,0),math.pi,'cross',0)", "hero((-.95,-4.2,0),math.pi,'idle',0)")
s=s.replace("camera((-.55,-5.8,1.65),(0,18,3.7 if housetype=='cottage' else 4.6),26)", "camera((-.55,-5.8,1.65),(0,14,2.9 if housetype=='cottage' else 4.6),26)")
s=s.replace("groups('clean');camera((-3.1,-4.0+u*.2,1.8),(-.3,3.1,1.8),25)", "groups('clean');camera((1.5,-5.5+u*.2,2.2),(-.5,2.6,1.8),24)")
# Replace retro convertible with independently sourced existing NSX, preserving provenance.
a=s.index("if (ASSETS/'convertible.glb').exists():")
b=s.index("CLEAN_FURNITURE=",a)
s=s[:a]+'''# Existing electric-GT active spoiler becomes the R35 rear wing; all source mesh retained.
SPOILER,spobs=asset('electric-gt','clean',(0,0,0),scale=1)
bpy.context.view_layer.update()
for ob in list(spobs):
 if ob.type=='MESH' and 'spoiler_mesh' not in ob.name:bpy.data.objects.remove(ob,do_unlink=True);spobs.remove(ob)
wingmesh=next(ob for ob in spobs if ob.type=='MESH');matrix=wingmesh.matrix_world.copy();wingmesh.parent=None;wingmesh.matrix_world=matrix
pts=[matrix@Vector(v)for v in wingmesh.bound_box];origin=Vector(((min(p.x for p in pts)+max(p.x for p in pts))/2,(min(p.y for p in pts)+max(p.y for p in pts))/2,min(p.z for p in pts)))
wingmesh.parent=CAR;wingmesh.matrix_parent_inverse=Matrix.Identity(4);wingmesh.matrix_basis=Matrix.Translation(Vector((0,1.96,1.0)))@Matrix.Diagonal((1.6,1.4,1.8,1))@Matrix.Translation(-origin)@matrix;assign_mat([wingmesh],DARK);wingmesh['derivation']='Existing electric-GT spoiler mesh rescaled as R35 rear wing'
CAR2,car2obs=asset('honda_nsx_1990','clean',(0,0,0),scale=1.47)
bpy.context.view_layer.update()
for ob in car2obs:
 if ob.type!='MESH':continue
 # Existing roof and side glazing removed as a documented targa conversion.
 bm=bmesh.new();bm.from_mesh(ob.data)
 bad=[]
 for f in bm.faces:
  w=sum((ob.matrix_world@v.co for v in f.verts),Vector())/len(f.verts)
  glass=any(m and ('Material.004'==m.name or 'Material.005'==m.name)for m in ob.data.materials)
  if (w.z>.95 and -.30<w.y<.88) or (glass and w.z>.74 and w.y>-.30):bad.append(f)
 bmesh.ops.delete(bm,geom=bad,context='FACES');bm.to_mesh(ob.data);bm.free()
 ob['derivation']='Original NSX mesh; roof section removed for targa, white source paint retained'
# The NSX interior reuses the original R35 seats, independently modified inside V2.
bpy.context.view_layer.update();cinv=CAR.matrix_world.inverted()
for side,x in [('FL',-.27),('FR',.27)]:
 parts=[ob for ob in carobs if ob.type=='MESH' and ('r35_seat_'+side+'_2017') in ob.name]
 if not parts:continue
 pts=[cinv@ob.matrix_world@Vector(v)for ob in parts for v in ob.bound_box];origin=Vector(((min(v.x for v in pts)+max(v.x for v in pts))/2,(min(v.y for v in pts)+max(v.y for v in pts))/2,min(v.z for v in pts)))
 for src in parts:
  ob=src.copy();ob.data=src.data.copy();GROUPS['clean'].objects.link(ob);ob.name='NSX reused licensed seat '+side+' '+src.name;ob.parent=CAR2;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix.Translation(Vector((x,.12,.22)))@Matrix.Scale(.65,4)@Matrix.Translation(-origin)@cinv@src.matrix_world
  for slot in ob.material_slots:
   if slot.material and 'leather' in slot.material.name:
    ma=slot.material.copy();slot.material=ma;bs=ma.node_tree.nodes.get('Principled BSDF')
    if bs:
     for link in list(bs.inputs['Base Color'].links):ma.node_tree.links.remove(link)
     bs.inputs['Base Color'].default_value=(.48,.008,.012,1);bs.inputs['Roughness'].default_value=.5
  ob['derivation']='Existing licensed R35 seat geometry reused in edited NSX; red leather repaint'
CAR2.location=(1.35,-.5,0);CAR2.rotation_euler[2]=math.pi
''' +s[b:]
# Bed source editing: low dark frame, desaturated rumpled linens, original cloth geometry.
s=s.replace("scale=(1.8,1,.8));tint_textures(bdobs,(.45,.47,.48),.75)", """scale=(1.8,1,.58));tint_textures(bdobs,(.45,.47,.48),.75)
bpy.context.view_layer.update()
for ob in bdobs:
 if ob.type!='MESH':continue
 if ob.name.startswith('frame'):
  bm=bmesh.new();bm.from_mesh(ob.data);bad=[f for f in bm.faces if sum((ob.matrix_world@v.co).z for v in f.verts)/len(f.verts)>.28];bmesh.ops.delete(bm,geom=bad,context='FACES');bm.to_mesh(ob.data);bm.free();assign_mat([ob],DARK)
 else:
  for ma in ob.data.materials:
   if ma and ma.use_nodes:
    bs=ma.node_tree.nodes.get('Principled BSDF')
    if bs and bs.inputs['Base Color'].is_linked:
     nd=ma.node_tree.nodes;lk=ma.node_tree.links;src=bs.inputs['Base Color'].links[0].from_socket;hs=nd.new('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=0;hs.inputs['Value'].default_value=.8;lk.new(src,hs.inputs['Color']);lk.new(hs.outputs[0],bs.inputs['Base Color'])""")
# Bind hands to the actual existing broom handle during cleaning.
s=s.replace("BROOM.location=(.6+math.sin(t*10)*.2,-1.5,.03);BROOM.rotation_euler=(.30,.60,math.pi/2)", """BROOM.location=(.6+math.sin(t*10)*.2,-1.5,.015);axis=Vector((-.12,.18,1)).normalized();BROOM.rotation_euler=Vector((0,0,1)).rotation_difference(axis).to_euler();bpy.context.view_layer.update()
   for side,height in [('R',1.20),('L',.93)]:
    world=BROOM.location+axis*height;local=H['arm'].matrix_world.inverted()@world;arm_target(H,side,local,(1 if side=='L' else -1,-.2,-.3),(1 if side=='L' else -1,0,0))""")
s=s.replace(".35*math.sin((frame-282)/10*math.pi)", ".65*math.sin((frame-282)/10*math.pi)")
s=s.replace("BROOM.location=(.5,-.1,1.5);BROOM.rotation_euler=(0,.25,0)", """bpy.context.view_layer.update();hand=H['arm'].matrix_world@H['arm'].pose.bones['hand_R'].head;BROOM.location=hand+Vector((0,0,1.35));BROOM.rotation_euler=(0,math.pi,0)
   target=H['arm'].matrix_world.inverted()@(hand+Vector((0,0,.12)));arm_target(H,'L',target,(1,-.2,-.3),(1,0,0),1.1)""")
# Controlled shared rendering profile for the production comparison.
s=s.replace("random.seed(12612)", "sys.path.insert(0,str(ROOT.parent/'shared/tools'))\nfrom render_profile import apply_cycles_profile\nRENDER_PROFILE=apply_cycles_profile(S,args.samples,args.denoise,threads=4) if args.engine=='CYCLES' else {}\nrandom.seed(12612)")
s=s.replace("'engine':args.engine},open", "'engine':args.engine,'controlled_render_profile':RENDER_PROFILE},open")
p.write_text(s)
