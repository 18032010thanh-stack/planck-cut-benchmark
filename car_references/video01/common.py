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
    scene.render.use_motion_blur = False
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
    if variety=='PWA':
        from .palm_geometry import refine_pwa_geometry
        refine_pwa_geometry(root,objs)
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
        elif suffix=='rough':
            # The sourced map's median is ~0.52, not the .85 originally set
            # above. Preserve its variation on a dry, visibly rough surface
            # rather than overwriting the pavement with a glossy response.
            remap=nodes.new('ShaderNodeMapRange')
            remap.inputs['From Min'].default_value=0.;remap.inputs['From Max'].default_value=1.
            remap.inputs['To Min'].default_value=.82;remap.inputs['To Max'].default_value=.94
            links.new(tex.outputs['Color'],remap.inputs[0]);links.new(remap.outputs[0],p.inputs[socket])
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
    if mode=='beach':
        from .coastal_atmosphere import setup_coastal_atmosphere
        import sys
        return setup_coastal_atmosphere(sys.modules[__name__],progress)
    scene=bpy.context.scene
    old=bpy.data.worlds.get('Car reference world')
    world=old or bpy.data.worlds.new('Car reference world');world.use_nodes=True;scene.world=world
    # The World ID is reused while its entire node tree is rebuilt. This
    # receipt describes the previous frame's graph and must not survive that
    # rebuild; preserve unrelated caller properties on the same World ID.
    if 'clean_reflection_environment_diagnostics_json' in world:
        del world['clean_reflection_environment_diagnostics_json']
    n=world.node_tree.nodes;l=world.node_tree.links;n.clear()
    out=n.new('ShaderNodeOutputWorld');bg=n.new('ShaderNodeBackground');l.new(bg.outputs[0],out.inputs[0])
    if mode in ['night','neon','night_bridge']:
        bg.inputs[0].default_value=(.008,.016,.045,1);bg.inputs[1].default_value=.22
        color=(.34,.46,1);energy=.22;angle=10
        if mode in ['night_bridge','neon']:
            hdr=ASSETS/'sky/kloofendal_48d_partly_cloudy_puresky_2k.hdr'
            env=n.new('ShaderNodeTexEnvironment');env.image=bpy.data.images.load(str(hdr),check_existing=True)
            cap=n.new('ShaderNodeVectorMath');cap.operation='MINIMUM';cap.inputs[1].default_value=(1.2,1.2,1.2)
            l.new(env.outputs[0],cap.inputs[0])
            tint=n.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1
            tint.inputs[2].default_value=(.025,.05,.10,1)
            l.new(cap.outputs[0],tint.inputs[1]);l.new(tint.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.35
            if mode=='night_bridge':
                cloud=n.new('ShaderNodeRGBToBW');l.new(cap.outputs[0],cloud.inputs[0])
                night=n.new('ShaderNodeValToRGB')
                night.color_ramp.elements[0].position=.015
                night.color_ramp.elements[0].color=(.008,.018,.034,1)
                night.color_ramp.elements[1].position=.42
                night.color_ramp.elements[1].color=(.055,.080,.115,1)
                l.new(cloud.outputs[0],night.inputs[0]);l.new(night.outputs[0],bg.inputs[0])
                bg.inputs[1].default_value=.85
            if mode=='neon':
                # S14 is violet/pink blue hour, not a black nighttime sky.
                # Native direction-dependent colour retains licensed cloud
                # structure with the HDR solar peak removed from lighting.
                coords=n.new('ShaderNodeTexCoord');sep=n.new('ShaderNodeSeparateXYZ')
                l.new(coords.outputs['Generated'],sep.inputs[0])
                colors=n.new('ShaderNodeValToRGB');r=colors.color_ramp
                for e in list(r.elements)[1:]:r.elements.remove(e)
                values=[(0.,(.45,.20,.25,1)),(.12,(.25,.22,.42,1)),(.42,(.10,.14,.35,1)),(1.,(.035,.055,.18,1))]
                r.elements[0].color=values[0][1]
                for pos,col in values[1:]:r.elements.new(pos).color=col
                l.new(sep.outputs['Z'],colors.inputs[0])
                cloud=n.new('ShaderNodeRGBToBW');l.new(cap.outputs[0],cloud.inputs[0])
                variation=n.new('ShaderNodeMapRange');variation.inputs['From Min'].default_value=.05;variation.inputs['From Max'].default_value=.8
                variation.inputs['To Min'].default_value=.73;variation.inputs['To Max'].default_value=1.25
                l.new(cloud.outputs[0],variation.inputs[0])
                shade=n.new('ShaderNodeMixRGB');shade.blend_type='MULTIPLY';shade.inputs[0].default_value=1
                l.new(colors.outputs[0],shade.inputs[1]);l.new(variation.outputs[0],shade.inputs[2]);l.new(shade.outputs[0],bg.inputs[0])
                bg.inputs[1].default_value=.85;energy=0
    elif mode=='garage':
        bg.inputs[0].default_value=(.22,.20,.145,1);bg.inputs[1].default_value=.3
        color=(1,.88,.64);energy=.15;angle=32
    else:
        sky=n.new('ShaderNodeTexSky');sky.sky_type='NISHITA';sky.sun_disc=mode not in ['golden','sunset','beach']
        if mode in ['sunset','beach']:
            elevation=math.degrees(math.atan2(94-150*progress,math.hypot(95,600))) if mode=='beach' else 9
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
            env_source=env.outputs[0]
            if mode=='beach':
                # R04 exposed a second solar disk from the photographic HDR
                # while a native moving sun already supplied the time lapse.
                # Retain cloud structure without that source's unrelated sun.
                cap=n.new('ShaderNodeVectorMath');cap.operation='MINIMUM'
                cap.inputs[1].default_value=(1.2,1.2,1.2)
                l.new(env_source,cap.inputs[0]);env_source=cap.outputs[0]
            tint=n.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1
            tint.inputs[2].default_value=(*(color if mode in ['sunset','beach'] else (1,.93,.82)),1)
            l.new(env_source,tint.inputs[1])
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
                cloud_bw=n.new('ShaderNodeRGBToBW');l.new(env_source,cloud_bw.inputs[0])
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
            # R03's HDRI contains a measured ~48-degree sun, with peak scene
            # radiance above 72000. That photographic high sun must not light
            # the low-sun lookout. Keep its licensed cloud detail camera-only;
            # the 8-degree native sky and explicit SUN provide scene lighting.
            lighting=n.new('ShaderNodeBackground');lighting.name='Open sky lighting'
            l.new(sky.outputs[0],lighting.inputs[0]);lighting.inputs[1].default_value=.45
            visible_source=bg.inputs[0].links[0].from_socket
            raycoords=n.new('ShaderNodeTexCoord');split=n.new('ShaderNodeSeparateXYZ')
            l.new(raycoords.outputs['Generated'],split.inputs[0])
            altitude=n.new('ShaderNodeMapRange')
            altitude.inputs['From Min'].default_value=.02;altitude.inputs['From Max'].default_value=.43
            altitude.inputs['To Min'].default_value=0;altitude.inputs['To Max'].default_value=1
            l.new(split.outputs['Z'],altitude.inputs[0])
            sky_tint=n.new('ShaderNodeMixRGB');sky_tint.name='Observed blue upper sky, warm horizon'
            sky_tint.inputs[1].default_value=(1.10,.92,.76,1)
            # Same unobstructed upper-sky ROI: source median98/130/155,
            # R04 112/142/166. Only the camera sky branch is corrected.
            sky_tint.inputs[2].default_value=(.39,.54,.71,1)
            l.new(altitude.outputs[0],sky_tint.inputs[0])
            visible=n.new('ShaderNodeMixRGB');visible.blend_type='MULTIPLY';visible.inputs[0].default_value=1
            l.new(visible_source,visible.inputs[1]);l.new(sky_tint.outputs[0],visible.inputs[2]);l.new(visible.outputs[0],bg.inputs[0])
            rays=n.new('ShaderNodeLightPath');mix_bg=n.new('ShaderNodeMixShader')
            l.new(rays.outputs['Is Camera Ray'],mix_bg.inputs[0])
            l.new(lighting.outputs[0],mix_bg.inputs[1]);l.new(bg.outputs[0],mix_bg.inputs[2])
            l.new(mix_bg.outputs[0],out.inputs[0])
        elif mode=='beach':
            # Lighting follows the native sun height, independently of the
            # camera's cloud grading. This also removes the HDR high-sun
            # reflection that was visible as a second disk in R04 F309.
            lighting=n.new('ShaderNodeBackground');lighting.name='Coastal time-lapse sky lighting'
            l.new(sky.outputs[0],lighting.inputs[0])
            lighting.inputs[1].default_value=.12+.34*(1-progress)
            rays=n.new('ShaderNodeLightPath');mix_bg=n.new('ShaderNodeMixShader')
            l.new(rays.outputs['Is Camera Ray'],mix_bg.inputs[0])
            l.new(lighting.outputs[0],mix_bg.inputs[1]);l.new(bg.outputs[0],mix_bg.inputs[2])
            l.new(mix_bg.outputs[0],out.inputs[0])
        elif mode=='sunset':
            lighting=n.new('ShaderNodeBackground');lighting.name='Low sunset sky lighting'
            l.new(sky.outputs[0],lighting.inputs[0]);lighting.inputs[1].default_value=.40
            coords2=n.new('ShaderNodeTexCoord');sep=n.new('ShaderNodeSeparateXYZ')
            l.new(coords2.outputs['Generated'],sep.inputs[0])
            sunset=n.new('ShaderNodeValToRGB');r=sunset.color_ramp
            for e in list(r.elements)[1:]:r.elements.remove(e)
            values=[(0.,(2.2,.90,.24,1)),(.13,(1.25,.66,.19,1)),(.32,(.12,.26,.27,1)),(.70,(.045,.13,.16,1)),(1.,(.035,.10,.14,1))]
            r.elements[0].color=values[0][1]
            for pos,col in values[1:]:r.elements.new(pos).color=col
            l.new(sep.outputs['Z'],sunset.inputs[0])
            clouds=n.new('ShaderNodeRGBToBW');l.new(env.outputs[0],clouds.inputs[0])
            variation=n.new('ShaderNodeMapRange');variation.inputs['From Min'].default_value=.08;variation.inputs['From Max'].default_value=.65
            variation.inputs['To Min'].default_value=.65;variation.inputs['To Max'].default_value=1.85
            l.new(clouds.outputs[0],variation.inputs[0])
            shade=n.new('ShaderNodeMixRGB');shade.blend_type='MULTIPLY';shade.inputs[0].default_value=1
            l.new(sunset.outputs[0],shade.inputs[1]);l.new(variation.outputs[0],shade.inputs[2]);l.new(shade.outputs[0],bg.inputs[0])
            bg.inputs[1].default_value=.55
            rays=n.new('ShaderNodeLightPath');mix_bg=n.new('ShaderNodeMixShader')
            l.new(rays.outputs['Is Camera Ray'],mix_bg.inputs[0]);l.new(lighting.outputs[0],mix_bg.inputs[1])
            l.new(bg.outputs[0],mix_bg.inputs[2]);l.new(mix_bg.outputs[0],out.inputs[0])
    sun_data=bpy.data.lights.new('Directional sunlight','SUN');sun_data.energy=energy
    sun_data.color=color;sun_data.angle=math.radians(2.0 if mode=='golden' else 1.0)
    sun=bpy.data.objects.new(sun_data.name,sun_data);scene.collection.objects.link(sun)
    ray=Vector((449,-600,-92)) if mode=='golden' else Vector((.8,-.45,-math.tan(math.radians(max(1,angle)))))
    if mode=='sunset':ray=Vector((549,-869,-101))
    if mode=='beach':ray=Vector((95,600,-(94-150*progress)))
    sun.rotation_euler=ray.to_track_quat('-Z','Y').to_euler()
    if mode=='golden':
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=5,location=(-449,600,92))
        disc=bpy.context.object;disc.name='Low warm sun disc';disc.visible_shadow=False
        disc.data.materials.append(mat('Low sun luminous disc',(1,.65,.31),1,emission=75))
    if mode=='beach':
        # The observed warm light sits behind the rear car at F309 rather
        # than as the isolated left-hand orb in R04. The absolute world
        # trajectory is a fitted hypothesis, held consistent with the SUN.
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=5,location=(-95,-600,94-150*progress))
        disc=bpy.context.object;disc.name='Beach setting sun';disc.visible_shadow=False
        disc.data.materials.append(mat('Beach sunset solar disc',(1,.62,.27),1,emission=35))
    if mode=='sunset':
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=10,location=(-549,869,101))
        disc=bpy.context.object;disc.name='Driving memory low sunset disc';disc.visible_shadow=False
        disc.data.materials.append(mat('Driving memory sun luminous disc',(1,.65,.24),1,emission=75))
    if mode=='golden':
        from .golden_camera_sky import refine_golden_camera_sky
        refine_golden_camera_sky(world,bg,ASSETS)
    return world


