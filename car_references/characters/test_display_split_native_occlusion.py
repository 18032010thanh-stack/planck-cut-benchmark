"""Run with Blender --background --factory-startup --python-exit-code 1.

This constructs a native geometry fixture, never a source actor or a GitHub
producer identity. No beauty render is needed to test the strict admission.
"""
from pathlib import Path
import sys


def main():
    import json
    import tempfile
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from car_references.characters import display_split_r01 as split
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.render.resolution_x = 720
    scene.render.resolution_y = 1280
    scene.render.resolution_percentage = 100
    scene.frame_set(226)
    bpy.ops.object.camera_add(location=(0, 0, 10))
    scene.camera = bpy.context.object
    scene.camera.data.type = 'PERSP'
    curve = bpy.data.curves.new('Native bounded Bezier fixture', 'CURVE')
    curve.dimensions = '3D'
    curve.resolution_u = 16
    curve.render_resolution_u = 24
    curve.bevel_depth = .03
    curve.bevel_resolution = 3
    spline = curve.splines.new('BEZIER')
    spline.bezier_points.add(2)
    for point, co in zip(spline.bezier_points, [(-.35, -.45, 0), (0, .45, 0), (.35, -.45, 0)]):
        point.co = co
        point.handle_left_type = point.handle_right_type = 'AUTO'
    spline.use_cyclic_u = True
    actor = bpy.data.objects.new('Native fixture curve, no source drawing', curve)
    scene.collection.objects.link(actor)
    glass = bpy.data.materials.new('Unconditionally unsupported real glass')
    glass.use_nodes = True
    glass.node_tree.nodes.clear()
    shader = glass.node_tree.nodes.new('ShaderNodeBsdfGlass')
    output = glass.node_tree.nodes.new('ShaderNodeOutputMaterial')
    glass.node_tree.links.new(shader.outputs[0], output.inputs['Surface'])
    vertices, faces = [], []
    for left, right in [(-2., -1.5), (1.5, 2.)]:
        start = len(vertices)
        vertices.extend([(left, -.5, 3), (right, -.5, 3), (right, .5, 3), (left, .5, 3)])
        faces.append(tuple(range(start, start + 4)))
    mesh = bpy.data.meshes.new('Separated actual glass surfaces')
    mesh.from_pydata(vertices, [], faces)
    obj = bpy.data.objects.new('Arbitrary combined glass mesh', mesh)
    scene.collection.objects.link(obj)
    mesh.materials.append(glass)
    bpy.context.view_layer.update()
    directory = Path(tempfile.mkdtemp(prefix='car_display_split_occlusion_'))
    before = split.native_state(scene)
    _, accepted = split.transmission_preflight(scene, [actor], [obj], directory / 'accepted.json')
    assert split.native_state(scene) == before
    bounds = accepted['actor_bounds']
    assert split.unsupported_can_occlude(split.projected_bounds(scene, [obj], {0}), bounds)
    assert accepted['unsupported_materials'][0]['proof']['selected_triangles'] == 4
    assert accepted['unsupported_materials'][0]['proof']['unresolved_triangles'] == 0

    # The analytic envelope contains native tessellations at both resolutions.
    for resolution in (16, 24):
        curve.resolution_u = resolution
        bpy.context.view_layer.update()
        evaluated = actor.evaluated_get(bpy.context.evaluated_depsgraph_get())
        evaluated_mesh = evaluated.to_mesh()
        try:
            for vertex in evaluated_mesh.vertices:
                x, y, z = world_to_camera_view(scene, scene.camera, evaluated.matrix_world @ vertex.co)
                assert bounds['left'] - 1e-6 <= x <= bounds['right'] + 1e-6
                assert bounds['bottom'] - 1e-6 <= y <= bounds['top'] + 1e-6
                assert bounds['near'] - 1e-6 <= z <= bounds['far'] + 1e-6
        finally:
            evaluated.to_mesh_clear()
    curve.resolution_u = 16

    def rejected(label):
        bpy.context.view_layer.update()
        state = split.native_state(scene)
        path = directory / (label + '.json')
        try:
            split.transmission_preflight(scene, [actor], [obj], path)
        except RuntimeError as error:
            assert 'No transmission contract' in str(error)
        else:
            raise AssertionError('Unproved native condition was accepted: ' + label)
        assert split.native_state(scene) == state
        report = json.loads(path.read_text())
        assert report['status'] == 'REJECTED_BEFORE_NATIVE_BEAUTY'
        return report

    # Add a genuine foreground quad across the actor, in the very same mesh.
    original_vertices, original_faces = list(vertices), list(faces)
    vertices.extend([(-.6, -.7, 2), (.6, -.7, 2), (.6, .7, 2), (-.6, .7, 2)])
    faces.append((8, 9, 10, 11))
    mesh.clear_geometry()
    mesh.from_pydata(vertices, [], faces)
    failed = rejected('real_foreground_glass')
    assert failed['unsupported_materials'][0]['proof']['unresolved_triangles'] > 0
    mesh.clear_geometry()
    mesh.from_pydata(original_vertices, [], original_faces)
    scene.camera.data.dof.use_dof = True
    rejected('dof_has_no_static_projection_proof')
    scene.camera.data.dof.use_dof = False
    scene.render.use_motion_blur = True
    rejected('motion_has_no_static_projection_proof')
    scene.render.use_motion_blur = False
    modifier = obj.modifiers.new('Render-only displacement cannot use viewport evidence', 'DISPLACE')
    modifier.show_viewport = False
    rejected('render_only_modifier')
    obj.modifiers.remove(modifier)
    value = glass.node_tree.nodes.new('ShaderNodeValue')
    glass.node_tree.links.new(value.outputs[0], output.inputs['Displacement'])
    rejected('shader_displacement')
    glass.node_tree.nodes.remove(value)
    collection = bpy.data.collections.new('Real duplicated geometry fixture')
    collection.objects.link(obj)
    instance = bpy.data.objects.new('Actual collection instance', None)
    instance.instance_type = 'COLLECTION'
    instance.instance_collection = collection
    scene.collection.objects.link(instance)
    rejected('actual_collection_instance')
    bpy.data.objects.remove(instance, do_unlink=True)
    bpy.data.collections.remove(collection)
    bpy.context.view_layer.update()
    split.transmission_preflight(scene, [actor], [obj])
    result = {'status': 'NATIVE_OCCLUSION_FIXTURE_PASSED', 'module_sha256': split.sha(split.__file__),
              'execution_environment': 'CLOUD_BLENDER_NATIVE_TEST', 'native_beauty_renders': 0,
              'disconnected_glass_false_positive_proved': True, 'real_foreground_glass_rejected': True,
              'viewport_and_render_curve_resolutions_bounded': [16, 24],
              'unproved_dof_motion_modifier_displacement_and_instance_rejected': True,
              'failed_proofs_persisted': True, 'source_visual_qa_claimed': False}
    (directory / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    print('DISPLAY_SPLIT_NATIVE_OCCLUSION_RESULT', json.dumps(dict(result, evidence_directory=str(directory))))


if __name__ == '__main__':
    main()
