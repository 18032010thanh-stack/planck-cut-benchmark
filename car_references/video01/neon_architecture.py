"""S14 native Art Deco street reconstruction from measured visible structures.

The existing generic boxes presented blank end walls to the actual camera.
This replacement models both street-facing and returning facades, continuous
storefront depth, the stepped curtain-wall tower and physical light fixtures.
All geometry is fixed in world coordinates. Dimensions are reconstruction
hypotheses; no reference image is used as a texture or a background plate.
"""
import hashlib
import math
from pathlib import Path
import random

import bpy


REVISION = 'S14_NATIVE_LIGHT_SCALE_AND_SURFACE_V2'
REFERENCE_QA = {
    'basis': 'Actual R06 F270, run49139974291 attempt1, source97bc8f4cb307b4e305076a850ddb0c1ee5f7125d',
    'source_isolated_tower_light_size_px_1080': [10, 14],
    'R06_unoccluded_light_panes_px_1080': {'width':[21,26],'height':[32,34]},
    'near_road_median_rgb': {'source':[166,70,40],'R06':[112,73,45]},
    'left_road_pool_median_rgb': {'source':[207,130,68],'R06':[107,72,32]},
    'right_road_median_rgb': {'source':[64,46,45],'R06':[59,62,62]},
    'root_causes': ['Whole large office panes emitted instead of smaller light areas',
                    '512px road derivative and unfiltered bump retained excessive fine grain',
                    'Warm red street spill was deficient while green/blue road levels were closer'],
}


def _window_field(common,name,origin,u_axis,columns,rows,width,height,materials,seed):
    """One native mesh for recessed glass panels on an opaque building shell."""
    rng=random.Random(seed);verts=[];faces=[];indices=[]
    ox,oy,oz=origin;ux,uy=u_axis
    for r in range(rows):
        for c in range(columns):
            x0=(c+.16)/columns*width-width/2
            x1=(c+.84)/columns*width-width/2
            z0=oz+(r+.18)/rows*height;z1=oz+(r+.86)/rows*height
            n=len(verts)
            verts.extend([(ox+ux*x0,oy+uy*x0,z0),(ox+ux*x1,oy+uy*x1,z0),
                          (ox+ux*x1,oy+uy*x1,z1),(ox+ux*x0,oy+uy*x0,z1)])
            faces.append((n,n+1,n+2,n+3))
            q=rng.random();indices.append(2 if q<.13 else 1 if q<.29 else 0)
    mesh=bpy.data.meshes.new(name+' native panes');mesh.from_pydata(verts,[],faces);mesh.update()
    for m in materials:mesh.materials.append(m)
    for poly,idx in zip(mesh.polygons,indices):poly.material_index=idx
    ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob)
    return ob