def area_light(name, loc, target, energy, size, color=(1,1,1), size_y=None):
    data=bpy.data.lights.new(name,'AREA');data.energy=energy;data.color=color;data.shape='RECTANGLE'
    data.size=size;data.size_y=size if size_y is None else size_y
    ob=bpy.data.objects.new(name,data);bpy.context.scene.collection.objects.link(ob);ob.location=loc
    ob.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return ob


def cabin_bounce_fill():
    """Small native indirect-light proxy for the observed readable headliner.

    R04 F410/F466 put the upper cabin near black while the supplied frames
    retain gray/brown padded forms. This changes lighting, not roof geometry
    or surface opacity. The strength is an explicit actual-render candidate.
    """
    loc=(-.26,-.10,.86);target=(0,.30,1.27)
    area_light('Cabin soft reflected daylight',loc,target,6.0,.70,(.87,.90,1.0),.45)
    return {'role':'inferred soft indirect daylight','location_m':list(loc),
            'target_m':list(target),'power_w':6.0,'size_m':[.70,.45],
            'reference_frames':[410,466],
            'status':'CANDIDATE_PENDING_NATIVE_INTERIOR_FRAME_QA',
            'roof_geometry_or_opacity_changed':False}


def ground(width=180,length=300):
    material=photo_material('concrete_floor_02','V01 worn asphalt',3.8,True)
    ramp=next(node for node in material.node_tree.nodes if node.type=='VALTORGB')
    # R04 unobstructed foreground median88/80/69 vs source92/64/43:
    # adjust the real surface albedo while leaving car/world exposure alone.
    ramp.color_ramp.elements[0].color=(.036,.015,.0045,1)
    ramp.color_ramp.elements[1].color=(.230,.092,.028,1)
    return box('V01 continuous paved ground',(0,20,-.09),(width,length,.16),material)


