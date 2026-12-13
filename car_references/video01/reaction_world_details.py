"""S24 fixed-world context candidate, separate from the frozen camera helper.

The misplaced traffic head is outside the crop; the overly near broadleaf
crown starts above the image. Source534--622 and actual R12A534/546/558 also
show rectangular supports, a long bare near palm shaft, vented low office,
layered pale facades and warm worn paving. Fix their geometry/material causes.
Call refine_reaction_world(frame,camera) after city/distance and the corrected
camera. No actor/support, effect state, light, world or camera is authored.
Unseen depths and plant/architecture proportions remain construction
inferences. Native canaries and actual-speed motion are still required.
"""
from __future__ import annotations
import hashlib,json,math,struct
from pathlib import Path
REVISION='V01_S24_R12_FIXED_WORLD_DETAILS_R01'
STATUS='CANDIDATE_PENDING_GITHUB_534_558_609_AND_CONTINUOUS_QA'
FRAME_RANGE=(534,622)
PALM_SHA256='28175de1f330404e3c1875267f4685839d467badb1ae859f569a5a89947638df'
TREE_SHA256='c32b9fe0ec875a7adaca31fb5e0b5a7a7afb042d5518515c6de5813c7459f2cc'
TREE_DECODED_SHA256='516aacc94970318c49f7de8c357ac5ccd1841d082218211e89e9499e8499de12'
PWA_RECIPE='PWA_ARTICULATED_FAN_SKIRT_V2'
SOURCES=(534,558,606,609,622)
PWA_BASE_AXIS=(.07295989990234375,-.3102358439389397)
PRY_BASE_AXIS=(-.17461872100830078,.019130945205688477)
PALMS=(
 {'id':'left_planter_palm','old_root':(-5.8,43.,.14),'root':(-5.74514262,54.5,.30),
  'variety':'PWA','scale':.74211007,'shaft_length':8.26799212,'attachment':8.3,'yaw':2.10020026,
  'ground_top':.30,'source_crown_bbox_606':(158,540,286,705),'source_bbox_confidence':'upper edge partly behind beam; approximate'},
 {'id':'right_planter_palm','old_root':(-6.4,61.,.14),'root':(-3.64845907,54.5,.30),
  'variety':'PWA','scale':.73143417,'shaft_length':9.09395502,'attachment':8.3,'yaw':2.09095048,
  'ground_top':.30,'source_crown_bbox_606':(244,508,370,671),'source_bbox_confidence':'upper edge partly behind beam; approximate'},
 {'id':'near_long_bare_shaft','old_root':(4.5,22.,.14),'root':(4.95,25.,.14),
  'variety':'PWA','scale':1.55,'shaft_length':15.8,'attachment':8.3,'yaw':0.,
  'ground_top':.144,'source_crown_bbox_606':None,'source_bbox_confidence':'near crown mostly above crop; native crown and longer bare shaft'},
 {'id':'back_pinnate_crown','old_root':(4.8,38.,.14),'root':(6.34598457,42.,.14),
  'variety':'PRY','scale':1.0586364,'shaft_length':11.21466607,'attachment':14.,'yaw':-.73375952,
  'ground_top':.144,'source_crown_bbox_606':(540,120,970,490),'source_bbox_confidence':'pinnate silhouette around near shaft/title; partly occluded'},
)
TREE={'old_root':(7.4,12.,.14),'root':(7.90851351,36.86556836,.14),'scale':.45486859,
      'bare_bole_m':.77941226,'attachment_native_z':6.,'yaw':.4,
      'source_visible_crown_606':{'left':650.,'top':500.,'bottom':920.},
      'source_hidden_root_inferred':True,'ground_top':.144}
MAST={'x':.84,'y':28.,'post_top':7.26,'base_z':0.,'post_width':.43,
      'arm_center_z':6.40,'arm_left_x':-14.5,'arm_thickness':.36}
