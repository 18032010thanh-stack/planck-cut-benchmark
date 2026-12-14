"""Small native Blender construction helpers; no reference raster is imported."""
import math
import bpy
from mathutils import Vector


def material(name, color, roughness=.5, metallic=0., emission=0.):
    found = bpy.data.materials.get(name)
    if found:
        return found
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = m.node_tree.nodes.get('Principled BSDF')
    c = tuple(color[:3]) + (1.,)
    bs.inputs['Base Color'].default_value = c
    bs.inputs['Roughness'].default_value = roughness
    bs.inputs['Metallic'].default_value = metallic
    if emission:
        bs.inputs['Emission Color'].default_value = c
        bs.inputs['Emission Strength'].default_value = emission
    m.diffuse_color = c
    return m


def noisy_material(name, colors, scale=6., roughness=.8, bump=.02):
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    m = material(name, colors[0], roughness)
    nt = m.node_tree
    bs = nt.nodes.get('Principled BSDF')
    coord = nt.nodes.new('ShaderNodeTexCoord')
    tex = nt.nodes.new('ShaderNodeTexNoise')
    tex.inputs['Scale'].default_value = scale
    tex.inputs['Detail'].default_value = 4.
    tex.inputs['Roughness'].default_value = .7
    nt.links.new(coord.outputs['Object'], tex.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    for e, c in zip(ramp.color_ramp.elements, colors):
        e.color = tuple(c[:3]) + (1.,)
    nt.links.new(tex.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bs.inputs['Base Color'])
    if bump:
        b = nt.nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = .4
        b.inputs['Distance'].default_value = bump
        nt.links.new(tex.outputs['Fac'], b.inputs['Height'])
        nt.links.new(b.outputs['Normal'], bs.inputs['Normal'])
    return m


def finish(obj, name, mat=None, parent=None):
    obj.name = name
    if mat is not None:
        obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def cube(name, loc, dims, mat, bevel=0., parent=None):
    # Direct data construction avoids a dependency-graph rebuild for every
    # dashboard button, curb and window after the traffic geometry is present.
    a,b,c=(v*.5 for v in dims)
    vertices=[(-a,-b,-c),(a,-b,-c),(a,b,-c),(-a,b,-c),
              (-a,-b,c),(a,-b,c),(a,b,c),(-a,b,c)]
    faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    o=mesh(name,vertices,faces,mat,parent)
    o.location=loc
    if bevel:
        b = o.modifiers.new('Manufactured edge', 'BEVEL')
        b.width = bevel
        b.segments = 2
        b = o.modifiers.new('Surface normals', 'WEIGHTED_NORMAL')
    return o


def mesh(name, vertices, faces, mat, parent=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    o = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(o)
    return finish(o, name, mat, parent)


def line(name, points, radius, mat, parent=None, closed=False):
    data = bpy.data.curves.new(name, 'CURVE')
    data.dimensions = '3D'
    data.resolution_u = 1
    data.bevel_depth = radius
    data.bevel_resolution = 2
    spl = data.splines.new('POLY')
    spl.points.add(len(points)-1)
    for p, co in zip(spl.points, points):
        p.co = (*co, 1.)
    spl.use_cyclic_u = closed
    o = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(o)
    return finish(o, name, mat, parent)


def rod(name, a, b, radius, mat, vertices=16, parent=None):
    a, b = Vector(a), Vector(b)
    h=(b-a).length*.5
    n=vertices
    points=[(radius*math.cos(i*math.tau/n),radius*math.sin(i*math.tau/n),z)
            for z in [-h,h] for i in range(n)]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    o=mesh(name,points,faces,mat,parent)
    o.location=(a+b)*.5
    o.rotation_euler = (b-a).to_track_quat('Z','Y').to_euler()
    return o


def text(name, body, loc, size, mat, rotation=(0.,0.,0.), font=None, align='CENTER', parent=None):
    data = bpy.data.curves.new(name, 'FONT')
    data.body = body
    data.size = size
    data.align_x = align
    data.align_y = 'CENTER'
    data.space_line = 1.
    if font:
        data.font = bpy.data.fonts.load(str(font))
    o = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rotation
    return finish(o, name, mat, parent)


def empty(name, parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    return o


def look_at(cam, target, roll=0.):
    cam.rotation_euler = (Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    if roll:
        cam.rotation_euler.rotate_axis('Z', roll)


def camera(name, loc, target, lens=35., roll=0.):
    data = bpy.data.cameras.new(name)
    o = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    data.lens = lens
    data.sensor_width = 36.
    data.clip_start = .025
    data.clip_end = 1500.
    look_at(o, target, roll)
    bpy.context.scene.camera = o
    return o


def setup_scene(samples=32):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.cycles.seed = 414
    s.cycles.max_bounces = 8
    s.render.resolution_x = 1080
    s.render.resolution_y = 1920
    s.render.resolution_percentage = 100
    s.render.fps = 24
    s.render.fps_base = 1.
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGB'
    s.render.image_settings.color_depth = '8'
    s.render.film_transparent = False
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium Low Contrast'
    world = bpy.data.worlds.new('Overcast daylight')
    world.use_nodes = True
    # The source has a pale sky and bright, diffuse street-level illumination.
    # Keep the visible sky independent of the stronger overcast lighting.
    nt = world.node_tree
    illumination = nt.nodes.get('Background')
    illumination.inputs['Color'].default_value = (.83,.86,.90,1.)
    illumination.inputs['Strength'].default_value = 2.4
    visible_sky = nt.nodes.new('ShaderNodeBackground')
    visible_sky.inputs['Color'].default_value = (.57,.68,.83,1.)
    visible_sky.inputs['Strength'].default_value = .65
    rays = nt.nodes.new('ShaderNodeLightPath')
    sky_mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(rays.outputs['Is Camera Ray'],sky_mix.inputs[0])
    nt.links.new(illumination.outputs['Background'],sky_mix.inputs[1])
    nt.links.new(visible_sky.outputs['Background'],sky_mix.inputs[2])
    nt.links.new(sky_mix.outputs[0],nt.nodes.get('World Output').inputs['Surface'])
    s.world = world
    sun_data = bpy.data.lights.new('Overcast sun','SUN')
    sun_data.energy = .9
    sun_data.angle = math.radians(40.)
    sun = bpy.data.objects.new('Overcast sun',sun_data)
    s.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(12), math.radians(-6), math.radians(-20))
    s['project'] = 'driving-manual-uphill'
    s['stage'] = 'environment-only-candidate'
    s['source_raster_used'] = False
    return s
