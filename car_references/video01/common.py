"""Native 3D locations and photographic materials for Selling Your First Car.

Geometry is reconstructed from the attached reference's scene requirements.
Downloaded sources are locked in assets/manifest.json.  No reference pixels,
old beauty frames, or generated images are inputs to a Blender material.
Asset placement/material routines adapt the useful Dream House V2 approach,
with source-specific provenance instead of its generic CC0 import label.
"""
from pathlib import Path
import json
import math
import random
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
REPO = ROOT.parent
_templates = {}
_palm_templates = {}
_manifest = None


def clear_scene(width, height, samples):
    global _templates, _palm_templates
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    _templates = {}; _palm_templates = {}
    for group in [bpy.data.meshes, bpy.data.curves, bpy.data.materials,
                  bpy.data.cameras, bpy.data.lights, bpy.data.images]:
        for item in list(group):
            if item.users == 0 and not getattr(item, 'packed_file', None):
                group.remove(item)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.transparent_max_bounces = 24
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.frame_start = 0
    scene.frame_end = 622
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()
    layers = tree.nodes.new('CompositorNodeRLayers')
    exposure = tree.nodes.new('CompositorNodeExposure'); exposure.name = 'Reference fade'
    glare = tree.nodes.new('CompositorNodeGlare'); glare.glare_type = 'FOG_GLOW'
    glare.quality = 'HIGH'; glare.threshold = 1.7; glare.size = 7
    out = tree.nodes.new('CompositorNodeComposite')
    tree.links.new(layers.outputs['Image'], exposure.inputs['Image'])
    tree.links.new(exposure.outputs['Image'], glare.inputs['Image'])
    tree.links.new(glare.outputs['Image'], out.inputs['Image'])
    scene['production_stage'] = 'VIDEO01_ENVIRONMENT_CANDIDATE'
    scene['no_reference_pixels_in_materials'] = True
    return scene


def mat(name, color, rough=.6, metal=0, emission=0):
    existing = bpy.data.materials.get(name)
    if existing: return existing
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*color[:3], 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emission:
        p.inputs['Emission Color'].default_value = (*color[:3], 1)
        p.inputs['Emission Strength'].default_value = emission
    return m


