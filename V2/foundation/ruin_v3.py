"""Designed ruined warehouse massing from the actual F220/F281 reference.

The rubble has a continuous authored height field, distinct ridges and valleys,
embedded fragment layers and sourced wreck/machinery assets. It is not a flat
floor covered with unconnected random heap instances. All new geometry is V2.
"""
import bpy, bmesh, math, random, hashlib, json, sys
from pathlib import Path
import numpy as np
from mathutils import Vector, Euler, Matrix
from architecture_v3 import box,rod,material
from asset_import import import_asset
from materials.materials import photographic_material,dirty_warehouse_floor

def terrain_height(x,y):
    # Five deliberately positioned material accumulations. The near central
    # channel remains low; right rubble rises around the foreground machinery.
    z=.09
    for cx,cy,amp,sx,sy in [(.5,4.8,.32,1.5,1.8),(-2.8,5.7,.55,1.3,2.0),(1.1,8.1,.65,1.4,2.1),(-.6,11.4,.55,1.8,2.1),(3.0,12.9,.70,1.0,2.6),(-3.0,15.8,.45,1.1,1.4)]:
        z+=amp*math.exp(-((x-cx)/sx)**2-((y-cy)/sy)**2)
    z+=.035*math.sin(x*8+y*5)+.024*math.sin(x*15-y*7)
    return max(.04,z)

def mesh_object(name,vertices,faces,mat):
    me=bpy.data.meshes.new(name);me.from_pydata(vertices,[],faces);me.update();o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);me.materials.append(mat)
    o['geometry_origin']='Original V2 geometry from authored reference massing';o['foundation_revision']='ruin_v3';return o

def wheel(name,center,radius,mat,axis='Y'):
    c=Vector(center);rot=(math.pi/2,0,0) if axis=='Y' else (0,math.pi/2,0)
    bpy.ops.mesh.primitive_torus_add(major_segments=40,minor_segments=8,location=c,rotation=rot,major_radius=radius,minor_radius=.035);o=bpy.context.object;o.name=name;o.data.materials.append(mat)
    normal=Vector((0,1,0) if axis=='Y' else (1,0,0));rod(name+' hub',c-normal*.09,c+normal*.09,.08,mat)
    for i in range(6):
        a=i*math.tau/6;v=Vector((math.cos(a)*radius,0,math.sin(a)*radius) if axis=='Y' else (0,math.cos(a)*radius,math.sin(a)*radius));rod(name+' spoke',c,c+v,.018,mat,8)
    return o

def source_lathe(location):
    root,objects=import_asset('cnc-machine-set')
    # The source pack includes a lathe at X[-1.6,0.9], a separate white CNC
    # enclosure at X>1.2, a drill and crates at X<-1.7. Retain only the actual
    # lathe components, with no stretching of unrelated machine geometry.
    for o in list(objects):
        if o.type!='MESH':continue
        bm=bmesh.new();bm.from_mesh(o.data)
        remove=[v for v in bm.verts if not (-1.64<(o.matrix_world@v.co).x<1.02)]
        bmesh.ops.delete(bm,geom=remove,context='VERTS');bm.to_mesh(o.data);bm.free();o.data.update()
        if not len(o.data.vertices):bpy.data.objects.remove(o,do_unlink=True);objects.remove(o)
    bpy.context.view_layer.update()
    pts=[o.matrix_world@v.co for o in objects if o.type=='MESH' for v in o.data.vertices]
    lo=Vector([min(v[i] for v in pts) for i in range(3)]);hi=Vector([max(v[i] for v in pts) for i in range(3)]);offset=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))
    for o in objects:
        if o.parent==root:o.location-=offset
    sc=2.8/max(hi-lo);root.scale=(sc,)*3;root.location=location;root.rotation_euler.z=-.13
    for o in objects:
        if o.type!='MESH':continue
        for slot in o.material_slots:
            old=slot.material
            if old is None or not old.use_nodes:continue
            m=old.copy();slot.material=m;nd=m.node_tree.nodes;lk=m.node_tree.links;p=nd.get('Principled BSDF')
            if p is None:continue
            p.inputs['Metallic'].default_value=.55;p.inputs['Roughness'].default_value=.67
            if p.inputs['Base Color'].is_linked:
                src=p.inputs['Base Color'].links[0].from_socket;hs=nd.new('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=.22;hs.inputs['Value'].default_value=.40;lk.new(src,hs.inputs['Color']);lk.new(hs.outputs[0],p.inputs['Base Color'])
    root['derivation']='Existing CC0 cnc-machine-set lathe geometry spatially isolated; other machines removed; aged material and uniform physical scale'
    return root,objects

def source_cleanup_equipment(kind,location):
    """Reuse inspected source components for two previously missing work props.

    The drill is isolated through the empty gap between machines. The pipe
    run deliberately keeps a short open-ended horizontal section; discarded
    pipe ends are observed, so no unrelated tall vent is placed in the room.
    Original source UVs, face detail and normals remain on retained faces.
    """
    if kind not in {'window_equipment','pipe_bank','pipe_riser'}:raise ValueError(kind)
    slug='cnc-machine-set' if kind=='window_equipment' else 'steam-pipe-run'
    root,objects=import_asset(slug)
    bpy.context.view_layer.update()
    original_vertices=sum(len(o.data.vertices) for o in objects if o.type=='MESH')
    for o in list(objects):
        if o.type!='MESH':continue
        # Bake the imported transform before clipping; source UV layers and
        # normals are retained. Bisecting first preserves long pipe faces
        # whose original end vertices lie outside the selected segment.
        o.data.transform(o.matrix_world);o.parent=root;o.matrix_world=Matrix.Identity(4)
        bm=bmesh.new();bm.from_mesh(o.data)
        bounds=[(0,-2.48,-1.70)] if kind=='window_equipment' else [(0,1.26,1.68),(2,.65,1.75)] if kind=='pipe_riser' else [(0,-.95,1.10),(2,None,.69)]
        for axis,minimum,maximum in bounds:
            for value,sign in [(minimum,-1),(maximum,1)]:
                if value is None:continue
                co=[0,0,0];normal=[0,0,0];co[axis]=value;normal[axis]=sign
                if bm.verts:bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.000001,plane_co=co,plane_no=normal,clear_outer=True,clear_inner=False)
        bm.to_mesh(o.data);bm.free();o.data.update()
        if not len(o.data.vertices):bpy.data.objects.remove(o,do_unlink=True);objects.remove(o)
    bpy.context.view_layer.update()
    pts=[o.matrix_world@v.co for o in objects if o.type=='MESH' for v in o.data.vertices]
    if not pts:raise RuntimeError('Observed cleanup component extraction empty: '+kind)
    lo=Vector([min(p[i]for p in pts)for i in range(3)]);hi=Vector([max(p[i]for p in pts)for i in range(3)])
    offset=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))
    for o in objects:
        if o.parent==root:o.location-=offset
    if kind=='pipe_riser':
        segments=[]
        for original in [o for o in objects if o.type=='MESH']:
            for i in range(1,6):
                segment=original.copy();segment.data=original.data;bpy.context.scene.collection.objects.link(segment)
                segment.location.z+=(hi.z-lo.z)*i;segments.append(segment)
        objects+=segments
    scale=2.8/(hi.z-lo.z) if kind=='window_equipment' else .70 if kind=='pipe_riser' else 1.65/(hi.x-lo.x)
    root.scale=(scale,)*3;root.location=location
    root.rotation_euler.z=-.12 if kind=='window_equipment' else .04
    root.name='V4 observed cleanup '+kind
    copies={};aged_meshes=set()
    for o in objects:
        if o.type!='MESH':continue
        o.name='V4 '+kind+' sourced '+o.name
        if o.data in aged_meshes:continue
        aged_meshes.add(o.data)
        for slot in o.material_slots:
            old=slot.material
            if old is None or not old.use_nodes:continue
            if old in copies:slot.material=copies[old];continue
            m=old.copy();copies[old]=m;slot.material=m
            m.name='V4 aged '+kind+' '+old.name
            n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
            if p is None:continue
            p.inputs['Roughness'].default_value=.84;p.inputs['Emission Strength'].default_value=0
            if p.inputs['Base Color'].is_linked:
                src=p.inputs['Base Color'].links[0].from_socket
                hs=n.new('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=.24
                hs.inputs['Value'].default_value=.32 if kind=='window_equipment' else .27
                l.new(src,hs.inputs['Color']);l.new(hs.outputs[0],p.inputs['Base Color'])
            else:
                c=p.inputs['Base Color'].default_value;p.inputs['Base Color'].default_value=tuple(v*.32 for v in c[:3])+(c[3],)
            m['derivation']='Source component UV/textures retained; aged low-saturation dusty surface, no glowing indicator.'
    root['asset_source']='https://tevy.dev/models/'+slug;root['asset_license']='CC0-1.0'
    root['component_original_vertex_count']=original_vertices
    root['component_retained_vertex_count']=sum(len(o.data.vertices)for o in objects if o.type=='MESH')
    root['component_source_bounds_m']=json.dumps({'min':list(lo),'max':list(hi)})
    root['component_uniform_scale']=scale
    root['derivation']=('Existing original pillar drill isolated without cutting its faces; source CNC enclosure, lathe and crates excluded.' if kind=='window_equipment' else 'Original vertical steam-pipe segment joined as six uniformly scaled sections, original surface/UV retained; source thin service riser at F326 disappears separately at327.' if kind=='pipe_riser' else 'Short horizontal flanged pipe section from original steam-pipe-run, open ends and source UVs retained; tall vent excluded.')
    return root,objects

def cleanup_control(name,objects,location=(0,0,0)):
    root=bpy.data.objects.new('V4 cleanup control '+name,None);bpy.context.scene.collection.objects.link(root)
    root.location=location;bpy.context.view_layer.update()
    for ob in objects:
        matrix=ob.matrix_world.copy();ob.parent=root;ob.matrix_world=matrix
    return root

def aged_bark_material(source):
    """Retain the scan's UV, colour detail, normal and roughness textures."""
    m=source.copy();m.name='V2 scanned timber dark rot and pale worn grain'
    if not m.use_nodes:return m
    n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
    if p is None or not p.inputs['Base Color'].is_linked:return m
    original=p.inputs['Base Color'].links[0].from_socket
    lum=n.new('ShaderNodeRGBToBW');l.new(original,lum.inputs[0])
    ramp=n.new('ShaderNodeValToRGB');ramp.name='Measured scan luminance to worn grey timber'
    ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1])
    # The prior palette raised the bright grain several times above the source
    # diffuse level. Keep its photographed tonal separation without chalk-white
    # scan pieces. These stops are in scene-linear diffuse luminance.
    for i,(position,color) in enumerate([(.020,(.006,.0048,.0035,1)),(.060,(.025,.018,.012,1)),(.120,(.075,.054,.036,1)),(.230,(.185,.146,.102,1)),(.45,(.32,.267,.201,1))]):
        el=ramp.color_ramp.elements[0] if i==0 else ramp.color_ramp.elements.new(position)
        el.position=position;el.color=color
    l.new(lum.outputs[0],ramp.inputs[0]);l.new(ramp.outputs['Color'],p.inputs['Base Color'])
    p.inputs['Metallic'].default_value=0
    p.inputs['Specular IOR Level'].default_value=.12
    if p.inputs['Roughness'].is_linked:
        original_rough=p.inputs['Roughness'].links[0].from_socket
        rough=n.new('ShaderNodeMapRange');rough.inputs['To Min'].default_value=.83;rough.inputs['To Max'].default_value=1.
        l.new(original_rough,rough.inputs['Value']);l.new(rough.outputs['Result'],p.inputs['Roughness'])
    else:p.inputs['Roughness'].default_value=.94
    m['asset_source']='https://polyhaven.com/a/bark_debris_01';m['asset_license']='CC0-1.0'
    m['derivation']='Source UV/color details, original normal and ARM links retained; only diffuse luminance palette remapped to dark rot and pale worn timber.'
    return m

