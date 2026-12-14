"""Reference-specific sale street, S19--S24, built as native reusable geometry.

Observed: pale pavement; a pink/white Art Deco facade across the road; a
diagonal palm; a passing white windowed van; a distant approaching dark SUV;
white signal masts; and a hedge/grass strip behind the seller.  Coordinates,
building depths and unseen continuations are construction hypotheses.  No
reference picture, rendered character, or image-generated texture is used.

The curb is +X of the parked E46, whose nose is -Y.  The same world locations
serve the cabin views, side view, departure and final reverse angle.  Traffic
is evaluated directly from the absolute reference frame and has no stateful
simulation.  New asset source/hash locks are in CITY_ADDITIONAL_ASSETS.json.
"""
import math
import random
import json

import bpy

from . import common as C

CURB_X = 1.15
SIDEWALK_Z = .14
SELLER_STAND = (2.1, -.3, SIDEWALK_Z)
CRASH_ORIGIN = (2.1, 3.2, SIDEWALK_Z)
VAN_LANE_X = -8.3
VAN_Y_KEYS = (
    (475,(3.791302,)),(479,(.379290,)),(483,(-3.032722,)),
    (487,(-6.617692,)),(500,(-24.009972,)),(508,(-30.646415,)),
    (515,(-37.405710,)),(530,(-56.524112,)),(533,(-61.393974,)),
)

# Source F508/F515/F522/F533 vehicle envelopes, fitted in the moving S23
# camera.  These are authored trajectories, not a traffic simulation.
SUV_APPROACH_KEYS = (
    (500,(-.9,-45.2)),(508,(-1.435,-34.110)),
    (512,(-.900,-28.444)),(515,(-1.105,-24.197)),
    (518,(-1.257,-21.809)),(522,(-1.662,-19.112)),
    (526,(-2.162,-16.645)),(530,(-2.405,-13.605)),
    (533,(-2.813,-11.596)),
)


def sample_street_motion(keys, frame):
    """Shape-preserving cubic keys; continuous motion without state or bake.

    Harmonic-mean slopes keep a sampled turning point from overshooting the
    adjacent observed positions.  Frame values remain reference-zero-based.
    """
    if frame <= keys[0][0]:
        return tuple(keys[0][1])
    if frame >= keys[-1][0]:
        return tuple(keys[-1][1])
    i=next(i for i in range(len(keys)-1) if keys[i][0]<=frame<=keys[i+1][0])
    a,b=keys[i],keys[i+1];duration=b[0]-a[0];t=(frame-a[0])/duration
    def slope(index,dimension):
        if index==0:
            return (keys[1][1][dimension]-keys[0][1][dimension])/(keys[1][0]-keys[0][0])
        if index==len(keys)-1:
            return (keys[-1][1][dimension]-keys[-2][1][dimension])/(keys[-1][0]-keys[-2][0])
        before=keys[index][0]-keys[index-1][0];after=keys[index+1][0]-keys[index][0]
        left=(keys[index][1][dimension]-keys[index-1][1][dimension])/before
        right=(keys[index+1][1][dimension]-keys[index][1][dimension])/after
        if left*right<=0:
            return 0.
        w1=2*after+before;w2=after+2*before
        return (w1+w2)/(w1/left+w2/right)
    return tuple((2*t**3-3*t*t+1)*a[1][d]+(t**3-2*t*t+t)*duration*slope(i,d)
                 +(-2*t**3+3*t*t)*b[1][d]+(t**3-t*t)*duration*slope(i+1,d)
                 for d in range(len(a[1])))


def sampled_path_distance(keys, frame):
    """Distance along the observed XY polyline, sufficient for wheel phase."""
    total=0.
    for a,b in zip(keys,keys[1:]):
        if frame<=a[0]:
            break
        fraction=min(1.,(frame-a[0])/(b[0]-a[0]))
        total+=math.hypot(b[1][0]-a[1][0],b[1][1]-a[1][1])*fraction
    return total


