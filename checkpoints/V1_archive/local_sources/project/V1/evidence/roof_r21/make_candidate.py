from pathlib import Path
import json,hashlib
base=Path('/workspace/scratch/2a63329d9da4/project/V1')
source=base/'build.py';s=source.read_text();assert hashlib.sha256(source.read_bytes()).hexdigest()=='143f48e505e89b6e73e30c65d9325dc08d463fcf874012f91b162ebdc3e82620'
projection=json.loads((base/'evidence/roof_r21/CAMERA287_PROJECTION.json').read_text())
block=r'''# R21 CANDIDATE ONLY: five authored fractured apertures placed by rays from
# the unchanged, baked R20 camera at frame287. Global RNG is not consumed.
roof_old=[]
_r21_global_rng_state=random.getstate()
_r21_rng=random.Random(210287)
_r21_camera=Matrix(__CAMERA__)
_r21_projection_inverse=Matrix(__PROJECTION_INV__)
_r21_holes_uv=[
    [(0.324,0.242),(0.349,0.257),(0.323,0.264)],
    [(0.292,0.270),(0.285,0.279),(0.262,0.280)],
    [(0.406,0.255),(0.427,0.265),(0.445,0.273),(0.482,0.271),(0.485,0.315),(0.432,0.313)],
    [(0.514,0.256),(0.520,0.255),(0.520,0.280),(0.542,0.287),(0.515,0.291)],
    [(0.416,0.326),(0.450,0.328),(0.446,0.331),(0.420,0.330)],
]
def _r21_ray_to_roof(uv,z=5.71):
    near=_r21_projection_inverse@Vector((2*uv[0]-1,1-2*uv[1],-1,1))
    direction=(_r21_camera.to_3x3()@(Vector(near[:3])/near.w)).normalized()
    origin=_r21_camera.translation
    point=origin+direction*((z-origin.z)/direction.z)
    return (point.x,point.y,z)
def _r21_fracture(polygon):
    points=[]
    for p,q in zip(polygon,polygon[1:]+polygon[:1]):
        points.append(p)
        dx,dy=q[0]-p[0],q[1]-p[1];length=math.hypot(dx,dy)
        if length<.009:continue
        for t in [.30,.68]:
            offset=_r21_rng.uniform(-.0011,.0011)
            points.append((p[0]+dx*t-dy/length*offset,p[1]+dy*t+dx/length*offset))
    return points
_r21_holes=[[_r21_ray_to_roof(p) for p in _r21_fracture(poly)] for poly in _r21_holes_uv]
for i in range(6):
    for j in range(5):
        ob=cube('broken roof panel',(G-4.15+i*1.65,-.2+j*2.5,5.8),(1.64,2.48,.18),ceiling_dirty)
        ob['r21_ruin_roof_only']=True;ob.data.materials.append(concrete);roof_old.append(ob)
_r21_cut_panels=set()
for n,hole in enumerate(_r21_holes):
    coords=[(x,y,5.25)for x,y,z in hole]+[(x,y,6.35)for x,y,z in hole];count=len(hole)
    faces=[tuple(reversed(range(count))),tuple(range(count,count*2))]+[(i,(i+1)%count,(i+1)%count+count,i+count)for i in range(count)]
    cutmesh=bpy.data.meshes.new('R21 temporary fracture cutter mesh');cutmesh.from_pydata(coords,[],faces);cutmesh.update()
    cutter=bpy.data.objects.new('R21 temporary fracture cutter',cutmesh);sc.collection.objects.link(cutter)
    xmin,xmax=min(p[0]for p in hole),max(p[0]for p in hole);ymin,ymax=min(p[1]for p in hole),max(p[1]for p in hole)
    for ob in roof_old:
        x,y,z=ob.location
        if x+.82<xmin or x-.82>xmax or y+1.24<ymin or y-1.24>ymax:continue
        mod=ob.modifiers.new('R21 genuine fractured opening','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter
        bpy.context.view_layer.objects.active=ob;ob.select_set(True)
        bpy.ops.object.modifier_apply(modifier=mod.name);ob.select_set(False);_r21_cut_panels.add(ob.name)
    bpy.data.objects.remove(cutter,do_unlink=True);bpy.data.meshes.remove(cutmesh)
# Exposed fracture faces have the existing concrete core material; the underside
# retains exactly the original aged ceiling material and its world-space mapping.
for ob in roof_old:
    if ob.name in _r21_cut_panels:
        for polygon in ob.data.polygons:
            if abs(polygon.normal.z)<.85:polygon.material_index=1
_r21_chips_uv=[[(.407,.257),(.419,.266),(.410,.269)],[(.478,.272),(.483,.283),(.468,.280)],[(.432,.306),(.444,.313),(.431,.314)]]
for n,tri in enumerate(_r21_chips_uv):
    world=[_r21_ray_to_roof(p) for p in tri];center=Vector(tuple(sum(p[k]for p in world)/3 for k in range(3)))
    vertices=[(x-center.x,y-center.y,z-center.z+_r21_rng.uniform(-.025,.012))for x,y,z in world]
    mesh=bpy.data.meshes.new('R21 retained fractured concrete shard');mesh.from_pydata(vertices,[],[(0,1,2)]);mesh.materials.append(ceiling_dirty);mesh.materials.append(concrete)
    ob=bpy.data.objects.new('R21 retained concrete shard',mesh);sc.collection.objects.link(ob);ob.location=center;ob['r21_ruin_roof_only']=True
    thick=ob.modifiers.new('attached broken slab thickness','SOLIDIFY');thick.thickness=.11;thick.material_offset_rim=1;roof_old.append(ob)
assert random.getstate()==_r21_global_rng_state,'R21 must not perturb shared scene random layout'
(OUT/'ROOF_R21_PROJECTION.json').write_text(json.dumps({'revision':'R21_candidate','camera_frame':287,'roof_z':5.71,'camera_world':[list(r)for r in _r21_camera],'projection_inverse':[list(r)for r in _r21_projection_inverse],'holes_screen_uv':_r21_holes_uv,'holes_world':_r21_holes,'cut_roof_panels':sorted(_r21_cut_panels),'retained_fragments':3,'rng_seed':210287,'global_rng_unchanged':True,'scope':'Only ruined roof geometry. Existing camera, actors, lighting and all other assets retained.'},indent=2))
'''
block=block.replace('__CAMERA__',repr(projection['camera_matrix_world'])).replace('__PROJECTION_INV__',repr(projection['projection_inverse']))
start=s.index('roof_old=[]\n');end=s.index('old_structure=[]',start)
s=s[:start]+block+s[end:]
s=s.replace("bpy.data.texts.load(str(BASE/'build.py'))","bpy.data.texts.load(str(Path(__file__)))")
target=base/'build_roof_r21_candidate.py';target.write_text(s)
print('Candidate',target);print('SHA256',hashlib.sha256(target.read_bytes()).hexdigest())