def broken_terrain_surface(m):
    """Layer existing photographed broken plaster over unchanged gravel relief."""
    n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
    old_color=p.inputs['Base Color'].links[0].from_socket
    old_normal=p.inputs['Normal'].links[0].from_socket
    coords=n.new('ShaderNodeTexCoord');coords.object=bpy.data.objects.get('V2 world material coordinates')
    scale=n.new('ShaderNodeVectorMath');scale.operation='SCALE';scale.inputs[3].default_value=1/1.25;l.new(coords.outputs['Object'],scale.inputs[0])
    images={}
    for channel in ('diff','disp'):
        node=n.new('ShaderNodeTexImage');path=Path(__file__).resolve().parent/'materials/maps/rubble'/('rubble_'+channel+'_2k.jpg')
        node.image=bpy.data.images.load(str(path),check_existing=True)
        if channel=='disp':node.image.colorspace_settings.name='Non-Color'
        node.projection='BOX';node.projection_blend=.18;l.new(scale.outputs[0],node.inputs['Vector']);images[channel]=node
    lum=n.new('ShaderNodeRGBToBW');l.new(images['diff'].outputs['Color'],lum.inputs[0])
    palette=n.new('ShaderNodeValToRGB');palette.name='Photographic broken-surface shadows and pale flakes'
    palette.color_ramp.elements.remove(palette.color_ramp.elements[1])
    for i,(pos,col) in enumerate([(.12,(.012,.0085,.006,1)),(.22,(.052,.038,.026,1)),(.36,(.20,.164,.119,1)),(.53,(.38,.333,.269,1))]):
        el=palette.color_ramp.elements[0]if i==0 else palette.color_ramp.elements.new(pos);el.position=pos;el.color=col
    l.new(lum.outputs[0],palette.inputs[0]);mix=n.new('ShaderNodeMixRGB');mix.blend_type='MIX';mix.inputs[0].default_value=.72
    l.new(old_color,mix.inputs[1]);l.new(palette.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],p.inputs['Base Color'])
    bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.85;bump.inputs['Distance'].default_value=.065
    l.new(images['disp'].outputs['Color'],bump.inputs['Height']);l.new(old_normal,bump.inputs['Normal']);l.new(bump.outputs[0],p.inputs['Normal'])
    p.inputs['Specular IOR Level'].default_value=.14
    m['additional_asset_source']='https://polyhaven.com/a/rubble';m['additional_asset_license']='CC0-1.0'
    m['surface_derivation']='Ground111 geometry/height and photographic material retained. Existing licensed rubble diffuse/displacement add fractured-scale optical detail at1.25m; no terrain vertex displaced.'

