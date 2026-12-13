"""One coherent warehouse/prop layout with native narrative state changes.

This is the new V2 environment; no old Cartoon, casual-walker, flattened face,
old room builder or reference-image backdrop is imported. Scene validation is
separate from successful construction.
"""
import bpy, math
from mathutils import Vector
from architecture_v3 import build_shell, box, rod, material, area
from materials.materials import shell_materials, photographic_material, macro_surface_variation
from scene_lighting import setup_lighting, setup_park_fill
from street_v3 import build_surroundings, tune_foliage
from asset_import import import_asset
from exteriors_v3 import build_opening_house, environment
from ruin_v3 import build_ruin,oxidized_metal
from hero_cars import build_gtr, build_nsx
from interiors_v3 import build_bed, build_desk, build_gym,stage_highfive_foreground
from opening_motion_v3 import build_opening_sequence

def native_visibility(objects, rows):
    for o in objects:
        for frame,visible in rows:
            o.hide_render=not visible;o.hide_viewport=not visible
            o.keyframe_insert('hide_render',frame=frame);o.keyframe_insert('hide_viewport',frame=frame)
        if o.animation_data and o.animation_data.action:
            for fc in o.animation_data.action.fcurves:
                if fc.data_path in {'hide_render','hide_viewport'}:
                    for p in fc.keyframe_points:p.interpolation='CONSTANT'

def move_keys(obj, rows):
    for frame,loc in rows:
        obj.location=loc;obj.keyframe_insert('location',frame=frame)
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            if fc.data_path=='location':
                for p in fc.keyframe_points:p.interpolation='LINEAR'

def descendants(root):
    return [root]+list(root.children_recursive)

def soften_foliage(objects):
    """Retain licensed leaf albedo and UVs, reduce excessively dark backfaces."""
    tune_foliage(objects)
    materials=set()
    for o in objects:
        if o.type=='MESH':materials.update(m for m in o.data.materials if m)
    for mat in materials:
        if not mat.use_nodes or mat.get('v2_foliage_adjusted'):continue
        p=mat.node_tree.nodes.get('Principled BSDF')
        if p is None or not p.inputs['Base Color'].is_linked:continue
        # Tree source material naming varies; only textured foliage uses alpha.
        if not p.inputs['Alpha'].is_linked:continue
        source=p.inputs['Base Color'].links[0].from_socket
        hs=mat.node_tree.nodes.new('ShaderNodeHueSaturation')
        hs.inputs['Value'].default_value=1.35;hs.inputs['Saturation'].default_value=.85
        mat.node_tree.links.new(source,hs.inputs['Color']);mat.node_tree.links.new(hs.outputs[0],p.inputs['Base Color'])
        mat.node_tree.links.new(hs.outputs[0],p.inputs['Emission Color'])
        p.inputs['Emission Strength'].default_value=.10
        p.inputs['Roughness'].default_value=.83;mat['v2_foliage_adjusted']=True

def build_s08_terminal_crossing(mats):
    """Static close crossing geometry revealed by the four-frame camera move.

    Its post is behind the native2D actor plane and initially off-left. A
    grounded curb/road corner makes the near/far parallax a coherent place,
    without moving the already-retained distant signal or utility pole.
    """
    objects=[];x,y=-1.1785714626,-3.5198512077
    steel=material('V2 S08 close crossing galvanized post',(.18,.20,.19),.51,.35)
    dark=material('V2 S08 rear signal housings',(.075,.083,.078),.67,.20)
    def add(ob):objects.append(ob);return ob
    add(rod('V2 S08 close crossing post',(x,y,.06),(x,y,4.6),.023,steel,16))
    add(box('V2 S08 crossing post foot',(x,y,.09),(.16,.16,.06),steel,.012))
    # The source sees the rear/side of the close signal, so no invented lit
    # red/green face is added to this post. Existing distant lamps stay intact.
    add(box('V2 S08 near signal rear plate',(x+.12,y+.035,2.26),(.20,.10,.58),dark,.035))
    for z in [2.08,2.26,2.44]:
        add(rod('V2 S08 signal side hood',(x+.17,y+.04,z),(x+.28,y+.11,z),.071,dark,20))
    add(rod('V2 S08 crossing bracket',(x,y,3.22),(x-1.6,y,4.05),.019,steel,12))
    # A near street edge joins the retained quiet road atY10.5. The post is
    # fixed on the raised sidewalk, never floating in the lawn.
    add(box('V2 S08 terminal street corner',(-7.75,.9,.0125),(12.5,19.8,.025),mats['asphalt']))
    add(box('V2 S08 terminal raised sidewalk',(-1.25,.9,.0325),(.5,19.8,.065),mats['pavement'],.012))
    native_visibility(objects,[(0,False),(180,False),(180.5,True),(184.5,True),(185,False),(600,False)])
    for ob in objects:
        ob['source_observed_context']='S08 terminal181–184 close crossing post/curb enters while the far wooden pole moves oppositely'
        ob['scoped_render_visibility']='Outside held-shot view; existing155–180 and hero/park auxiliary pixels remain authorized for reuse'
    return objects

