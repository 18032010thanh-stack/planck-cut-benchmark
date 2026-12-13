"""Visible S15 exterior reconstructed from F279/F282/F285/F289/F290.

Candidate, pending actual GitHub rendering.  The reference shows a low cream
institution at left, a small apartment/institutional block behind the palms,
a low right storefront block, and only the right edge of a striped tower.
It does not show the dominant central office tower in the first environment.

All walls remain world-vertical.  The shared S15 camera's upward pitch, roll
and lens shift reproduce the observed convergence.  Roof silhouettes are
fitted numerically; occluded building bases remain uncertain.  No reference
pixels, camera-facing scenery cards or hidden interiors are used.
"""
import json
import math


FIT_CAMERA = {
    'location': (1.621, -5.158, 1.238),
    'target': (-.180, -.387, 3.086),
    'lens_mm': 18.0,
    'vertical_sensor_mm': 36.0,
    'roll_rad': .1994,
    'shift_y': -.1909,
    'reference_size': (1080, 1920),
}


def _dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def _unit(value):
    size = math.sqrt(_dot(value, value))
    return tuple(v/size for v in value)


def _basis():
    cam = FIT_CAMERA['location']
    forward = _unit(tuple(b-a for a, b in zip(cam, FIT_CAMERA['target'])))
    right = _unit((forward[1], -forward[0], 0))
    up = (right[1]*forward[2], -right[0]*forward[2],
          right[0]*forward[1]-right[1]*forward[0])
    roll = FIT_CAMERA['roll_rad']
    return (forward,
            tuple(r*math.cos(roll)+u*math.sin(roll) for r, u in zip(right, up)),
            tuple(u*math.cos(roll)-r*math.sin(roll) for r, u in zip(right, up)))


def project(point):
    """Pure numeric 1080x1920 projection, independent of Blender execution."""
    forward, right, up = _basis()
    direction = tuple(v-c for v, c in zip(point, FIT_CAMERA['location']))
    depth = _dot(direction, forward)
    focal = 1920*FIT_CAMERA['lens_mm']/FIT_CAMERA['vertical_sensor_mm']
    return (540+focal*_dot(direction, right)/depth,
            960+1920*FIT_CAMERA['shift_y']-focal*_dot(direction, up)/depth)


def _at_height(pixel_x, pixel_y, height):
    forward, right, up = _basis()
    focal = 1920*FIT_CAMERA['lens_mm']/FIT_CAMERA['vertical_sensor_mm']
    cy = 960+1920*FIT_CAMERA['shift_y']
    ray = tuple(f+r*(pixel_x-540)/focal+u*(cy-pixel_y)/focal
                for f, r, u in zip(forward, right, up))
    distance = (height-FIT_CAMERA['location'][2])/ray[2]
    if distance <= 0:
        raise ValueError('Campus landmark is behind the fitted camera')
    return tuple(c+distance*r for c, r in zip(FIT_CAMERA['location'], ray))


def _prism(name, footprint, bottom, top, material):
    import bpy
    points = [tuple(p[:2]) for p in footprint]
    area = sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(points, points[1:]+points[:1]))
    if area < 0:
        points.reverse()
    count = len(points)
    vertices = [(x, y, z) for z in (bottom, top) for x, y in points]
    faces = [tuple(reversed(range(count))), tuple(range(count, 2*count))]
    faces += [(i, (i+1) % count, (i+1) % count+count, i+count)
              for i in range(count)]
    mesh = bpy.data.meshes.new(name+' mesh')
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _front_geometry(left_pixel, right_pixel, height, base, depth):
    left = _at_height(*left_pixel, base+height)
    right = _at_height(*right_pixel, base+height)
    tangent = _unit((right[0]-left[0], right[1]-left[1], 0))
    inward = (-tangent[1], tangent[0], 0)
    middle = tuple((a+b)/2 for a, b in zip(left, right))
    away = tuple(v-c for v, c in zip(middle, FIT_CAMERA['location']))
    if _dot(inward, away) < 0:
        inward = tuple(-v for v in inward)
    footprint = [left[:2], right[:2],
                 tuple(right[i]+inward[i]*depth for i in range(2)),
                 tuple(left[i]+inward[i]*depth for i in range(2))]
    return {'left': left, 'right': right, 'tangent': tangent,
            'inward': inward, 'footprint': footprint,
            'width': math.dist(left[:2], right[:2]),
            'height': height, 'base': base, 'depth': depth}


