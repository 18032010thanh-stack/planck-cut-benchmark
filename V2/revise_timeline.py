from pathlib import Path
p=Path('project/V2/build.py');s=p.read_text()
s=s.replace("if kind=='cross':goals={'R':(.15,-.26,1.40),'L':(-.15,-.29,1.34)};palms={'R':(1,.15,.1),'L':(-1,.15,.1)}", "if kind=='cross':goals={'R':(.10,-.16,1.40),'L':(-.10,-.29,1.34)};palms={'R':(1,1,-.4),'L':(-1,1,-.4)}")
s=s.replace("/len(f.verts)>1.44 and sum(v.co.z for v in f.verts)/len(f.verts)<1.88 and sum(v.co.y", "/len(f.verts)>1.44 and sum(v.co.y")
s=s.replace(" # Inverted hull is a deformation/copy", " # Remove only the two existing hoodie cords, which are absent in the reference.\n bm=bmesh.new();bm.from_mesh(mesh.data);bm.verts.ensure_lookup_table();cords=[f for f in bm.faces if components[f.verts[0].index] in [11,12]];bmesh.ops.delete(bm,geom=cords,context='FACES_ONLY');bm.to_mesh(mesh.data);bm.free()\n # Inverted hull is a deformation/copy")
s=s.replace("# Ruin shell with genuinely", "CLEAN_FURNITURE=[o for o in GROUPS['clean'].objects if o.parent is None and o not in [floor,back,left,right,roof,fixture]]\n# Ruin shell with genuinely")
s=s.replace("# Reuse the imported warehouse window", "OLD_ROOFS=[o for o in ruobs if o.type=='MESH' and o.name.lower().startswith('roof')];OLD_ROOF_BASE={o.name:o.matrix_world.copy()for o in OLD_ROOFS}\n# Reuse the imported warehouse window")
s=s.replace("roof.location=(0,1,4.54);MACHINE.location", "roof.location=(0,1,4.54);fixture.location=(0,1,0)\n for ob in OLD_ROOFS:ob.matrix_world=OLD_ROOF_BASE[ob.name].copy()\n MACHINE.location")
s=s.replace("  else:\n   groups('clean');GROUPS['ruin'].hide_render=True;hero((.2,1,3.8 if frame<342 else 0),0,'reach' if frame<342 else 'walk',2)\n   roof.location.z=4.54+max(0,1-(frame-342)/9)*3\n   if frame>358:H['root'].location=(2.4,-1-(frame-358)*.45,0)", """  else:
   groups('clean','ruin');hero((.2,1,3.65 if frame<342 else 0),0,'reach' if frame<342 else 'walk',2)
   for rr in CLEAN_FURNITURE:vis(rr,False)
   for rr in [floor,back,left,right]:vis(rr,frame>=346)
   vis(roof,frame>=342);vis(fixture,frame>=352);fixture.location.z=max(0,1-(frame-352)/8)*2
   roof.location.x=max(0,1-(frame-342)/7)*8
   for ob in OLD_ROOFS:
    mat=OLD_ROOF_BASE[ob.name].copy();mat.translation.z+=max(0,(frame-336)/6)*6;ob.matrix_world=mat
   if frame>=346:vis(RUIN,False);vis(ruin_back,False);vis(MACHINE,False);vis(wreck,False);vis(wreck2,False)
   if frame>=352:GROUPS['ruin'].hide_render=True
   if frame>358:H['root'].location=(2.4,-1-(frame-358)*.45,0)""")
s=s.replace("for i,rr in enumerate(DEBRIS):vis(rr,frame<277+(i%7)*7)", "for i,rr in enumerate(DEBRIS):vis(rr,frame<(277+(i%7)*7 if i<7 else 348+(i%4)))")
s=s.replace("transforms=[CAM,H['root'],F['root'],BROOM,REMOTE,wreck,wreck2,roof,MACHINE]+DOORS", "transforms=[CAM,H['root'],F['root'],BROOM,REMOTE,wreck,wreck2,roof,MACHINE,fixture]+DOORS+OLD_ROOFS")
p.write_text(s)
