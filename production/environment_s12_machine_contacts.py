"""Bounded S12 machine proportions for physically valid held work contacts.

The existing engine and window-machine assemblies are reused.  A single static
calibration applies for each assembly's entire existing visible interval; no
camera, actor, material, cleanup cut, or unrelated apparatus is moved.  The
calibration remains a candidate until native canary images have been reviewed.
"""
VERSION = 's12-machine-contact-layout-01-candidate'
ENGINE = 'V4 cleanup control engine'
CABINET = 'V4 observed cleanup window_equipment'
ENGINE_DELTA_XY = (-.028, .405)
ENGINE_YAW_DELTA = .0344
ENGINE_PROFILE = (1.1635, .6451, 1.2633)
ENGINE_BASE_Z = .00573909655213356
CABINET_CENTER_XY = (2.46, 7.92)
CABINET_XY = .44
CABINET_DELTA_XY = (.08, -.10)
CABINET_LOWER_Z = .82
LOWER_CASTINGS = (
    'R03 window machine cast lower cabinet',
    'R03 window machine low plinth',
    'R03 window machine stepped casting lid',
)
ROUND_DRIVE_PARTS = (
    'R03 window machine drive casing band',
    'R03 window machine drive casing band.001',
    'R03 window machine low drive casing',
    'R03 window machine shaft collar',
)
SIDE_RAILS = ('R03 window machine upright side rail',
              'R03 window machine upright side rail.001')


def _require(ok, why):
    if not ok:
        raise ValueError(why)


def _world_affine(ob, matrix):
    """Apply a component profile without silently losing matrix shear."""
    from mathutils import Matrix
    wanted = matrix @ ob.matrix_world
    parent = (ob.parent.matrix_world @ ob.matrix_parent_inverse
              if ob.parent else Matrix.Identity(4))
    local = parent.inverted() @ wanted
    position, rotation, scale = local.decompose()
    rebuilt = Matrix.LocRotScale(position, rotation, scale)
    _require(max(abs(local[i][j]-rebuilt[i][j])
                 for i in range(4) for j in range(4)) < 5e-6,
             'Machine profile would introduce undeclared component shear')
    ob.location = position
    ob.rotation_euler = rotation.to_euler(ob.rotation_mode)
    ob.scale = scale
    ob.update_tag(refresh={'OBJECT'})


