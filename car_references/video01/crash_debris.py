"""Actual E46 debris in Video 1's off-screen-crash ending, F564-F622.

No intact vehicle or rigid-body simulation is rendered here. Licensed original
hood/nose, headlamp/grille, door/mirror and wheel geometry is extracted from the
verified E46 build. A small license plate is authored because the source GLB
does not contain one. Its lettering is legible in native F504/F508; its later
bounce and flip are established by F590-F606. No reference image is used as a
texture.

Observed timing: door overhead F571/F572; plate overhead F570; two wheels
visible simultaneously F582; the airborne wheel then passes behind the seller,
while the separate foreground wheel rolls away through F622. The hood enters
at F587, moves right/down through F596, and shows its kidney face at F598.
Paths are deterministic, fixed-scale rigid poses. Hidden landing, between-key
motion and elevated door/hedge support remain inferred pending native motion QA.
"""
from pathlib import Path
import hashlib
import json
import math
import struct

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

from .vehicle import build_vehicle, ASSET_SHA256, SOURCE_URL, AUTHOR
from .location_city import CURB_X, SIDEWALK_Z


REFERENCE_FRAMES = (534, 553, 560, 564, 571, 572, 574, 576, 578, 580,
                    582, 584, 586, 587, 588, 590, 592, 594, 596, 598,
                    602, 606, 618, 622)

# Keep the established animation pivot after removing an unrelated, isolated
# three-vertex roof chip from the door selection.  This is a rig pivot, not
# the new door bounding-box centre; changing it would move every keyed pose.
DOOR_ANIMATION_PIVOT = (.735553652, -.101176113, .776070788)

# Preserve the original rig origin when excluding unrelated headlamp parts.
# This is the exact pre-correction source-assembly bbox centre, not the centre
# of the narrower hood/kidney selection.  Existing early keys keep their basis.
FRONT_ASSEMBLY_ANIMATION_PIVOT = (
    -.00003606081008911133, -1.5167762339115143, .7347226440906525)