def hills():
    material=mat('Distant dry scrub hills',(.15,.135,.085),1)
    nodes,links=material.node_tree.nodes,material.node_tree.links
    tex=nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=3.2
    tex.inputs['Detail'].default_value=4.0;tex.inputs['Roughness'].default_value=.7
    ramp=nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color=(.055,.068,.025,1)
    ramp.color_ramp.elements[1].color=(.25,.18,.075,1)
    links.new(tex.outputs['Fac'],ramp.inputs[0])
    links.new(ramp.outputs[0],nodes.get('Principled BSDF').inputs['Base Color'])
    rng=random.Random(416)
    # Camera-visible terrain profile, native mesh instead of an image card.
    for center in [(-170,-180),(80,-190),(180,-80)]:
        vertices=[];faces=[];count=64
        for j in range(count):
            for i in range(count):
                x=(i/(count-1)-.5)*260;y=(j/(count-1)-.5)*120
                # Smooth native ridges have no floating, jagged underside.
                # Small deterministic terrain detail replaces the coarse
                # independent +/-4 m vertex jitter seen as triangles in R03.
                envelope=max(0,(1-(x/130)**2)*(1-(y/60)**2))
                z=45*envelope
                z+=envelope*(1.4*math.sin(x*.065+y*.045)+.55*math.cos(y*.15-x*.05))
                vertices.append((center[0]+x,center[1]+y,max(-.12,z-3)))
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
    glass=mat('Downtown charcoal glass',(.009,.011,.012),.48,.23)
    trim=mat('Downtown pale vertical edges',(.11,.10,.085),.78,.10)
    # Observed F101/F137 façades contain dark window fields, broken vertical
    # reflections and occasional pale blinds. Use restrained physical
    # materials on native window quads, not a bright random checkerboard or
    # reference photograph. One mesh per tower keeps the source reusable.
    window_palette=[
        mat('Downtown window deep shadow',(.006,.009,.011),.58,.04),
        mat('Downtown window warm shadow',(.012,.011,.008),.56,.05),
        mat('Downtown window cool charcoal',(.014,.019,.022),.52,.06),
        mat('Downtown window muted gray',(.025,.028,.029),.51,.06),
        mat('Downtown window brown reflection',(.027,.023,.017),.56,.04),
        mat('Downtown window slate reflection',(.040,.047,.049),.47,.08),
        mat('Downtown window bronze reflection',(.047,.038,.026),.54,.04),
        mat('Downtown window soft reflection',(.065,.070,.067),.49,.06),
        mat('Downtown window pale blinds',(.085,.078,.063),.68,0),
    ]

    def panel_mesh(name,vertices,faces,indices,palette):
        mesh=bpy.data.meshes.new(name+' mesh')
        mesh.from_pydata(vertices,[],faces);mesh.update()
        for material in palette:mesh.materials.append(material)
        for polygon,index in zip(mesh.polygons,indices):polygon.material_index=index
        ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob)
        ob['provenance']='Original dimensioned façade geometry and deterministic material variation; no image texture'
        ob['quality_status']='CANDIDATE_PENDING_REFERENCE_FRAME_QA'
        return ob

    def append_quad(vertices,faces,indices,points,material_index):
        offset=len(vertices);vertices.extend(points)
        faces.append(tuple(range(offset,offset+4)));indices.append(material_index)

    def window_index(building,side,row,column):
        # Neighbouring windows share broad reflection groups. Small local
        # changes suggest blinds/occupancy without turning floors into lights.
        group=random.Random(101137+building*100003+side*1009+(row//3)*41+(column//2)*151).random()
        detail=random.Random(137101+building*9901+side*307+row*97+column*29).random()
        if detail<.045:return 8
        if group>.88:return 7 if detail>.32 else 3
        if group>.65:return 5 if side%2 else 6
        if group>.36:return 2 if detail>.30 else 4
        return 0 if detail>.38 else 1

    def window_grid(vertices,faces,indices,a,b,bottom,top,building,side,pitch=4.,bay=1.7):
        dx,dy=b[0]-a[0],b[1]-a[1]
        length=math.hypot(dx,dy);columns=max(2,round(length/bay))
        normal=(dy/length,-dx/length)
        # Each CCW perimeter face looks outward. The 3 cm offset prevents
        # coplanar fighting while retaining the calibrated outer silhouette.
        for row in range(max(0,math.floor(bottom/pitch)),math.ceil(top/pitch)):
            low=max(bottom+.28,row*pitch+.45)
            high=min(top-.35,(row+1)*pitch-.30)
            if high-low<1.1:continue
            for column in range(columns):
                u0=(column+.08)/columns;u1=(column+.92)/columns
                left=(a[0]+dx*u0+normal[0]*.03,a[1]+dy*u0+normal[1]*.03)
                right=(a[0]+dx*u1+normal[0]*.03,a[1]+dy*u1+normal[1]*.03)
                append_quad(vertices,faces,indices,
                    [(left[0],left[1],low),(right[0],right[1],low),
                     (right[0],right[1],high),(left[0],left[1],high)],
                    window_index(building,side,row,column))

    # Specific octagonal/slab silhouettes are reconstructed as geometry.
    # Back-projected from F101 roof centres through the corrected actual
    # portrait camera, all at y625m. These world-space anchors also parallax
    # correctly when other shots view the same cluster.
    for index,(x,y,h,r) in enumerate([(-234.54,625,109.15,9.84),(-208.86,625,107.51,13.02),
                      (-179.31,625,78.97,8.30),(-147.19,625,103.28,12.96)]):
        building_objects_before=set(bpy.data.objects)
        # The left reference tower has a stepped crown; the others retain
        # their octagonal/slab silhouettes, with subdued structural trim.
        if index==0:
            tiers=[(0,h*.71,r),(h*.71,h*.86,r*.79),(h*.86,h*.94,r*.64),(h*.94,h,r*.48)]
            for bottom,top,radius in tiers:
                tower=cylinder('Stepped downtown tower tier',(x,y,(bottom+top)/2),radius,top-bottom,glass,8)
                for poly in tower.data.polygons:poly.use_smooth=False
        else:
            tiers=[(0,h,r)]
            tower=cylinder('Downtown dark octagonal tower',(x,y,h/2),r,h,glass,8)
            for poly in tower.data.polygons:poly.use_smooth=False
        vertices=[];faces=[];indices=[]
        for bottom,top,radius in tiers:
            for side in range(8):
                a=(x+radius*math.cos(side*math.tau/8),y+radius*math.sin(side*math.tau/8))
                b=(x+radius*math.cos((side+1)*math.tau/8),y+radius*math.sin((side+1)*math.tau/8))
                window_grid(vertices,faces,indices,a,b,bottom,top,index,side)
        facade=panel_mesh('Downtown tower %d window fields'%(index+1),vertices,faces,indices,window_palette)
        facade['building_anchor']=(x,y,0)
        facade['tower_height']=h
        facade['preserved_tiers']=json.dumps(tiers)
        for j in range(8):
            a=math.tau*j/8
            edge_h=h*.70 if index==0 else h
            box('Downtown vertical edge',(x+(r+.05)*math.cos(a),y+(r+.05)*math.sin(a),edge_h/2),(.16,.16,edge_h),trim)
        for z in range(4,int(h),4):
            if index==0 and z>h*.70:continue
            seam=cylinder('Subtle downtown floor seam',(x,y,z),r+.01,.035,trim,8)
            for poly in seam.data.polygons:poly.use_smooth=False
        if index:cylinder('Downtown rooftop rim',(x,y,h+.25),r+.16,.5,trim,8)
        # Stable component membership for cut-specific reuse. Metadata only:
        # this does not change any existing skyline mesh or transform.
        for member in set(bpy.data.objects)-building_objects_before:
            member['v01_skyline_building_id']=index
            member['v01_skyline_original_base']=(x,y,0.)
    # The lower ochre building under construction is distinct from the dark
    # towers. Frame, slab edges and crane are real native geometry.
    ochre=mat('Construction yellow sheeting',(.40,.25,.055),.88)
    concrete=mat('Distant construction concrete',(.26,.24,.20),.9)
    x,y=-288.33,625
    construction_objects_before=set(bpy.data.objects)
    box('Ochre construction upper wrap',(x,y,64),(26,23,43),ochre)
    for z in range(4,86,4):box('Exposed construction slab',(x,y,z),(28,25,.6),concrete)
    for dx in [-12,0,12]:
        for dy in [-10,10]:box('Construction frame column',(x+dx,y+dy,43),(.7,.7,86),concrete)
    metal=mat('Distant tower crane',(.31,.30,.24),.7,.25)
    rod('Crane mast',(x-4,y,85),(x-4,y,101),.25,metal)
    rod('Crane jib',(x-4,y,99),(x+35,y,99),.22,metal)
    for member in set(bpy.data.objects)-construction_objects_before:
        member['v01_skyline_building_id']=4
        member['v01_skyline_original_base']=(x,y,0.)
    # The reference has a compact lower city behind the parking perimeter,
    # filling gaps under the hero towers. Keep these blocks at real distant
    # depths with varied heights; merge their walls/roofs and window fields
    # into two meshes rather than importing many heavy repeated buildings.
    plasters=[mat('Lower city weathered cream',(.23,.20,.15),.9),
              mat('Lower city muted brick',(.15,.085,.055),.93),
              mat('Lower city gray plaster',(.16,.15,.13),.9),
              mat('Lower city dusty ochre',(.23,.15,.075),.94),
              mat('Lower city roof concrete',(.10,.105,.10),.94)]
    blocks=[(-440,560,24,28,27),(-395,650,30,32,35),(-355,560,24,26,22),
            (-320,650,28,24,18),(-270,570,22,24,31),(-210,570,22,22,25),
            (-172,565,20,23,19),(-120,565,24,25,28),(-82,650,26,30,34),
            (-45,610,24,26,21)]
    vertices=[];faces=[];indices=[];windows=[];window_faces=[];window_indices=[]
    for building,(x,y,w,d,h) in enumerate(blocks):
        corners=[(x-w/2,y-d/2),(x+w/2,y-d/2),(x+w/2,y+d/2),(x-w/2,y+d/2)]
        for side in range(4):
            a,b=corners[side],corners[(side+1)%4]
            append_quad(vertices,faces,indices,[(a[0],a[1],0),(b[0],b[1],0),
                (b[0],b[1],h),(a[0],a[1],h)],building%4)
            window_grid(windows,window_faces,window_indices,a,b,.65,h-.65,
                        20+building,side,pitch=3.5,bay=2.7)
        append_quad(vertices,faces,indices,[(a,b,h) for a,b in corners],4)
    lower=panel_mesh('Distant lower city walls and roofs',vertices,faces,indices,plasters)
    lower['building_dimensions']=json.dumps(blocks)
    panel_mesh('Distant lower city window fields',windows,window_faces,window_indices,window_palette)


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


def _sign_point(center,yaw,x=0,y=0,z=0):
    return (center[0]+x*math.cos(yaw)-y*math.sin(yaw),
            center[1]+x*math.sin(yaw)+y*math.cos(yaw),center[2]+z)


def _sign_text(name,label,center,yaw,size,material,z=0,border=None):
    font=REPO/'shared/fonts/Montserrat_700Bold.ttf'
    if border:
        outline=text3d(name+' outline',label,_sign_point(center,yaw,y=-.245,z=z),
                       size,border,rotation=(math.pi/2,0,yaw),font=font)
        outline.data.offset=size*.035
    return text3d(name,label,_sign_point(center,yaw,y=-.260,z=z),size,material,
                  rotation=(math.pi/2,0,yaw),font=font)


def lookout_signs():
    """Native boards fitted to S04 rays, also visible through S06 depth of field.

    Lettering and sign structure are observed in adjacent reference frames.
    Physical depth is an inferred metre-scale reconstruction, not a texture
    plane carrying source-video pixels.
    """
    brown=mat('Lookout sign dark wood',(.075,.048,.025),.88)
    blue=mat('PARK board deep blue',(.009,.048,.14),.72)
    red=mat('Lookout sign painted red',(.62,.022,.009),.74)
    ivory=mat('Lookout sign aged white',(.68,.63,.46),.9)
    cream=mat('Dairy sign cream field',(.62,.55,.34),.9)
    green=mat('Dairy sign green lettering',(.11,.24,.045),.85)
    park=(31.592,-20.037,6.8);yaw=-2.108
    box('PARK HERE timber pole',(park[0],park[1],4.9),(.37,.37,9.8),brown)
    box('PARK HERE backing',park,(3.50,.34,4.80),brown,.025,rotation=yaw)
    box('PARK HERE blue face',_sign_point(park,yaw,y=-.19),(3.17,.04,4.43),blue,rotation=yaw)
    _sign_text('Observed PARK HERE lettering','PARK\nHERE',park,yaw,.99,red,z=.42,border=ivory)
    vertices=[_sign_point(park,yaw,x=x,y=-.23,z=z) for x,z in
              [(-1.31,-1.39),(.78,-1.39),(.78,-1.12),(1.37,-1.62),(.78,-2.01),(.78,-1.76),(-1.31,-1.76)]]
    mesh=bpy.data.meshes.new('PARK right arrow mesh');mesh.from_pydata(vertices,[],[tuple(range(7))]);mesh.materials.append(red)
    ob=bpy.data.objects.new('Observed PARK arrow points right',mesh);bpy.context.scene.collection.objects.link(ob)
    # Actual R06B exposed a depth/pose error: the nearly frontal boards and
    # their thick mast covered the letter plaques. Keep every plaque centre
    # fixed, while fitting the real receding board plane to F82 corners.
    # F114 uses this same fixed world geometry, not a per-camera replacement.
    dairy=(18.47072695039457,-27.83074426725962,7.529538478853446)
    board_yaw=-1.59507378365942
    support=_sign_point(dairy,board_yaw,x=.8,y=.38)
    box('Dairy tall timber sign pole',(support[0],support[1],5.1),(.40,.40,10.2),brown)
    milk=(20.076,-26.504,7.1);yaw=board_yaw;plaque_centres=[]
    # A thin rear stem carries the separate plaques; the main timber mast
    # sits behind the larger boards instead of across the letter stack.
    rod('MILK thin rear supporting stem',_sign_point(milk,yaw,y=.15,z=-2.55),
        _sign_point(milk,yaw,y=.15,z=2.75),.034,brown,8)
    for letter,z in zip('MILK',[2.0,.72,-.56,-1.84]):
        center=_sign_point(milk,yaw,z=z)
        disc=cylinder('MILK octagonal sign border',center,.67,.16,brown,8);disc.rotation_euler=(math.pi/2,0,yaw)
        face=cylinder('MILK ivory octagonal face',_sign_point(center,yaw,y=-.10),.58,.035,ivory,8);face.rotation_euler=(math.pi/2,0,yaw)
        for ob in [disc,face]:
            for poly in ob.data.polygons:poly.use_smooth=False
        # Ivory face ends at localY-.1175; letters are physically attached,
        # rather than the former .1425m gap in front of that face.
        text3d('MILK letter '+letter,letter,_sign_point(center,yaw,y=-.122),.94,red,
               rotation=(math.pi/2,0,yaw),font=REPO/'shared/fonts/Montserrat_700Bold.ttf')
        plaque_centres.append({'letter':letter,'world':center,'border_object':disc.name})
    yaw=board_yaw
    box('Dairy board dark frame',dairy,(4.31030121772576,.28,2.7490437114601356),brown,.025,rotation=yaw)
    box('Dairy board cream field',_sign_point(dairy,yaw,y=-.16),(4.05,.035,2.50),cream,rotation=yaw)
    textbase=_sign_point(dairy,yaw,y=.07)
    _sign_text('Dairy shop name',"Dolly's\nDairy",textbase,yaw,.69,green,z=.29)
    _sign_text('Dairy goods line','EGGS  MILK  CHEESES',textbase,yaw,.20,brown,z=-1.02)
    # The observed DRINKS panel is a thick projecting lightbox. Its visible
    # side has real depth; a thin frontal card had both wrong silhouette and
    # wrong occlusion of the bottom letter plaque.
    drinks=(18.216050788258277,-27.730165255703716,4.560720228591268)
    box('Drinks sign dark surround',drinks,(3.80,.90,1.90),brown,.02,rotation=yaw)
    box('Drinks sign blue top',_sign_point(drinks,yaw,y=-.47,z=.40),(3.57698652551275,.035,.86),blue,rotation=yaw)
    box('Drinks sign yellow bottom',_sign_point(drinks,yaw,y=-.47,z=-.43),(3.57698652551275,.035,.78),mat('Drinks yellow field',(.70,.47,.08),.9),rotation=yaw)
    textbase=_sign_point(drinks,yaw,y=-.25)
    _sign_text('Drinks red heading','DRINKS',textbase,yaw,.50,red,z=.55,border=ivory)
    _sign_text('Drinks small goods','WINES AND LIQUOR',textbase,yaw,.17,ivory,z=.13)
    _sign_text('Drinks lower small print','PAY DAY ADVANCES\nREASONABLE RATES',textbase,yaw,.20,brown,z=-.43)
    bpy.context.scene['lookout_signs_native_fit_json']=json.dumps({
        'schema':'MILK_DAIRY_NATIVE_DEPTH_REPAIR_R06C','status':'CANDIDATE_PENDING_GITHUB_F82_F114',
        'plaque_centres_world_unchanged':plaque_centres,'shared_board_yaw_rad':board_yaw,
        'dairy_board_center':dairy,'dairy_board_size_m':[4.31030121772576,.28,2.7490437114601356],
        'drinks_board_center':drinks,'drinks_board_size_m':[3.80,.90,1.90],
        'main_support_xy':support[:2],'letter_front_depth_m':.122,
        'reference_pixels_as_texture':False,'camera_parented':False},sort_keys=True)


def lookout():
    # Ground must continue to the terrain; the prior small slab left a
    # visible empty gap beneath the distant hills in the fender/portrait.
    paving=ground(1100,1100)
    from .lookout_material import apply_lookout_material
    material_proof=apply_lookout_material(paving)
    parking_lines();hills();skyline()
    fence((-26,-25,0),(-26,34,0));fence((-26,34,0),(35,34,0))
    for pos,h,var in [((10,5,0),15,'PWA'),((18,-9,0),18,'PRY'),((-13,8,0),17,'PWA'),((25,18,0),16,'PDT'),((-20,-24,0),14,'PWA')]:palm(pos,h,.6,var)
    root,objs=import_asset('plane-tree',(10,10,0),height=11);foliage_materials(objs)
    root,objs=import_asset('plane-tree',(-17,-16,0),height=9);foliage_materials(objs)
    for loc,h in [((-13.5,22,-.7),3.7),((-15.5,25,-.5),3.0),((-12,25,-.6),3.1)]:
        root,objs=import_asset('plane-tree',loc,height=h);foliage_materials(objs)
    for loc,yaw in [((-10,5,0),0),((22,-5,0),.1),((26,-28,0),0)]:import_asset('utility-pole',loc,height=10,yaw=yaw)
    lookout_signs()
    # Low roadside building/tree layers occupy the bottom of this view;
    # placing a full motel immediately behind the signs previously hid the
    # distant hill and created a large, incorrect blank facade.
    import_asset('roadside-motel',(60,-42,0),height=3.6,yaw=math.pi/2)
    for x,y,h in [(44,-33,5.3),(52,-44,6.2),(56,-28,4.8),(40,-49,4.9)]:
        root,objs=import_asset('plane-tree',(x,y,0),height=h);foliage_materials(objs)
    return {'ground_z':0,'seller_photo':(2,-4,0),'car_origin':(0,0,0),
            'lookout_material':material_proof}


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
    # The source's skyline is low and distant.  R03's blocks were at
    # boulevard distance and occupied half the sky above the car.
    for x,y,h in [(-140,540,32),(-85,620,44),(-180,710,38),(150,600,47),(230,730,55),(85,760,40)]:
        import_asset('office-tower',(x,y,0),height=h,yaw=.2 if x<0 else -.15)
    for side in [-1,1]:
        for i,y in enumerate([25,65,110,155,205]):
            palm((side*11,y,0),12+i%3,.3*i,'PWA')
            if i%2==0:import_asset('street-lamp',(side*7.1,y-12,0),height=8,yaw=side*math.pi/2)
    return {'ground_z':0,'lane_center_x':0,'double_yellow_x':[1.55,1.72]}


def neon_street():
    from .neon_architecture import build_neon_architecture
    import sys
    return build_neon_architecture(sys.modules[__name__])


def mall():
    # F195 is an open paved lot, a distant tree line/domed silhouette and a
    # small red-roof pavilion.  No close shopping facade or legible store
    # brand is observed, so the prior speculative mall frontage is removed.
    material=photo_material('concrete_floor_02','Open lot dusty pale paving',4.5,True)
    ramp=next(node for node in material.node_tree.nodes if node.type=='VALTORGB')
    ramp.color_ramp.elements[0].color=(.24,.21,.135,1)
    ramp.color_ramp.elements[1].color=(.42,.36,.23,1)
    box('Open lot continuous paving',(0,100,-.09),(1400,1400,.16),material)
    white=mat('Faded white parking markings',(.63,.59,.43),.94)
    for x in range(-42,43,3):
        for y in [-28,-14,0,14,28]:box('Open lot parking bay',(x+1.5,y,.005),(.065,6.8,.006),white)
    for y in [-31.4,-17.4,-3.4,10.6,24.6]:box('Parking bay rear marker',(0,y,.006),(90,.07,.007),white)
    cream=mat('Distant lot architecture cream',(.55,.52,.39),.9)
    grey=mat('Distant dome grey metal',(.24,.28,.25),.72,.2)
    gold=mat('Distant small dome muted gold',(.44,.30,.08),.72,.32)
    def dome(name,center,radius,height,material):
        vertices=[];faces=[];segments=32;rings=10
        for j in range(rings+1):
            a=j/rings*math.pi/2
            for i in range(segments):
                t=math.tau*i/segments
                vertices.append((center[0]+radius*math.cos(a)*math.cos(t),center[1]+radius*math.cos(a)*math.sin(t),center[2]+height*math.sin(a)))
        for j in range(rings):
            for i in range(segments):
                k=j*segments+i;n=j*segments+(i+1)%segments
                faces.append((k,n,n+segments,k+segments))
        mesh=bpy.data.meshes.new(name);mesh.from_pydata(vertices,[],faces);mesh.materials.append(material)
        ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob)
        for face in mesh.polygons:face.use_smooth=True
    # Projection hypotheses at real depth, not camera-attached cards.
    main=(-229,322,0)
    cylinder('Distant circular cream building',_sign_point(main,0,z=3.7),10.5,7.4,cream,32)
    dome('Distant low round dome',_sign_point(main,0,z=7.4),10.8,4.5,grey)
    cylinder('Distant dome lantern',_sign_point(main,0,z=14.3),1.5,4.8,cream,16)
    dome('Distant lantern cap',_sign_point(main,0,z=16.7),1.7,2.0,gold)
    small=(-213,323,0)
    cylinder('Distant slender cream tower',_sign_point(small,0,z=6.4),2.5,12.8,cream,16)
    dome('Distant small gold dome',_sign_point(small,0,z=12.8),2.7,3.1,gold)
    red=mat('Open lot pavilion muted red roof',(.24,.045,.033),.9)
    box('Small distant pavilion cream shell',(-52.2,115.8,2.0),(8.5,6.0,4.0),cream,.04)
    for side in [-1,1]:
        roof=box('Pavilion red sloping roof',(-52.2+side*2.18,115.8,4.65),(4.7,6.6,.18),red)
        roof.rotation_euler.y=side*math.radians(24)
    for i,x in enumerate(range(-152,45,7)):
        root,objs=import_asset('plane-tree',(x,160+(i%3)*12,0),height=6.2+i%4,yaw=i*.31);foliage_materials(objs)
    hedge=mat('Open lot distant low vegetation',(.065,.10,.025),.96)
    box('Open lot continuous distant green boundary',(-60,173,1.0),(220,5,2),hedge)
    pole=mat('Open lot pale steel light poles',(.45,.46,.38),.75,.25)
    for x,y,h in [(-28.3,42.9,10.2),(-63,100,11),(3,108,11),(-100,151,10.5)]:
        rod('Open lot tall multiarm light',(x,y,0),(x,y,h),.065,pole)
        for a in [0,2.1,4.2]:
            end=(x+2.3*math.cos(a),y+2.3*math.sin(a),h+.42)
            rod('Open lot light arm',(x,y,h-.45),end,.045,pole)
            box('Open lot narrow light head',end,(.73,.18,.11),pole,.015,rotation=a)
    return {'ground_z':0}


def garage():
    floor=photo_material('damaged_concrete_floor_03','Garage stained floor',2.6)
    floor_nodes,floor_links=floor.node_tree.nodes,floor.node_tree.links
    base=floor_nodes.get('Principled BSDF').inputs['Base Color']
    original_color=base.links[0].from_socket
    tint=floor_nodes.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1
    tint.inputs[2].default_value=(.72,1.03,.60,1)
    floor_links.new(original_color,tint.inputs[1]);floor_links.new(tint.outputs[0],base)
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
        box('Fluorescent ceiling fixture',(x,y,2.55),(2.6,.36,.08),glow,.02)
        area_light('Garage practical',(x,y,2.49),(x,y,0),105,2.5,(1,.88,.63),.35)
    window=mat('Garage window daylight',(.8,.88,1),.2,emission=2)
    box('Small garage rear window',(3.8,8.24,1.85),(2.0,.02,.8),window)
    for x in [3.1,3.8,4.5]:box('Window mullion',(x,8.20,1.85),(.04,.045,.8),beam)
    area_light('Rear window fill',(3.8,8,1.85),(0,0,1),60,2,(.75,.82,1))
    area_light('Garage broad reflected practical',(-2,-2,2.40),(0,0,.8),80,5,(1,.88,.62))
    return {'ground_z':0,'repair_kneel':(1.45,-1.2,0)}


def bridge():
    ground(140,40)
    # Raw decoded source vertices put deck_asphalt 6.6566 m above the
    # normalized root at this scale. Align that surface with wheel contact
    # Z=0, and keep the camera inside the X-longitudinal truss corridor.
    # R03's quarter turn put its camera outside a rail and below the deck.
    root,objects=import_asset('steel-truss-bridge',(0,0,-6.6566),height=13,yaw=0)
    # R04 proved that the source truss's repeated tunnel bays do not match
    # the reference's broad portal beams. Keep the licensed real roadbed/
    # abutments, and reconstruct only the visible structural bay as native
    # full-depth I-girders. The downloaded original asset is never mutated.
    for ob in objects:
        if ob.type!='MESH':continue
        original=ob.data
        kept=[p for p in original.polygons if 'truss_steel' not in original.materials[p.material_index].name]
        indices=sorted({v for p in kept for v in p.vertices});index={v:i for i,v in enumerate(indices)}
        mesh=bpy.data.meshes.new('Licensed bridge roadbed adapted from source')
        mesh.from_pydata([tuple(original.vertices[i].co) for i in indices],[],
                         [tuple(index[v] for v in p.vertices) for p in kept])
        for material in original.materials:mesh.materials.append(material)
        for p,old in zip(mesh.polygons,kept):
            p.material_index=old.material_index;p.use_smooth=old.use_smooth
        for layer in original.uv_layers:
            uv=mesh.uv_layers.new(name=layer.name)
            for p,old in zip(mesh.polygons,kept):
                for dst,src in zip(p.loop_indices,old.loop_indices):uv.data[dst].uv=layer.data[src].uv
        mesh.update();ob.data=mesh
    root['reference_adaptation']='Original roadbed retained; nonmatching tunnel truss replaced by observed portal bay'
    box('Bridge continuous driving deck',(0,0,-.062),(70,8.8,.12),photo_material('concrete_floor_02','Bridge worn deck',1.8,True))
    cam=Vector((10.2,1,.22));forward=(Vector((.2,0,.83))-cam).normalized()
    right=forward.cross(Vector((0,0,1))).normalized();up=right.cross(forward)
    focal=1920*35/36
    def portal_point(x,y):
        ray=forward+right*((x-540)/focal)+up*((960-y)/focal)
        return cam+ray*((-6.0-cam.x)/ray.x)
    steel=mat('Reference bridge dark blue structural steel',(.014,.021,.026),.72,.45)
    def girder(name,a,b,width=.68,depth=.82):
        a,b=Vector(a),Vector(b);direction=(b-a).normalized()
        normal=Vector((1,0,0));side=direction.cross(normal).normalized()
        half_w,half_d=width/2,depth/2;t=.075;web=.07
        section=[(-half_w,-half_d),(half_w,-half_d),(half_w,-half_d+t),(web,-half_d+t),
                 (web,half_d-t),(half_w,half_d-t),(half_w,half_d),(-half_w,half_d),
                 (-half_w,half_d-t),(-web,half_d-t),(-web,-half_d+t),(-half_w,-half_d+t)]
        vertices=[tuple(c+side*x+normal*y) for c in (a,b) for x,y in section];count=len(section)
        faces=[tuple(reversed(range(count))),tuple(range(count,count*2))]
        faces += [(i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count)]
        mesh=bpy.data.meshes.new(name);mesh.from_pydata(vertices,[],faces);mesh.materials.append(steel);mesh.update()
        ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob)
        bevel=ob.modifiers.new('Structural steel edge radius','BEVEL');bevel.width=.018;bevel.segments=2
        ob.modifiers.new('Structural steel weighted normals','WEIGHTED_NORMAL')
    for name,a,b,w in [
        ('Bridge dominant upright',(630,-120),(645,1110),.78),
        ('Bridge right portal upright',(1110,-150),(1110,1110),.94),
        ('Bridge upper transverse girder',(-170,430),(1180,220),.80),
        ('Bridge left diagonal girder',(-180,450),(280,-120),.90),
        ('Bridge right diagonal girder',(630,690),(1160,100),.74)]:
        girder(name,portal_point(*a),portal_point(*b),w)
    wall=mat('Bridge far dark concrete wall',(.035,.041,.044),.94)
    box('Bridge left distant retaining wall',(-24,-9.7,2.2),(36,.45,4.4),wall)
    rail=mat('Bridge distant railing',(.025,.031,.036),.78,.3)
    for x in range(-41,-5,2):rod('Bridge distant rail post',(x,-9.7,4.35),(x,-9.7,5.0),.024,rail)
    rod('Bridge distant railing top',(-42,-9.7,5),(-6,-9.7,5),.026,rail)
    area_light('Bridge broad moonlit road fill',(7,-1,7),(0,0,.4),1350,8,(.73,.82,1),8)
    area_light('Bridge soft reflected warm fill',(5,-6,3.8),(0,0,.7),230,6,(.88,.81,.67),6)
    moon=mat('Moon diffuse glow',(.72,.67,.49),1,.0,1.7)
    nodes,links=moon.node_tree.nodes,moon.node_tree.links
    noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=6.5;noise.inputs['Detail'].default_value=4
    ramp=nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.25,.23,.16,1);ramp.color_ramp.elements[1].color=(.82,.78,.58,1)
    links.new(noise.outputs['Fac'],ramp.inputs[0]);links.new(ramp.outputs[0],nodes.get('Principled BSDF').inputs['Emission Color'])
    # Exact upper-left ray through the observed low camera; no image card.
    point=cam+180*(forward+right*((240-540)/(1920*35/36))+up*((960-180)/(1920*35/36)))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,radius=4.75,location=point)
    bpy.context.object.name='Observed full moon';bpy.context.object.data.materials.append(moon)
    return {'ground_z':0}


