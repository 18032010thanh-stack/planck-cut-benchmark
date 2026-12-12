import bpy,json
from pathlib import Path
R=Path('/workspace/scratch/2a63329d9da4/project/V2');ob=next(o for o in bpy.context.scene.objects if o.type=='MESH'and o.name.startswith('Clean side windows'));rows=[]
for poly in ob.data.polygons:
 if poly.material_index<len(ob.data.materials)and ob.data.materials[poly.material_index]and'glass'in ob.data.materials[poly.material_index].name.lower():continue
 pts=[ob.matrix_world@ob.data.vertices[i].co for i in poly.vertices];lo=[min(v[k]for v in pts)for k in range(3)];hi=[max(v[k]for v in pts)for k in range(3)]
 if hi[2]-lo[2]>2.4 and .002<hi[1]-lo[1]<.08:rows.append((lo[1],hi[1]))
intervals=[]
for lo,hi in sorted(rows):
 if intervals and lo<=intervals[-1][1]+.0001:intervals[-1][1]=max(hi,intervals[-1][1])
 else:intervals.append([lo,hi])
gaps=[[a[1],b[0]]for a,b in zip(intervals,intervals[1:])if .13<b[0]-a[1]<.19]
j={'source_scene':bpy.data.filepath,'mesh':ob.name,'vertical_bar_intervals':intervals,'pane_column_intervals':gaps,'column_count':len(gaps),'method':'Actual non-glass vertical frame face bounds with height>2.4m and barwidth .002..08m; merge overlapping bars; opening gaps .13..19m. No reference pixels.'};(R/'CLEAN_WINDOW_MULLION_GRID.json').write_text(json.dumps(j,indent=2));print(json.dumps(j,indent=2))