def prepare_s12_machine_contacts(scene, scene_id):
    if scene_id != 'S12':
        return None
    import bpy
    from mathutils import Matrix
    revision = scene.get('master_s12_machine_contacts_revision')
    _require(revision in (None, VERSION), 'Unexpected S12 machine calibration')
    if revision == VERSION:
        return {'version': VERSION, 'already_prepared': True}
    engine, cabinet = scene.objects[ENGINE], scene.objects[CABINET]
    _require(engine.parent is None and cabinet.parent is None,
             'Expected original top-level machine assemblies')
    for root in (engine, cabinet):
        _require(not root.constraints and root.animation_data and
                 not root.animation_data.drivers,
                 'Unexpected machine driver or constraint')
        _require({c.data_path for c in root.animation_data.action.fcurves}
                 <= {'hide_render', 'hide_viewport'},
                 'A static machine calibration cannot replace moving machinery')
    _require(max(abs(engine.location[i]-v) for i, v in enumerate(
                 (2.3540000915527344, 6.800000190734863, -.13699999451637268))) < 1e-5
             and max(abs(v-.7929949760437012) for v in engine.scale) < 1e-5
             and abs(engine.rotation_euler.z+.055) < 1e-6,
             'Unexpected native engine baseline')
    _require(max(abs(cabinet.location[i]-v) for i, v in enumerate(
                 (2.609600067138672, 8.176750183105469, .02500000037252903))) < 1e-5,
             'Unexpected native window-machine baseline')
    parts = [scene.objects[name] for name in
             (*LOWER_CASTINGS, *ROUND_DRIVE_PARTS, *SIDE_RAILS)]
    _require(all(ob.parent == cabinet and ob.type == 'MESH' and
                 not ob.constraints and
                 (not ob.animation_data or
                  (not ob.animation_data.drivers and
                   (not ob.animation_data.action or
                    {c.data_path for c in ob.animation_data.action.fcurves}
                    <= {'hide_render', 'hide_viewport'}))) for ob in parts),
             'Unexpected window-machine component ownership/motion')
    before = {o.name: [list(r) for r in o.matrix_world]
              for root in (engine, cabinet)
              for o in (root, *root.children_recursive)}
    # Dimensions derive from the source-visible complete engine at312, not
    # from hiding the actor: bbox estimate386,489--512,604 at540x960, +-5px.
    # The rearward depth and narrower fore-aft profile leave a real aisle for
    # the fixed folded knees and a real gap to the adjacent window apparatus.
    engine.location.x += ENGINE_DELTA_XY[0]
    engine.location.y += ENGINE_DELTA_XY[1]
    engine.location.z = ((engine.location.z-ENGINE_BASE_Z)*ENGINE_PROFILE[2])
    engine.rotation_euler.z += ENGINE_YAW_DELTA
    engine.scale = [engine.scale[i]*ENGINE_PROFILE[i] for i in range(3)]
    # Reuse the existing tall machine, reducing the broad native cabinet
    # footprint to the observed compact pedestal.  Upper height stays fixed.
    for i in (0, 1):
        cabinet.location[i] = (CABINET_CENTER_XY[i] + CABINET_DELTA_XY[i] +
                               (cabinet.location[i]-CABINET_CENTER_XY[i])*CABINET_XY)
        cabinet.scale[i] *= CABINET_XY
    bpy.context.view_layer.update()
    lower = Matrix.Identity(4); lower[2][2] = CABINET_LOWER_Z
    for name in LOWER_CASTINGS:
        _world_affine(scene.objects[name], lower)
    # These small horizontal shafts/collars keep circular sections: shrink
    # height by the same factor as their already-calibrated horizontal axes.
    for name in ROUND_DRIVE_PARTS:
        ob = scene.objects[name]
        z = ob.matrix_world.translation.z
        matrix = Matrix.Identity(4)
        matrix[2][2] = CABINET_XY
        matrix[2][3] = z*(CABINET_LOWER_Z-CABINET_XY)
        _world_affine(ob, matrix)
    # The original upright rails still meet the lowered lid, with their top
    # ends and the entire upper apparatus unchanged in height.
    rail_bottom, rail_top = .7000000476837158, 2.3600001335144043
    new_bottom = .7250000834465027*CABINET_LOWER_Z
    stretch = (rail_top-new_bottom)/(rail_top-rail_bottom)
    rail = Matrix.Identity(4); rail[2][2] = stretch
    rail[2][3] = rail_top*(1-stretch)
    for name in SIDE_RAILS:
        _world_affine(scene.objects[name], rail)
    bpy.context.view_layer.update()
    scene['master_s12_machine_contacts_revision'] = VERSION
    scene['master_s12_machine_contacts_visual_gate'] = 'CANDIDATE_REQUIRES_NATIVE_QA'
    return {'version': VERSION, 'engine_root': ENGINE, 'cabinet_root': CABINET,
            'engine_profile_xyz': list(ENGINE_PROFILE),
            'engine_delta_xy': list(ENGINE_DELTA_XY),
            'engine_yaw_delta_rad': ENGINE_YAW_DELTA,
            'cabinet_horizontal_profile': CABINET_XY,
            'cabinet_lower_height_profile': CABINET_LOWER_Z,
            'engine_visible_interval': [263, 313],
            'cabinet_visible_interval': [263, 321],
            'original_cleanup_visibility_keys_preserved': True,
            'mesh_topology_materials_preserved': True,
            'before_world_matrices': before,
            'visual_gate': 'CANDIDATE_REQUIRES_NATIVE_QA'}