def box(name, loc, size, material=None, bevel=0, rotation=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    ob = bpy.context.object; ob.name = name
    ob.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.rotation_euler.z = rotation
    if material: ob.data.materials.append(material)
    if bevel:
        modifier = ob.modifiers.new('Physically rounded edges', 'BEVEL')
        modifier.width = bevel; modifier.segments = 2
        modifier = ob.modifiers.new('Weighted corner normals', 'WEIGHTED_NORMAL')
    return ob


def cylinder(name, loc, radius, depth, material, vertices=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    ob = bpy.context.object; ob.name = name; ob.data.materials.append(material)
    for face in ob.data.polygons: face.use_smooth = True
    return ob


def rod(name, a, b, radius, material, vertices=12):
    a = Vector(a); b = Vector(b)
    ob = cylinder(name, (a + b)/2, radius, (b-a).length, material, vertices)
    ob.rotation_euler = (b-a).to_track_quat('Z', 'Y').to_euler()
    return ob


def path_curve(name, points, radius, material):
    data = bpy.data.curves.new(name, 'CURVE'); data.dimensions = '3D'
    data.resolution_u = 12; data.bevel_depth = radius; data.bevel_resolution = 2
    spline = data.splines.new('BEZIER'); spline.bezier_points.add(len(points)-1)
    for p, value in zip(spline.bezier_points, points):
        p.co = value; p.handle_left_type = p.handle_right_type = 'AUTO'
    ob = bpy.data.objects.new(name, data); bpy.context.scene.collection.objects.link(ob)
    data.materials.append(material)
    return ob


def locator(name, location, parent=None):
    ob = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(ob)
    ob.location = location; ob.parent = parent
    ob.empty_display_type = 'PLAIN_AXES'; ob.empty_display_size = .14
    ob.hide_render = True; ob['role'] = 'future_character_contact'
    return ob


def _entry(slug):
    global _manifest
    if _manifest is None:
        _manifest = {a['id']: a for a in json.loads((ASSETS/'manifest.json').read_text())['assets']}
    return _manifest[slug]


def import_asset(slug, location=(0,0,0), height=None, scale=1, yaw=0, name=None):
    """Import a single asset; repeat instances share geometry and materials."""
    entry = _entry(slug)
    if slug not in _templates:
        path = REPO / entry['path']
        decoded = path.parent/'decoded'/path.name
        if entry.get('decode'): path = decoded
        if not path.exists(): raise FileNotFoundError(path)
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(path))
        objects = list(set(bpy.data.objects)-before)
        root = bpy.data.objects.new('SOURCE_'+slug, None)
        bpy.context.scene.collection.objects.link(root)
        for ob in objects:
            if ob.parent not in objects: ob.parent = root
            ob.animation_data_clear()
            ob['asset_id'] = slug; ob['asset_source'] = entry['source_page']
            ob['asset_license'] = entry['license']; ob['asset_sha256'] = entry['sha256']
        bpy.context.view_layer.update()
        points = [ob.matrix_world@Vector(c) for ob in objects if ob.type == 'MESH' for c in ob.bound_box]
        low = Vector([min(v[i] for v in points) for i in range(3)])
        high = Vector([max(v[i] for v in points) for i in range(3)])
        origin = Vector(((low.x+high.x)/2, (low.y+high.y)/2, low.z))
        for ob in objects:
            if ob.parent == root: ob.location -= origin
        _templates[slug] = (root, objects, high-low)
    else:
        original, originals, dimensions = _templates[slug]
        root = bpy.data.objects.new('INSTANCE_'+slug, None)
        bpy.context.scene.collection.objects.link(root)
        mapping = {original: root}; objects = []
        for old in originals:
            new = old.copy(); bpy.context.scene.collection.objects.link(new)
            mapping[old] = new; objects.append(new)
        for old, new in zip(originals, objects): new.parent = mapping.get(old.parent, root)
    _, _, dimensions = _templates[slug]
    root.name = name or ('V01 '+slug)
    factor = height/dimensions.z if height else scale
    root.scale = (factor,)*3; root.location = location; root.rotation_euler.z = yaw
    root['asset_id'] = slug; root['source_page'] = entry['source_page']; root['license'] = entry['license']
    root['native_dimensions'] = list(dimensions)
    return root, objects


def foliage_materials(objects):
    """Retain alpha and leaf texture; avoid baked vertex AO being lit twice."""
    for ob in objects:
        if ob.type != 'MESH': continue
        for m in ob.data.materials:
            if not m or not m.use_nodes or m.get('car_leaf_adjusted'): continue
            p = m.node_tree.nodes.get('Principled BSDF')
            if p is None: continue
            leaf = p.inputs['Alpha'].is_linked or any(v in m.name.lower() for v in ['leaf','foliage','frond'])
            if not leaf: continue
            p.inputs['Roughness'].default_value = .8
            if 'Transmission Weight' in p.inputs: p.inputs['Transmission Weight'].default_value = .05
            m['car_leaf_adjusted'] = True


def palm(location, height=15, yaw=0, variety='PWA'):
    """Reuse the exact separate Washington/date/royal/coconut source meshes."""
    if not _palm_templates:
        entry = _entry('nature-palm-kit'); before=set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(REPO/entry['path']))
        imported=list(set(bpy.data.objects)-before)
        for key in ['PCO','PDT','PRY','PWA']:
            objects=[ob for ob in imported if ob.name.startswith(key)]
            if not objects: continue
            bpy.context.view_layer.update()
            coords=[ob.matrix_world@Vector(v) for ob in objects if ob.type=='MESH' for v in ob.bound_box]
            low=Vector([min(v[i] for v in coords) for i in range(3)])
            high=Vector([max(v[i] for v in coords) for i in range(3)])
            pivot=Vector(((low.x+high.x)/2,(low.y+high.y)/2,low.z))
            snapshots=[]
            for ob in objects:
                world=ob.matrix_world.copy(); world.translation-=pivot
                snapshots.append((ob.data,world,ob.name))
            _palm_templates[key]=(snapshots,high.z-low.z)
        for ob in imported: bpy.data.objects.remove(ob,do_unlink=True)
    snapshots,native_height=_palm_templates[variety]
    root=locator('V01 palm '+variety,location);root.hide_render=False
    root.rotation_euler.z=yaw;root.scale=(height/native_height,)*3
    objs=[]
    for mesh,matrix,name in snapshots:
        ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob)
        ob.parent=root;ob.matrix_parent_inverse.identity();ob.matrix_basis=matrix;objs.append(ob)
        ob['asset_id']='nature-palm-kit';ob['asset_license']='CC0-1.0'
    foliage_materials(objs)
    return root


def photo_material(asset, name, tile=2.5, dark=False):
    existing=bpy.data.materials.get(name)
    if existing:return existing
    m=mat(name,(.22,.22,.21),.85)
    nodes=m.node_tree.nodes;links=m.node_tree.links;p=nodes.get('Principled BSDF')
    tc=nodes.new('ShaderNodeTexCoord'); anchor=bpy.data.objects.get('World texture coordinates')
    if anchor is None:anchor=locator('World texture coordinates',(0,0,0))
    tc.object=anchor
    scale=nodes.new('ShaderNodeVectorMath');scale.operation='SCALE';scale.inputs[3].default_value=1/tile
    links.new(tc.outputs['Object'],scale.inputs[0])
    for suffix,socket in [('diff','Base Color'),('rough','Roughness'),('disp',None)]:
        path=ASSETS/'maps'/asset/(asset+'_'+suffix+'_2k.jpg')
        if not path.exists():raise FileNotFoundError(path)
        tex=nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(path),check_existing=True)
        tex.projection='BOX';tex.projection_blend=.12;links.new(scale.outputs[0],tex.inputs['Vector'])
        if suffix!='diff':tex.image.colorspace_settings.name='Non-Color'
        if suffix=='diff' and dark:
            ramp=nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.022,.020,.018,1)
            ramp.color_ramp.elements[1].color=(.19,.17,.145,1)
            ramp.color_ramp.elements[0].position=.02;ramp.color_ramp.elements[1].position=.4
            links.new(tex.outputs['Color'],ramp.inputs[0]);links.new(ramp.outputs['Color'],p.inputs[socket])
        elif socket:links.new(tex.outputs['Color'],p.inputs[socket])
        else:
            bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.35
            bump.inputs['Distance'].default_value=.008 if dark else .004
            links.new(tex.outputs['Color'],bump.inputs['Height']);links.new(bump.outputs[0],p.inputs['Normal'])
    m['asset_source']='https://polyhaven.com/a/'+asset;m['asset_license']='CC0-1.0'
    return m


