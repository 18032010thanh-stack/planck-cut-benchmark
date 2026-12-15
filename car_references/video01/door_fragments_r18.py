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

REVISION = 'S24_R18_RIGID_FRAGMENTS_WITH_BOUNDED_ONSET_R24B'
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


def _legacy_pose_override(key,frame,*,origin=(2.1,3.2,.14),baseline_poses=None):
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


# R24B: same bounded rigid onset; F565 native canary exposed a tall lower
# silhouette and an upper corner behind the dense near dust. Rotate/translate
# the lower F565 key only and use one closer early upper depth with a shallow
# corner orientation. Fixed native geometry/scale, original568+ upper and
# 570+ lower endpoints, and the accepted571 rail entry remain unchanged.
_ONSET_UPPER_KEYS = ((563, [2.9907864089920935, -0.25, 3.143205159952538], [32.1424113197722, 114.2799465786806, -55.046939301690195]), (564, [3.0302503485877645, -0.25, 2.792312275824538], [42.1424113197722, 104.2799465786806, -55.046939301690195]), (565, [3.345638286597492, -0.25, 2.45290314023596], [52.1424113197722, 94.2799465786806, -55.046939301690195]), (566, [3.6378432778105396, -0.25, 2.2556968233732366], [62.1424113197722, 84.2799465786806, -55.046939301690195]))
_ONSET_LOWER_KEYS = ((563, [1.236178429246634, -1.8, 0.5401332352476147], [-172.0, -115.0, -257.0]), (564, [1.2151707916888916, -1.5, 0.49373157331556994], [-172.0, -115.0, -257.0]), (565, [1.170440963044985, -0.5, 0.5135751941085126], [-180.0, -85.6087236817976, -270.0]), (566, [1.9683246303469455, 0.8, 0.7774824681334295], [-237.31390677032127, -158.23366512351046, -206.32096751485855]), (567, [1.9730275759729101, 1.0, 1.1584338726264956], [-180.0, -180.0, -180.0]), (568, [3.155299626738301, 0.4, 1.044576739846056], [-180.0, -180.0, -180.0]))
_RAIL_ENTRY_SHIFT_WORLD = (-0.25178592882630646, 0.0, 0.022715928664968743)


def _cross(a,b):
    return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]


def _onset_end_tangent(key,frame):
    """Exact derivatives of the retained endpoint, in meters/degrees per frame."""
    d=data()
    if key=='door_panel':
        a,b=d['late_panel_keys'][:2];dt=b['frame']-a['frame']
        return ([ (y-x)/dt for x,y in zip(a['location_local_m'],b['location_local_m']) ],
                [ (y-x)/dt for x,y in zip(a['rotation_xyz_degrees'],b['rotation_xyz_degrees']) ])
    a,b=d['early_keys'][:2];dt=b['frame']-a['frame']
    va=[(y-x)/dt for x,y in zip(a['native_euler_xyz_degrees'],b['native_euler_xyz_degrees'])]
    e=[x+(frame-a['frame'])*v for x,v in zip(a['native_euler_xyz_degrees'],va)]
    x,y,z=[math.radians(v) for v in e];vx,vy,vz=[math.radians(v) for v in va]
    # Angular velocity for the retained Rz(z) @ Ry(y) @ Rx(x) convention.
    omega=[vx*math.cos(z)*math.cos(y)-vy*math.sin(z),
           vx*math.sin(z)*math.cos(y)+vy*math.cos(z),vz-vx*math.sin(y)]
    delta=[p-c for p,c in zip(d['pivot_car_local'],d['early_centroid_car_local'])]
    rotated=_rotate(_mat(e),delta);spin=_cross(omega,rotated)
    velocity=[(v-u)/dt+s for u,v,s in zip(a['centroid_world'],b['centroid_world'],spin)]
    return velocity,va


def _onset_path(key,frame,rows,end,origin,baseline_poses):
    legacy=_legacy_pose_override(key,end,origin=origin,baseline_poses=baseline_poses)
    terminal=(end,[x+y for x,y in zip(legacy['location_local_m'],origin)],legacy['rotation_xyz_degrees'])
    keys=[*rows,terminal]
    velocities=[]
    for i,row in enumerate(keys):
        if i==len(keys)-1:
            vp,va=_onset_end_tangent(key,end)
        else:
            lo=keys[max(0,i-1)];hi=keys[i+1];dt=hi[0]-lo[0]
            vp=[(y-x)/dt for x,y in zip(lo[1],hi[1])]
            va=[(y-x)/dt for x,y in zip(lo[2],hi[2])]
        velocities.append((vp,va))
    for i,(a,b) in enumerate(zip(keys,keys[1:])):
        if a[0]<=frame<=b[0]:
            dt=b[0]-a[0];t=(frame-a[0])/dt
            h00=2*t**3-3*t*t+1;h10=t**3-2*t*t+t
            h01=-2*t**3+3*t*t;h11=t**3-t*t
            values=[]
            for channel in (1,2):
                values.append([h00*x+h10*dt*u+h01*y+h11*dt*v
                               for x,y,u,v in zip(a[channel],b[channel],
                                    velocities[i][channel-1],velocities[i+1][channel-1])])
            return values
    raise RuntimeError('Bounded onset trajectory interval missing')


def pose_override(key,frame,*,origin=(2.1,3.2,.14),baseline_poses=None):
    """Add only bounded onset/entry rigid poses; retained outputs resume by573.

    F563 paths are outside the image before the existing F564 creation gate.
    Native geometry, original scale/materials, camera, haze, visibility gates,
    and the existing floor guard are unchanged. These are authored trajectories,
    not a rigid-body simulation or proof of the source fragment's exact identity.
    """
    legacy=_legacy_pose_override(key,frame,origin=origin,baseline_poses=baseline_poses)
    f=float(frame)
    if legacy is None or not 563.<=f<573.:
        return legacy
    changed=False
    if key=='door_overhead' and f<568.:
        world,euler=_onset_path(key,f,_ONSET_UPPER_KEYS,568.,origin,baseline_poses)
        legacy['location_local_m']=[x-y for x,y in zip(world,origin)]
        legacy['rotation_xyz_degrees']=euler;changed=True
    elif key=='door_panel' and f<570.:
        world,euler=_onset_path(key,f,_ONSET_LOWER_KEYS,570.,origin,baseline_poses)
        legacy['location_local_m']=[x-y for x,y in zip(world,origin)]
        legacy['rotation_xyz_degrees']=euler;changed=True
    if key=='door_overhead' and 569.<f<573.:
        u=(f-571.)/2.;weight=(1.-u*u)**2
        legacy['location_local_m']=[x+weight*d for x,d in zip(legacy['location_local_m'],_RAIL_ENTRY_SHIFT_WORLD)]
        changed=True
    if changed:
        legacy['bounded_onset_r24']={
            'source_frames':[564,565,566,571],
            'rigid_fixed_geometry_and_scale':True,
            'original_visibility_and_floor_guards_unchanged':True,
            'retained_pose_outputs_exact_from_frame':573,
            'early_lower_fragment_identity_and_hidden_travel':'INFERRED',
            'native_visual_pass':False,'native_motion_pass':False}
    return legacy