def build_park(shot='S02'):
    mats=shell_materials()
    grass=material('V2 park grass muted green',(.13,.20,.075),.98)
    nodes=grass.node_tree.nodes;links=grass.node_tree.links;pr=nodes.get('Principled BSDF')
    tc=nodes.new('ShaderNodeTexCoord');noise=nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=32;noise.inputs['Detail'].default_value=5
    links.new(tc.outputs['Generated'],noise.inputs['Vector'])
    ramp=nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.035,.061,.019,1)
    ramp.color_ramp.elements[1].color=(.16,.22,.063,1)
    links.new(noise.outputs['Fac'],ramp.inputs[0]);links.new(ramp.outputs[0],pr.inputs['Base Color'])
    fine=nodes.new('ShaderNodeTexNoise');fine.inputs['Scale'].default_value=800
    links.new(tc.outputs['Generated'],fine.inputs['Vector']);bump=nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.45;bump.inputs['Distance'].default_value=.018
    links.new(fine.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs[0],pr.inputs['Normal'])
    box('V2 park lawn',(0,8,-.075),(90,70,.15),grass)
    box('V2 park distant path',(0,8,.007),(80,2.5,.025),mats['pavement'])
    box('V2 park quiet road',(0,13,-.01),(90,5,.06),mats['asphalt'])
    plants=[]
    for i,(x,y,h) in enumerate([(-3.1,9.0,10.5),(4.2,13.5,12),(-7,9,10),(6,11,10.5),(-10,18,11.5),(0,23,11),(12,19,11)]):
        # Reuse the two licensed species in uneven depth layers. Five dense
        # identical plane-tree crowns made every reverse look like the same
        # dark hedge; birch gaps now admit the observed warm sky and branches.
        root,obs=import_asset('plane-tree' if i in (0,2) else 'silver-birch',(x,y,0),target_height=h,rotation=.7*i)
        plants+=obs
    building=material('V2 park distant gray masonry',(.27,.29,.27),.9)
    trim=material('V2 park distant stone trim',(.43,.44,.40),.87)
    glass=material('V2 park distant muted glazing',(.11,.16,.16),.35,.15)
    for i,(x,width,h) in enumerate([(-17,10,4.5),(-5,12,3.5),(9,13,4),(24,11,5.2)]):
        box('V2 park background urban block',(x,40,h/2),(width,5,h),building)
        for zz in [1.6,3.5,5.4]:
            if zz<h:
                box('V2 park distant horizontal stone band',(x,37.45,zz+.8),(width,.12,.12),trim)
                for j in range(int(width/1.5)):
                    box('V2 park distant window',(x-width/2+.8+j*1.5,37.43,zz),(.9,.04,1.05),glass)
    soften_foliage(plants)
    if shot=='S08':
        # Observed crossing signal and utility pole behind the smiling hero.
        # These are the project's existing locked, licensed source models.
        pole,pole_objects=import_asset('utility-pole',(1.85,6.0,0),target_height=8.3,rotation=.1)
        signal,signal_objects=import_asset('traffic-light',(-2.45,3.6,0),target_height=3.25,rotation=.12)
        pole['observed_role']='S08 background utility pole to screen-right'
        signal['observed_role']='S08 left crossing signal background landmark'
        build_s08_terminal_crossing(mats)
    environment(rotation=2.2,lighting_strength=.72,camera_haze_mix=.55,add_sun=True)
    setup_park_fill()
    return {'state':'PARK_NEW_FOUNDATION','source_geometry':'licensed trees and authored land/path'}