def text3d(name, value, location, size, material, rotation=(math.pi/2,0,0), align='CENTER', font=None):
    data=bpy.data.curves.new(name,'FONT');data.body=value;data.size=size;data.align_x=align
    data.align_y='CENTER';data.extrude=.001
    if font and Path(font).exists():data.font=bpy.data.fonts.load(str(font),check_existing=True)
    ob=bpy.data.objects.new(name,data);bpy.context.scene.collection.objects.link(ob)
    ob.location=location;ob.rotation_euler=rotation;data.materials.append(material)
    return ob


def camera(loc, target, lens=40, roll=0, focus=None):
    data=bpy.data.cameras.new('Reference camera');ob=bpy.data.objects.new('Reference camera',data)
    bpy.context.scene.collection.objects.link(ob);ob.location=loc
    direction=Vector(target)-Vector(loc);ob.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
    ob.rotation_euler.rotate_axis('Z',roll)
    data.lens=lens;data.sensor_width=36;data.sensor_fit='HORIZONTAL';data.clip_start=.025;data.clip_end=2500
    if focus is not None:
        data.dof.use_dof=True;data.dof.focus_distance=float(focus);data.dof.aperture_fstop=4
    bpy.context.scene.camera=ob
    return ob


def setup_lighting(mode='golden', progress=0):
    scene=bpy.context.scene
    old=bpy.data.worlds.get('Car reference world')
    world=old or bpy.data.worlds.new('Car reference world');world.use_nodes=True;scene.world=world
    n=world.node_tree.nodes;l=world.node_tree.links;n.clear()
    out=n.new('ShaderNodeOutputWorld');bg=n.new('ShaderNodeBackground');l.new(bg.outputs[0],out.inputs[0])
    if mode in ['night','neon','night_bridge']:
        bg.inputs[0].default_value=(.008,.016,.045,1);bg.inputs[1].default_value=.22
        color=(.34,.46,1);energy=.22;angle=10
        if mode=='night_bridge':
            hdr=ASSETS/'sky/kloofendal_48d_partly_cloudy_puresky_2k.hdr'
            env=n.new('ShaderNodeTexEnvironment');env.image=bpy.data.images.load(str(hdr),check_existing=True)
            tint=n.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1
            tint.inputs[2].default_value=(.025,.05,.10,1)
            l.new(env.outputs[0],tint.inputs[1]);l.new(tint.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.35
    elif mode=='garage':
        bg.inputs[0].default_value=(.22,.20,.145,1);bg.inputs[1].default_value=.3
        color=(1,.88,.64);energy=.15;angle=32
    else:
        sky=n.new('ShaderNodeTexSky');sky.sky_type='NISHITA';sky.sun_disc=True
        if mode in ['sunset','beach']:
            elevation=11-16*progress if mode=='beach' else 9
            color=(1,.68-.46*progress,.32-.24*progress)
            energy=(2*(1-progress)**1.4 if elevation>0 else 0) if mode=='beach' else 1.75
            angle=elevation
            sky.air_density=1.3;sky.dust_density=2.4
        elif mode in ['overcast','mall_lot']:
            elevation=38;color=(1,.94,.8);energy=1.4;angle=elevation
            sky.air_density=2.3;sky.dust_density=3
        else:
            elevation=8 if mode=='golden' else 38
            color=(1,.68,.35) if mode=='golden' else (1,.88,.67)
            energy=2.4 if mode=='golden' else 2.7;angle=elevation
            sky.air_density=1.15;sky.dust_density=1.3
        sky.sun_elevation=math.radians(max(-4,elevation));sky.sun_rotation=math.radians(130)
        sky.sun_intensity=.65;sky.altitude=50
        # Inherit the photographed cloud source already verified in V2.
        # Nishita supplies sun-height colour, while the HDRI retains actual
        # cloud structure needed by this reference. This is a licensed sky,
        # never a reference-video frame or a generated image.
        hdr=ASSETS/'sky/kloofendal_48d_partly_cloudy_puresky_2k.hdr'
        if hdr.exists():
            env=n.new('ShaderNodeTexEnvironment');env.image=bpy.data.images.load(str(hdr),check_existing=True)
            coords=n.new('ShaderNodeTexCoord');mapping=n.new('ShaderNodeMapping')
            mapping.inputs['Rotation'].default_value.z=1.25+(.08*progress if mode=='beach' else 0)
            l.new(coords.outputs['Generated'],mapping.inputs['Vector']);l.new(mapping.outputs['Vector'],env.inputs['Vector'])
            tint=n.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1
            tint.inputs[2].default_value=(*(color if mode in ['sunset','beach'] else (1,.93,.82)),1)
            l.new(env.outputs[0],tint.inputs[1])
            mix=n.new('ShaderNodeMixRGB');mix.inputs[0].default_value=.22
            l.new(tint.outputs[0],mix.inputs[1]);l.new(sky.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],bg.inputs[0])
            if mode=='beach':
                # The film's time lapse ends in strong orange/magenta at the
                # horizon with a lavender upper sky. Native directional color
                # grading retains the photographed cloud detail as it moves.
                sep=n.new('ShaderNodeSeparateXYZ');l.new(coords.outputs['Generated'],sep.inputs[0])
                dusk=n.new('ShaderNodeValToRGB');r=dusk.color_ramp
                for e in list(r.elements)[1:]:r.elements.remove(e)
                values=[(0.,(.26,.006,.10,1)),(.06,(1,.10,.006,1)),(.20,(.52,.26,.28,1)),(.43,(.25,.25,.42,1)),(1.,(.10,.14,.30,1))]
                r.elements[0].position=values[0][0];r.elements[0].color=values[0][1]
                for pos,col in values[1:]:r.elements.new(pos).color=col
                l.new(sep.outputs['Z'],dusk.inputs[0])
                cloud_bw=n.new('ShaderNodeRGBToBW');l.new(env.outputs[0],cloud_bw.inputs[0])
                cloud=n.new('ShaderNodeMapRange');cloud.inputs['From Min'].default_value=0
                cloud.inputs['From Max'].default_value=1;cloud.inputs['To Min'].default_value=.72;cloud.inputs['To Max'].default_value=1.25
                l.new(cloud_bw.outputs[0],cloud.inputs[0])
                shade=n.new('ShaderNodeMixRGB');shade.blend_type='MULTIPLY';shade.inputs[0].default_value=1
                l.new(dusk.outputs[0],shade.inputs[1]);l.new(cloud.outputs[0],shade.inputs[2])
                timeline=n.new('ShaderNodeMixRGB');timeline.inputs[0].default_value=max(0,min(1,(progress-.35)/.60))
                l.new(mix.outputs[0],timeline.inputs[1]);l.new(shade.outputs[0],timeline.inputs[2]);l.new(timeline.outputs[0],bg.inputs[0])
        else:l.new(sky.outputs[0],bg.inputs[0])
        bg.inputs[1].default_value=.55 if mode=='golden' else .42
        if mode=='golden':
            # Reference car remains readable against the low sun. A separate
            # environment-light strength retains sky exposure while restoring
            # open-sky fill/reflections on the camera-facing red panels.
            lighting=n.new('ShaderNodeBackground');lighting.name='Open sky lighting'
            if bg.inputs[0].is_linked:l.new(bg.inputs[0].links[0].from_socket,lighting.inputs[0])
            lighting.inputs[1].default_value=.85
            rays=n.new('ShaderNodeLightPath');mix_bg=n.new('ShaderNodeMixShader')
            l.new(rays.outputs['Is Camera Ray'],mix_bg.inputs[0])
            l.new(lighting.outputs[0],mix_bg.inputs[1]);l.new(bg.outputs[0],mix_bg.inputs[2])
            l.new(mix_bg.outputs[0],out.inputs[0])
    sun_data=bpy.data.lights.new('Directional sunlight','SUN');sun_data.energy=energy
    sun_data.color=color;sun_data.angle=math.radians(2.0 if mode=='golden' else 1.0)
    sun=bpy.data.objects.new(sun_data.name,sun_data);scene.collection.objects.link(sun)
    ray=Vector((449,-600,-92)) if mode=='golden' else Vector((.8,-.45,-math.tan(math.radians(max(1,angle)))))
    if mode=='beach':ray=Vector((-80,600,-max(.1,115-150*progress)))
    sun.rotation_euler=ray.to_track_quat('-Z','Y').to_euler()
    if mode=='golden':
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=5,location=(-449,600,92))
        disc=bpy.context.object;disc.name='Low warm sun disc';disc.visible_shadow=False
        disc.data.materials.append(mat('Low sun luminous disc',(1,.65,.31),1,emission=75))
    if mode=='beach':
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=5,location=(80,-600,115-150*progress))
        disc=bpy.context.object;disc.name='Beach setting sun';disc.visible_shadow=False
        disc.data.materials.append(mat('Beach sunset solar disc',(1,.62,.27),1,emission=35))
    return world


