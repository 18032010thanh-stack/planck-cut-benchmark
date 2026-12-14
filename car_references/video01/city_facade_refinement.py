"""S23 fixed-world exterior frontage and the two observed diagonal palms.

The source has fine light window grids, a raised teal base and two conspicuous
curved/diagonal trunks. The old office asset's coarse beige/glass facade and
out-of-frame near leaning palm cannot supply these silhouettes. A closed
native exterior cladding volume replaces that office's visible meshes only
in S23. Two licensed PWA instances retain their UVs/materials/crowns while
cloned trunks follow fixed garden-side curves. No interior or camera plane.
All dimensions/depths are scene-construction inferences, pending native QA.
"""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path


VERSION='V01_S23_R13_FIXED_WORLD_FACADE_REGISTRATION_01'
OFFICE_SHA256='d097adfb71480ac1d730a8eb02afe7368643e6453c056004b7aaa29ec723a33e'
APARTMENT_SHA256='34d3349f42b7f38dba31de58ff65a139bb7ed1ab9180783bff1b825b74a565e2'
PALM_SHA256='28175de1f330404e3c1875267f4685839d467badb1ae859f569a5a89947638df'
FRONT_A=(-22.007121355853958,-87.2943781696359,6.2)
FRONT_B=(-20.869164514707027,-53.400924457815464,6.2)
DEPTH_M=22.
TOP_Z=56.14
FASCIA_TOP_Z=8.35
FLOOR_M=3.8
WHITE_BAND_M=.80
PANE_TARGET_M=1.35
TEAL_STRIP_M=8.20
WALL={'x':-18.1,'y_min':-175.,'y_max':-22.5,'width':.35,'top_z':2.0}
CREAM_TOWER={'front_y':-173.,'x_min':-48.1974,'x_max':-19.1897,
             'depth_m':20.,'top_z':112.444,'window_base_z':6.8,'floor_m':3.8}
# Source exterior strip positions, expressed as fixed metre intervals on a
# closed Y-facing volume. They are never computed from a live render camera.
CREAM_WINDOW_STRIPS=(
 (-28.4936,-26.3898,'plain'),(-31.6710,-29.7765,'teal'),
 (-34.2624,-32.4313,'purple'),(-37.8735,-36.9483,'plain'),
 (-42.3763,-40.6622,'purple'),(-44.3332,-42.9000,'plain'),
 (-46.1400,-44.6000,'teal'),
)
GRID_REGISTRATION={'old_origin':(-27.,-205.,.14),'new_origin':(-34.,-500.,.14),
                   'axis_scale':(2.,1.5,1.3)}
PALMS=(
 {'name':'Source left arch','crown_native_height':20.,'curve':(
  (-19.2969978629,-160.,.14),(-19.2969978629,-160.,.3478829976),
  (-18.9241699638,-160.,5.1230184199),(-17.2044126034,-160.,11.3449101968),
  (-14.5598626429,-160.,17.4820543250),(-10.9332360387,-160.,21.8533765680),
  (-5.2429615095,-160.,24.5176064702)),
  'source_F515_visible_trunk_px':[(278,812),(272,742),(246,650),(206,558),(151,491),(64,448)]},
 {'name':'Source right diagonal','crown_native_height':20.,'curve':(
  (-19.7849689083,-160.,.14),(-19.7849689083,-160.,1.2357088210),
  (-24.8560767445,-160.,5.9243319033),(-29.9271845807,-160.,10.6129549856),
  (-33.7581100836,-160.,14.6608724501)),
  'source_F515_visible_trunk_px':[(285,799),(430,663),(484,605)]},
)


