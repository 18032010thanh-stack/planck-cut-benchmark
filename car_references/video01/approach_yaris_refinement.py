"""CC-BY compact approach candidate, preserving the frozen S23 ground path.

The author mesh supplies the observed three-door silhouette, narrow lamps and
large low intake.  Only rigid normalization, a common world scale, four exact
wheel partitions and bounded paint/glass shading are changed. Native R08 F530
proved import, packed maps, wheel partitions and save/reopen. The R02 material
correction remains a candidate until actual F515/F530 and motion comparison.
No reference-image pixels enter this asset.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re

from .approach_car_refinement import _sample, _subtree, _mesh_proof


VERSION = 'V01_APPROACH_YARIS_MATERIAL_R02'
ASSET_ID = 'approaching-yaris-2020'
GZIP_SHA256 = '3e196d3a273c97acc9ba65bf40cf642c51e9222f4166fe155a89ea13f0879727'
SOURCE_GLB_SHA256 = 'b32117a9b048e80186cf9ebc55f90d0be2ba92dd7ccc96037ab5da91f88c550f'
AUTHOR = 'DisneyCars (https://sketchfab.com/supercarmodels)'
SOURCE_PAGE = 'https://sketchfab.com/3d-models/2020-toyota-gr-yaris-44cb958908b94aa5aad0d856994f35a3'
PUBLISHER_PAGE = 'https://alacars.net/lisanslar'
SOURCE_URL = 'https://alacars.net/assets/vehicles/v2-toyota-yaris.glb.gz'
PREPARED_PATH = 'car_references/assets/prepared/approaching-yaris-2020.glb'
SOURCE_ORIGIN = (-74.98061767306811, 38.334750175476074, .0004689319622417365)
SOURCE_BOUNDS = ((-78.79826699012796,30.640100479125977,.0004689319622417365),
                 (-71.16296835600826,46.02939987182617,5.521548730589908))
NORMALIZATION_SCALE = .25959596327659984
NOMINAL_DIMENSIONS_M = (1.9820927038288085,3.995,1.4332500286517247)
# Inference under the already frozen S23 camera, not an actual vehicle size.
UNIFORM_SCALE = 1.1766843932616924
# The two licensed atlases have different baked paint values: the separate
# bonnet is nearly white, while the body panels contain gray baked shading.
# Fixed material-space factors normalize both towards the observed charcoal;
# these are not per-camera or per-frame masks. R08's .30/.32/.34 was silver.
PAINT_MULTIPLIERS_LINEAR = {
    'Bonnetunrefunblend1Mtl': (.035,.050,.075,1.),
    'Intbodyunrefunblendbodyunrefunblend1Mtl': (.090,.110,.140,1.),
}
PAINT_ROUGHNESS = .34
PAINT_COAT_WEIGHT = .12
CABIN_TRANSMISSION_TINT = (.055,.075,.105,1.)
CABIN_REFLECTION_ROUGHNESS = .15
DRL_EMISSION_STRENGTH = 3.0
# Existing white light-guide strips in the author's image2 atlas, in its
# top-left pixel convention. Their licensed texture supplies the final fine
# luminance gate; the broad reflectors, badges and lower fog lamps stay dark.
DRL_ATLAS_PATHS = (
    (2.0, ((381,109),(382,141),(381,160),(378,171),(373,180),
           (366,189),(355,198),(343,207),(331,215),(320,221))),
    (2.4, ((373,194),(374,219),(375,248),(375,268),(372,282),
           (366,291),(355,300),(342,308),(329,314),(316,318))),
    (3.6, ((366,296),(366,325),(365,350),(363,369),(355,384),
           (343,393),(324,398),(307,402))),
)
DRL_BRIGHTNESS_RANGE_LINEAR = (.42,.80)
WHEEL_MATERIAL = 'Whbodyunrefunblend1004bodyunrefunblend10041Mtl'
WHEELS = {
    'rear_left': {'centre':(.770015474815226,1.3927332223516578,.30394973271815606),
                  'radius':.30394973271815606,'faces':861,'vertices':1568},
    'front_left':{'centre':(.7702087041430832,-1.173400558913626,.3040463473820843),
                  'radius':.3032734300706586,'faces':866,'vertices':1575},
    'rear_right':{'centre':(-.7699739608685129,1.3927332223516578,.30394973271815606),
                  'radius':.30394973271815606,'faces':863,'vertices':1570},
    'front_right':{'centre':(-.7701671901963701,-1.173400558913626,.3040463473820843),
                  'radius':.3032734300706586,'faces':866,'vertices':1575},
}


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _source_name(name):
    return re.sub(r'\.\d{3}$','',name)


def _wheel_world(name,frame):
    x,y,yaw=_sample(frame);px,py,pz=WHEELS[name]['centre']
    c,s=math.cos(yaw),math.sin(yaw)
    return (x+UNIFORM_SCALE*(c*px-s*py),y+UNIFORM_SCALE*(s*px+c*py),UNIFORM_SCALE*pz)


def approach_state(frame):
    """Absolute-frame rigid pose and source-tire arc-length phases."""
    frame=float(frame)
    if not 500<=frame<=533:return None
    x,y,yaw=_sample(frame)
    before=_sample(max(500.,frame-.02));after=_sample(min(533.,frame+.02))
    heading=math.atan2(after[0]-before[0],-(after[1]-before[1]))
    steer=max(-.22,min(.22,(heading-yaw+math.pi)%math.tau-math.pi))
    steps=max(1,int(math.ceil((frame-500)*8)))
    times=[500+(frame-500)*i/steps for i in range(steps+1)]
    wheels={}
    for name,spec in WHEELS.items():
        points=[_wheel_world(name,t) for t in times]
        distance=sum(math.dist(a,b) for a,b in zip(points,points[1:]))
        wheels[name]={'centre_world_m':list(points[-1]),'travel_m':distance,
            'roll_about_car_positive_x_radians':distance/(spec['radius']*UNIFORM_SCALE),
            'steer_about_car_z_radians':steer if name.startswith('front') else 0.}
    return {'frame':frame,'location_m':[x,y,0.],'yaw_radians':yaw,
        'uniform_scale':UNIFORM_SCALE,'wheels':wheels,
        'nominal_dimensions_m':list(NOMINAL_DIMENSIONS_M),
        'fitted_dimensions_m':[v*UNIFORM_SCALE for v in NOMINAL_DIMENSIONS_M],
        'frame_range':[500,533],'existing_ground_path_unchanged':True,
        'status':'CANDIDATE_PENDING_NATIVE_IMPORT_F515_F530_AND_MOTION_QA'}


def _world_points(objects):
    import numpy as np
    result=[]
    for obj in objects:
        if obj.type!='MESH':continue
        points=np.empty(len(obj.data.vertices)*3,dtype=np.float32)
        obj.data.vertices.foreach_get('co',points)
        matrix=np.asarray(obj.matrix_world,dtype=float)
        result.append(points.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3])
    return np.concatenate(result)


def _verify_prepared(repo):
    path=repo/PREPARED_PATH
    proof_path=Path(str(path)+'.conversion.json')
    proof=json.loads(proof_path.read_text())
    converter=repo/'car_references/infra/prepare_approach_yaris.py'
    decoder=repo/'shared/tools/decode_glb.cjs'
    if (proof.get('schema')!='V01_APPROACH_YARIS_CODEC_R01'
        or proof.get('input_sha256')!=GZIP_SHA256
        or proof.get('source_glb_sha256')!=SOURCE_GLB_SHA256
        or proof.get('output_sha256')!=_sha(path)
        or proof.get('converter_sha256')!=_sha(converter)
        or proof.get('upstream_decoder_sha256')!=_sha(decoder)):
        raise RuntimeError('Yaris prepared source/converter/receipt provenance mismatch')
    counts=proof.get('counts_preserved',{})
    if (counts.get('meshes'),counts.get('position_elements'),counts.get('index_elements'),
        counts.get('materials'),counts.get('images'))!=(8,19542,37686,7,7):
        raise RuntimeError('Yaris codec source counts differ from inspected derivative')
    images=proof.get('image_conversions',[])
    if len(images)!=7 or not all(item.get('exact_decoded_pixel_roundtrip') for item in images):
        raise RuntimeError('Yaris requires seven exact WebP/PNG decoded-pixel proofs')
    return path,proof


def _split_wheels(wheel,root):
    """Copy exact triangles/UV/corner normals into four rigid axle partitions."""
    import bpy
    import numpy as np
    from mathutils import Matrix,Vector
    mesh=wheel.data;mesh.update()
    if len(mesh.polygons)!=3456 or len(mesh.vertices)!=6288:
        raise RuntimeError('Yaris native wheel geometry differs from source mesh7')
    original_matrix=wheel.matrix_world.copy()
    source_points=np.array([tuple(v.co) for v in mesh.vertices],dtype=float)
    canonical=np.array([tuple(original_matrix@v.co) for v in mesh.vertices])
    source_normals=[tuple(n.vector) for n in mesh.corner_normals]
    if len(source_normals)!=len(mesh.loops):
        raise RuntimeError('Yaris wheel corner normals unavailable')
    parts={name:[] for name in WHEELS}
    for poly in mesh.polygons:
        keys={('front' if canonical[i,1]<0 else 'rear')+'_'+
              ('left' if canonical[i,0]>0 else 'right') for i in poly.vertices}
        if len(keys)!=1 or len(poly.vertices)!=3:
            raise RuntimeError('Source wheel triangle crosses a fixed axle partition')
        parts[next(iter(keys))].append(poly)
    created=[];records=[]
    for name,polygons in parts.items():
        spec=WHEELS[name]
        used=sorted({i for poly in polygons for i in poly.vertices})
        if (len(polygons),len(used))!=(spec['faces'],spec['vertices']):
            raise RuntimeError('Yaris '+name+' partition differs from numeric source contract')
        bbox=canonical[used];centre=(bbox.min(0)+bbox.max(0))*.5
        if np.max(np.abs(centre-np.asarray(spec['centre'])))>.0001:
            raise RuntimeError('Yaris native wheel centre differs from source-space normalization')
        lookup={old:new for new,old in enumerate(used)}
        data=bpy.data.meshes.new('Yaris exact source '+name+' wheel triangles')
        data.from_pydata(source_points[used].tolist(),[],
                         [[lookup[i] for i in poly.vertices] for poly in polygons])
        for material in mesh.materials:data.materials.append(material)
        loop_ids=[i for poly in polygons for i in poly.loop_indices]
        for target,source in zip(data.polygons,polygons):
            target.material_index=source.material_index
            target.use_smooth=source.use_smooth
        for uv in mesh.uv_layers:
            target=data.uv_layers.new(name=uv.name)
            for new,old in enumerate(loop_ids):target.data[new].uv=uv.data[old].uv
        if mesh.uv_layers.active:
            data.uv_layers.active_index=mesh.uv_layers.active_index
        assigned_normals=[source_normals[i] for i in loop_ids]
        data.normals_split_custom_set(assigned_normals)
        data.update()
        copied=np.array([tuple(v.co) for v in data.vertices])
        if not np.array_equal(copied,source_points[used]):
            raise RuntimeError('Yaris wheel split changed source positions')
        uv_error=0.
        for old_layer,new_layer in zip(mesh.uv_layers,data.uv_layers):
            old=np.array([tuple(old_layer.data[i].uv) for i in loop_ids])
            new=np.array([tuple(uv.uv) for uv in new_layer.data])
            uv_error=max(uv_error,float(np.max(np.abs(old-new))))
        if uv_error!=0.:raise RuntimeError('Yaris wheel split changed a source UV')
        normal_error=float(np.max(np.linalg.norm(
            np.array([tuple(n.vector) for n in data.corner_normals])-np.array(assigned_normals),axis=1)))
        if normal_error>.003:
            raise RuntimeError('Yaris wheel custom corner normals changed after exact partition')
        pivot=bpy.data.objects.new('Yaris '+name+' source axle',None)
        bpy.context.collection.objects.link(pivot);pivot.parent=root
        pivot.location=Vector(spec['centre'])
        obj=bpy.data.objects.new('Yaris '+name+' original wheel',data)
        bpy.context.collection.objects.link(obj);obj.parent=pivot
        # Put the copied local mesh under its new pivot without baking or
        # distorting the source transforms. Pivot is currently unrotated.
        obj.matrix_basis=Matrix.Translation(-Vector(spec['centre']))@original_matrix
        created.extend([pivot,obj])
        records.append({'id':name,'pivot':pivot.name,'mesh_object':obj.name,
            'source_faces':len(polygons),'source_vertices':len(used),
            'canonical_centre_m':centre.tolist(),'source_radius_m':spec['radius'],
            'positions_exact':True,'uv_max_absolute_error':uv_error,
            'corner_normal_max_vector_error':normal_error,
            'source_loop_indices_sha256':hashlib.sha256(np.asarray(loop_ids,dtype='<u4').tobytes()).hexdigest()})
    bpy.data.objects.remove(wheel,do_unlink=True)
    if mesh.users==0:bpy.data.meshes.remove(mesh)
    return created,records


def _drl_mask_values():
    """Small derived region mask from licensed atlas features, not film pixels."""
    import numpy as np
    yy,xx=np.mgrid[40:417,282:394]
    points=np.stack((xx+.5,yy+.5),axis=-1).astype(np.float64)
    region=np.zeros(xx.shape,dtype=np.float64)
    for radius,path in DRL_ATLAS_PATHS:
        distance=np.full(xx.shape,np.inf)
        for start,end in zip(path,path[1:]):
            start=np.asarray(start,dtype=float);delta=np.asarray(end,dtype=float)-start
            t=np.clip(np.sum((points-start)*delta,axis=-1)/np.dot(delta,delta),0.,1.)
            nearest=start+t[...,None]*delta
            distance=np.minimum(distance,np.linalg.norm(points-nearest,axis=-1))
        region=np.maximum(region,np.clip((radius+.60-distance)/1.20,0.,1.))
    values=np.zeros((1024,1024),dtype=np.float32)
    values[40:417,282:394]=region.astype(np.float32)
    return values


def _source_drl_material(objects,body_material):
    """Use existing headlamp triangles/UVs; only the author's guide strips emit."""
    import bpy
    import numpy as np
    values=_drl_mask_values()
    mask_name='Yaris licensed atlas DRL region R02'
    image=bpy.data.images.get(mask_name)
    mask_sha=hashlib.sha256(values.astype('<f4').tobytes()).hexdigest()
    if image is None:
        image=bpy.data.images.new(mask_name,width=1024,height=1024,alpha=False,float_buffer=False)
        image.colorspace_settings.name='Non-Color'
        # Image.pixels starts at the bottom; atlas paths above start at the top.
        rgba=np.ones((1024,1024,4),dtype=np.float32)
        rgba[:,:,:3]=np.flipud(values)[:,:,None]
        image.pixels.foreach_set(rgba.ravel())
        image.update();image.pack()
        image['licensed_atlas_region_sha256']=mask_sha
        image['source_asset_id']=ASSET_ID
        image['source_pixels_from_reference_video']=False
    elif image.get('licensed_atlas_region_sha256')!=mask_sha:
        raise RuntimeError('Yaris DRL region cache differs from the locked source-atlas paths')
    drl=body_material.copy();drl.name='Yaris existing source DRL guides only'
    nodes,links=drl.node_tree.nodes,drl.node_tree.links
    shaders=[n for n in nodes if n.type=='BSDF_PRINCIPLED']
    if len(shaders)!=1:raise RuntimeError('Expected one source Yaris DRL Principled shader')
    shader=shaders[0]
    color=shader.inputs['Base Color'].links[0].from_socket
    for socket_name in ('Emission Color','Emission Strength'):
        for link in list(shader.inputs[socket_name].links):links.remove(link)
    shader.inputs['Emission Color'].default_value=(.93,.97,1.,1.)
    source_brightness=nodes.new('ShaderNodeRGBToBW')
    source_brightness.label='Only bright existing source light-guide texels'
    links.new(color,source_brightness.inputs[0])
    gate=nodes.new('ShaderNodeMapRange');gate.clamp=True
    gate.inputs['From Min'].default_value=DRL_BRIGHTNESS_RANGE_LINEAR[0]
    gate.inputs['From Max'].default_value=DRL_BRIGHTNESS_RANGE_LINEAR[1]
    gate.inputs['To Min'].default_value=0.;gate.inputs['To Max'].default_value=1.
    links.new(source_brightness.outputs[0],gate.inputs['Value'])
    mask=nodes.new('ShaderNodeTexImage');mask.image=image;mask.interpolation='Linear';mask.extension='EXTEND'
    mask.label='Derived region of licensed atlas light guides; no film pixels'
    uv=nodes.new('ShaderNodeTexCoord');links.new(uv.outputs['UV'],mask.inputs['Vector'])
    multiply=nodes.new('ShaderNodeMath');multiply.operation='MULTIPLY'
    links.new(mask.outputs['Color'],multiply.inputs[0]);links.new(gate.outputs['Result'],multiply.inputs[1])
    strength=nodes.new('ShaderNodeMath');strength.operation='MULTIPLY';strength.inputs[1].default_value=DRL_EMISSION_STRENGTH
    links.new(multiply.outputs[0],strength.inputs[0]);links.new(strength.outputs[0],shader.inputs['Emission Strength'])
    counts={'left':0,'right':0};selected=[]
    for obj in objects:
        if obj.type!='MESH' or body_material not in list(obj.data.materials):continue
        source_index=list(obj.data.materials).index(body_material)
        uv_layer=obj.data.uv_layers.active
        if uv_layer is None:raise RuntimeError('Yaris headlamp source UVs are required')
        faces=[]
        for poly in obj.data.polygons:
            if poly.material_index!=source_index:continue
            points=[obj.matrix_world@obj.data.vertices[i].co for i in poly.vertices]
            pixels=[(uv_layer.data[i].uv.x*1024,(1-uv_layer.data[i].uv.y)*1024)for i in poly.loop_indices]
            if (max(p.y for p in points)<-1.25 and min(p.z for p in points)>.60
                and max(p.z for p in points)<.90 and min(u[0] for u in pixels)>280
                and max(u[0] for u in pixels)<394 and min(u[1] for u in pixels)>39
                and max(u[1] for u in pixels)<417):
                faces.append(poly)
                counts['left' if sum(p.x for p in points)>0 else 'right']+=1
        if faces:
            index=len(obj.data.materials);obj.data.materials.append(drl)
            for poly in faces:poly.material_index=index
            selected.append({'object':obj.name,'source_headlamp_triangles':len(faces)})
    if counts!={'left':104,'right':104}:
        raise RuntimeError('Yaris source headlamp DRL material partition differs from the 208-triangle atlas audit')
    return {'source':'Intbody original headlamp atlas and source triangles',
        'change':'Existing white guide strips only emit; reflectors and optical covers are not emissive',
        'source_headlamp_triangles':208,'sides':counts,'objects':selected,
        'atlas_region_float_sha256':mask_sha,'atlas_region_nonzero_pixels':int(np.count_nonzero(values)),
        'atlas_region_paths_top_left_px':DRL_ATLAS_PATHS,
        'licensed_texture_luminance_gate_linear':list(DRL_BRIGHTNESS_RANGE_LINEAR),
        'emission_strength_upper_bound':DRL_EMISSION_STRENGTH,
        'geometry_uv_and_normals_unchanged':True,'reference_pixels_used':False,
        'status':'CANDIDATE_PENDING_NATIVE_F515_F530'}