def area_light(name, loc, target, energy, size, color=(1,1,1), size_y=None):
    data=bpy.data.lights.new(name,'AREA');data.energy=energy;data.color=color;data.shape='RECTANGLE'
    data.size=size;data.size_y=size if size_y is None else size_y
    ob=bpy.data.objects.new(name,data);bpy.context.scene.collection.objects.link(ob);ob.location=loc
    ob.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return ob


def ground(width=180,length=300):
    return box('V01 continuous paved ground',(0,20,-.09),(width,length,.16),
               photo_material('concrete_floor_02','V01 worn asphalt',1.6,True))


def hills():
    material=mat('Distant dry scrub hills',(.15,.135,.085),1)
    rng=random.Random(416)
    # Camera-visible terrain profile, native mesh instead of an image card.
    for center in [(-170,-180),(80,-190),(180,-80)]:
        vertices=[];faces=[];count=22
        for j in range(count):
            for i in range(count):
                x=(i/(count-1)-.5)*260;y=(j/(count-1)-.5)*120
                z=max(0,45*(1-(x/150)**2)*(1-(y/75)**2))+rng.uniform(-4,4)
                vertices.append((center[0]+x,center[1]+y,z-7))
        for j in range(count-1):
            for i in range(count-1):
                a=j*count+i;faces.append((a,a+1,a+count+1,a+count))
        mesh=bpy.data.meshes.new('Observed distant hillside');mesh.from_pydata(vertices,[],faces);mesh.materials.append(material)
        ob=bpy.data.objects.new('Observed distant hillside',mesh);bpy.context.scene.collection.objects.link(ob)
        for face in mesh.polygons:face.use_smooth=True