def mottled_photographic_plaster(m,roof=False,wall_role='back'):
    """Use the actual narrow photographic tonal range, plus metre-scale aging."""
    n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
    photo=next(nd for nd in n if nd.type=='TEX_IMAGE' and nd.image and '_diff_'in nd.image.name)
    bw=n.new('ShaderNodeRGBToBW');l.new(photo.outputs['Color'],bw.inputs[0])
    palette=n.new('ShaderNodeValToRGB');palette.name='Measured photograph: rot, green staining and pale surviving plaster'
    palette.color_ramp.elements.remove(palette.color_ramp.elements[1])
    stops=([(.060,(.020,.016,.010,1)),(.085,(.065,.045,.027,1)),(.104,(.17,.131,.081,1)),(.123,(.31,.258,.18,1)),(.160,(.48,.425,.32,1))]
           if roof else [(.060,(.10,.11,.075,1)),(.085,(.15,.16,.12,1)),(.104,(.24,.25,.19,1)),(.123,(.40,.40,.34,1)),(.160,(.58,.58,.50,1))]
           if wall_role=='left' else [(.060,(.075,.065,.032,1)),(.085,(.13,.12,.065,1)),(.104,(.23,.21,.11,1)),(.123,(.36,.33,.22,1)),(.160,(.52,.48,.37,1))]
           if wall_role=='right' else [(.060,(.045,.050,.025,1)),(.085,(.085,.09,.045,1)),(.104,(.18,.19,.10,1)),(.123,(.33,.34,.24,1)),(.160,(.50,.49,.39,1))])
    for i,(pos,col)in enumerate(stops):
        el=palette.color_ramp.elements[0]if i==0 else palette.color_ramp.elements.new(pos);el.position=pos;el.color=col
    l.new(bw.outputs[0],palette.inputs[0])
    coords=n.new('ShaderNodeTexCoord');coords.object=bpy.data.objects.get('V2 world material coordinates')
    cloud=n.new('ShaderNodeTexNoise');cloud.inputs['Scale'].default_value=.48 if roof else .78;cloud.inputs['Detail'].default_value=5.;cloud.inputs['Roughness'].default_value=.78
    l.new(coords.outputs['Object'],cloud.inputs['Vector'])
    mask=n.new('ShaderNodeValToRGB');mask.name='Irregular metre-scale damp/peeling pattern'
    mask.color_ramp.elements[0].position=.34;mask.color_ramp.elements[0].color=(.14,.13,.08,1)if roof else(.40,.42,.33,1)
    mask.color_ramp.elements[1].position=.64;mask.color_ramp.elements[1].color=(1.03,1.01,.97,1)
    l.new(cloud.outputs['Fac'],mask.inputs[0]);mix=n.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
    l.new(palette.outputs[0],mix.inputs[1]);l.new(mask.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],p.inputs['Base Color'])
    p.inputs['Specular IOR Level'].default_value=.15
    m['aging_derivation']='Original damaged_concrete_floor_03 color/height/roughness retained. Measured diffuse luminance .06–.16 remapped for observed mold/pale plaster; independent world-coordinate stain mask, no uniform paint override.'

def oxidized_metal(name='V4 corroded warm scrap steel',cast=False):
    """Oxide is matte; small exposed metal islands retain a dull sheen."""
    m=material(name,(.09,.045,.018),.77,.35);n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
    tc=n.new('ShaderNodeTexCoord');noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=8.5;noise.inputs['Detail'].default_value=4.2;noise.inputs['Roughness'].default_value=.8
    l.new(tc.outputs['Object'],noise.inputs['Vector']);palette=n.new('ShaderNodeValToRGB')
    palette.color_ramp.elements.remove(palette.color_ramp.elements[1])
    colours=[(.22,(.013,.012,.009,1)),(.43,(.055,.033,.017,1)),(.56,(.17,.079,.030,1)),(.72,(.29,.17,.077,1))]
    for i,(at,colour) in enumerate(colours):
        el=palette.color_ramp.elements[0] if i==0 else palette.color_ramp.elements.new(at);el.position=at
        el.color=tuple(c*.62 for c in colour[:3])+(1,) if cast else colour
    l.new(noise.outputs['Fac'],palette.inputs[0]);l.new(palette.outputs[0],p.inputs['Base Color'])
    rough=n.new('ShaderNodeMapRange');rough.inputs['To Min'].default_value=.60;rough.inputs['To Max'].default_value=.94;l.new(noise.outputs['Fac'],rough.inputs['Value']);l.new(rough.outputs['Result'],p.inputs['Roughness'])
    metal=n.new('ShaderNodeMapRange');metal.inputs['To Min'].default_value=.62;metal.inputs['To Max'].default_value=.06;l.new(noise.outputs['Fac'],metal.inputs['Value']);l.new(metal.outputs['Result'],p.inputs['Metallic'])
    bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.18;bump.inputs['Distance'].default_value=.004;l.new(noise.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs[0],p.inputs['Normal'])
    m['derivation']='Original procedural patchy oxidation on authored metal only; plaster, stone and timber retain distinct nonmetal materials.'
    return m

