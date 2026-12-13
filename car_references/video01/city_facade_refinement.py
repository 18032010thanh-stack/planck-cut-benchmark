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


VERSION='V01_S23_FINE_FACADE_DIAGONAL_PALMS_R01'
OFFICE_SHA256='d097adfb71480ac1d730a8eb02afe7368643e6453c056004b7aaa29ec723a33e'
APARTMENT_SHA256='34d3349f42b7f38dba31de58ff65a139bb7ed1ab9180783bff1b825b74a565e2'
APARTMENT_DEPTH_SCALE=1.60
FIXED_F515_CAMERA=(2.65,3.45,2.30)
PALM_SHA256='28175de1f330404e3c1875267f4685839d467badb1ae859f569a5a89947638df'
FRONT_A=(-18.403796901744638,-46.39800137898932,7.5)
FRONT_B=(-19.86472614085948,-32.0323802665952,7.5)
DEPTH_M=22.
TOP_Z=56.14
FASCIA_TOP_Z=9.0
FLOOR_M=2.75
WHITE_BAND_M=.58
PANE_TARGET_M=.62
TEAL_STRIP_M=1.55
WALL={'x':-18.1,'y_min':-112.,'y_max':-22.5,'width':.35,'top_z':3.82}
PALMS=(
 {'name':'Source left arch','crown_native_height':20.,'curve':(
  (-19.147,-93.,.14),(-19.147,-93.,4.507),(-18.841,-93.,8.471),
  (-17.410,-93.,13.592),(-15.223,-93.,18.575),(-12.251,-93.,22.026),
  (-7.655,-93.,23.960)),
  'source_F515_visible_trunk_px':[(278,812),(272,742),(246,650),(206,558),(151,491),(64,448)]},
 {'name':'Source right diagonal','crown_native_height':20.,'curve':(
  (-19.560,-93.,.14),(-19.560,-93.,5.251),(-23.85,-93.,9.20),
  (-28.275,-93.,13.297),(-31.645,-93.,16.839)),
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
    for obj in (shell,windows):obj['construction_inference']='Source exterior proportions fitted under frozen S23 camera; physical dimensions not measured'
    return {'layout':layout,'window_cells':cells,'native_window_quads':len(faces),
            'pane_columns_target_m':PANE_TARGET_M,'floor_spacing_m':FLOOR_M,
            'source_style':'Fine light grid and gray panes; no lit cells or visible interiors',
            'columns':columns,'source_asset_shell_meshes_superseded_only_in_S23':True}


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
    allowed=set(retired+[wall]+apartment_objects);bpy.context.view_layer.update()
    preserved=[(o,tuple(v for row in o.matrix_world for v in row),o.hide_render) for o in scene.objects if o not in allowed]
    apartment_before={'location':list(apartment.location),'scale':list(apartment.scale)}
    centre=Vector(FIXED_F515_CAMERA)
    apartment.location=centre+(apartment.location-centre)*APARTMENT_DEPTH_SCALE
    apartment.scale=tuple(v*APARTMENT_DEPTH_SCALE for v in apartment.scale)
    apartment['S23_inferred_depth_refinement']=VERSION
    apartment_depth={'uniform_factor':APARTMENT_DEPTH_SCALE,'fixed_camera_centre':FIXED_F515_CAMERA,
        'before':apartment_before,'after':{'location':list(apartment.location),'scale':list(apartment.scale)},
        'purpose':'Move the previously inferred background behind the observed diagonal palm, preserving F515 projection.',
        'foundation':'The concealed base extends slightly below road; no floating base or disabled occlusion.',
        'source_sha256':APARTMENT_SHA256,'other_shots_changed':False}
    for obj in retired:obj.hide_render=True
    wall.location=(WALL['x'],(WALL['y_min']+WALL['y_max'])*.5,WALL['top_z']*.5)
    wall.dimensions=(WALL['width'],WALL['y_max']-WALL['y_min'],WALL['top_z'])
    wall['S23_crest_extent_refinement']=VERSION
    facade=_make_frontage();palms=[_make_diagonal_palm(spec) for spec in PALMS]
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
        'boundary_wall_world':WALL,'background_apartment_depth':apartment_depth,
        'projected_anchors_px1080_and_camera_depth_m':projection,
        'unchanged_existing_object_count':len(preserved),'camera_and_main_vehicle_unchanged':True,
        'reference_images_or_ai_textures_used':False,'fixed_world_geometry':True,
        'limits':['Source pixel landmarks are observed; architecture dimensions, depth and concealed roots are inferred.',
                  'Only S23 is changed; other sale/reaction shots remain untouched.',
                  'A native still and moving camera comparison are required before visual acceptance.']}
    roots[0]['S23_exterior_refinement_json']=json.dumps(receipt,sort_keys=True)
    return receipt