def _curve_at(curve, fraction):
    """Monotone-height, cubic horizontal axis; endpoints remain exact."""
    z0,z1=curve[0][2],curve[-1][2]
    z=z0+max(0.,min(1.,fraction))*(z1-z0)
    if z<=z0:return tuple(curve[0]),(0.,0.,1.)
    if z>=z1:return tuple(curve[-1]),(0.,0.,1.)
    i=next(i for i in range(len(curve)-1) if curve[i][2]<=z<=curve[i+1][2])
    a,b=curve[i:i+2];length=b[2]-a[2];u=(z-a[2])/length
    def slope(index,axis):
        if index in {0,len(curve)-1}:return 0.
        left=(curve[index][axis]-curve[index-1][axis])/(curve[index][2]-curve[index-1][2])
        right=(curve[index+1][axis]-curve[index][axis])/(curve[index+1][2]-curve[index][2])
        if left*right<=0:return 0.
        return 2.*left*right/(left+right)
    xy=[];derivative=[]
    for axis in (0,1):
        m0,m1=slope(i,axis),slope(i+1,axis)
        xy.append((2*u**3-3*u*u+1)*a[axis]+(u**3-2*u*u+u)*length*m0
                  +(-2*u**3+3*u*u)*b[axis]+(u**3-u*u)*length*m1)
        derivative.append(((6*u*u-6*u)*a[axis]+(3*u*u-4*u+1)*length*m0
                  +(-6*u*u+6*u)*b[axis]+(3*u*u-2*u)*length*m1)/length)
    tangent=(derivative[0],derivative[1],1.)
    norm=math.sqrt(sum(v*v for v in tangent))
    return (xy[0],xy[1],z),tuple(v/norm for v in tangent)


def frontage_layout():
    dx,dy=FRONT_B[0]-FRONT_A[0],FRONT_B[1]-FRONT_A[1]
    width=math.hypot(dx,dy);u=(dx/width,dy/width,0.);n=(u[1],-u[0],0.)
    return {'front_width_m':width,'front_axis':u,'outward_normal':n,
            'depth_m':DEPTH_M,'front_a':FRONT_A,'front_b':FRONT_B,
            'top_z':TOP_Z,'fascia_top_z':FASCIA_TOP_Z,'wall':WALL}


def _subtree(root):
    result=[root]
    for obj in result:result.extend(list(obj.children))
    return result


def _combined_mesh(name, vertices, faces, materials, indices):
    import bpy
    mesh=bpy.data.meshes.new(name+' mesh');mesh.from_pydata(vertices,[],faces);mesh.update()
    obj=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(obj)
    for material in materials:mesh.materials.append(material)
    for poly,index in zip(mesh.polygons,indices):poly.material_index=index
    obj['city_facade_refinement']=VERSION
    return obj


def _make_frontage():
    import bpy
    from mathutils import Vector
    from . import common as C
    layout=frontage_layout();u=Vector(layout['front_axis']);n=Vector(layout['outward_normal'])
    a=Vector(FRONT_A);b=Vector(FRONT_B);width=layout['front_width_m'];yaw=math.atan2(n.y,n.x)
    white=C.mat('S23 light exterior grid',(.55,.565,.555),.78)
    teal=C.mat('S23 observed muted blue teal',(.115,.205,.235),.84)
    pane_materials=[C.mat('S23 gray window variation %02d'%i,(.245+i*.014,.257+i*.014,.260+i*.014),.64,.035) for i in range(6)]
    centre=(a+b)*.5-n*(DEPTH_M*.5);centre.z=(FASCIA_TOP_Z+TOP_Z)*.5
    shell=C.box('S23 closed upper office cladding',centre,(DEPTH_M,width,TOP_Z-FASCIA_TOP_Z),white,rotation=yaw)
    basecentre=centre.copy();basecentre.z=(FRONT_A[2]+FASCIA_TOP_Z)*.5
    C.box('S23 raised teal base band',basecentre,(DEPTH_M+.03,width+.03,FASCIA_TOP_Z-FRONT_A[2]),teal,rotation=yaw)
    stripcentre=a+u*(TEAL_STRIP_M*.5)-n*.012;stripcentre.z=(FASCIA_TOP_Z+TOP_Z)*.5
    C.box('S23 far vertical teal edge',stripcentre,(.09,TEAL_STRIP_M,TOP_Z-FASCIA_TOP_Z),teal,rotation=yaw)
    vertices=[];faces=[];indices=[];cells=0
    for side,(origin,along,normal,length,start) in enumerate(((a,u,n,width,TEAL_STRIP_M),(b,-n,u,DEPTH_M,0.))):
        columns=max(1,round((length-start)/PANE_TARGET_M));step=(length-start)/columns
        z=FASCIA_TOP_Z;row=0
        while z<TOP_Z-.5:
            pane_z=z+WHITE_BAND_M;pane_h=min(FLOOR_M-WHITE_BAND_M-.08,TOP_Z-pane_z-.08)
            if pane_h<=.1:break
            for column in range(columns):
                left=start+column*step+.035;right=start+(column+1)*step-.035
                # Two source-sized lights per tall pane leave a fine native
                # midrail. Opaque gray surfaces do not invent an interior.
                for low,high in ((pane_z,pane_z+pane_h*.51-.018),(pane_z+pane_h*.51+.018,pane_z+pane_h)):
                    p0=origin+along*left+normal*.025;p1=origin+along*right+normal*.025
                    quad=[(p0.x,p0.y,low),(p1.x,p1.y,low),(p1.x,p1.y,high),(p0.x,p0.y,high)]
                    index=len(vertices);vertices.extend(quad);faces.append(tuple(range(index,index+4)))
                    indices.append((column*17+row*13+side*7)%len(pane_materials))
                cells+=1
            z+=FLOOR_M;row+=1
    windows=_combined_mesh('S23 fine native gray window grid',vertices,faces,pane_materials,indices)
    columns=[]
    for fraction in (.38,.97):
        point=a+u*(width*fraction)-n*.62;point.z=FRONT_A[2]*.5
        ob=C.box('S23 raised office front column',point,(1.10,1.02,FRONT_A[2]),white,rotation=yaw);columns.append(ob.name)
    point=b-n*8.-u*.62;point.z=FRONT_A[2]*.5
    columns.append(C.box('S23 raised office return column',point,(1.02,1.10,FRONT_A[2]),white,rotation=yaw).name)
    for obj in (shell,windows):obj['construction_inference']='Fixed R13 world registration: about34m frontage,22m depth,6.2m pilotis,3.8m floors; physical dimensions inferred'
    return {'layout':layout,'window_cells':cells,'native_window_quads':len(faces),
            'pane_columns_target_m':PANE_TARGET_M,'floor_spacing_m':FLOOR_M,
            'source_style':'Fine light grid and gray panes; no lit cells or visible interiors',
            'columns':columns,'source_asset_shell_meshes_superseded_only_in_S23':True}