SIGNAL={'y':28.7,'center_pixel_606':(334.5,709.5),'housing_size':(.38,.28,1.20),
        'opposite_post_x':-17.55,'post_ground_z':.14}
RIGHT_LIGHT={'root':(4.27,18.6,.14),'elbow':(4.27,18.6,3.52),
             'tip':(5.30,18.6,4.56),'post_width':.24,'arm_width':.18}
PAVEMENT={'low':(.30,.215,.174,1.),'high':(.59,.425,.350,1.),
          'preserved_tile_m':3.5,'preserved_bump_m':.008,
          'source':'Existing CC0 concrete_floor_02 photo maps; copied material only'}
BUILDING={'low_wing':{'x_bounds':(5.5,14.5),'y_bounds':(135.,160.),'top_z':32.14},
          'tall_wing':{'x_bounds':(14.5,52.5),'y_bounds':(143.,175.),'top_z':44.14},
          'blue_old_front_left':(5.8,142.,.14),'blue_new_front_left':(2.1,180.,.14),
          'blue_uniform_scale':1.25,'base_z':.14}
SUPPORTS={'seller_stand':(2.1,-.3,.14),'crash_origin':(2.1,3.2,.14),'red_panel_hedge_support':(3.53,4.8,.89)}
LAYOUT={'palms':PALMS,'broadleaf':TREE,'mast':MAST,'signal':SIGNAL,'right_light':RIGHT_LIGHT,
        'pavement':PAVEMENT,'architecture':BUILDING,'supports':SUPPORTS}
LAYOUT_SHA256=hashlib.sha256(json.dumps(LAYOUT,sort_keys=True).encode()).hexdigest()

def _on_y(pixel,y):
    from .reaction_context_refinement import camera_basis,pixel_ray
    b=camera_basis(606);ray=pixel_ray(pixel,606);d=(y-b['origin'][1])/ray[1]
    return tuple(b['origin'][i]+d*ray[i]for i in range(3))

def world_detail_layout():
    return {**LAYOUT,'signal_center_world':_on_y(SIGNAL['center_pixel_606'],SIGNAL['y']),
            'layout_sha256':LAYOUT_SHA256,'status':STATUS}

def _subtree(root):
    result=[root]
    for obj in result:result.extend(list(obj.children))
    return result

def _uv_hash(mesh):
    digest=hashlib.sha256()
    for layer in mesh.uv_layers:
        digest.update(layer.name.encode()+b'\0')
        for row in layer.data:digest.update(struct.pack('<2f',*row.uv))
    return digest.hexdigest()

def _identity(obj):
    return (obj.data.as_pointer()if obj.data else None,
            tuple(float(v)for row in obj.matrix_world for v in row),bool(obj.hide_render),
            tuple(s.material.as_pointer()if s.material else None for s in obj.material_slots))

class _Boxes:
    """Closed native solids batched without repeated operator/depsgraph cost."""
    def __init__(self,name):self.name=name;self.vertices=[];self.faces=[];self.indices=[];self.materials=[];self.box_count=0
    def _solid(self,vertices,material):
        if material not in self.materials:self.materials.append(material)
        index=self.materials.index(material);start=len(self.vertices);self.vertices.extend(vertices)
        for face in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            self.faces.append(tuple(start+i for i in face));self.indices.append(index)
        self.box_count+=1
    def box(self,center,size,material):
        x,y,z=center;dx,dy,dz=(v*.5 for v in size)
        self._solid([(x-dx,y-dy,z-dz),(x+dx,y-dy,z-dz),(x+dx,y+dy,z-dz),(x-dx,y+dy,z-dz),
                     (x-dx,y-dy,z+dz),(x+dx,y-dy,z+dz),(x+dx,y+dy,z+dz),(x-dx,y+dy,z+dz)],material)
    def beam(self,a,b,width,depth,material):
        from mathutils import Vector
        a=Vector(a);b=Vector(b);along=(b-a).normalized();side=Vector((0,1,0));normal=along.cross(side).normalized()
        if abs(along.dot(side))>1e-6:raise ValueError('This scoped beam is in worldXZ')
        u=side*width*.5;v=normal*depth*.5
        self._solid([tuple(a-u-v),tuple(a+u-v),tuple(a+u+v),tuple(a-u+v),
                     tuple(b-u-v),tuple(b+u-v),tuple(b+u+v),tuple(b-u+v)],material)
    def finish(self):
        import bpy
        mesh=bpy.data.meshes.new(self.name+' closed mesh');mesh.from_pydata(self.vertices,[],self.faces);mesh.update()
        obj=bpy.data.objects.new(self.name,mesh);bpy.context.scene.collection.objects.link(obj)
        for material in self.materials:mesh.materials.append(material)
        for p,index in zip(mesh.polygons,self.indices):p.material_index=index
        obj['s24_world_revision']=REVISION;obj['closed_box_count']=self.box_count;obj['static_world']=True
        return obj