def _on_front(C, name, front, along, z, width, height, material,
              thickness=.045, offset=.035, bevel=0):
    left, tangent, inward = front['left'], front['tangent'], front['inward']
    location = (left[0]+tangent[0]*along-inward[0]*offset,
                left[1]+tangent[1]*along-inward[1]*offset, z)
    return C.box(name, location, (width, thickness, height), material, bevel,
                 rotation=math.atan2(tangent[1], tangent[0]))


def _front_from_edge(left, right, inward):
    tangent = _unit((right[0]-left[0], right[1]-left[1], 0))
    return {'left': left, 'right': right, 'tangent': tangent, 'inward': inward,
            'width': math.dist(left[:2], right[:2])}


def _window(C, name, front, along, z, width, height, glass, frame,
            divisions=3, rows=2):
    _on_front(C, name+' recessed pale reveal', front, along, z,
              width+.12, height+.12, frame, .04, .025)
    _on_front(C, name+' dark glazing', front, along, z,
              width, height, glass, .045, .055)
    for i in range(1, divisions):
        _on_front(C, name+' vertical mullion', front,
                  along-width/2+width*i/divisions, z, .035, height,
                  frame, .045, .083)
    for i in range(1, rows):
        _on_front(C, name+' horizontal mullion', front, along,
                  z-height/2+height*i/rows, width, .035,
                  frame, .045, .083)


def _rounded_footprint(front, radius):
    width, depth = front['width'], front['depth']
    radius = min(radius, width/3, depth/3)
    left, tangent, inward = front['left'], front['tangent'], front['inward']
    result = []
    for x, y, start in [(radius, radius, math.pi),
                        (width-radius, radius, 1.5*math.pi),
                        (width-radius, depth-radius, 0),
                        (radius, depth-radius, math.pi/2)]:
        for i in range(9):
            angle = start+math.pi*.5*i/8
            u, v = x+radius*math.cos(angle), y+radius*math.sin(angle)
            result.append((left[0]+tangent[0]*u+inward[0]*v,
                           left[1]+tangent[1]*u+inward[1]*v))
    return result


def _dish(C, location, normal, radius, material):
    import bpy
    from mathutils import Vector
    normal = Vector(normal).normalized()
    a = normal.cross(Vector((0, 0, 1))).normalized()
    b = normal.cross(a).normalized()
    center = Vector(location)
    vertices = [tuple(center)]
    count, rings = 32, 5
    for ring in range(1, rings+1):
        r = radius*ring/rings
        for i in range(count):
            angle = math.tau*i/count
            vertices.append(tuple(center+a*r*math.cos(angle)+b*r*math.sin(angle)
                                  +normal*(.22*r*r/radius)))
    faces = [(0, 1+i, 1+(i+1) % count) for i in range(count)]
    for ring in range(rings-1):
        for i in range(count):
            j = (i+1) % count
            start = 1+ring*count
            faces.append((start+i, start+count+i, start+count+j, start+j))
    mesh = bpy.data.meshes.new('Campus rooftop satellite dish mesh')
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new('Observed small rooftop satellite dish', mesh)
    bpy.context.scene.collection.objects.link(obj)
    for face in mesh.polygons:
        face.use_smooth = True
    C.rod('Dish support', (location[0], location[1], location[2]-.7),
          location, .045, material)
    C.rod('Dish feed arm', tuple(center+a*radius*.8),
          tuple(center+normal*radius*.65), .015, material)


def _palm(C, pixel, height, yaw, skirt_stretch=1):
    from mathutils import Vector
    top = _at_height(*pixel, height)
    root = C.palm((top[0], top[1], .14), height-.14, yaw, 'PWA')
    if skirt_stretch != 1:
        for obj in root.children:
            if 'Skirt' not in obj.name or obj.type != 'MESH':
                continue
            # This is a derivative of only the existing dead-frond skirt.
            # Keep the living crown/trunk and original mesh datablock intact.
            obj.data = obj.data.copy()
            matrix = obj.matrix_basis.copy()
            inverse = matrix.inverted()
            high = max((matrix @ v.co).z for v in obj.data.vertices)
            for vertex in obj.data.vertices:
                point = matrix @ vertex.co
                point.z = high+.6+(point.z-high)*skirt_stretch
                vertex.co = inverse @ Vector(point)
            obj.data.update()
            obj['derivation'] = 'Existing CC0 Washington dead-frond skirt extended to observed long hanging profile; crown and trunk unchanged'
            obj['skirt_vertical_stretch'] = skirt_stretch
    return root