def build_finished_contents():
    gtr,gtr_objects=build_gtr(corrected=True);nsx,nsx_objects=build_nsx(corrected=True)
    gtr.location=(.05,9.10,0);nsx.location=(-2.75,9.65,0)
    gtr.rotation_euler.z=math.pi-.15;nsx.rotation_euler.z=math.pi
    bed=build_bed();bed['root'].location=(1.25,16.5,0)
    desk=build_desk();desk['root'].location=(3.6,13.2,0);desk['root'].rotation_euler.z=-math.pi/2
    # Backrest orientation and caster contact are separate from the monitor
    # fit. The former source-chair orientation faced away from the desk.
    desk['anchors']['chair'].location=(.049,-.864,0)
    desk['anchors']['chair'].rotation_euler.z=3.0097963268
    gym=build_gym();gym['root'].location=(-1.45,17.3,0)
    # The source dumbbell stand is forward of the cage. Its frame and the
    # individually authored round weights move together on the same floor.
    gym_dumbbell_delta=Vector((-.037,-1.419,0))
    gym['anchors']['dumbbell_rack'].location+=gym_dumbbell_delta
    for ob in gym['objects']:
        if 'rack dumbbell' in ob.name:ob.location+=gym_dumbbell_delta
    # The original pack groups the bench against the rack. The reference has
    # a bench projecting into the room, with loose weights in front of it.
    # Move those independent pieces; never scale the whole gym to hide depth.
    gym['anchors']['bench'].location.y-=1.0
    for name in ['V3 loose floor dumbbell 0','V3 loose floor dumbbell 1']:
        ob=bpy.data.objects.get(name)
        if ob:ob.location.y-=1.15
    for tile in list(gym['objects']):
        if 'rubber tile ' in tile.name and tile.name.split('rubber tile ')[-1].split('.')[0].endswith('-0'):
            for row in range(1,6):
                ob=tile.copy();ob.data=tile.data.copy();tile.users_collection[0].objects.link(ob)
                ob.name=tile.name+' foreground extension '+str(row);ob.location.y-=row*.5
                gym['objects'].append(ob)
    bpy.context.view_layer.update()
    pullup=gym['anchors'].get('wall_pullup')
    if pullup:
        matrix=pullup.matrix_world.copy();matrix.translation.y=17.92;pullup.matrix_world=matrix
    # The cage is actually against the rear wall. Clip only the authored mat
    # tiles beyond the room boundary; licensed equipment retains full meshes.
    for ob in gym['objects']:
        if 'rubber tile' in ob.name:
            for v in ob.data.vertices:
                if v.co.y+17.3>17.98:v.co.y=17.98-17.3
                if v.co.x-1.45>-.28:v.co.x=-.28+1.45
    build_wheel_display(gtr_objects)
    return {'gtr':gtr,'nsx':nsx,'bed':bed,'desk':desk,'gym':gym}

def build_wheel_display(car_objects):
    rims=[o for o in car_objects if o.type=='MESH' and 'r35_wheel_05a' in o.name]
    if not rims:return
    source=max(rims,key=lambda o:sum(v[0] for v in o.bound_box))
    points=[Vector(v) for v in source.bound_box]
    low=Vector([min(v[i] for v in points) for i in range(3)])
    high=Vector([max(v[i] for v in points) for i in range(3)]);center=(low+high)/2
    frame=material('V2 diamond wheel display black steel',(.009,.011,.012),.4,.65)
    alloy=material('V2 display wheel satin alloy',(.23,.25,.26),.26,.86)
    for i in range(4):
        y=9.65+i*.79;z=2.06
        ob=source.copy();ob.data=source.data.copy();ob.parent=None;ob.matrix_world.identity()
        bpy.context.scene.collection.objects.link(ob);ob.name='V2 licensed R35 rim display '+str(i)
        for v in ob.data.vertices:v.co-=center
        ob.location=(-3.73,y,z);ob.data.materials.clear();ob.data.materials.append(alloy)
        ob['derivation']='Separate display instance of licensed R35 wheel mesh; recentered, original topology retained'
        corners=[(-3.91,y-.40,z),(-3.91,y,z+.43),(-3.91,y+.40,z),(-3.91,y,z-.43)]
        for j in range(4):rod('V2 diamond wheel display frame',corners[j],corners[(j+1)%4],.021,frame,12)

def shutter_animation():
    root=bpy.data.objects.get('V2 rolling shutter control')
    if root:
        # The remote press starts the real door lift at441, before the cut.
        # Continue across446, then converge to the accepted .70m opening461.
        # All motion through440 and from461 onward remains exactly unchanged.
        move_keys(root,[(1,(0,0,0)),(440,(0,0,0)),(445,(0,0,.25)),
                        (446,(0,0,.30)),(452,(0,0,.44)),(461,(0,0,.70)),
                        (475,(0,0,1.10)),(599,(0,0,1.10))])
        root['source_observation']='Remote reaction441–445; tire arcs visible446, lower bodies452; accepted461 and later reveal preserved'