def _stucco(name,color,scale=42.,bump=.006):
    import bpy
    from . import common as C
    existing=bpy.data.materials.get(name)
    if existing:return existing
    material=C.mat(name,color,.82);n=material.node_tree.nodes;l=material.node_tree.links;p=n.get('Principled BSDF')
    geom=n.new('ShaderNodeNewGeometry');noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=scale;noise.inputs['Detail'].default_value=2.
    normal=n.new('ShaderNodeBump');normal.inputs['Strength'].default_value=.14;normal.inputs['Distance'].default_value=bump
    l.new(geom.outputs['Position'],noise.inputs['Vector']);l.new(noise.outputs['Fac'],normal.inputs['Height']);l.new(normal.outputs['Normal'],p.inputs['Normal'])
    return material

def _refit_native_tree(root,spec,variety):
    """Rigid native crowns, uniform radial scale, adapted bare bark shaft.

    Original datablocks, topology, UV/alpha and material are untouched. Palm
    ring axes are recentered at their planted roots; no crown is deformed.
    """
    import bpy
    from mathutils import Vector
    from .palm_geometry import _mesh_signature
    bpy.context.view_layer.update();inverse=root.matrix_world.inverted();parts=[o for o in _subtree(root)if o.type=='MESH']
    if variety in {'PWA','PRY'}:
        trunks=[o for o in parts if o.name.startswith(variety+'_Trunk')];expected=3 if variety=='PWA'else 2
        if len(parts)!=expected or len(trunks)!=1:raise RuntimeError('S24 native palm parts differ')
        attachment=spec['attachment'];shaft=spec['shaft_length'];scale=spec['scale'];trunk=trunks[0]
        trmat=inverse@trunk.matrix_world;trunk_points=[trmat@v.co for v in trunk.data.vertices];basal=[p for p in trunk_points if p.z<=.01]
        axis=tuple(sum(p[k]for p in basal)/len(basal)for k in range(2));expected_axis=PWA_BASE_AXIS if variety=='PWA'else PRY_BASE_AXIS
        if max(abs(x-y)for x,y in zip(axis,expected_axis))>2e-4:raise RuntimeError('S24 native palm base axis changed')
    else:
        trunks=[o for o in parts if o.name.split('.')[0]=='trunk']
        if len(trunks)!=1 or len(parts)!=3:raise RuntimeError('S24 plane-tree needs its native three parts')
        trunk=trunks[0];attachment=spec['attachment_native_z'];shaft=spec['bare_bole_m'];scale=spec['scale'];axis=(0.,0.)
        trmat=inverse@trunk.matrix_world;trunk_points=[trmat@v.co for v in trunk.data.vertices]
    delta=shaft/scale-attachment;records=[]
    for obj in parts:
        source=obj.data;signature=_mesh_signature(source);uv=_uv_hash(source);to_root=inverse@obj.matrix_world;from_root=to_root.inverted();points=[to_root@v.co for v in source.vertices]
        clone=source.copy();clone.name=source.name+' S24 fixed context';obj.data=clone
        for vertex,point in zip(clone.vertices,points):
            z=point.z*shaft/(attachment*scale)if obj is trunk and point.z<attachment else point.z+delta
            vertex.co=from_root@Vector((point.x-axis[0],point.y-axis[1],z))
        clone.update()
        if obj is trunk and clone.has_custom_normals:clone.normals_split_custom_set([(0.,0.,0.)]*len(clone.loops))
        if _mesh_signature(source)!=signature or _uv_hash(clone)!=uv:raise RuntimeError('S24 tree operation changed source data or UV')
        rigid_error=None
        if obj is not trunk:
            shift=Vector((-axis[0],-axis[1],delta));rigid_error=max(((to_root@v.co)-old-shift).length for v,old in zip(clone.vertices,points))
            if rigid_error>2e-4:raise RuntimeError('S24 crown/branches deformed rather than moving rigidly')
        records.append({'part':obj.name,'role':'adapted_bare_bark_shaft'if obj is trunk else'rigid_native_crown_or_branches',
                        'vertices':len(clone.vertices),'faces':len(clone.polygons),'source_mesh_geometry_uv_sha256':signature,
                        'uv_sha256':uv,'source_unchanged':True,'materials_and_alpha_unchanged':True,'rigid_crown_error_native_m':rigid_error})
    root.location=spec['root'];root.rotation_mode='XYZ';root.rotation_euler=(0.,0.,spec['yaw']);root.scale=(scale,)*3
    root['s24_world_revision']=REVISION;root['static_world']=True;bpy.context.view_layer.update()
    basal=[trunk.matrix_world@v.co for v,old in zip(trunk.data.vertices,trunk_points)if old.z<=(.02 if variety=='plane-tree'else .01)]
    zrange=[min(p.z for p in basal),max(p.z for p in basal)];ground=spec['ground_top']
    if zrange[1]>ground+.0005 or zrange[0]<ground-.007:raise RuntimeError('S24 native basal ring is not planted')
    return {'object':root.name,'variety':variety,'root_world':tuple(root.location),'uniform_scale':scale,
            'bare_shaft_to_attachment_m':shaft,'native_attachment_z':attachment,'axis_recenter_native_xy':axis,
            'ground_top_z':ground,'basal_ring_z_range':zrange,'parts':records,'_basal_world':[tuple(p)for p in basal]}