def _material_candidates(objects):
    """Retain author atlases; recolor only their visible paint region."""
    from .vehicle import _thin_glass
    materials={slot.material for obj in objects if obj.type=='MESH'
               for slot in obj.material_slots if slot.material}
    records=[];body_material=None
    for material in sorted(materials,key=lambda value:value.name):
        name=_source_name(material.name)
        if name=='Glass1Mtl':
            clear=material.copy();clear.name='Yaris original optical covers clear glass'
            _thin_glass(clear,(.985,.99,1.,1.))
            _thin_glass(material,CABIN_TRANSMISSION_TINT)
            reflections=[n for n in material.node_tree.nodes if n.type=='BSDF_PRINCIPLED']
            if len(reflections)!=1:raise RuntimeError('Yaris cabin thin glass must retain one reflection lobe')
            reflections[0].inputs['Roughness'].default_value=CABIN_REFLECTION_ROUGHNESS
            counts={'front_optics':0,'rear_optics':0,'cabin_windows':0}
            for obj in objects:
                if obj.type!='MESH' or material not in list(obj.data.materials):continue
                source_index=list(obj.data.materials).index(material)
                clear_index=len(obj.data.materials);obj.data.materials.append(clear)
                for poly in obj.data.polygons:
                    if poly.material_index!=source_index:continue
                    points=[obj.matrix_world@obj.data.vertices[i].co for i in poly.vertices]
                    if max(p.y for p in points)<-1.25 and max(p.z for p in points)<.90:
                        component='front_optics'
                    elif min(p.y for p in points)>1.40 and max(p.z for p in points)<1.05:
                        component='rear_optics'
                    else:component='cabin_windows'
                    counts[component]+=1
                    if component!='cabin_windows':poly.material_index=clear_index
            if counts!={'front_optics':105,'rear_optics':414,'cabin_windows':57}:
                raise RuntimeError('Yaris clear optical covers/window partition differs from source islands')
            records.append({'source':name,'change':'symmetric thin-sheet dark cool cabin glass; clear optics unchanged',
                'reason':'Original alpha-blend glass omitted metallicFactor, whose glTF default is one.',
                'cabin_transmission_tint_linear':list(CABIN_TRANSMISSION_TINT),
                'cabin_reflection_roughness':CABIN_REFLECTION_ROUGHNESS,
                'clear_optical_cover_tint_linear':[.985,.99,1.,1.],
                'clear_optical_cover_roughness':.055,
                'source_geometry_preserved':True,'source_glass_face_partition':counts,
                'headlamp_and_tail_covers':'separate untinted clear sheet on original lens triangles'})
            continue
        if name not in {'Bonnetunrefunblend1Mtl','Intbodyunrefunblendbodyunrefunblend1Mtl'}:
            continue
        nodes,links=material.node_tree.nodes,material.node_tree.links
        shaders=[n for n in nodes if n.type=='BSDF_PRINCIPLED']
        if len(shaders)!=1 or len(shaders[0].inputs['Base Color'].links)!=1:
            raise RuntimeError('Yaris paint must retain its one source atlas-to-Principled chain')
        shader=shaders[0];link=shader.inputs['Base Color'].links[0];source=link.from_socket
        if name.startswith('Intbody'):body_material=material
        source_roughness=float(shader.inputs['Roughness'].default_value)
        links.remove(link)
        luminance=nodes.new('ShaderNodeRGBToBW');links.new(source,luminance.inputs[0])
        # Bright source paint is recolored, while low-value grille, window,
        # carbon and trim texels retain their source values.
        ramp=nodes.new('ShaderNodeMapRange');ramp.clamp=True
        ramp.inputs['From Min'].default_value=.08;ramp.inputs['From Max'].default_value=.30
        ramp.inputs['To Min'].default_value=0.;ramp.inputs['To Max'].default_value=1.
        links.new(luminance.outputs[0],ramp.inputs['Value'])
        mask=ramp.outputs['Result']
        if name.startswith('Intbody'):
            uv=nodes.new('ShaderNodeTexCoord');sep=nodes.new('ShaderNodeSeparateXYZ')
            links.new(uv.outputs['UV'],sep.inputs[0])
            lower=nodes.new('ShaderNodeMath');lower.operation='LESS_THAN'
            # Blender UV v=1-image_row. The source body-panel atlas starts
            # below image row420/1024; the upper lamps/logos/interior stay.
            lower.inputs[1].default_value=1-420/1024
            links.new(sep.outputs['Y'],lower.inputs[0])
            both=nodes.new('ShaderNodeMath');both.operation='MULTIPLY'
            links.new(mask,both.inputs[0]);links.new(lower.outputs[0],both.inputs[1])
            mask=both.outputs[0]
        color=nodes.new('ShaderNodeMixRGB');color.blend_type='MULTIPLY'
        links.new(mask,color.inputs[0]);links.new(source,color.inputs[1])
        multiplier=PAINT_MULTIPLIERS_LINEAR[name]
        color.inputs[2].default_value=multiplier
        links.new(color.outputs[0],shader.inputs['Base Color'])
        # Only the same paint mask gains a mild metallic/clear-coat response;
        # the atlas' interior and lamp region is not globally polished.
        metal=nodes.new('ShaderNodeMath');metal.operation='MULTIPLY';metal.inputs[1].default_value=.15
        links.new(mask,metal.inputs[0]);links.new(metal.outputs[0],shader.inputs['Metallic'])
        if 'Coat Weight' in shader.inputs:
            coat=nodes.new('ShaderNodeMath');coat.operation='MULTIPLY';coat.inputs[1].default_value=PAINT_COAT_WEIGHT
            links.new(mask,coat.inputs[0]);links.new(coat.outputs[0],shader.inputs['Coat Weight'])
        if shader.inputs['Roughness'].links:
            raise RuntimeError('Yaris source paint roughness unexpectedly gained a texture')
        rough_delta=nodes.new('ShaderNodeMath');rough_delta.operation='MULTIPLY'
        rough_delta.inputs[1].default_value=PAINT_ROUGHNESS-source_roughness
        links.new(mask,rough_delta.inputs[0])
        rough=nodes.new('ShaderNodeMath');rough.operation='ADD';rough.inputs[1].default_value=source_roughness
        links.new(rough_delta.outputs[0],rough.inputs[0]);links.new(rough.outputs[0],shader.inputs['Roughness'])
        records.append({'source':name,'change':'source atlas paint tint only',
            'linear_rgb_multiplier':list(multiplier[:3]),
            'paint_only_roughness':PAINT_ROUGHNESS,'paint_only_coat_weight':PAINT_COAT_WEIGHT,
            'unmasked_source_roughness_preserved':source_roughness,
            'preserved_source_uv_and_images':True,'headlamp_atlas_region_excluded':name.startswith('Intbody'),
            'native_material_appearance_pending':True})
    if len(records)!=3 or body_material is None:
        raise RuntimeError('Expected exactly glass, hood and shared body material adaptations')
    records.append(_source_drl_material(objects,body_material))
    return records