def build_campus():
    from . import common as C
    import bpy
    before = set(bpy.data.objects)
    cream = C.mat('S15 warm cream institutional plaster', (.64, .57, .43), .82)
    pale = C.mat('S15 pale window surrounds', (.69, .67, .55), .74)
    band = C.mat('S15 broad slightly cooler stucco band', (.51, .49, .41), .86)
    glass = C.mat('S15 dark recessed ribbon glazing', (.063, .071, .066), .29, .16)
    tower_glass = C.mat('S15 tower charcoal horizontal glazing', (.08, .085, .079), .34, .20)
    rail = C.mat('S15 roof rail dull galvanized metal', (.24, .31, .31), .5, .4)
    wood = C.mat('S15 sunlit utility pole wood', (.39, .23, .10), .86)
    wire = C.mat('S15 narrow overhead wires', (.055, .048, .036), .74, .2)
    grass = C.mat('S15 raised lawn warm green', (.18, .21, .068), .97)
    pavement = C.photo_material('concrete_floor_02', 'S15 smooth warm street', 2.2, True)
    # Keep the licensed ground's real detail, but compress the dark mottling
    # which overwhelmed the smooth warm street in the initial campus render.
    ramp = next((n for n in pavement.node_tree.nodes if n.type == 'VALTORGB'), None)
    if ramp:
        ramp.color_ramp.elements[0].color = (.23, .21, .17, 1)
        ramp.color_ramp.elements[1].color = (.33, .30, .25, 1)
    for node in pavement.node_tree.nodes:
        if node.type == 'BUMP':
            node.inputs['Strength'].default_value = .14
            node.inputs['Distance'].default_value = .001
    C.box('S15 continuous street at vehicle tire contact', (0, 35, -.10),
          (180, 180, .20), pavement)

    # Near-left two-storey institution. Two physical façades meet at the
    # observed roof/base corner; the camera, not tilted walls, causes keystone.
    a = _at_height(27, 939, .14)
    b = _at_height(-100, 570, 6.64)
    d = _at_height(440, 630, 6.64)
    c = tuple(b[i]+d[i]-a[i] for i in range(2))
    footprint = [a[:2], d[:2], c, b[:2]]
    _prism('S15 low cream institution', footprint, .14, 6.64, cream)
    for left, right in [(b, a), (a, d)]:
        tangent = _unit((right[0]-left[0], right[1]-left[1], 0))
        inward = (-tangent[1], tangent[0], 0)
        front = _front_from_edge(left, right, inward)
        width = front['width']
        _on_front(C, 'S15 institution broad horizontal stucco band', front,
                  width/2, 3.75, width, 1.00, band, .03, .02)
        for z in [1.62, 5.14]:
            _window(C, 'S15 institution horizontal window ribbon', front,
                    width/2, z, max(1, width-1.20), .64, glass, pale,
                    divisions=max(3, int(width/.73)), rows=1)
        # Sparse real rail geometry along visible roof edges.
        if width > 4:
            for z in [6.89, 7.22]:
                p = (left[0], left[1], z)
                q = (right[0], right[1], z)
                C.rod('S15 restrained rooftop rail', p, q, .018, rail)
            for i in range(6):
                t = i/5
                x, y = left[0]*(1-t)+right[0]*t, left[1]*(1-t)+right[1]*t
                C.rod('S15 rooftop rail post', (x, y, 6.64), (x, y, 7.24), .018, rail)

    # Cropped rounded cream building at the extreme upper-left, behind the
    # near institution. Only its silhouette and visible windows are built.
    far_left = _front_geometry((-138, 421), (24, 456), 19.0, 0, 8.5)
    _prism('S15 far-left rounded cream corner', _rounded_footprint(far_left, 1.45),
           0, 19.0, pale)
    for z in [4.0, 7.1, 10.2, 13.3, 16.4]:
        for t in [.22, .50, .78]:
            _window(C, 'S15 distant corner small window', far_left,
                    far_left['width']*t, z, .62, 1.15, glass, pale, 1, 1)

    center = _front_geometry((430, 708), (751, 699), 10.10, .18, 10)
    _prism('S15 modest cream block behind palms', center['footprint'], .18, 10.28, cream)
    for z in [1.45, 4.02, 6.47, 8.86]:
        for t, width in [(.12, 1.35), (.37, 1.30), (.58, .48), (.82, 1.55)]:
            _window(C, 'S15 center block gridded window', center,
                    center['width']*t, z, width, 1.18, glass, pale,
                    divisions=3 if width > 1 else 1, rows=2)
    _on_front(C, 'S15 central doorway', center, center['width']*.66,
              1.35, 1.25, 2.30, glass, .07, .06)
    roof_a = tuple(center['left'][i]+center['tangent'][i]*center['width']*.34
                   +center['inward'][i]*1.45 for i in range(2))
    roof_b = tuple(center['left'][i]+center['tangent'][i]*center['width']*.82
                   +center['inward'][i]*1.00 for i in range(2))
    _dish(C, (*roof_a, 10.72), (-.35, -.75, .56), .90, pale)
    _dish(C, (*roof_b, 10.91), (-.88, -.18, .42), .83, pale)
    C.rod('S15 small roof antenna', (*roof_a, 10.28),
          (roof_a[0], roof_a[1], 12.25), .012, rail)

    # Low right block. Its roof/windows are observed; the ground contact at
    # the far right is uncertain under this camera and remains a QA item.
    low = _front_geometry((800, 799), (1180, 818), 8.70, .18, 9.5)
    _prism('S15 low right storefront block', low['footprint'], .18, 8.88, pale)
    for z in [4.15, 5.91, 7.65]:
        for t in [.10, .29, .48, .67, .86]:
            _window(C, 'S15 right block horizontal casement', low,
                    low['width']*t, z, 1.70, .73, glass, pale, 4, 3)
    _on_front(C, 'S15 recessed shopfront glazing', low, low['width']/2,
              1.55, low['width']-.4, 2.55, glass, .07, .045)
    for t in [0, .23, .46, .69, .92, 1]:
        _on_front(C, 'S15 shopfront pale column', low, low['width']*t,
                  1.52, .19, 2.82, pale, .18, .09)
    _on_front(C, 'S15 subdued shop awning trim', low, low['width']/2,
              2.85, low['width'], .16,
              C.mat('S15 muted burgundy trim', (.18, .038, .025), .82), .15, .10)

    # Tall right building, deliberately outside the central field. Full
    # depth and rounded corners are retained; foreground slabs occlude its
    # lower levels, leaving the observed horizontal bands at the right edge.
    tower = _front_geometry((912, 486), (1230, 550), 43.0, 0, 18)
    rounded = _rounded_footprint(tower, 2.2)
    _prism('S15 distant right tower dark window body', rounded, 0, 43, tower_glass)
    slab_front = dict(tower)
    slab_front['left'] = tuple(tower['left'][i]-.07*tower['tangent'][i]
                               -.07*tower['inward'][i] for i in range(3))
    slab_front['width'] += .14
    slab_front['depth'] += .14
    slab_footprint = _rounded_footprint(slab_front, 2.27)
    for floor in range(15):
        z = floor*3.0
        _prism('S15 right tower continuous cream slab', slab_footprint,
               z, min(43, z+.95), cream)
    _prism('S15 right tower pale roof rim', slab_footprint, 42.2, 43.05, cream)

    # The left curb is on the actual road/planting boundary and stays clear
    # of the origin-anchored car. No parking lines cross this shot.
    curb_a = _at_height(0, 1158, .16)
    curb_b = _at_height(350, 960, .16)
    tangent = _unit((curb_b[0]-curb_a[0], curb_b[1]-curb_a[1], 0))
    toward_building = (-tangent[1], tangent[0], 0)
    curb_mid = tuple((a+b)/2 for a, b in zip(curb_a, curb_b))
    yaw = math.atan2(tangent[1], tangent[0])
    length = math.dist(curb_a[:2], curb_b[:2])
    C.box('S15 left street curb', (curb_mid[0], curb_mid[1], .09),
          (length, .18, .18), pale, .025, yaw)
    sidewalk = C.mat('S15 muted rose sidewalk', (.38, .25, .20), .86)
    C.box('S15 left sidewalk', (curb_mid[0]+toward_building[0]*.84,
                              curb_mid[1]+toward_building[1]*.84, .095),
          (length, 1.5, .19), sidewalk, .018, yaw)
    C.box('S15 narrow raised lawn', (curb_mid[0]+toward_building[0]*2.15,
                                   curb_mid[1]+toward_building[1]*2.15, .13),
          (length-1.0, 1.25, .26), grass, .025, yaw)

    palm_records = []
    for pixel, height, yaw, skirt in [((430, 550), 7.6, .42, 1.95),
                                      ((520, 573), 8.9, 2.10, 1.25),
                                      ((748, 703), 11.7, 1.15, 1),
                                      ((1045, 592), 13.0, 2.50, 1)]:
        root = _palm(C, pixel, height, yaw, skirt)
        palm_records.append({'root': root.name, 'location': list(root.location),
                             'height_m': height, 'top_target_px': list(pixel),
                             'skirt_stretch': skirt})
    # Reuse licensed live fronds for the small palmetto planting under the
    # main tree; root is lowered so the existing crown emerges from the soil.
    for pixel, h, yaw in [((255, 852), 1.55, .5), ((291, 871), 1.42, 1.5),
                          ((480, 824), 2.10, 2.7), ((500, 853), 1.62, 3.4)]:
        top = _at_height(*pixel, h+.26)
        C.palm((top[0], top[1], -.90), h+1.16, yaw, 'PDT')

    # Thin wood pole and genuinely three-dimensional wires, observed above
    # the car. Their bases are hidden by the car/planting in the source.
    pole_top = _at_height(550, 568, 12.0)
    C.rod('S15 observed wooden utility pole', (pole_top[0], pole_top[1], .12),
          pole_top, .087, wood, 12)
    for height in [11.60, 11.96]:
        C.rod('S15 short utility crossarm', (pole_top[0]-.7, pole_top[1], height),
              (pole_top[0]+.7, pole_top[1], height), .035, wood, 8)
    for i in range(4):
        start = (pole_top[0]+(i-1.5)*.23, pole_top[1], 12.05)
        end = _at_height(526+i*55, -80, 19+i*.07)
        middle = tuple((a+b)/2 for a, b in zip(start, end))
        C.path_curve('S15 overhead receding cable',
                     [start, (middle[0], middle[1], middle[2]-.18), end], .008, wire)
        right_end = _at_height(1220, 720+i*8, 10.7+i*.07)
        middle = tuple((a+b)/2 for a, b in zip(start, right_end))
        C.path_curve('S15 wires spanning to right',
                     [start, (middle[0], middle[1], middle[2]-.25), right_end], .008, wire)

    # Future actor locator: an inferred landing point. The actual source
    # has a suspended bent-leg pose, so this is not a claimed foot contact.
    actor = _at_height(800, 1390, 0)
    landmarks = {
        'left_institution_corner_base': a,
        'left_institution_corner_roof': (a[0], a[1], 6.64),
        'center_roof_left': center['left'], 'center_roof_right': center['right'],
        'right_low_roof_left': low['left'], 'right_low_roof_right': low['right'],
        'right_tower_roof_left': tower['left'], 'right_tower_roof_right': tower['right'],
        'curb_near_left': curb_a, 'curb_behind_car': curb_b,
        'utility_pole_tip': pole_top, 'graduation_landing_candidate': actor,
    }
    record = {
        'status': 'CANDIDATE_PENDING_GITHUB_F285',
        'reference_frames': [279, 282, 285, 289, 290], 'fit_camera': FIT_CAMERA,
        'landmarks': {key: {'world': list(point), 'projected_px': list(project(point))}
                      for key, point in landmarks.items()},
        'palms': palm_records,
        'reused_assets': ['nature-palm-kit', 'polyhaven-concrete_floor_02-Diffuse',
                          'polyhaven-concrete_floor_02-Rough',
                          'polyhaven-concrete_floor_02-Displacement'],
        'geometry_method': 'Native full-depth exterior slabs, vertical walls, recessed physical window layers and licensed palms',
        'uncertain_items': ['far-right building ground contact/road grade',
                            'partly occluded building depth',
                            'fine rooftop fixtures',
                            'actor landing/contact under airborne bent-leg pose'],
        'not_built': 'Unseen building interiors',
    }
    for obj in set(bpy.data.objects)-before:
        obj['production_location'] = 'V01_S15_CAMPUS'
        obj['location_status'] = 'CANDIDATE_PENDING_GITHUB_F285'
    bpy.context.scene['campus_diagnostics_json'] = json.dumps(record, sort_keys=True)
    return {'ground_z': 0, 'graduation_stand': actor,
            'campus_diagnostics': record}


