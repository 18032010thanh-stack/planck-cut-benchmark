"""Fixed world context and coupled S08 road/vehicle trajectory candidate.

Measured from native F150/F156/F166/F176/F181 plus adaptive153/161/171/178/185.
The old world-Y road vanished near x1274; the reference pair vanishes nearx895.
Rotate the road AND vehicle travel/heading by10.03deg, while keeping the camera
position offset in world axes. Rotating all three would leave the error intact.

Facades, palms and white/yellow bridge rail are static 3D objects at real depth.
No reference pixels, background cards or camera-parented scenery are used.
Roofline placements are observed; metre dimensions, shoreline elevation and
occluded building bases remain explicitly inferred pending GitHub motion QA.
"""
import json
import math

ROAD_YAW = math.radians(10.027660223058849)
FPS = 24
FRAME_RANGE = (144,185)
YELLOW_LINE_X = (1.1017288968534653,1.2243702989998282)
YELLOW_LINE_WIDTH = .033
# Drift-aware lateral fit retains the F166 road-local zero. Endpoints before
#150 are held because the crossfade/ghosting obscures the complete road pair.
LATERAL_KEYS = ((144,.4052),(150,.4052),(156,.2310),(166,0.),(176,.0223),(181,.1179),(185,.18))
AIM_Z_KEYS = ((144,.74),(150,.74),(153,.77),(156,.85),(161,.90),(166,.878),
              (171,1.04),(176,1.13),(181,1.20),(185,1.26))
CAMERA_OFFSET = (2.56,-7.97,1.14)
CAMERA_AIM_XY = (-.256,-.261)
LENS_MM = 38.


def _sample(keys,frame):
    """Deterministic shape-preserving cubic interpolation, including shutter samples."""
    if frame<=keys[0][0]:return keys[0][1]
    if frame>=keys[-1][0]:return keys[-1][1]
    h=[b[0]-a[0] for a,b in zip(keys,keys[1:])]
    delta=[(b[1]-a[1])/dt for a,b,dt in zip(keys,keys[1:],h)]
    slopes=[delta[0]]
    for i in range(1,len(keys)-1):
        if delta[i-1]*delta[i]<=0:slopes.append(0.)
        else:
            w1=2*h[i]+h[i-1];w2=h[i]+2*h[i-1]
            slopes.append((w1+w2)/(w1/delta[i-1]+w2/delta[i]))
    slopes.append(delta[-1])
    for i,(a,b) in enumerate(zip(keys,keys[1:])):
        if a[0]<=frame<=b[0]:
            t=(frame-a[0])/h[i]
            return ((2*t**3-3*t*t+1)*a[1]+(t**3-2*t*t+t)*h[i]*slopes[i]
                    +(-2*t**3+3*t*t)*b[1]+(t**3-t*t)*h[i]*slopes[i+1])
    raise ValueError('Uncovered S08 pose frame')


def road_to_world(point):
    x,y,z=point;c,s=math.cos(ROAD_YAW),math.sin(ROAD_YAW)
    return (c*x-s*y,s*x+c*y,z)


def world_to_road(point):
    x,y,z=point;c,s=math.cos(ROAD_YAW),math.sin(ROAD_YAW)
    return (c*x+s*y,-s*x+c*y,z)


def sunset_road_state(frame,camera_drift=True):
    """Same tuple contract as environment._sunset_road_state, including subframes.

    The world-axis camera offset is deliberately NOT rotated with the road.
    Aim-Z drift is a separate candidate supported by stable-width facades
    moving down together after F166; the actual motion canary must judge it.
    """
    u=(frame-144)/41.;travel=19*u
    position=road_to_world((_sample(LATERAL_KEYS,frame),8-travel,0.))
    yaw=ROAD_YAW+.045*math.sin(u*math.tau+.4)
    steer=.035*math.sin(u*math.tau+.7)
    location=tuple(p+c for p,c in zip(position,CAMERA_OFFSET))
    aim_z=_sample(AIM_Z_KEYS,frame) if camera_drift else .878
    target=(position[0]+CAMERA_AIM_XY[0],position[1]+CAMERA_AIM_XY[1],position[2]+aim_z)
    roll=-.060+.008*math.sin(u*math.tau+.5)
    return position,yaw,travel/.3208,steer,location,target,roll


