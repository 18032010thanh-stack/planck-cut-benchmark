"""Native S23 geometry labels for the impact compositor, never a beauty pass.

RGB is independently meaningful: R = the actual room floor, G = guest green
clothing polygons, B = every native 2D actor polygon.  Guest clothing is cyan
(0,1,1), not green alone.  Other native surfaces are opaque black occluders.
Exact Astra.Carbon palette names come from ink.py and the Guest slap drawing
in stage/pair.py / figure.sidebody; environment hue is never a selector.

Call after authoring the complete 582..599 native actor shot.  Capture the
beauty geometry/camera/state basis before this derived material pass.  The
helper changes surface overrides and rendering only, not the actual meshes,
transforms, camera, depth layering, visibility animation or contact geometry.
PNG endpoints are exact RGB 0/1; decode its sRGB transfer function normally
when using anti-aliased edge coverage in the Blender compositor.
"""

import hashlib
import json

import bpy

VERSION = 's23-native-semantic-matte-02-candidate'
SCENES = ('S23',)
MARKER = 'master_semantic_matte_revision'
EVIDENCE = 'master_semantic_matte_evidence'
DISABLED_COLLECTION = 'MASTER_SEMANTIC_DISABLED_LIGHTS_VOLUMES'
# This is the finite inspected S23 layout, not a substring classifier. The
# foreground extensions are actual12mm walkable rubber tiles above the slab;
# leaving them black hid most of the near-floor semantic coverage. Dumbbells,
# car parts and the weight bench retain their independent black occlusion.
RUBBER_FLOORS = tuple(f'V3 rubber tile {x}-{y}' for x in range(8) for y in range(6))
RUBBER_FLOORS += tuple(f'V3 rubber tile {x}-0 foreground extension {extension}'
                       for x in range(8) for extension in range(1, 6))
RUBBER_MATERIAL = 'V3 dense black rubber floor mat'
RUBBER_GEOMETRY_SHA256 = '1a2702a72414e321a4a8c4a70e7ecbfea35fbaaaa50e115ef4537fb121cca49d'
FLOORS = ('V2 foundation floor',) + RUBBER_FLOORS
DRAWINGS = ('Host slap', 'Guest slap', 'Handshake')
GREEN_CLOTH = frozenset(('Astra.Carbon.5c892d', 'Astra.Carbon.719d3e',
                         'Astra.Carbon.39571e'))
COLORS = {'black': (0., 0., 0., 1.), 'floor': (1., 0., 0., 1.),
          'actor': (0., 0., 1., 1.), 'guest_cloth': (0., 1., 1., 1.)}
MATERIAL_PREFIX = 'Master.SemanticS23.'


