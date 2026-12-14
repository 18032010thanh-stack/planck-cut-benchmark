"""Bind existing Uphill objects after both environment and Dream Master gates.

The caller opens the actual frozen blend and calls scene.frame_set(f) first.
This helper only reads the saved bake and paired interaction metadata. It never
imports the environment constructors, calls evaluate/frame_set, creates actors,
or changes geometry, animation, camera, materials, selection, or scene settings.

The returned ctx is deliberately controls-only, suitable for snapshot_controls.
It is NOT a full build() ctx and must not be passed to scene.evaluate/bake_timeline.
Gate approval belongs to the caller; the unchanged timeline may legitimately
retain visual_status=NOT_REVIEWED inside a subsequently reviewed frozen master.
"""
import hashlib
import json
import math
from pathlib import Path
import re

ROOTS = {
    'hero': ('Mercedes190E.HERO', '+X'),
    'pickup': ('Gray pickup.SPEAKER_BED', '+X'),
    'skyline': ('Pink Skyline.R34', '-X'),
}
CAMERA = 'Uphill.Camera'
EDGES = ('sill', 'front', 'rear', 'top')
PEDALS = ('clutch', 'brake', 'accelerator')


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _specifications():
    """Only the exact constructor names required for the three actor vehicles."""
    objects = {name:('EMPTY', None) for name, side in ROOTS.values()}
    objects[CAMERA] = ('CAMERA', None)
    anchors, controls = {}, {}
    for vehicle, prefix in (('hero',''), ('pickup','Pickup.'), ('skyline','Skyline.')):
        root = ROOTS[vehicle][0]
        steering = prefix+'Steering.control'
        objects[steering] = ('EMPTY', root)
        controls[steering] = ('steering_control', root)
        for hand in ('left','right'):
            name = prefix+'Steering.'+hand+'.GripAnchor'
            objects[name] = ('EMPTY', steering)
            anchors[vehicle+'.steering.'+hand] = (name, steering, root, False)
        for role in ('driver','passenger'):
            seat_prefix = role.capitalize() if vehicle == 'hero' else prefix+role
            for key, suffix in (('seat','SeatAnchor'), ('back','BackAnchor')):
                name = seat_prefix+'.'+suffix
                objects[name] = ('EMPTY', root)
                anchors[vehicle+'.'+role+'.'+key] = (name, root, root, False)
        if vehicle != 'hero':
            for edge in EDGES:
                name = prefix+'DriverWindow.'+edge+'.Anchor'
                objects[name] = ('EMPTY', root)
                anchors[vehicle+'.driver_window.'+edge] = (name, root, root, False)
    root = ROOTS['hero'][0]
    objects['Gear.control'] = ('EMPTY', root)
    controls['Gear.control'] = ('gear_control', root)
    objects['Gear.GripAnchor'] = ('EMPTY', 'Gear.control')
    anchors['hero.gear.grip'] = ('Gear.GripAnchor', 'Gear.control', root, False)
    for pedal in PEDALS:
        name = 'Pedal.'+pedal
        objects[name] = ('EMPTY', root)
        controls[name] = ('pedal_control', root)
        objects[name+'.FootAnchor'] = ('EMPTY', name)
        anchors['hero.foot.'+pedal] = (name+'.FootAnchor', name, root, False)
    for role, side in (('driver','1'), ('passenger','-1')):
        pane = 'Hero.Glass Front side '+side
        objects[pane] = ('MESH', root)
        for edge in EDGES:
            anchors['hero.'+role+'_window.'+edge] = (pane, root, root, True)
    return objects, anchors, controls


def _file_sha(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024), b''):
            value.update(chunk)
    return value.hexdigest()


def _current_frame(scene):
    _require(1 <= scene.frame_current <= 454 and scene.frame_subframe == 0,
             'Caller must frame_set an integer baked frame 1..454')
    return int(scene.frame_current)