def skyline():
    # R01 showed nearby office blocks swallowing the sky. The source instead
    # has a distant compact downtown cluster behind the car at F101. Preserve
    # metre dimensions and move it to its observed angular scale (~0.15H).
    for x,y,h in [(-350,670,42),(-310,760,49),(-210,760,55),(-85,780,40),
                  (-30,690,47),(-600,40,52),(-650,180,65),(-520,-90,44),
                  (-132,490,32),(-248,480,28),(-310,500,25),(-75,510,26)]:
        import_asset('office-tower',(x,y,0),height=h,yaw=.22)
    glass=mat('Downtown charcoal glass',(.023,.026,.025),.32,.35)
    trim=mat('Downtown pale vertical edges',(.33,.31,.27),.68,.15)
    # Specific octagonal/slab silhouettes are reconstructed as geometry.
    # Back-projected from F101 roof centres through the corrected actual
    # portrait camera, all at y625m. These world-space anchors also parallax
    # correctly when other shots view the same cluster.
    for x,y,h,r in [(-234.54,625,109.15,9.84),(-208.86,625,107.51,13.02),
                      (-179.31,625,78.97,8.30),(-147.19,625,103.28,12.96)]:
        tower=cylinder('Downtown dark octagonal tower',(x,y,h/2),r,h,glass,8)
        for poly in tower.data.polygons:poly.use_smooth=False
        for j in range(8):
            a=math.tau*j/8
            box('Downtown vertical edge',(x+(r+.05)*math.cos(a),y+(r+.05)*math.sin(a),h/2),(.27,.27,h),trim)
        for z in range(4,int(h),4):
            seam=cylinder('Subtle downtown floor seam',(x,y,z),r+.01,.07,trim,8)
            for poly in seam.data.polygons:poly.use_smooth=False
        cylinder('Downtown rooftop rim',(x,y,h+.4),r+.3,.8,trim,8)
    # The lower ochre building under construction is distinct from the dark
    # towers. Frame, slab edges and crane are real native geometry.
    ochre=mat('Construction yellow sheeting',(.40,.25,.055),.88)
    concrete=mat('Distant construction concrete',(.26,.24,.20),.9)
    x,y=-288.33,625
    box('Ochre construction upper wrap',(x,y,64),(26,23,43),ochre)
    for z in range(4,86,4):box('Exposed construction slab',(x,y,z),(28,25,.6),concrete)
    for dx in [-12,0,12]:
        for dy in [-10,10]:box('Construction frame column',(x+dx,y+dy,43),(.7,.7,86),concrete)
    metal=mat('Distant tower crane',(.31,.30,.24),.7,.25)
    rod('Crane mast',(x-4,y,85),(x-4,y,101),.25,metal)
    rod('Crane jib',(x-4,y,99),(x+35,y,99),.22,metal)


def parking_lines(xmin=-15,xmax=16,ymin=-16,ymax=28):
    yellow=mat('Worn yellow parking paint',(.57,.35,.055),.9)
    # Actual parking bays, not an unbroken grid crossing the parked car or
    # the whole foreground. The car sits between the first two stall lines.
    for x in range(xmin,xmax,3):
        for y in [2,16]:box('Yellow parking bay line',(x+1.5,y,.004),(.075,7,.006),yellow)
    for y in [5.5,19.5]:box('Yellow parking back line',((xmin+xmax)/2,y,.006),(xmax-xmin,.075,.006),yellow)


def fence(a,b,height=1.1):
    metal=mat('Weathered perimeter steel',(.23,.24,.23),.62,.6)
    a=Vector(a);b=Vector(b);delta=b-a
    for i in range(int(delta.length/3)+1):
        pos=a+delta*(i/max(1,int(delta.length/3)))
        rod('Fence post',pos,pos+Vector((0,0,height)),.028,metal)
    for z in [.3,height]:rod('Fence rail',a+Vector((0,0,z)),b+Vector((0,0,z)),.022,metal)