def personnel_door_open(angle=108):
    door=bpy.data.objects.get('V2 personnel door')
    latch=bpy.data.objects.get('V2 personnel latch')
    if not door:return
    hinge=bpy.data.objects.new('V2 personnel door hinge',None)
    bpy.context.scene.collection.objects.link(hinge);hinge.location=(2.18,-.275,0)
    bpy.context.view_layer.update()
    for ob in [door,latch]:
        if ob:
            matrix=ob.matrix_world.copy();ob.parent=hinge;ob.matrix_world=matrix
    hinge.rotation_euler.z=math.radians(angle)
    hinge['observed_state']='Outward-open dark door: same hinge state in dialogue, high-angle reverse and remote closeup'

def stage_cleanup_props(ruin):
    """Shared native layout fitted to source silhouette and actor grip cues.

    The sourced meshes remain whole. Only their physical root transform is
    adjusted; later held-state cuts have explicit native keys below.
    """
    poses={
        # The lathe's long bed follows the wall, with the controls facing the
        # working aisle. R02 fitted only its screen rectangle and turned the
        # whole bed end-on, hiding the kneeling operator behind its headstock.
        'lathe':(1.70,11.70,-.12,.85,.005),
        'cover':(1.48910,8.19227,-.11034,1.04773,0),
        # F299 native inspection found an inherited30–37cm empty-air gap.
        # Move/turn the intact engine to the source-side working position;
        # both wrists now sit within24mm of actual cooling ribs while every
        # head/torso/knee ray stays clear. Side wheel follows its real matrix
        # below; dimensions, floor contact and removal events remain intact.
        'engine':(2.354,6.800,-.055,.792995,-.137),
        'flywheel':(.36959,10.27197,-.10377,.89843,-.047),
        'window_equipment':(2.60960,8.17675,-.14,.88,.025),
    }
    # The separately removable side wheel follows the original engine
    # transform, while retaining its independent frame311 visibility event.
    engine=ruin['cleanup_roots']['engine'];side=ruin['cleanup_roots']['near_side_wheel']
    bpy.context.view_layer.update();relative=engine.matrix_world.inverted()@side.matrix_world
    for name,(x,y,yaw,scale,z) in poses.items():
        root=ruin['cleanup_roots'][name]
        root.location=(x,y,z);root.rotation_euler.z=yaw;root.scale*=scale
        root['staging_evidence']='R03 structure-aware source layout; true machine long axis and work-side access preserved; GitHub visual verification required'
    bpy.context.view_layer.update();side.matrix_world=engine.matrix_world@relative
    complete_window_machine_base(ruin)

def stage_gym_view_chair(contents):
    """S20 source532–548: roll the intact wheeled chair back into the aisle.

    This cut-specific .55m world-X move preserves its casters on the floor,
    all parented cushions/arms/base, and every other shared room object.
    The companion camera correction restores the existing car foreground.
    """
    chair=contents['desk']['anchors']['chair']
    bpy.context.view_layer.update();matrix=chair.matrix_world.copy()
    matrix.translation.x-=.55;chair.matrix_world=matrix
    chair['r03_s20_staging']='Intact wheeled chair rolled .55m away from desk along world-X; floorZ and shape preserved; S20 only.'