def _make_cream_strip_tower():
    """A closed exterior with narrow vertical window/coloured-spandrel strips."""
    from . import common as C
    s=CREAM_TOWER;left,right=s['x_min'],s['x_max'];width=right-left;front=s['front_y']
    cream=C.mat('S23 cream vertical tower plaster',(.52,.50,.43),.83)
    trim=C.mat('S23 cream strip narrow frames',(.60,.60,.54),.76)
    glass=C.mat('S23 cream strip recessed grey glass',(.13,.16,.16),.53,.035)
    teal=C.mat('S23 cream tower turquoise spandrels',(.085,.255,.255),.78)
    purple=C.mat('S23 cream tower violet spandrels',(.070,.055,.16),.78)
    stone=C.mat('S23 cream tower warm podium belt',(.46,.34,.22),.84)
    mass=C.box('S23 closed cream strip tower',((left+right)/2,front-s['depth_m']/2,(.14+s['top_z'])/2),
               (width,s['depth_m'],s['top_z']-.14),cream)
    C.box('S23 cream tower podium edge',((left+right)/2,front+.08,6.4),(width+.12,.25,.60),stone)
    C.box('S23 cream tower left coloured edge',(right-.65,front+.025,(6.8+s['top_z'])/2),
          (1.30,.05,s['top_z']-6.8),teal)
    materials=[glass,teal,purple,trim];vertices=[];faces=[];indices=[];cells=0
    def quad(x0,x1,z0,z1,material):
        i=len(vertices);y=front+.045
        vertices.extend(((x0,y,z0),(x0,y,z1),(x1,y,z1),(x1,y,z0)))
        faces.append((i,i+1,i+2,i+3));indices.append(material)
    for x0,x1,kind in CREAM_WINDOW_STRIPS:
        low,high=min(x0,x1),max(x0,x1);z=s['window_base_z']
        while z+s['floor_m']<=s['top_z']+.001:
            band=1.12 if kind!='plain' else .40
            quad(low+.06,high-.06,z+.035,z+band,1 if kind=='teal' else 2 if kind=='purple' else 3)
            middle=(low+high)/2
            for a,b in ((low+.06,middle-.035),(middle+.035,high-.06)):
                if b>a:
                    quad(a,b,z+band+.055,z+s['floor_m']-.09,0)
            cells+=1;z+=s['floor_m']
    window=_combined_mesh('S23 native coloured vertical window strips',vertices,faces,materials,indices)
    mass['city_facade_refinement']=VERSION
    mass['construction_inference']='Grounded closed exterior, inferred width/depth; source vertical strip rhythm replaces coarse apartment panes'
    return {'world_layout':s,'window_strips_world_x_m':CREAM_WINDOW_STRIPS,
            'closed_volume':mass.name,'window_mesh':window.name,'floor_strip_cells':cells,
            'source_style':'Cream piers, narrow grey windows, repeated turquoise and violet spandrels',
            'source_apartment_visible_meshes_superseded_only_in_S23':True}