def lookout():
    ground(140,150);parking_lines();hills();skyline()
    fence((-26,-25,0),(-26,34,0));fence((-26,34,0),(35,34,0))
    for pos,h,var in [((10,5,0),15,'PWA'),((18,-9,0),18,'PRY'),((-13,8,0),17,'PWA'),((25,18,0),16,'PDT'),((-20,-24,0),14,'PWA')]:palm(pos,h,.6,var)
    root,objs=import_asset('plane-tree',(10,10,0),height=11);foliage_materials(objs)
    root,objs=import_asset('plane-tree',(-17,-16,0),height=9);foliage_materials(objs)
    for loc,h in [((-13.5,22,-.7),3.7),((-15.5,25,-.5),3.0),((-12,25,-.6),3.1)]:
        root,objs=import_asset('plane-tree',loc,height=h);foliage_materials(objs)
    for loc,yaw in [((-10,5,0),0),((22,-5,0),.1),((26,-28,0),0)]:import_asset('utility-pole',loc,height=10,yaw=yaw)
    metal=mat('Sign frame steel',(.10,.10,.08),.65,.5)
    for x,y,label,col in [(15,-5,'PARK\nHERE',(.02,.12,.25)),(22,-6,'MILK',(.25,.12,.075))]:
        rod('Sign pole',(x,y,0),(x,y,9),.12,metal)
        sign=box(label+' sign panel',(x,y,8.2),(3.0,.15,2.4),mat(label+' board',col,.7),.04)
        text3d(label,label,(x,y-.09,8.2),.65,mat('Sign cream type',(.85,.72,.42),.6))
    import_asset('billboard-tower',(27,7,0),height=13,yaw=math.pi/2)
    import_asset('roadside-motel',(40,-29,0),height=8,yaw=math.pi/2)
    return {'ground_z':0,'seller_photo':(2,-4,0),'car_origin':(0,0,0)}


def street(city=True,neon=False):
    if not city:return sunset_road()
    ground(100,380)
    pavement=photo_material('concrete_floor_02','Pale sidewalk',2.8)
    paint=mat('Centerline yellow',(.65,.4,.055),.85)
    curb=mat('Faded red curb',(.32,.085,.065),.8)
    for x in [-.15,.15]:box('Double yellow center line',(x,-20,.006),(.09,340,.008),paint)
    for x in [-8.2,7.0]:
        box('Raised sidewalk',(x,0,.08),(4.5,360,.16),pavement)
        box('Red-painted curb',(x+(-2.27 if x>0 else 2.27),0,.12),(.16,360,.24),curb,.015)
        for y in range(-160,181,3):box('Pavement contraction joint',(x,y,.166),(4.45,.012,.006),mat('Pavement joint',(.12,.11,.10),.95))
    for side in [-1,1]:
        for i,y in enumerate(range(-68,110,18)):
            palm((side*8.0,y,.17),15+(i%3)*2,.35*i,'PWA' if i%3 else 'PRY')
            if i%2==0:import_asset('street-lamp',(side*5.5,y+4,0),height=8,yaw=side*math.pi/2)
    for side in [-1,1]:
        for i,y in enumerate(range(-60,120,40)):
            slug='office-tower' if i%2 else 'korean-apartment-tower'
            import_asset(slug,(side*(23 if i%2 else 28),y,0),height=39+i*3,yaw=side*math.pi/2)
    # Pink and white sale-location facade: layered plaster over an actual
    # sourced apartment block, keeping real window/balcony geometry.
    root,objects=import_asset('korean-apartment-tower',(-26,-1,0),height=48,yaw=math.pi/2)
    if neon:
        colors=[(.02,1,.15),(.03,.5,1),(1,.02,.55),(1,.75,.08)]
        for side in [-1,1]:
            for i,y in enumerate(range(-8,62,9)):
                color=colors[(i+(side>0))%4]
                box('Neon storefront panel',(side*10,y,4.3),(1.2,3.8,3.0),mat('Neon '+str(color),color,.35,emission=3))
                area_light('Neon reflected light',(side*8.2,y,3.6),(0,y,1),150,3,color)
    return {'ground_z':0,'seller_stand':(2.1,-.3,0),'seller_reaction_stand':(6.0,2.0,.17)}


def sunset_road():
    """Open boulevard in the memory shot, separate from the parked-car street."""
    ground(190,650)
    paint=mat('Sunset road yellow lines',(.69,.42,.035),.88)
    for x in [1.55,1.72]:box('Sunset double yellow',(x,0,.005),(.09,600,.008),paint)
    white=mat('Sunset road faded white lines',(.55,.52,.43),.9)
    for y in range(-280,300,8):box('Sunset dashed lane stripe',(-3.3,y,.006),(.10,3.3,.008),white)
    concrete=mat('Boulevard low parapet',(.37,.33,.25),.9)
    for x in [-7.8,8.2]:
        box('Boulevard pavement',(x,0,.10),(3.0,610,.2),photo_material('concrete_floor_02','Boulevard pavement map',3))
        box('Boulevard shallow retaining curb',(x+(-1.55 if x>0 else 1.55),0,.2),(.18,610,.4),concrete,.02)
    for x,y,h in [(-65,170,38),(-42,240,49),(-60,310,42),(42,180,56),(55,270,67),(30,320,52)]:
        import_asset('office-tower',(x,y,0),height=h,yaw=.2 if x<0 else -.15)
    for side in [-1,1]:
        for i,y in enumerate([25,65,110,155,205]):
            palm((side*11,y,0),12+i%3,.3*i,'PWA')
            if i%2==0:import_asset('street-lamp',(side*7.1,y-12,0),height=8,yaw=side*math.pi/2)
    return {'ground_z':0,'lane_center_x':0,'double_yellow_x':[1.55,1.72]}


