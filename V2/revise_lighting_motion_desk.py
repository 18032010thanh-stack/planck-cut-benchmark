from pathlib import Path
p=Path('project/V2/build.py');s=p.read_text()
# Remove physical guardrails from existing sidewalk mesh, retaining the actual pavement.
s=s.replace("rr,oo=asset('city-sidewalk-guard-fence-12-m','street',(x,-3.5,0),scale=(1,1,1),rot=math.pi/2);SIDEWALKS.append(rr)", """rr,oo=asset('city-sidewalk-guard-fence-12-m','street',(x,-3.5,0),scale=(1,1,1),rot=math.pi/2);SIDEWALKS.append(rr);bpy.context.view_layer.update()
 for ob in oo:
  if ob.type=='MESH':
   bm=bmesh.new();bm.from_mesh(ob.data);bad=[f for f in bm.faces if sum((ob.matrix_world@v.co).z for v in f.verts)/len(f.verts)>.23];bmesh.ops.delete(bm,geom=bad,context='FACES');bm.to_mesh(ob.data);bm.free()""")
# Natural daylight through windows in ruin, with all artificial fixtures removed.
s=s.replace("OLD_ROOFS=[o for o in ruobs", """for ob in ruobs:
 if ob.type!='MESH' or not ob.name.startswith('structure'):continue
 comps=mesh_components(ob.data);groups={}
 for v in ob.data.vertices:groups.setdefault(comps[v.index],[]).append(ob.matrix_world@v.co)
 lamp_components=set()
 for ci,points in groups.items():
  lo=[min(v[i]for v in points)for i in range(3)];hi=[max(v[i]for v in points)for i in range(3)]
  if hi[0]-lo[0]<.8 and hi[1]-lo[1]<.8 and lo[2]>2.4:lamp_components.add(ci)
 bm=bmesh.new();bm.from_mesh(ob.data);bm.verts.ensure_lookup_table();bad=[f for f in bm.faces if comps[f.verts[0].index]in lamp_components];bmesh.ops.delete(bm,geom=bad,context='FACES');bm.to_mesh(ob.data);bm.free()
OLD_ROOFS=[o for o in ruobs""")
s=s.replace("for y in [-2,2,5.5]:ROOMLIGHTS.append(light('Garage soft strip '+str(y),'AREA',(0,y,4.35),400,(1,.99,.96),4))", "for y in [-2,2,5.5]:ROOMLIGHTS.append(light('Garage soft strip '+str(y),'AREA',(0,y,4.35),200,(1,.99,.96),4))\nWINDOWLIGHT=light('Daylight entering broken factory windows','AREA',(6,1,3.8),1700,(1,.96,.87),6);WINDOWLIGHT.rotation_euler=(Vector((0,1,1.5))-WINDOWLIGHT.location).to_track_quat('-Z','Y').to_euler()")
s=s.replace("o.hide_render=sid<9 or sid in [14,15,16,17];o.location.z", "o.hide_render=sid<14 or sid in [14,15,16,17];o.location.z")
s=s.replace(" SUN.data.energy=", " WINDOWLIGHT.hide_render=not(9<=sid<=13)\n SUN.data.energy=")
s=s.replace("for o in ROOMLIGHTS+[FILL]:", "for o in ROOMLIGHTS+[FILL,WINDOWLIGHT]:")
# Leaf transmission uses the existing alpha and color maps; no replacement imagery.
s=s.replace("# Provenance is attached", """for ma in list(bpy.data.materials):
 if 'leaves' not in ma.name or not ma.use_nodes:continue
 nd=ma.node_tree.nodes;lk=ma.node_tree.links;bs=nd.get('Principled BSDF');out=next((n for n in nd if n.type=='OUTPUT_MATERIAL'),None)
 if not bs or not out:continue
 old=out.inputs['Surface'].links[0].from_socket;tr=nd.new('ShaderNodeBsdfTranslucent');mx=nd.new('ShaderNodeMixShader');mx.inputs[0].default_value=.4
 if bs.inputs['Base Color'].is_linked:lk.new(bs.inputs['Base Color'].links[0].from_socket,tr.inputs['Color'])
 else:tr.inputs['Color'].default_value=bs.inputs['Base Color'].default_value
 if bs.inputs['Alpha'].is_linked:
  mul=nd.new('ShaderNodeMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=.4;lk.new(bs.inputs['Alpha'].links[0].from_socket,mul.inputs[0]);lk.new(mul.outputs[0],mx.inputs[0])
 lk.new(old,mx.inputs[1]);lk.new(tr.outputs[0],mx.inputs[2]);lk.new(mx.outputs[0],out.inputs['Surface'])

# Provenance is attached""")
# Desk monitor: widen and curve the original screen, retaining its existing mesh and UV.
s=s.replace("chair,chobs=asset('office-chair','clean',(2.0,3.9,0),rot=-.6)", """chair,chobs=asset('office-chair','clean',(2.0,2.9,0),rot=-.6)
bpy.context.view_layer.update()
MONITOR_MAT=flat('V2 teal flowing desktop screen',(.02,.23,.28));nd=MONITOR_MAT.node_tree.nodes;lk=MONITOR_MAT.node_tree.links;em=next(n for n in nd if n.type=='EMISSION');wave=nd.new('ShaderNodeTexWave');wave.wave_type='BANDS';wave.bands_direction='DIAGONAL';wave.inputs['Scale'].default_value=1.8;wave.inputs['Distortion'].default_value=8;ramp=nd.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.004,.04,.08,1);ramp.color_ramp.elements[1].color=(.22,.75,.72,1);lk.new(wave.outputs['Color'],ramp.inputs[0]);lk.new(ramp.outputs['Color'],em.inputs[0])
screens=[o for o in dsobs if o.type=='MESH' and o.name.split('.')[0]=='screen']
for ob in screens:
 matrix=ob.matrix_world.copy();inv=matrix.inverted();points=[matrix@Vector(v)for v in ob.bound_box];cy=(min(v.y for v in points)+max(v.y for v in points))/2;cx=(min(v.x for v in points)+max(v.x for v in points))/2
 bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.subdivide_edges(bm,edges=list(bm.edges),cuts=16,use_grid_fill=True)
 for v in bm.verts:
  w=matrix@v.co;d=(w.y-cy)*1.50;w.y=cy+d;w.x-=d*d*.4;v.co=inv@w
 bm.to_mesh(ob.data);bm.free();assign_mat([ob],MONITOR_MAT);ob['derivation']='Existing office monitor screen subdivided, widened and bent; authored teal shader'
 for body in dsobs:
  if body.type!='MESH' or body==ob:continue
  mi=body.matrix_world.inverted()
  for v in body.data.vertices:
   w=body.matrix_world@v.co
   if abs(w.x-cx)<.15 and abs(w.y-cy)<.43 and w.z>.94:
    d=(w.y-cy)*1.5;w.y=cy+d;w.x-=d*d*.4;v.co=mi@w
asset('smartphone','clean',(2.6,4.45,.80),scale=1,rot=.4)
asset('lying-book-stack','clean',(2.75,4.8,.79),scale=.45,rot=.2)""")
s=s.replace("camera((.5,2.6,1.6),(2.6,4.2,1.0),40)", "camera((.7,3.1,1.6),(2.75,4.25,1.0),38)")
s=s.replace("hero((.5,-1.1,0),0,'sweep',2)", "hero((.5+.08*math.sin(t*10),-1.1,0),math.pi+.06*math.sin(t*10),'sweep',2)")
s=s.replace("BROOM.location=(.6+math.sin(t*10)*.2,-1.5,.015)", "BROOM.location=(.6+math.sin(t*10)*.2,-.6,.015)")
s=s.replace("hero((.8,-2.7,-.45),0,'temples',1)", "hero((.8,-2.7,-.35),0,'temples',1)")
s=s.replace("for sd in ['L','R']:arm.pose.bones['thigh_'+sd].rotation_quaternion=Quaternion((1,0,0),-1.2);arm.pose.bones['calf_'+sd].rotation_quaternion=Quaternion((1,0,0),1.65)", """for sd in ['L','R']:
   th=arm.pose.bones['thigh_'+sd];calf=arm.pose.bones['calf_'+sd];foot=arm.pose.bones['foot_'+sd];hip=th.bone.head_local.copy();knee=Vector((hip.x,-.18,.48));ankle=Vector((hip.x,.20,.43));toe=ankle+Vector((0,.18,-.03))
   for b,a0,a1 in [(th,hip,knee),(calf,knee,ankle),(foot,ankle,toe)]:
    delta=a1-a0;rest=(b.bone.tail_local-b.bone.head_local).normalized();q=rest.rotation_difference(delta.normalized())@b.bone.matrix_local.to_quaternion();b.matrix=Matrix.Translation(a0)@q.to_matrix().to_4x4()@Matrix.Diagonal((1,delta.length/b.bone.length,1,1));bpy.context.view_layer.update()""")
p.write_text(s)