def _stucco(name, color, scale=55., bump=.012):
    material = C.mat(name, color, .82)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes.get('Principled BSDF')
    texture = nodes.new('ShaderNodeTexNoise')
    texture.inputs['Scale'].default_value = scale
    texture.inputs['Detail'].default_value = 2.2
    normal = nodes.new('ShaderNodeBump')
    normal.inputs['Strength'].default_value = .18
    normal.inputs['Distance'].default_value = bump
    links.new(texture.outputs['Fac'], normal.inputs['Height'])
    links.new(normal.outputs['Normal'], shader.inputs['Normal'])
    return material


def _photo_surface(asset, name, low, high, tile):
    """Keep sourced roughness/bump while fitting the observed pale city tint."""
    material = C.photo_material(asset, name, tile=tile, dark=True)
    ramp = next(n for n in material.node_tree.nodes if n.type == 'VALTORGB')
    ramp.color_ramp.elements[0].color = (*low, 1)
    ramp.color_ramp.elements[1].color = (*high, 1)
    return material


def _road_and_walk():
    road = _photo_surface('damaged_concrete_floor_03', 'Sale pale weathered asphalt',
                          (.19,.19,.185), (.37,.35,.32), 5.5)
    from .city_surface_r13 import refine_road_material
    road_diagnostics = refine_road_material(road)
    pavement = _photo_surface('concrete_floor_02', 'Sale pinkish concrete walk',
                              (.32,.27,.23), (.57,.48,.41), 3.5)
    curb = _stucco('Sale light beige curb', (.59,.56,.45), 45, .006)
    joints = C.mat('Sale paving expansion joints', (.18,.17,.15), .92)
    gutter = C.mat('Sale weathered gutter', (.35,.34,.30), .94)
    stripe = C.mat('Sale faded yellow road paint', (.63,.49,.15), .87)
    C.box('Sale road continuous surface', (-8,0,-.10), (18.3,180,.20), road)
    # The original slab started at1.15 while the curb ended at1.25. Their
    # coplanar top faces overlapped by0.10m and produced a dark render seam.
    # Join the closed solids at the real back edge of the unchanged curb;
    # retain the far walk edge, height and combined structural footprint.
    walk_near, walk_far = CURB_X+.10, 5.35
    C.box('Sale sidewalk slab', ((walk_near+walk_far)/2,0,.035),
          (walk_far-walk_near,180,.21), pavement)
    C.box('Sale near curb', (CURB_X,0,.055), (.20,180,.17), curb, .012)
    C.box('Sale near concrete gutter', (.92,0,-.002), (.27,180,.018), gutter)
    C.box('Sale opposite sidewalk', (-19,0,.035), (3.8,180,.21), pavement)
    C.box('Sale opposite curb', (-17.1,0,.055), (.20,180,.17), curb, .012)
    for y in range(-60,76,2):
        C.box('Sale sidewalk cross joint', (3.24,y,.141), (3.95,.012,.003), joints)
    for x in (2.32, 3.65, 4.96):
        C.box('Sale sidewalk longitudinal joint', (x,0,.141), (.012,165,.003), joints)
    for x in (-7.10, -6.86):
        C.box('Sale double yellow lane line', (x,0,.006), (.085,175,.008), stripe)
    # A real transverse intersection appears behind the final reaction angle.
    C.box('Sale cross street', (-3,28,-.085), (100,11,.17), road)
    for x in range(-13,3,2):
        C.box('Sale distant pedestrian crossing', (x,24.6,.007), (1.0,2.0,.010),
              C.mat('Sale worn white road paint', (.66,.65,.58), .88))
    road_diagnostics['curb_walk_join_r18'] = {
        'old_coplanar_overlap_x_m':[1.15,1.25],
        'new_walk_x_m':[walk_near,walk_far],
        'curb_center_width_top_m':[CURB_X,.20,.14],
        'walk_top_m':.14,'combined_support_footprint_unchanged':True,
        'road_curb_and_existing_object_poses_unchanged':True,
        'status':'CANDIDATE_ACTUAL_SEAM_REVIEW_REQUIRED'}
    return road_diagnostics