# (frame, local position, XYZ degrees). +X screen right, +Y farther away.
POSES = {
    # F574–586: observed tumbling tyre arcs fitted with native R07 cameras.
    # F588+: its path continues behind the seller; this landing is inferred,
    # not the distinct wheel rolling along the left curb. Source radius fixed.
    'wheel_airborne': [
        (574, (-1.010108134, -3.559780388, 2.957485666),
              (0.000000000, 65.448396054, -70.353449584)),
        (576, (-0.829330653, -3.519956621, 2.649625959),
              (90.000000000, 59.194476288, -60.683535296)),
        (578, (-0.730766269, -3.387621350, 2.271354048),
              (180.000000000, 18.674015307, -42.828139841)),
        (580, (-0.627350720, -3.134083819, 1.982961212),
              (300.000000000, -2.825924837, -36.581966826)),
        (582, (-0.580364460, -2.608583420, 1.747349890),
              (420.000000000, -11.999086749, -72.908089127)),
        (584, (-0.458177861, -1.904188829, 1.543450837),
              (510.000000000, -30.828776803, -36.672176743)),
        (586, (-0.413380341, -1.261533061, 1.296472891),
              (600.000000000, -81.045508991, -75.600167193)),
        (588, (-0.360000000, -0.600000000, 0.960000000),
              (690.000000000, -106.000000000, -73.000000000)),
        (590, (-0.260000000, 0.050000000, 0.590000000),
              (770.000000000, -95.000000000, -70.000000000)),
        (592, (-0.120000000, 0.650000000, 0.250000000),
              (840.000000000, -90.000000000, -64.000000000)),
        (594, (0.020000000, 1.050000000, 0.133370221),
              (900.000000000, -90.000000000, -60.000000000)),
        (598, (0.100000000, 1.350000000, 0.133370221),
              (916.000000000, -90.000000000, -58.000000000)),
        (602, (0.100000000, 1.350000000, 0.133370221),
              (920.000000000, -90.000000000, -58.000000000)),
        (622, (0.100000000, 1.350000000, 0.133370221),
              (920.000000000, -90.000000000, -58.000000000)),
    ],
    # The same near-left tyre remains visible beyond F590, through F622.
    # XYZ are real curb/road-supported positions. Unwrapped X angles follow
    # cumulative XY travel / native 0.320331991m radius, without simulation.
    'wheel_foreground': [
        (578, (-0.712910782, -4.696555270, 0.320331991),
              (-0.000000000, 0.000000000, -0.000000106)),
        (580, (-0.773526542, -4.183481039, 0.320331991),
              (-92.408606255, 0.000000000, 0.000000507)),
        (582, (-0.845643404, -3.577300663, 0.320331991),
              (-201.596900598, 0.000000000, -0.000000389)),
        (590, (-0.937396993, -1.956456181, 0.320331991),
              (-491.971355382, 0.000000000, 8.052718933)),
        (598, (-1.057386090, -0.302943960, 0.318789482),
              (-788.502418093, 0.000000000, 5.573091054)),
        (606, (-1.155866771, 1.259995347, 0.316642910),
              (-1068.609994068, 0.000000000, 4.358690574)),
        (618, (-1.451795745, 4.690128607, 0.180331991),
              (-1684.415506957, 0.000000000, 5.000599729)),
        (622, (-1.485280815, 5.447166461, 0.180331991),
              (-1819.954525623, 0.000000000, 5.592886011)),
    ],
    # First observed red hood entry is F587. Early rigid keys use the same
    # original hood/kidney selection and preserved source pivot; F598+ keys
    # retain the previously checked landing and independent plate clearance.
    'front_assembly': [
        (587, (0.299596150, -0.503469150, 3.960552035),
              (168.736208317, 29.766081707, -8.086114956)),
        (588, (0.280423825, -0.523908721, 3.700149737),
              (135.744050563, 22.624946482, -23.227180478)),
        (590, (0.303100535, -1.202508231, 2.969480470),
              (113.967720859, 31.539212536, -40.162974731)),
        (592, (0.536162118, -1.630678875, 2.542694091),
              (58.051256622, 17.801595843, 35.639801665)),
        (594, (1.113433087, -0.798316962, 2.121054042),
              (46.031208001, 20.082369900, 22.327760694)),
        (596, (1.413179852, -0.314084495, 1.276994783),
              (5.796345012, 24.566136634, 5.397785808)),
        (598, (1.483145558, 0.141428206, 0.416715972),
              (-13.133591580, 26.847472590, -52.490852110)),
        (602, (1.791018586, 1.479065970, 0.080415817),
              (-13.440098050, 1.309210880, -75.789321140)),
        (606, (1.791018586, 1.479065970, 0.080415817),
              (-13.440098050, 1.309210880, -75.789321140)),
        (622, (1.791018586, 1.479065970, 0.080415817),
              (-13.440098050, 1.309210880, -75.789321140)),
    ],
    'door_panel': [
        (564, (1.20,-2.2,3.40), (25,50,-50)),
        (568, (1.60,-1.8,3.80), (65,10,-50)),
        # F571 shows a pale edge entering at (about 911,75), with the
        # mirror outside the right crop. F572 reveals that same mirror at
        # (909,174) and a steep diagonal edge. These are one rigid source
        # door, not a beige replacement or a compressed planar proxy.
        (571, (1.349773,-2.923887,2.339807), (210.387283,44.652738,156.211235)),
        (572, (.899773,-2.923887,2.639807), (210.387283,44.652738,156.211235)),
        (574, (-.470953,-.2,2.677159), (166.427097,53.146119,158.951973)),
        (578, (-.30,1.2,1.90), (275,200,95)),
        (582, (.55,1.5,1.00), (260,196,102)),
        # Equivalent unwrapped XYZ angles keep the airborne interpolation
        # continuous into the shallow, foliage-supported resting pose.
        (586, (.90,1.6,.85), (188,245,103)),
        (590, (.90,1.6,.83), (188,245,103)),
        (594, (.90,1.6,.95), (188,245,103)),
        (598, (.90,1.6,.83), (188,245,103)),
        (606, (.90,1.6,.75), (188,245,103)),
        (622, (.90,1.6,.75), (188,245,103)),
    ],
    'plate': [
        (568, (-.12,-1.2,3.9), (65,28,-32)),
        (570, (.05,-1.7,3.1), (55,15,-28)),
        (576, (.50,-1.0,2.1), (72,40,-8)),
        (582, (.90,.867,.586), (80,20,-65)),
        (586, (.90,-.269,.328), (180,8,-22)),
        # F590/592 show the blank back, F594 an edge, F596/598 the
        # inverted printed face in a rebound, then a face-up floor rest.
        # This is one plate: its overlap with the arriving hood at F598
        # is not evidence of a second plate attached to that assembly.
        (590, (.90,-1.278,.121), (280,0,-12)),
        (592, (.90,-1.175,.044), (300,0,-12)),
        (594, (.90,-1.191,.162), (360,0,168)),
        # Printed face is visible, inverted, throughout this rebound.
        # The old 420/430-degree X turn pointed it away from the camera.
        (596, (.90,-1.656,.401), (300,0,168)),
        (598, (.90,-1.641,.477), (290,0,168)),
        (600, (.90,-1.344,.327), (340,0,145)),
        # F602+ is a floor slide, not a raised plate. These XY coordinates
        # are fitted on the same Z=.14 sidewalk, with .006m underside gap.
        (602, (1.043995,-.128061,.010), (360,0,119.343641)),
        (604, (1.061926,.047075,.010), (360,0,119.343641)),
        (606, (1.077554,.185448,.010), (360,0,119.343641)),
        (622, (1.077554,.185448,.010), (360,0,119.343641)),
    ],
}