CAMPUS_APPEARANCE_REVISION = 'V01_S15_CAMPUS_APPEARANCE_R12F'


def campus_appearance_profile(frame):
    """Bounded S15 appearance candidate; numeric data is not a visual pass.

    R10 keeps the physical key but leaves an unrelated day-world camera sky
    visible. Its shaded cream facades and road also receive a cool, weak
    non-solar environment. This profile corrects those two independent
    causes without changing the fixed key, geometry, paint or exposure.
    """
    if (isinstance(frame, bool) or not math.isfinite(float(frame)) or
            int(frame) != float(frame) or not 279 <= int(frame) <= 290):
        raise ValueError('Campus appearance is restricted to reference frames279--290')
    from .day_light_refinement import CAMPUS_SOURCE_DIRECTION
    return {
        'revision': CAMPUS_APPEARANCE_REVISION,
        'frame': int(frame),
        'source_direction': list(_unit(CAMPUS_SOURCE_DIRECTION)),
        'ambient_gain': 1.9,
        'ambient_tint': [1.30, 1.0, .64],
        'camera_background_strength': 1.0,
        'clear_sky_palette': [
            [0.0, [.50, .48, .33]],
            [.15, [.24, .33, .30]],
            [.35, [.075, .145, .170]],
            [.65, [.052, .105, .130]],
            [1.0, [.038, .077, .095]],
        ],
        'cloud_color': [.72, .68, .49],
        'cloud_rotation_z': -.55,
        'cloud_vertical_scale': 1.20,
        'solar_halo_power': 95.0,
        'solar_halo_color': [1.6, 1.15, .40],
        'solar_core_power': 1800.0,
        'solar_core_color': [4.8, 3.4, 1.3],
        'status': 'CANDIDATE_PENDING_NATIVE_279_285_290_AND_CONTINUOUS_279_290',
    }