def complete_window_machine_base(ruin):
    """Observed raised cast base and low drive housing of the window machine.

    F321 has a tall vintage machine over a substantial black cast base. The
    retained licensed pillar-drill component has only an11cm foot; moving that
    foot cannot produce the observed low working surface. Keep its head/column
    and author the missing mechanical housing, tied to the same removal event.
    All coordinates below are metres in the shared workshop layout.
    """
    root=ruin['cleanup_roots']['window_equipment'];before=set(bpy.data.objects)
    cast=oxidized_metal('R03 window machine aged black cast base',cast=True)
    # Exact Risk02 F321 reads the low authored casting as a brown cabinet.
    # Keep every proven contact surface and all existing machine materials;
    # remap only this new material to dark cast iron with sparse oxidation.
    palette=next(n for n in cast.node_tree.nodes if n.type=='VALTORGB')
    colours=[(.20,(.010,.014,.014,1)),(.59,(.019,.026,.024,1)),
             (.69,(.058,.035,.021,1)),(.82,(.11,.064,.029,1))]
    for element,(at,colour) in zip(list(palette.color_ramp.elements),colours):
        element.position=at;element.color=colour
    cast['r03_material_scope']='Only authored window-machine base, drive casing and support rails; geometry/contact unchanged. Hidden with window_equipment from322.'
    box('R03 window machine cast lower cabinet',(2.46,7.92,.325),(.72,1.16,.65),cast,.035)
    box('R03 window machine stepped casting lid',(2.46,8.015,.675),(.77,.98,.10),cast,.028)
    box('R03 window machine low plinth',(2.46,7.92,.055),(.78,1.22,.11),cast,.018)
    # The source has a round low drive housing projecting toward the worker.
    # Its front cylindrical surface is atY7.37/Z.40, adjacent to the grounded
    # hands in the real F320/321 pose, rather than a fabricated floating grip.
    rod('R03 window machine low drive casing',(1.78,7.52,.40),(2.18,7.52,.40),.15,cast,32)
    for x in [1.79,2.12]:
        rod('R03 window machine drive casing band',(x-.012,7.52,.40),(x+.012,7.52,.40),.158,cast,32)
    rod('R03 window machine shaft collar',(1.73,7.52,.40),(1.79,7.52,.40),.072,cast,24)
    # Short real bracing restores the source's open upright framework while
    # preserving the imported column, drill head, UVs and mechanical details.
    for x in [2.39,2.72]:
        rod('R03 window machine upright side rail',(x,8.22,.70),(x,8.22,2.36),.026,cast,12)
    for i in range(5):
        z=.73+i*.31
        rod('R03 window machine diagonal brace',(2.39,8.22,z),(2.72,8.22,z+.30),.014,cast,10)
        rod('R03 window machine cross brace',(2.72,8.22,z),(2.39,8.22,z+.30),.014,cast,10)
    parts=list(set(bpy.data.objects)-before);bpy.context.view_layer.update()
    for ob in parts:
        matrix=ob.matrix_world.copy();ob.parent=root;ob.matrix_world=matrix
        ob['cleanup_group']='window_equipment';ob['first_absent_source_frame']=322;ob['last_visible_source_frame']=321
        ob['geometry_origin']='Authored source-observed cast machine base/drive housing over retained licensed drill component'
    ruin['cleanup_groups']['window_equipment'].extend(parts)
    ruin['machine_parts'].extend(parts)
    root['r03_work_surface_world_m']=[1.86,7.37,.40]
    root['r03_base_evidence']='F321 source close inspection: stepped cast cabinet and low side drive housing, not a thin floor plate.'

def stage_reveal_forecourt(surroundings):
    """Physical long concrete approach for the source's telephoto door reveal."""
    scene=bpy.context.scene;apron=bpy.data.objects.get('V2 front sidewalk')
    if apron:
        apron.scale.y=17.5/3.7;apron.location.y=-8.75
        apron['r03_reveal_staging']='Continuous17.5m concrete forecourt; roadway begins behind the reveal camera.'
    road_names=('V2 front road','V2 double yellow road marking','V2 road curb',
                'V2 faded red curb segment','V2 street edge white paint',
                'V2 opposite sidewalk','V2 opposite curb')
    for ob in scene.objects:
        if any(ob.name.startswith(name) for name in road_names):ob.location.y-=13.8
        if any(t in ob.name for t in ['pavement contraction joint','pavement transverse joint']):
            ob.hide_render=True;ob.hide_viewport=True
    for root in surroundings:
        if root.location.y<-14:
            # One existing verge tree stays on the outside edge of the long
            # forecourt; its real crown casts the source's diagonal shadow.
            if abs(root.location.x-9)<.1 and abs(root.location.y+21)<.1:root.location.y=-17.2
            else:root.location.y-=13.8
    joint=material('R03 forecourt narrow expansion seam',(.075,.073,.065),.97)
    box('R03 forecourt one transverse expansion seam',(0,-10.8,.002),(16,.012,.003),joint)