def mall():
    ground(240,220)
    white=mat('Faded white parking markings',(.60,.58,.51),.9)
    for x in range(-42,43,3):box('Mall parking bay',(x,0,.005),(.08,42,.006),white)
    for y in [-21,-8,8,21]:box('Mall cross marking',(0,y,.006),(90,.08,.006),white)
    import_asset('roadside-motel',(0,47,0),height=11,yaw=math.pi)
    wall=mat('Shopping frontage warm plaster',(.43,.42,.32),.9)
    box('Long shopping mall facade',(0,51,6),(105,9,12),wall,.1)
    text3d('Mall MEGA sign','MEGA',(0,46.42,10.0),2.4,mat('Mall dark green signs',(.06,.16,.07),.65))
    for i,x in enumerate(range(-42,43,12)):
        box('Storefront glazing',(x,46.4,4.5),(10,.06,4.2),mat('Mall glazing',(.06,.10,.10),.2,.35))
        text3d('Mall store sign', ['SHOP','MARKET','PHOTO','SPORT'][i%4],(x,46.3,7.9),.75,mat('Store lettering',(.4,.16,.07),.7))
    for x,y in [(-25,-12),(25,7),(-33,18),(35,-26)]:import_asset('street-lamp',(x,y,0),height=14)
    return {'ground_z':0}


def garage():
    floor=photo_material('damaged_concrete_floor_03','Garage stained floor',2.6)
    # R02's pavement texture made the vertical wall read as mottled stone.
    # The observed workshop has low cream ceiling panels and dark plain walls.
    plaster=mat('Garage plain aged plaster',(.21,.18,.105),.92)
    ceiling=mat('Garage cream ceiling panels',(.46,.43,.30),.90)
    box('Garage floor',(0,1,-.1),(13,15,.2),floor)
    for loc,size in [((-6.4,1,1.325),(.25,15,2.65)),((6.4,1,1.325),(.25,15,2.65)),((0,8.4,1.325),(13,.25,2.65))]:box('Garage shell',loc,size,plaster)
    box('Garage low ceiling',(0,1,2.72),(13,15,.16),ceiling)
    beam=mat('Garage dark beams',(.07,.055,.038),.78)
    for y in [-4,0,4,8]:box('Overhead structure',(0,y,2.57),(12.6,.13,.14),beam)
    for y in [-5,-3,-1,1,3,5,7]:box('Ceiling panel seam',(0,y,2.631),(12.6,.016,.012),beam)
    glow=mat('Warm fluorescent diffuser',(1,.83,.50),.4,emission=3.2)
    for x,y in [(-3,-3),(2,-3),(-3,3),(2,3)]:
        box('Fluorescent ceiling fixture',(x,y,2.55),(.36,2.6,.08),glow,.02)
        area_light('Garage practical',(x,y,2.49),(x,y,0),105,2.5,(1,.88,.63),.35)
    window=mat('Garage window daylight',(.8,.88,1),.2,emission=2)
    box('Small garage rear window',(3.8,8.24,1.85),(2.0,.02,.8),window)
    for x in [3.1,3.8,4.5]:box('Window mullion',(x,8.20,1.85),(.04,.045,.8),beam)
    area_light('Rear window fill',(3.8,8,1.85),(0,0,1),60,2,(.75,.82,1))
    area_light('Garage broad reflected practical',(-2,-2,2.40),(0,0,.8),80,5,(1,.88,.62))
    return {'ground_z':0,'repair_kneel':(1.45,-1.2,0)}


def bridge():
    ground(40,140)
    root,objects=import_asset('steel-truss-bridge',(0,0,-6.0),height=13,yaw=math.pi/2)
    # Position asset deck by its actual top surface during QA; this initial
    # offset remains a candidate, and all car contact stays on explicit road.
    box('Bridge continuous driving deck',(0,0,-.06),(8.8,70,.12),photo_material('concrete_floor_02','Bridge worn deck',1.8,True))
    moon=mat('Moon diffuse glow',(.72,.67,.49),1,.0,1.7)
    nodes,links=moon.node_tree.nodes,moon.node_tree.links
    noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=6.5;noise.inputs['Detail'].default_value=4
    ramp=nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.25,.23,.16,1);ramp.color_ramp.elements[1].color=(.82,.78,.58,1)
    links.new(noise.outputs['Fac'],ramp.inputs[0]);links.new(ramp.outputs[0],nodes.get('Principled BSDF').inputs['Emission Color'])
    # Exact upper-left ray through the observed low camera; no image card.
    cam=Vector((7.5,1,.48));forward=(Vector((0,-1.7,1.03))-cam).normalized()
    right=forward.cross(Vector((0,0,1))).normalized();up=right.cross(forward)
    point=cam+180*(forward+right*((240-540)/(1920*32/36))+up*((960-180)/(1920*32/36)))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,radius=4.75,location=point)
    bpy.context.object.name='Observed full moon';bpy.context.object.data.materials.append(moon)
    return {'ground_z':0}


def beach():
    sand=mat('Warm fine sand',(.46,.37,.25),.94)
    n=sand.node_tree.nodes;l=sand.node_tree.links;p=n.get('Principled BSDF')
    noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=120
    bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.22;bump.inputs['Distance'].default_value=.012
    l.new(noise.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs[0],p.inputs['Normal'])
    box('Sandy beach',(0,5,-.1),(300,200,.2),sand)
    water=mat('Ocean at horizon',(.065,.14,.18),.18,.25)
    box('Ocean beyond beach',(0,-350,-.15),(2000,500,.1),water)
    for loc,h,var,yaw in [((-8,-14,0),15,'PWA',.3),((6,-13,0),16,'PCO',2.0),((-16,-25,0),13,'PWA',0)]:palm(loc,h,yaw,var)
    return {'ground_z':0,'beach_sit':(1.6,2.0,0)}