def _ground_receipt(record,ground):
    """Ray-test every native basal vertex against its actual support mesh."""
    from mathutils import Vector
    inverse=ground.matrix_world.inverted();normal=(inverse.to_3x3()@Vector((0,0,-1))).normalized();gaps=[];heights=[]
    for p in record.pop('_basal_world'):
        point=Vector(p);origin=inverse@(point+Vector((0,0,.25)))
        hit,co,_,_=ground.ray_cast(origin,normal,distance=2.)
        if not hit:raise RuntimeError('S24 native basal footprint extends beyond its ground mesh')
        world=ground.matrix_world@co;gaps.append(point.z-world.z);heights.append(world.z)
    if max(gaps)>.0005 or min(gaps)<-.007:raise RuntimeError('S24 planted footprint has a gap or excessive burial')
    record['actual_native_support']={'object':ground.name,'tested_basal_vertices':len(gaps),
        'surface_z_range':[min(heights),max(heights)],'gap_range_m':[min(gaps),max(gaps)],'mesh_raycast':True}

def _architecture(C,retired):
    white=_stucco('S24 warm pale exterior',(.61,.61,.56));trim=C.mat('S24 light facade frames',(.63,.65,.61),.75)
    grey=C.mat('S24 shaded small windows',(.24,.27,.26),.49,.08);louver=C.mat('S24 aged louver slats',(.40,.42,.39),.79,.05)
    recess=C.mat('S24 louver cavity',(.13,.16,.15),.88);aqua=C.mat('S24 restrained aqua pier',(.31,.44,.44),.83)
    boxes=_Boxes('S24 closed pale stepped facade')
    for name,wing in (('low',BUILDING['low_wing']),('tall',BUILDING['tall_wing'])):
        x0,x1=wing['x_bounds'];y0,y1=wing['y_bounds'];z0=BUILDING['base_z'];z1=wing['top_z']
        boxes.box(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(x1-x0,y1-y0,z1-z0),white)
        boxes.box(((x0+x1)/2,(y0+y1)/2,z1+.10),(x1-x0+.14,y1-y0+.14,.20),trim)
        for level in range(int((z1-3.1)/3.85)):
            z=3.8+3.85*level
            if z+1.2>z1-.5:continue
            count=max(2,int((x1-x0)/3.0));step=(x1-x0)/count
            for col in range(count):
                x=x0+(col+.5)*step;boxes.box((x,y0-.035,z),(1.28,.07,1.80),grey)
                for xx in (x-.67,x+.67):boxes.box((xx,y0-.079,z),(.06,.045,1.90),trim)
                for zz in (z-.94,z+.94):boxes.box((x,y0-.079,zz),(1.40,.045,.07),trim)
                boxes.box((x,y0-.09,z),(1.28,.045,.035),trim)
            boxes.box(((x0+x1)/2,y0-.09,z+1.55),(x1-x0,.18,.18),trim)
        boxes.box((x0+.12,y0-.10,(z0+z1)/2),(.24,.20,z1-z0),aqua if name=='low'else trim)
    facade=boxes.finish();low=_Boxes('S24 low office service frontage');front=57.445
    low.box((-3.05,front,1.04),(3.70,.09,1.34),recess)
    for x in (-4.88,-3.66,-2.44,-1.22):low.box((x,front-.07,1.04),(.055,.08,1.42),trim)
    for k in range(15):low.box((-3.05,front-.075,.41+k*.09),(3.70,.07,.032),louver)
    low.box((-7.55,front-.045,1.12),(1.35,.07,1.97),white)
    for x in (-8.25,-6.85):low.box((x,front-.09,1.12),(.06,.08,2.07),trim)
    low.box((-6.95,front-.13,1.02),(.035,.055,.15),grey)
    low.box((-5.77,front-.11,.97),(.11,.11,1.65),trim);low.box((-5.77,front-.18,1.34),(.13,.035,.22),grey)
    low.box((-5.40,front-.055,2.40),(9.15,.11,.16),trim)
    for x in (-4.3,-2.9):
        low.box((x,front-.08,2.17),(.035,.07,.40),trim);low.box((x+.14,front-.15,2.37),(.38,.17,.055),trim)
    lowobj=low.finish()
    return {'facade':facade.name,'closed_facade_solids':boxes.box_count,'low_service_detail':lowobj.name,
            'closed_low_service_solids':low.box_count,'existing_low_office_body_parapet_unchanged':True,
            'retired_right_tower_meshes':retired,'unseen_floorplan_depth_inferred':True,'new_interiors':False}

