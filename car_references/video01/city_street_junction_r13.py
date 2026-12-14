"""Fixed city street/junction candidate, independent of the camera clock.

The frozen R13 camera/traffic combination has a metric conflict documented by
the paired QA report. This helper and its road-only integration patch remain
INACTIVE until a joint camera/traffic solution preserves observed content.
It is not an approved environment, camera calibration or motion pass.

The incoming road is 11.95 m wide, turns through the measured plant-row axis,
and joins the existing positive-Y cross street. All dimensions are metres.
The one named road is a connected, closed mesh with a level Z0 top. Its native
BVH remains compatible with the unchanged rear-tire contact/history guard.
There are no camera-facing surfaces, frame switches, hidden asphalt planes,
per-frame world transforms, negative plant roots or sloping wall crests.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

VERSION = 'V01_CITY_FIXED_JUNCTION_R13_CANDIDATE_01'
REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
ROAD_NAME = 'Sale road continuous surface'
SIDEWALK_Z = .14
NEAR_CURB_X = 1.15
FAR_CURB_X = -10.8
ROAD_WIDTH = NEAR_CURB_X-FAR_CURB_X
HALF_WIDTH = ROAD_WIDTH/2
CENTRE_X = (NEAR_CURB_X+FAR_CURB_X)/2
TURN_START_Y = -10.
BRANCH_TANGENT = (.4129539750890259, -.9107518941012568)
BRANCH_NORMAL = (-BRANCH_TANGENT[1], BRANCH_TANGENT[0])
TURN_ANGLE = math.atan2(BRANCH_TANGENT[0], -BRANCH_TANGENT[1])
PLANT_LINE_NORMAL = -17.1667393
PLANT_SETBACK = .70
FAR_BRANCH_CURB_NORMAL = PLANT_LINE_NORMAL+PLANT_SETBACK
CENTRE_BRANCH_NORMAL = FAR_BRANCH_CURB_NORMAL+HALF_WIDTH
# A fixed circle is tangent to both measured axes. The radius is solved from
# the stated incoming width, turn start, and planted curb offset, not traffic.
TURN_RADIUS = ((BRANCH_NORMAL[0]*CENTRE_X+BRANCH_NORMAL[1]*TURN_START_Y
                -CENTRE_BRANCH_NORMAL)/(1.-math.cos(TURN_ANGLE)))
TURN_LENGTH = TURN_RADIUS*TURN_ANGLE
INCOMING_START_STATION = -(22.5-TURN_START_Y)
BRANCH_END_STATION = TURN_LENGTH+235.
CURB_WIDTH = .24
WALK_WIDTH = 4.2
FAR_WALK_WIDTH = 3.8
CROSS_STREET_X = (-80., 80.)
CROSS_STREET_Y = (22.5, 33.5)
YELLOW_CENTRE_OFFSET = -2.155

# Independent ground-foot measurements pooled across source500/515/530.
# Heights are separate, explicit canopy inferences, never used to infer feet.
PLANTED_ROW = (
    {'id':'near', 'root':(-8.3406,-23.3180,.14), 'height':3.30, 'yaw':.38},
    {'id':'middle', 'root':(-5.14775,-29.9200,.14), 'height':3.05, 'yaw':1.12},
    {'id':'far', 'root':(-2.5402,-36.1230,.14), 'height':2.95, 'yaw':-.40},
)


def street_frame(station):
    """Centre, unit tangent, and unit owner-side normal along one fixed axis."""
    s=float(station)
    if not math.isfinite(s):
        raise ValueError('Street station must be finite')
    if s<=0.:
        return ((CENTRE_X,TURN_START_Y-s),(0.,-1.),(1.,0.))
    angle=min(TURN_ANGLE,s/TURN_RADIUS)
    normal=(math.cos(angle),math.sin(angle))
    tangent=(math.sin(angle),-math.cos(angle))
    point=(CENTRE_X+TURN_RADIUS*(1.-normal[0]),
           TURN_START_Y-TURN_RADIUS*normal[1])
    if s>TURN_LENGTH:
        point=tuple(point[i]+(s-TURN_LENGTH)*tangent[i] for i in (0,1))
    return point,tangent,normal


def lane_point(station,offset,z=0.):
    point,_,normal=street_frame(station)
    return tuple(point[i]+float(offset)*normal[i] for i in (0,1))+(float(z),)


def nearest_street_frame(xy):
    """Analytic closest centreline witness; no image, camera or frame input."""
    x,y=map(float,xy);candidates=[]
    incoming=min(0.,TURN_START_Y-y)
    candidates.append(incoming)
    cx=CENTRE_X+TURN_RADIUS
    angle=max(0.,min(TURN_ANGLE,math.atan2(TURN_START_Y-y,cx-x)))
    candidates.append(TURN_RADIUS*angle)
    end,tangent,_=street_frame(TURN_LENGTH)
    beyond=max(0.,sum((p-e)*t for p,e,t in zip((x,y),end,tangent)))
    candidates.append(TURN_LENGTH+beyond)
    station=min(candidates,key=lambda s:sum((p-q)**2 for p,q in zip((x,y),street_frame(s)[0])))
    point,tangent,normal=street_frame(station)
    offset=sum((p-q)*n for p,q,n in zip((x,y),point,normal))
    return {'station_m':station,'lateral_offset_m':offset,
            'centre_xy_m':point,'tangent_xy':tangent,'normal_xy':normal,
            'distance_to_near_curb_m':HALF_WIDTH-offset,
            'distance_to_far_curb_m':HALF_WIDTH+offset}


def road_clearance(xy):
    """Signed lateral road clearance away from the cross-street junction."""
    witness=nearest_street_frame(xy)
    return min(witness['distance_to_near_curb_m'],witness['distance_to_far_curb_m'])


def stations():
    # Fixed tessellation: 24 equal arc steps, 2m incoming/walk joints and
    # 5m far continuation. Maximum arc chord departure is under 1mm.
    values={INCOMING_START_STATION,0.,TURN_LENGTH,BRANCH_END_STATION}
    values.update(float(s) for s in range(-32,1,2))
    values.update(TURN_LENGTH*i/24. for i in range(25))
    values.update(TURN_LENGTH+float(s) for s in range(5,236,5))
    return tuple(sorted(values))


def _cross_z(a,b):
    return a[0]*b[1]-a[1]*b[0]


def _counterclockwise(points):
    area=sum(_cross_z(a,b) for a,b in zip(points,points[1:]+points[:1]))
    if abs(area)<1e-10:
        raise ValueError('Degenerate city surface polygon')
    return points if area>0 else list(reversed(points))


def _closed_solid(top_polygons,top_z,bottom_z):
    """Weld top polygons and close their actual boundary; no duplicate tops."""
    if not bottom_z<top_z:
        raise ValueError('City surface thickness must be positive')
    vertices=[];lookup={};faces=[]
    def index(point,z):
        key=(round(float(point[0]),10),round(float(point[1]),10),round(float(z),10))
        if key not in lookup:
            lookup[key]=len(vertices);vertices.append(key)
        return lookup[key]
    for polygon in top_polygons:
        points=_counterclockwise([tuple(p[:2]) for p in polygon])
        faces.append(tuple(index(p,top_z) for p in points))
    top_count=len(faces);top_vertices=len(vertices)
    edges={}
    for face in faces:
        for a,b in zip(face,face[1:]+face[:1]):
            key=tuple(sorted((a,b)))
            if key in edges:
                if edges[key] is None:
                    raise ValueError('More than two road faces meet one edge')
                if edges[key]!=(b,a):
                    raise ValueError('Adjacent city faces have inconsistent winding')
                edges[key]=None
            else:edges[key]=(a,b)
    bottom={i:index(vertices[i],bottom_z) for i in range(top_vertices)}
    faces.extend(tuple(bottom[i] for i in reversed(face)) for face in faces[:top_count])
    for edge in edges.values():
        if edge is not None:
            a,b=edge;faces.append((a,b,bottom[b],bottom[a]))
    return {'vertices':vertices,'faces':faces,'top_face_count':top_count,
            'top_z_m':top_z,'bottom_z_m':bottom_z,
            'geometry_sha256':hashlib.sha256(json.dumps((vertices,faces),separators=(',',':')).encode()).hexdigest()}


def _strip(low,high,ss=None):
    values=ss or stations();polygons=[]
    for a,b in zip(values,values[1:]):
        polygons.append([lane_point(a,low),lane_point(b,low),
                         lane_point(b,high),lane_point(a,high)])
    return polygons


def surface_geometry():
    """All fixed real surfaces. This pure result is identical in every shot."""
    road_top=_strip(-HALF_WIDTH,HALF_WIDTH)
    # The T junction is partitioned at the exact incoming strip edges, so the
    # top shares/welds edges rather than layering a second road box over it.
    xs=(CROSS_STREET_X[0],FAR_CURB_X,NEAR_CURB_X,CROSS_STREET_X[1])
    y0,y1=CROSS_STREET_Y
    road_top.extend([[(a,y0),(b,y0),(b,y1),(a,y1)] for a,b in zip(xs,xs[1:])])
    result={ROAD_NAME:_closed_solid(road_top,0.,-.20),
        'Sale sidewalk slab':_closed_solid(_strip(HALF_WIDTH+CURB_WIDTH,HALF_WIDTH+WALK_WIDTH),SIDEWALK_Z,-.07),
        'Sale opposite sidewalk':_closed_solid(_strip(-HALF_WIDTH-FAR_WALK_WIDTH,-HALF_WIDTH-CURB_WIDTH),SIDEWALK_Z,-.07)}
    # Flush real curb volumes replace the old overlapping box/gutter joint.
    # The closed vertical face touches the road edge; no open slit is modelled.
    for name,lo,hi in (('Sale near curb',HALF_WIDTH,HALF_WIDTH+CURB_WIDTH),
                       ('Sale opposite curb',-HALF_WIDTH-CURB_WIDTH,-HALF_WIDTH)):
        result[name]=_closed_solid(_strip(lo,hi),SIDEWALK_Z,-.035)
    # Actual cross-street sidewalks stop at the approach, and a north parcel
    # supports the existing reverse-angle palms/low building beyond Y37.3.
    result['Sale cross street north sidewalk']=_closed_solid(
        [[(xs[0],y1),(xs[-1],y1),(xs[-1],y1+FAR_WALK_WIDTH),(xs[0],y1+FAR_WALK_WIDTH)]],SIDEWALK_Z,-.07)
    south=[]
    for a,b in ((xs[0],FAR_CURB_X-FAR_WALK_WIDTH),(NEAR_CURB_X+WALK_WIDTH,xs[-1])):
        south.append([(a,y0-WALK_WIDTH),(b,y0-WALK_WIDTH),(b,y0),(a,y0)])
    result['Sale cross street south sidewalk']=_closed_solid(south,SIDEWALK_Z,-.07)
    # Ground parcels share the outside sidewalk boundary. They are not road
    # planes and do not cover the driving/car-contact part of the street.
    for name,side,width,outer_x in (('Sale city west planted parcel',-1,FAR_WALK_WIDTH,-100.),
                                   ('Sale city east planted parcel',1,WALK_WIDTH,140.)):
        parcel_start=TURN_START_Y-(y0-WALK_WIDTH)
        parcel_stations=[parcel_start]+[s for s in stations() if s>parcel_start]
        edge=[lane_point(s,side*(HALF_WIDTH+width)) for s in parcel_stations]
        polygons=[]
        for a,b in zip(edge,edge[1:]):
            polygons.append([a,b,(outer_x,b[1]),(outer_x,a[1])])
        result[name]=_closed_solid(polygons,SIDEWALK_Z,-.20)
    result['Sale city north planted parcel']=_closed_solid(
        [[(-100.,y1+FAR_WALK_WIDTH),(140.,y1+FAR_WALK_WIDTH),(140.,330.),(-100.,330.)]],SIDEWALK_Z,-.20)
    return result


def point_on_top(xy,geometry,tolerance=1e-8):
    """Point-in-convex-polygon support witness for the generated top faces."""
    x,y=map(float,xy);vertices=geometry['vertices']
    for face in geometry['faces'][:geometry['top_face_count']]:
        polygon=[vertices[i] for i in face]
        if all(_cross_z((b[0]-a[0],b[1]-a[1]),(x-a[0],y-a[1]))>=-tolerance
               for a,b in zip(polygon,polygon[1:]+polygon[:1])):
            return True
    return False


def parcel_relocation(xy,owner_side=False,setback=1.35):
    """Move an old negative-Y tree to a fixed parcel/sidewalk station.

    Callers must record both transforms and keep the same result in S19--24.
    No current camera or output frame participates in this decision.
    """
    witness=nearest_street_frame(xy)
    offset=(HALF_WIDTH+setback)*(1. if owner_side else -1.)
    return lane_point(witness['station_m'],offset,SIDEWALK_Z)


def _native_mesh(name,geometry,material):
    import bpy
    if bpy.data.objects.get(name) is not None:
        raise RuntimeError('Install fixed city street before any legacy surface: '+name)
    mesh=bpy.data.meshes.new(name+' fixed junction mesh')
    mesh.from_pydata(geometry['vertices'],[],geometry['faces']);mesh.update()
    mesh.materials.append(material)
    actual=[tuple(v.co) for v in mesh.vertices]
    error=max(abs(a-b) for p,q in zip(actual,geometry['vertices']) for a,b in zip(p,q))
    topology=[tuple(p.vertices) for p in mesh.polygons]
    if error>3e-5 or topology!=geometry['faces']:
        raise RuntimeError('Native fixed-junction mesh readback differs from the pure geometry')
    obj=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(obj)
    obj['city_street_junction_revision']=VERSION
    obj['geometry_sha256']=geometry['geometry_sha256']
    obj['native_geometry_sha256']=hashlib.sha256(json.dumps((actual,topology),separators=(',',':')).encode()).hexdigest()
    obj['native_vertex_readback_max_error_m']=error
    obj['surface_top_z_m']=geometry['top_z_m']
    obj['world_fixed_all_city_shots']=True
    # Source photo materials use the unchanged World texture coordinates
    # object, so native geometry topology does not stretch the source maps.
    return obj


def build_street_surfaces(materials):
    """Replacement for legacy road/walk boxes, not an overlay on top of them.

    Required integration: location_city delegates its surface build here;
    city_distance skips obsolete straight +/-90m extensions under this exact
    receipt; traffic must be reconciled before native dispatch. None of the
    native tire history, asset, save/reopen or source guards are relaxed.
    """
    import bpy
    if bpy.context.scene.get('city_street_junction_json'):
        raise RuntimeError('Fixed street candidate was already installed')
    required={'road','walk','curb','stripe','parcel','gutter','joints'}
    if not required.issubset(materials):
        raise ValueError('Missing fixed-junction materials: '+repr(sorted(required-set(materials))))
    layout=surface_geometry();objects=[]
    for name,geometry in layout.items():
        kind=('road' if name==ROAD_NAME else 'curb' if 'curb' in name
              else 'parcel' if 'parcel' in name else 'walk')
        objects.append(_native_mesh(name,geometry,materials[kind]))
    # A pair of real narrow paint layers follows the same road axis; no old
    # straight centreline extends through the turn or north planted parcel.
    for i,offset in enumerate((YELLOW_CENTRE_OFFSET-.12,YELLOW_CENTRE_OFFSET+.12)):
        geometry=_closed_solid(_strip(offset-.0425,offset+.0425),.004,.0005)
        objects.append(_native_mesh('Sale fixed double yellow %d'%i,geometry,materials['stripe']))
    # Preserve the original gutter and concrete-joint cues on the same fixed
    # curved walk. Each tiny layer has a distinct top, never a coplanar patch.
    geometry=_closed_solid(_strip(HALF_WIDTH-.27,HALF_WIDTH),.002,.0005)
    objects.append(_native_mesh('Sale near concrete gutter',geometry,materials['gutter']))
    cross=[]
    for s in range(-32,int(BRANCH_END_STATION),2):
        cross.extend(_strip(HALF_WIDTH+CURB_WIDTH,HALF_WIDTH+WALK_WIDTH,(s-.006,s+.006)))
    objects.append(_native_mesh('Sale fixed sidewalk cross joints',
        _closed_solid(cross,.142,.1405),materials['joints']))
    for i,offset in enumerate((HALF_WIDTH+1.17,HALF_WIDTH+2.50,HALF_WIDTH+3.81)):
        objects.append(_native_mesh('Sale fixed sidewalk longitudinal joint %d'%i,
            _closed_solid(_strip(offset-.006,offset+.006),.142,.1405),materials['joints']))
    record=geometry_contract()
    record['native_objects']=[o.name for o in objects]
    record['native_road_top_polygon_count']=layout[ROAD_NAME]['top_face_count']
    record['legacy_surface_layers_created']=False
    bpy.context.scene['city_street_junction_json']=json.dumps(record,sort_keys=True)
    return record


def distance_surface_contract():
    """Verify the installed native surface before skipping legacy extensions.

    This contract supplies real negative-Y branch and positive-Y T-junction
    ground. It does not pretend that the old straight road boxes were built.
    """
    import bpy
    raw=bpy.context.scene.get('city_street_junction_json')
    if not raw:
        raise RuntimeError('No fixed junction receipt for distance integration')
    receipt=json.loads(raw)
    if receipt.get('schema')!=VERSION:
        raise RuntimeError('Fixed junction receipt schema changed')
    layout=surface_geometry();records=[]
    for name,geometry in layout.items():
        obj=bpy.data.objects.get(name)
        if (obj is None or obj.type!='MESH' or obj.get('city_street_junction_revision')!=VERSION
            or obj.get('geometry_sha256')!=geometry['geometry_sha256']
            or receipt.get('surface_geometry_sha256',{}).get(name)!=geometry['geometry_sha256']):
            raise RuntimeError('Missing or changed fixed street native support: '+name)
        actual=[tuple(obj.matrix_world@v.co) for v in obj.data.vertices]
        faces=[tuple(p.vertices) for p in obj.data.polygons]
        if (len(actual)!=len(geometry['vertices']) or faces!=geometry['faces']
            or max(abs(a-b) for p,q in zip(actual,geometry['vertices']) for a,b in zip(p,q))>3e-5):
            raise RuntimeError('Native world surface changed after fixed street creation: '+name)
        records.append({'object':name,'geometry_sha256':geometry['geometry_sha256'],
                        'top_z_m':geometry['top_z_m']})
    return [{'schema':VERSION,'surface_policy':'USE_EXISTING_VERIFIED_FIXED_JUNCTION',
             'native_world_surfaces':records,'obsolete_straight_extensions_created':False,
             'branch_end_station_m':BRANCH_END_STATION,'north_parcel_max_y_m':330.}]


def build_planted_row():
    """Complete native trees with actual sidewalk support; no shadow cards."""
    import bpy
    from . import common as C
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    source_sha='28175de1f330404e3c1875267f4685839d467badb1ae859f569a5a89947638df'
    entry=C._entry('nature-palm-kit')
    if entry['sha256']!=source_sha or hashlib.sha256((C.REPO/entry['path']).read_bytes()).hexdigest()!=source_sha:
        raise RuntimeError('Fixed sidewalk palms require the original licensed kit')
    walk=bpy.data.objects.get('Sale opposite sidewalk')
    if walk is None or walk.get('city_street_junction_revision')!=VERSION:
        raise RuntimeError('Build the fixed opposite sidewalk before its planted row')
    bpy.context.view_layer.update()
    vertices=[walk.matrix_world@v.co for v in walk.data.vertices]
    tree=BVHTree.FromPolygons(vertices,[tuple(p.vertices) for p in walk.data.polygons],all_triangles=False)
    records=[]
    for spec in PLANTED_ROW:
        root_point=Vector(spec['root'])
        hit,normal,polygon,distance=tree.ray_cast(root_point+Vector((0,0,.1)),Vector((0,0,-1)),.2)
        if hit is None or (hit-root_point).length>2e-5 or normal.z<.9999:
            raise RuntimeError('Fixed small palm root misses its real sidewalk top')
        root=C.palm(spec['root'],height=spec['height'],yaw=spec['yaw'],variety='PWA')
        root.name='Sale measured '+spec['id']+' sidewalk palm'
        root['city_street_junction_revision']=VERSION
        root['source_ground_measurement']=spec['id']
        records.append({**spec,'object':root.name,'native_support_object':walk.name,
                        'native_support_polygon':int(polygon),'native_root_gap_m':(hit-root_point).length,
                        'source_sha256':source_sha,
                        'root_height_is_level_sidewalk':True,'complete_tree_visible_all_city_shots':True})
    return records


def geometry_contract():
    layout=surface_geometry()
    return {'schema':VERSION,'status':'INACTIVE_FIXED_WORLD_CANDIDATE_REQUIRES_JOINT_TRAFFIC_RECONCILIATION',
        'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'reference_sha256':REFERENCE_SHA256,'same_world_shots':[19,20,21,22,23,24],
        'near_curb_x_m':NEAR_CURB_X,'incoming_far_curb_x_m':FAR_CURB_X,
        'carriageway_width_m':ROAD_WIDTH,'turn_start_y_m':TURN_START_Y,
        'double_yellow_lateral_offset_m':YELLOW_CENTRE_OFFSET,
        'turn_radius_m':TURN_RADIUS,'turn_angle_rad':TURN_ANGLE,
        'branch_tangent_xy':BRANCH_TANGENT,'branch_normal_xy':BRANCH_NORMAL,
        'measured_plant_line_normal_m':PLANT_LINE_NORMAL,
        'inferred_plant_setback_m':PLANT_SETBACK,
        'ground_and_wall_policy':'Level road Z0 / walk Z.14 / vertical constant-height walls; no slope fitting',
        'surface_geometry_sha256':{name:g['geometry_sha256'] for name,g in layout.items()},
        'road_contact_guard_name_preserved':ROAD_NAME,
        'separate_negative_y_old_extension_allowed':False,
        'source_frame_or_camera_inputs_to_geometry':False,
        'native_quality_pass':False,'motion_pass':False,
        'open_constraints':['Fixed R13 camera plus realistic van height cannot match both observed roof and tire contact.',
                            'The moderate constant-speed van deliberately retains source-image residuals; there is no hidden time reset.',
                            'Wall crest/toe correspondence does not yet establish a compatible constant-height metric wall.',
                            'Native shared-shot holdouts are required for traffic, street furniture, wall and skyline.']}
