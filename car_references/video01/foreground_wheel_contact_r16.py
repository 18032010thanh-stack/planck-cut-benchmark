"""Bounded S24 curb-release candidate, evaluated from its fixed F592 state.

The F606 AC tire was supported by one far shoulder on the curb while its
visible bottom hung above the road.  This candidate keeps the same tire,
radius, UVs, tread and camera.  A continuous route moves it off that curb;
vertical motion then replays gravity against the evaluated native pavement.
F592 is the unchanged initial pose, not an asserted source landing event.

The lateral route is a source-constrained kinematic candidate.  This is not
a recovered crash-force history or an accepted source-motion reconstruction.
Only GitHub Blender can provide the native contact and image evidence.
"""
from __future__ import annotations

import hashlib
import json
import math

VERSION = 'V01_S24_FOREGROUND_EVALUATED_SUPPORT_R16_CANDIDATE'
DECLARATION = 'foreground_wheel_contact_r16_json'
START_FRAME, END_FRAME, FPS = 592, 622, 24
RADIUS_M = .320331991
GRAVITY_M_S2 = 9.81
SUBSTEPS_PER_FRAME = 64
ORIGIN = (2.1, 3.2, .14)
INITIAL_WORLD_Z = .4601327621936798
INITIAL_SPIN = -9.880380630493164
INITIAL_YAW = .12972703576087952
SURFACES = ('Sale road continuous surface', 'Sale near curb',
            'Sale near concrete gutter', 'Sale sidewalk slab')

# Positions are world metres, tangents are metres per reference frame.
# F592 and F622 positions retain the existing path.  F606 is the bounded
# unchanged-radius source projection; F600 is the inferred curb-exit bridge.
# Zero knot acceleration gives a C2 route, including the transition knots.
PATH = (
    (592., (1.13260576725, 1.65692181587), (-.014998637125, .206689027625)),
    (600., (.85000000000, 3.72000000000), (-.003000000000, .270000000000)),
    (606., (.8226537445125413, 5.254968504062266), (-.005000000000, .244000000000)),
    (622., (.61471918500, 8.64716646100), (-.008371267500, .189259463500)),
)


def _smooth(t):
    return t*t*t*(10+t*(-15+6*t))


def path_at(frame):
    """C2 quintic Hermite route, independent of the order frames are requested."""
    frame=float(frame)
    if not START_FRAME <= frame <= END_FRAME:
        raise ValueError('S24 wheel route is scoped to F592..622')
    a,b=next(((a,b) for a,b in zip(PATH,PATH[1:]) if frame<=b[0]),(PATH[-2],PATH[-1]))
    length=b[0]-a[0]; t=(frame-a[0])/length
    position=[]; velocity=[]
    for p0,p1,v0,v1 in zip(a[1],b[1],a[2],b[2]):
        c0=p0; c1=v0*length; d=p1-p0
        c3=10*d-6*c1-4*v1*length
        c4=-15*d+8*c1+7*v1*length
        c5=6*d-3*c1-3*v1*length
        position.append(c0+c1*t+c3*t**3+c4*t**4+c5*t**5)
        velocity.append((c1+3*c3*t*t+4*c4*t**3+5*c5*t**4)/length)
    return tuple(position),tuple(velocity)


def heading_at(frame, velocity):
    target=math.atan2(-velocity[0],velocity[1])
    # Keep the exact F592 angle while joining the path tangent continuously.
    weight=_smooth(min(1.,max(0.,(float(frame)-START_FRAME)/6.)))
    return INITIAL_YAW+(target-INITIAL_YAW)*weight


def rotate_points(points, spin, heading):
    import numpy as np
    cx,sx=math.cos(spin),math.sin(spin);cz,sz=math.cos(heading),math.sin(heading)
    y=points[:,1]*cx-points[:,2]*sx
    return np.column_stack((points[:,0]*cz-y*sz,
                            points[:,0]*sz+y*cz,
                            points[:,1]*sx+points[:,2]*cx))