def near_wreck_nsx(location):
    """A damaged private copy of the already licensed NSX, never the clean car."""
    car_module=Path(__file__).resolve().parents[1]/'candidatecar_v3'
    if str(car_module) not in sys.path:sys.path.insert(0,str(car_module))
    from hero_cars import import_source
    root,objects=import_source('honda_nsx_1990')
    original=Path(__file__).resolve().parents[1]/'assets/honda_nsx_1990.glb'
    source_sha=hashlib.sha256(original.read_bytes()).hexdigest()
    body=next(o for o in objects if o.name.split('.')[0]=='Object_4')
    source_paint=body.data.materials[0]
    # Original body paint is a flat white material. New aged paint uses real
    # existing photographic surface maps; the source mesh UVs remain intact.
    paint=photographic_material('damaged_concrete_floor_03','V2 NSX faded rose paint with dark oxidation',.46,.91,.009)
    n=paint.node_tree.nodes;l=paint.node_tree.links;p=n.get('Principled BSDF')
    coords=n.new('ShaderNodeTexCoord');noise=n.new('ShaderNodeTexNoise')
    # Oxidation forms broad paint islands on a car panel. The R02 high
    # frequency remap of concrete albedo read as pink granite at video size.
    noise.inputs['Scale'].default_value=2.4;noise.inputs['Detail'].default_value=2.5;noise.inputs['Roughness'].default_value=.68
    l.new(coords.outputs['Generated'],noise.inputs['Vector'])
    image=next(nd for nd in n if nd.type=='TEX_IMAGE' and nd.image and '_diff_' in nd.image.name)
    lum=n.new('ShaderNodeRGBToBW');l.new(image.outputs['Color'],lum.inputs[0])
    # The photographic map occupies luminance~.076–.135, not0–1. Normalize
    # that observed range before mixing; otherwise all paint becomes one rose.
    photo_range=n.new('ShaderNodeMapRange');photo_range.inputs['From Min'].default_value=.075;photo_range.inputs['From Max'].default_value=.135
    l.new(lum.outputs[0],photo_range.inputs['Value'])
    combine=n.new('ShaderNodeMixRGB');combine.blend_type='MIX';combine.inputs[0].default_value=.82
    l.new(photo_range.outputs['Result'],combine.inputs[1]);l.new(noise.outputs['Fac'],combine.inputs[2])
    ramp=n.new('ShaderNodeValToRGB');ramp.name='Rose paint chalking and rust islands'
    ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1])
    for i,(position,color) in enumerate([(.22,(.017,.010,.006,1)),(.39,(.048,.025,.015,1)),(.48,(.090,.045,.035,1)),(.64,(.17,.10,.082,1)),(.82,(.24,.19,.16,1))]):
        el=ramp.color_ramp.elements[0] if i==0 else ramp.color_ramp.elements.new(position)
        el.position=position;el.color=color
    l.new(combine.outputs[0],ramp.inputs[0]);l.new(ramp.outputs['Color'],p.inputs['Base Color'])
    p.inputs['Metallic'].default_value=.12;p.inputs['Coat Weight'].default_value=0
    paint['derivation']='Original photographic roughness/normal damage retained, broad low-frequency paint oxidation with restrained faded burgundy/copper/grey palette; source car UVs unchanged.'
    metal=material('V2 near wreck oxidized dark wheel metal',(.026,.023,.020),.79,.35)
    dark=material('V2 near wreck dusty cabin surfaces',(.025,.022,.019),.94)
    removed=[];max_dent=0.;original_counts={}
    for o in list(objects):
        base=o.name.split('.')[0];original_counts[base]=len(o.data.vertices)
        o['source_original_sha256']=source_sha
        if base in {'Object_5','Object_6'}:
            removed.append(base);objects.remove(o);bpy.data.objects.remove(o,do_unlink=True);continue
        if base in {'Object_4','Object_7','Object_9','Object_25'}:
            bm=bmesh.new();bm.from_mesh(o.data)
            for coordinate,axis in ((-.18,1),(.82,1),(.94,2)):
                co=[0,0,0];normal=[0,0,0];co[axis]=coordinate;normal[axis]=1
                bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.000001,plane_co=co,plane_no=normal,clear_inner=False,clear_outer=False)
            bad=[f for f in bm.faces if f.calc_center_median().z>.94 and -.18<f.calc_center_median().y<.82 and abs(f.calc_center_median().x)<.77]
            bmesh.ops.delete(bm,geom=bad,context='FACES');bm.to_mesh(o.data);bm.free()
        if base in {'Object_4','Object_22'}:
            for v in o.data.vertices:
                x,y,z=v.co
                d=.045*math.exp(-((x-.85)/.28)**2-((y-.63)/.46)**2-((z-.50)/.25)**2)
                d+=.025*math.exp(-((x-.83)/.28)**2-((y+1.62)/.34)**2-((z-.52)/.23)**2)
                v.co.x-=d;v.co.z-=d*.24;max_dent=max(max_dent,d*math.sqrt(1+.24**2))
            o.data.update()
        for slot in o.material_slots:
            src=slot.material
            if src is source_paint:slot.material=paint
            elif base in {'Object_20','Object_44','Object_49','Object_54'}:slot.material=metal
            elif base in {'Object_33','Object_35'}:slot.material=dark
            elif src and src.use_nodes:
                copy=src.copy();slot.material=copy;bs=copy.node_tree.nodes.get('Principled BSDF')
                if bs:
                    bs.inputs['Coat Weight'].default_value=0
                    if not bs.inputs['Roughness'].is_linked:bs.inputs['Roughness'].default_value=max(.73,bs.inputs['Roughness'].default_value)
        o['v3_derivation']='Private damaged NSX derivative: glass removed, central roof opening, controlled sub-5cm body dents and worn rose paint; proportions and source UVs retained.'
    root.name='V2 original sourced wreck 0';root.location=location;root.rotation_euler.z=-math.pi/2+.15
    root['source_original_sha256']=source_sha;root['source_original_path']='V2/assets/honda_nsx_1990.glb'
    root['source_importer_sha256']=hashlib.sha256((car_module/'hero_cars.py').read_bytes()).hexdigest()
    root['wreck_correction_scope']='Near coupe only; rear wreck unchanged. Original licensed file unchanged. Not derived from the clean final-car mesh.'
    root['removed_source_meshes']=json.dumps(removed);root['source_original_vertex_counts']=json.dumps(original_counts)
    root['maximum_authored_dent_m']=max_dent;root['source_front_axis']='-Y';root['placed_front_direction']='Approximately -X; rear quarter and intake face camera'
    root['cleanup_control_contract']='Returned as wrecks[0], same movable root as previous near wreck'
    return root,objects

def wispy_hanging_vegetation(roof,holes,entry=False):
    """Dense irregular branching clusters; independent of debris/roof RNG."""
    seed=194_220 if entry else 220_588_8
    rng=random.Random(seed)
    stem=material('V2 dried vine woody stems',(.016,.020,.010),.98)
    leaves=[material('V2 vine leaf palette '+str(i),color,.98) for i,color in enumerate([(.045,.063,.018),(.095,.090,.032),(.055,.037,.014),(.017,.027,.007)])]
    result=[]
    for hole_index,(cx,cy,rx,ry) in enumerate(holes):
        sv=[];sf=[];lv=[];lf=[];lm=[];stem_count=0
        def tube(points,radius):
            nonlocal stem_count
            base=len(sv);sides=5;stem_count+=1
            for i,point in enumerate(points):
                tangent=(points[min(i+1,len(points)-1)]-points[max(0,i-1)]).normalized()
                u=tangent.cross(Vector((0,0,1)))
                if u.length<.01:u=tangent.cross(Vector((1,0,0)))
                u.normalize();v=tangent.cross(u).normalized();rr=radius*(1-.65*i/(len(points)-1))
                for j in range(sides):sv.append(point+rr*(u*math.cos(j*math.tau/sides)+v*math.sin(j*math.tau/sides)))
            sf.extend([(base+i*sides+j,base+i*sides+(j+1)%sides,base+(i+1)*sides+(j+1)%sides,base+(i+1)*sides+j) for i in range(len(points)-1) for j in range(sides)])
        def leaf(point,direction,scale,color_id):
            base=len(lv);axis=Vector(direction).normalized();side=axis.cross(Vector((rng.uniform(-1,1),rng.uniform(-1,1),.4))).normalized()
            length=scale;width=length*rng.uniform(.16,.34);fold=Vector((0,0,-length*.08))
            lv.extend([point,point+axis*length*.35+side*width,point+axis*length*.62+fold,point+axis*length,point+axis*length*.35-side*width])
            lf.extend([(base,base+1,base+2),(base+1,base+3,base+2),(base+2,base+3,base+4),(base,base+2,base+4)]);lm.extend([color_id]*4)
        leader_count=8 if entry else [10,8,4,3][hole_index]
        for leader in range(leader_count):
            # Concentrated uneven drapes around several damaged rim sectors,
            # with occasional separate strands, instead of a uniform curtain.
            cluster=(leader%3)*math.tau/3+.35*hole_index
            a=cluster+rng.uniform(-.50,.50) if rng.random()<.78 else rng.random()*math.tau
            edge=rng.uniform(.77,1.14)
            guess=Vector((cx+rx*edge*math.cos(a),cy+ry*edge*math.sin(a),4.70 if entry else 4.765))
            if entry:start=guess
            else:
                hit,point,normal,index=roof.closest_point_on_mesh(roof.matrix_world.inverted()@guess)
                start=roof.matrix_world@point if hit else guess;start.z=min(start.z,4.78)
            length=rng.uniform(.40,1.10) if rng.random()<.35 else rng.uniform(1.20,2.25)
            if entry:length*=.78
            drift=Vector((rng.uniform(-.34,.34),rng.uniform(-.32,.32),0));phase=rng.random()*math.tau
            points=[]
            for k in range(25):
                t=k/24;points.append(start+drift*t+Vector((.082*t*math.sin(phase+t*7),.070*t*math.cos(phase+t*9),-length*t)))
            tube(points,rng.uniform(.0024,.0058))
            bare=rng.random()<.17
            for k in range(2,24):
                if rng.random()<( .15 if bare else .48):
                    point=points[k];side=1 if rng.random()<.5 else -1
                    direction=(side*rng.uniform(.4,1),rng.uniform(-.7,.7),-rng.uniform(.8,1.7))
                    leaf(point,direction,rng.uniform(.035,.080),rng.randrange(len(leaves)))
                if k in (7,15) and not bare and rng.random()<.55:
                    origin=points[k];side=1 if rng.random()<.5 else -1;branch_length=rng.uniform(.16,.43)
                    branch=[origin+Vector((side*branch_length*t,.07*math.sin(phase+t*3),-branch_length*(.25*t+.85*t*t))) for t in (0,.125,.25,.375,.5,.625,.75,.875,1)]
                    tube(branch,rng.uniform(.0014,.0030))
                    for pp in branch[1:]:
                        if rng.random()<.6:leaf(pp,(side*.6,rng.uniform(-.4,.4),-1),rng.uniform(.03,.065),rng.randrange(len(leaves)))
        prefix='V2 ruined entry header ' if entry else 'V2 '
        stalks=mesh_object(prefix+'wispy mixed vine stems '+str(hole_index),sv,sf,stem)
        foliage=mesh_object(prefix+'irregular olive brown leaf clusters '+str(hole_index),lv,lf,leaves[0])
        for mat in leaves[1:]:foliage.data.materials.append(mat)
        for polygon,index in zip(foliage.data.polygons,lm):polygon.material_index=index
        stalks['independent_rng_seed']=seed;stalks['leader_and_branch_count']=stem_count
        stalks['main_leader_count']=leader_count;foliage['leaf_count']=len(lf)//4
        foliage['derivation']='Authored irregular small leaves and woody twigs; mixed dry brown/olive palette, no image alpha cards or emission'
        for ob in [stalks,foliage]:
            ob['vine_hole_index']=hole_index;ob['source_cleared_frame']=289 if hole_index==0 and not entry else 294
        result.extend([stalks,foliage])
    return result

