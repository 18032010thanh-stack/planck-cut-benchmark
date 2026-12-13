"""S13 visible industrial facade beside, and clear of, the bridge deck.

Actual R12D253/256/258 has a low black retaining rectangle where the source
shows a taller, angled, layered building facade. Two stable roof points
constrain the main facade direction. Height/depth are physical inferences:
12m and8m keep the building outside the8.8m road corridor; a separate17m
rear service block accounts for the raised rectangular silhouette.

Only exterior shells/windows/parapets visible in this shot are constructed.
No reference texture, background card, camera animation or vehicle mutation.
The fixed-world inference remains a candidate until native+motion review.
"""
from __future__ import annotations
import math
import hashlib
import json
from pathlib import Path

REVISION='V01_S13_R12I_VISIBLE_FACADE_WORLD_R01'
CAMERA=(10.2,1.,.22)
TARGET=(.2,0.,.83)
LENS=35.
MAIN_HEIGHT=12.
MAIN_LENGTH=36.
MAIN_DEPTH=8.
MAIN_ROOF_POINTS_720=((0.,348.),(232.,434.))
REAR_HEIGHT=17.
REAR_ROOF_CENTER_720=(281.,432.)
REAR_WIDTH=5.5
REAR_DEPTH=8.

def _add(a,b):return tuple(x+y for x,y in zip(a,b))
def _sub(a,b):return tuple(x-y for x,y in zip(a,b))
def _mul(a,s):return tuple(x*s for x in a)
def _dot(a,b):return sum(x*y for x,y in zip(a,b))
def _cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def _unit(a):return _mul(a,1./math.sqrt(_dot(a,a)))
def basis():
    f=_unit(_sub(TARGET,CAMERA));r=_unit(_cross(f,(0.,0.,1.)));u=_cross(r,f)
    return f,r,u
def roof_point(pixel,height):
    f,r,u=basis();k=1280.*LENS/36.
    ray=_add(f,_add(_mul(r,(pixel[0]-360.)/k),_mul(u,(640.-pixel[1])/k)))
    return _add(CAMERA,_mul(ray,(height-CAMERA[2])/ray[2]))
def project_720(point):
    f,r,u=basis();p=_sub(point,CAMERA);z=_dot(p,f);k=1280.*LENS/36.
    if z<=0:raise ValueError('Facade point behind the fixed S13 camera')
    return (360.+k*_dot(p,r)/z,640.-k*_dot(p,u)/z)
def layout():
    first=roof_point(MAIN_ROOF_POINTS_720[0],MAIN_HEIGHT)
    corner=roof_point(MAIN_ROOF_POINTS_720[1],MAIN_HEIGHT)
    along=_unit((first[0]-corner[0],first[1]-corner[1],0.))
    normal=(-along[1],along[0],0.)
    front=(corner[0],corner[1],0.)
    f,r,_=basis();rear_front=roof_point(REAR_ROOF_CENTER_720,REAR_HEIGHT)
    rear_front=(rear_front[0],rear_front[1],0.)
    rear_along=(r[0],r[1],0.);rear_back=_unit((f[0],f[1],0.))
    def footprint(origin,a,b,width,depth):
        return [_add(origin,_add(_mul(a,x),_mul(b,y))) for x,y in
                ((0.,0.),(width,0.),(width,depth),(0.,depth))]
    main_poly=footprint(front,along,_mul(normal,-1.),MAIN_LENGTH,MAIN_DEPTH)
    rear_origin=_add(rear_front,_mul(rear_along,-REAR_WIDTH/2.))
    rear_poly=footprint(rear_origin,rear_along,rear_back,REAR_WIDTH,REAR_DEPTH)
    closest_y=max(p[1] for p in main_poly+rear_poly)
    if closest_y> -4.9:raise RuntimeError('S13 facade must remain outside the8.8m road with0.5m clearance')
    return {'main_front_corner':front,'main_along':along,'main_normal':normal,
            'main_footprint':main_poly,'rear_front_center':rear_front,
            'rear_along':rear_along,'rear_back':rear_back,'rear_footprint':rear_poly,
            'minimum_roadside_clearance_m':-4.4-closest_y,
            'roof_constraints_720':{'main':[project_720(first),project_720(corner)],
                                    'rear_center':project_720(roof_point(REAR_ROOF_CENTER_720,REAR_HEIGHT))}}