def _tower_window_field(name,origin,u_axis,width,height,materials,seed,reverse=False):
    """Fine dark curtain wall with smaller real luminous areas within panes.

    The full tower shell/position stays unchanged. A source-sized lamp patch
    can become a small defocused highlight without making the whole window
    an oversized white rectangle or blurring the foreground vehicle.
    """
    rng=random.Random(seed);vertices=[];faces=[];indices=[];lit_sizes=[]
    columns=max(5,round(width/.90));rows=max(5,round(height/1.35))
    pitch_x,pitch_z=width/columns,height/rows
    ox,oy,oz=origin;ux,uy=u_axis
    normal=(-uy,ux) if reverse else (uy,-ux)
    def quad(center_x,center_z,w,h,material,offset=0.):
        start=len(vertices)
        for x,z in [(center_x-w/2,center_z-h/2),(center_x+w/2,center_z-h/2),
                    (center_x+w/2,center_z+h/2),(center_x-w/2,center_z+h/2)]:
            vertices.append((ox+ux*x+normal[0]*offset,oy+uy*x+normal[1]*offset,oz+z))
        face=tuple(range(start,start+4));faces.append(tuple(reversed(face)) if reverse else face)
        indices.append(material)
    for row in range(rows):
        for column in range(columns):
            cx=(column+.5)*pitch_x-width/2;cz=(row+.5)*pitch_z
            q=rng.random()
            quad(cx,cz,pitch_x*.87,pitch_z*.86,1 if q<.18 else 0)
            corner_light=column in (0,columns-1) and (row+seed)%4==1
            if corner_light or q<.045:
                lamp_w=.34+.10*rng.random();lamp_h=.36+.10*rng.random()
                quad(cx,cz,min(lamp_w,pitch_x*.65),min(lamp_h,pitch_z*.65),2,.003)
                lit_sizes.append((lamp_w,lamp_h))
    mesh=bpy.data.meshes.new(name+' fine panes and smaller light areas')
    mesh.from_pydata(vertices,[],faces);mesh.update()
    for material in materials:mesh.materials.append(material)
    for face,index in zip(mesh.polygons,indices):face.material_index=index
    obj=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(obj)
    return {'object_id':obj.name,'columns':columns,'rows':rows,'pane_count':columns*rows,
            'cell_pitch_m':[pitch_x,pitch_z],'lit_patch_count':len(lit_sizes),
            'lit_patch_width_m':[min(v[0] for v in lit_sizes),max(v[0] for v in lit_sizes)],
            'lit_patch_height_m':[min(v[1] for v in lit_sizes),max(v[1] for v in lit_sizes)],
            'facade_origin':list(origin),'facade_axis':list(u_axis),'outward_normals':True}


def _warm_ground_spill(common,receivers):
    """Native local spill linked to the road/sidewalk, retaining car lighting."""
    collection=bpy.data.collections.new('S14 warm street-spill receivers')
    for obj in receivers:collection.objects.link(obj)
    # CollectionObject defaults to INCLUDE in pinned4.3.2. The collection is
    # referenced by this emitter; it need not change the scene's hierarchy.
    light=common.area_light('S14 broad warm ground spill',(-2.5,-4.3,3.2),(0,-3.3,-.01),
                            320.,4.5,(1.,.04,.012),3.5)
    light.light_linking.receiver_collection=collection
    light.visible_camera=False
    return {'object_id':light.name,'receiver_collection':collection.name,
            'receivers':[obj.name for obj in receivers],'receiver_mode':'INCLUDE',
            'world_location':list(light.location),'target_world':[0.,-3.3,-.01],
            'energy_watts':light.data.energy,'color_linear':list(light.data.color),
            'size_m':[light.data.size,light.data.size_y],'existing_car_lights_changed':False,
            'method':'Native area-light reconstruction; linked receivers preserve direct vehicle lighting',
            'status':'CANDIDATE_PENDING_ACTUAL_ROAD_COLOR_AND_SHADOW_QA'}


def _polyline(common,name,points,radius,material):
    for index,(a,b) in enumerate(zip(points,points[1:])):
        common.rod(name+' segment '+str(index),a,b,radius,material,8)


def _front_arch(common,name,x,y,base,width,height,material):
    shoulder=base+height-width*.43
    _polyline(common,name,[(x-width/2,y,base),(x-width/2,y,shoulder),
        (x-width*.36,y,shoulder+width*.23),(x,y,base+height),
        (x+width*.36,y,shoulder+width*.23),(x+width/2,y,shoulder),
        (x+width/2,y,base)],.055,material)


