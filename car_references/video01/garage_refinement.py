"""Source-specific, fixed-world garage details for Video1 S11/S12.

Run build_garage_refinement() after common.garage(). This replaces only that
builder's generic walls, ceiling, window and practicals. Vehicle, camera and
character contacts are not changed. Reference images are measurement evidence,
never textures. Metre-scale room depth/height and occluded bases are inferred;
actual GitHub F226/F242 canaries remain mandatory.
"""
import json
import math
from .repair_contacts import (S12_CAMERA_LOCATION,S12_CAMERA_TARGET,
                              S12_LENS_MM,S12_SHIFT_Y)

CAMERAS={
    11:{'location':(-5.1,-6.1,1.52),'target':(.2,-.15,.92),'lens':35.},
    12:{'location':S12_CAMERA_LOCATION,'target':S12_CAMERA_TARGET,
        'lens':S12_LENS_MM,'shift_y':S12_SHIFT_Y},
}
CEILING_UNDERSIDE=2.22
DIFFUSER_Z=2.18
RIGHT_WALL_X=12.5
BACK_WALL_Y=8.2

def _dot(a,b):return sum(x*y for x,y in zip(a,b))
def _unit(v):
    n=math.sqrt(_dot(v,v));return tuple(q/n for q in v)
def _cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def _basis(shot):
    pose=CAMERAS[shot];loc=pose['location'];f=_unit(tuple(t-p for t,p in zip(pose['target'],loc)))
    r=_unit(_cross(f,(0,0,1)));u=_cross(r,f)
    return loc,f,r,u,1920*pose['lens']/36.
def project(point,shot=11):
    loc,f,r,u,k=_basis(shot);d=tuple(v-p for v,p in zip(point,loc));depth=_dot(d,f)
    return (540+k*_dot(d,r)/depth,
            960-k*_dot(d,u)/depth+1920*CAMERAS[shot].get('shift_y',0.))
def _at_plane(pixel,axis,value,shot=11):
    loc,f,r,u,k=_basis(shot);shift=1920*CAMERAS[shot].get('shift_y',0.)
    ray=tuple(a+b*(pixel[0]-540)/k-c*(pixel[1]-960-shift)/k for a,b,c in zip(f,r,u))
    distance=(value-loc[axis])/ray[axis]
    if distance<=0:raise ValueError('Garage reference anchor behind current camera')
    return tuple(p+distance*d for p,d in zip(loc,ray))
def _z(pixel,z=DIFFUSER_Z,shot=11):return _at_plane(pixel,2,z,shot)

# Points are native source coordinates. Fully visible units use their corner
# envelope. R12 clipped units use both long edges and the exposed short edge;
# two end pixels alone cannot determine the projected long silhouette.
# No lamp is moved by frame number or parented to a camera.
FIXTURE_OBSERVATIONS=(
    {'id':'near_clipped','shot':11,'end':((827,284),(918,250)),'length':1.60,'extend':-1,'power':90.},
    {'id':'left_clipped','shot':11,'end':((244,570),(280,552)),'length':1.50,'extend':-1,'power':85.},
    {'id':'middle_pair','shot':11,'corners':((570,666),(590,659),(748,695),(732,703)),'power':110.},
    {'id':'far_right','shot':11,'corners':((940,742),(967,737),(1027,761),(1009,767)),'power':55.},
    {'id':'wheel_view_near','shot':12,'end':((718,130),(768,128)),'length':1.30,'extend':1,'power':80.},
    {'id':'wheel_view_far','shot':12,'corners':((115,468),(141,467),(199,521),(178,522)),'power':75.},
)

# Bounded horizontal rectangle fits at the existing physical ceiling. Values
# were solved numerically from the edge/corner observations, never from a
# reference texture. Reprojection, fit residuals and reflection-ray evidence
# are recorded in V01_R12_GARAGE_FIXTURE_CANDIDATE.json. No optimizer is needed
# on a render worker. Row: centreX/Y, length, diffuser width, yaw, RMS/max px.
# RMS for clipped units is point-to-edge; full units use corner coordinates.
FIXTURE_FITS={
    'near_clipped':(-4.034902245002,-4.924616715039,1.60,.170160232012,.348000261195,3.814811461,10.458265124),
    'left_clipped':(-3.058647127647,-2.386895727245,1.50,.231104716992,.521795866205,3.114872460,8.153710519),
    'middle_pair':(1.451811218629,.302788023571,2.561034653366,.091055183028,.471499989411,2.478494389,3.861057582),
    'far_right':(10.196064557956,4.566671312025,2.60,.219229338425,.374944282897,5.994963000,11.758117281),
    'wheel_view_near':(1.888855996279,-2.795510831443,1.30,.130694543377,-.273754958777,.584553677,1.158464986),
    'wheel_view_far':(8.052373537050,-1.344937698193,2.190618863332,.137782864242,-.183491788569,.409967123,.594544203),
}