def _verified_rubber_geometry(scene, source_materials=False):
    """Validate the observed slab layout without modifying any object."""
    rows = []
    for name in sorted(RUBBER_FLOORS):
        obj = scene.objects.get(name)
        if (obj is None or obj.type != 'MESH'
                or len(obj.data.vertices) != 8 or len(obj.data.polygons) != 6):
            raise ValueError('S23 inspected rubber tile identity changed: ' + name)
        if source_materials and [s.material.name if s.material else None
                                 for s in obj.material_slots] != [RUBBER_MATERIAL]:
            raise ValueError('S23 inspected rubber tile material changed: ' + name)
        vertices = [obj.matrix_world @ v.co for v in obj.data.vertices]
        if abs(min(v.z for v in vertices)) > 1e-6 or abs(max(v.z for v in vertices) - .012) > 1e-6:
            raise ValueError('S23 inspected rubber tile height changed: ' + name)
        rows.append(dict(object=name,
                         vertices=[[round(float(x), 6) for x in v.co]
                                   for v in obj.data.vertices],
                         polygons=[list(p.vertices) for p in obj.data.polygons],
                         matrix_world=[[round(float(x), 6) for x in row]
                                       for row in obj.matrix_world]))
    digest = hashlib.sha256(json.dumps(rows, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    if digest != RUBBER_GEOMETRY_SHA256:
        raise ValueError('S23 inspected rubber floor geometry/layout changed')
    if source_materials:
        discovered = {o.name for o in scene.objects if o.type == 'MESH'
                      and [s.material.name if s.material else None for s in o.material_slots]
                      == [RUBBER_MATERIAL]}
        if discovered != set(RUBBER_FLOORS):
            raise ValueError('Additional or missing S23 rubber floor requires inspection')
    return digest


def _volume_only(obj):
    if obj.type == 'VOLUME':
        return True
    if obj.type != 'MESH' or not obj.material_slots:
        return False
    for slot in obj.material_slots:
        material = slot.material
        if material is None or not material.use_nodes:
            return False
        outputs = [n for n in material.node_tree.nodes
                   if n.type == 'OUTPUT_MATERIAL' and n.is_active_output]
        if (not outputs or any(n.inputs['Surface'].is_linked for n in outputs)
                or not any(n.inputs['Volume'].is_linked for n in outputs)):
            return False
    return True


def _make_material(label):
    name = MATERIAL_PREFIX + label
    if bpy.data.materials.get(name):
        raise ValueError('Reserved semantic material already exists: ' + name)
    material = bpy.data.materials.new(name)
    material.diffuse_color = COLORS[label]
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    emission = nodes.new('ShaderNodeEmission')
    emission.inputs['Color'].default_value = COLORS[label]
    emission.inputs['Strength'].default_value = 1.
    output = nodes.new('ShaderNodeOutputMaterial')
    material.node_tree.links.new(emission.outputs['Emission'], output.inputs['Surface'])
    return material


def _exclude_collection(layer, collection):
    if layer.collection == collection:
        layer.exclude = True
        return
    for child in layer.children:
        _exclude_collection(child, collection)


def prepare_semantic_matte(scene, scene_id):
    """Prepare one full-shot S23 semantic pass; no render or file save occurs."""
    if scene_id not in SCENES:
        return None
    if scene.get(MARKER) is not None:
        if scene[MARKER] != VERSION:
            raise ValueError('An incompatible semantic matte is already prepared')
        result = json.loads(scene[EVIDENCE])
        _verified_rubber_geometry(scene)
        for row in result['actor_assignments']:
            obj = scene.objects.get(row['object'])
            if obj is None or [s.material.name for s in obj.material_slots] != row['semantic_materials']:
                raise ValueError('Prepared semantic actor material assignment drifted')
        for name in FLOORS:
            if any(s.material.name != MATERIAL_PREFIX + 'floor' for s in scene.objects[name].material_slots):
                raise ValueError('Prepared semantic floor assignment drifted')
        return result

    floor = scene.objects.get(FLOORS[0])
    if (floor is None or floor.type != 'MESH'
            or len(floor.data.vertices) != 8 or len(floor.data.polygons) != 6
            or [s.material.name if s.material else None for s in floor.material_slots]
            != ['V2 restored concrete slab']):
        raise ValueError('S23 inspected foundation floor identity changed')
    rubber_geometry = _verified_rubber_geometry(scene, source_materials=True)
    # Any additional finish slab remains outside the inspected concrete/tile
    # layout. A word such as "floor" would also match loose gym props.
    if scene.objects.get('RESTORED V2 foundation floor'):
        raise ValueError('Additional S23 finish floor requires explicit verification')

    actors = [o for o in scene.objects if 'drawing' in o]
    by_exposure = {}
    actor_assignments = []
    green_polygons = 0
    for obj in actors:
        drawing = str(obj['drawing'])
        exposure = int(obj.get('exposure', -1))
        if (obj.type != 'MESH' or not obj.name.startswith('Astra.')
                or drawing not in DRAWINGS or not 582 <= exposure <= 599
                or (drawing, exposure) in by_exposure):
            raise ValueError('Unexpected or duplicate S23 native drawing: ' + obj.name)
        by_exposure[drawing, exposure] = obj
        palette = [slot.material.name if slot.material else None for slot in obj.material_slots]
        if not palette or any(not name or not name.startswith('Astra.Carbon.') for name in palette):
            raise ValueError('S23 actor has an unrecognized native palette: ' + obj.name)
        slots = [('guest_cloth' if drawing == 'Guest slap' and name in GREEN_CLOTH
                  else 'actor') for name in palette]
        if drawing == 'Guest slap' and 'guest_cloth' not in slots:
            raise ValueError('S23 guest drawing has no verified green clothing')
        counts = {label: 0 for label in COLORS}
        for poly in obj.data.polygons:
            if poly.material_index >= len(slots):
                raise ValueError('Invalid actor polygon material index: ' + obj.name)
            counts[slots[poly.material_index]] += 1
        green_polygons += counts['guest_cloth']
        actor_assignments.append(dict(object=obj.name, drawing=drawing,
                                      exposure=exposure, source_materials=palette,
                                      semantic_materials=[MATERIAL_PREFIX + k for k in slots],
                                      polygon_counts=counts))
    required = {(role, frame) for role in DRAWINGS[:2] for frame in range(582, 600)}
    required |= {('Handshake', frame) for frame in range(589, 600)}
    if set(by_exposure) != required or not green_polygons:
        raise ValueError('S23 semantic matte requires the complete native 582..599 actor build')
    if any('art_actor_id' in o and 'drawing' not in o for o in scene.objects):
        raise ValueError('An unclassified actor is present in S23')
    if bpy.data.collections.get(DISABLED_COLLECTION):
        raise ValueError('Reserved semantic disabled collection already exists')
    if any(bpy.data.materials.get(MATERIAL_PREFIX + k) for k in COLORS):
        raise ValueError('Reserved semantic materials already exist')

    # Classify volume-only meshes before replacing any slots.  Exclusion from
    # all view layers cannot be undone by a subsequent hide_render keyframe.
    disabled = [o for o in scene.objects if o.type == 'LIGHT' or _volume_only(o)]
    ignored_volumes = [o.name for o in disabled if o.type != 'LIGHT']
    actor_lookup = {r['object']: r for r in actor_assignments}
    materials = {k: _make_material(k) for k in COLORS}
    black = materials['black']
    surface_count = 0
    for obj in list(scene.objects):
        if obj in disabled or not hasattr(obj.data, 'materials'):
            continue
        if not obj.material_slots:
            obj.data.materials.append(black)
        if obj.name in FLOORS:
            labels = ['floor'] * len(obj.material_slots)
        elif obj.name in actor_lookup:
            labels = [name.removeprefix(MATERIAL_PREFIX)
                      for name in actor_lookup[obj.name]['semantic_materials']]
        else:
            labels = ['black'] * len(obj.material_slots)
        # Object-linked overrides preserve shared source material datablocks,
        # mesh polygon indices and each drawing's exact depth/occlusion order.
        for slot, label in zip(obj.material_slots, labels):
            slot.link = 'OBJECT'
            slot.material = materials[label]
        surface_count += 1

    collection = bpy.data.collections.new(DISABLED_COLLECTION)
    scene.collection.children.link(collection)
    disabled_evidence = []
    for obj in disabled:
        disabled_evidence.append(dict(object=obj.name, type=obj.type,
                                      original_collections=[c.name for c in obj.users_collection]))
        for original in list(obj.users_collection):
            original.objects.unlink(obj)
        collection.objects.link(obj)
    for layer in scene.view_layers:
        _exclude_collection(layer.layer_collection, collection)
        layer.material_override = None

    world = bpy.data.worlds.new('Master.SemanticS23.BlackWorld')
    world.use_nodes = True
    world.node_tree.nodes.clear()
    background = world.node_tree.nodes.new('ShaderNodeBackground')
    background.inputs['Color'].default_value = (0, 0, 0, 1)
    background.inputs['Strength'].default_value = 0
    output = world.node_tree.nodes.new('ShaderNodeOutputWorld')
    world.node_tree.links.new(background.outputs['Background'], output.inputs['Surface'])
    scene.world = world
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 4
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = False
    scene.render.film_transparent = False
    scene.render.use_compositing = False
    scene.render.use_sequencer = False
    scene.render.dither_intensity = 0
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'
    scene.render.image_settings.color_management = 'FOLLOW_SCENE'
    scene.display_settings.display_device = 'sRGB'
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    scene.view_settings.use_curve_mapping = False
    if hasattr(scene.view_settings, 'use_white_balance'):
        scene.view_settings.use_white_balance = False
    result = dict(version=VERSION, scene=scene_id, visual_gate='NOT_REVIEWED',
                  channel_meaning={'R': 'verified actual floor surface',
                                   'G': 'Guest slap exact green clothing polygon palette',
                                   'B': 'all native 2D actor polygons'},
                  colors={k: list(v) for k, v in COLORS.items()}, floor_objects=list(FLOORS),
                  floor_geometry_evidence=dict(rubber_tile_count=len(RUBBER_FLOORS),
                                               rubber_source_material=RUBBER_MATERIAL,
                                               rubber_geometry_sha256=rubber_geometry,
                                               rubber_world_z_bounds=[0., .012],
                                               basis='Exact named, material- and geometry-verified floor layout; visible ray audit excludes props'),
                  green_materials=sorted(GREEN_CLOTH),
                  actor_assignments=actor_assignments,
                  actor_count=len(actors), green_clothing_polygon_count=green_polygons,
                  native_surface_object_count=surface_count,
                  disabled_objects=disabled_evidence, ignored_volume_only_objects=ignored_volumes,
                  samples=4, denoise=False, adaptive_sampling=False,
                  encoding='RGB PNG, Standard/None/sRGB; decode sRGB for linear edge coverage')
    scene[MARKER] = VERSION
    scene[EVIDENCE] = json.dumps(result, sort_keys=True)
    return result
