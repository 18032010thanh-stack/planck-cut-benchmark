from pathlib import Path
p=Path('project/V2/build.py');s=p.read_text()
s=s.replace("if slug=='nissan_skyline_r34':return 'https://sketchfab.com/3d-models/nissan-skyline-r34-gt-r-ff8fb2251dfa4bb9979e7022c5a6666c'", "if slug=='nissan_gtr_r35':return 'https://sketchfab.com/3d-models/nissan-skyline-gtr-r35-7b142ea3376e4811a326256c59bbc7a2'")
s=s.replace("slug=='nissan_skyline_r34'", "slug=='nissan_gtr_r35'")
s=s.replace("CAR,carobs=asset('nissan_skyline_r34','clean',(-1.2,-.6,.03),scale=1.38,rot=math.pi)", "CAR,carobs=asset('nissan_gtr_r35','clean',(-1.2,-.6,.03),scale=1.0,rot=math.pi)")
s=s.replace("if color[2]>.25 and color[0]<.05 and color[1]<.15:","if m.name.startswith('r35_paint'):")
s=s.replace("(.12,.18,.07),85", "(.19,.25,.10),85")
s=s.replace("bg.inputs['Strength'].default_value=.55 if sid<9", "bg.inputs['Strength'].default_value=1.0 if sid<9")
s=s.replace("o.data.energy=650 if 9<=sid<=13 else 400", "o.data.energy=230 if 9<=sid<=13 else 400")
s=s.replace("def camera(loc,target,lens=35):CAM.location=loc;CAM.rotation_euler=(Vector(target)-CAM.location).to_track_quat('-Z','Y').to_euler();CAM.data.lens=lens", "def camera(loc,target,lens=35):\n CAM.location=loc;CAM.rotation_euler=(Vector(target)-CAM.location).to_track_quat('-Z','Y').to_euler();CAM.data.lens=lens;CAM.data.dof.use_dof=True;CAM.data.dof.focus_distance=(Vector(target)-CAM.location).length;CAM.data.dof.aperture_fstop=6")
s=s.replace("48 if sid in [2,4] else 38)", "48 if sid in [2,4] else 38);CAM.data.dof.aperture_fstop=2.4")
# More natural plaster over the existing industrial building walls.
s=s.replace("ROTTEN=concrete('V2 rotten plaster", "ROTTEN_WALL=concrete('V2 decayed green plaster',(.32,.335,.23),25,.9)\nROTTEN=concrete('V2 rotten plaster")
s=s.replace(" for ma in o.data.materials:\n  if ma and 'lamp'", " for slot in o.material_slots:\n  if slot.material and any(k in slot.material.name.lower() for k in ['brick_','wall_high_','wall_low_']):slot.material=ROTTEN_WALL\n for ma in o.data.materials:\n  if ma and 'lamp'")
s=s.replace("scale=(.85,1.05,.65),rot=i*.9", "scale=(.50,.62,.38),rot=i*.9")
a=s.index("for pos in [(2.1,4.4,0),(2.9,1.3,0)]:asset('salvage-workbench'")
b=s.index("for pos in [(-2.7,3.8,0)",a)
s=s[:a]+'''# Scatter additional instances of the same existing rubble geometry at finer scale.
for i in range(22):
 src=DEBRIS[i%7];clone=src.copy();clone.name='Existing rubble scattered '+str(i);GROUPS['ruin'].objects.link(clone);mapping={src:clone}
 for old in src.children_recursive:
  ob=old.copy();ob.data=old.data;GROUPS['ruin'].objects.link(ob);mapping[old]=ob;ob.parent=mapping.get(old.parent,clone)
 clone.location=(random.uniform(-3.5,3.5),random.uniform(-4.8,5.5),.03);clone.scale=(.28+.12*random.random(),.3+.15*random.random(),.25);clone.rotation_euler[2]=random.random()*6.28;DEBRIS.append(clone)
# Existing machine-shop lathe and drill-press geometry, with modern enclosure removed.
MACHINE,mcobs=asset('cnc-machine-set','ruin',(0,0,0),scale=1)
bpy.context.view_layer.update()
for ob in mcobs:
 if ob.type!='MESH':continue
 bm=bmesh.new();bm.from_mesh(ob.data);bad=[f for f in bm.faces if sum((ob.matrix_world@v.co).x for v in f.verts)/len(f.verts)>.95];bmesh.ops.delete(bm,geom=bad,context='FACES');bm.to_mesh(ob.data);bm.free()
MACHINE.location=(3,2,0);MACHINE.scale=(.95,.95,.95);MACHINE.rotation_euler[2]=math.pi/2;tint_textures(mcobs,(.38,.36,.29),.75)
ruin_back,rbobs=asset('gallery-wall','ruin',(0,7.1,0),scale=(2.17,1,1.05));assign_mat(rbobs,ROTTEN_WALL)
''' +s[b:]
s=s.replace("roof.location=(0,1,4.54);wreck.location", "roof.location=(0,1,4.54);MACHINE.location=(3,2,0);wreck.location")
s=s.replace("hero((1.4,2.4+math.sin(t*6)*.7,-.35),-.7,'kneel',2);vis(wreck,False);vis(wreck2,False)", "hero((1.9,1.1+(frame-308)*.15,-.35),math.pi/2,'kneel',2);MACHINE.location.y=2+(frame-308)*.15;vis(wreck,False);vis(wreck2,False)")
s=s.replace("for i,rr in enumerate(DEBRIS):vis(rr,frame<277+i*7)", "for i,rr in enumerate(DEBRIS):vis(rr,frame<277+(i%7)*7)")
s=s.replace("transforms=[CAM,H['root'],F['root'],BROOM,REMOTE,wreck,wreck2,roof]+DOORS", "transforms=[CAM,H['root'],F['root'],BROOM,REMOTE,wreck,wreck2,roof,MACHINE]+DOORS")
s=s.replace("elif kind=='push':goals", "elif kind=='kneel':goals={'R':(-.18,-.44,1.0),'L':(.18,-.44,1.0)};palms={'R':(0,0,1),'L':(0,0,1)}\n elif kind=='push':goals")
s=s.replace("CAM.data.keyframe_insert('lens',frame=frame)", "CAM.data.keyframe_insert('lens',frame=frame);CAM.data.dof.keyframe_insert('focus_distance',frame=frame);CAM.data.dof.keyframe_insert('aperture_fstop',frame=frame)")
p.write_text(s)