def campus():
    ground(140,150)
    import_asset('office-tower',(-16,30,0),height=24,yaw=0)
    cream=mat('Campus pale stone',(.6,.57,.48),.78)
    box('Campus low portico',(8,17,3),(22,8,6),cream,.06)
    for x in [0,6,12,18]:box('Campus recessed glass',(x,12.94,3.1),(3.8,.05,4.0),mat('Campus window glass',(.10,.16,.17),.2,.4))
    for loc in [(-10,8,0),(13,7,0),(22,24,0)]:palm(loc,16,.2,'PWA')
    return {'ground_z':0,'graduation_stand':(2.4,-2,0)}


def build_location(env_name):
    if env_name=='city_sale':
        from .location_city import build_city_sale
        return build_city_sale()
    builders={'lookout':lookout,'sunset_road':lambda:street(False), 'mall_lot':mall,
              'garage':garage,'night_bridge':bridge,'neon_street':lambda:street(True,True),
              'campus':campus,'beach':beach,'city_sale':street}
    return builders[env_name]()


def add_smoke(origin, age=0, strength=1):
    """Frame-independent finite tire smoke, no unbaked solver state."""
    rng=random.Random(553)
    for i in range(18):
        phase=(i/18+age*.35)%1
        r=.35+phase*1.7
        x=origin[0]+rng.uniform(-1,1)*(1+phase*2)
        y=origin[1]+phase*7+rng.uniform(-.8,.8)
        z=origin[2]+.3+phase*.8+rng.uniform(-.15,.2)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=(x,y,z))
        ob=bpy.context.object;ob.name='Deterministic rear tire smoke';ob.scale=(r,r*.85,r*.65)
        material=bpy.data.materials.new('Tire smoke density');material.use_nodes=True
        nodes=material.node_tree.nodes;links=material.node_tree.links;nodes.clear()
        out=nodes.new('ShaderNodeOutputMaterial');volume=nodes.new('ShaderNodeVolumePrincipled')
        volume.inputs['Density'].default_value=max(0,strength*(1-phase)*.42)
        volume.inputs['Color'].default_value=(.75,.75,.73,1)
        volume.inputs['Anisotropy'].default_value=.15
        links.new(volume.outputs['Volume'],out.inputs['Volume']);ob.data.materials.append(material)


def set_fade(value):
    value=max(.00001,min(1,value))
    bpy.context.scene.node_tree.nodes['Reference fade'].inputs['Exposure'].default_value=math.log2(value)
    bpy.context.scene['reference_transition_luminance_factor']=value


def _view_dimensions(cam, distance):
    points=cam.data.view_frame(scene=bpy.context.scene)
    xs=[p.x*distance/-p.z for p in points];ys=[p.y*distance/-p.z for p in points]
    return max(xs)-min(xs),max(ys)-min(ys)


def _overlay_rect(cam,name,u,v,w,h,material,distance=.12):
    width,height=_view_dimensions(cam,distance)
    ob=box(name,(0,0,0),(w*width,h*height,.0001),material)
    ob.parent=cam;ob.location=((u-.5)*width,(.5-v)*height,-distance)
    ob.rotation_euler=(0,0,0);ob.visible_shadow=False
    return ob


def add_title(cam, value):
    # Actual typography can be finished in a dedicated native overlay view
    # layer, avoiding DOF interaction with the underlying reference camera.
    scene=bpy.context.scene;scene['title_text']=value
    if cam.data.dof.use_dof:
        scene['title_requires_sharp_overlay']=True
        return None
    yellow=mat('Reference title yellow',(1,1,.005),.7,emission=1)
    black=mat('Reference title black',(.001,.001,.001),1)
    band=_overlay_rect(cam,'Title yellow band',.5,.170,.74,.047,yellow)
    width0,height0=_view_dimensions(cam,.12)
    rounded=band.modifiers.new('Title rounded corners','BEVEL')
    rounded.width=.047*height0*.14;rounded.segments=5
    width,height=_view_dimensions(cam,.119)
    font=REPO/'shared/fonts/LuckiestGuy-Regular.ttf'
    if not font.exists():
        fonts=list((REPO/'shared/fonts').glob('*.ttf'));font=fonts[0] if fonts else None
    ob=text3d('Reference title',value,(0,0,0),.035*height,black,rotation=(0,0,0),font=font)
    # Title is flat printed lettering. The previous 1mm text extrusion at a
    # camera distance of 119mm produced overlapping black sides in R01.
    ob.data.extrude=0
    ob.parent=cam;ob.location=(0,(.5-.169)*height,-.119);ob.visible_shadow=False
    bpy.context.view_layer.update()
    if ob.dimensions.x>0:ob.scale=(.70*width/ob.dimensions.x,)*3
    return ob


def add_phone(cam, source_camera=None, progress=0, sold=False):
    from .phone import build_phone
    return build_phone(cam,source_camera,progress,sold)
