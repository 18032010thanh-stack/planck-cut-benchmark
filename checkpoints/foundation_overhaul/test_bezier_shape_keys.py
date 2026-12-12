"""Minimal native Blender 4.3 curve shape-key serialization proof; no render."""
import bpy, json, sys
from pathlib import Path

OUT = Path(__file__).resolve().parent / 'bezier_shape_key_probe'
OUT.mkdir(exist_ok=True)
mode = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'create'

def point_data(p):
    return {k: list(getattr(p, k)) for k in ('co', 'handle_left', 'handle_right')}

def evaluated_signature(obj, frame):
    bpy.context.scene.frame_set(frame)
    deps = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(deps)
    mesh = ev.to_mesh()
    result = {'frame': frame, 'value': obj.data.shape_keys.key_blocks['Expression'].value,
              'vertices': len(mesh.vertices),
              'bounds': [[min(v.co[i] for v in mesh.vertices), max(v.co[i] for v in mesh.vertices)] for i in range(3)]}
    ev.to_mesh_clear()
    return result

if mode == 'create':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    curve = bpy.data.curves.new('Editable_Bezier_Artwork', 'CURVE')
    curve.dimensions = '2D'
    curve.fill_mode = 'BOTH'
    curve.resolution_u = 12
    spline = curve.splines.new('BEZIER')
    spline.bezier_points.add(3)
    spline.use_cyclic_u = True
    for point, xyz in zip(spline.bezier_points, ((-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0))):
        point.co = xyz
        point.handle_left_type = point.handle_right_type = 'FREE'
        point.handle_left = (xyz[0]-.2, xyz[1]-.1, 0)
        point.handle_right = (xyz[0]+.2, xyz[1]+.1, 0)
    obj = bpy.data.objects.new('Artwork', curve)
    bpy.context.collection.objects.link(obj)
    obj.shape_key_add(name='Basis', from_mix=False)
    key = obj.shape_key_add(name='Expression', from_mix=False)
    # Both control points and individual handles are deliberately different.
    key.data[2].co.x += .4
    key.data[2].co.y += .8
    key.data[2].handle_left.x += .15
    key.data[2].handle_left.y += .6
    key.data[2].handle_right.x += .7
    key.data[2].handle_right.y += .9
    for frame, value in ((1,0.0),(12,1.0),(24,0.0)):
        key.value = value
        key.keyframe_insert(data_path='value', frame=frame)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, 24
    result = {'blender': bpy.app.version_string, 'curve_type': obj.type,
              'dimensions': curve.dimensions, 'point_rna_type': key.data[2].bl_rna.identifier,
              'basis_points': [point_data(p) for p in curve.shape_keys.key_blocks['Basis'].data],
              'expression_points': [point_data(p) for p in key.data],
              'samples': [evaluated_signature(obj, f) for f in (1,6,12,18,24)],
              'animation_paths': [fc.data_path for fc in curve.shape_keys.animation_data.action.fcurves],
              'native_editable_geometry': True, 'rendered': False}
    (OUT / 'expected.json').write_text(json.dumps(result, indent=2))
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'BEZIER_SHAPE_KEY_NATIVE.blend'), compress=True)
else:
    expected = json.loads((OUT / 'expected.json').read_text())
    obj = bpy.data.objects['Artwork']
    curve = obj.data
    key = curve.shape_keys.key_blocks['Expression']
    actual = {'basis_points': [point_data(p) for p in curve.shape_keys.key_blocks['Basis'].data],
              'expression_points': [point_data(p) for p in key.data],
              'samples': [evaluated_signature(obj, f) for f in (1,6,12,18,24)]}
    checks = {k: actual[k] == expected[k] for k in actual}
    checks['autoexec_disabled'] = not bpy.context.preferences.filepaths.use_scripts_auto_execute
    checks['real_deformation'] = actual['samples'][0]['bounds'] != actual['samples'][2]['bounds']
    checks['editable_spline_retained'] = curve.splines[0].type == 'BEZIER' and len(curve.splines[0].bezier_points) == 4
    checks['keyframe_count'] = sum(len(fc.keyframe_points) for fc in curve.shape_keys.animation_data.action.fcurves) == 3
    report = {'blender': bpy.app.version_string, 'status': 'PASS' if all(checks.values()) else 'FAIL',
              'checks': checks, 'samples': actual['samples'],
              'api': {'object_method': 'Object.shape_key_add(name, from_mix=False)',
                      'key_block': 'Object.data.shape_keys.key_blocks[name]',
                      'point_rna_type': key.data[2].bl_rna.identifier,
                      'editable_properties': ['co', 'handle_left', 'handle_right'],
                      'animation': 'ShapeKey.value.keyframe_insert(data_path="value", frame=...)'},
              'limitations': ['Spline/Bezier point topology and order must stay consistent across keys.',
                              'Key blocks store positions and handles; handle types remain spline-point properties.',
                              'A separate curve object needs its own key blocks unless curve datablock is intentionally shared.',
                              'This verifies native data serialization/deformation only; no art or visual quality claim.'],
              'no_builder_execution': True, 'no_render': True}
    (OUT / 'BEZIER_SHAPE_KEY_AUDIT.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report))
    assert all(checks.values()), checks
