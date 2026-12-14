"""S24's simultaneous mirror-door and red body-panel observations.

The upper mirror-bearing object at571--573 is distinct from the lower-right
red fragment visible at573. The former follows its own continuous exit. The
latter uses one original painted skin island; its exact source-film identity
and hidden573--584 travel are explicitly inferred. No scale/morph/image mask.
"""
from functools import lru_cache
from pathlib import Path
import hashlib
import json
import math

REVISION = 'S24_R18_SIMULTANEOUS_RIGID_FRAGMENTS'
DATA_PATH = Path(__file__).with_name('data') / 'door_fragments_r18.json'


@lru_cache(maxsize=1)
def data():
    return json.loads(DATA_PATH.read_text())


def _mat(angles):
    x,y,z=(math.radians(float(a)) for a in angles)
    cx,sx,cy,sy,cz,sz=math.cos(x),math.sin(x),math.cos(y),math.sin(y),math.cos(z),math.sin(z)
    return ((cz*cy,cz*sy*sx-sz*cx,cz*sy*cx+sz*sx),
            (sz*cy,sz*sy*sx+cz*cx,sz*sy*cx-cz*sx),(-sy,cy*sx,cy*cx))


def _rotate(matrix, vector):
    return [sum(a*b for a,b in zip(row,vector)) for row in matrix]


def _hermite(keys,frame):
    """C1 three-channel world or unwrapped-angle interpolation, per frame."""
    if frame<=keys[0][0]:
        a,b=keys[:2];v=[(y-x)/(b[0]-a[0]) for x,y in zip(a[1],b[1])]
        return [x+(frame-a[0])*d for x,d in zip(a[1],v)]
    if frame>=keys[-1][0]:
        return list(keys[-1][1])
    for i,(a,b) in enumerate(zip(keys,keys[1:])):
        if a[0]<=frame<=b[0]:
            lo=keys[max(0,i-1)];hi=keys[min(len(keys)-1,i+2)]
            va=[(y-x)/(b[0]-lo[0]) for x,y in zip(lo[1],b[1])]
            vb=[(y-x)/(hi[0]-a[0]) for x,y in zip(a[1],hi[1])]
            t=(frame-a[0])/(b[0]-a[0]);dt=b[0]-a[0]
            h00=2*t**3-3*t*t+1;h10=t**3-2*t*t+t
            h01=-2*t**3+3*t*t;h11=t**3-t*t
            return [h00*x+h10*dt*u+h01*y+h11*dt*v for x,y,u,v in zip(a[1],b[1],va,vb)]
    raise RuntimeError('R18 fragment key interval missing')


def pose_override(key,frame,*,origin=(2.1,3.2,.14),baseline_poses=None):
    if key not in ('door_overhead','door_panel'):
        return None
    d=data();frame=float(frame)
    if key=='door_overhead':
        rows=d['early_keys'];positions=[[r['frame'],r['centroid_world']]for r in rows]
        angles=[[r['frame'],r['native_euler_xyz_degrees']]for r in rows]
        if frame<=573:
            centre=_hermite(positions,frame);euler=_hermite(angles,frame)
        else:
            a,b=rows[-2:];t=(frame-573)/24.
            velocity=[(y-x)*24 for x,y in zip(a['centroid_world'],b['centroid_world'])]
            # Once fully left of the crop, bound the inferred hidden travel
            # on the existing road; no invisible return to the late panel.
            free=min(t,4/24.);tail=max(0.,t-4/24.)
            travel=free+(1-math.exp(-12*tail))/12.
            centre=[b['centroid_world'][i]+velocity[i]*travel for i in range(3)]
            centre[2]=b['centroid_world'][2]+velocity[2]*t-4.905*t*t
            spin_time=min(frame-573.,5.)+2*(1-math.exp(-max(0.,frame-578.)/2))
            euler=[y+(y-x)*spin_time for x,y in zip(a['native_euler_xyz_degrees'],b['native_euler_xyz_degrees'])]
        delta=[x-y for x,y in zip(d['pivot_car_local'],d['early_centroid_car_local'])]
        rp=_rotate(_mat(euler),delta)
        location=[centre[i]+rp[i]-origin[i] for i in range(3)]
        return {'location_local_m':location,'rotation_xyz_degrees':euler,
                'role':'distinct early mirror-bearing assembly',
                'hidden_landing_inferred':frame>=578,
                'frame_574_hazy_red_patch_identity':'UNRESOLVED_PARTIAL_HOLDOUT_NOT_A_FULL_DOOR_BBOX'}
    if frame>=586:
        return None  # Preserve established late poses for the selected skin.
    rows=d['late_panel_keys'];locations=[[r['frame'],r['location_local_m']]for r in rows]
    angles=[[r['frame'],r['rotation_xyz_degrees']]for r in rows]
    return {'location_local_m':_hermite(locations,frame),
            'rotation_xyz_degrees':_hermite(angles,frame),
            'role':'separate painted body-skin fragment, exact part identity inferred',
            'hidden_travel_inferred':True,'native_actor_occlusion_pass':False}


