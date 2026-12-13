"""Actual small hand props required by the reference, built only on GitHub.

S11 uses Poly Haven's Drill 01 by Fernando Quinn, CC0. The original glTF and
1K maps are SHA256-locked in the asset manifest/DRILL_SOURCE_RECORD.json.
F219/222/225/228/231/232 show a yellow/black cordless drill/driver held at the
upper near-side wheel arch. A central-lug impact-wrench action is not observed.
The gray ribbed cylinder is treated as the chuck; exact spindle contact and
hand articulation remain inferred until the actual character integration.
"""
from pathlib import Path
import hashlib
import json

import bpy
from mathutils import Matrix, Vector


DIRECTORY = Path(__file__).resolve().parents[1] / 'assets' / 'props' / 'drill_01'
SOURCE_URL = 'https://polyhaven.com/a/Drill_01'
LOCKS = {
    'Drill_01_1k.gltf': 'b162c83a8e35c869aef4f50e2cd80a750be248389e829f6cf9ced73ba094b9db',
    'Drill_01.bin': '0353e743c05051546945fd2d79e9c96bfad7ad387e0d47bc5d408d78ae7b9fe8',
    'textures/Drill_01_diff_1k.jpg': '2c1cfdc0d3e65ca490e0bd5cdc28173672bf68f9bb62278cc7094c9c5d6a7dcb',
    'textures/Drill_01_arm_1k.jpg': '974670d66a17cceebec08dcee5e4895684b519bcd2e4c8ea748a955fe1e41057',
    'textures/Drill_01_nor_gl_1k.jpg': '08d3efc87520243ad9ef031ec0d67369dac5aae2752f8db33988015cbb06e2eb',
}

# Actual source mesh measured after native glTF +Y-up -> Blender +Z-up.
# The drill points along local -X; these are actual chuck/handle landmarks.
SOURCE_TIP = Vector((-.128036886,.002623867,.15638505))
SOURCE_POINTS = {
    'drill_tip': SOURCE_TIP,
    'drill_grip': Vector((.020,.002623867,.079)),
    'drill_trigger': Vector((-.017,.002623867,.1085)),
    'drill_motor_rear': Vector((.0495,.002623867,.156)),
}
SOURCE_BOUNDS = ((-.128036886,-.023583882,-.002770580),
                 (.054843105,.028831609,.182291776))

# Ray intersection on the original near front-fender mesh, at y=-1.4,z=.72.
# Its actual fastener role is unknown; this is a candidate tip/work location.
CONTACT = (-.860380204,-1.4,.72)
UNIFORM_SCALE = 1.6574161182767277
ROTATION = ((-.14597135685026078,.8463369015712248,.512256002422727),
            (-.9709457790948851,-.02331309091116615,-.23816127697422684),
            (-.1896224064743418,-.5321375281174846,.8251502857855002))