def beach():
    # Adjacent day/dusk source frames show a broad, subdued granular surface,
    # rather than conspicuous sand dunes or a close palm trunk at the left.
    surface=photo_material('concrete_floor_02','Coastal flat granular surface',4.6,True)
    ramp=next(node for node in surface.node_tree.nodes if node.type=='VALTORGB')
    ramp.color_ramp.elements[0].color=(.16,.15,.12,1)
    ramp.color_ramp.elements[1].color=(.34,.31,.25,1)
    box('Coastal level foreground',(0,5,-.1),(300,400,.2),surface)
    water=mat('Ocean at horizon',(.065,.14,.18),.18,.25)
    box('Ocean beyond beach',(0,-445,-.15),(2000,500,.1),water)
    # Shared lower camera preserves the car fit and observed ~980px horizon.
    # Palm anchors are real world-space reconstructions, not view-facing art.
    cam=Vector((.2,5.5,.8));forward=(Vector((-.05,0,.845))-cam).normalized()
    right=forward.cross(Vector((0,0,1))).normalized();up=right.cross(forward)
    focal=1920*43/36
    def at_height(x,y,z):
        ray=forward+right*((x-540)/focal)+up*((960-y)/focal)
        depth=(z-cam.z)/ray.z
        if depth<=0:raise ValueError('Coast palm landmark behind camera')
        return cam+depth*ray
    top_left=at_height(40,550,15.0)
    root_left=(top_left.x,top_left.y,0)
    palm(root_left,15.0,.3,'PWA')
    top_middle=at_height(268,675,16.0)
    root_middle=(top_middle.x,top_middle.y,0)
    palm(root_middle,16.0,1.1,'PWA')
    leaning_root=at_height(235,1000,0)
    leaning=palm(tuple(leaning_root),9.5,0,'PWA');leaning.rotation_euler.y=.60
    near_root=at_height(1450,1010,0)
    near=palm(tuple(near_root),20.5,0,'PWA');near.rotation_euler.y=.80
    # Faint terrain/promenade line near the coast gives the low depth layer
    # seen behind the seated figure without inventing close foreground props.
    line=mat('Coastal distant dark seam',(.055,.055,.044),.95)
    box('Coastal distant edge joint',(0,-48,.002),(200,.055,.003),line)
    return {'ground_z':0,'beach_sit':(1.6,2.0,0),
            'beach_diagnostics':{'status':'CANDIDATE_PENDING_NATIVE_MOTION_QA',
             'reference_frames':[309,329],'camera_horizon_reference_px':978.8,
             'palm_roots':[list(root_left),list(root_middle),list(leaning_root),list(near_root)]}}