def build_cleanup(shot):
    scene=bpy.context.scene;mats=shell_materials()
    # The reverse S11 camera sees the FRONT of the room. Omitting the facade
    # created a literal hole to the sky behind the kneeling hero in R02.
    # Build the same actual wall and closed shutter, never a backdrop plane.
    shell=build_shell(exterior=shot in {'S09','S11'},material_set=mats)
    # The near cross-beam is visibly about80px deep in F335/338/341. Its
    # original .30m vertical section projected only49px under the accepted
    # camera. Increase only this beam's depth in Z; keep the measured upper
    # corners, Y9.25 center and .30m fore/aft section unchanged. Old/restored
    # copies therefore describe the same real structure and support remains4.8.
    for ob in shell['objects']:
        if ob.type=='MESH' and 'structural concrete beam' in ob.name and abs(ob.location.y-9.25)<.01:
            ob.scale.z*=.55/.30;ob.location.z=4.8-.55/2
            ob['r03_section_evidence']='Near cross-beam .55m vertical/.30m fore-aft; topZ4.8 and camera preserved; projected center span77.6px versus source approximately80px.'
    clean_copies=[]
    # Preserve the intact geometry/materials as an explicit state. Copies are
    # never visible simultaneously with the ruined shell surfaces.
    for ob in shell['objects']:
        if ob.type!='MESH' and ob.type!='CURVE':continue
        duplicate=ob.copy();duplicate.data=ob.data.copy();scene.collection.objects.link(duplicate)
        duplicate.name='RESTORED '+ob.name;clean_copies.append(duplicate)
    ruin=build_ruin(shell)
    stage_cleanup_props(ruin)
    if shot in {'S09','S11'}:
        if shot=='S09':
            surroundings=build_surroundings(True)
            soften_foliage([o for root in surroundings for o in descendants(root)])
        shutter=bpy.data.objects.get('V2 rolling shutter control')
        if shutter:shutter.location.z=3.2 if shot=='S09' else 0.0
        weathered=photographic_material('damaged_concrete_floor_03','V2 exposed entry worn masonry',2.2,.95,.025,tint=(.85,.88,.78),gray_range=(.18,.48),gray_input=(.015,.43))
        aged_shutter=photographic_material('damaged_concrete_floor_03','V2 abandoned shutter stained metal',1.6,.73,.012,gray_range=(.08,.24),gray_input=(.02,.50))
        for ob in shell['objects']:
            if ob.type!='MESH':continue
            if any(n in ob.name for n in ['facade solid pier','facade light concrete pilaster','personnel door upper pier']):
                if weathered:ob.data.materials.clear();ob.data.materials.append(weathered)
            if 'shutter' in ob.name:
                ob.data.materials.clear();ob.data.materials.append(aged_shutter)
    setup_lighting('ruin' if shot!='S13' else 'clean',220)
    if shot=='S13':
        # This installation cut sees a second middle-row lamp. Reuse the
        # existing front-right assembly that lies above/outside this camera,
        # together with its own area light. Later finished-room shots keep
        # their accepted original fixture layout and illumination.
        fixture=[o for o in clean_copies
                 if any(t in o.name for t in ['pendant','diffuser','suspension'])
                 and abs(o.location.y-3.5)<.10 and o.location.x>0]
        lights=[o for o in scene.objects if o.type=='LIGHT' and 'pendant illumination' in o.name
                and abs(o.location.y-3.5)<.01 and abs(o.location.x-1.9)<.01]
        if len(fixture)!=5 or len(lights)!=1:
            raise ValueError('S13 requires the intact five-part front-right pendant and matching light')
        for ob in fixture+lights:
            ob.location+=Vector((-.5,6.85,0))
            ob['r03_s13_reused_pendant']='Existing complete front-right assembly placed at right-middle for installation cut only; first visible/energized359.'
    if shot=='S11':
        # The now-real closed shutter correctly blocks the old doorway proxy.
        # Supply observed daylight at the nearest actual right-wall aperture;
        # this is local incident light, not an exposure lift or an emissive wall.
        fill=area('R03 S11 near window incident sky',(3.82,2.85,3.20),(-1.6,3.0,1.05),600,3.0,color=(1,.98,.91))
        fill.visible_camera=False;fill.visible_glossy=False;fill.visible_transmission=False
    if shot=='S09':
        dust=bpy.data.objects.get('V2 restrained physical warehouse dust')
        if dust:bpy.data.objects.remove(dust,do_unlink=True)
    # Renovation is an ordered sequence, not a whole-room material toggle.
    # Each restored surface replaces only its matching ruined surface.
    def restored_frame(name):
        if 'foundation floor' in name:return 364
        if 'conduit' in name:return 353
        if 'continuous clean ceiling' in name:return 339
        if 'structural concrete beam' in name or 'structural pilaster' in name:return 335
        if 'left wall' in name:return 343
        if 'back wall' in name:return 345
        if 'clear glazing' in name:return 349
        return 348
    def fixture_install_frame(ob):
        if ob.location.y>16:return 355 if ob.location.x<0 else 357
        if ob.location.y>9:return 358 if ob.location.x<0 else 359
        return 359
    for clean in clean_copies:
        switch=int(clean.get('source_restore_frame',restored_frame(clean.name)))
        if any(t in clean.name for t in ['pendant','diffuser','suspension']):
            # Source installs separate physical lamps, never an invisible
            # all-room illumination fade: rear-left355, rear-right357,
            # middle-left358, remaining front fixtures359.
            switch=fixture_install_frame(clean)
        native_visibility([clean],[(1,False),(switch-1,False),(switch,True),(599,True)])
        if 'foundation floor' in clean.name:
            # Exact366 is a one-frame old-equipment/floor flashback after
            # white364–365. Keep the normal clean floor on every other frame.
            native_visibility([clean],[(1,False),(363,False),(364,True),(365,True),(366,False),(367,True),(599,True)])
        if 'continuous clean ceiling' in clean.name:
            # The completed front bay ends on the actualY9.25 cross-beam.
            # A .70fraction ended atY12.6: it fabricated a second middle slab
            # and occluded the rear worker's head in actualF341.
            for frame,amount in [(339,9.25/18),(342,9.25/18),(343,1.0),(599,1.0)]:
                clean.scale.y=amount;clean.location.y=9.0*amount
                clean.keyframe_insert('scale',frame=frame);clean.keyframe_insert('location',frame=frame)
            for fc in clean.animation_data.action.fcurves:
                if fc.data_path in {'scale','location'}:
                    for key in fc.keyframe_points:key.interpolation='LINEAR'
    for old in shell['objects']:
        if old.type not in {'MESH','CURVE'}:continue
        if any(t in old.name for t in ['pendant','diffuser','suspension','continuous clean ceiling']):
            native_visibility([old],[(1,False),(599,False)])
        elif 'conduit' in old.name:
            native_visibility([old],[(1,True),(334,True),(335,False),(599,False)])
        elif 'clear glazing' not in old.name:
            switch=int(old.get('source_restore_frame',restored_frame(old.name)))
            native_visibility([old],[(1,True),(switch-1,True),(switch,False),(599,False)])
    # A few broken panes remain in the abandoned state; complete restored
    # panes are a different, intact state used after renovation.
    for ob in shell['objects']:
        if 'clear glazing' in ob.name:
            visible=not ob.hide_render
            native_visibility([ob],[(1,visible),(348,visible),(349,False),(599,False)])
    for vine in ruin['vines']:
        cleared=int(vine.get('source_cleared_frame',294))
        native_visibility([vine],[(1,True),(cleared-1,True),(cleared,False),(599,False)])
    native_visibility(ruin['roof'],[(1,True),(333,True),(334,False),(599,False)])
    native_visibility(ruin.get('roof_partial',[]),[(1,False),(333,False),(334,True),(335,True),(336,False),(599,False)])
    terrain=next((o for o in ruin['debris'] if 'continuous layered debris terrain' in o.name),None)
    debris=[o for o in ruin['debris'] if o is not terrain]
    native_visibility(debris,[(1,True),(282,True),(283,False),(599,False)])
    if terrain:
        # Source283 switches to exposed concrete. Flattening the same debris
        # kept its stone albedo visible through335 in the actual E clip.
        # Preserve the original rubble mesh and reveal the existing slab.
        native_visibility([terrain],[(1,True),(282,True),(283,False),(599,False)])
    for index,root in enumerate(ruin['wrecks']):
        if index==0:
            # The near wreck is seen from its side/rear quarter, with its
            # front pointing toward the left/front exit. A rectangle-only
            # fit in R02 rotated its hood toward camera and enlarged it.
            # Keep the licensed dimensions and stage its true long axis.
            x,y,yaw,z=(-2.30,2.80,3.10,.12) if shot=='S11' else (-1.50,6.80,-1.12,.026)
            start=Vector((x,y,z));finish=Vector((-2.25,2.80,.025))
            end=305
            move_keys(root,[(1,start),(299,start),(300,finish),(305,finish)])
            angle_rows=[(1,yaw),(299,yaw),(300,-.025),(305,-.025)]
            root['r03_visible_long_axis']='Oblique through299; two-hand rear contact on front-exiting car300–305. S11 reverse staging alone faces the nose toward its camera.'
        else:
            start=root.location.copy();start.x=-1.55;end=307
            # The sourced sedan uses front -Y. Its rear (+Y) must face the
            # worker on screen-right while the car is pushed toward the left.
            initial_yaw=-1.45
            mid=Vector((-1.45,8.55,.025));last=Vector((-2.50,4.90,.025))
            move_keys(root,[(1,start),(299,start),(300,mid),(305,mid),(306,last),(307,last)])
            angle_rows=[(1,initial_yaw),(299,initial_yaw),(300,-.75),(305,-.75),(306,.15),(307,.15)]
            root['r03_visible_long_axis']='Diagonal toward front-left exit300–305; source-profile hands meet rear quarter within9mm, complete body stays inside left wall; foreground remnant306–307 and absent308 preserved.'
        for frame,angle in angle_rows:
            root.rotation_euler.z=angle;root.keyframe_insert('rotation_euler',frame=frame)
        for fc in root.animation_data.action.fcurves:
            if fc.data_path in {'location','rotation_euler'}:
                for key in fc.keyframe_points:key.interpolation='CONSTANT'
        native_visibility(descendants(root),[(1,True),(end,True),(end+1,False),(599,False)])
    # Source cuts between held work locations. Independent explicit groups
    # remain present under the hands until their exact removal boundary.
    for name,first_absent in ruin['cleanup_first_absent'].items():
        first_visible=ruin.get('cleanup_first_visible',{}).get(name,1)
        events=[(1,True),(first_absent-1,True),(first_absent,False)] if first_visible==1 else [(1,False),(first_visible-1,False),(first_visible,True),(first_absent-1,True),(first_absent,False)]
        if name in {'engine','lathe','flywheel','local_mound'}:
            # The source flash exposes the old equipment for exactly366.
            events += [(365,False),(366,True),(367,False)]
        events.append((599,False))
        native_visibility(ruin['cleanup_groups'][name],events)
    native_visibility(ruin['cleanup_groups']['masonry'],[(1,True),(345,True),(346,False),(599,False)])
    if ruin.get('dirty_floor'):
        native_visibility(ruin['dirty_floor'],[(1,True),(363,True),(364,False),(365,False),(366,True),(367,False),(599,False)])
    # Light state changes are native keys, not Python handlers.
    for ob in scene.objects:
        if ob.type=='LIGHT' and 'pendant illumination' in ob.name:
            power=ob.data.energy
            switch=fixture_install_frame(ob)
            for f,e in [(1,0),(switch-1,0),(switch,power),(599,power)]:ob.data.energy=e;ob.data.keyframe_insert('energy',frame=f)
            for fc in ob.data.animation_data.action.fcurves:
                if fc.data_path=='energy':
                    for key in fc.keyframe_points:key.interpolation='CONSTANT'
    return {'state':'RUIN_TO_RENOVATED_NATIVE_STATES','shell':shell,'ruin':ruin,
            'clean_objects':clean_copies,'interaction_status':'ACTOR_PROP_CONTACT_REQUIRES_INTEGRATED_MOTION_QA'}