def refine_campus_appearance(frame):
    """Apply after refine_day_light for S15; retain one physical world sun.

    The camera branch uses world direction, licensed HDR cloud structure,
    and a soft halo centred on the same fixed physical SUN. No camera-facing
    plate, reference texture, extra light, surface recolor or exposure is used.
    The warm bounded ambient acts only on the solar-free physical branch.
    """
    import bpy
    import hashlib
    from pathlib import Path
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view

    profile = campus_appearance_profile(frame)
    scene = bpy.context.scene
    world = scene.world
    if not world or not world.use_nodes or world.name != 'Car reference world':
        raise RuntimeError('S15 appearance requires the existing native day world')
    nodes, links = world.node_tree.nodes, world.node_tree.links
    physical = nodes.get('Day physical lighting without duplicated solar regions')
    ambient = nodes.get('Day physical bounded ambient sky')
    split = nodes.get('Day physical sky versus unchanged camera sky')
    if not physical or not ambient or not split or not scene.camera:
        raise RuntimeError('S15 appearance must run after the one-key daylight helper')
    if nodes.get('S15 bounded warm non-solar environment'):
        raise RuntimeError('S15 appearance was already applied')
    if (len(physical.inputs['Color'].links) != 1 or
            physical.inputs['Color'].links[0].from_node != ambient):
        raise RuntimeError('S15 physical branch differs from the reviewed campus baseline')
    camera_links = list(split.inputs[2].links)
    if len(camera_links) != 1 or camera_links[0].from_node.type != 'BACKGROUND':
        raise RuntimeError('S15 original camera-background branch is missing')
    camera_bg = camera_links[0].from_node
    environments = [n for n in nodes if n.type == 'TEX_ENVIRONMENT' and n.image]
    if len(environments) != 1:
        raise RuntimeError('S15 expected the one existing licensed cloud source')
    from . import common as C
    cloud_path=C.ASSETS/'sky/cloud_layers_2k.hdr'
    if hashlib.sha256(cloud_path.read_bytes()).hexdigest()!='66f8fbaf7452c332d05ce607e2c785a2f99578e2b3a095a11cfe9fde7e82c275':
        raise RuntimeError('S15 broken-cloud source hash changed')
    source_image=bpy.data.images.load(str(cloud_path),check_existing=True)
    suns = [o for o in scene.objects if o.type == 'LIGHT' and o.data.type == 'SUN']
    if len(suns) != 1:
        raise RuntimeError('S15 appearance retains exactly one native SUN')
    sun, camera = suns[0], scene.camera
    bpy.context.view_layer.update()
    source = -(sun.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
    if (source-Vector(profile['source_direction'])).length > 1e-6:
        raise RuntimeError('S15 camera halo and physical key must share a world direction')
    camera_before = (tuple(v for row in camera.matrix_world for v in row),
                     camera.data.lens, camera.data.shift_x, camera.data.shift_y)
    sun_before = (tuple(v for row in sun.matrix_world for v in row),
                  sun.data.energy, tuple(sun.data.color), sun.data.angle)
    view_before = (scene.view_settings.exposure, scene.view_settings.view_transform,
                   scene.view_settings.look, scene.view_settings.gamma)
    objects_before = set(scene.objects)

    balance = nodes.new('ShaderNodeMixRGB')
    balance.name = 'S15 bounded warm non-solar environment'
    balance.blend_type = 'MULTIPLY'
    balance.inputs[0].default_value = 1.
    balance.inputs[2].default_value = (
        *(profile['ambient_gain']*v for v in profile['ambient_tint']), 1.)
    links.new(ambient.outputs['Color'], balance.inputs[1])
    links.new(balance.outputs['Color'], physical.inputs['Color'])

    coords = nodes.new('ShaderNodeTexCoord')
    coords.name = 'S15 fixed-world sky coordinates'
    direction = nodes.new('ShaderNodeVectorMath')
    direction.name = 'S15 unit environment direction'
    direction.operation = 'NORMALIZE'
    links.new(coords.outputs['Generated'], direction.inputs[0])
    altitude = nodes.new('ShaderNodeSeparateXYZ')
    links.new(direction.outputs['Vector'], altitude.inputs[0])
    clear = nodes.new('ShaderNodeValToRGB')
    clear.name = 'S15 observed teal clear atmosphere'
    ramp = clear.color_ramp
    ramp.interpolation = 'LINEAR'
    for element in list(ramp.elements)[1:]:
        ramp.elements.remove(element)
    values = profile['clear_sky_palette']
    ramp.elements[0].position = values[0][0]
    ramp.elements[0].color = (*values[0][1], 1.)
    for position, color in values[1:]:
        ramp.elements.new(position).color = (*color, 1.)
    links.new(altitude.outputs['Z'], clear.inputs[0])

    mapping = nodes.new('ShaderNodeMapping')
    mapping.name = 'S15 licensed cloud direction without camera anchoring'
    mapping.inputs['Rotation'].default_value.z = profile['cloud_rotation_z']
    mapping.inputs['Scale'].default_value = (1., 1., profile['cloud_vertical_scale'])
    links.new(direction.outputs['Vector'], mapping.inputs['Vector'])
    cloud_env = nodes.new('ShaderNodeTexEnvironment')
    cloud_env.name = 'S15 existing licensed cloud image'
    cloud_env.image = source_image
    links.new(mapping.outputs['Vector'], cloud_env.inputs['Vector'])
    hsv = nodes.new('ShaderNodeSeparateColor')
    hsv.mode = 'HSV'
    # HSV uses original unclipped colour: per-channel caps create false
    # low-saturation cloud area around bright sky. This branch is camera-only.
    links.new(cloud_env.outputs['Color'], hsv.inputs[0])
    mask = nodes.new('ShaderNodeMapRange')
    mask.name = 'S15 licensed low-saturation cloud coverage'
    mask.clamp = True
    mask.interpolation_type = 'SMOOTHSTEP'
    mask.inputs['From Min'].default_value = .22
    mask.inputs['From Max'].default_value = .57
    mask.inputs['To Min'].default_value = .76
    mask.inputs['To Max'].default_value = 0.
    links.new(hsv.outputs[1], mask.inputs['Value'])
    cloud_mix = nodes.new('ShaderNodeMixRGB')
    cloud_mix.name = 'S15 sunlit cream clouds over clear atmosphere'
    cloud_mix.inputs[2].default_value = (*profile['cloud_color'], 1.)
    horizon=nodes.new('ShaderNodeMapRange');horizon.clamp=True
    horizon.inputs['From Min'].default_value=.10
    horizon.inputs['From Max'].default_value=.20
    links.new(altitude.outputs['Z'],horizon.inputs['Value'])
    sky_mask=nodes.new('ShaderNodeMath');sky_mask.operation='MULTIPLY'
    links.new(mask.outputs['Result'],sky_mask.inputs[0])
    links.new(horizon.outputs['Result'],sky_mask.inputs[1])
    links.new(sky_mask.outputs[0], cloud_mix.inputs[0])
    links.new(clear.outputs['Color'], cloud_mix.inputs[1])

    dot = nodes.new('ShaderNodeVectorMath')
    dot.operation = 'DOT_PRODUCT'
    dot.inputs[1].default_value = source
    links.new(direction.outputs['Vector'], dot.inputs[0])
    positive = nodes.new('ShaderNodeMath')
    positive.operation = 'MAXIMUM'
    positive.inputs[1].default_value = 0.
    links.new(dot.outputs['Value'], positive.inputs[0])
    color_source = cloud_mix.outputs['Color']
    for label, exponent, color in [
            ('halo', profile['solar_halo_power'], profile['solar_halo_color']),
            ('soft core', profile['solar_core_power'], profile['solar_core_color'])]:
        power = nodes.new('ShaderNodeMath')
        power.name = 'S15 world sun '+label+' falloff'
        power.operation = 'POWER'
        power.inputs[1].default_value = exponent
        links.new(positive.outputs[0], power.inputs[0])
        glow = nodes.new('ShaderNodeMixRGB')
        glow.name = 'S15 same-key visible '+label
        glow.blend_type = 'ADD'
        glow.inputs[2].default_value = (*color, 1.)
        links.new(power.outputs[0], glow.inputs[0])
        links.new(color_source, glow.inputs[1])
        color_source = glow.outputs['Color']
    links.new(color_source, camera_bg.inputs['Color'])
    camera_bg.inputs['Strength'].default_value = profile['camera_background_strength']

    if (set(scene.objects) != objects_before or
            camera_before != (tuple(v for row in camera.matrix_world for v in row),
                              camera.data.lens, camera.data.shift_x, camera.data.shift_y) or
            sun_before != (tuple(v for row in sun.matrix_world for v in row),
                           sun.data.energy, tuple(sun.data.color), sun.data.angle) or
            view_before != (scene.view_settings.exposure, scene.view_settings.view_transform,
                            scene.view_settings.look, scene.view_settings.gamma)):
        raise RuntimeError('S15 appearance modified a protected camera/light/exposure/object')
    projected = world_to_camera_view(scene, camera, camera.location+source*10000.)
    receipt = {
        'schema': CAMPUS_APPEARANCE_REVISION,
        'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'applied': True,
        'profile': profile,
        'projected_sun_centre_px_1080': [projected.x*1080., (1-projected.y)*1920.],
        'same_key_direction_for_physical_and_camera_sun': True,
        'key_energy_color_direction_softness_preserved': True,
        'camera_car_geometry_materials_and_exposure_preserved': True,
        'physical_environment_solar_cap_retained': True,
        'reference_pixels_or_ai_used': False,
        'new_image_resources': 1,
        'cloud_source_sha256': '66f8fbaf7452c332d05ce607e2c785a2f99578e2b3a095a11cfe9fde7e82c275',
        'cloud_source_license': 'CC0-1.0',
        'cloud_source_land_suppressed_below_world_z': .10,
        'cloud_source_image': source_image.name,
        'reference_frames_inspected': list(range(279, 291)),
        'source_scope': 'Supplied video F279--290 plus actual R10 board09; source camera/key settings remain inferred.',
        'required_native_stills': [279, 285, 290],
        'required_native_motion': [279, 290],
        'visual_pass': False,
        'motion_pass': False,
        'remaining_risks': [
            'Warmth and brightness are a bounded render candidate, not a recovered author light rig.',
            'Licensed cloud morphology approximates source cloud coverage; native frame comparison is required.',
            'Existing static windshield/perspective mismatch is not resolved by this appearance change.',
            'Do not approve S15 from the bright F285 still alone; inspect the first-frame fade and full interval.',
        ],
    }
    scene['campus_appearance_diagnostics_json'] = json.dumps(receipt, sort_keys=True)
    return receipt