def _register_distant_grid(objects):
    """One fixed architectural placement; preserve the existing window mesh count."""
    from mathutils import Vector
    from . import common as C
    origin=Vector(GRID_REGISTRATION['old_origin']);target=Vector(GRID_REGISTRATION['new_origin'])
    scale=Vector(GRID_REGISTRATION['axis_scale'])
    before=[]
    for obj in objects:
        if obj.parent is not None or any(abs(v)>1e-8 for v in obj.rotation_euler):
            raise RuntimeError('Expected unparented, axis-aligned native distant grid parts')
        before.append({'name':obj.name,'location':list(obj.location),'scale':list(obj.scale)})
        delta=obj.location-origin
        obj.location=target+Vector(tuple(delta[i]*scale[i] for i in range(3)))
        obj.scale=tuple(obj.scale[i]*scale[i] for i in range(3))
        obj['S23_fixed_grid_registration']=VERSION
    soil=C.mat('S23 distant foundation mineral ground',(.20,.19,.15),.93)
    C.box('S23 distant grid physical foundation',(-34.,-500.,.015),(32.,24.,.25),soil)
    C.box('S23 garden fixed ground behind frontage',(-43.,-110.,.015),(44.2,170.,.25),soil)
    return {'fixed_transform':GRID_REGISTRATION,'before':before,
            'closed_mass_dimensions_m':[28.,18.,65.],
            'grounded_base_z_m':.14,'same_transform_all_S23_frames':True}


def _wall_material():
    """Source-like mineral wall with native water staining near its foot."""
    from . import common as C
    material=C.mat('S23 weathered cool grey boundary plaster',(.46,.50,.56),.91)
    nodes,links=material.node_tree.nodes,material.node_tree.links
    shader=nodes.get('Principled BSDF')
    geometry=nodes.new('ShaderNodeNewGeometry');separate=nodes.new('ShaderNodeSeparateXYZ')
    links.new(geometry.outputs['Position'],separate.inputs[0])
    height=nodes.new('ShaderNodeMapRange');height.clamp=True
    height.inputs['From Min'].default_value=.03;height.inputs['From Max'].default_value=.70
    height.inputs['To Min'].default_value=.50;height.inputs['To Max'].default_value=0.
    links.new(separate.outputs['Z'],height.inputs['Value'])
    stretch=nodes.new('ShaderNodeVectorMath');stretch.operation='MULTIPLY';stretch.inputs[1].default_value=(2.,3.,.4)
    links.new(geometry.outputs['Position'],stretch.inputs[0])
    noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=3.2;noise.inputs['Detail'].default_value=2.4
    links.new(stretch.outputs['Vector'],noise.inputs['Vector'])
    amount=nodes.new('ShaderNodeMath');amount.operation='MULTIPLY'
    links.new(height.outputs['Result'],amount.inputs[0]);links.new(noise.outputs['Fac'],amount.inputs[1])
    tint=nodes.new('ShaderNodeMixRGB');tint.blend_type='MIX'
    tint.inputs[1].default_value=(.46,.50,.56,1.);tint.inputs[2].default_value=(.17,.22,.24,1.)
    links.new(amount.outputs[0],tint.inputs[0]);links.new(tint.outputs['Color'],shader.inputs['Base Color'])
    bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.16;bump.inputs['Distance'].default_value=.004
    links.new(noise.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs['Normal'],shader.inputs['Normal'])
    return material


def _uv_hash(mesh):
    import numpy as np
    digest=hashlib.sha256()
    for layer in mesh.uv_layers:
        values=np.empty(len(layer.data)*2,dtype=np.float32);layer.data.foreach_get('uv',values)
        digest.update(layer.name.encode());digest.update(values.tobytes())
    return digest.hexdigest()