def _dot(a,b):return sum(x*y for x,y in zip(a,b))
def _unit(p):
    length=math.sqrt(_dot(p,p));return tuple(v/length for v in p)
def _cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def camera_basis(frame=166,camera_drift=True):
    *_,loc,target,roll=sunset_road_state(frame,camera_drift)
    forward=_unit(tuple(b-a for a,b in zip(loc,target)))
    right=_unit(_cross(forward,(0,0,1)));up=_cross(right,forward)
    right,up=(tuple(r*math.cos(roll)+u*math.sin(roll) for r,u in zip(right,up)),
              tuple(u*math.cos(roll)-r*math.sin(roll) for r,u in zip(right,up)))
    return loc,forward,right,up


def project_world(point,frame=166,camera_drift=True):
    loc,f,r,u=camera_basis(frame,camera_drift);direction=tuple(v-c for v,c in zip(point,loc));depth=_dot(direction,f)
    focal=1920*LENS_MM/36.
    return (540+focal*_dot(direction,r)/depth,960-focal*_dot(direction,u)/depth)


def _pixel_at_height(pixel,height):
    loc,f,r,u=camera_basis(166);focal=1920*LENS_MM/36.
    ray=tuple(a+b*(pixel[0]-540)/focal-c*(pixel[1]-960)/focal for a,b,c in zip(f,r,u))
    scale=(height-loc[2])/ray[2]
    if scale<=0:raise ValueError('S08 roof landmark behind the fitted camera')
    return world_to_road(tuple(c+scale*d for c,d in zip(loc,ray)))


def _front(left_pixel,right_pixel,height,base,depth):
    left=_pixel_at_height(left_pixel,base+height);right=_pixel_at_height(right_pixel,base+height)
    tangent=_unit((right[0]-left[0],right[1]-left[1],0.));inward=(-tangent[1],tangent[0],0.)
    camera=world_to_road(camera_basis()[0]);middle=tuple((a+b)/2 for a,b in zip(left,right))
    if _dot(inward,tuple(a-b for a,b in zip(middle,camera)))<0:inward=tuple(-v for v in inward)
    return {'left':left,'right':right,'tangent':tangent,'inward':inward,'width':math.dist(left[:2],right[:2]),
            'height':height,'base':base,'depth':depth,'fitted_front_edge_pixels':[left_pixel,right_pixel]}


def _point(front,across,z,inset=0):
    return (front['left'][0]+front['tangent'][0]*across+front['inward'][0]*inset,
            front['left'][1]+front['tangent'][1]*across+front['inward'][1]*inset,z)


def _batch_boxes(name,boxes,material):
    import bpy
    vertices=[];faces=[]
    for center,size,yaw in boxes:
        cx,cy,cz=center;sx,sy,sz=[v/2 for v in size];c,s=math.cos(yaw),math.sin(yaw);start=len(vertices)
        for x,y,z in [(-sx,-sy,-sz),(sx,-sy,-sz),(sx,sy,-sz),(-sx,sy,-sz),(-sx,-sy,sz),(sx,-sy,sz),(sx,sy,sz),(-sx,sy,sz)]:
            vertices.append((cx+c*x-s*y,cy+s*x+c*y,cz+z))
        faces.extend(tuple(start+i for i in f) for f in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    mesh=bpy.data.meshes.new(name+' mesh');mesh.from_pydata(vertices,[],faces);mesh.materials.append(material);mesh.update()
    ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob);return ob


def _mass(C,name,front,material):
    center=_point(front,front['width']/2,front['base']+front['height']/2,front['depth']/2)
    yaw=math.atan2(-front['inward'][0],front['inward'][1])
    ob=C.box(name,center,(front['width'],front['depth'],front['height']),material,.06,rotation=yaw)
    ob['reference_role']='S08 fixed exterior mass, observed roof silhouette';return ob


def _front_grid(name,front,glass,trim,columns,rows,window_ratio=(.48,.57),bands=False):
    w,h=front['width'],front['height'];base=front['base'];yaw=math.atan2(front['tangent'][1],front['tangent'][0]);boxes=[]
    for row in range(rows):
        z=base+.7+(row+.5)*(h-1.4)/rows
        for col in range(columns):
            boxes.append((_point(front,(col+.5)*w/columns,z,-.08),(w/columns*window_ratio[0],.11,(h-1.4)/rows*window_ratio[1]),yaw))
    _batch_boxes(name+' recessed window rhythm',boxes,glass)
    if bands:
        boxes=[(_point(front,w/2,base+i*h/rows,-.15),(w+.14,.22,.13),yaw) for i in range(1,rows+1)]
        _batch_boxes(name+' horizontal floor ledges',boxes,trim)