def bind_frozen_context(timeline_path):
    """Return existing object references; do not open or advance the scene.

    Accepts a renamed ENVIRONMENT_MASTER.blend because freeze preserves its
    bytes. The loaded file SHA must match timeline.scene.sha256. The caller
    separately supplies approval by invoking this only after both master gates.
    """
    import bpy
    document = json.loads(Path(timeline_path).read_text())
    scene = bpy.context.scene
    _require(document.get('schema') == 'uphill.interaction-timeline/v1'
             and document.get('actor_free') is True and scene.get('actor_free') is True,
             'Expected the paired actor-free environment and interaction timeline')
    _require(document['frame_count'] == 454 and document['fps'] == 24
             and (scene.frame_start,scene.frame_end) == (1,454), 'Wrong baked film range')
    _require(document['authoritative_transform_owner'] == 'uphill.scene.evaluate'
             and document['bake_owner'] == 'uphill.scene.bake_timeline', 'Unknown transform/bake owner')
    _require(document['coordinates']['units'] == 'metres'
             and document['coordinates']['vehicle_forward'] == '-Y', 'Unexpected coordinate convention')
    frame = _current_frame(scene)
    _require(bpy.data.filepath and Path(bpy.data.filepath).is_file(), 'Open the actual saved master first')
    _require(_file_sha(bpy.data.filepath) == document['scene']['sha256'], 'Loaded blend/timeline bytes are unpaired')
    specifications, anchor_specs, control_specs = _specifications()
    objects = {}
    for name, (kind,parent) in specifications.items():
        # Linked duplicate names and Blender's numeric duplicate suffixes both
        # fail. Queue clone names have explicit Queue prefixes and are unrelated.
        matches = [o for o in scene.objects if o.name == name
                   or re.fullmatch(re.escape(name)+r'\.\d{3,}', o.name)]
        _require(len(matches) == 1 and matches[0].name == name,
                 'Missing or duplicate required object: '+name)
        obj, metadata = matches[0], document['objects'].get(name)
        _require(metadata and obj.type == metadata['type'] == kind
                 and (obj.parent.name if obj.parent else None) == metadata['parent'] == parent,
                 'Object type/parent differs: '+name)
        objects[name] = obj
    for vehicle, (name,side) in ROOTS.items():
        record = document['vehicles'].get(vehicle)
        _require(record and record['object'] == name and record['parent'] is None
                 and record['driver_side'] == objects[name].get('driver_side') == side,
                 'Vehicle identity/side differs: '+vehicle)
    for name, (role,owner) in control_specs.items():
        _require(document['dynamic_objects'].get(name) == {'role':role,'owner':owner},
                 'Control role/owner differs: '+name)
    camera = objects[CAMERA]
    _require(scene.camera == camera and document['occlusion_basis']['camera'] == CAMERA,
             'The active archived camera differs; do not substitute or reframe it')
    _require(camera.animation_data and camera.animation_data.action, 'Expected the saved camera bake')
    samples = {}
    for key, (name,parent,owner,is_mesh_sample) in anchor_specs.items():
        record = document['anchors'].get(key)
        _require(record and (record['object'],record['parent'],record['owner']) == (name,parent,owner),
                 'Anchor object/parent/owner differs: '+key)
        point = tuple(record['object_local_sample'])
        _require(len(point) == 3 and all(isinstance(x,(int,float)) and math.isfinite(x) for x in point),
                 'Invalid anchor sample: '+key)
        _require(is_mesh_sample or point == (0,0,0), 'An Empty anchor must sample its origin: '+key)
        samples[key] = dict(object=objects[name], owner=objects[owner],
                            object_local_sample=point, basis=record['basis'])
    # A bounded same-frame consistency check catches a missing replay or changed
    # owner pose. No state is written, evaluated through source code, or repaired.
    record = document['frames'][frame-1]
    _require(record['frame'] == frame, 'Timeline frame indexing differs')
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for name in [*(value[0] for value in ROOTS.values()), *control_specs, CAMERA]:
        actual = [float(x) for row in objects[name].evaluated_get(depsgraph).matrix_world for x in row]
        expected = record['camera']['world_matrix'] if name == CAMERA else record['objects'][name]['world_matrix']
        _require(len(expected) == 16 and max(abs(a-b) for a,b in zip(actual,expected)) <= 2e-5,
                 'Loaded same-frame baked transform differs: '+name)
    _require(abs(camera.data.lens-record['camera']['lens_mm']) <= 1e-5, 'Loaded camera lens differs')

    def anchor(key):
        _require(samples[key]['object'].type == 'EMPTY', 'Mesh sample is not an Empty API target: '+key)
        return samples[key]['object']

    def cabin(vehicle, prefix):
        api = {'steering':objects[prefix+'Steering.control'],
               'steering_grips':{side:anchor(vehicle+'.steering.'+side) for side in ('left','right')}}
        for role in ('driver','passenger'):
            api[role] = {key:anchor(vehicle+'.'+role+'.'+key) for key in ('seat','back')}
        if vehicle != 'hero':
            api['driver_window'] = {edge:anchor(vehicle+'.driver_window.'+edge) for edge in EDGES}
        return api

    cars = {vehicle:objects[name] for vehicle,(name,side) in ROOTS.items()}
    cars['pickup_cabin'], cars['skyline_cabin'] = cabin('pickup','Pickup.'), cabin('skyline','Skyline.')
    hero = cabin('hero','')
    hero.update(gear=objects['Gear.control'], gear_grip=anchor('hero.gear.grip'),
                pedals={key:objects['Pedal.'+key] for key in PEDALS})
    return {'scene':scene, 'camera':camera, 'cars':cars, 'cabin':hero,
            'anchor_samples':samples,
            'archive_binding':{'scope':'controls-only; no scene.evaluate/bake_timeline',
                'source_commit':document['source_commit'], 'paired_scene_sha256':document['scene']['sha256'],
                'bound_frame':frame, 'timeline_file':str(Path(timeline_path).resolve()),
                'contact_status':'No actor contact, collision, visibility or master approval asserted'}}


def read_anchor(ctx, key):
    """Read an Empty OR pane sample at the caller's already-set current frame.

    In particular, hero.driver_window.* uses pane.matrix_world @ local_sample;
    using the pane object's origin would give the wrong target. Returned values
    are fresh numbers; they create no proxy object or hidden new Empty.
    """
    import bpy
    from mathutils import Vector
    _require(ctx['scene'] == bpy.context.scene, 'Use the active bound scene')
    frame = _current_frame(ctx['scene'])
    sample = ctx['anchor_samples'][key]
    obj, owner = sample['object'], sample['owner']
    depsgraph = bpy.context.evaluated_depsgraph_get()
    world = obj.evaluated_get(depsgraph).matrix_world @ Vector(sample['object_local_sample'])
    owner_matrix = owner.evaluated_get(depsgraph).matrix_world
    parent_matrix = obj.parent.evaluated_get(depsgraph).matrix_world
    return {'key':key, 'frame':frame, 'object':obj.name, 'parent':obj.parent.name,
            'owner':owner.name, 'basis':sample['basis'],
            'object_local_sample':list(sample['object_local_sample']), 'world':list(world),
            'owner_local':list(owner_matrix.inverted() @ world),
            'parent_local':list(parent_matrix.inverted() @ world),
            'contact_status':'Potential target only; no contact/visibility assertion'}