def _make_diagonal_palm(spec):
    import bpy
    from mathutils import Vector
    from . import common as C
    curve=spec['curve'];root_position=Vector(curve[0]);root=C.palm(root_position,height=spec['crown_native_height'],yaw=0.,variety='PWA')
    root.name='S23 '+spec['name'];root['city_facade_refinement']=VERSION
    bpy.context.view_layer.update();objects=list(root.children)
    trunks=[o for o in objects if o.name.startswith('PWA_Trunk')]
    if len(trunks)!=1:raise RuntimeError('Diagonal palm requires the original PWA trunk')
    trunk=trunks[0];original=[trunk.matrix_world@v.co-root_position for v in trunk.data.vertices]
    axis=( (min(v.x for v in original)+max(v.x for v in original))*.5,
           (min(v.y for v in original)+max(v.y for v in original))*.5 )
    # The native fan/skirt attachment is8.3m above its source root. Keep the
    # refined crown rigid; extend/bend only the cloned original bark shaft.
    attachment=8.3*float(root.scale.x);endpoint=Vector(curve[-1]);proof=[]
    for obj in objects:
        if obj.type!='MESH':continue
        old=obj.data;before_uv=_uv_hash(old);mesh=old.copy();mesh.name=old.name+' S23 fixed garden curve';obj.data=mesh
        inverse=obj.matrix_world.inverted()
        for vertex in mesh.vertices:
            q=obj.matrix_world@vertex.co-root_position
            if obj is trunk and q.z<attachment:
                centre,tangent=_curve_at(curve,q.z/attachment)
                tangent=Vector(tangent);normal=Vector((tangent.z,0.,-tangent.x)).normalized()
                world=Vector(centre)+normal*(q.x-axis[0])+Vector((0.,q.y-axis[1],0.))
            else:
                world=endpoint+Vector((q.x-axis[0],q.y-axis[1],q.z-attachment))
            vertex.co=inverse@world
        mesh.update()
        if obj is trunk and mesh.has_custom_normals:
            # Zero custom entries request Blender's computed normals after
            # the bend; the rigid foliage retains its original split normals.
            mesh.normals_split_custom_set([(0.,0.,0.)]*len(mesh.loops))
        after_uv=_uv_hash(mesh)
        if before_uv!=after_uv:raise RuntimeError('Garden palm deformation changed original UV coordinates')
        proof.append({'object':obj.name,'vertices':len(mesh.vertices),'faces':len(mesh.polygons),
                      'uv_sha256':after_uv,'uv_preserved':True,'material_slots_preserved':True,
                      'deformation':'source shaft bend' if obj is trunk else 'rigid crown translation'})
    root['fixed_trunk_curve_json']=json.dumps(curve)
    return {'root':root.name,'source_asset':'nature-palm-kit','source_sha256':PALM_SHA256,
            'curve_world_m':curve,'crown_native_height_m':spec['crown_native_height'],
            'original_crown_geometry_and_uv_retained':True,'parts':proof,
            'limits':'Depth and hidden root are inferred. Native crown size, bark and arc silhouette require GitHub QA.'}