def local_flywheel_cleanup_mound(rubble, damaged, plaster, brick):
    """Low retained pile worked on312–314, distinct from the bulk floor layer."""
    rng=random.Random(314_315)
    cx,cy,rx,ry=1.02,10.86,.68,.58
    def footprint(x,y):
        return min(((x-cx)/rx)**2+((y-cy)/ry)**2,
                   ((x-.63)/.22)**2+((y-10.26)/.31)**2)
    def height(x,y):
        q=((x-cx)/rx)**2+((y-cy)/ry)**2
        tail=((x-.63)/.22)**2+((y-10.26)/.31)**2
        return .004+max(.22*max(0,1-q)**.70,.12*max(0,1-tail)**.70)
    # An irregular left tongue reaches the low working fragment. The wider
    # gravel body stays behind the established308/309 planted-shoe area.
    nx,ny=47,51;vertices=[];faces=[]
    for j in range(ny):
        for i in range(nx):
            x=.32+i*1.40/(nx-1);y=9.93+j*1.54/(ny-1)
            vertices.append((x,y,height(x,y)))
    for j in range(ny-1):
        for i in range(nx-1):
            x=.32+(i+.5)*1.40/(nx-1);y=9.93+(j+.5)*1.54/(ny-1)
            if footprint(x,y)>1:continue
            a=j*nx+i;faces.append((a,a+1,a+1+nx,a+nx))
    bed=mesh_object('R03 retained local flywheel dark rubble bed',vertices,faces,rubble)
    objects=[bed];vv=[];ff=[];material_ids=[]
    for i in range(190):
        a=rng.random()*math.tau;r=math.sqrt(rng.random())*.96
        x=(.63+.22*r*math.cos(a))if i%7==0 else cx+rx*r*math.cos(a)
        y=(10.26+.31*r*math.sin(a))if i%7==0 else cy+ry*r*math.sin(a)
        size=rng.uniform(.028,.085);count=rng.choice([4,5,6]);base=len(vv)
        outline=[(x+math.cos(k*math.tau/count)*size*rng.uniform(.65,1.2),
                  y+math.sin(k*math.tau/count)*size*rng.uniform(.45,.85))for k in range(count)]
        for top in (False,True):
            for xx,yy in outline:vv.append((xx,yy,height(xx,yy)+(.006+rng.uniform(.012,.032)if top else .002)))
        ff.extend([tuple(base+k for k in reversed(range(count))),tuple(base+k for k in range(count,count*2))]+
                  [(base+k,base+(k+1)%count,base+(k+1)%count+count,base+k+count)for k in range(count)])
        material_ids.extend([0 if i%10<7 else 1 if i%10<9 else 2]*(count+2))
    chips=mesh_object('R03 retained local flywheel angular aggregate',vv,ff,damaged)
    chips.data.materials.append(plaster);chips.data.materials.append(brick)
    for poly,index in zip(chips.data.polygons,material_ids):poly.material_index=index
    objects.append(chips)
    # A grounded irregular fragment at the near-left edge supplies real low
    # working surfaces. This is actual debris, never a floating grip card.
    outline=[(.50,10.0251),(.75,10.0170),(.79,10.10),(.68,10.23),(.53,10.18)]
    top=[.255,.305,.315,.30,.28];k=len(outline)
    vertices=[(x,y,max(.004,height(x,y)-.01))for x,y in outline]+[(x,y,z)for (x,y),z in zip(outline,top)]
    faces=[tuple(reversed(range(k)))]+[(k,k+i,k+i+1)for i in range(1,k-1)]+[(i,(i+1)%k,(i+1)%k+k,i+k)for i in range(k)]
    work=mesh_object('R03 retained local flywheel exposed working fragment',vertices,faces,damaged)
    work['intended_work_contact']='Fresh low-work hands312–314 meet this grounded fragment; never the high flywheel shaft.'
    objects.append(work)
    for ob in objects:
        ob['source_visible_basis']='Local mound remains after bulk clearance283 through314; absent315. Independent retained target.'
        ob['first_visible_source_frame']=283;ob['first_absent_source_frame']=315
        ob['independent_rng_seed']=314_315
    return objects