def _empty(name, parent=None):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    obj.empty_display_size = .08
    obj.hide_render = True
    return obj


def _source_name(mat):
    return mat.get('v01_source_material', mat.name) if mat else ''


def _painted_island_faces(obj, kind):
    mesh = obj.data
    adjacency = [set() for _ in mesh.vertices]
    for edge in mesh.edges:
        a, b = edge.vertices
        adjacency[a].add(b)
        adjacency[b].add(a)
    selected, seen = set(), set()
    for start in range(len(mesh.vertices)):
        if start in seen:
            continue
        stack, component = [start], []
        seen.add(start)
        while stack:
            vi = stack.pop()
            component.append(vi)
            for other in adjacency[vi]:
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        points = [obj.matrix_world @ mesh.vertices[vi].co for vi in component]
        lo = [min(p[k] for p in points) for k in range(3)]
        hi = [max(p[k] for p in points) for k in range(3)]
        hood = (len(component) > 300 and lo[0] < -.6 and hi[0] > .6
                and lo[1] < -2.1 and -1.0 < hi[1] < -.7
                and lo[2] > .49 and .85 < hi[2] < 1.03)
        bumper = (len(component) > 300 and lo[1] < -2.15
                  and hi[1] < -1.7 and hi[2] < .56)
        # Actual door/mirror islands end at Z1.0181. The previous Z1.33
        # limit also selected one isolated roof-corner triangle at Z1.2835.
        door = (lo[0]>.50 and lo[1]>-.87 and hi[1]<.65
                and lo[2]>.25 and hi[2]<1.10)
        if (kind == 'hood' and hood) or (kind == 'bumper' and bumper) or (kind=='door' and door):
            selected.update(component)
    return {p.index for p in mesh.polygons if all(vi in selected for vi in p.vertices)}


def _fragment(obj, faces, name, parent):
    if not faces:
        return None
    result = obj.copy()
    result.data = obj.data.copy()
    result.name = name
    bpy.context.scene.collection.objects.link(result)
    bm = bmesh.new()
    bm.from_mesh(result.data)
    bm.faces.ensure_lookup_table()
    remove = [face for face in bm.faces if face.index not in faces]
    if remove:
        bmesh.ops.delete(bm, geom=remove, context='FACES')
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(result.data)
    bm.free()
    # Bake only the existing source transform; each piece then gets a clean
    # local pivot. No silhouette replacement or card/image proxy is used.
    result.data.transform(obj.matrix_world)
    result.data.update()
    result.parent = parent
    result.matrix_parent_inverse = Matrix.Identity(4)
    result.matrix_basis = Matrix.Identity(4)
    result['asset_source'] = SOURCE_URL
    result['asset_author'] = AUTHOR
    result['asset_license'] = 'CC-BY-4.0'
    result['asset_source_sha256'] = ASSET_SHA256
    result['derivation'] = 'Selected original E46 geometry for observed detached crash debris'
    return result