def build_environment(shot, frame):
    if shot in {'S01','S03','S05'}:
        result=build_opening_sequence(shot,frame)
        environment(rotation=2.2,lighting_strength=.85,camera_haze_mix=.65,add_sun=True)
        # The first actual R03 F36 showed that all existing tree shadows fell
        # behind the house plots. The physical near-pavement birch now shades
        # the visible road/apron under this opening-only sun direction.
        sun=bpy.data.objects.get('EX3 afternoon sun')
        if sun:
            sun.rotation_euler=Vector((-4,5,-10)).to_track_quat('-Z','Y').to_euler();sun.data.angle=.09
        # Weathered grey asphalt for this residential street. Keep the
        # original photographic aggregate and metre-space wear; no painted
        # shadow mask or global exposure lift is used.
        road=photographic_material('concrete_floor_02','V4 opening weathered grey road',.65,.9,.003,
                                  gray_range=(.052,.130),gray_input=(.035,.55))
        macro_surface_variation(road,.19,.78,(.70,.94))
        for ob in bpy.context.scene.objects:
            if ob.type=='MESH' and 'street roadway' in ob.name:
                ob.data.materials.clear();ob.data.materials.append(road)
        return {'state':'OPENING_HOUSE_NEW_FOUNDATION','house':result}
    if shot in {'S02','S04','S06','S08'}:
        return build_park(shot)
    if shot in {'S09','S10','S11','S12','S13'}:
        return build_cleanup(shot)
    mats=shell_materials();shell=build_shell(exterior=True,material_set=mats)
    surroundings=build_surroundings(True)
    soften_foliage([o for root in surroundings for o in descendants(root)])
    if shot=='S17':stage_reveal_forecourt(surroundings)
    is_exterior=shot in {'S07','S14','S15','S16','S17'}
    setup_lighting('reveal' if shot=='S17' else 'exterior' if is_exterior else 'clean',frame)
    contents=build_finished_contents() if shot!='S07' else {}
    if shot=='S20':stage_gym_view_chair(contents)
    if shot=='S23':stage_highfive_foreground(contents['gym'])
    shutter_animation()
    if shot in {'S14','S15','S16'}:personnel_door_open()
    return {'state':'FINISHED_WAREHOUSE' if contents else 'EXTERIOR_WAREHOUSE',
            'shell':shell,'contents':contents,'surroundings':surroundings}
