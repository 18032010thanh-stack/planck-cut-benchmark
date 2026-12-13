"""Conservative metadata evidence for a reusable Blender background plate.

This module never renders, opens an image, edits a scene, or advances its clock.
Call it AFTER environment preparation. The caller may supply the complete
per-frame camera/object state track already produced by the native worker.

Animation of an object's matrix, render visibility, camera projection fields,
or light energy/color is delegated to that complete track. It is not, by itself,
a static-appearance failure. Deformation, material/node/world animation, caches,
simulations, image sequences, executable callbacks, and unsupported dependencies
are explicit blockers. An unknown is never treated as proof of absence.

The result establishes metadata eligibility only. It does not certify native
pixel quality or equivalence of an actor-only composite: occlusion, actor cast
shadows, reflections, transmission and indirect light require separate review.
"""
from collections import Counter
from pathlib import Path
import hashlib
import json
import re


SCHEMA = 'dream-house.background-appearance/v1'
VERSION = '1.0.0-candidate'
HEX64 = re.compile(r'^[0-9a-f]{64}$')

OBJECT_TRACKED = frozenset({
    'location', 'rotation_euler', 'rotation_quaternion', 'rotation_axis_angle',
    'scale', 'delta_location', 'delta_rotation_euler', 'delta_rotation_quaternion',
    'delta_scale', 'matrix_world', 'matrix_basis', 'matrix_parent_inverse',
    'hide_render', 'visible_camera', 'visible_diffuse', 'visible_glossy',
    'visible_transmission', 'visible_shadow', 'visible_volume_scatter',
})
CAMERA_TRACKED = frozenset({
    'type', 'lens', 'sensor_width', 'sensor_height', 'sensor_fit', 'shift_x',
    'shift_y', 'ortho_scale', 'clip_start', 'clip_end', 'angle', 'angle_x', 'angle_y',
})
LIGHT_TRACKED = frozenset({'type', 'energy', 'color'})

# These modifiers have no intrinsic scene-time clock. Their property animation
# is checked on the owning object; referenced ID data are inspected recursively.
STATIC_MODIFIERS = frozenset({
    'BEVEL', 'WEIGHTED_NORMAL', 'NORMAL_EDIT', 'SOLIDIFY', 'SUBSURF',
    'TRIANGULATE', 'DECIMATE', 'EDGE_SPLIT', 'WELD', 'REMESH', 'MIRROR',
    'ARRAY', 'BOOLEAN', 'SCREW', 'MASK', 'SMOOTH', 'LAPLACIANSMOOTH',
    'CORRECTIVE_SMOOTH', 'SKIN',
})
TIME_MODIFIERS = frozenset({
    'BUILD', 'WAVE', 'OCEAN', 'CLOTH', 'FLUID', 'SOFT_BODY', 'DYNAMIC_PAINT',
    'PARTICLE_SYSTEM', 'PARTICLE_INSTANCE', 'MESH_CACHE', 'MESH_SEQUENCE_CACHE',
    'VOLUME_TO_MESH',
})