def fixture_pose(row):
    x,y,length,width,yaw,rms,maximum=FIXTURE_FITS[row['id']]
    mode=('side_channel' if row['id']=='wheel_view_near' else
          'transverse' if row['id']=='wheel_view_far' else
          'two_retaining_straps' if row['id']=='middle_pair' else 'smooth')
    pose={'id':row['id'],'centre':(x,y,DIFFUSER_Z),'length':length,'width':width,
          'yaw':yaw,'power':row['power'],'observed_shot':row['shot'],
          'fit_method':'R12 bounded real-ceiling rectangle with multiple visible edges',
          'fit_rms_px':rms,'fit_max_residual_px':maximum,
          'far_fixture_dimension_uncertainty':row['id']=='far_right',
          'observed_pixels':row.get('corners',row.get('end')),
          'louvre_mode':mode,'side_channel_width_m':.075 if mode=='side_channel' else 0.}
    pose['housing_bounds_world_m']=fixture_housing_bounds(pose)
    lo,hi=pose['housing_bounds_world_m']
    if (lo[0]<-6.36 or hi[0]>RIGHT_WALL_X-.09 or lo[1]<-6.5
            or hi[1]>BACK_WALL_Y-.09 or hi[2]>CEILING_UNDERSIDE+1e-9):
        raise RuntimeError('Garage practical crosses a physical wall or ceiling: '+row['id'])
    return pose


def fixture_housing_bounds(pose):
    """World AABB including the observed S12 near unit's side reflector."""
    x,y,z=pose['centre'];yaw=pose['yaw'];channel=pose['side_channel_width_m']
    axis=(math.cos(yaw),math.sin(yaw));cross=(-axis[1],axis[0])
    x-=cross[0]*channel/2;y-=cross[1]*channel/2
    length=pose['length']+.055;width=pose['width']+.055+channel
    points=[(x+along*length/2*axis[0]+across*width/2*cross[0],
             y+along*length/2*axis[1]+across*width/2*cross[1],height)
            for along in (-1,1) for across in (-1,1)
            for height in (z-.021,z+.040)]
    return [[min(p[i] for p in points) for i in range(3)],
            [max(p[i] for p in points) for i in range(3)]]


def _fixture(C,pose,metal,diffuser):
    x,y,z=pose['centre'];length,width,yaw=pose['length'],pose['width'],pose['yaw']
    channel=pose['side_channel_width_m'];cross=(-math.sin(yaw),math.cos(yaw))
    # Housing top meets the ceiling instead of penetrating it by11mm.
    C.box('Garage reference '+pose['id']+' steel tray',
          (x-cross[0]*channel/2,y-cross[1]*channel/2,z+.020),
          (length+.055,width+.055+channel,.040),metal,.009,rotation=yaw)
    C.box('Garage reference '+pose['id']+' luminous underside',(x,y,z-.007),(length,width,.014),diffuser,.009,rotation=yaw)
    # S11 near/left/far diffusers are smooth; the middle unit has two slender
    # retaining crossings. S12 near ribs belong to the side reflector; only
    # the distant S12 unit shows repeated bars across its luminous aperture.
    if pose['louvre_mode']!='smooth':
        across=-(width/2+channel/2) if channel else 0.
        rib_width=channel+.014 if channel else width+.014
        positions=(-.16,.16) if pose['louvre_mode']=='two_retaining_straps' else tuple(k/8-.5 for k in range(9))
        thickness=.006 if pose['louvre_mode']=='two_retaining_straps' else .011
        for fraction in positions:
            along=fraction*length
            C.box('Garage reference '+pose['id']+' narrow brace',
                  (x+along*math.cos(yaw)+across*cross[0],
                   y+along*math.sin(yaw)+across*cross[1],z-.013),
                  (thickness,rib_width,.016),metal,.002,rotation=yaw)
    practical=C.area_light('Garage reference practical '+pose['id'],(x,y,z-.03),(x,y,0),pose['power'],length,(1,.87,.60),width)
    practical.rotation_euler.z+=yaw


