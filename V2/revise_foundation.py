from pathlib import Path
p=Path('project/V2/build.py');s=p.read_text()
s=s.replace("def character(who,shirt,skin):",'''def mesh_components(mesh):
 # Split by existing connected islands after unifying positions across UV seams.
 parent=list(range(len(mesh.vertices)))
 def find(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 def union(a,b):parent[find(a)]=find(b)
 seen={}
 for v in mesh.vertices:
  k=tuple(round(x,5) for x in v.co)
  if k in seen:union(v.index,seen[k])
  seen[k]=v.index
 for poly in mesh.polygons:
  for vi in poly.vertices:union(vi,poly.vertices[0])
 comps={}
 for v in mesh.vertices:comps.setdefault(find(v.index),[]).append(v.index)
 ranked=sorted(comps.values(),key=lambda x:-len(x));return {vi:ci for ci,ids in enumerate(ranked) for vi in ids}

def character(who,shirt,skin):''')
s=s.replace("original=[v.co.copy() for v in mesh.data.vertices]\n vg_names", "original=[v.co.copy() for v in mesh.data.vertices];components=mesh_components(mesh.data)\n vg_names")
s=s.replace("  v.co=v.co.lerp(headmap(v.co),min(1,head_weight))\n  if who=='friend' and 1.33<v.co.z<1.54 and v.co.y>.07:v.co.y=.07+(v.co.y-.07)*.3",'''  comp=components[v.index]
  v.co=v.co.lerp(headmap(v.co),min(1,head_weight))
  if comp==2 and v.co.z>1.60 and original[v.index].y<-.025:
   # Flatten the existing face front, retaining original head topology/UV/rig.
   v.co.y=-.065
  if comp==3:
   # A flat swept crown from the downloaded hair mesh, with angular side slopes.
   if original[v.index].z>1.72:v.co.z=1.99-max(0,abs(v.co.x)-.125)*.75
   if original[v.index].y<-.01:v.co.y=-.074
  if who=='friend' and comp==8:
   v.co.x*=.62;v.co.y*=.38;v.co.z=1.46+(v.co.z-1.40)*.22''')
start=s.index("  if group in ['head','eye_L','eye_R','jaw'] and z>1.69:mi=5")
end=s.index("  poly.material_index=mi;poly.use_smooth=True",start)
s=s[:start]+'''  comp=components[poly.vertices[0]]
  # Stable source islands: hoodie, trousers, head, hair, shoes, hands, hood,
  # two eyeballs, two cords, waistband and two socks. No anatomical weight masks.
  if comp==0:
   mi=2 if x<-.07 else 1
   if who=='friend' and abs(x)>.37:mi=0
  elif comp in [1,13]:mi=3
  elif comp==2:mi=6 if y<-.025 and z>1.53 else 0
  elif comp==3:mi=5
  elif comp in [4,5,14,15]:mi=4
  elif comp in [6,7]:mi=0
  elif comp in [8,11,12]:mi=2 if x<-.07 else 1
  elif comp in [9,10]:mi=0
  else:mi=0
''' +s[end:]
s=s.replace("uvs.data[li].uv=((v.x+.125)/.25/4,(v.z-1.49)/.22)","uvs.data[li].uv=((v.x+.095)/.19/4,(v.z-1.53)/.19)")
s=s.replace(" for o in ROOMLIGHTS:o.hide_render=sid<9 or sid in [14,15,16,17]", " for o in ROOMLIGHTS:\n  o.hide_render=sid<9 or sid in [14,15,16,17];o.location.z=3.72 if 9<=sid<=13 else 4.35;o.data.energy=650 if 9<=sid<=13 else 400")
s=s.replace("for o in ROOMLIGHTS+[FILL]:o.keyframe_insert('hide_render',frame=frame)","for o in ROOMLIGHTS+[FILL]:\n   o.keyframe_insert('hide_render',frame=frame);o.keyframe_insert('location',frame=frame);o.data.keyframe_insert('energy',frame=frame)")
# Remove unwanted existing alley lantern geometry, retaining long linear fixtures only.
s=s.replace("fixture,fiobs=asset('neon-alley-covered-end','clean',(0,1,3.2),scale=(1.4,2.1,.35));", "fixture,fiobs=asset('neon-alley-covered-end','clean',(0,1,3.2),scale=(1.4,2.1,.35));\nfor ob in list(fiobs):\n if ob.type=='MESH' and any(x in ob.name.lower() for x in ['lantern','hanging','traffic','lamp']):bpy.data.objects.remove(ob,do_unlink=True);fiobs.remove(ob)")
p.write_text(s)