# Built-in shader nodes with deterministic output for static inputs. Group
# contents and image/object dependencies are still traversed. Script, point
# density, simulation, geometry nodes, and unknown/custom nodes are not allowed.
STATIC_SHADER_NODES = frozenset({
    'ShaderNodeOutputMaterial', 'ShaderNodeOutputWorld', 'ShaderNodeOutputLight',
    'ShaderNodeBsdfPrincipled', 'ShaderNodeBsdfDiffuse', 'ShaderNodeBsdfGlossy',
    'ShaderNodeBsdfAnisotropic', 'ShaderNodeBsdfGlass', 'ShaderNodeBsdfRefraction',
    'ShaderNodeBsdfTransparent', 'ShaderNodeBsdfTranslucent', 'ShaderNodeBsdfVelvet',
    'ShaderNodeBsdfSheen', 'ShaderNodeBsdfHair', 'ShaderNodeBsdfHairPrincipled',
    'ShaderNodeBsdfToon', 'ShaderNodeEmission', 'ShaderNodeBackground',
    'ShaderNodeVolumeAbsorption', 'ShaderNodeVolumeScatter', 'ShaderNodeVolumePrincipled',
    'ShaderNodeSubsurfaceScattering', 'ShaderNodeHoldout', 'ShaderNodeMixShader',
    'ShaderNodeAddShader', 'ShaderNodeMix', 'ShaderNodeMixRGB', 'ShaderNodeMath',
    'ShaderNodeVectorMath', 'ShaderNodeMapRange', 'ShaderNodeVectorRotate',
    'ShaderNodeVectorTransform', 'ShaderNodeRGB', 'ShaderNodeValue',
    'ShaderNodeRGBToBW', 'ShaderNodeHueSaturation', 'ShaderNodeBrightContrast',
    'ShaderNodeGamma', 'ShaderNodeInvert', 'ShaderNodeValToRGB', 'ShaderNodeRGBCurve',
    'ShaderNodeVectorCurve', 'ShaderNodeFloatCurve', 'ShaderNodeCombineColor',
    'ShaderNodeSeparateColor', 'ShaderNodeCombineRGB', 'ShaderNodeSeparateRGB',
    'ShaderNodeCombineXYZ', 'ShaderNodeSeparateXYZ', 'ShaderNodeCombineHSV',
    'ShaderNodeSeparateHSV', 'ShaderNodeClamp', 'ShaderNodeNormal',
    'ShaderNodeNormalMap', 'ShaderNodeBump', 'ShaderNodeDisplacement',
    'ShaderNodeVectorDisplacement', 'ShaderNodeFresnel', 'ShaderNodeLayerWeight',
    'ShaderNodeLightPath', 'ShaderNodeCameraData', 'ShaderNodeNewGeometry',
    'ShaderNodeObjectInfo', 'ShaderNodeTexCoord', 'ShaderNodeUVMap',
    'ShaderNodeVertexColor', 'ShaderNodeAttribute', 'ShaderNodeWireframe',
    'ShaderNodeTangent', 'ShaderNodeBevel', 'ShaderNodeAmbientOcclusion',
    'ShaderNodeTexImage', 'ShaderNodeTexEnvironment', 'ShaderNodeTexNoise',
    'ShaderNodeTexWave', 'ShaderNodeTexVoronoi', 'ShaderNodeTexChecker',
    'ShaderNodeTexBrick', 'ShaderNodeTexGradient', 'ShaderNodeTexMagic',
    'ShaderNodeTexSky', 'ShaderNodeTexMusgrave', 'ShaderNodeTexWhiteNoise',
    'ShaderNodeMapping', 'ShaderNodeBlackbody', 'ShaderNodeWavelength', 'ShaderNodeLightFalloff',
    'ShaderNodeTexGabor', 'ShaderNodeGroup',
    'NodeGroupInput', 'NodeGroupOutput', 'NodeFrame', 'NodeReroute',
})
STATIC_COMPOSITOR_NODES = frozenset({
    'CompositorNodeComposite', 'CompositorNodeViewer', 'CompositorNodeRLayers',
    'CompositorNodeImage', 'CompositorNodeRGB', 'CompositorNodeValue',
    'CompositorNodeMixRGB', 'CompositorNodeAlphaOver', 'CompositorNodeSetAlpha',
    'CompositorNodeMath', 'CompositorNodeMapRange', 'CompositorNodeMapValue',
    'CompositorNodeValToRGB', 'CompositorNodeRGBCurve', 'CompositorNodeCurveRGB',
    'CompositorNodeHueSat', 'CompositorNodeBrightContrast', 'CompositorNodeGamma',
    'CompositorNodeInvert', 'CompositorNodeColorBalance', 'CompositorNodeColorCorrection',
    'CompositorNodeExposure', 'CompositorNodeRGBToBW', 'CompositorNodeBlur',
    'CompositorNodeBilateralblur', 'CompositorNodeFilter', 'CompositorNodeGlare',
    'CompositorNodeDilateErode', 'CompositorNodeDespeckle', 'CompositorNodeDenoise',
    'CompositorNodeScale', 'CompositorNodeTranslate', 'CompositorNodeRotate',
    'CompositorNodeTransform', 'CompositorNodeCrop', 'CompositorNodeFlip',
    'CompositorNodeSeparateColor', 'CompositorNodeCombineColor',
    'CompositorNodeGroup', 'NodeGroupInput', 'NodeGroupOutput', 'NodeFrame', 'NodeReroute',
})
RENDERABLE_DATA_TYPES = frozenset({'MESH', 'CURVE', 'SURFACE', 'FONT', 'POINTCLOUD'})


