"""S09 fixed-world open-lot context, fitted to actual source191/195/200.

The native R09 lot had misplaced small domes, a detached row of black trees,
a plain gable pavilion and raised parking bars. The 1400m flat ground also
occluded the below-terrace bases implied by the observed distant landmarks.
This candidate preserves the car, camera, light rig and original licensed
paving material. It bounds the high parking terrace, supplies a continuous
far grade, reuses source trees and constructs only visible exterior forms.

Architecture depth/type and the unseen grade are reconstruction inferences.
The source moves slightly during191--200; this helper deliberately remains
world-fixed at the195 fit while the separately owned camera stays frozen.
No source image, screen-space scenery or generated image enters production.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path


VERSION = 'V01_S09_OPEN_LOT_FIXED_WORLD_R01'
PLANE_TREE_SHA256 = 'c32b9fe0ec875a7adaca31fb5e0b5a7a7afb042d5518515c6de5813c7459f2cc'
REFERENCE_SIZE = (1080, 1920)
CAMERA_LOCATION = (3.9920001, -6.973, 1.4630001)
CAMERA_RIGHT = (.8395008, .5433584, 0.)
CAMERA_UP = (-.0737634, .113966, .9907425)
CAMERA_FORWARD = (-.5383283, .8317291, -.1357545)
FOCAL_PIXELS = 1920*38/36
FAR_GROUND_Z = -4.10
NEAR_GROUND_Z = -.01
PAINT_Z = -.0095
TERRACE_END_M = 60.
SLOPE_END_M = 85.
HAZE_START_M = 45.
HAZE_END_M = 900.
HAZE_DENSITY = .00075
HAZE_COLOR = (.91, .87, .64, 1.)
TREE_SCREEN_X = (-40, 0, 45, 90, 125, 150, 190, 230, 285, 325,
                 365, 405, 445, 485, 525, 565, 605, 645, 685, 725,
                 765, 805, 845, 885, 930, 970, 1010, 1050, 1090)
TREE_TOPS = (682, 690, 681, 672, 677, 683, 690, 680, 676, 662,
             653, 679, 689, 677, 653, 666, 684, 686, 674, 662,
             661, 668, 669, 661, 648, 640, 633, 642, 654)


def _unit(vector):
    size = math.sqrt(sum(v*v for v in vector))
    return tuple(v/size for v in vector)


FORWARD_XY = _unit(CAMERA_FORWARD[:2])
RIGHT_XY = _unit(CAMERA_RIGHT[:2])


def at_depth(pixel, depth):
    """Pure fixed-camera reconstruction, returns an ordinary world point."""
    x, y = pixel
    right = (x-540)*depth/FOCAL_PIXELS
    up = (960-y)*depth/FOCAL_PIXELS
    return tuple(CAMERA_LOCATION[i]+CAMERA_FORWARD[i]*depth+
                 CAMERA_RIGHT[i]*right+CAMERA_UP[i]*up for i in range(3))


def ground_ray(pixel, z=PAINT_Z):
    ray = tuple(CAMERA_FORWARD[i]+CAMERA_RIGHT[i]*(pixel[0]-540)/FOCAL_PIXELS+
                CAMERA_UP[i]*(960-pixel[1])/FOCAL_PIXELS for i in range(3))
    if ray[2] >= 0:
        raise ValueError('Parking marking ray does not meet the ground')
    length = (z-CAMERA_LOCATION[2])/ray[2]
    return tuple(CAMERA_LOCATION[i]+ray[i]*length for i in range(3))


def project(point):
    q = tuple(point[i]-CAMERA_LOCATION[i] for i in range(3))
    depth = sum(a*b for a, b in zip(q, CAMERA_FORWARD))
    if depth <= 0:
        raise ValueError('Context point is behind the fixed source camera')
    return (540+FOCAL_PIXELS*sum(a*b for a, b in zip(q, CAMERA_RIGHT))/depth,
            960-FOCAL_PIXELS*sum(a*b for a, b in zip(q, CAMERA_UP))/depth)


def grade_z(distance):
    if distance <= TERRACE_END_M:
        return NEAR_GROUND_Z
    if distance >= SLOPE_END_M:
        return FAR_GROUND_Z
    u = (distance-TERRACE_END_M)/(SLOPE_END_M-TERRACE_END_M)
    return NEAR_GROUND_Z+(FAR_GROUND_Z-NEAR_GROUND_Z)*u


def site_point(lateral, distance, z=None):
    return (CAMERA_LOCATION[0]+RIGHT_XY[0]*lateral+FORWARD_XY[0]*distance,
            CAMERA_LOCATION[1]+RIGHT_XY[1]*lateral+FORWARD_XY[1]*distance,
            grade_z(distance) if z is None else z)


def _mesh(name, vertices, faces, material):
    import bpy
    data = bpy.data.meshes.new(name+' mesh')
    data.from_pydata(vertices, [], faces)
    data.materials.append(material)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj['mall_open_lot_refinement'] = VERSION
    return obj


def _box(name, center, size, material, yaw=0.):
    c, s = math.cos(yaw), math.sin(yaw)
    vertices = []
    for z in (-.5, .5):
        for y in (-.5, .5):
            for x in (-.5, .5):
                a, b = x*size[0], y*size[1]
                vertices.append((center[0]+c*a-s*b, center[1]+s*a+c*b,
                                 center[2]+z*size[2]))
    return _mesh(name, vertices,
                 [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4),
                  (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], material)


def _lathe(name, xy, profile, material, segments=32):
    vertices, rings, faces = [], [], []
    for radius, z in profile:
        if radius <= 1e-9:
            rings.append([len(vertices)])
            vertices.append((xy[0], xy[1], z))
        else:
            ring = []
            for i in range(segments):
                angle = math.tau*i/segments
                ring.append(len(vertices))
                vertices.append((xy[0]+radius*math.cos(angle),
                                 xy[1]+radius*math.sin(angle), z))
            rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1:
            faces += [(a[0], b[(i+1) % segments], b[i]) for i in range(segments)]
        elif len(b) == 1:
            faces += [(a[i], a[(i+1) % segments], b[0]) for i in range(segments)]
        else:
            faces += [(a[i], a[(i+1) % segments], b[(i+1) % segments], b[i])
                      for i in range(segments)]
    if len(rings[0]) > 1:
        faces.append(tuple(reversed(rings[0])))
    if len(rings[-1]) > 1:
        faces.append(tuple(rings[-1]))
    obj = _mesh(name, vertices, faces, material)
    for face in obj.data.polygons:
        if len(face.vertices) <= 4:
            face.use_smooth = True
    return obj


def _paint(C, material):
    a, b = ground_ray((539, 1250)), ground_ray((745, 1140))
    tangent = _unit((b[0]-a[0], b[1]-a[1]))
    normal = (tangent[1], -tangent[0])
    vertices, faces, stripes = [], [], []

    def stripe(name, start, end, width):
        direction = _unit((end[0]-start[0], end[1]-start[1]))
        side = (-direction[1]*width/2, direction[0]*width/2)
        first = len(vertices)
        vertices.extend([(start[0]-side[0], start[1]-side[1], PAINT_Z),
                         (end[0]-side[0], end[1]-side[1], PAINT_Z),
                         (end[0]+side[0], end[1]+side[1], PAINT_Z),
                         (start[0]+side[0], start[1]+side[1], PAINT_Z)])
        faces.append(tuple(range(first, first+4)))
        stripes.append({'role': name, 'start': list(start), 'end': list(end), 'width_m': width})

    def point(along, across=0):
        return (a[0]+tangent[0]*along+normal[0]*across,
                a[1]+tangent[1]*along+normal[1]*across, PAINT_Z)

    stripe('observed near divider', point(0), point(6.5), .11)
    stripe('observed short terminal cap', ground_ray((434, 1223)),
           ground_ray((581, 1266)), .095)
    stripe('left adjacent bay beyond the front shadow', point(2.8, -2.7), point(7., -2.7), .08)
    # Only the observed distant rows: no long bar crosses the foreground.
    for row in (8.5, 20.5, 32.5):
        for column in range(-7, 8):
            across = column*2.7
            stripe('distant parking divider', point(row, across), point(row+5.4, across), .075)
        stripe('distant row end', point(row+5.4, -18.9), point(row+5.4, 18.9), .07)
    obj = _mesh('S09 flat worn parking paint', vertices, faces, material)
    obj.visible_shadow = False
    obj['physical_role'] = 'Coplanar paint,0.5mm above unchanged paving top; no raised bar or cast shadow'
    return {'object': obj.name, 'strips': stripes, 'paint_z': PAINT_Z,
            'near_divider_reference_points': [[539, 1250], [745, 1140]],
            'screen_measurement_tolerance_px': 10,
            'unseen_rear_continuation': 'Physical straight extension; partly occluded by car in source'}


def _terrain(material):
    stations = (-160., 0., TERRACE_END_M, SLOPE_END_M, 350., 700., 1300.)
    vertices = [site_point(x, d) for d in stations for x in (-700., 700.)]
    faces = [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(len(stations)-1)]
    return _mesh('S09 bounded parking terrace and lower distant grade', vertices, faces, material)


def _landmarks(C):
    cream = C.mat('S09 distant warm grey masonry', (.48, .47, .35), .91)
    pale = C.mat('S09 distant pale ledges', (.57, .55, .41), .88)
    grey = C.mat('S09 circular landmark grey roof', (.26, .29, .24), .82, .12)
    gold = C.mat('S09 muted distant gold cap', (.44, .31, .09), .75, .25)
    glass = C.mat('S09 distant recess shadow', (.13, .15, .12), .91)
    base = FAR_GROUND_Z
    main = at_depth((200, 715), 350.)
    xy = main[:2]
    _lathe('S09 broad circular grey landmark drum', xy,
           [(9.0, base), (9.0, base+.6), (9.6, base+.6), (9.6, base+1.),
            (8.8, base+1.), (8.8, base+7.3), (9.7, base+7.3), (9.7, base+7.7)], cream)
    _lathe('S09 circular landmark low grey dome', xy,
           [(9.9, base+7.7), (8.9, base+8.1), (6.5, base+9.3),
            (3.1, base+10.5), (0., base+10.8)], grey)
    for i in range(20):
        angle = math.tau*i/20
        pos = (xy[0]+8.84*math.cos(angle), xy[1]+8.84*math.sin(angle), base+2.7)
        _box('S09 circular drum recessed window', pos, (1.35, .045, .75), glass, angle+math.pi/2)
    top = at_depth((190, 610), 350.)
    stem_xy = top[:2]
    _lathe('S09 slender upper grey pedestal', stem_xy,
           [(1.75, base+10.3), (1.75, base+11.), (1.25, base+11.3),
            (1.25, top[2]-.8)], cream, 20)
    # Three visible pale exterior fins supply the open/asymmetric upper
    # silhouette; no claim about the blurred landmark's functional identity.
    for i, ztop in enumerate((top[2]-.4, top[2]-.9, top[2]-1.8)):
        angle = -.8+i*.9
        p = (stem_xy[0]+1.25*math.cos(angle), stem_xy[1]+1.25*math.sin(angle),
             (base+11.2+ztop)/2)
        _box('S09 pale upper landmark fin', p, (.34, .40, ztop-(base+11.2)), pale, angle)
    _lathe('S09 grey landmark small finial', stem_xy,
           [(.65, top[2]-.8), (.36, top[2]-.2), (.08, top[2])], grey, 16)
    small_top = at_depth((260, 640), 350.)
    small_xy = small_top[:2]
    _lathe('S09 small gold tower pale base', small_xy,
           [(2.0, base), (2.0, small_top[2]-6.0),
            (2.25, small_top[2]-5.7), (2.25, small_top[2]-5.4)], pale, 24)
    for i in range(4):
        angle = i*math.pi/2
        _box('S09 small tower open lantern post',
             (small_xy[0]+1.45*math.cos(angle), small_xy[1]+1.45*math.sin(angle), small_top[2]-4.2),
             (.5, .5, 2.4), pale, angle)
    _lathe('S09 small tower muted gold dome', small_xy,
           [(2.35, small_top[2]-3.), (2.15, small_top[2]-1.8),
            (1.55, small_top[2]-.8), (.45, small_top[2]-.15), (.1, small_top[2])], gold, 24)
    return {'main_drum_base': [xy[0], xy[1], base], 'main_finial': list(top),
            'gold_tower_top': list(small_top), 'base_height_inferred_m': base,
            'landmark_function': 'Blurred circular building/upper ornament; no brand, religion or exact architectural identity asserted'}


def _pavilion(C):
    center = at_depth((845, 715), 195.)
    yaw = math.atan2(RIGHT_XY[1], RIGHT_XY[0])-math.radians(35.)
    axis = (math.cos(yaw), math.sin(yaw))
    across = (-axis[1], axis[0])
    base, half_length, half_width, wall_height, roof_rise = FAR_GROUND_Z, 9., 3.1, 4.4, 3.7

    def point(x, y, z):
        return (center[0]+axis[0]*x+across[0]*y,
                center[1]+axis[1]*x+across[1]*y, base+z)

    cream = C.mat('S09 pavilion aged cream exterior', (.56, .47, .34), .9)
    red = C.mat('S09 pavilion weathered barrel roof', (.24, .045, .028), .92)
    grey = C.mat('S09 pavilion rear flat roof', (.26, .27, .22), .9)
    dark = C.mat('S09 pavilion small exterior openings', (.12, .10, .07), .88)
    _box('S09 pavilion lower full exterior', point(0, 0, wall_height/2),
         (18., 6.2, wall_height), cream, yaw)
    sections = 24
    vertices = [point(x, half_width*math.cos(math.pi*i/sections),
                      wall_height+roof_rise*math.sin(math.pi*i/sections))
                for x in (-half_length, half_length) for i in range(sections+1)]
    faces = [(i, i+1, i+sections+2, i+sections+1) for i in range(sections)]
    roof = _mesh('S09 curved red pavilion roof', vertices, faces, red)
    for face in roof.data.polygons:
        face.use_smooth = True
    for end in (-half_length, half_length):
        edge = [point(end, -half_width, 0), point(end, half_width, 0)]
        edge += [point(end, half_width*math.cos(math.pi*i/sections),
                       wall_height+roof_rise*math.sin(math.pi*i/sections))
                 for i in range(sections+1)]
        indices = tuple(range(len(edge)))
        _mesh('S09 cream arched pavilion end wall', edge,
              [tuple(reversed(indices)) if end < 0 else indices], cream)
    # The observed upper flat grey strip belongs to a solid rear wing,
    # separate from the barrel silhouette, not a floating roof card.
    _box('S09 pavilion higher rear wing', point(-1., 4.2, 4.55), (13.0, 3.2, 9.1), cream, yaw)
    _box('S09 pavilion thin upper grey roof', point(-1., 4.2, 9.25), (13.7, 3.6, .24), grey, yaw)
    for y, z in ((-1.1, 2.15), (.8, 5.6)):
        _box('S09 pavilion cream-end small window', point(half_length+.025, y, z),
             (.055, .85, 1.0), dark, yaw)
    return {'center_world': list(center), 'yaw_degrees': math.degrees(yaw),
            'size_m': [18., 6.2, 8.1], 'ground_z': base,
            'roof_type': 'Observed curved red main roof plus separate higher grey rear edge',
            'unseen_rear_depth': 'Inferred exterior solid; no interior built'}


def _vegetation(C, roots):
    import bpy
    if len(roots) != len(TREE_SCREEN_X):
        raise RuntimeError('Expected29 original licensed plane-tree instances from common.mall')
    copies = {}
    records = []
    for i, (root, x, top_y) in enumerate(zip(roots, TREE_SCREEN_X, TREE_TOPS)):
        distance = 450. if 135 <= x <= 285 else 280.+(i % 4)*31.
        top = at_depth((x, top_y), distance)
        height = top[2]-FAR_GROUND_Z
        if height <= 1.:
            raise RuntimeError('Invalid distant tree height')
        dimensions = root.get('native_dimensions')
        if not dimensions or dimensions[2] <= 0:
            raise RuntimeError('Source tree instance lacks its original unit dimensions')
        root.location = (top[0], top[1], FAR_GROUND_Z)
        root.scale = (height/float(dimensions[2]),)*3
        root.rotation_euler.z = .43*i
        root.hide_render = False
        for obj in root.children_recursive:
            obj.hide_render = False
            if obj.type != 'MESH':
                continue
            for slot in obj.material_slots:
                mat = slot.material
                if not mat or 'leav' not in mat.name.lower():
                    continue
                if mat not in copies:
                    copy = mat.copy()
                    copy.name = 'S09 distant source leaves with bounded olive lift'
                    shader = next((n for n in copy.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                    if shader is None:
                        raise RuntimeError('Source plane leaves have no Principled material')
                    nodes, links = copy.node_tree.nodes, copy.node_tree.links
                    socket = shader.inputs['Base Color']
                    mix = nodes.new('ShaderNodeMixRGB')
                    mix.name = 'Distant olive leaf floor preserving original texture and alpha'
                    mix.blend_type = 'MIX'
                    mix.inputs[0].default_value = .24
                    mix.inputs[2].default_value = (.16, .20, .065, 1)
                    if socket.is_linked:
                        links.new(socket.links[0].from_socket, mix.inputs[1])
                    else:
                        mix.inputs[1].default_value = socket.default_value
                    links.new(mix.outputs['Color'], socket)
                    copy['source_asset_sha256'] = PLANE_TREE_SHA256
                    copy['source_leaf_texture_alpha_preserved'] = True
                    copies[mat] = copy
                slot.link = 'OBJECT'
                slot.material = copies[mat]
        records.append({'object': root.name, 'position': list(root.location),
                        'height_m': height, 'target_crown_top': [x, top_y],
                        'distance_m': distance})
    # The narrow pointed plants are directly observed between the circular
    # landmark and the parking lamps. Native closed crown meshes complement
    # the broadleaf asset; they do not stretch that asset into another type.
    colors = [( .11, .15, .047), (.15, .18, .065), (.13, .17, .053)]
    for i, (x, y) in enumerate(((278, 680), (298, 670), (329, 647), (350, 654),
                                 (373, 660), (395, 669), (420, 681), (675, 679), (708, 670))):
        top = at_depth((x, y), 320.+(i % 3)*18.)
        h = top[2]-FAR_GROUND_Z
        r = h*(.065+.007*(i % 3))
        mat = C.mat('S09 narrow evergreen '+str(i % 3), colors[i % 3], .98)
        _lathe('S09 irregular narrow evergreen crown', top[:2],
               [(r*.12, FAR_GROUND_Z), (r*.65, FAR_GROUND_Z+h*.17),
                (r, FAR_GROUND_Z+h*.32), (r*.8, FAR_GROUND_Z+h*.52),
                (r*.56, FAR_GROUND_Z+h*.72), (r*.24, FAR_GROUND_Z+h*.90),
                (0., top[2])], mat, 11)
    return {'source_asset_sha256': PLANE_TREE_SHA256, 'reused_full_3D_trees': records,
            'native_narrow_evergreens': 9, 'copied_leaf_materials': len(copies),
            'source_geometry_UV_alpha_unchanged': True,
            'leaf_lift': {'mix': .24, 'linear_RGB': [.16, .20, .065]},
            'depth_order': 'Trees in circular-landmark sector are450m deep, behind350m masonry'}


def _walls_and_poles(C):
    masonry = C.mat('S09 distant low boundary grey olive', (.25, .28, .18), .96)
    pale = C.mat('S09 distant weathered concrete pale', (.48, .47, .35), .94)
    rail = C.mat('S09 thin dull steel poles', (.41, .42, .32), .81, .12)
    yaw = math.atan2(RIGHT_XY[1], RIGHT_XY[0])
    for i in range(10):
        left, right = -24+i*115, -24+(i+1)*115-4
        middle = at_depth(((left+right)/2, 751), 150.)
        width = (right-left)*150/FOCAL_PIXELS
        _box('S09 low garden boundary', (middle[0], middle[1], FAR_GROUND_Z+.42),
             (width, .45, .84), masonry, yaw)
        _box('S09 low boundary pale coping', (middle[0], middle[1], FAR_GROUND_Z+.88),
             (width+.08, .54, .12), pale, yaw)
    for x0, x1, topy, distance in ((-70, 123, 666, 365.), (407, 582, 689, 430.),
                                  (938, 1130, 657, 440.)):
        top = at_depth(((x0+x1)/2, topy), distance)
        width = (x1-x0)*distance/FOCAL_PIXELS
        _box('S09 low background exterior', (top[0], top[1], (FAR_GROUND_Z+top[2])/2),
             (width, 8., top[2]-FAR_GROUND_Z), pale, yaw)
    # Paired utility mast and fine transverse rungs at the measured left
    # skyline. No unseen wire network or invented close foreground pole.
    top = at_depth((310, 602), 165.)
    for offset in (-.23, .23):
        xy = (top[0]+RIGHT_XY[0]*offset, top[1]+RIGHT_XY[1]*offset)
        C.rod('S09 paired distant utility upright', (*xy, FAR_GROUND_Z), (*xy, top[2]), .065, rail, 10)
    for i in range(5):
        z = top[2]-.35-i*.75
        a = (top[0]-RIGHT_XY[0]*.65, top[1]-RIGHT_XY[1]*.65, z)
        b = (top[0]+RIGHT_XY[0]*.65, top[1]+RIGHT_XY[1]*.65, z)
        C.rod('S09 paired utility short rung', a, b, .032, rail, 8)
    # Keep the observed large central mast in plausible near-lot space;
    # its ground base is hidden behind the car, not moved into a far image plane.
    near = (-28.3, 42.9, NEAR_GROUND_Z)
    lamp_specs = [(near, 10.2, 2.0)]
    for x, y, depth in ((395, 585, 165.), (1015, 625, 195.), (67, 681, 190.)):
        t = at_depth((x, y), depth)
        lamp_specs.append(((t[0], t[1], FAR_GROUND_Z), t[2]-FAR_GROUND_Z, 1.35))
    for index, (base, height, spread) in enumerate(lamp_specs):
        C.rod('S09 thin multiarm parking mast', base,
              (base[0], base[1], base[2]+height), .045 if index == 0 else .06, rail, 10)
        for angle in (0., 2.15, 4.3):
            end = (base[0]+spread*math.cos(angle), base[1]+spread*math.sin(angle), base[2]+height+.28)
            C.rod('S09 narrow parking light arm', (base[0], base[1], base[2]+height-.4), end, .027, rail, 8)
            _box('S09 small parking luminaire', end, (.55, .14, .09), rail, angle)
    return {'paired_utility_top_world': list(top), 'lamp_count': len(lamp_specs),
            'visible_far_context_only': True}


def _haze():
    import bpy
    material = bpy.data.materials.new('S09 native distant yellow-olive haze')
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()
    scatter = nodes.new('ShaderNodeVolumeScatter')
    scatter.inputs['Color'].default_value = HAZE_COLOR
    scatter.inputs['Density'].default_value = HAZE_DENSITY
    scatter.inputs['Anisotropy'].default_value = .20
    output = nodes.new('ShaderNodeOutputMaterial')
    links.new(scatter.outputs[0], output.inputs['Volume'])
    center = site_point(0., (HAZE_START_M+HAZE_END_M)/2, 335.)
    obj = _box('S09 distant depth haze behind near car', center,
               (1500., HAZE_END_M-HAZE_START_M, 730.), material,
               math.atan2(RIGHT_XY[1], RIGHT_XY[0]))
    obj.visible_shadow = False
    obj.visible_diffuse = False
    obj.visible_glossy = False
    obj.visible_transmission = False
    obj.visible_volume_scatter = True
    obj['construction'] = 'Depth-scattering atmosphere proxy; foreground direct/indirect lighting remains controlled'
    return {'object': obj.name, 'start_distance_m': HAZE_START_M, 'end_distance_m': HAZE_END_M,
            'density_per_m': HAZE_DENSITY, 'linear_color': list(HAZE_COLOR), 'anisotropy': .20,
            'near_car_lighting_and_reflections_excluded': True,
            'inference': 'Finite medium and visibility flags are a controlled atmospheric proxy; native contrast/color require proof'}


def refine_mall_open_lot(camera, frame, shot=9):
    """After native S09 camera/mall lighting; does not edit either producer."""
    shot = int(shot.rsplit('S', 1)[-1]) if isinstance(shot, str) else int(shot)
    if shot != 9:
        return {'schema': VERSION, 'applied': False, 'shot': shot, 'scene_mutated': False}
    if isinstance(frame, bool) or not float(frame).is_integer() or not 188 <= int(frame) <= 200:
        raise ValueError('S09 context frame must be188..200 inclusive')
    import bpy
    from . import common as C
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    if scene.camera != camera or abs(camera.data.lens-38.) > 1e-6:
        raise RuntimeError('S09 context expects the frozen actual38mm camera')
    if max(abs(camera.matrix_world[i][3]-CAMERA_LOCATION[i]) for i in range(3)) > 2e-5:
        raise RuntimeError('S09 camera moved; fixed-world context needs renewed projection QA')
    for column, expected in ((0, CAMERA_RIGHT), (1, CAMERA_UP),
                              (2, tuple(-v for v in CAMERA_FORWARD))):
        if max(abs(camera.matrix_world[i][column]-expected[i]) for i in range(3)) > 2e-5:
            raise RuntimeError('S09 camera rotation differs from the fitted context')
    if abs(camera.data.shift_x) > 1e-7 or abs(camera.data.shift_y) > 1e-7:
        raise RuntimeError('S09 lens shift differs from the fitted context')
    if bpy.data.objects.get('S09 bounded parking terrace and lower distant grade'):
        raise RuntimeError('S09 open-lot context already exists in this scene')
    floor = bpy.data.objects.get('Open lot continuous paving')
    if floor is None or floor.type != 'MESH' or len(floor.data.materials) != 1:
        raise RuntimeError('Original licensed mall paving is missing')
    paving = floor.data.materials[0]
    if paving.name != 'Open lot dusty pale paving' or paving.get('asset_license') != 'CC0-1.0':
        raise RuntimeError('Expected the unchanged licensed concrete-floor paving material')
    paint = bpy.data.materials.get('Faded white parking markings')
    if paint is None:
        raise RuntimeError('Original parking paint material is missing')
    roots = [obj for obj in scene.objects if obj.type == 'EMPTY' and obj.parent is None
             and obj.get('asset_id') == 'plane-tree']
    roots.sort(key=lambda obj: obj.location.x)
    if C._entry('plane-tree')['sha256'] != PLANE_TREE_SHA256:
        raise RuntimeError('Plane-tree asset identity differs from the approved existing source')
    tree_objects = set(roots)
    for root in roots:
        tree_objects.update(root.children_recursive)
    prefixes = ('Open lot ', 'Parking bay rear marker', 'Distant ',
                'Small distant pavilion', 'Pavilion red sloping roof')
    retired = [obj for obj in scene.objects if obj not in tree_objects
               and obj.type == 'MESH' and obj.name.startswith(prefixes)]
    allowed = set(retired) | tree_objects
    protected = {obj: (tuple(v for row in obj.matrix_world for v in row), obj.hide_render,
                       tuple(slot.material.as_pointer() if slot.material else None for slot in obj.material_slots))
                 for obj in scene.objects if obj not in allowed}
    camera_before = (tuple(v for row in camera.matrix_world for v in row), camera.data.lens,
                     camera.data.shift_x, camera.data.shift_y)
    lights_before = {obj: (tuple(v for row in obj.matrix_world for v in row),
                           obj.data.energy, tuple(obj.data.color))
                     for obj in scene.objects if obj.type == 'LIGHT'}
    world_before = (scene.world, len(scene.world.node_tree.nodes), len(scene.world.node_tree.links))
    for obj in retired:
        obj.hide_render = True
    terrain = _terrain(paving)
    paint_record = _paint(C, paint)
    landmarks = _landmarks(C)
    pavilion = _pavilion(C)
    vegetation = _vegetation(C, roots)
    boundary = _walls_and_poles(C)
    haze = _haze()
    bpy.context.view_layer.update()
    for obj, (matrix, visibility, materials) in protected.items():
        if (tuple(v for row in obj.matrix_world for v in row) != matrix or obj.hide_render != visibility or
                tuple(slot.material.as_pointer() if slot.material else None for slot in obj.material_slots) != materials):
            raise RuntimeError('S09 context changed a protected car/camera/prop object')
    for obj, state in lights_before.items():
        if state != (tuple(v for row in obj.matrix_world for v in row), obj.data.energy, tuple(obj.data.color)):
            raise RuntimeError('S09 context changed existing light settings')
    if camera_before != (tuple(v for row in camera.matrix_world for v in row), camera.data.lens,
                         camera.data.shift_x, camera.data.shift_y):
        raise RuntimeError('S09 context changed the actual camera')
    if world_before != (scene.world, len(scene.world.node_tree.nodes), len(scene.world.node_tree.links)):
        raise RuntimeError('S09 context changed the lighting/camera world graph')
    receipt = {'schema': VERSION, 'applied': True, 'shot': shot, 'frame': int(frame),
        'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'status': 'CANDIDATE_PENDING_ACTUAL_NATIVE_F195',
        'retired_wrong_context_objects': [obj.name for obj in retired],
        'preserved_other_object_count': len(protected),
        'camera_car_materials_and_existing_lights_preserved': True,
        'native_geometry_world_fixed': True, 'reference_images_or_ai_textures_used': False,
        'terrain': {'object': terrain.name, 'licensed_paving_material_reused': paving.name,
                    'texture_coordinate_mapping_unchanged': True, 'near_top_z': NEAR_GROUND_Z,
                    'terrace_end_m': TERRACE_END_M, 'slope_end_m': SLOPE_END_M,
                    'far_z': FAR_GROUND_Z, 'vehicle_floor_contact_changed': False},
        'parking_paint': paint_record, 'landmarks': landmarks, 'pavilion': pavilion,
        'vegetation': vegetation, 'boundary_and_lamps': boundary, 'haze': haze,
        'limits': ['Landmark depths, building identity and unseen ground drop are bounded reconstruction inferences.',
                   'Native S09 camera is held fixed; source191-to200 small push/upward drift remains a separate camera task.',
                   'Source patches move about5px horizontally and7--10px vertically around195; this context does not chase those pixels.',
                   'Distant foliage lift and finite atmosphere are candidates, not asset/visual approval.',
                   'S10 remains untouched; flat-paint geometry may be reused only after S09 actual proof.']}
    scene['mall_open_lot_refinement_json'] = json.dumps(receipt, sort_keys=True)
    return receipt