def _beam(C,name,a,b,width,height,material):
    middle=tuple((p+q)/2 for p,q in zip(a,b));length=math.dist(a,b)
    return C.box(name,middle,(length,width,height),material,.006,rotation=math.atan2(b[1]-a[1],b[0]-a[0]))


def build_garage_refinement():
    """Refine only common.garage's set; returns deterministic QA anchors."""
    import bpy
    from . import common as C
    replaced=[]
    prefixes=('Garage shell','Garage low ceiling','Overhead structure','Ceiling panel seam',
              'Fluorescent ceiling fixture','Garage practical','Small garage rear window',
              'Window mullion','Rear window fill','Garage broad reflected practical')
    for ob in list(bpy.context.scene.objects):
        if ob.name.startswith(prefixes):
            ob.hide_render=True;replaced.append(ob.name)
    floor=bpy.data.objects.get('Garage floor')
    if floor is None:raise RuntimeError('Run common.garage() before garage refinement')
    # Same sourced floor/material and unchanged top z=0; room depth evidence
    # requires a wider right bay, not a new floor surface or shifted vehicle.
    floor.location.x=3.05;floor.scale.x=19.1/13.
    root=C.locator('V01 garage fixed reference refinement',(0,0,0));root['role']='environment_QA_reference'
    before=set(bpy.data.objects)
    wall=C.mat('Garage reference very dark aged walls',(.060,.035,.016),.93)
    door=C.mat('Garage reference dark brown sectional metal',(.045,.027,.016),.78,.12)
    steel=C.mat('Garage reference old steel channels',(.056,.049,.036),.63,.35)
    rust=C.mat('Garage reference worn brown steel',(.20,.075,.025),.84,.22)
    ceiling=C.mat('Garage reference aged cream ceiling',(.50,.46,.30),.92)
    nodes=ceiling.node_tree.nodes;links=ceiling.node_tree.links;p=nodes.get('Principled BSDF')
    noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1.4;noise.inputs['Detail'].default_value=2.0
    coords=nodes.new('ShaderNodeTexCoord');coords.object=root;links.new(coords.outputs['Object'],noise.inputs['Vector'])
    ramp=nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.33,.29,.18,1);ramp.color_ramp.elements[1].color=(.52,.47,.31,1)
    links.new(noise.outputs['Fac'],ramp.inputs[0]);links.new(ramp.outputs[0],p.inputs['Base Color'])
    C.box('Garage reference lower cream ceiling',(3.05,.85,CEILING_UNDERSIDE+.04),(19.1,14.7,.08),ceiling)
    C.box('Garage reference left return wall',(-6.45,.85,1.11),(.18,14.7,2.22),wall)
    C.box('Garage reference back wall',(3.05,BACK_WALL_Y,1.11),(19.1,.18,2.22),wall)

    # Source right-wall window; the R05 rear-wall bright rectangle was on the
    # wrong wall. A real opening, framed glass and an exterior light replace it.
    tl=_at_plane((943,842),0,RIGHT_WALL_X,11);br=_at_plane((1105,934),0,RIGHT_WALL_X,11)
    y0,y1=sorted((tl[1],br[1]));z0,z1=sorted((tl[2],br[2]));cy=(y0+y1)/2;cz=(z0+z1)/2
    C.box('Garage reference right wall before window',(RIGHT_WALL_X,(-6.5+y0)/2,1.11),(.18,y0+6.5,2.22),wall)
    C.box('Garage reference right wall beyond window',(RIGHT_WALL_X,(y1+BACK_WALL_Y)/2,1.11),(.18,BACK_WALL_Y-y1,2.22),wall)
    C.box('Garage reference right wall below window',(RIGHT_WALL_X,cy,z0/2),(.18,y1-y0,z0),wall)
    C.box('Garage reference right wall above window',(RIGHT_WALL_X,cy,(z1+2.22)/2),(.18,y1-y0,2.22-z1),wall)
    glow=C.mat('Garage reference dirty warm window daylight',(.86,.79,.58),.44,emission=1.8)
    C.box('Garage reference framed window glass',(RIGHT_WALL_X+.035,cy,cz),(.012,y1-y0,z1-z0),glow)
    for y in (y0,y1):C.box('Garage reference window outer jamb',(RIGHT_WALL_X-.115,y,cz),(.16,.055,z1-z0+.10),rust,.005)
    for z in (z0,z1):C.box('Garage reference window outer rail',(RIGHT_WALL_X-.115,cy,z),(.16,y1-y0+.10,.055),rust,.005)
    for k in range(1,8):
        y=y0+(y1-y0)*k/8
        C.box('Garage reference thin uneven window mullion',(RIGHT_WALL_X-.125,y,cz),(.06,.025,z1-z0),steel)
    C.box('Garage reference window crossbar',(RIGHT_WALL_X-.135,cy,z0+(z1-z0)*.72),(.065,y1-y0,.027),steel)
    C.area_light('Garage reference window spill',(RIGHT_WALL_X-.22,cy,cz),(3.,cy,.5),65,max(.4,y1-y0),(1,.91,.72),z1-z0)
    # Observed U-shaped cable loops cross the glass. Their support is tied to
    # the window header; these are not arbitrary dark texture strokes.
    cord=C.mat('Garage reference old rubber cable',(.018,.021,.015),.82)
    for k in range(4):
        yy=cy-.17+k*.055;top=z1+.035;bottom=z0-.065-.025*k;radius=.18+.022*k
        pts=[(RIGHT_WALL_X-.21,yy-radius,top),(RIGHT_WALL_X-.24,yy-radius*.92,bottom+.20),
             (RIGHT_WALL_X-.25,yy,bottom),(RIGHT_WALL_X-.24,yy+radius*.92,bottom+.20),
             (RIGHT_WALL_X-.21,yy+radius,top)]
        C.path_curve('Garage reference hanging cable loop',pts,.007,cord)

    # Visible sectional-door bay: panel divisions and tracks, without an
    # invented stored-workshop inventory or hidden mechanisms.
    for bay,(left,right) in enumerate(((-6.25,2.75),(2.82,12.25))):
        for row in range(10):
            z=.115+row*.203
            C.box('Garage reference sectional door horizontal panel',((left+right)/2,BACK_WALL_Y-.12,z),(right-left,.045,.192),door,.006)
        for col in range(1,7):
            x=left+(right-left)*col/7
            C.box('Garage reference narrow door vertical seam',(x,BACK_WALL_Y-.151,1.03),(.025,.025,2.02),steel)
        for x in (left,right):C.box('Garage reference door vertical channel',(x,BACK_WALL_Y-.21,1.08),(.075,.10,2.16),rust,.008)
    # Source dark ceiling channels cross the frame diagonally; fitted world
    # endpoints are static. Different fixture yaw is visible in the aged set.
    beam_specs=[((0,700),(1080,380),2.15),((400,752),(1080,674),2.15)]
    beam_records=[]
    for i,(a,b,z) in enumerate(beam_specs):
        aa,bb=_z(a,z),_z(b,z)
        # Limit the inferred hidden continuation to the actual room boundary.
        aa=list(aa);bb=list(bb)
        for point in (aa,bb):
            point[0]=min(12.35,max(-6.35,point[0]));point[1]=min(8.05,max(-6.35,point[1]))
        _beam(C,'Garage reference ceiling dark channel',aa,bb,.055,.065,steel)
        beam_records.append({'reference_end_pixels':[a,b],'world_endpoints':[aa,bb]})
    for x in (-5.5,-3.5,-1.5,.5,2.5,4.5,6.5,8.5,10.5,12.2):
        C.box('Garage reference fine ceiling panel joint',(x,.85,CEILING_UNDERSIDE-.002),(.012,14.65,.008),steel)
    for y in (-5.8,-3.8,-1.8,.2,2.2,4.2,6.2,8.05):
        C.box('Garage reference fine cross-ceiling joint',(3.05,y,CEILING_UNDERSIDE-.002),(19.0,.012,.008),steel)

    tray=C.mat('Garage reference fluorescent aged gray tray',(.20,.19,.145),.68,.28)
    diffuser=C.mat('Garage reference fluorescent cream diffuser',(1,.86,.58),.48,emission=3.2)
    poses=[fixture_pose(row) for row in FIXTURE_OBSERVATIONS]
    for pose in poses:_fixture(C,pose,tray,diffuser)

    # The dark tilted suspended panel is observed in F222/F225/F228. Whether
    # it is a failed luminaire or another garage device is not resolved; only
    # the visible metal body, straps and silhouette are reconstructed.
    from mathutils import Vector
    top=Vector(_z((495,638),2.16));low=Vector(_z((405,737),1.86))
    axis=top-low;centre=(top+low)/2
    panel=C.box('Garage reference observed suspended dark panel',centre,(.31,.055,axis.length),steel,.025)
    panel.rotation_euler=axis.to_track_quat('Z','Y').to_euler()
    for side in (-1,1):
        hanger=top+Vector((side*.11,0,0));ceiling_anchor=(hanger.x-.13,hanger.y+.28,CEILING_UNDERSIDE-.015)
        C.rod('Garage reference suspended panel steel hanger',hanger,ceiling_anchor,.007,steel,8)
    # A diffuse ceiling-return proxy must lie under the real ceiling. The
    # previous4.5x3m tilted plane reached above Z3.4 through the Z2.22 roof.
    # Keep its centre/power/size, orient horizontally; all glossy rays remain.
    C.area_light('Garage reference soft reflected practical',(-2.2,-2.7,2.05),(-2.2,-2.7,.5),90,4.5,(1,.87,.58),3.)
    anchors={
        'window_centre':C.locator('Garage reference window centre',(RIGHT_WALL_X,cy,cz)),
        'suspended_panel_top':C.locator('Garage reference suspended panel top',top),
        'ceiling_plane':C.locator('Garage reference ceiling level',(0,0,CEILING_UNDERSIDE)),
    }
    for name,anchor in anchors.items():
        anchor['role']='environment_QA_landmark';anchor['object_id']='garage_'+name
        anchor['coordinate_space']='WORLD_METRES'
    for ob in set(bpy.data.objects)-before:
        if ob.parent is None:ob.parent=root
    diagnostics={'status':'R12_CANDIDATE_PENDING_ACTUAL_GITHUB_F226_F242_AND_FULL_SHOTS',
                 'source_frames':[222,225,226,228,237,242,245],
                 'replaced_generic_objects':replaced,'floor_top_z_preserved':0.,
                 'ceiling_underside_m':CEILING_UNDERSIDE,'right_wall_x_m':RIGHT_WALL_X,
                 'back_wall_y_m':BACK_WALL_Y,'source_window_wall':'+X',
                 'window_world_bounds':[[RIGHT_WALL_X,y0,z0],[RIGHT_WALL_X,y1,z1]],
                 'fixture_poses':poses,'beam_world_fit':beam_records,
                 'fixture_fit_schema':'R12_MULTIPLE_EDGES_ON_REAL_CEILING',
                 'fixture_housing_ceiling_crossings':0,
                 'ceiling_bounce_plane_bounds_m':[[-4.45,-4.2,2.05],[.05,-1.2,2.05]],
                 'glossy_visibility_and_glass_material_unchanged':True,
                 'remaining_projection_issue':'Source S11 ceiling moves across219..232; fixed native camera is unchanged. Static fixture fit is centred onF226.',
                 'suspended_dark_panel_identity':'Observed suspended metal body; exact device identity unresolved',
                 'geometry_static':True,'camera_transforms_unchanged':True,
                 'observed':'Window on right side, hanging cable loops, dark sectional panels, ceiling seams/channels, six visible fixture projections across the two views, tilted dark suspended panel.',
                 'inferred':'Room dimensions, occluded wall ends, fixture planarity and lengths where clipped, material radiometry.',
                 'no_reference_pixels_in_materials':True}
    root['garage_refinement_json']=json.dumps(diagnostics,sort_keys=True)
    return {'ground_z':0.,'garage_refinement_root':root,'garage_refinement_diagnostics':diagnostics,
            'repair_kneel':(-1.45,-1.35,0.),
            'garage_reference_locators':anchors,
            'camera_detail_note':'Source floor is softer than R05. Reassess actual camera depth of field after corrected practicals; no camera mutation here.'}