def refine_bridge_context(frame):
    if not 249<=int(frame)<=261:raise ValueError('S13 facade scope is249--261 only')
    import bpy
    from . import common as C
    scene=bpy.context.scene;cam=scene.camera
    if max(abs(a-b) for a,b in zip(cam.location,CAMERA))>1e-5 or abs(cam.data.lens-LENS)>1e-5:
        raise RuntimeError('S13 facade reconstruction requires the reviewed fixed camera')
    p=layout();before=set(scene.objects)
    replaced=[]
    for ob in scene.objects:
        if ob.name.startswith(('Bridge left distant retaining wall','Bridge distant rail post',
                               'Bridge distant railing top','S13 bridge-side shallow')):
            ob.hide_render=True;replaced.append(ob.name)
    wall=C.mat('S13 aged industrial facade stone',(.065,.075,.076),.94)
    band=C.mat('S13 weathered industrial facade ledges',(.10,.112,.113),.91)
    frame_mat=C.mat('S13 industrial concrete window frames',(.065,.073,.072),.91)
    window=C.mat('S13 unlit industrial windows',(.008,.018,.024),.58,.18)
    steel=C.mat('S13 building roof railing dark steel',(.025,.033,.034),.80,.25)
    def main_point(x,y,z):return _add(p['main_front_corner'],_add(_mul(p['main_along'],x),_add(_mul(p['main_normal'],y),(0.,0.,z))))
    yaw=math.atan2(p['main_along'][1],p['main_along'][0])
    C.box('S13 industrial long facade exterior shell',main_point(MAIN_LENGTH/2.,-MAIN_DEPTH/2.,MAIN_HEIGHT/2.),
          (MAIN_LENGTH,MAIN_DEPTH,MAIN_HEIGHT),wall,.025,rotation=yaw)
    # Window recesses and shallow ledges add real depth; no unseen rooms.
    for z in (2.2,4.9,7.6,10.3):
        C.box('S13 industrial continuous floor ledge',main_point(MAIN_LENGTH/2.,.10,z-1.05),
              (MAIN_LENGTH+.05,.24,.18),band,.012,rotation=yaw)
        for i in range(8):
            x=1.25+1.80*i
            # Separate jambs leave an actual shallow opening ahead of the
            # unlit glazing. Only the visible part of this facade gets detail.
            for sign in (-1,1):
                C.box('S13 industrial window side jamb',main_point(x+sign*.815,.07,z),(.12,.14,1.45),frame_mat,.008,rotation=yaw)
                C.box('S13 industrial window sill lintel',main_point(x,.07,z+sign*.6625),(1.51,.14,.125),frame_mat,.008,rotation=yaw)
            C.box('S13 industrial unlit recessed window',main_point(x,.028,z),(1.51,.018,1.20),window,.004,rotation=yaw)
            C.box('S13 industrial narrow window mullion',main_point(x,.08,z),(.055,.10,1.20),frame_mat,rotation=yaw)
    C.box('S13 industrial roof parapet',main_point(MAIN_LENGTH/2.,-.05,MAIN_HEIGHT-.10),
          (MAIN_LENGTH,.30,.30),band,.015,rotation=yaw)
    for x in [i*1.8 for i in range(21)]:
        C.rod('S13 facade rooftop rail post',main_point(x,0.,MAIN_HEIGHT),main_point(x,0.,MAIN_HEIGHT+.46),.022,steel,8)
    C.rod('S13 facade rooftop continuous rail',main_point(0.,0.,MAIN_HEIGHT+.46),main_point(MAIN_LENGTH,0.,MAIN_HEIGHT+.46),.024,steel,8)
    rear=p['rear_front_center'];back=p['rear_back'];side=p['rear_along'];rear_yaw=math.atan2(side[1],side[0])
    def rp(x,y,z):return _add(rear,_add(_mul(side,x),_add(_mul(back,y),(0.,0.,z))))
    C.box('S13 rear service block visible exterior',rp(0.,REAR_DEPTH/2.,REAR_HEIGHT/2.),
          (REAR_WIDTH,REAR_DEPTH,REAR_HEIGHT),wall,.02,rotation=rear_yaw)
    C.box('S13 rear service block parapet',rp(0.,.05,REAR_HEIGHT-.12),
          (REAR_WIDTH+.10,.28,.24),band,.012,rotation=rear_yaw)
    for z in (3.1,6.1,9.1,12.1,15.1):
        for x in (-1.2,1.2):
            C.box('S13 rear service block dark window',rp(x,-.035,z),(1.25,.05,1.50),window,.008,rotation=rear_yaw)
    created=[ob for ob in scene.objects if ob not in before]
    for ob in created:
        ob['authorship']='Native authored exterior reconstruction; no source pixels'
        ob['shot_scope']='V01_S13_249_261'
        ob['quality_status']='CANDIDATE_NATIVE_AND_MOTION_REVIEW_PENDING'
    proof={'schema':REVISION,'frame':int(frame),'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           'actual_native_failure_run':49171029282,'reference_frames':[253,256,258],
           'layout':p,'inferred_dimensions_m':{'main':[MAIN_LENGTH,MAIN_DEPTH,MAIN_HEIGHT],
                                            'rear':[REAR_WIDTH,REAR_DEPTH,REAR_HEIGHT]},
           'replaced_objects':replaced,'created_objects':len(created),'no_unseen_interior':True,
           'road_camera_vehicle_and_effects_not_mutated':True,'reference_image_as_texture':False,
           'visual_pass':False,'motion_pass':False,
           'limits':['Roof contours are sparse image constraints; source architecture/world units are not recovered.',
                     'Two exterior volumes are a plausible interpretation of the source layered silhouette.',
                     'Native253/258 and all13frames must judge silhouette, shading, occlusion and actual motion.']}
    scene['bridge_context_refinement_json']=json.dumps(proof,sort_keys=True)
    return proof
