from pathlib import Path
p=Path('project/V2/build_r07_candidate.py');s=p.read_text()
s=s.replace("goals={'R':(-.29,-.06,1.02+breath),'L':(.29,-.06,1.02+breath)}", "goals={'R':(-.22,-.04,.89+breath),'L':(.22,-.04,.89+breath)}")
s=s.replace("axis=Vector((-.12,.18,1)).normalized()", "axis=Vector((-.12,-.18,1)).normalized()")
s=s.replace("[('R',1.20),('L',.93)]", "[('R',1.20),('L',1.02)]")
s=s.replace("hero((1.5,-6.1,0),math.pi*.8,'idle',2);friend((.3,-7.0,0),0,'shrug',3)", "hero((1.5,-6.1,0),-.9273,'idle',2);friend((.3,-7.0,0),2.2143,'shrug',3)")
s=s.replace("camera((-1.1,5.4,1.8),(.1,1.3,1.15),26)", "camera((-3.55,4.8,1.8),(.15,2.1,1.1),26)")
s=s.replace("for i in range(22):", "for i in range(63):")
# Constant-color fabrics have no Base Color links; preserve normal/roughness and recolor fallback.
old="hs.inputs['Value'].default_value=.8;lk.new(src,hs.inputs['Color']);lk.new(hs.outputs[0],bs.inputs['Base Color'])"
s=s.replace(old,old+"\n    elif bs:bs.inputs['Base Color'].default_value=(.24,.255,.27,1);bs.inputs['Roughness'].default_value=.87")
# Knee foot rig scale handling prevents inherited anisotropic shear.
s=s.replace("arm.animation_data_clear()\n for b", "arm.animation_data_clear()\n for b in arm.data.bones:\n  if b.name.startswith(('calf_','foot_')):b.inherit_scale='NONE'\n for b")
s=s.replace("ankle=Vector((hip.x,.20,.43))", "ankle=Vector((hip.x,.20,.44))")
# Pose fingers around the existing handheld remote rather than leaving fingers spread.
s=s.replace("if kind=='cross':\n  for b", "if kind in ['cross','remote']:\n  for b")
# Proper curved monitor: remove old combined monitor parts and bend a complete separate existing model.
a=s.index("screens=[o for o in dsobs")
b=s.index("asset('smartphone','clean'",a)
s=s[:a]+'''screens=[o for o in dsobs if o.type=='MESH' and o.name.split('.')[0]=='screen']
for screen in screens:
 points=[screen.matrix_world@Vector(v)for v in screen.bound_box];cx=(min(v.x for v in points)+max(v.x for v in points))/2;cy=(min(v.y for v in points)+max(v.y for v in points))/2
 for body in dsobs:
  if body.type!='MESH' or body==screen:continue
  comps=mesh_components(body.data);parts={}
  for v in body.data.vertices:parts.setdefault(comps[v.index],[]).append(body.matrix_world@v.co)
  doomed=set()
  for ci,pts in parts.items():
   lo=[min(v[i]for v in pts)for i in range(3)];hi=[max(v[i]for v in pts)for i in range(3)];mid=[(a+b)/2 for a,b in zip(lo,hi)]
   if mid[2]>.86 and abs(mid[0]-cx)<.25 and abs(mid[1]-cy)<.45:doomed.add(ci)
  bm=bmesh.new();bm.from_mesh(body.data);bm.verts.ensure_lookup_table();bad=[f for f in bm.faces if comps[f.verts[0].index]in doomed];bmesh.ops.delete(bm,geom=bad,context='FACES');bm.to_mesh(body.data);bm.free()
 bpy.data.objects.remove(screen,do_unlink=True)
MONITOR,moobs=asset('desktop-monitor','clean',(2.98,4.2,.79),scale=(1.7,1,1.1),rot=-math.pi/2)
bpy.context.view_layer.update()
for ob in moobs:
 if ob.type!='MESH' or ob.name.split('.')[0]not in ['display','screen']:continue
 matrix=ob.matrix_world.copy();inv=matrix.inverted();bm=bmesh.new();bm.from_mesh(ob.data)
 edges=[e for e in bm.edges if ((matrix@e.verts[0].co)-(matrix@e.verts[1].co)).length>.065]
 bmesh.ops.subdivide_edges(bm,edges=edges,cuts=10,use_grid_fill=True)
 for v in bm.verts:
  w=matrix@v.co;d=w.y-4.2;w.x-=d*d*.30;v.co=inv@w
 bm.to_mesh(ob.data);bm.free()
 if ob.name.split('.')[0]=='screen':assign_mat([ob],MONITOR_MAT)
 ob['derivation']='Complete existing desktop monitor display and casing bent together; existing UV preserved'
''' +s[b:]
s=s.replace("(2.0,2.9,0),rot=-.6", "(2.0,3.3,0),rot=-.6")
# Keep only sparse long existing structural rails, replacing old high-bay light disks.
s=s.replace("ob.name.split('.')[0] not in ['lights','structure']", "ob.name.split('.')[0] not in ['structure']")
a=s.index("# Gym/detail assets")
s=s[:a]+'''# Select existing long frame members as a sparse overhead conduit layout.
for ob in fiobs:
 if ob.type!='MESH' or not ob.name.startswith('structure'):continue
 comps=mesh_components(ob.data);parts={}
 for v in ob.data.vertices:parts.setdefault(comps[v.index],[]).append(ob.matrix_world@v.co)
 xs=[];ys=[];bounds={}
 for ci,pts in parts.items():
  lo=Vector(tuple(min(v[i]for v in pts)for i in range(3)));hi=Vector(tuple(max(v[i]for v in pts)for i in range(3)));d=hi-lo;mid=(hi+lo)/2;bounds[ci]=(d,mid)
  if d.x>6 and d.y<.3:ys.append(mid.y)
  if d.y>9 and d.x<.3:xs.append(mid.x)
 chosen_x=[min(xs,key=lambda x:abs(x-target))for target in [-2.7,2.7]]if xs else[];chosen_y=[min(ys,key=lambda y:abs(y-target))for target in [-2,2,5.5]]if ys else[]
 keep={ci for ci,(d,mid)in bounds.items()if(d.x>6 and any(abs(mid.y-y)<.15 for y in chosen_y))or(d.y>9 and any(abs(mid.x-x)<.15 for x in chosen_x))}
 bm=bmesh.new();bm.from_mesh(ob.data);bm.verts.ensure_lookup_table();bad=[f for f in bm.faces if comps[f.verts[0].index]not in keep];bmesh.ops.delete(bm,geom=bad,context='FACES');bm.to_mesh(ob.data);bm.free()
 assign_mat([ob],DARK)
# One complete LED strip and housing extracted from a downloaded repair workshop,
# then instanced four times. No new light-fixture mesh is constructed.
LEDKIT,ledobs=asset('workshop-building','clean',(0,0,0),scale=1)
bpy.context.view_layer.update()
fitting=next(o for o in ledobs if o.type=='MESH'and o.name.split('.')[0]=='fittings');components=mesh_components(fitting.data);parts={}
for poly in fitting.data.polygons:parts.setdefault(components[poly.vertices[0]],[]).append(poly)
choices=[]
for ci,faces in parts.items():
 pts=[fitting.matrix_world@fitting.data.vertices[i].co for f in faces for i in f.vertices];lo=Vector(tuple(min(v[k]for v in pts)for k in range(3)));hi=Vector(tuple(max(v[k]for v in pts)for k in range(3)));d=hi-lo
 if any('lamp'==fitting.data.materials[f.material_index].name.split('.')[0]for f in faces)and d.y>1 and d.x<.3 and lo.z>3:choices.append((ci,lo,hi))
ci,lo,hi=min(choices,key=lambda x:abs((x[1].x+x[2].x)/2)+abs((x[1].y+x[2].y)/2+3.9)*.1);origin=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))
for ob in list(ledobs):
 if ob.type!='MESH':continue
 if ob.name.split('.')[0]not in ['body','fittings']:bpy.data.objects.remove(ob,do_unlink=True);ledobs.remove(ob);continue
 bm=bmesh.new();bm.from_mesh(ob.data);bad=[]
 for f in bm.faces:
  w=sum((ob.matrix_world@v.co for v in f.verts),Vector())/len(f.verts)
  if not(lo.x-.08<w.x<hi.x+.08 and lo.y-.08<w.y<hi.y+.08 and lo.z-.01<w.z<hi.z+.15):bad.append(f)
 bmesh.ops.delete(bm,geom=bad,context='FACES');bm.to_mesh(ob.data);bm.free();matrix=ob.matrix_world.copy();ob.parent=LEDKIT;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix.Translation(-origin)@matrix
 ob['derivation']='Existing workshop LED strip/housing extracted and reused on ceiling'
LEDKIT.location=(0,-2,4.16);LEDKIT.rotation_euler[2]=math.pi/2;LEDKIT.parent=fixture;LEDKIT.matrix_parent_inverse=fixture.matrix_world.inverted()
for i,loc in enumerate([(0,1.5,4.16),(-1.7,5.0,4.16),(1.7,5.0,4.16)]):
 clone=LEDKIT.copy();GROUPS['clean'].objects.link(clone);clone.location=loc;mapping={LEDKIT:clone}
 for old in LEDKIT.children_recursive:
  ob=old.copy();ob.data=old.data;GROUPS['clean'].objects.link(ob);mapping[old]=ob;ob.parent=mapping.get(old.parent,clone)
''' +s[a:]
# Explicit taillamp treatment; cabin/headlight glass remain separate and unchanged.
a=s.index("# Existing electric-GT active spoiler")
s=s[:a]+'''for ob in carobs:
 if ob.type!='MESH':continue
 if 'taillightglass' in ob.name:
  for slot in ob.material_slots:
   if slot.material:
    ma=slot.material.copy();slot.material=ma;bs=ma.node_tree.nodes.get('Principled BSDF')
    if bs:bs.inputs['Base Color'].default_value=(.60,.60,.60,1);bs.inputs['Alpha'].default_value=.10;bs.inputs['Roughness'].default_value=.06
 elif 'taillight_' in ob.name:
  for slot in ob.material_slots:
   if slot.material and 'taillight_2017' in slot.material.name:
    ma=slot.material.copy();slot.material=ma;nd=ma.node_tree.nodes;lk=ma.node_tree.links;bs=nd.get('Principled BSDF')
    if bs and bs.inputs['Base Color'].is_linked:
     src=bs.inputs['Base Color'].links[0].from_socket;hs=nd.new('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=.1;hs.inputs['Value'].default_value=1.6;mix=nd.new('ShaderNodeMixRGB');mix.blend_type='SCREEN';mix.inputs[0].default_value=.65;mix.inputs[2].default_value=(.18,.18,.18,1);lk.new(src,hs.inputs['Color']);lk.new(hs.outputs[0],mix.inputs[1]);lk.new(mix.outputs[0],bs.inputs['Base Color']);bs.inputs['Metallic'].default_value=.5;bs.inputs['Roughness'].default_value=.25
''' +s[a:]
p.write_text(s)