# Native F166 visible roof silhouettes. Some roofs expose a side face, so the
# modeled front edge is inset from this envelope before its real depth is
# added. Treating the whole image envelope as the front edge made the side
# walls occupy sky absent from the reference. Heights, front/side division and
# occluded bases are metre-scale inferences, not recovered author geometry.
FACADE_ROOF_ENVELOPES = {
    'left_gray_horizontal':((-35,809),(122,809)),
    'left_cream_front_a':((145,813),(230,809)),
    'left_white_vertical_core':((234,766),(299,774)),
    'left_cream_front_b':((268,811),(353,825)),
    'right_red_crown_office':((581,771),(639,768)),
    'right_tan_narrow_tower':((623,729),(671,720)),
    'right_brown_striped_tower':((684,744),(735,741)),
    'right_salmon_stepped_tower':((766,716),(846,707)),
    'right_low_boathouse':((897,837),(1160,813)),
}
FACADE_SPECS = (
    ('left_gray_horizontal',(-35,809),(122,809),18.,-2.5,16.,'gray',8,8),
    ('left_cream_front_a',(145,813),(200,808),21.,-2.5,8.5,'cream',5,8),
    ('left_white_vertical_core',(257,768),(299,774),36.,-2.5,5.4,'white_core',4,13),
    ('left_cream_front_b',(298,816),(353,825),22.,-2.5,5.8,'cream',6,9),
    ('right_red_crown_office',(581,771),(639,768),32.,-2.5,4.,'crown',6,13),
    ('right_tan_narrow_tower',(623,729),(651,724),49.,-2.5,7.,'tan',4,17),
    ('right_brown_striped_tower',(684,744),(735,741),43.,-2.5,17.,'office_asset',5,16),
    ('right_salmon_stepped_tower',(766,716),(825,709),56.,-2.5,14.5,'salmon',7,19),
    ('right_low_boathouse',(897,837),(1160,813),5.0,-1.5,9.,'boathouse',8,2),
)