def refine_city_facade(camera, frame):
    """Scope to S23; call after city/camera creation, before scene packing."""
    if not 500<=int(frame)<=533:
        return {'status':'SKIPPED_OUTSIDE_S23','frame':int(frame),'scene_mutated':False}
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    from . import common as C
    scene=bpy.context.scene
    if any(o.get('city_facade_refinement')==VERSION for o in scene.objects):
        raise RuntimeError('S23 facade refinement already applied')
    roots=[o for o in scene.objects if o.name.startswith('Sale departure white window-grid tower') and o.get('asset_id')=='office-tower']
    if len(roots)!=1:raise RuntimeError('Expected identified departure office source root')
    for asset,expected in [('office-tower',OFFICE_SHA256),('nature-palm-kit',PALM_SHA256),('korean-apartment-tower',APARTMENT_SHA256)]:
        entry=C._entry(asset)
        if entry['sha256']!=expected or hashlib.sha256((C.REPO/entry['path']).read_bytes()).hexdigest()!=expected:
            raise RuntimeError('S23 facade/palm source lock differs')
    wall=bpy.data.objects.get('Sale departure white boundary wall')
    if wall is None:raise RuntimeError('Expected the existing opposite boundary wall')
    retired=[o for o in _subtree(roots[0]) if o.type=='MESH']
    retired.extend(o for o in scene.objects if o.name=='Sale departure teal fascia' or o.name.startswith('Sale tower street columns'))
    apartments=[o for o in scene.objects if o.name.startswith('Sale departure distant vertical apartment tower') and o.get('asset_id')=='korean-apartment-tower']
    if len(apartments)!=1:raise RuntimeError('Expected the identified S23 background apartment root')
    apartment=apartments[0];apartment_objects=_subtree(apartment)
    retired.extend(obj for obj in apartment_objects if obj.type=='MESH')
    grid=[obj for obj in scene.objects if obj.name.startswith('City distance departure_grid ')]
    grid_bodies=[obj for obj in grid if obj.name=='City distance departure_grid closed mass']
    if len(grid_bodies)!=1 or len(grid)!=227:
        raise RuntimeError('Expected the original closed distant grid and its227 native parts')
    allowed=set(retired+[wall]+apartment_objects+grid);bpy.context.view_layer.update()
    preserved=[(o,tuple(v for row in o.matrix_world for v in row),o.hide_render) for o in scene.objects if o not in allowed]
    apartment_before={'location':list(apartment.location),'scale':list(apartment.scale)}
    apartment_depth={'source_root_transform_preserved':True,
        'before':apartment_before,'after':{'location':list(apartment.location),'scale':list(apartment.scale)},
        'purpose':'Replace only the coarse visible exterior with a fixed grounded cream-strip tower; no camera-centred scaling.',
        'source_sha256':APARTMENT_SHA256,'other_shots_changed':False}
    for obj in retired:obj.hide_render=True
    wall.location=(WALL['x'],(WALL['y_min']+WALL['y_max'])*.5,WALL['top_z']*.5)
    wall.dimensions=(WALL['width'],WALL['y_max']-WALL['y_min'],WALL['top_z'])
    wall['S23_crest_extent_refinement']=VERSION
    wall.data.materials.clear();wall.data.materials.append(_wall_material())
    facade=_make_frontage();cream=_make_cream_strip_tower()
    distant_grid=_register_distant_grid(grid)
    palms=[_make_diagonal_palm(spec) for spec in PALMS]
    bpy.context.view_layer.update()
    for obj,matrix,visibility in preserved:
        if tuple(v for row in obj.matrix_world for v in row)!=matrix or obj.hide_render!=visibility:
            raise RuntimeError('S23 facade refinement altered another existing scene object')
    anchors={'facade_far_bottom':FRONT_A,'facade_near_bottom':FRONT_B}
    for spec in PALMS:
        for i,point in enumerate(spec['curve']):anchors[spec['name']+' axis %02d'%i]=point
    projection={}
    for name,point in anchors.items():
        v=world_to_camera_view(scene,camera,Vector(point));projection[name]=[v.x*1080,(1-v.y)*1920,v.z]
    receipt={'schema':VERSION,'status':'CANDIDATE_PENDING_NATIVE_F515_F522_F530',
        'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'frame':int(frame),'source_office_root':roots[0].name,'source_office_sha256':OFFICE_SHA256,
        'superseded_visible_objects':[o.name for o in retired],'facade':facade,'palms':palms,
        'cream_strip_tower':cream,'distant_grid_registration':distant_grid,
        'boundary_wall_world':WALL,'background_apartment_depth':apartment_depth,
        'projected_anchors_px1080_and_camera_depth_m':projection,
        'unchanged_existing_object_count':len(preserved),'camera_and_main_vehicle_unchanged':True,
        'reference_images_or_ai_textures_used':False,'fixed_world_geometry':True,
        'limits':['Source pixel landmarks are observed; architecture dimensions, depth and concealed roots are inferred.',
                  'This exterior candidate changes only S23; the separate road material/full sidewalk casters are shared across the city.',
                  'Road/opposite-side ground registration and two-axis junction topology remain open; this is not a ground-world acceptance.',
                  'Wall crest and lower hidden palm shaft may retain source residuals under the current fixed road geometry.',
                  'A native still and moving camera comparison are required before visual acceptance.']}
    roots[0]['S23_exterior_refinement_json']=json.dumps(receipt,sort_keys=True)
    return receipt