def _street_hardware(C):
    ivory=_stucco('S24 painted warm ivory supports',(.67,.62,.53),45,.002);dark=C.mat('S24 dark real signal housing',(.013,.015,.014),.61,.13)
    masts=_Boxes('S24 rectangular grounded supports');s=MAST
    masts.box((s['x'],s['y'],(s['base_z']+s['post_top'])/2),(s['post_width'],s['post_width'],s['post_top']-s['base_z']),ivory)
    masts.box((s['x'],s['y'],s['base_z']+.055),(.58,.58,.11),ivory)
    masts.box(((s['arm_left_x']+s['x'])/2,s['y'],s['arm_center_z']),(s['x']-s['arm_left_x'],.31,s['arm_thickness']),ivory)
    center=_on_y(SIGNAL['center_pixel_606'],SIGNAL['y']);sx,sy,sz=center;body_size=SIGNAL['housing_size'];masts.box(center,body_size,dark)
    post=SIGNAL['opposite_post_x'];ground=SIGNAL['post_ground_z'];armz=sz+.05
    masts.box((post,sy,(ground+armz)/2),(.19,.19,armz-ground),ivory);masts.box((post,sy,ground+.07),(.34,.34,.14),ivory)
    masts.box(((post+sx)/2,sy+.13,armz),(sx-post,.12,.12),ivory);masts.box((sx,sy+.14,sz),(.09,.25,.70),dark)
    r=RIGHT_LIGHT;a=r['root'];b=r['elbow'];c=r['tip']
    masts.box((a[0],a[1],(a[2]+b[2])/2),(r['post_width'],r['post_width'],b[2]-a[2]),ivory)
    masts.box((a[0],a[1],a[2]+.045),(.34,.34,.09),ivory);masts.beam(b,c,r['arm_width'],r['arm_width'],ivory)
    masts.box((c[0]+.035,c[1],c[2]),(.21,.24,.085),ivory)
    root=masts.finish();bevel=root.modifiers.new('Small painted metal corner radius','BEVEL');bevel.width=.008;bevel.segments=2
    red=C.mat('S24 observed red traffic lens',(.43,.010,.0025),.33,emission=.8)
    amber=C.mat('S24 dim secondary warm signal lens',(.32,.033,.002),.40,emission=.32);unlit=C.mat('S24 unlit bottom traffic lens',(.006,.019,.007),.59)
    lenses=[]
    for name,offset,material in [('red',.37,red),('dim_warm',0.,amber),('unlit',-.37,unlit)]:
        hood=C.cylinder('S24 signal '+name+' hood',(sx,sy-body_size[1]/2-.018,sz+offset),.115,.065,dark,24);hood.rotation_euler.x=math.pi/2
        lens=C.cylinder('S24 signal '+name+' lens',(sx,sy-body_size[1]/2-.055,sz+offset),.087,.018,material,24);lens.rotation_euler.x=math.pi/2;lenses.append(lens.name)
    return {'support_object':root.name,'signal_center_world':center,'housing_dimensions':body_size,'signal_lenses':lenses,
            'two_static_warm_regions_observed_no_timing_authored':True,'rectangular_post_beam':MAST,'right_light':RIGHT_LIGHT,
            'supports_reach_ground_or_closed_mast':True}