def campus():
    from .location_campus import build_campus
    return build_campus()


def build_location(env_name):
    if env_name=='city_sale':
        from .location_city import build_city_sale
        return build_city_sale()
    builders={'lookout':lookout,'sunset_road':lambda:street(False), 'mall_lot':mall,
              'garage':garage,'night_bridge':bridge,'neon_street':neon_street,
              'campus':campus,'beach':beach,'city_sale':street}
    return builders[env_name]()


def add_smoke(origin, age=0, strength=1, origin_at_phase=None):
    """Finite deterministic emissions; old puffs retain their birth position.

    A moving emitter may supply its analytic position at the birth phase.
    No modulo wrap resets an already-visible puff to a different location,
    and no simulator state is required when chunks render out of order.
    """
    rng=random.Random(553)
    for i in range(24):
        birth=-.16+i*.043
        lateral=rng.uniform(-1,1);jitter=rng.uniform(-.25,.25)
        phase=age-birth
        if phase<0 or phase>1.20:continue
        base=origin_at_phase(max(0,min(1,birth))) if origin_at_phase else origin
        fade_in=min(1,phase/.06);fade_out=max(0,1-phase/1.20)
        r=.22+phase*1.05
        x=base[0]+lateral*(.28+phase*.65)
        y=base[1]+phase*(.65 if origin_at_phase else 4.2)+jitter
        z=base[2]+.16+phase*.45
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=(x,y,z))
        ob=bpy.context.object;ob.name='Deterministic rear tire smoke';ob.scale=(r,r*.92,r*.62)
        ob['birth_phase']=birth;ob['age_phase']=phase
        ob['emitter_history_used']=bool(origin_at_phase)
        material=bpy.data.materials.new('Tire smoke density');material.use_nodes=True
        nodes=material.node_tree.nodes;links=material.node_tree.links;nodes.clear()
        out=nodes.new('ShaderNodeOutputMaterial');volume=nodes.new('ShaderNodeVolumePrincipled')
        coords=nodes.new('ShaderNodeTexCoord')
        distance=nodes.new('ShaderNodeVectorMath');distance.operation='DISTANCE';distance.inputs[1].default_value=(.5,.5,.5)
        links.new(coords.outputs['Generated'],distance.inputs[0])
        edge=nodes.new('ShaderNodeMapRange');edge.inputs['From Min'].default_value=.10;edge.inputs['From Max'].default_value=.50
        edge.inputs['To Min'].default_value=1;edge.inputs['To Max'].default_value=0
        links.new(distance.outputs['Value'],edge.inputs[0])
        noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=4.0;noise.inputs['Detail'].default_value=2.5
        links.new(coords.outputs['Generated'],noise.inputs[0])
        structure=nodes.new('ShaderNodeMath');structure.operation='MULTIPLY'
        links.new(edge.outputs[0],structure.inputs[0]);links.new(noise.outputs['Fac'],structure.inputs[1])
        density=nodes.new('ShaderNodeMath');density.operation='MULTIPLY';density.inputs[1].default_value=max(0,strength*fade_in*fade_out*.34)
        links.new(structure.outputs[0],density.inputs[0]);links.new(density.outputs[0],volume.inputs['Density'])
        volume.inputs['Color'].default_value=(.88,.89,.90,1)
        volume.inputs['Anisotropy'].default_value=.08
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