def replay_vertical(frame, local_points, surface_height, substeps=SUBSTEPS_PER_FRAME):
    """Inelastic vertical support plus free-fall; no per-frame height patch.

    Every request replays the same fixed subframe grid from F592.  Vertical
    velocity follows gravity while unsupported.  Existing solid geometry
    supplies every collision height; no invisible plane or enlarged tire.
    The horizontal route remains declared kinematic, not a force solution.
    """
    import numpy as np
    frame=float(frame)
    if not START_FRAME <= frame <= END_FRAME:
        raise ValueError('S24 gravity replay is scoped to F592..622')
    spin=INITIAL_SPIN;heading=INITIAL_YAW;xy,velocity=path_at(START_FRAME)
    rotated=rotate_points(local_points,spin,heading)
    required=float(np.max(surface_height(rotated[:,0]+xy[0])-rotated[:,2]))
    z=max(INITIAL_WORLD_Z,required);vz=0.;omega=-math.hypot(*velocity)*FPS/RADIUS_M
    events=[];air_start=None;max_clearance=0.;previous=START_FRAME
    count=int(math.floor((frame-START_FRAME)*substeps+1e-9))
    grid=[START_FRAME+i/substeps for i in range(1,count+1)]
    if not grid or abs(grid[-1]-frame)>1e-9:
        if frame>START_FRAME: grid.append(frame)
    for at in grid:
        dt=(at-previous)/FPS;xy,velocity=path_at(at)
        if z-required<=.001:
            omega=-math.hypot(*velocity)*FPS/RADIUS_M
        spin+=omega*dt;heading=heading_at(at,velocity)
        rotated=rotate_points(local_points,spin,heading)
        required=float(np.max(surface_height(rotated[:,0]+xy[0])-rotated[:,2]))
        trial=z+vz*dt-.5*GRAVITY_M_S2*dt*dt;vz-=GRAVITY_M_S2*dt
        if trial<=required:
            if air_start is not None:
                events.append({'release_after_frame':air_start,'contact_frame':at,
                    'vertical_impact_speed_m_s':-vz,'maximum_clearance_m':max_clearance})
                air_start=None;max_clearance=0.
            z=required;vz=0.
        else:
            z=trial
            if z-required>.002:
                if air_start is None: air_start=at
                max_clearance=max(max_clearance,z-required)
        previous=at
    if air_start is not None:
        events.append({'release_after_frame':air_start,'contact_frame':None,
                       'maximum_clearance_m':max_clearance})
    return {'world_center_m':[xy[0],xy[1],z],
            'rotation_xyz_radians':[spin,0.,heading],
            'required_center_world_z':required,'vertical_velocity_m_s':vz,
            'minimum_surface_clearance':z-required,'gravity_events':events,
            'substeps_per_frame':substeps,'kinematic_horizontal_route':True}


