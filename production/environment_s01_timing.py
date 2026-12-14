"""Measured one-frame opening hold; native geometry, never reference pixels."""
VERSION = 's01-house-pop-hold-02-candidate'


def prepare_s01_timing(scene, scene_id):
    if scene_id != 'S01':
        return None
    if scene.get('master_s01_timing') == VERSION:
        return {'version': VERSION, 'idempotent': True}
    root = scene.objects.get('V2 opening house 7')
    assert root is not None and root.type == 'EMPTY'
    assert len(root.children_recursive) == 170
    assert root.parent and root.parent.name == 'Opening native sequence S01'
    assert root.animation_data and root.animation_data.action
    assert not scene.render.use_motion_blur, 'Single-frame reuse requires the original sharp shutter.'
    curves = [f for f in root.animation_data.action.fcurves if f.data_path == 'scale']
    assert len(curves) == 3
    expected = (.78, .78, .25)
    for f in curves:
        k = [k for k in f.keyframe_points if abs(k.co.x - 2.) < 1e-6]
        assert len(k) == 1 and abs(k[0].co.y - expected[f.array_index]) < 1e-6
        assert k[0].interpolation == 'LINEAR'
    root.animation_data.action = root.animation_data.action.copy()
    root.animation_data.action.name = 'Master.S01.HousePopHold02'
    for f in root.animation_data.action.fcurves:
        if f.data_path == 'scale':
            for k in f.keyframe_points:
                if abs(k.co.x - 2.) < 1e-6:
                    k.co.y = .001
            f.update()
    scene['master_s01_timing'] = VERSION
    return {'version': VERSION, 'changed_integer_frames': [2],
            'root': root.name, 'house_descendants': 170,
            'source_measurement': 'Source frames 1 and 2 show the empty plot; frame 3 begins the house rise.',
            'preserved': 'All other integer-frame transforms, all mesh/material/camera/actor data.',
            'visual_gate': 'REQUIRES_NATIVE_F0002'}