def _anchor(name, position, parent):
    obj = bpy.data.objects.new('V01_S11_' + name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    obj.location = position
    obj.empty_display_type = 'PLAIN_AXES'
    obj.empty_display_size = .018
    obj.hide_render = True
    obj['object_id'] = name
    obj['reference_frame_start'] = 219
    obj['reference_frame_end'] = 232
    obj['coordinate_system'] = 'V01_S11_DRILL_ROOT; native source offset from chuck tip'
    obj['status'] = 'PROPOSED_PENDING_HAND_AND_CONTACT_QA'
    return obj


def build_s11_drill(frame, parent=None):
    """Return the real drill plus tip/grip locators for S11 only.

    Parent is the actual vehicle root, using nose -Y, near passenger side -X.
    The prop holds a fitted pose over this 14-frame memory. Hand-driven motion
    is deferred explicitly, rather than inventing drill/socket animation.
    """
    if not 219 <= frame <= 232:
        raise ValueError('The reference drill is confined to S11 F219-F232')
    for name, expected in LOCKS.items():
        path = DIRECTORY / name
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
            raise ValueError('Missing or altered locked Drill_01 source: ' + str(path))
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(DIRECTORY / 'Drill_01_1k.gltf'))
    imported = list(set(bpy.data.objects)-before)
    meshes = [obj for obj in imported if obj.type=='MESH']
    if len(meshes)!=1:
        raise RuntimeError('Unexpected original Drill_01 mesh structure')
    obj = meshes[0]
    obj.data.transform(obj.matrix_world)
    points = [v.co for v in obj.data.vertices]
    bounds = [[min(p[k] for p in points) for k in range(3)],
              [max(p[k] for p in points) for k in range(3)]]
    if max(abs(bounds[i][k]-SOURCE_BOUNDS[i][k]) for i in range(2) for k in range(3))>.0001:
        raise RuntimeError('Drill_01 import axes or dimensions differ from source audit')
    triangles = sum(len(p.vertices)-2 for p in obj.data.polygons)
    if triangles!=2926:
        raise RuntimeError('Drill_01 topology differs from locked original')

    root = bpy.data.objects.new('V01_S11_DRILL_ROOT',None)
    bpy.context.scene.collection.objects.link(root)
    root.parent = parent
    root.location = CONTACT
    root.rotation_mode = 'QUATERNION'
    root.rotation_quaternion = Matrix(ROTATION).to_quaternion()
    root.scale = (UNIFORM_SCALE,)*3
    root['reference_role'] = 'Handheld cordless drill/driver, upper front wheel-arch work'
    root['pose_status'] = 'CANDIDATE; spindle/hand-dependent motion awaits character stage'
    obj.data.transform(Matrix.Translation(-SOURCE_TIP))
    obj.parent = root
    obj.matrix_parent_inverse.identity()
    obj.matrix_basis.identity()
    obj.name = 'V01_S11_ORIGINAL_POLYHAVEN_DRILL'
    obj['asset_source'] = SOURCE_URL
    obj['asset_author'] = 'Fernando Quinn / Poly Haven'
    obj['asset_license'] = 'CC0-1.0'
    obj['asset_status'] = 'IMPORTED_PENDING_GITHUB_MATERIAL_AND_CAMERA_QA'

    # Keep the original photographic maps, rubber, metal, normal and roughness.
    # A small hue shift turns the lime shell toward the observed warm yellow;
    # no reference pixels, replacement pattern, or geometry distortion is used.
    for mat in obj.data.materials:
        if not mat or not mat.use_nodes:
            continue
        shader = next((n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if shader and shader.inputs['Base Color'].is_linked:
            previous = shader.inputs['Base Color'].links[0].from_socket
            hue = mat.node_tree.nodes.new('ShaderNodeHueSaturation')
            hue.name = 'Reference warm-yellow shell adjustment'
            hue.inputs['Hue'].default_value = .475
            hue.inputs['Saturation'].default_value = .80
            hue.inputs['Value'].default_value = 1
            mat.node_tree.links.new(previous,hue.inputs['Color'])
            mat.node_tree.links.new(hue.outputs['Color'],shader.inputs['Base Color'])
            mat['source_maps_preserved'] = True
            mat['asset_license'] = 'CC0-1.0'

    anchors = {name:_anchor(name,position-SOURCE_TIP,root)
               for name,position in SOURCE_POINTS.items()}
    bpy.context.view_layer.update()
    parent_inverse = parent.matrix_world.inverted() if parent else Matrix.Identity(4)
    records = {name:{'matrix_world':[list(row) for row in point.matrix_world],
                    'position_car_local':list(parent_inverse @ point.matrix_world.translation),
                    'parent_object_id':root.name,
                    'role':'tool_tip_contact_candidate' if name=='drill_tip' else 'hand_tool_structure_candidate'}
               for name,point in anchors.items()}
    diagnostics = {'source':SOURCE_URL,'author':'Fernando Quinn','license':'CC0-1.0',
                   'source_hashes':LOCKS,'source_triangles':triangles,
                   'original_import_bounds':bounds,'uniform_scale':UNIFORM_SCALE,
                   'reference_frames':[219,222,225,228,231,232],
                   'spindle_forward_car_local':[.14597135685026078,.9709457790948851,.1896224064743418],
                   'contact_basis':'Source fender surface at y=-1.4,z=.72; exact fastener/contact inferred',
                   'motion':'Fitted hold pose; final hand-driven motion deferred',
                   'candidate_native_pixel_bounds_F225':[[532.34,1050.03],[606.36,1150.31]],
                   'anchors':records,'status':'NOT_ASSET_READY_PENDING_ACTUAL_F225_GITHUB_CANARY'}
    root['drill_diagnostics_json'] = json.dumps(diagnostics,sort_keys=True)
    return {'root':root,'objects':[obj],'anchors':anchors,'diagnostics':diagnostics}