def _recenter(piece, pivot=None):
    meshes = [obj for obj in piece.children if obj.type == 'MESH']
    points = [v.co.copy() for obj in meshes for v in obj.data.vertices]
    if not points:
        raise RuntimeError('Missing actual source geometry for ' + piece.name)
    lo = Vector([min(p[k] for p in points) for k in range(3)])
    hi = Vector([max(p[k] for p in points) for k in range(3)])
    bbox_center = (lo + hi) * .5
    center = Vector(pivot) if pivot is not None else bbox_center
    for obj in meshes:
        obj.data.transform(Matrix.Translation(-center))
        obj.data.update()
    piece['original_source_center'] = list(center)
    piece['source_bbox_center'] = list(bbox_center)
    piece['animation_pivot_preserved'] = pivot is not None
    piece['source_dimensions'] = list(hi-lo)


def _mat(name, color, roughness=.6, metallic=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color,1)
    shader.inputs['Roughness'].default_value = roughness
    shader.inputs['Metallic'].default_value = metallic
    return mat


def _plate_rect(name, width, height, z, material, parent):
    mesh = bpy.data.meshes.new(name+' mesh')
    mesh.from_pydata([(-width/2,-height/2,z),(width/2,-height/2,z),
                      (width/2,height/2,z),(-width/2,height/2,z)],[],[(0,1,2,3)])
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    return obj


def _make_plate(parent):
    piece = _empty('V01_CRASH_plate', parent)
    border = _mat('V01 crash plate dark frame',(.018,.019,.022),.48,.25)
    white = _mat('V01 crash plate weathered white',(.58,.59,.55),.61)
    blue = _mat('V01 crash plate blue band',(.015,.035,.14),.55)
    black = _mat('V01 crash plate characters',(.008,.009,.011),.6)
    base = _plate_rect('V01 authored plate frame',.53,.115,0,border,piece)
    solid = base.modifiers.new('Thin plate edge','SOLIDIFY')
    solid.thickness = .003
    _plate_rect('V01 authored plate blank back',.508,.095,-.004,white,piece)
    _plate_rect('V01 authored plate face',.508,.095,.002,white,piece)
    band = _plate_rect('V01 authored plate blue top band',.508,.019,.003,blue,piece)
    band.location.y = .038
    data = bpy.data.curves.new('V01 observed plate lettering','FONT')
    data.body = 'LUGAN 3D'
    data.align_x = 'CENTER'
    data.align_y = 'CENTER'
    data.size = .056
    font_path = Path(__file__).resolve().parents[2] / 'shared' / 'fonts' / 'Montserrat_700Bold.ttf'
    if font_path.is_file():
        data.font = bpy.data.fonts.load(str(font_path),check_existing=True)
    data.materials.append(black)
    text = bpy.data.objects.new('V01 observed plate text',data)
    bpy.context.scene.collection.objects.link(text)
    text.parent = piece
    text.location = (0,-.010,.004)
    bpy.context.view_layer.update()
    if text.dimensions.x > .435:
        factor = .435/text.dimensions.x
        text.scale.x = factor
    country=bpy.data.curves.new('V01 plate observed country band','FONT')
    country.body='PARAGUAY';country.align_x='CENTER';country.align_y='CENTER';country.size=.010
    if font_path.is_file():
        country.font=bpy.data.fonts.load(str(font_path),check_existing=True)
    country.materials.append(white)
    label=bpy.data.objects.new('V01 plate PARAGUAY label',country)
    bpy.context.scene.collection.objects.link(label);label.parent=piece;label.location=(0,.038,.005)
    piece['source'] = 'Authored geometry and text; original E46 GLB contains no plate'
    piece['text_status'] = 'OBSERVED_LUGAN_3D_AND_PARAGUAY; native rear F504/F508'
    return piece


def _pose_at(name, frame):
    keys = POSES[name]
    if frame <= keys[0][0]:
        return Vector(keys[0][1]), Euler(tuple(math.radians(v) for v in keys[0][2]),'XYZ')
    if frame >= keys[-1][0]:
        return Vector(keys[-1][1]), Euler(tuple(math.radians(v) for v in keys[-1][2]),'XYZ')
    for a,b in zip(keys,keys[1:]):
        if a[0] <= frame <= b[0]:
            t = (frame-a[0])/(b[0]-a[0])
            position = Vector(a[1]).lerp(Vector(b[1]),t)
            # Authored unwrapped angles preserve visible spinning between keys.
            rotation = Euler(tuple(math.radians(x+(y-x)*t) for x,y in zip(a[2],b[2])),'XYZ')
            return position,rotation
    raise RuntimeError('Unreachable debris pose interval')


