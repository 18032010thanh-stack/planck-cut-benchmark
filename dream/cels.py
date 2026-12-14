"""An orthographic cutout stage. Coordinates in half-HD drawing units, y down."""
import bpy
import math
import re
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
from contextlib import contextmanager
from functools import lru_cache
from math import cos, sin, tau, hypot

INK = '231d2d'
CREAM = 'fff8e7'
matrix = (1, 0, 0, 1, 0, 0)
vertices, faces, colors = [], [], []


def transform(x, y):
    a, b, c, d, tx, ty = matrix
    return a*x+c*y+tx, b*x+d*y+ty


@contextmanager
def group(x=0, y=0, angle=0, sx=1, sy=None):
    global matrix
    old = matrix
    if sy is None:
        sy = sx
    tx, ty = transform(x, y)
    a, b, c, d = old[:4]
    u, v = cos(angle), sin(angle)
    matrix = ((a*u+c*v)*sx, (b*u+d*v)*sx, (c*u-a*v)*sy, (d*u-b*v)*sy, tx, ty)
    try:
        yield
    finally:
        matrix = old


@lru_cache(None)
def linear(color):
    def channel(value):
        s = int(value, 16)/255
        return s/12.92 if s <= .04045 else ((s+.055)/1.055)**2.4
    return tuple(channel(color[i:i+2]) for i in (0, 2, 4)) + (1,)


def polygon(points, color):
    if not color or len(points) < 3:
        return
    offset = len(vertices)
    z = offset * .0004
    path = [Vector(p) for p in points]
    vertices.extend((x, -y, z) for x, y in map(lambda p: transform(*p), points))
    colors.extend([linear(color)] * len(points))
    faces.extend((offset+a, offset+b, offset+c) for a, b, c in tessellate_polygon([path]))


def rim(x, y, rx, ry, n=32):
    return [(x+rx*cos(tau*i/n), y+ry*sin(tau*i/n)) for i in range(n)]


def oval(x, y, rx, ry, color, width=0, edge=INK):
    if width and color is None:
        line(rim(x,y,rx,ry),width,edge,True)
        return
    if width:
        polygon(rim(x, y, rx+width/2, ry+width/2), edge)
    polygon(rim(x, y, rx, ry), color)


def line(points, width=3, color=INK, loop=False):
    half = width/2
    # Joined strips with round end caps. Keep inside and outside turns independent.
    sides = []
    for p, q in zip(points, points[1:] + (points[:1] if loop else [])):
        dx, dy = q[0]-p[0], q[1]-p[1]
        scale = half/max(hypot(dx, dy), .00001)
        sides.append((-dy*scale, dx*scale))
    if not sides:
        return
    previous = None
    for i, (x, y) in enumerate(points + (points[:1] if loop else [])):
        u, v = sides[(i-1)%len(sides)] if i or loop else sides[0]
        a, b = sides[i%len(sides)] if i < len(sides) or loop else sides[-1]
        k = max(.55, 1+(a*u+b*v)/(half*half))
        nx, ny = (a+u)/k, (b+v)/k
        pair = [(x+nx, y+ny), (x-nx, y-ny)]
        if previous:
            polygon(previous+pair[::-1], color)
        previous = pair
    if not loop:
        for pt in (points[0], points[-1]):
            polygon(rim(*pt, half, half, 10), color)


@lru_cache(4096)
def path_points(spec):
    items = iter(re.findall(r'[QLC]|-?\d+(?:\.\d+)?', spec))
    def point():
        return float(next(items)), float(next(items))
    points = [point()]
    for kind in items:
        if kind == 'L':
            points.append(point())
            continue
        controls = [points[-1], point(), point()]
        if kind == 'C':
            controls.append(point())
        for step in range(1, 11):
            t = step / 10
            values = controls
            while len(values)>1:
                values = [((1-t)*x+t*a, (1-t)*y+t*b)
                          for (x,y),(a,b) in zip(values, values[1:])]
            points.append(values[0])
    if points[-1] == points[0]:
        points.pop()
    return points


def shape(spec, color, width=0, edge=INK):
    points = path_points(spec) if isinstance(spec, str) else spec
    polygon(points, color)
    if width:
        line(points, width, edge, True)


def stroke(spec, width=3, color=INK):
    line(path_points(spec), width, color)


def star(x, y, r, color, n=4):
    shape([(x+cos(i*math.pi/n)*r*(.34 if i%2 else 1),
            y+sin(i*math.pi/n)*r*(.34 if i%2 else 1)) for i in range(n*2)], color)


def stage():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    data = bpy.data.cameras.new('Rostrum')
    data.type = 'ORTHO'
    data.ortho_scale = 960
    camera = bpy.data.objects.new('Rostrum', data)
    scene.collection.objects.link(camera)
    camera.location = (270, -480, 600)
    scene.camera = camera
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 0
    scene.cycles.filter_width = .1
    scene.render.film_transparent = True
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = 1620
    scene.render.resolution_y = 2880
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'Standard'
    scene.render.dither_intensity = 0
    material = bpy.data.materials.new('Printed ink')
    material.use_nodes = True
    nodes = material.node_tree.nodes
    attr = nodes.new('ShaderNodeVertexColor')
    attr.layer_name = 'Palette'
    emission = nodes.new('ShaderNodeEmission')
    links = material.node_tree.links
    links.new(attr.outputs[0], emission.inputs[0])
    links.new(emission.outputs[0], nodes.get('Material Output').inputs[0])
    return scene, material


def build(scene, material, name):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    attr = mesh.color_attributes.new(name='Palette', type='FLOAT_COLOR', domain='POINT')
    attr.data.foreach_set('color', [value for color in colors for value in color])
    mesh.update()
    cel = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(cel)
    vertices.clear()
    colors.clear()
    faces.clear()
    return cel