def _facade_window(x, y, z, width, height, frame, glass, name):
    """A shallow window recess and frame on an X-facing exterior wall."""
    C.box(name+' recess', (x-.025,y,z), (.035,width,height), glass, .006)
    for yy in (y-width/2, y, y+width/2):
        C.box(name+' vertical mullion', (x,yy,z), (.07,.055,height+.09), frame)
    for zz in (z-height/2, z, z+height/2):
        C.box(name+' horizontal mullion', (x,y,zz), (.07,width+.10,.055), frame)


def _pink_facade():
    pink = _stucco('Sale pale salmon stucco', (.65,.38,.40), 38, .012)
    white = _stucco('Sale warm white facade', (.69,.70,.65), 42, .009)
    trim = C.mat('Sale off-white window frames', (.68,.70,.65), .72)
    grey = C.mat('Sale facade shaded glass', (.28,.31,.29), .34, .14)
    black_glass = C.mat('Sale ground floor dark glazing', (.025,.038,.040), .23, .20)
    frieze = C.mat('Sale pink ceramic frieze', (.57,.23,.27), .58)
    front = -23.2
    C.box('Sale pink building volume', (front-4,11,18.5), (8,24,37), pink, .025)
    C.box('Sale white lower facade field', (front+.06,12.5,10.0), (.16,20.7,14.2), white)
    C.box('Sale ground floor lintel', (front+.18,11,2.45), (.45,24,.62), white)
    C.box('Sale pink tiled belt', (front+.31,11,3.05), (.14,24,.47), frieze)
    for yy in [2.3+2.7*k for k in range(8)]:
        C.box('Sale Art Deco facade rib', (front+.22,yy,10.25), (.23,.21,14.5), white, .012)
        for zz in (5.2,8.3,11.4,14.5):
            _facade_window(front+.19,yy+1.1,zz,1.35,2.05,trim,grey,'Sale lower sash')
    for yy in (.5,4.,7.5,11.,14.5,18.,21.5):
        for zz in (19.1,22.4,25.7,29.,32.3,35.6):
            _facade_window(front+.08,yy,zz,1.28,1.75,trim,grey,'Sale upper pink sash')
            # Small horizontal AC/grille boxes are visible on the pink tiers.
            C.box('Sale upper air conditioner', (front+.21,yy,zz-1.19), (.31,.79,.29),
                  C.mat('Sale aged AC metal', (.34,.33,.31), .72), .012)
    for yy in range(0,23,2):
        _facade_window(front+.24,yy+.85,1.29,1.90,1.70,trim,black_glass,'Sale storefront')
    # The reference's pink low wall remains independent from the tall building.
    C.box('Sale opposite pink low wall', (-19.0,10,.55), (.22,23,1.10), pink, .015)
    C.box('Sale opposite wall coping', (-19.0,10,1.12), (.29,23,.08), white, .015)
    for yy in (1.0,5.6,10.5,15.7,20.0):
        C.palm((-20.7,yy,.14), height=3.5, yaw=yy*.23, variety='PRY')


def _near_wall():
    """Cream wall/grey inset behind the owner in the two cabin views."""
    cream = _stucco('Sale near warm cream wall', (.57,.51,.39), 35, .012)
    plaster = _stucco('Sale near grey inset plaster', (.49,.49,.44), 46, .010)
    # Backprojection of the visible F410 corner (465,67) onto X=5.45.
    # The old wall extended to Y=3.7 and covered the required upper sky.
    # Reference F410/F466 show a broad plaster inset, not three dark windows.
    end_y=1.7723;start_y=-12.3;top=4.616
    centre_y=(start_y+end_y)/2;span=end_y-start_y
    C.box('Sale owner-side building shell', (6.95,centre_y,top/2), (3.0,span,top), plaster)
    C.box('Sale owner-side cream header', (5.37,centre_y,top-.32), (.24,span,.64), cream)
    for yy in (start_y+.28,end_y-.12):
        C.box('Sale owner-side square pier', (5.34,yy,top/2), (.28,.55,top), cream, .012)