def _floor_height(piece):
    rotation = piece.rotation_euler.to_matrix()
    points = [rotation @ v.co for obj in piece.children if obj.type=='MESH'
              for v in obj.data.vertices]
    return min((p.z for p in points),default=0)


def _wheel_ground(world_x):
    """Conservative top envelope of the existing .20m curb/.012m bevel.

    The curb's outside face is CURB_X-.10; the sidewalk joins behind it.
    A wheel can still touch the curb when its centre is over the road, so
    support is evaluated against every rotated source vertex below.
    """
    outer = CURB_X-.10
    radius = .012
    if world_x < outer:
        # Existing gutter box: centre X=.92, width=.27, top Z=.007.
        return .007 if .785 <= world_x <= 1.055 else 0.
    if world_x >= outer+radius:
        return SIDEWALK_Z
    dx = world_x-(outer+radius)
    return SIDEWALK_Z-radius+math.sqrt(max(0.,radius*radius-dx*dx))


def _wheel_support(piece, position, origin, yaw):
    """Contact from unchanged native vertices, independent of frame order."""
    rotation = Matrix.Rotation(float(yaw),3,'Z') @ piece.rotation_euler.to_matrix()
    cosine, sine = math.cos(yaw), math.sin(yaw)
    center_x = origin[0]+position.x*cosine-position.y*sine
    required_world_z = -math.inf
    contact_surface_z = 0.
    minimum_relative_z = math.inf
    for obj in piece.children:
        if obj.type != 'MESH':
            continue
        for vertex in obj.data.vertices:
            point = rotation @ vertex.co
            surface = _wheel_ground(center_x+point.x)
            required = surface-point.z
            if required > required_world_z:
                required_world_z = required
                contact_surface_z = surface
            minimum_relative_z = min(minimum_relative_z,point.z)
    if not math.isfinite(required_world_z):
        raise RuntimeError('Missing source wheel vertices for curb support')
    return required_world_z,contact_surface_z,minimum_relative_z


def _front_plate_ray_evidence(front, plate, camera):
    """Native mesh rays for this specific occluder, not a whole-scene pass."""
    from mathutils.bvhtree import BVHTree
    vertices, faces = [], []
    for obj in front.children_recursive:
        if obj.type != 'MESH' or obj.hide_render:
            continue
        offset = len(vertices)
        vertices.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        faces.extend(tuple(offset+i for i in p.vertices) for p in obj.data.polygons)
    if not faces or camera is None:
        return {'status': 'NOT_EVALUATED_NO_VISIBLE_FRONT_OR_CAMERA'}
    tree = BVHTree.FromPolygons(vertices, faces, all_triangles=False, epsilon=1e-6)
    origin = camera.matrix_world.translation
    rays = []
    for x in (-.22, 0., .22):
        for y in (-.035, 0., .035):
            target = plate.matrix_world @ Vector((x,y,.002))
            vector = target-origin
            distance = vector.length
            hit, normal, index, hit_distance = tree.ray_cast(
                origin, vector.normalized(), max(0.,distance-.0015))
            rays.append({'plate_local_sample': [x,y,.002],
                         'world_target': list(target),
                         'front_occluded': hit is not None,
                         'front_hit_distance': hit_distance if hit is not None else None})
    return {'status': 'FRONT_OCCLUSION_ONLY_NOT_WHOLE_SCENE_VISIBILITY_PASS',
            'method': 'Native transformed fragment mesh BVH; nine plate face rays',
            'samples': rays, 'front_occluded_samples': sum(r['front_occluded'] for r in rays),
            'camera': camera.name, 'reference_frames': [598,602,604,606],
            'plate_pose_unchanged': True}