def build_ruin(shell):
    rng=random.Random(220_281)
    rubble=photographic_material('Ground111','V2 real scanned demolition dirt and aggregate',2.8,.97,.055,tint=(1.0,.94,.90),gray_range=(.025,.17),gray_input=(.045,.35))
    broken_terrain_surface(rubble)
    damaged=photographic_material('damaged_concrete_floor_03','V2 stained broken concrete',.75,.95,.045,gray_range=(.035,.31),gray_input=(.02,.50))
    decayed=photographic_material('damaged_concrete_floor_03','V2 weathered warehouse plaster',1.75,.95,.038,tint=(.92,.94,.75),gray_range=(.035,.31),gray_input=(.015,.43))
    mottled_photographic_plaster(decayed)
    decayed_left=photographic_material('damaged_concrete_floor_03','V4 surviving pale left plaster',1.75,.95,.025,gray_range=(.035,.31),gray_input=(.015,.43))
    mottled_photographic_plaster(decayed_left,wall_role='left')
    decayed_right=photographic_material('damaged_concrete_floor_03','V4 aged warm window-wall plaster',1.75,.95,.025,gray_range=(.035,.31),gray_input=(.015,.43))
    mottled_photographic_plaster(decayed_right,wall_role='right')
    decayed_roof=photographic_material('damaged_concrete_floor_03','V4 warm surviving roof plaster and rot',2.2,.96,.035,gray_range=(.035,.31),gray_input=(.015,.43))
    mottled_photographic_plaster(decayed_roof,roof=True)
    dirty_floor=dirty_warehouse_floor();dirty_floor_objects=[]
    plaster=photographic_material('concrete_wall_008','V2 fractured pale concrete chunks',.60,.95,.05,gray_range=(.18,.65),gray_input=(.02,.50))
    wood=photographic_material('damaged_concrete_floor_03','V2 splintered pale worn timber dirt grain',.36,.97,.032,tint=(.96,.95,.91),gray_range=(.045,.45),gray_input=(.015,.5))
    brick=material('V2 weathered red brick core',(.17,.075,.04),.95)
    rust=oxidized_metal('V4 patchy oxidized scrap steel')
    steel=oxidized_metal('V4 old cast iron with warm surface oxidation',cast=True)
    for o in shell['objects']:
        if any(x in o.name for x in ['wall','pilaster','beam']):
            aging=decayed_left if 'left wall' in o.name else decayed_right if any(x in o.name for x in ['window sill wall','window head wall','wall between window'])else decayed
            o.data.materials.clear();o.data.materials.append(aging)
        if o.name=='V2 foundation floor':
            o.data.materials.clear();o.data.materials.append(dirty_floor);o['renovation_state']='DIRTY_EXPOSED_UNTIL_FLOOR_REPAIR';dirty_floor_objects.append(o)
        if any(x in o.name for x in ['pendant','diffuser','suspension']):o.hide_render=True
        if 'continuous clean ceiling' in o.name:o.hide_render=True
        if 'clean clear' in o.name:o.hide_render=True
    debris=[];roof_objects=[];vines=[]
    nx,ny=115,255;verts=[];faces=[]
    height_image=bpy.data.images.load(str(Path(__file__).resolve().parent/'materials/ambientcg_ground111/Ground111_2K-JPG_Displacement.jpg'),check_existing=False)
    height_image.scale(256,256);height_pixels=np.array(height_image.pixels[:],dtype=float).reshape(256,256,4)[:,:,0]
    for j in range(ny):
        y=.3+j*(17.2/(ny-1))
        for i in range(nx):
            x=-3.85+i*7.7/(nx-1);detail=(height_pixels[int((y/2.8%1)*255),int((x/2.8%1)*255)]-.5)*.15;verts.append((x,y,terrain_height(x,y)+detail))
    for j in range(ny-1):
        for i in range(nx-1):
            a=j*nx+i;faces.append((a,a+1,a+1+nx,a+nx))
    terrain=mesh_object('V2 continuous layered debris terrain',verts,faces,rubble);debris.append(terrain)
    for face in terrain.data.polygons:face.use_smooth=True
    # Dense consolidated fragments: authored terrain determines overall mass;
    # individual plaster flakes, timber splinters and brick cores add the
    # multi-scale broken surface that sparse primitive chunks failed to show.
    vv=[];ff=[];material_ids=[]
    for i in range(1600):
        x=rng.uniform(-3.75,3.75);y=rng.uniform(.6,17.3);z=terrain_height(x,y)
        length=rng.uniform(.035,.22) if i%18 else rng.uniform(.30,.70)
        width=length*rng.uniform(.35,.92);thick=rng.uniform(.012,.065)
        count=rng.choice([5,6,7]);corners=[(math.cos(k*math.tau/count)*length*.5*rng.uniform(.55,1.15),math.sin(k*math.tau/count)*width*.5*rng.uniform(.55,1.15)) for k in range(count)]
        rotation=Euler((rng.uniform(-.55,.55),rng.uniform(-.55,.55),rng.random()*math.tau)).to_matrix();offset=Vector((x,y,z+.04+rng.uniform(-.02,.04)))
        base=len(vv);local=[(xx,yy,zz+rng.uniform(-thick*.2,thick*.2)) for zz in [-thick/2,thick/2] for xx,yy in corners]
        vv.extend([rotation@Vector(v)+offset for v in local])
        local_faces=[tuple(reversed(range(count))),tuple(range(count,2*count))]+[(k,(k+1)%count,(k+1)%count+count,k+count) for k in range(count)]
        ff.extend([tuple(base+k for k in f) for f in local_faces]);material_ids.extend([0 if i%10<8 else 1 if i%10==8 else 2]*len(local_faces))
    fragments=mesh_object('V2 dense layered shattered plaster and brick',vv,ff,damaged);fragments.data.materials.append(plaster);fragments.data.materials.append(brick)
    for face,mat_id in zip(fragments.data.polygons,material_ids):face.material_index=mat_id
    debris.append(fragments)
    vv=[];ff=[]
    for i in range(420):
        x=rng.uniform(-3.7,3.7);y=rng.uniform(.7,17.0);z=terrain_height(x,y)+rng.uniform(.025,.09)
        length=rng.uniform(.15,.8);width=rng.uniform(.015,.075);thick=rng.uniform(.008,.035)
        outline=[(-length*.5,-width*.5),(-length*.38,-width*.53),(length*.43,-width*.5),(length*.5,-width*.15),(length*.41,width*.05),(length*.50,width*.48),(-length*.45,width*.5),(-length*.40,width*.13)]
        n=len(outline);base=len(vv);rotation=Euler((rng.uniform(-.22,.22),rng.uniform(-.22,.22),rng.random()*math.tau)).to_matrix();offset=Vector((x,y,z))
        vv.extend([rotation@Vector((xx,yy,zz))+offset for zz in [-thick*.5,thick*.5] for xx,yy in outline]);ff.extend([tuple(base+k for k in reversed(range(n))),tuple(base+k for k in range(n,2*n))]+[(base+k,base+(k+1)%n,base+(k+1)%n+n,base+k+n) for k in range(n)])
    debris.append(mesh_object('V2 tangled rotted laths and splinters',vv,ff,wood))
    # Change of method after direct visual failure of uniform low-poly
    # rubble: retain authored macro terrain, use four photographed/scanned
    # cracked-wood pieces with original UVs, normals and roughness as linked
    # geometry. No preview image or reference frame is used as scene content.
    before_scan=set(bpy.data.objects)
    scan_path=Path(__file__).resolve().parent/'ruin_assets/bark_debris_01/bark_debris_01_2k.gltf'
    bpy.ops.import_scene.gltf(filepath=str(scan_path))
    sources=sorted([o for o in set(bpy.data.objects)-before_scan if o.type=='MESH'],key=lambda ob:ob.name)
    terrain['scan_source_name_order']=json.dumps([ob.name for ob in sources])
    terrain['scan_instance_count']=230;terrain['geometry_rng_seed']=220_281
    terrain['scan_assignment_revision']='Lexical original glTF object order replaces nondeterministic set iteration; instance positions, seed, count and original scan geometry unchanged.'
    bark_material_copies={}
    for o in sources:
        bpy.context.view_layer.update();pts=[o.matrix_world@Vector(v) for v in o.bound_box]
        lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)]);center=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))
        for v in o.data.vertices:v.co=o.matrix_world@v.co-center
        o.parent=None;o.location=(0,0,-10);o.rotation_mode='XYZ';o.rotation_euler=(0,0,0);o.scale=(1,1,1);o.hide_render=True;o.hide_viewport=True
        o['asset_source']='https://polyhaven.com/a/bark_debris_01';o['asset_license']='CC0-1.0';o['derivation']='Original scanned geometry and UVs; world matrix baked, floor-centred for linked placement'
        for slot in o.material_slots:
            if slot.material is None:continue
            original=slot.material
            if original not in bark_material_copies:bark_material_copies[original]=aged_bark_material(original)
            slot.material=bark_material_copies[original]
    for i in range(230):
        src=sources[i%len(sources)];o=src.copy();o.data=src.data;bpy.context.scene.collection.objects.link(o);o.name='V2 photographed splinter '+str(i);o.hide_render=False;o.hide_viewport=False
        x=rng.uniform(-3.7,3.7);y=rng.uniform(2.8,17.1);o.location=(x,y,terrain_height(x,y)+rng.uniform(.025,.10));o.rotation_euler=(rng.uniform(-.23,.23),rng.uniform(-.23,.23),rng.random()*math.tau)
        scale=rng.uniform(.75,1.65);o.scale=(scale,)*3;debris.append(o)
    for i in range(26):
        x=rng.uniform(-3.5,3.5);y=rng.uniform(2,17);z=terrain_height(x,y)+.12
        o=rod('V2 bent exposed reinforcing bar',(x,y,z),(x+rng.uniform(-.7,.7),y+rng.uniform(.4,1.1),z+rng.uniform(.03,.25)),.012,rust,6);debris.append(o)
    # Independent seed preserves every existing terrain/scan/wreck coordinate.
    scrap_rng=random.Random(22028104);vv=[];ff=[]
    for i in range(38):
        x=scrap_rng.uniform(-3.6,3.6);y=scrap_rng.uniform(2.1,17);z=terrain_height(x,y)+.09
        length=scrap_rng.uniform(.19,.62);width=scrap_rng.uniform(.10,.31);fold=scrap_rng.uniform(.025,.10)
        transform=Euler((scrap_rng.uniform(-.3,.3),scrap_rng.uniform(-.3,.3),scrap_rng.random()*math.tau)).to_matrix();offset=Vector((x,y,z));base=len(vv)
        vv.extend(transform@Vector(p)+offset for p in [(-length/2,-width/2,0),(0,-width/2,fold),(length/2,-width*.38,.02),(-length*.46,width/2,0),(0,width*.42,fold),(length*.38,width*.46,.02)])
        ff.extend([(base,base+1,base+4,base+3),(base+1,base+2,base+5,base+4)])
    scrap=mesh_object('V4 sparse folded oxidized sheet fragments',vv,ff,rust);solid=scrap.modifiers.new('Thin actual metal edge','SOLIDIFY');solid.thickness=.003;debris.append(scrap)
    # Sourced complete wrecks retain their topology/textures. Their foot level
    # is deliberately embedded in the terrain rather than floating above it.
    wrecks=[]
    for i,(x,y,angle) in enumerate([(-2.35,7.2,math.pi/2+.15),(-2.35,11.2,math.pi/2-.12)]):
        if i==0:
            root,obs=near_wreck_nsx((x,y,.27));wrecks.append(root)
            continue
        root,obs=import_asset('wrecked-sedan',(x,y,.13),target_longest=4.55,rotation=angle)
        for o in obs:
            if o.name.split('.')[0] in ['bonnet','door_FL','door_FR','door_RR']:o.rotation_mode='XYZ'
            if o.name.split('.')[0]=='bonnet':o.rotation_euler.x=math.radians(43)
            if o.name.split('.')[0]=='door_FL':o.rotation_euler.z=math.radians(63)
            if o.name.split('.')[0]=='door_FR':o.rotation_euler.z=math.radians(-5)
            if o.name.split('.')[0]=='door_RR':o.rotation_euler.z=math.radians(-28)
        root.location.z=.38 if i==0 else .27
        for o in obs:
            if o.type!='MESH':continue
            for slot in o.material_slots:
                if not slot.material or not slot.material.use_nodes:continue
                m=slot.material.copy();slot.material=m;p=m.node_tree.nodes.get('Principled BSDF')
                if p is None:continue
                p.inputs['Metallic'].default_value=.12;p.inputs['Roughness'].default_value=.83
                if p.inputs['Base Color'].is_linked:
                    src=p.inputs['Base Color'].links[0].from_socket;hs=m.node_tree.nodes.new('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=.25;hs.inputs['Value'].default_value=.72;m.node_tree.links.new(src,hs.inputs['Color']);m.node_tree.links.new(hs.outputs[0],p.inputs['Base Color'])
        root['derivation']='Sourced wreck with hinged bonnet and doors closed to match observed wreck pose; uniform scale retained'
        dim=root['source_native_dimensions_m']
        if dim[0]>dim[1]:root.rotation_euler.z+=math.pi/2
        root.name='V2 original sourced wreck '+str(i);wrecks.append(root)
    machine,objects=source_lathe((1.7,12.5,.04))
    machine.name='V2 sourced rear machine group'
    # The near reference machine has a rounded cast housing, ribbed base,
    # four circular controls and a side handwheel: distinct functional forms.
    machine_parts=[];before=set(bpy.data.objects)
    # A low cast foot supports the body without protruding into the operator's
    # kneeling floor area. BottomZ .18 is unchanged; topZ .325 exactly meets
    # the block underside. The old .26m slab hid both shoe contours atF299.
    # Keep the block, cooling ribs, grips and rigid engine stage unchanged.
    box('V2 near engine cast base',(2.25,8.85,.2525),(1.45,1.18,.145),steel,.025)
    box('V2 near engine block',(2.25,8.85,.75),(1.25,1.10,.85),steel,.12)
    rod('V2 near engine rounded upper housing',(1.66,8.85,1.23),(2.84,8.85,1.23),.35,steel,40)
    for i in range(6):box('V2 near engine cooling rib',(1.74+i*.20,8.18,.70),(.045,.15,.74),steel,.012)
    gauge=material('V2 old machine dirty ivory gauge dials',(.12,.115,.09),.92,0)
    gp=gauge.node_tree.nodes.get('Principled BSDF');gp.inputs['Specular IOR Level'].default_value=.15
    for i in range(4):
        x=2.05+i*.18
        rod('V2 engine dark gauge bezel',(x,8.495,1.28),(x,8.445,1.28),.053,steel,28)
        rod('V2 engine front control dial',(x,8.443,1.28),(x,8.438,1.28),.042,gauge,28)
        rod('V2 engine gauge dark needle',(x-.016,8.435,1.271),(x+.017,8.435,1.294),.002,steel,5)
    engine_parts=list(set(bpy.data.objects)-before)
    before_wheel=set(bpy.data.objects)
    wheel('V2 near machine hand wheel',(3.13,8.88,1.10),.24,steel,'X')
    near_side_wheel=list(set(bpy.data.objects)-before_wheel)
    before_flywheel=set(bpy.data.objects)
    wheel('V2 rear lathe large flywheel',(-.2,12.4,1.58),.50,steel,'Y')
    rod('V2 rear flywheel stand',(-.2,12.55,.2),(-.2,12.55,1.58),.12,steel,16)
    flywheel_parts=list(set(bpy.data.objects)-before_flywheel)
    machine_parts=list(set(bpy.data.objects)-before)
    # Exposed brick patches and the near discarded cast cover are visible
    # reference landmarks, separate from arbitrary debris distribution.
    before=set(bpy.data.objects)
    brick_patch=photographic_material('damaged_concrete_floor_03','V2 exposed dirty grey-red masonry',.38,.96,.025,tint=(.52,.44,.37),gray_range=(.13,.50),gray_input=(.02,.5))
    for x,span in [(-.75,.55),(2.5,.52)]:
        for row in range(23):
            for col in range(2):
                xx=x+(col-.5)*span/2+(row%2)*.06
                box('V2 exposed back masonry brick',(xx,17.935,.16+row*.18),(span/2-.018,.07,.15),brick_patch,.005)
    for row in range(17):
        for col in range(3):box('V2 exposed left pier masonry',(-3.94,10.05+(col-1)*.23+(row%2)*.08,.25+row*.18),(.075,.212,.15),brick_patch,.005)
    masonry_parts=list(set(bpy.data.objects)-before)
    before_cover=set(bpy.data.objects)
    # Source F310/311 is an open metal tub. Keep the existing authored base
    # and ribs, add the observed thin sides and rim. The old placement above
    # debris height would leave it floating after F283, so its base is on the
    # actual slab and early rubble may naturally occlude the lower half.
    z=.08
    cover=box('V2 discarded near cast iron cover',(2.4,4.6,z),(.80,1.12,.11),steel,.035)
    for k in range(7):rod('V2 cast cover raised reinforcing line',(2.07+k*.095,4.11,z+.07),(2.07+k*.095,5.08,z+.07),.012,rust,8)
    for yy in [4.18,4.42,4.66,4.90]:rod('V2 cast cover crossing rib',(2.06,yy,z+.07),(2.73,yy,z+.07),.012,rust,8)
    tub=photographic_material('damaged_concrete_floor_03','V4 worn dull galvanised cleanup tub',.62,.76,.007,tint=(.92,.89,.80),gray_range=(.13,.34),gray_input=(.015,.43))
    tub.node_tree.nodes.get('Principled BSDF').inputs['Metallic'].default_value=.45
    bottom=[(2.04,4.08,.10),(2.76,4.08,.10),(2.76,5.12,.10),(2.04,5.12,.10)]
    top=[(1.96,4.02,.46),(2.84,4.02,.46),(2.84,5.18,.46),(1.96,5.18,.46)]
    sides=mesh_object('V4 cleanup tub tapered thin sides',bottom+top,[(i,(i+1)%4,(i+1)%4+4,i+4)for i in range(4)],tub)
    solid=sides.modifiers.new('Actual thin folded tub wall','SOLIDIFY');solid.thickness=.009
    for i in range(4):rod('V4 cleanup tub folded rim',top[i],top[(i+1)%4],.014,tub,12)
    for x in (1.945,2.855):
        points=[(x,4.38,.40),(x,4.38,.57),(x,4.58,.60),(x,4.78,.57),(x,4.78,.40)]
        for a,b in zip(points,points[1:]):rod('V4 cleanup tub raised handle',a,b,.013,tub,10)
    cover_parts=list(set(bpy.data.objects)-before_cover)
    machine_parts.extend(set(bpy.data.objects)-before)
    pipe_root,pipe_objects=source_cleanup_equipment('pipe_bank',(-1.2,15.65,.025))
    riser_root,riser_objects=source_cleanup_equipment('pipe_riser',(-1.25,15.43,.025))
    window_root,window_objects=source_cleanup_equipment('window_equipment',(3.12,9.65,.025))
    machine_parts.extend(pipe_objects+riser_objects+window_objects)
    cover_root=cleanup_control('cover',cover_parts,(2.4,4.6,0))
    local_mound_parts=local_flywheel_cleanup_mound(rubble,damaged,plaster,brick)
    local_mound_root=cleanup_control('local_mound',local_mound_parts,(0,0,0))
    machine_parts.extend(local_mound_parts)
    engine_root=cleanup_control('engine',engine_parts,(2.25,8.85,0))
    flywheel_root=cleanup_control('flywheel',flywheel_parts,(-.2,12.55,0))
    side_wheel_root=cleanup_control('near_side_wheel',near_side_wheel,(3.13,8.88,0))
    cleanup_groups={'cover':[cover_root]+cover_parts,'engine':[engine_root]+engine_parts,
                    'near_side_wheel':[side_wheel_root]+near_side_wheel,
                    'lathe':[machine]+list(machine.children_recursive),
                    'flywheel':[flywheel_root]+flywheel_parts,
                    'pipe_bank':[pipe_root]+pipe_objects,
                    'pipe_riser':[riser_root]+riser_objects,
                    'window_equipment':[window_root]+window_objects,
                    'local_mound':[local_mound_root]+local_mound_parts,'masonry':masonry_parts}
    cleanup_roots={'cover':cover_root,'engine':engine_root,'near_side_wheel':side_wheel_root,
                   'lathe':machine,'flywheel':flywheel_root,'pipe_bank':pipe_root,'pipe_riser':riser_root,'window_equipment':window_root,'local_mound':local_mound_root}
    first_absent={'near_side_wheel':311,'cover':312,'engine':314,'lathe':320,
                  'window_equipment':322,'flywheel':324,'pipe_bank':326,'pipe_riser':327,'local_mound':315}
    for key,group in cleanup_groups.items():
        for ob in group:
            ob['cleanup_group']=key
            if key in first_absent:
                ob['last_visible_source_frame']=first_absent[key]-1
                ob['first_absent_source_frame']=first_absent[key]
    groups_seen=[ob for group in cleanup_groups.values()for ob in group]
    if len(set(groups_seen))!=len(groups_seen):raise RuntimeError('Cleanup groups must be disjoint')
    # Exact Boolean openings use explicitly jagged polygon boundaries rather
    # than a grid-cell mask, which produced staircase holes in attempt1.
    holes=[(-.9,7.8,.68,.8),(.1,9.4,.65,.9),(2.3,11.8,.55,.72),(-1.6,15.7,.5,.7)]
    roof=box('V2 physically perforated deteriorated roof',(0,9,4.85),(8,18,.16),decayed_roof)
    for index,(cx,cy,rx,ry) in enumerate(holes):
        n=34;boundary=[]
        for k in range(n):
            a=k*math.tau/n;r=1+.11*math.sin(a*3+.3)+.18*math.cos(a*2+index)+rng.uniform(-.17,.17)
            boundary.append((cx+rx*r*math.cos(a),cy+ry*r*math.sin(a)))
        vv=[(x,y,z) for z in [4.3,5.4] for x,y in boundary];ff=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(k,(k+1)%n,(k+1)%n+n,k+n) for k in range(n)]
        cutter=mesh_object('V2 temporary exact roof opening',vv,ff,decayed);mod=roof.modifiers.new('Irregular physical roof opening '+str(index),'BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter;bpy.context.view_layer.objects.active=roof;bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(cutter,do_unlink=True)
    roof_objects.append(roof)
    # Source F334/335 retains the near perforated slab through the actual
    # Y9.25 cross-beam; the panel behind it has already been removed. This is
    # a native mesh state, not a mask or a camera-specific background image.
    partial=roof.copy();partial.data=roof.data.copy();bpy.context.scene.collection.objects.link(partial)
    partial.name='V4 near damaged roof retained F334 F335'
    bm=bmesh.new();bm.from_mesh(partial.data)
    cut=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.000001,
                              plane_co=(0,.25,0),plane_no=(0,1,0),clear_outer=True,clear_inner=False)
    edges=[e for e in cut['geom_cut']if isinstance(e,bmesh.types.BMEdge)and e.is_boundary]
    if edges:bmesh.ops.holes_fill(bm,edges=edges,sides=0)
    bm.to_mesh(partial.data);bm.free();partial.data.update();partial.hide_render=True;partial.hide_viewport=True
    partial['source_visible_frames']=[334,335];partial['roof_retained_through_world_y']=9.25
    early_clean=[o.name for o in shell['objects']if o.get('source_restore_frame')==332]
    # New independent vegetation seed cannot perturb terrain, fragment, scan,
    # bar or roof-hole positions. Stems attach to the actual roof boundary.
    vines.extend(wispy_hanging_vegetation(roof,holes))
    if any(ob.name=='V2 personnel door' for ob in shell['objects']):
        # S09 exterior entry has its own decayed header/jamb strands. This
        # conditional does not add front vegetation to interior F220 builds.
        vines.extend(wispy_hanging_vegetation(roof,[(.35,-.10,.28,.12)],entry=True))
    # Some panes are intact, others have real triangular remnants.
    for i,o in enumerate([x for x in shell['objects'] if 'clear glazing' in x.name]):
        if i%3!=2:o.hide_render=True
    result={'debris':debris,'wrecks':wrecks,'machine_roots':[machine],'machine_parts':machine_parts,
            'cleanup_groups':cleanup_groups,'cleanup_roots':cleanup_roots,
            'cleanup_first_absent':first_absent,'cleanup_first_visible':{'local_mound':283},'roof':roof_objects,'roof_partial':[partial],
            'early_clean_source_names':early_clean,'vines':vines,
            'dirty_floor':dirty_floor_objects,'dirty_floor_objects':dirty_floor_objects,'dirty_floor_material':dirty_floor}
    return result