def refine_approaching_car(camera,frame):
    """Replacement for the current helper, called once after legacy city SUV."""
    state=approach_state(frame)
    if state is None:return {'status':'SKIPPED_OUTSIDE_S23','scene_mutated':False,'frame':int(frame)}
    import bpy
    import numpy as np
    from mathutils import Matrix,Quaternion,Vector
    from . import common as C
    scene=bpy.context.scene
    if any(obj.get('approach_yaris_refinement')==VERSION for obj in scene.objects):
        raise RuntimeError('Yaris approach candidate already applied')
    old=[obj for obj in scene.objects if obj.name.startswith('Sale distant approaching dark SUV')
         and obj.get('asset_id')=='suv' and obj.type=='EMPTY']
    if len(old)!=1:raise RuntimeError('Expected exactly one original S23 SUV, before compact replacement')
    retired=_subtree(old[0]);retired_set=set(retired)
    bpy.context.view_layer.update()
    preserved=[(obj,tuple(v for row in obj.matrix_world for v in row))
               for obj in scene.objects if obj not in retired_set]
    path,codec=_verify_prepared(C.REPO)
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path),merge_vertices=False)
    imported=[obj for obj in bpy.data.objects if obj not in before]
    mesh_objects=[obj for obj in imported if obj.type=='MESH']
    bpy.context.view_layer.update()
    counts=(len(mesh_objects),sum(len(o.data.vertices) for o in mesh_objects),
            sum(len(o.data.polygons) for o in mesh_objects))
    if counts!=(8,19542,12562):
        raise RuntimeError('Yaris native mesh counts differ from the locked nonmerged source: '+str(counts))
    raw=_world_points(imported);bounds=np.array([raw.min(0),raw.max(0)])
    if np.max(np.abs(bounds-np.array(SOURCE_BOUNDS)))>.0002:
        raise RuntimeError('Yaris native import did not recover the audited source OBJ coordinate basis')
    root=bpy.data.objects.new('Sale reference approaching gray three-door compact',None)
    bpy.context.collection.objects.link(root)
    normalize=(Matrix.Rotation(math.pi,4,'Z')@Matrix.Scale(NORMALIZATION_SCALE,4)
               @Matrix.Translation(-Vector(SOURCE_ORIGIN)))
    imported_set=set(imported)
    tops=[obj for obj in imported if obj.parent not in imported_set]
    for obj in tops:
        world=obj.matrix_world.copy();obj.parent=root;obj.matrix_world=normalize@world
    bpy.context.view_layer.update()
    nominal=_world_points(imported)
    nominal_bounds=np.array([nominal.min(0),nominal.max(0)])
    if np.max(np.abs(np.ptp(nominal,axis=0)-np.array(NOMINAL_DIMENSIONS_M)))>.0001:
        raise RuntimeError('Yaris normalized dimensions differ from the locked source contract')
    wheel_objects=[obj for obj in mesh_objects if len(obj.data.materials)==1 and
                   _source_name(obj.data.materials[0].name)==WHEEL_MATERIAL]
    if len(wheel_objects)!=1:raise RuntimeError('Expected exactly the original combined Yaris wheel mesh')
    wheel=wheel_objects[0]
    imported=[obj for obj in imported if obj is not wheel]
    new_wheels,wheel_records=_split_wheels(wheel,root)
    imported+=new_wheels
    material_records=_material_candidates(imported)
    for record in wheel_records:
        pivot=bpy.data.objects[record['pivot']];motion=state['wheels'][record['id']]
        pivot.rotation_mode='QUATERNION'
        pivot.rotation_quaternion=(Quaternion((0,0,1),motion['steer_about_car_z_radians'])@
                                   Quaternion((1,0,0),motion['roll_about_car_positive_x_radians']))
        record.update(motion)
    root.location=state['location_m'];root.rotation_euler.z=state['yaw_radians']
    root.scale=(UNIFORM_SCALE,)*3
    root['approach_yaris_refinement']=VERSION;root['asset_id']=ASSET_ID
    root['asset_ready']=False;root['source_license']='CC-BY-4.0';root['source_author']=AUTHOR
    root['source_glb_sha256']=SOURCE_GLB_SHA256
    root['source_asset_page']=SOURCE_PAGE
    root['world_scale_inference']='One uniform size under the frozen S23 camera; not actual Toyota dimensions'
    retired_names=[obj.name for obj in retired]
    cached=C._templates.get('suv')
    if cached and cached[0] in retired_set:C._templates.pop('suv')
    for obj in reversed(retired):
        mesh=obj.data if obj.type=='MESH' else None
        bpy.data.objects.remove(obj,do_unlink=True)
        if mesh and mesh.users==0:bpy.data.meshes.remove(mesh)
    bpy.context.view_layer.update()
    for obj,matrix in preserved:
        if tuple(v for row in obj.matrix_world for v in row)!=matrix:
            raise RuntimeError('Yaris replacement changed another scene object transform')
    proof=_mesh_proof(imported,camera,scene)
    if proof['mesh_faces']!=12562 or proof['bounds_world_m'][0][2]<-.007:
        raise RuntimeError('Yaris source face preservation or grounded placement failed')
    receipt={'schema':VERSION,'status':state['status'],'module_sha256':_sha(__file__),
        'source_asset_id':ASSET_ID,'source_gzip_sha256':GZIP_SHA256,
        'source_glb_sha256':SOURCE_GLB_SHA256,'prepared_sha256':codec['output_sha256'],
        'converter_sha256':codec['converter_sha256'],'author':AUTHOR,'source_page':SOURCE_PAGE,
        'publisher_page':PUBLISHER_PAGE,'download_url':SOURCE_URL,'license':'CC-BY-4.0',
        'root_object':root.name,'state':state,'native_proof':proof,
        'source_obj_bounds':bounds.tolist(),'nominal_bounds_m':nominal_bounds.tolist(),
        'wheel_partitions':wheel_records,'material_changes':material_records,
        'retired_legacy_object_ids':retired_names,'retired_legacy_asset':'suv',
        'preserved_other_object_pose_count':len(preserved),'source_images_used_as_reference_texture':False,
        'native_body_geometry_and_source_triangles_preserved':True,
        'native_proportions_preserved_by_uniform_scaling':True,
        'limits':['No actual native candidate image or motion acceptance yet.',
                  'Publisher derivative is reduced from the original author thumbnail model.',
                  'Body color, thin glass and wheel faceting need actual F515/F530 validation.',
                  'F508 is partly cropped; F530/F533 lower tires are smoke-obscured.',
                  'The inferred uniform world size is about 4.70m long under the frozen camera; nominal Toyota length is 3.995m.']}
    root['approach_car_diagnostics_json']=json.dumps(receipt,sort_keys=True)
    return receipt