def build_crash_debris(frame, origin=(2.1,3.2,.14), yaw=0):
    """Return root/pieces/anchors/diagnostics, evaluated independently by frame.

    origin is the background crash/landing anchor from the city environment;
    its Z is the local pavement plane. +X is screen right for the S24 camera.
    No pieces are created before F564. Dust/flash belong to the environment.
    """
    root = _empty('V01_CRASH_DEBRIS_ROOT')
    root.location = origin
    root.rotation_euler.z = float(yaw)
    root['frame_independent'] = True
    root['source_asset_sha256'] = ASSET_SHA256
    root['reference_frames'] = list(REFERENCE_FRAMES)
    diagnostics = {'status':'EXTRACTED_SOURCE_GEOMETRY_PENDING_FINAL_CAMERA_QA',
                   'frame':int(frame),'origin':list(origin),'yaw':float(yaw),
                   'intact_car_rendered':False,'simulation':'none; deterministic source-frame poses',
                   'two_wheels_evidence':'Both visible simultaneously in native F582',
                   'wheel_identity_correction':'wheel_foreground remains the left rolling tyre through622; wheel_airborne passes behind the seller after588 instead of replacing it',
                   'airborne_wheel_pose_evidence':'574/576 clipped entry,578/580/582 exposed tyre,584/586 partial arc; source actor occlusion from588. Hidden landing is inferred, not measured.',
                   'foreground_wheel_pose_evidence':'578/580 clipped bottom-left entry,582/590/598/606/618/622 same wheel rolling away at fixed source radius',
                   'foreground_wheel_spin':'Unwrapped X angle from cumulative keyed XY distance divided by original .320331991m radius; no random/stateful simulation',
                   'wheel_ground_fit_limit':'Fixed native camera/curb/tyre fit leaves about10-40 native pixels of visible vertical-bound residual at sampled frames; no scaling or floating correction',
                   'wheel_support_method':'Every rotated native source vertex against unchanged curb bevel, gutter, sidewalk and road top envelope; clamps height only to prevent penetration',
                   'red_piece_identification':'Upper mirror-bearing door571--573 and simultaneous separate lower-right red fragment573; the latter is represented by one licensed painted skin with inferred exact identity',
                   'door_side':'Driver +X chosen from source geometry; exact source-film side remains inferred',
                   'door_window':'Lowered/open treatment retained from clean car; no unsupported full glass pane added',
                   'plate_text_status':'OBSERVED_LUGAN_3D_AND_PARAGUAY; F504/F508',
                   'plate_motion_evidence':'One loose plate: back590/592, edge594, rebound596/598, face-up602/606',
                   'plate_face_correction':'Printed normal toward camera at596/598; same rebound positions, no plate recoloring',
                   'plate_floor_fit':'F602+ XY/yaw fit on native sidewalk; plate dimensions .53x.115m unchanged; observed corner residual up to11px remains',
                   'red_panel_support':'Shallow door leaf at F606; rear tip enters existing hedge envelope at X3.53. Foliage support is inferred, not a rigid-body result',
                   'door_pose_evidence':'Early571--573 pale edge and housing are identified; F574 hazy patch is partial/unresolved. Late red body leaf is not forced to be the early mirror-bearing door',
                   'door_geometry_correction':'Early assembly retains the original door/mirror/inner-trim vertices after the existing isolated roof-chip exclusion. Late body fragment keeps the original231-face painted skin island only; exact part association is inferred',
                   'door_animation_pivot_car_local':list(DOOR_ANIMATION_PIVOT),
                   'front_animation_pivot_car_local':list(FRONT_ASSEMBLY_ANIMATION_PIVOT),
                   'front_fragment_scope':'Original complete painted hood plus central kidney frames/bars only; no side headlamp bowls, rings, bulbs, lenses or indicator assemblies',
                   'front_fragment_evidence':'Adjacent F596/F598/F600/F602/F604/F606 expose shallow hood/nose and central kidneys. Some extreme-left content is actor-occluded; absence is not claimed for unseen parts of the crash.',
                   'front_pose_fit':'Rigid original hood/kidney silhouette at587/588/590/592/594/596; unchanged598/602/606 landing keys. Same pivot/scale, no image card. Native image/motion proof pending.',
                   'trajectory_revision':'R10_SOURCE_AND_R07_CAMERA_FIXED_GEOMETRY_CANDIDATE',
                   'door_pose_status':'R05_SOURCE_VERTEX_FIT_CANDIDATE_PENDING_NATIVE_IMAGE_AND_ACTUAL_SPEED_QA',
                   'pieces':{}}
    if frame < 564:
        return {'root':root,'pieces':{},'anchors':{},'diagnostics':diagnostics}

    source = build_vehicle(state='clean')
    pieces = {name:_empty('V01_CRASH_'+name,root)
              for name in ('front_assembly','door_panel','wheel_airborne','wheel_foreground')}
    for obj in source['objects']:
        if obj.type != 'MESH':
            continue
        source_part = obj.get('sourcePart','')
        if any(_source_name(m)=='Car_Paint_-_All_Colors' for m in obj.data.materials):
            for kind,key in [('hood','front_assembly'),('door','door_panel')]:
                _fragment(obj,_painted_island_faces(obj,kind),'V01_CRASH_'+kind+'_source',pieces[key])
        elif '/door-interior_' in source_part:
            selected=set()
            for poly in obj.data.polygons:
                points=[obj.matrix_world @ obj.data.vertices[vi].co for vi in poly.vertices]
                center=sum(points,Vector())/len(points)
                if min(p.x for p in points)>.60 and -.86<center.y<.52 and center.z<.95:
                    selected.add(poly.index)
            _fragment(obj,selected,'V01_CRASH_original_inner_door',pieces['door_panel'])
        elif any(token in source_part for token in
                 ('/front-grill.001_','/front-bumper-grill_')):
            selected = set()
            for poly in obj.data.polygons:
                points = [obj.matrix_world @ obj.data.vertices[vi].co for vi in poly.vertices]
                center = sum(points,Vector())/len(points)
                if abs(center.x)<.32 and center.y < -2.04 and .50 < center.z < .75:
                    selected.add(poly.index)
            _fragment(obj,selected,'V01_CRASH_front_'+obj.name,pieces['front_assembly'])
    for key,physical in [('wheel_airborne','front_left'),('wheel_foreground','rear_left')]:
        obj = source['wheels'][physical]['spin']
        rolling = {i for i,slot in enumerate(obj.material_slots)
                   if slot.material and (_source_name(slot.material)=='tire-low'
                                         or slot.material.get('vehicle_component')=='rim')}
        selected = {p.index for p in obj.data.polygons if p.material_index in rolling}
        _fragment(obj,selected,'V01_CRASH_'+key+'_source',pieces[key])
    for key,piece in pieces.items():
        pivot = (DOOR_ANIMATION_PIVOT if key=='door_panel' else
                 FRONT_ASSEMBLY_ANIMATION_PIVOT if key=='front_assembly' else None)
        _recenter(piece,pivot)
    from .door_fragments_r18 import prepare_native, pose_override
    diagnostics['door_fragments_r18'] = prepare_native(pieces,root)
    from .tire_surface_r15 import apply_to_piece
    diagnostics['tire_surface_r15'] = {
        key: apply_to_piece(pieces[key]) for key in ('wheel_airborne', 'wheel_foreground')}
    pieces['plate'] = _make_plate(root)

    # Broken light assemblies remain physical reflective lenses, not glowing.
    for piece in pieces.values():
        for obj in piece.children:
            if obj.type!='MESH':
                continue
            for material in obj.data.materials:
                if material and material.use_nodes:
                    for node in material.node_tree.nodes:
                        if node.type=='BSDF_PRINCIPLED' and node.inputs.get('Emission Strength'):
                            node.inputs['Emission Strength'].default_value = 0
    # Every original intact source object is removed from the scene; only the
    # separately parented extracted pieces above remain.
    for obj in list(source['root'].children_recursive):
        bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.objects.remove(source['root'],do_unlink=True)

    anchors = {}
    for key,piece in pieces.items():
        door_candidate = pose_override(key,frame,origin=origin,baseline_poses=POSES)
        if door_candidate is None:
            position,rotation = _pose_at(key,frame)
        else:
            position=Vector(door_candidate['location_local_m'])
            rotation=Euler(tuple(math.radians(x) for x in door_candidate['rotation_xyz_degrees']),'XYZ')
        plate_candidate = None
        if key == 'plate':
            from .s24_plate_pose_r13 import plate_pose_override
            plate_candidate = plate_pose_override(
                frame, baseline_plate_poses=POSES['plate'], origin_world=origin, yaw=yaw)
            if plate_candidate is not None:
                position = Vector(plate_candidate['location_local_m'])
                rotation = Euler(plate_candidate['rotation_euler_xyz_radians'], 'XYZ')
        piece.rotation_euler = rotation
        support=None
        wheel_contact=None
        if key in {'wheel_airborne','wheel_foreground'}:
            required,support,minimum_z=_wheel_support(piece,position,origin,yaw)
            authored_z=position.z
            # All new keys are true origin-relative coordinates already.
            # Do not subtract origin.z a second time, or assume that a tyre
            # whose centre is on the road cannot still overlap the curb.
            position.z=max(position.z,required-origin[2])
            wheel_contact={'required_center_world_z':required,
                'minimum_surface_clearance':origin[2]+position.z-required,
                'height_guard_adjustment':position.z-authored_z,
                'minimum_geometry_world_z':origin[2]+position.z+minimum_z,
                'identity_preserved':True,
                'reference_actor_occlusion_expected':key=='wheel_airborne' and frame>=588,
                'hidden_landing_inferred':key=='wheel_airborne' and frame>=590}
        if key=='front_assembly' and frame>=602:
            position.z = max(position.z,-_floor_height(piece)+.008)
        if key=='plate' and frame>=590:
            position.z=max(position.z,-_floor_height(piece)+.006)
        if key=='door_panel':
            position.z=max(position.z,-_floor_height(piece)+.008)
        if key=='door_overhead' and frame>=578:
            # Its entire silhouette has left image-left by575. Bound only
            # the inferred hidden settlement on the existing road surface.
            position.z=max(position.z,-origin[2]-_floor_height(piece)+.008)
        piece.location = position
        visible = frame >= (564 if key=='door_overhead' else POSES[key][0][0])
        for obj in piece.children_recursive:
            obj.hide_render = not visible
        anchor = _empty('V01_CRASH_ANCHOR_'+key,root)
        anchor.location = position
        anchors[key] = anchor
        meshes = [obj for obj in piece.children if obj.type=='MESH']
        vertices = sum(len(obj.data.vertices) for obj in meshes)
        faces = sum(len(obj.data.polygons) for obj in meshes)
        signature = hashlib.sha256(b''.join(struct.pack('<3f',*v.co)
                                           for obj in meshes for v in obj.data.vertices)).hexdigest()
        diagnostics['pieces'][key] = {'visible':visible,'position':list(position),
            'rotation_xyz_radians':list(rotation),'vertices':vertices,'faces':faces,
            'mesh_names':[obj.name for obj in meshes],'geometry_sha256':signature,
            'source_dimensions':list(piece.get('source_dimensions',(.53,.115,.003)))}
        if plate_candidate is not None:
            diagnostics['pieces'][key]['early_plate_r13'] = plate_candidate
        if door_candidate is not None:
            diagnostics['pieces'][key]['door_fragments_r18'] = door_candidate
        if support is not None:
            diagnostics['pieces'][key]['ground_world_z']=support
            diagnostics['pieces'][key].update(wheel_contact)
            diagnostics['pieces'][key]['support_surface']=('road' if support<.001 else
                'gutter' if support<=.00701 else 'sidewalk_or_curb_top' if support>.139 else 'curb_bevel')
        elif key=='front_assembly':
            diagnostics['pieces'][key]['minimum_geometry_world_z']=origin[2]+position.z+_floor_height(piece)
            diagnostics['pieces'][key]['support_surface']='sidewalk; rigid pose with floor guard from602'
            diagnostics['pieces'][key]['ground_world_z']=origin[2]
            diagnostics['pieces'][key]['animation_pivot_preserved']=True
    bpy.context.view_layer.update()
    if frame>=598:
        diagnostics['front_plate_occlusion']=_front_plate_ray_evidence(
            pieces['front_assembly'],pieces['plate'],bpy.context.scene.camera)
    root['debris_diagnostics_json'] = json.dumps(diagnostics,sort_keys=True)
    bpy.context.view_layer.update()
    return {'root':root,'pieces':pieces,'anchors':anchors,'diagnostics':diagnostics}