def _signature(obj):
    import struct
    return hashlib.sha256(b''.join(struct.pack('<3f',*v.co)for v in obj.data.vertices)).hexdigest()


def prepare_native(pieces,root):
    """Split roles using exact original licensed geometry, after recentering."""
    import bpy
    import bmesh
    from mathutils import Matrix
    original=pieces['door_panel'];early=bpy.data.objects.new('V01_CRASH_door_overhead',None)
    bpy.context.scene.collection.objects.link(early);early.parent=root
    early.empty_display_size=.08;early.hide_render=True
    for k in ('original_source_center','source_bbox_center','source_dimensions'):
        early[k]=list(original[k])
    early['animation_pivot_preserved']=True
    before=[]
    for child in list(original.children):
        if child.type!='MESH':continue
        before.append((child.name,_signature(child)))
        duplicate=child.copy();duplicate.name=child.name+'_early_mirror_assembly'
        bpy.context.scene.collection.objects.link(duplicate);duplicate.parent=early
        duplicate.matrix_parent_inverse=Matrix.Identity(4)
        duplicate['derivation']='Unchanged original door/mirror/inner trim for the independently observed overhead fragment'
        if _signature(duplicate)!=before[-1][1]:raise RuntimeError('Early source door geometry changed while separating identities')
    pieces['door_overhead']=early
    kept=[]
    for obj in list(original.children):
        if obj.type!='MESH':continue
        if 'inner_door' in obj.name:
            bpy.data.objects.remove(obj,do_unlink=True);continue
        # A private mesh copy protects the complete early assembly's original
        # datablock. Retain the one long/tall main painted-skin island only.
        obj.data=obj.data.copy();bm=bmesh.new();bm.from_mesh(obj.data)
        bm.verts.ensure_lookup_table();seen=set();keep=set()
        for start in bm.verts:
            if start.index in seen:continue
            stack=[start];component=[];seen.add(start.index)
            while stack:
                v=stack.pop();component.append(v)
                for e in v.link_edges:
                    q=e.other_vert(v)
                    if q.index not in seen:seen.add(q.index);stack.append(q)
            lo=[min(v.co[k] for v in component)for k in range(3)]
            hi=[max(v.co[k] for v in component)for k in range(3)]
            if hi[1]-lo[1]>1.1 and hi[2]-lo[2]>.5:
                faces={f for v in component for f in v.link_faces};keep.update(faces)
                kept.append({'vertices':len(component),'faces':len(faces),'bounds_after_preserved_pivot':[lo,hi]})
        if not keep:
            bm.free();bpy.data.objects.remove(obj,do_unlink=True);continue
        bmesh.ops.delete(bm,geom=[f for f in bm.faces if f not in keep],context='FACES')
        bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
        bm.to_mesh(obj.data);bm.free();obj.data.update()
        obj['derivation']='One original main painted door-skin island represents the distinct observed red body fragment; exact identity inferred'
    if len(kept)!=1 or kept[0]['faces']!=231:
        raise RuntimeError('R18 main painted-skin selection differs from the locked original island: '+json.dumps(kept))
    bounds=kept[0]['bounds_after_preserved_pivot']
    original['source_dimensions']=[b-a for a,b in zip(*bounds)]
    return {'schema':REVISION,'data_sha256':hashlib.sha256(DATA_PATH.read_bytes()).hexdigest(),
            'simultaneous_source_frame':573,'early_original_geometry_unchanged':True,
            'early_meshes':before,'late_original_skin_island':kept[0],
            'late_exact_body_part_identity':'INFERRED_NOT_MEASURED',
            'hidden_late_trajectory':'C1 authored inference; actual actor occlusion still required',
            'source_pixels_in_production':False,'native_visual_pass':False,'motion_pass':False}