def _reaction_white_tower():
    """The observed flat white slab in S24, without invented tiered floors.

    Its vertical right edge and one narrow seam are measured in F606. Depth
    and unseen side extents are inferred; the complete closed volume remains
    fixed in the shared street, rather than following the camera.
    """
    yaw=.13449522494792854
    corner=(-13.264688481115247,110.,.14)
    center=(-31.049794689874844,114.65725210216719,40.14)
    seam_center=(-19.119437101551,109.17750829892596,40.14)
    white=_stucco('Sale reaction flat white tower plaster',(.70,.69,.65),38,.008)
    recessed=_stucco('Sale reaction tower narrow recess',(.40,.39,.35),38,.005)
    body=C.box('Sale reaction observed flat white tower',center,(34,14,80),white,.008)
    body.rotation_euler.z=yaw
    seam=C.box('Sale reaction tower single vertical seam',seam_center,(.20,.07,80),recessed)
    seam.rotation_euler.z=yaw
    body['reference_role']='S24 flat white left tower; source F598/F606, no projecting floor stack'
    body['native_geometry_status']='CANDIDATE_PENDING_SAME_FRAME_GITHUB_QA'
    return {
        'status':'CANDIDATE_PENDING_GITHUB_IMAGE_QA',
        'reference_frames':[598,606],
        'observed_shape':'flat white slab, narrow vertical seam, top outside frame',
        'superseded_shape':'generic office-tower projecting repeated floors',
        'source_pin_native_pixels':{'right_edge_at_y520':[228,520],'seam_at_y520':[106,520]},
        'world_front_right_corner':list(corner),'world_center':list(center),
        'dimensions_m':[34,14,80],'yaw_radians':yaw,
        'depth_and_unseen_extent':'inferred; fixed world closed architecture',
    }


def _tower_exteriors():
    """Sourced departure towers and source-specific reaction architecture."""
    C.import_asset('office-tower', (-31,-45,.14), height=56, yaw=math.pi/2,
                   name='Sale departure white window-grid tower')
    C.import_asset('korean-apartment-tower', (-44,-72,.14), height=71,
                   name='Sale departure distant vertical apartment tower')
    reaction_tower=_reaction_white_tower()
    C.import_asset('korean-apartment-tower', (12.7,53,.14), height=49, yaw=math.pi/2,
                   name='Sale reaction right light tower')
    white = _stucco('Sale white boundary wall', (.67,.69,.65), 34, .016)
    teal = C.mat('Sale muted teal tower fascia', (.20,.38,.40), .83)
    C.box('Sale departure white boundary wall', (-18.1,-44,1.25), (.35,43,2.5), white, .015)
    C.box('Sale departure teal fascia', (-18.5,-43,8.0), (1.1,25,2.5), teal)
    for y in (-55,-47,-39,-31):
        C.box('Sale tower street columns', (-18.6,y,4.0), (1.3,1.3,8.0), white)
    # Preserve the visible low building at screen-left while leaving the
    # street-depth corridor open.  The prior 26m wall closed the whole view.
    C.box('Sale far intersection low building', (-10.8,61.0,1.9), (20,7.0,3.8), white)
    C.box('Sale far intersection parapet', (-10.8,57.25,3.72), (20,.55,.35), white)
    glazing = C.mat('Sale distant shaded low windows', (.23,.28,.28), .46)
    for x in (-18,-14,-10,-6,-2):
        C.box('Sale far intersection window', (x,57.42,1.65), (2.6,.05,1.25), glazing)
    return reaction_tower


def _signal_mast(x, y, height, arm_x, front=True):
    white = C.mat('Sale ivory street steel', (.73,.72,.63), .66, .12)
    dark = C.mat('Sale dark traffic signal housing', (.025,.027,.025), .65)
    C.cylinder('Sale street mast foot', (x,y,.22), .17,.44,white,16)
    C.rod('Sale street mast upright',(x,y,.18),(x,y,height),.095,white,12)
    C.rod('Sale street mast horizontal arm',(x,y,height-.15),(arm_x,y,height-.15),.082,white,12)
    sx=arm_x+.9 if arm_x<x else arm_x-.9
    body=C.box('Sale traffic signal', (sx,y,height-.75), (.28,.24,1.1),dark,.035)
    red=C.mat('Sale visible traffic signal red',(.48,.018,.004),.4,emission=.45)
    green=C.mat('Sale unlit traffic signal green',(.007,.045,.010),.6)
    for zz,material in ((height-.45,red),(height-.75,dark),(height-1.05,green)):
        lens=C.cylinder('Sale signal circular lens',(sx,y-.132 if front else y+.132,zz),.083,.026,material,20)
        lens.rotation_euler.x=math.pi/2
    body['reference_role']='distant_street_signal_not_garden_pergola'