def _surface_context(scene):
    """Actual evaluated triangles, plus their verified extruded X/Z profile."""
    import bpy
    import numpy as np
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
    vertices=[];faces=[];owners=[]
    objects=[]
    for name in SURFACES:
        obj=scene.objects.get(name)
        if obj is None or obj.type!='MESH' or obj.hide_render:
            raise RuntimeError('Missing actual S24 support mesh: '+name)
        objects.append(obj);evaluated=obj.evaluated_get(deps);mesh=evaluated.to_mesh()
        try:
            offset=len(vertices)
            vertices.extend(evaluated.matrix_world @ v.co for v in mesh.vertices)
            for p in mesh.polygons:
                faces.append(tuple(offset+i for i in p.vertices));owners.append(name)
        finally: evaluated.to_mesh_clear()
    tree=BVHTree.FromPolygons(vertices,faces,all_triangles=False)
    top=max(v.z for v in vertices)+2.;bottom=min(v.z for v in vertices)-2.
    def ray(x,y):
        hit,normal,index,_=tree.ray_cast(Vector((x,y,top)),Vector((0,0,-1)),top-bottom)
        if hit is None or normal.z<.15:
            raise RuntimeError('Missing upward native pavement at wheel sample')
        return float(hit.z),owners[index]
    xs=sorted(set(float(v.x) for v in vertices))
    slopes=[];intercepts=[]
    for a,b in zip(xs,xs[1:]):
        x1=a+(b-a)*.25;x2=a+(b-a)*.75
        z1,_=ray(x1,5.);z2,_=ray(x2,5.)
        slope=(z2-z1)/(x2-x1)
        slopes.append(slope);intercepts.append(z1-slope*x1)
    xs=np.asarray(xs);slopes=np.asarray(slopes);intercepts=np.asarray(intercepts)
    def height(x):
        x=np.asarray(x)
        if np.any(x<xs[0]) or np.any(x>xs[-1]):
            raise RuntimeError('Wheel left evaluated pavement profile')
        indices=np.clip(np.searchsorted(xs,x,side='right')-1,0,len(slopes)-1)
        return slopes[indices]*x+intercepts[indices]
    max_error=0.
    # An extruded profile is allowed only when these actual Y sections agree.
    for a,b in zip(xs,xs[1:]):
        for t in (.125,.375,.625,.875):
            x=a+(b-a)*t
            for y in (1.60,3.72,5.255,8.70):
                actual,_=ray(x,y);max_error=max(max_error,abs(actual-float(height(x))))
    if max_error>2e-5:
        raise RuntimeError('Actual S24 pavement is not the declared extruded profile')
    signature=hashlib.sha256(json.dumps({'vertices':[list(v) for v in vertices],
        'faces':faces,'owners':owners},sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return {'height':height,'ray':ray,'sha256':signature,'profile_max_error_m':max_error,
            'surface_objects':[obj.name for obj in objects]}


def _local_vertices(piece):
    import bpy
    import numpy as np
    from .tire_surface_r15 import geometry_signature
    bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
    inverse=piece.matrix_world.inverted();points=[];geometry={}
    for obj in piece.children_recursive:
        if obj.type!='MESH': continue
        geometry[obj.name]=geometry_signature(obj.data)
        evaluated=obj.evaluated_get(deps);mesh=evaluated.to_mesh()
        try:
            matrix=inverse @ evaluated.matrix_world
            points.extend(tuple(matrix @ v.co) for v in mesh.vertices)
        finally: evaluated.to_mesh_clear()
    if not points: raise RuntimeError('Missing unchanged foreground wheel geometry')
    return np.asarray(points),geometry


def candidate_pose(scene, piece, frame, origin=ORIGIN, yaw=0.):
    if not START_FRAME<=frame<=END_FRAME: return None
    if tuple(origin)!=ORIGIN or abs(yaw)>1e-10:
        raise RuntimeError('S24 contact candidate expects the frozen crash basis')
    context=_surface_context(scene);points,geometry=_local_vertices(piece)
    state=replay_vertical(frame,points,context['height'])
    state.update({'version':VERSION,'frame_zero_based':float(frame),
        'location_local_m':[v-o for v,o in zip(state['world_center_m'],origin)],
        'native_ground_sha256':context['sha256'],'native_geometry_signatures':geometry,
        'profile_max_error_m':context['profile_max_error_m'],
        'surface_objects':context['surface_objects'],'source_radius_m':RADIUS_M,
        'source_frame_592_airborne_confirmed':False,
        'source_motion_pass':False,'native_visual_pass':False,
        'limits':'F592 initial pose retained. Lateral route is inferred; source matching, curb-exit motion, slip, and dynamic forces need actual continuous review.'})
    state['state_sha256']=hashlib.sha256(json.dumps(state,sort_keys=True,
        separators=(',',':'),allow_nan=False).encode()).hexdigest()
    return state


def record_pose(piece, state):
    piece[DECLARATION]=json.dumps(state,sort_keys=True,separators=(',',':'),allow_nan=False)


def verify_scene(scene, required=False):
    """Independent native triangle rays and saved-state identity on reopen."""
    import numpy as np
    pieces=[obj for obj in scene.objects if obj.get(DECLARATION)]
    if required and len(pieces)!=1:
        raise RuntimeError('Expected one native S24 contact witness')
    reports=[]
    for piece in pieces:
        state=json.loads(piece[DECLARATION]);expected=state.pop('state_sha256')
        actual=hashlib.sha256(json.dumps(state,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
        if actual!=expected or state['version']!=VERSION:
            raise RuntimeError('S24 contact state changed')
        points,geometry=_local_vertices(piece);context=_surface_context(scene)
        if geometry!=state['native_geometry_signatures'] or context['sha256']!=state['native_ground_sha256']:
            raise RuntimeError('S24 native tire or actual support geometry changed')
        for current,declared in ((piece.location,state['location_local_m']),
                (piece.rotation_euler,state['rotation_xyz_radians'])):
            if max(abs(float(a)-b) for a,b in zip(current,declared))>3e-6:
                raise RuntimeError('S24 wheel pose changed after candidate application')
        matrix=np.asarray(piece.matrix_world)
        world=points@matrix[:3,:3].T+matrix[:3,3]
        rows=[]
        for index,point in enumerate(world):
            z,owner=context['ray'](float(point[0]),float(point[1]))
            rows.append((float(point[2]-z),index,owner,list(map(float,point)),z))
        minimum=min(rows,key=lambda row:row[0]);lowest=min(rows,key=lambda row:row[3][2])
        if minimum[0]<-2e-5:
            raise RuntimeError('Native S24 wheel penetrates evaluated pavement')
        reports.append({'version':VERSION,'piece':piece.name,'state_sha256':expected,
            'geometry_signatures':geometry,'native_ground_sha256':context['sha256'],
            'world_center_m':list(map(float,piece.matrix_world.translation)),
            'evaluated_vertex_count':len(points),'minimum_gap_m':minimum[0],
            'closest_contact':{'vertex':minimum[1],'surface':minimum[2],
                'world_m':minimum[3],'surface_z_m':minimum[4]},
            'lowest_vertex':{'vertex':lowest[1],'world_m':lowest[3],
                'surface':lowest[2],'surface_z_m':lowest[4],'gap_m':lowest[0]},
            'gravity_events':state['gravity_events'],'strict_nonpenetration':True,
            'source_motion_pass':False,'native_visual_pass':False})
    return {'version':VERSION,'witnesses':reports,'required':bool(required)}