def build_sunset_context():
    """Build S08-only fixed world context; root wires the matching pose helper."""
    import bpy
    from . import common as C
    root=C.locator('V01 S08 fixed boulevard context',(0,0,0));root['object_id']='sunset_boulevard_context'
    before=set(bpy.data.objects)
    asphalt=C.photo_material('concrete_floor_02','S08 worn warm roadway',3.8,True)
    ramp=next(n for n in asphalt.node_tree.nodes if n.type=='VALTORGB')
    ramp.color_ramp.elements[0].color=(.040,.018,.007,1);ramp.color_ramp.elements[1].color=(.235,.105,.043,1)
    C.box('S08 static asphalt bridge deck',(1.05,145,-.10),(8.0,510,.20),asphalt)
    sidewalk=C.photo_material('concrete_floor_02','S08 pale bridge walkway',2.8)
    C.box('S08 left bridge walkway',(-4.70,145,.015),(3.6,510,.23),sidewalk)
    yellow=C.mat('S08 faded ochre road marking',(.60,.31,.018),.9)
    for x in YELLOW_LINE_X:C.box('S08 observed double-yellow line',(x,145,.005),(YELLOW_LINE_WIDTH,500,.006),yellow)
    railwhite=C.mat('S08 sunlit off-white bridge concrete',(.64,.64,.55),.9)
    railgold=C.mat('S08 ochre-yellow bridge rail',(.60,.30,.035),.82)
    C.box('S08 yellow curb face',(-2.91,145,.065),(.16,510,.13),railgold,.012)
    C.box('S08 pale curb top',(-2.91,145,.135),(.19,510,.025),railwhite,.008)
    # Native F166 left edge: top cap around974px, middle band1007px,
    # base1050px. Backprojection at road-local x=-6.5 gives z~.77/.48/.12.
    C.box('S08 white continuous rail base',(-6.5,145,.265),(.26,510,.29),railwhite,.018)
    C.box('S08 yellow upper rail',(-6.5,145,.78),(.33,510,.17),railgold,.025)
    C.box('S08 yellow intermediate rail',(-6.5,145,.485),(.22,510,.065),railgold,.012)
    posts=[((-6.5,y,.50),(.19,.20,.75),0.) for y in range(-110,401,3)]
    _batch_boxes('S08 fixed white rail posts',posts,railwhite)

    water=C.mat('S08 restrained blue-green water',(.040,.105,.115),.19,.08)
    p=water.node_tree.nodes.get('Principled BSDF');noise=water.node_tree.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=2.2;noise.inputs['Detail'].default_value=2
    bump=water.node_tree.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.10;bump.inputs['Distance'].default_value=.06
    water.node_tree.links.new(noise.outputs['Fac'],bump.inputs['Height']);water.node_tree.links.new(bump.outputs['Normal'],p.inputs['Normal'])
    C.box('S08 water below left bridge',(-160,200,-3.15),(305,900,.05),water)
    shore=C.mat('S08 far promenade pale paving',(.46,.42,.30),.91)
    C.box('S08 far-bank promenade',(-137,430,-2.63),(190,360,.25),shore)

    wallmats={
        'gray':C.mat('S08 pale gray horizontal block',(.40,.42,.39),.82),
        'cream':C.mat('S08 warm cream residential facades',(.63,.56,.42),.88),
        'white_core':C.mat('S08 pale vertical tower',(.72,.68,.55),.86),
        'crown':C.mat('S08 beige red-crown office',(.55,.52,.39),.85),
        'tan':C.mat('S08 tan narrow tower',(.53,.43,.30),.84),
        'salmon':C.mat('S08 stepped salmon masonry',(.61,.29,.18),.88),
        'boathouse':C.mat('S08 ochre low waterfront facade',(.54,.35,.18),.9),
    }
    glass=C.mat('S08 muted dark window recesses',(.055,.065,.057),.29,.12)
    trim=C.mat('S08 pale horizontal facade bands',(.65,.59,.46),.83)
    rust=C.mat('S08 red terracotta crowns',(.38,.095,.042),.85)
    records=[]
    for name,left,right,height,base,depth,style,columns,rows in FACADE_SPECS:
        front=_front(left,right,height,base,depth)
        if style=='office_asset':
            centre=_point(front,front['width']/2,base,depth/2)
            yaw=math.atan2(-front['inward'][0],front['inward'][1])
            asset,objects=C.import_asset('office-tower',centre,height=height,yaw=yaw,name='S08 source-matched striped office tower')
            native=asset['native_dimensions'];asset.scale=(front['width']/native[0],depth/native[1],height/native[2])
            asset['source_geometry_adaptation']='Nonuniform mass proportions fitted to observed narrow banded facade; native windows retained'
            front['asset']='Tevy office-tower, CC0, locked existing asset'
        else:
            _mass(C,'S08 '+name,front,wallmats[style])
            if style=='white_core':
                _front_grid('S08 '+name,front,glass,trim,columns,rows,(.28,.58))
                stripes=[];yaw=math.atan2(front['tangent'][1],front['tangent'][0])
                for k in range(4):stripes.append((_point(front,front['width']*(.12+k*.18),base+height*.65,-.14),(front['width']*.063,.15,height*.65),yaw))
                _batch_boxes('S08 tall dark vertical core strips',stripes,glass)
            elif style=='boathouse':
                # Long upper window ribbon and distinct lower square openings;
                # no interior is built behind this distant exterior.
                _front_grid('S08 '+name,front,glass,trim,columns,2,(.68,.49),True)
                yaw=math.atan2(front['tangent'][1],front['tangent'][0])
                _batch_boxes('S08 boathouse lower gate frames',[
                    (_point(front,front['width']*q,base+1.1,-.13),(front['width']*.17,.14,1.9),yaw) for q in (.17,.49,.81)],trim)
            else:_front_grid('S08 '+name,front,glass,trim,columns,rows,(.45,.55),style in ('gray','tan','salmon'))
            if style in ('cream','crown'):
                cap=C.box('S08 '+name+' terracotta parapet',_point(front,front['width']/2,base+height-.10,depth/2),(front['width']+.25,depth+.25,.45),rust,.03,rotation=math.atan2(-front['inward'][0],front['inward'][1]))
            if style=='crown':
                C.box('S08 visible red office crown',_point(front,front['width']*.55,base+height+1.5,depth*.45),(front['width']*.74,depth*.60,3.0),rust,.05,rotation=math.atan2(-front['inward'][0],front['inward'][1]))
            if style=='salmon':
                upper=dict(front);upper['left']=_point(front,front['width']*.13,base+height,depth*.10);upper['right']=_point(front,front['width']*.87,base+height,depth*.10);upper['width']=front['width']*.74;upper['base']=base+height;upper['height']=9.5;upper['depth']=depth*.76
                _mass(C,'S08 salmon stepped upper block',upper,wallmats[style]);_front_grid('S08 salmon upper',upper,glass,trim,5,3,(.47,.53),True)
                front['upper_height_m']=9.5
            if style=='gray':
                for k in range(4):
                    start=_point(front,front['width']*(.14+.11*k),base+height,depth*.18)
                    C.rod('S08 left roof projecting construction rods',start,(start[0],start[1],start[2]+5.5),.045,rust)
                C.rod('S08 left roof horizontal construction beam',_point(front,front['width']*.04,base+height+2.6,depth*.18),_point(front,front['width']*.76,base+height+2.6,depth*.18),.045,rust)
        records.append({'id':name,**front,'reference_roof_envelope_pixels':FACADE_ROOF_ENVELOPES[name],
                        'status':'SOURCE_SILHOUETTE_CANDIDATE_DEPTH_AND_BASE_INFERRED'})

    # Source feathery palms occupy the distant banks/right low block; no giant
    # 12m palm is placed 25m behind the camera as in R05's generic avenue.
    palm_records=[]
    palm_pixels=[((750,795),11.,-2.5,'PRY'),((822,797),11.,-2.5,'PCO'),((882,786),12.,-1.5,'PCO'),
                 ((973,755),13.,-1.5,'PRY'),((1066,769),12.,-1.5,'PCO'),((915,815),9.,-1.5,'PCO')]
    for i,(pixel,height,base,variety) in enumerate(palm_pixels):
        tip=_pixel_at_height(pixel,base+height);location=(tip[0],tip[1],base)
        C.palm(location,height,yaw=.37*i,variety=variety)
        palm_records.append({'role':'right-bank fronds','position_road_local':location,'height_m':height,'variety':variety,'reference_top_pixel':pixel})
    # Shorter far-bank trees provide the observed dense low layer below the
    # cream facades. Bounded explicit positions follow that visible frontage.
    for i,(x,y,h) in enumerate([(-100,250,8),(-116,270,9),(-135,295,10),(-151,320,9),(-90,330,8),(-70,345,8),(-53,370,9),(-30,400,10)]):
        C.palm((x,y,-2.5),h,.41*i,'PRY' if i%2 else 'PCO')
        palm_records.append({'role':'far left-bank row','position_road_local':(x,y,-2.5),'height_m':h})

    new=list(set(bpy.data.objects)-before)
    for obj in new:
        if obj.parent not in new:
            obj.parent=root;obj.matrix_parent_inverse.identity()
    root.rotation_euler.z=ROAD_YAW
    root['source_reference_frames']=json.dumps([150,153,156,161,166,171,176,178,181,185])
    root['camera_parented']=False;root['geometry_frame_independent']=True
    diagnostics={'road_yaw_rad':ROAD_YAW,'road_heading_degrees':math.degrees(ROAD_YAW),
                 'yellow_line_x':list(YELLOW_LINE_X),'yellow_line_width_m':YELLOW_LINE_WIDTH,
                 'camera_offset_world_axes':list(CAMERA_OFFSET),'camera_offset_rotated':False,
                 'camera_aim_z_candidate_keys':list(AIM_Z_KEYS),'lateral_car_keys':list(LATERAL_KEYS),
                 'facades':records,'palms':palm_records,
                 'rail_reference_native_F166':{'x0_top_y':974,'x0_mid_y':1007,'x0_base_y':1050},
                 'rail_road_local_x':-6.5,'yellow_curb_road_local_x':-2.91,
                 'shoreline_elevation_inferred_m':-2.5,
                 'source_pixels_used_as_materials':False,'static_world_depth':True,
                 'status':'CANDIDATE_PENDING_GITHUB_F150_F166_F181_AND_MOTION_QA'}
    root['s08_context_diagnostics_json']=json.dumps(diagnostics,sort_keys=True)
    return {'ground_z':0.,'lane_center_x':0.,'double_yellow_x':list(YELLOW_LINE_X),
            's08_context_root':root,'s08_context_diagnostics':diagnostics}