def canonical_sha256(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def actor_object(obj):
    return (obj.name.startswith(('Astra.', 'Anchor.', 'Master.'))
            or 'drawing' in obj or 'art_actor_id' in obj)


def inspect_state_track(track, frame_range):
    """Validate full integer-frame coverage and identify identical-state runs.

    Optional object_names must be collected from the exact object snapshot that
    generated each state hash. Without it, the appearance scan uses ALL objects.
    Equal endpoints alone are deliberately insufficient.
    """
    first, last = map(int, frame_range)
    errors, rows = [], {}
    for row in track or []:
        frame = row.get('frame')
        if not isinstance(frame, int) or frame < first or frame > last:
            errors.append('out-of-range or invalid frame: ' + repr(frame)); continue
        if frame in rows:errors.append('duplicate frame: ' + str(frame))
        rows[frame] = row
        for key in ('camera_sha256', 'state_sha256'):
            if not HEX64.fullmatch(str(row.get(key, ''))):errors.append(f'invalid {key} at {frame}')
        if 'object_names' in row and not all(isinstance(x, str) for x in row['object_names']):
            errors.append('invalid object_names at ' + str(frame))
    missing = sorted(set(range(first, last + 1)) - set(rows))
    if missing:errors.append('missing frames: ' + ','.join(map(str, missing)))
    runs = []
    if not errors:
        start = first
        signature = lambda r:(r['camera_sha256'], r['state_sha256'])
        for frame in range(first + 1, last + 2):
            if frame == last + 1 or signature(rows[frame]) != signature(rows[start]):
                runs.append({'frames':[start, frame-1], 'frame_count':frame-start,
                             'camera_sha256':rows[start]['camera_sha256'],
                             'state_sha256':rows[start]['state_sha256']})
                start = frame
    scoped = bool(rows) and not errors and all('object_names' in r for r in rows.values())
    names = sorted({n for r in rows.values() for n in r.get('object_names', [])}) if scoped else None
    return {'complete':not errors, 'frame_range':[first,last], 'frame_count':len(rows),
            'errors':errors, 'contiguous_runs':runs, 'object_scope_complete':scoped,
            'object_names':names,
            'track_sha256':canonical_sha256([rows[k] for k in sorted(rows)]) if rows else None}


class _Audit:
    def __init__(self, bpy, scene, tracked_names):
        self.bpy, self.scene = bpy, scene
        self.tracked_names = set(tracked_names or [])
        self.unproven, self.covered, self.inventory = [], [], []
        self.counts, self.modifiers, self.nodes = Counter(), Counter(), Counter()
        self.seen, self.block_keys, self.external = set(), set(), []
        self.sequence_strips = []

    def once(self, kind, value):
        key = (kind, value.as_pointer())
        if key in self.seen:return False
        self.seen.add(key); self.counts[kind] += 1
        return True

    def block(self, code, owner, detail):
        row = {'code':code, 'owner':owner, 'detail':detail}
        key = canonical_sha256(row)
        if key not in self.block_keys:self.unproven.append(row); self.block_keys.add(key)

    def external_file(self, owner, value, role):
        if not value:return
        path = Path(self.bpy.path.abspath(value))
        row = {'owner':owner, 'role':role, 'path':str(path)}
        if not path.is_file():
            row['status'] = 'MISSING'; self.block('external_resource_unresolved', owner, row)
        else:
            h = hashlib.sha256()
            with path.open('rb') as stream:
                for block in iter(lambda:stream.read(1048576), b''):h.update(block)
            row.update(status='BYTE_HASHED_STATIC_RESOURCE', sha256=h.hexdigest(), bytes=path.stat().st_size)
        self.external.append(row)

    def library(self, value, owner):
        lib = getattr(value, 'library', None)
        if lib and self.once('linked_library', lib):self.external_file(owner, lib.filepath, 'linked_blend_library')

    def animation(self, value, owner, tracked=frozenset()):
        ad = getattr(value, 'animation_data', None)
        if not ad:return
        actions = []
        if ad.action:actions.append(ad.action)
        def nla_action(strip):
            if strip.action:actions.append(strip.action)
            if strip.type == 'META':
                try:children = list(strip.strips)
                except Exception:
                    self.block('nla_meta_channels_unreadable', owner, strip.name); return
                for child in children:nla_action(child)
            elif not strip.action and strip.type not in ('TRANSITION', 'SOUND'):
                self.block('unsupported_nla_strip', owner, {'name':strip.name,'type':strip.type})
        for track in ad.nla_tracks:
            for strip in track.strips:nla_action(strip)
        for action in {a.as_pointer():a for a in actions}.values():
            if getattr(action, 'layers', ()):
                self.block('layered_action_api_not_audited', owner, action.name)
            try:curves = list(action.fcurves)
            except Exception as exc:
                self.block('action_channels_unreadable', owner, {'action':action.name,'error':type(exc).__name__}); continue
            for curve in curves:
                self.counts['fcurves'] += 1
                item = {'owner':owner,'action':action.name,'path':curve.data_path,'index':curve.array_index,
                        'curve_modifiers':[m.type for m in curve.modifiers]}
                if curve.data_path in tracked:
                    item['coverage'] = 'complete camera/object state track required'; self.covered.append(item)
                elif curve.data_path == 'hide_viewport' and isinstance(value, self.bpy.types.Object):
                    item['coverage'] = 'viewport-only channel has no render effect'; self.covered.append(item)
                else:self.block('untracked_appearance_animation', owner, item)
        for curve in ad.drivers:
            self.counts['drivers'] += 1
            driver = curve.driver
            item = {'owner':owner,'path':curve.data_path,'index':curve.array_index,
                    'type':driver.type,'expression':driver.expression if driver.type == 'SCRIPTED' else None}
            simple = driver.type != 'SCRIPTED' or bool(getattr(driver, 'is_simple_expression', False))
            if curve.data_path in tracked and simple:
                item['coverage'] = 'evaluated tracked channel; complete state track required'; self.covered.append(item)
            else:self.block('untracked_or_executable_driver', owner, item)

    def image(self, image, owner):
        if not self.once('images', image):return
        self.library(image, owner); self.animation(image, 'image:' + image.name)
        row = {'kind':'image','name':image.name,'source':image.source,'packed':bool(image.packed_file),
               'dirty':bool(image.is_dirty), 'path':image.filepath}
        self.inventory.append(row)
        if image.source in ('MOVIE', 'SEQUENCE', 'VIEWER'):
            self.block('time_dependent_image_source', owner, row)
        elif image.source not in ('FILE', 'GENERATED'):
            self.block('unsupported_image_source', owner, row)
        if image.is_dirty:self.block('image_pixels_modified_in_memory', owner, image.name)
        if image.source == 'FILE':
            if image.packed_file:
                row['payload_identity'] = 'packed in immutable input scene; no time source'
                row['packed_bytes'] = image.packed_file.size
            else:self.external_file(owner, image.filepath, 'static_image')

    def object_reference(self, obj, owner):
        if actor_object(obj):
            self.block('background_depends_on_actor', owner, obj.name); return
        # Hidden modifier/texture-coordinate helpers are absent from the worker's
        # state hash. Their animation cannot inherit the usual tracked exemption.
        if obj.name not in self.tracked_names:
            ad = getattr(obj, 'animation_data', None)
            if ad and (ad.action or ad.drivers or ad.nla_tracks):
                self.block('animated_reference_outside_state_scope', owner, obj.name)
            if obj.constraints:self.block('constrained_reference_outside_state_scope', owner, obj.name)
        self.object(obj)

    def pointers(self, value, owner):
        for prop in value.bl_rna.properties:
            if prop.type != 'POINTER' or prop.identifier in ('rna_type', 'id_data'):continue
            try:ref = getattr(value, prop.identifier)
            except Exception:
                self.block('pointer_unreadable', owner, prop.identifier); continue
            if isinstance(ref, self.bpy.types.Object):self.object_reference(ref, owner + '.' + prop.identifier)
            elif isinstance(ref, self.bpy.types.Collection):
                self.collection(ref)
                for obj in ref.all_objects:self.object_reference(obj, owner + '.' + prop.identifier)
            elif isinstance(ref, self.bpy.types.Image):self.image(ref, owner)
            elif isinstance(ref, self.bpy.types.Texture):
                self.animation(ref, 'texture:' + ref.name)
                self.block('legacy_texture_semantics_not_audited', owner, {'name':ref.name,'type':ref.type})
            elif isinstance(ref, self.bpy.types.CacheFile):self.block('cache_file_dependency', owner, ref.name)
            elif isinstance(ref, self.bpy.types.MovieClip):self.block('movie_clip_dependency', owner, ref.name)
            elif isinstance(ref, self.bpy.types.Scene) and ref != self.scene:
                self.block('foreign_scene_dependency', owner, ref.name)

    def node_tree(self, tree, owner):
        if tree is None or not self.once('node_trees', tree):return
        self.library(tree, owner); self.animation(tree, 'node_tree:' + tree.name)
        allowed = STATIC_SHADER_NODES if tree.bl_idname == 'ShaderNodeTree' else (
            STATIC_COMPOSITOR_NODES if tree.bl_idname == 'CompositorNodeTree' else frozenset())
        if not allowed:self.block('unsupported_node_tree', owner, {'name':tree.name,'type':tree.bl_idname})
        for node in tree.nodes:
            self.nodes[node.bl_idname] += 1
            name = f'{owner}/{tree.name}/{node.name}'
            if node.bl_idname not in allowed:self.block('unsupported_or_time_node', name, node.bl_idname)
            self.pointers(node, name)
            image_user = getattr(node, 'image_user', None)
            if image_user and image_user.use_auto_refresh:
                self.block('image_auto_refresh', name, 'may refresh pixels as scene time changes')
            child = getattr(node, 'node_tree', None)
            if child:self.node_tree(child, name)

    def material(self, material):
        if material is None or not self.once('materials', material):return
        owner = 'material:' + material.name
        self.library(material, owner); self.animation(material, owner)
        if material.use_nodes:self.node_tree(material.node_tree, owner)

    def data(self, obj):
        data = obj.data
        if data is None or not self.once('object_data', data):return
        owner = f'{obj.type.lower()}:{data.name}'
        self.library(data, owner)
        tracked = CAMERA_TRACKED if obj.type == 'CAMERA' else LIGHT_TRACKED if obj.type == 'LIGHT' else frozenset()
        self.animation(data, owner, tracked)
        shape_keys = getattr(data, 'shape_keys', None)
        if shape_keys:
            self.counts['shape_keys'] += 1
            self.animation(shape_keys, 'shape_keys:' + shape_keys.name)
        if obj.type in ('CURVE', 'SURFACE', 'FONT'):
            self.pointers(data, owner)  # Includes hidden bevel/taper object dependencies.
        if obj.type == 'MESH':
            self.counts['meshes'] += 1
            self.inventory.append({'kind':'mesh','name':data.name,'vertices':len(data.vertices),
                                   'polygons':len(data.polygons),'shape_keys':bool(data.shape_keys)})
            if data.texco_mesh:
                self.block('mesh_texture_coordinate_reference_not_audited', owner, data.texco_mesh.name)
            if data.is_editmode:self.block('mesh_in_edit_mode', owner, 'unflushed edit mesh is outside immutable scene data')
        elif obj.type == 'VOLUME':
            if getattr(data, 'is_sequence', False):self.block('volume_sequence', owner, data.filepath)
            else:self.external_file(owner, data.filepath, 'static_volume')
        elif obj.type not in RENDERABLE_DATA_TYPES | {'LIGHT', 'CAMERA', 'ARMATURE', 'LATTICE'}:
            self.block('unsupported_object_data_type', owner, obj.type)
        if obj.type in ('LIGHT',) and getattr(data, 'use_nodes', False):self.node_tree(data.node_tree, owner)
        if obj.type == 'CAMERA' and data.dof.use_dof and data.dof.focus_object:
            self.object_reference(data.dof.focus_object, owner + '.dof')
        if obj.type == 'FONT':
            for key in ('font','font_bold','font_italic','font_bold_italic'):
                font = getattr(data, key, None)
                if font and self.once('fonts', font):
                    if font.filepath not in ('<builtin>', '') and not font.packed_file:
                        self.external_file(owner, font.filepath, 'static_font')
        for material in getattr(data, 'materials', ()):self.material(material)

    def object(self, obj):
        if not self.once('objects', obj):return
        owner = 'object:' + obj.name
        if actor_object(obj):
            self.block('actor_present_in_background_scope', owner, 'actor removal must cover all light paths'); return
        self.library(obj, owner); self.animation(obj, owner, OBJECT_TRACKED)
        self.data(obj)
        for slot in obj.material_slots:self.material(slot.material)
        if obj.instance_type != 'NONE':
            self.block('instanced_geometry_scope_not_audited', owner, obj.instance_type)
        if obj.particle_systems:
            self.block('particle_system', owner, [{'name':p.name,'type':p.settings.type} for p in obj.particle_systems])
        if obj.rigid_body and obj.rigid_body.type != 'PASSIVE':
            self.block('rigid_body_simulation', owner, obj.rigid_body.type)
        for modifier in obj.modifiers:
            self.modifiers[modifier.type] += 1
            name = owner + '/modifier:' + modifier.name
            if not modifier.show_render:continue
            if modifier.type in TIME_MODIFIERS:
                self.block('time_dependent_modifier', name, modifier.type)
            elif modifier.type not in STATIC_MODIFIERS:
                self.block('modifier_semantics_not_audited', name, modifier.type)
            self.pointers(modifier, name)
            if modifier.type == 'NODES':self.node_tree(modifier.node_group, name)

    def collection(self, collection):
        if not self.once('collections', collection):return
        self.animation(collection, 'collection:' + collection.name)
        for child in collection.children:self.collection(child)

    def sequencer(self, frame_range):
        editor = self.scene.sequence_editor
        if not editor or not self.scene.render.use_sequencer:return
        try:strips = list(editor.sequences_all)
        except Exception as exc:
            self.block('sequence_api_not_audited', 'scene', type(exc).__name__); return
        first, last = frame_range
        for strip in strips:
            row = {'name':strip.name,'type':strip.type,'mute':bool(strip.mute),
                   'frames_half_open':[strip.frame_final_start,strip.frame_final_end]}
            if strip.type == 'SOUND':row['coverage'] = 'audio-only; no pixel output'
            elif strip.type == 'META':row['coverage'] = 'container; all nested strips inspected separately'
            elif strip.mute:row['coverage'] = 'muted; any animation of strip properties is separately blocked'
            elif strip.frame_final_end <= first or strip.frame_final_start > last:
                row['coverage'] = 'outside audited frame range'
            else:self.block('visual_sequence_strip', 'sequencer:' + strip.name, row)
            self.sequence_strips.append(row)


def audit_background_appearance(scene, *, frame_range=None, state_track=None,
                                source_scene_sha256=None, source_commit=None,
                                source_scripts_disabled=False):
    """Return a read-only, conservative static-appearance dependency audit.

    `state_track` must cover EVERY integer frame. Its optional object_names field
    narrows inspection to the union of render-enabled objects actually tracked.
    Additional dependencies are still followed. No missing/unsupported dependency
    can yield a hold candidate. Native plate/compositing acceptance stays separate.
    """
    import bpy
    span = list(frame_range or (scene.frame_start, scene.frame_end))
    if len(span) != 2 or int(span[0]) > int(span[1]):raise ValueError('invalid frame_range')
    track = inspect_state_track(state_track, span)
    scope = track['object_names'] if track['object_scope_complete'] else None
    # If no complete object-name track exists, all renderable scene IDs are
    # audited, including hidden helpers; no invisible-object assumption is made.
    tracked_names = scope if scope is not None else [o.name for o in scene.objects if not o.hide_render]
    audit = _Audit(bpy, scene, tracked_names)
    if not source_scripts_disabled:
        audit.block('file_autoexecution_not_disabled', 'scene', 'caller must load with use_scripts=False')
    if not source_scene_sha256 or not HEX64.fullmatch(source_scene_sha256):
        audit.block('immutable_scene_identity_missing', 'scene', 'exact original .blend SHA-256 is required')
    audit.animation(scene, 'scene:' + scene.name)
    audit.collection(scene.collection)
    objects = list(scene.objects) if scope is None else []
    if scope is not None:
        for name in scope:
            obj = scene.objects.get(name)
            if obj is None:audit.block('tracked_object_unresolved', 'scene', name)
            else:objects.append(obj)
    if scene.camera and scene.camera not in objects:objects.append(scene.camera)
    for obj in objects:audit.object(obj)
    if scene.world:
        audit.library(scene.world, 'world:' + scene.world.name)
        audit.animation(scene.world, 'world:' + scene.world.name)
        if scene.world.use_nodes:audit.node_tree(scene.world.node_tree, 'world:' + scene.world.name)
    if scene.use_nodes:audit.node_tree(scene.node_tree, 'scene_compositor')
    audit.sequencer(span)
    if scene.render.engine != 'CYCLES':
        audit.block('render_engine_not_audited', 'scene', scene.render.engine)
    if getattr(scene.render, 'use_motion_blur', False):
        audit.block('motion_blur_requires_subframe_evidence', 'scene', 'integer-frame transform hashes are insufficient')
    if getattr(scene.cycles, 'use_animated_seed', False):
        audit.block('animated_render_seed', 'scene', 'noise changes independently of scene state hashes')
    if getattr(scene.render, 'use_freestyle', False):
        audit.block('freestyle_line_data_not_audited', 'scene', 'line styles have independent appearance/animation data')
    handlers = {}
    for key in ('frame_change_pre','frame_change_post','depsgraph_update_pre','depsgraph_update_post',
                'render_pre','render_post','render_init','render_complete','render_write'):
        names = [getattr(fn,'__module__','?') + '.' + getattr(fn,'__qualname__',getattr(fn,'__name__','?'))
                 for fn in getattr(bpy.app.handlers, key)]
        handlers[key] = names
        if names:audit.block('executable_callback', 'handlers.' + key, names)
    no_untracked = not audit.unproven
    eligible_runs = [dict(run, status='METADATA_ELIGIBLE_NATIVE_PLATE_REVIEW_REQUIRED')
                     for run in track['contiguous_runs'] if run['frame_count'] > 1] if no_untracked and track['complete'] else []
    helper_sha = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    result = {
        'schema':SCHEMA, 'version':VERSION, 'helper_sha256':helper_sha,
        'scene':scene.name, 'frame_range':list(map(int,span)), 'inspected_frame':scene.frame_current,
        'blender_version':bpy.app.version_string, 'source_scene_sha256':source_scene_sha256,
        'source_commit':source_commit, 'source_scripts_disabled':bool(source_scripts_disabled),
        'render_context':{'engine':scene.render.engine, 'motion_blur':bool(getattr(scene.render,'use_motion_blur',False)),
                          'animated_seed':bool(getattr(scene.cycles,'use_animated_seed',False)),
                          'seed':getattr(scene.cycles,'seed',None), 'time_limit':getattr(scene.cycles,'time_limit',None),
                          'freestyle':bool(getattr(scene.render,'use_freestyle',False))},
        'scope':{'object_selection':'complete state-track union' if scope is not None else 'all scene objects',
                 'root_objects':len(objects), 'dependency_closure_objects':audit.counts['objects'],
                 'ordinary_animation_policy':'matrix/render-visibility, camera projection and light energy/color are delegated to the complete state track'},
        'appearance_dependency_status':'NO_UNTRACKED_TIME_DEPENDENCIES_FOUND' if no_untracked else 'UNPROVEN',
        'counts':dict(audit.counts), 'modifier_types':dict(audit.modifiers), 'node_types':dict(audit.nodes),
        'externally_tracked_animation':audit.covered, 'unproven':audit.unproven,
        'external_resources':audit.external, 'inventory':audit.inventory, 'handlers':handlers,
        'sequencer_strips':audit.sequence_strips,
        'state_track':track, 'metadata_hold_candidates':eligible_runs,
        'held_background_certified':False,
        'native_visual_approval':'NOT_PERFORMED_BY_METADATA_AUDIT',
        'actor_composite_equivalence':'NOT_ASSESSED: foreground occlusion, cast shadows, reflections, transmission and indirect light need separate native evidence',
        'limitations':['Call after every environment mutation and bind the report to the exact source/scene hashes',
                       'Only complete integer-frame state tracks are supported; motion blur is blocked',
                       'No local rendering or image inspection is performed; a metadata candidate is not artistic approval'],
    }
    result['evidence_sha256'] = canonical_sha256(result)
    return result