def _shop(common,index,front,depth,road_x,width,height,color,trim,arch=False):
    """Closed solid shell plus returns; windows and trim wrap real corners."""
    center=(road_x-width/2,front+depth/2,height/2)
    plaster=common.mat('S14 shop plaster '+str(index),color,.76)
    shadow=common.mat('S14 deep shop glazing '+str(index),(.009,.014,.020),.25,.28)
    dim=common.mat('S14 dim warm glazing '+str(index),(.12,.095,.055),.55,emission=.28)
    warm=common.mat('S14 occasional lit glazing '+str(index),(.62,.46,.25),.55,emission=.8)
    metal=common.mat('S14 narrow shop frames',(.065,.070,.070),.46,.35)
    light=common.mat('S14 real luminous trim '+str(index),trim,.55,emission=5.5)
    edge=common.mat('S14 pale projecting stucco band '+str(index),tuple(min(.75,c*1.22+.06) for c in color),.82)
    common.box('S14 closed shop shell '+str(index),center,(width,depth,height),plaster,.045)
    # Both exposed front and side have actual windows, rather than blank boxes.
    _window_field(common,'S14 shop front windows '+str(index),
        (road_x-width/2,front-.021,.45),(1,0),3,max(1,round(height/2.6)),width-.35,height-.9,[shadow,dim,warm],100+index)
    _window_field(common,'S14 shop street windows '+str(index),
        (road_x+.021,front+depth/2,.45),(0,1),max(3,round(depth/2.5)),max(1,round(height/2.6)),depth-.35,height-.9,[shadow,dim,warm],300+index)
    for z in [3.1,height-.28]:
        common.box('S14 front projecting band',(road_x-width/2,front-.16,z),(width+.18,.34,.25),edge,.025)
        common.box('S14 street projecting band',(road_x+.16,front+depth/2,z),(.34,depth+.18,.25),edge,.025)
        common.box('S14 illuminated front band',(road_x-width/2,front-.345,z+.11),(width+.15,.075,.08),light)
        common.box('S14 illuminated street band',(road_x+.345,front+depth/2,z+.11),(.075,depth+.15,.08),light)
    for y in [front+.12,front+depth-.12]:
        common.box('S14 corner luminous pilaster',(road_x+.16,y,height*.49),(.10,.14,height-.45),light)
    # Recessed entrance bay, vertical frames and a continuous canopy at eye level.
    for y in [front+1.2+j*2.5 for j in range(max(1,int((depth-1.2)/2.5)))]:
        common.box('S14 storefront glazing mullion',(road_x+.065,y,1.62),(.10,.065,2.65),metal)
    canopy_z=2.86
    common.box('S14 shop entrance canopy',(road_x+.55,front+depth*.48,canopy_z),(1.1,depth*.80,.20),edge,.025)
    common.box('S14 canopy white light',(road_x+1.075,front+depth*.48,canopy_z-.075),(.055,depth*.77,.075),light)
    if arch:
        _front_arch(common,'S14 observed pale pointed front arch',road_x-width*.29,front-.39,.40,width*.48,height-.65,light)
        # A second arch shares the real corner, preserving the receding rhythm.
        half=depth*.21;yc=front+depth*.50;bottom=.40;top=height-.5;shoulder=top-half*.65
        _polyline(common,'S14 street return arch',[(road_x+.39,yc-half,bottom),
            (road_x+.39,yc-half,shoulder),(road_x+.39,yc,top),
            (road_x+.39,yc+half,shoulder),(road_x+.39,yc+half,bottom)],.055,light)
    if index in [0,2,3,4]:
        # A slender Art Deco vertical fin and horizontal bracket, observed in
        # the receding source street. No invented commercial logo/text.
        sign_h=min(height+1.4,12)
        common.box('S14 real vertical sign fin',(road_x+.47,front+depth*.28,sign_h*.5),(.16,.32,sign_h),edge,.04)
        common.box('S14 luminous vertical sign edge',(road_x+.58,front+depth*.28,sign_h*.5),(.05,.35,sign_h-.12),light)
        common.box('S14 projecting sign crossbar',(road_x+.57,front+depth*.28,sign_h*.68),(.065,1.8,.09),light)
    common.area_light('S14 facade reflected spill '+str(index),(road_x+1.4,front+depth*.45,3.5),
        (0,front+depth*.45,1),200 if index<2 else 120,4.0,trim,2.0)
    return {'front_y':front,'depth_m':depth,'street_face_x':road_x,'width_m':width,'height_m':height,'arch':arch}