def _palms_and_garden():
    # Opposite side of the road.  The diagonal trunk is a rotated real palm,
    # preserving leaves, bark geometry, origin and shadow through all shots.
    leaning=C.palm((-17.9,-.7,.14),height=18.1,yaw=.12,variety='PWA')
    leaning.rotation_euler.x=.48
    C.palm((-19.4,.4,.14),height=11.8,yaw=.6,variety='PWA')
    C.palm((-18.2,5.8,.14),height=17.5,yaw=-.8,variety='PWA')
    for i,y in enumerate((-62,-46,-32,-21,18,35,51,67)):
        C.palm((-17.8,y,.14),height=12.0+(i%3)*2.2,yaw=i*.7,variety='PWA')
    for i,(x,y,h) in enumerate(((4.5,22,15.1),(4.8,38,15.1),(5.1,57,13.5),
                               (2.0,-22,14),(2.0,-42,16),(1.7,-62,13))):
        C.palm((x,y,.14),height=h,yaw=i*.87,variety='PWA')
    for i,(x,y,h) in enumerate(((-5.8,43,9.8),(-6.4,61,12),
                               (-7.0,84,11.2),(-7.6,108,11.7))):
        C.palm((x,y,.14),height=h,yaw=.31+i*.73,variety='PWA')
    tree,objects=C.import_asset('plane-tree',(7.4,12.0,.14),height=10.5,yaw=.4,
                                 name='Sale final broadleaf tree beside hedge')
    C.foliage_materials(objects)
    lawn=C.mat('Sale garden dark grass base',(.055,.12,.022),.95)
    C.box('Sale reaction grass inset',(8.0,17.0,.12),(8.2,26,.04),lawn)
    for i in range(13):
        root,objects=C.import_asset('clipped-hedge-straight',(3.9,5.3+i*1.40,.14),
                                      height=1.15,yaw=math.pi/2,
                                      name='Sale final clipped hedge segment')
        C.foliage_materials(objects)
        root['reference_role']='hedge_in_final_reverse_angle'
    rng=random.Random(190024)
    for i in range(32):
        x=4.35+(i%4)*1.02
        y=5.1+(i//4)*1.06
        root,objects=C.import_asset('lawn-tufts',(x,y,.146),scale=1.02,
                                      yaw=rng.uniform(-math.pi,math.pi),
                                      name='Sale close lawn tuft patch')
        C.foliage_materials(objects)
    _signal_mast(1.0,28.0,7.2,-14.5)
    _signal_mast(-1.2,51.0,6.3,-8.0)
    _signal_mast(1.0,-25.0,7.1,-14.5,False)
    # Slim white angled sidewalk light beside the hedge, visible at right.
    steel=C.mat('Sale ivory street steel',(.73,.72,.63),.66,.12)
    C.rod('Sale right sidewalk light',(4.1,18.6,.14),(4.1,18.6,3.8),.075,steel)
    C.rod('Sale right light angled arm',(4.1,18.6,3.8),(4.9,18.6,4.7),.07,steel)
    C.box('Sale right light head',(4.92,18.6,4.72),(.48,.21,.10),steel,.025)
    from .city_surface_r13 import add_complete_shadow_palms
    return add_complete_shadow_palms()


def _traffic(frame):
    traffic=[]
    if 475 <= frame <= 533:
        # One grounded absolute-frame trajectory survives the499/500 cut.
        # The unseen488..499 interval is interpolated, not a second object
        # transform or a per-shot reset. Its acceleration remains inferred.
        y=sample_street_motion(VAN_Y_KEYS,frame)[0]
        distance=VAN_Y_KEYS[0][1][0]-y
        root,objects=C.import_asset('kei-van',(VAN_LANE_X,y,0),yaw=0,
                                     name='Sale reference passing white van')
        root.scale=(1.04,1.18,.98)
        for ob in objects:
            name=ob.name.split('.')[0]
            if name=='roof_rack':
                ob.hide_render=True
            if name in {'wheel_FL','wheel_FR','wheel_RL','wheel_RR'}:
                ob.rotation_euler.x+=distance/.285
        root['reference_motion']='S22 front image-left; S23 rear view receding; same grounded world-Y path'
        root['trajectory_reference_frames']=[key[0] for key in VAN_Y_KEYS]
        root['trajectory_status']='CANDIDATE; unseen acceleration and late S23 silhouette need motion QA'
        root['van_lane_x']=VAN_LANE_X
        root['cross_cut_path_continuous']=True
        root['adaptation']='source white windowed van; roof rack hidden; modest length fit'
        traffic.append(root.name)
    if 500 <= frame <= 533:
        x,y=sample_street_motion(SUV_APPROACH_KEYS,frame)
        root,objects=C.import_asset('suv',(x,y,0),yaw=math.pi,
                                     name='Sale distant approaching dark SUV')
        root['reference_motion']='Approaches to foreground by F533; sampled native-frame envelope fit'
        root['trajectory_reference_frames']=[key[0] for key in SUV_APPROACH_KEYS]
        distance=sampled_path_distance(SUV_APPROACH_KEYS,frame)
        copied={}
        for ob in objects:
            if ob.type=='MESH':
                for slot in ob.material_slots:
                    material=slot.material
                    if not material or not material.name.startswith('paint_body'):
                        continue
                    if material.name not in copied:
                        clone=material.copy();clone.name='Sale SUV charcoal metallic paint'
                        shader=clone.node_tree.nodes.get('Principled BSDF')
                        if shader:
                            for link in list(shader.inputs['Base Color'].links):
                                clone.node_tree.links.remove(link)
                            shader.inputs['Base Color'].default_value=(.035,.043,.046,1)
                        copied[material.name]=clone
                    slot.material=copied[material.name]
            if ob.name.split('.')[0] in {'wheel_FL','wheel_FR','wheel_RL','wheel_RR'}:
                ob.rotation_euler.x+=distance/.33
        traffic.append(root.name)
    return traffic


def build_city_sale():
    frame=int(bpy.context.scene.frame_current)
    road_diagnostics = _road_and_walk()
    _pink_facade()
    _near_wall()
    reaction_tower=_tower_exteriors()
    shadow_casters = _palms_and_garden()
    traffic=_traffic(frame)
    bpy.context.scene['city_sale_geometry_status']='CANDIDATE_PENDING_GITHUB_CAMERA_QA'
    bpy.context.scene['city_sale_curb_x']=CURB_X
    bpy.context.scene['city_sale_sidewalk_top_z']=SIDEWALK_Z
    surface_diagnostics = {'road': road_diagnostics, 'complete_native_shadow_casters': shadow_casters,
                           'affected_shots': [19,20,21,22,23,24],
                           'shared_world_changed': True, 'native_holdouts_required': [401,475,500,515,530]}
    bpy.context.scene['city_surface_r13_json'] = json.dumps(surface_diagnostics,sort_keys=True)
    return {
        'seller_stand':SELLER_STAND,
        'seller_cash':(1.72,-.05,1.24),
        'seller_reaction_stand':SELLER_STAND,
        'crash_origin':CRASH_ORIGIN,
        'crash_red_panel_hedge_support':(3.53,4.8,.89),
        'curb_x':CURB_X,
        'sidewalk_top_z':SIDEWALK_Z,
        'traffic_objects':traffic,
        'reaction_tower_diagnostics':reaction_tower,
        'city_surface_r13':surface_diagnostics,
        'reference_evidence_frames':[410,438,475,483,515,534,598],
        'quality_status':'CANDIDATE_PENDING_GITHUB_CAMERA_QA',
    }