def _pavement(scene,objects):
    material=scene.objects['Sale sidewalk slab'].material_slots[0].material;clone=material.copy();clone.name='S24 source warm worn paving local copy'
    ramps=[n for n in clone.node_tree.nodes if n.type=='VALTORGB']
    if len(ramps)!=1:raise RuntimeError('S24 expected the reviewed concrete photo/tint shader')
    ramp=ramps[0];old=[tuple(e.color)for e in ramp.color_ramp.elements]
    ramp.color_ramp.elements[0].color=PAVEMENT['low'];ramp.color_ramp.elements[1].color=PAVEMENT['high'];changed=[]
    for obj in objects:
        for slot in obj.material_slots:
            if slot.material is material:slot.link='OBJECT';slot.material=clone;changed.append(obj.name)
    return {'original_material':material.name,'scoped_clone':clone.name,'old_ramp_colors':old,
            'new_ramp_colors':[PAVEMENT['low'],PAVEMENT['high']],'objects':changed,
            'images_coordinates_roughness_bump_preserved':True,'new_image_textures':False,
            'geometry_and_support_elevation_unchanged':True,'color_pending_native_daylight_and_dust_review':True}

def refine_reaction_world(frame,camera):
    """One fixed context candidate forS24; no FX states are changed."""
    frame=int(frame)
    if not FRAME_RANGE[0]<=frame<=FRAME_RANGE[1]:return {'schema':REVISION,'frame':frame,'applied':False,'status':'OUTSIDE_S24'}
    import bpy
    from mathutils import Vector
    from . import common as C
    from .reaction_context_refinement import camera_pose,camera_basis,project_native,CAMERA_REVISION
    scene=bpy.context.scene
    active=scene.objects.get('S24 rectangular grounded supports')
    if active is not None:
        r=json.loads(scene.get('s24_world_details_json','{}'))
        if active.get('s24_world_revision')==REVISION and r.get('schema')==REVISION and r.get('frame_zero_based')==frame:return r
        raise RuntimeError('Different or stale S24 context is already active')
    bpy.context.view_layer.update();pose=camera_pose(frame)
    if camera is not scene.camera or (camera.matrix_world.translation-Vector(pose['location'])).length>2e-4 or abs(camera.data.lens-pose['lens'])>2e-4:raise RuntimeError('Apply frozen S24 camera before world details')
    if camera.data.sensor_fit!='VERTICAL'or abs(camera.data.sensor_height-36)>1e-4:raise RuntimeError('S24 needs reviewed portrait sensor')
    direction=(camera.matrix_world.to_3x3()@Vector((0,0,-1))).normalized()
    if (direction-Vector(camera_basis(frame)['forward'])).length>2e-5:raise RuntimeError('S24 camera bearing differs')
    assets=Path(__file__).resolve().parents[1]/'assets'
    for file,expected in [('nature-palm-kit.glb',PALM_SHA256),('plane-tree.glb',TREE_SHA256)]:
        if hashlib.sha256((assets/file).read_bytes()).hexdigest()!=expected:raise RuntimeError('S24 tree source changed: '+file)
    roots=[]
    for spec in PALMS:
        matches=[o for o in scene.objects if o.type=='EMPTY'and o.get('pwa_geometry_recipe')==PWA_RECIPE and (o.matrix_world.translation-Vector(spec['old_root'])).length<.002]
        if len(matches)!=1:raise RuntimeError('S24 palm selection must match audited world root')
        roots.append(matches[0])
    tree=scene.objects.get('Sale final broadleaf tree beside hedge');tower=scene.objects.get('Sale reaction right light tower');grass=scene.objects.get('Sale reaction grass inset')
    if not tree or not tower or not grass:raise RuntimeError('Build existing city and distance context first')
    if (tree.matrix_world.translation-Vector(TREE['old_root'])).length>.002 or tree.get('asset_id')!='plane-tree':raise RuntimeError('S24 broadleaf identity changed')
    prefixes=('Sale street mast foot','Sale street mast upright','Sale street mast horizontal arm','Sale traffic signal','Sale signal circular lens')
    old_masts=[o for o in scene.objects if o.name.startswith(prefixes)and any(abs(o.matrix_world.translation.y-y)<.25 for y in (28.,51.))]
    old_right=[o for o in scene.objects if o.name.startswith(('Sale right sidewalk light','Sale right light angled arm','Sale right light head'))]
    old_windows=[o for o in scene.objects if o.name.startswith('Sale far intersection window')]
    blue=[o for o in scene.objects if o.name.startswith('City distance reaction_blue_midrise')];walk=[scene.objects.get('Sale sidewalk slab')]
    if any(o is None for o in walk)or len(old_masts)!=14 or len(old_right)!=3 or not blue:raise RuntimeError('S24 selectors differ from audited recipe')
    allowed=set(old_masts+old_right+old_windows+blue+walk+[grass])
    for root in roots+[tree,tower]:allowed.update(_subtree(root))
    protected={o.name:_identity(o)for o in scene.objects if o not in allowed};before=set(scene.objects);retired=[]
    for obj in old_masts+old_right+old_windows+[o for o in _subtree(tower)if o.type=='MESH']:
        obj.hide_render=True;retired.append(obj.name)
    old_corner=Vector(BUILDING['blue_old_front_left']);new_corner=Vector(BUILDING['blue_new_front_left']);blue_scale=BUILDING['blue_uniform_scale']
    for obj in blue:
        obj.location=new_corner+blue_scale*(obj.location-old_corner);obj.scale*=blue_scale;obj['s24_world_revision']=REVISION
    grass.location.z+=.004;ground=_Boxes('S24 garden parcel ground continuation')
    ground.box(((5.35+54.5)/2,(30.+205.)/2,-.178),(54.5-5.35,205.-30.,.644),grass.material_slots[0].material);groundobj=ground.finish()
    planters=_Boxes('S24 grounded far palm planters');pmat=_stucco('S24 pale concrete tree planters',(.48,.49,.45),45,.004)
    for s in PALMS[:2]:planters.box((s['root'][0],s['root'][1],.15),(1.60,1.60,.30),pmat)
    planterobj=planters.finish();bpy.context.view_layer.update();palm_receipts=[]
    for i,(root,spec)in enumerate(zip(roots,PALMS)):
        if spec['variety']=='PRY':
            for obj in _subtree(root):
                if obj.type=='MESH':obj.hide_render=True;retired.append(obj.name)
            root=C.palm(spec['root'],height=18.,yaw=spec['yaw'],variety='PRY');root.name='S24 source pinnate background palm'
        record=_refit_native_tree(root,spec,spec['variety']);_ground_receipt(record,planterobj if i<2 else grass if i==2 else groundobj)
        record['id']=spec['id'];record['source_crown_bbox_606']=spec['source_crown_bbox_606'];record['source_bbox_confidence']=spec['source_bbox_confidence'];palm_receipts.append(record)
    broadleaf=_refit_native_tree(tree,TREE,'plane-tree');_ground_receipt(broadleaf,groundobj)
    hardware=_street_hardware(C);architecture=_architecture(C,[o.name for o in _subtree(tower)if o.type=='MESH']);pavement=_pavement(scene,walk)
    bpy.context.view_layer.update()
    for name,identity in protected.items():
        obj=scene.objects.get(name)
        if obj is None or _identity(obj)!=identity:raise RuntimeError('S24 helper changed protected object: '+name)
    created=set(scene.objects)-before
    for obj in created:obj['s24_world_revision']=REVISION;obj['static_world']=True
    receipt={'schema':REVISION,'frame_zero_based':frame,'applied':True,'status':STATUS,'quality_pass':False,
             'source_module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'layout_sha256':LAYOUT_SHA256,
             'camera_revision':CAMERA_REVISION,'camera_not_modified':True,'reference_frames':SOURCES,
             'retired_for_this_shot_only':retired,'palms':palm_receipts,'broadleaf':broadleaf,'hardware':hardware,'architecture':architecture,'pavement':pavement,
             'garden_ground':{'object':groundobj.name,'surface_z':.144,'old_grass_raised_m':.004,'planter_object':planterobj.name,'planter_top_z':.30},
             'far_blue_uniform_layout':{'old_front_left':BUILDING['blue_old_front_left'],'new_front_left':BUILDING['blue_new_front_left'],'uniform_scale':BUILDING['blue_uniform_scale']},
             'support_projections':{k:{'world':p,'pixel_depth':project_native(p,frame),'physical_contact_pass':False}for k,p in SUPPORTS.items()},
             'support_world_coordinates_unchanged':True,'protected_existing_objects':len(protected),'new_objects':len(created),
             'actor_smoke_crash_debris_lights_world_compositor_not_modified':True,'geometry_static_in_world':True,
             'licensed_source_assets':{'nature-palm-kit':PALM_SHA256,'plane-tree':TREE_SHA256,'licenses':'CC0-1.0'},
             'no_reference_frame_texture':True,'no_AI_image_generation_used_by_this_correction':True,
             'limits':['Canaries534/558/609 and all89frames at24FPS remain required.',
                       'Native alpha silhouettes, reflected light and shadows are not certified by geometry bounds.',
                       'Native crown/branch shapes are retained; source-view residuals remain.',
                       'Hidden roots, bare bole length and unobserved architecture are inferences.',
                       'Local paving color is pending the same native daylight/dust conditions.',
                       'S19--23 are outside this hook; shared-world promotion needs continuity review.']}
    scene['s24_world_details_json']=json.dumps(receipt,sort_keys=True);return receipt