def build_neon_architecture(common):
    # Replace the high-frequency orange ramp by the same locked, filtered
    # concrete albedo under actual warm shop lighting. No exposure change.
    from .lookout_material import _diffuse_derivative
    road=common.photo_material('concrete_floor_02','S14 filtered concrete road',3.8,False)
    filtered,texture_proof=_diffuse_derivative(common.ASSETS/'maps/concrete_floor_02/concrete_floor_02_diff_2k.jpg',factor=16)
    for node in road.node_tree.nodes:
        if node.type=='TEX_IMAGE' and node.image and '_diff_' in node.image.filepath:
            node.image=filtered;node.interpolation='Cubic'
        if node.type=='MAP_RANGE':
            node.inputs['To Min'].default_value=.55;node.inputs['To Max'].default_value=.70
        if node.type=='BUMP':
            node.inputs['Strength'].default_value=.04;node.inputs['Distance'].default_value=.0006
    receivers=[common.box('S14 continuous road surface',(3.2,150,-.09),(10,400,.16),road)]
    walk=common.photo_material('concrete_floor_02','S14 licensed sidewalk',3.8,False)
    for node in walk.node_tree.nodes:
        if node.type=='TEX_IMAGE' and node.image and '_diff_' in node.image.filepath:node.image=filtered
    curb=common.mat('S14 warm concrete curb',(.30,.27,.22),.78)
    for x,width in [(-3.6,3.6),(10.3,4.2)]:
        walk_obj=common.box('S14 continuous raised sidewalk',(x,150,.09),(width,400,.18),walk)
        cx=x+width/2 if x<0 else x-width/2
        curb_obj=common.box('S14 physical street curb',(cx,150,.13),(.16,400,.26),curb,.025)
        if x<0:receivers.extend([walk_obj,curb_obj])
    joint=common.mat('S14 concrete expansion joint',(.085,.072,.052),.92)
    receivers.append(common.box('S14 observed longitudinal paving joint',(-.15,100,-.006),(.017,300,.008),joint))
    for y in range(-3,161,5):
        receivers.append(common.box('S14 sidewalk transverse joint',(-3.6,y,.184),(3.55,.018,.008),joint))
    # Dimensions fitted to visible F270 roof lines, returning storefronts and
    # perspective. The far gaps are filled with lower annexes at real depth.
    configs=[(9,18,-5.5,7.0,8.2,(.18,.32,.17),(.10,1,.07),False),
             (45,18,-6.8,5.6,8.6,(.38,.32,.20),(1,.76,.36),True),
             (66,15,-5.8,6.2,8.5,(.10,.25,.26),(.06,.85,.91),False),
             (89,14,-5.7,5.8,10.3,(.32,.15,.22),(1,.30,.82),False),
             (115,18,-5.5,6.0,7.6,(.33,.28,.32),(1,.70,.87),False),
             (143,16,-5.6,6.0,10.2,(.35,.31,.22),(1,.80,.40),True)]
    shops=[_shop(common,i,*record) for i,record in enumerate(configs)]
    annex=common.mat('S14 low continuous shop infill',(.22,.22,.19),.82)
    for start,end in [(27,45),(63,66),(81,89),(103,115),(133,143)]:
        common.box('S14 low connected street infill',(-9.3,(start+end)/2,2.1),(7.5,end-start,4.2),annex,.025)
    # Dark high rise with a dense real curtain wall, stepped wings, parapet,
    # both front and side glazing and scattered lights. Source is not a black
    # solid box with only a few large luminous squares.
    tower=common.mat('S14 highrise pale concrete ribs',(.12,.14,.17),.72)
    glass=common.mat('S14 highrise unlit blue glazing',(.012,.022,.033),.28,.35)
    dim=common.mat('S14 highrise dim office windows',(.12,.16,.19),.52,emission=.06)
    lit=common.mat('S14 highrise white office lights',(.75,.77,.70),.62,emission=3.2)
    tower_fields=[]
    for j,(x,y,w,d,h) in enumerate([(14.5,130,19,12,29),(10.3,116,16.5,12,18.5),(20,143,12,14,23)]):
        common.box('S14 stepped real highrise mass '+str(j),(x,y,h/2),(w,d,h),tower,.08)
        tower_fields.append(_tower_window_field('S14 tower front curtain wall '+str(j),
            (x,y-d/2-.025,.55),(1,0),w-.7,h-1.0,[glass,dim,lit],901+j))
        tower_fields.append(_tower_window_field('S14 tower visible side glazing '+str(j),
            (x-w/2-.025,y,.55),(0,1),d-.7,h-1.0,[glass,dim,lit],951+j,reverse=True))
        for z in range(3,int(h),3):
            common.box('S14 highrise floor strip',(x,y-d/2-.06,z),(w,.12,.12),tower)
        common.box('S14 highrise roof parapet',(x,y,h-.10),(w+.15,d+.15,.25),tower)
    # F270 foreground trunk is at the extreme left, not a giant palm in the
    # centre of the street. These are fixed roots, never camera-attached cards.
    palm_positions=[(-1.70,.7,6.2,.35),(-5.0,45,8.5,1.1),(-4.9,83,10.5,2.2),
                    (8.8,30,13,1.7),(8.9,64,15,2.8),(9.0,96,14,.4)]
    for x,y,h,yaw in palm_positions:common.palm((x,y,.18),h,yaw,'PWA')
    pole=common.mat('S14 warm streetlight metal',(.15,.14,.11),.56,.25)
    bulb=common.mat('S14 visible warm street lamp',(.92,.75,.45),.55,emission=5)
    for x,y,h in [(8.6,26,7),(8.6,52,7),(8.6,84,7),(-2.0,95,6.5)]:
        common.rod('S14 streetlamp upright',(x,y,.2),(x,y,h),.055,pole)
        common.rod('S14 streetlamp curved arm',(x,y,h),(x-1.25,y,h+.18),.045,pole)
        common.box('S14 streetlamp warm head',(x-1.3,y,h+.10),(.48,.20,.10),bulb,.035)
        common.area_light('S14 local lamp pool',(x-1.3,y,h),(x-1.3,y,0),85,1.1,(1,.69,.32))
    common.area_light('S14 warm near storefront reflection',(-3.2,-2.5,4.4),(0,-1,.65),380,5,(1,.52,.22),3)
    common.area_light('S14 cool narrow opposite facade reflection',(4,2.5,4),(0,0,.9),130,4,(.46,.63,1),2)
    ground_spill=_warm_ground_spill(common,receivers)
    proof={'schema':REVISION,'reference_frame':270,
        'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'observed_changes':['Filled and returning shop fronts','Continuous ground-level street depth',
                            'Pointed pale arches and luminous Art Deco trim','Dense stepped highrise facade',
                            'Foreground palm rooted at extreme left'],
        'shops':shops,'palm_roots':palm_positions,'texture_derivative':texture_proof,
        'actual_R06_qa':REFERENCE_QA,'tower_window_fields':tower_fields,
        'road_surface':{'world_tile_m':3.8,'filtered_diffuse_size':[128,128],
                        'roughness_range':[.55,.70],'bump_strength':.04,'bump_distance_m':.0006},
        'warm_ground_spill':ground_spill,
        'later_camera_recommendation_not_applied_here':{'focus_m':5.,'fstop':2.,
            'basis':'Front depth4.160m and proposed driver-eye depth6.284m; approximately2px CoC each at1080x1920'},
        'reference_pixels_used':False,'status':'CANDIDATE_PENDING_GITHUB_IMAGE_AND_MOTION_QA'}
    return {'ground_z':0,'left_curb_x':-1.8,'native_neon_architecture':proof}
