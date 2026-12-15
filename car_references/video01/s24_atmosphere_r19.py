"""Bounded native atmosphere candidate in the single S24 camera basis.

The pre-impact eddy is shallow in world depth, with source-observed regional
contrast used only as a broad proxy. After impact, a finite near cohort settles
and disperses behind the foreground seller, veiling descending debris as well
as the overhead fragment. Its F560..576 construction remains unchanged.
No source raster, camera-facing opacity plane or actor-material recoloring.
Diagnostic and fresh ordinary candidates share one native field core. Actual
images and continuous motion remain unaccepted until separately reviewed.
"""
from pathlib import Path
import copy
import hashlib
import json
import math

REVISION = "S24_SHALLOW_PREIMPACT_AND_SETTLING_NEAR_DUST_R19B"
DATA_PATH = Path(__file__).with_name("data") / "s24_shallow_haze_r19.json"
DATA_SHA256 = "67e27008a43a968fe54dca84f26c819c31bfb08adb2dffcace94ec2f17f9d0c2"
BASE_PINS = {
    "crash_preimpact_smoke.py": "368ceca129c1dfe4ec87f29a48731f17ab4ebbe81a4aa7d8b1f0c1cc99a5be69",
    "crash_atmosphere_refinement.py": "07a8b62bb4a6c3d2bfa47531c4825c82b9b8f29a36efd5dcc2a5d82dfd4a8f9a",
    "s24_camera_basis_r18.py": "ed1ad4fb548a7f2a3274d0405e3445c77c3b97853cd7d04eedab18cacc9271cf",
}
NEAR_KEYS = ((560., 2.8), (568., 2.6), (572., 2.4),
             (576., 1.8), (580., .8), (586., 0.))
# frame, Gaussian mass proxy before gates, center-y, center-z, sigma-y,
# sigma-z, lower-zero-z, lower-full-z.  The first row is exactly the retained
# F576 field (1.8 * 1.3 * .30 * .70).  Smoothstep transport leaves that boundary
# C1 and lets the same cohort spread downwards instead of disappearing above
# the descending wheel.  Mass proxy decreases; this is an authored settling
# inference from F574..600, not a recovered fluid simulation.
SETTLING_NEAR_KEYS = (
    (576., .4914, .28, 2.70, .30, .70, 1.65, 2.15),
    (584., .3900, .28, 2.05, .30, 1.10, .10, .35),
    (592., .2850, .35, 1.70, .38, 1.20, .02, .18),
    (600., .1450, .50, 1.20, .46, 1.05, .02, .18),
    (608., .0400, .70, .65, .54, .90, .02, .18),
    (614., .0000, .85, .45, .60, .80, .02, .18),
)


def _finite_frame(frame):
    value = float(frame)
    if not math.isfinite(value) or not 534. <= value <= 622.:
        raise ValueError("R19 atmosphere is scoped to S24 F534..622")
    return value


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_sources():
    if _sha(DATA_PATH) != DATA_SHA256:
        raise RuntimeError("R19 atmosphere state pin changed")
    for name, expected in BASE_PINS.items():
        if _sha(Path(__file__).with_name(name)) != expected:
            raise RuntimeError("R19 atmosphere base changed: " + name)


def preimpact_state(frame):
    from .crash_preimpact_smoke import smoke_state
    frame = _finite_frame(frame)
    if frame >= 560.:
        return None
    verify_sources()
    data = json.loads(DATA_PATH.read_text())
    knots = data["frame_knots"]
    segment = next((i for i in range(len(knots)-1)
                    if frame <= knots[i+1]), len(knots)-2)
    offset = frame-knots[segment]
    coeff = data["cubic_coefficients"]
    values = [((coeff[0][segment][j]*offset+coeff[1][segment][j])*offset
               + coeff[2][segment][j])*offset+coeff[3][segment][j]
              for j in range(5)]
    x, z, sx, sz, mass = values
    sy = data["depth_sigma_y"]
    y = data["depth_center_y"]
    peak = mass/(sx*sy*sz)
    state = copy.deepcopy(smoke_state(frame))
    state["lobes"] = [
        {"center_world_m": [x, y, z], "sigma_m": [sx, sy, sz],
         "peak_per_m": peak},
        {"center_world_m": [x-.22, y-.08, z-.25],
         "sigma_m": [sx*1.15, .34, sz*.8], "peak_per_m": peak*.22},
    ]
    state["height_full_clear_m"] = [2.8, 3.15]
    state["morphology"] = "Shallow connected main eddy and low trail, C1 source-proxy transport"
    state["transport"] = {
        "primary_gaussian_mass_proxy": mass,
        "no_new_primary_optical_mass_after_frame": 542,
        "coordinates": "Old fixed world basis, rigidly rebased as one physical field",
        "source_display_contrast_is_not_optical_alpha": True,
    }
    return state


def upper_near_state(frame):
    frame = _finite_frame(frame)
    if not 560. <= frame < SETTLING_NEAR_KEYS[-1][0]:
        return None
    if frame > SETTLING_NEAR_KEYS[0][0]:
        for a, b in zip(SETTLING_NEAR_KEYS, SETTLING_NEAR_KEYS[1:]):
            if a[0] <= frame <= b[0]:
                u = (frame-a[0])/(b[0]-a[0])
                u = u*u*(3.-2.*u)
                values = [x+(y-x)*u for x, y in zip(a[1:], b[1:])]
                break
        else:
            raise RuntimeError("R19B settling near-dust interval missing")
        mass, y, z, sy, sz, lower_zero, lower_full = values
        return {
            "frame": frame, "center_world_m": [2.0, y, z],
            "sigma_m": [1.3, sy, sz], "peak_per_m": mass/(1.3*sy*sz),
            "near_start_full_y": [-.06, .12],
            "lower_zero_full_z": [lower_zero, lower_full],
            "transport": {
                "gaussian_mass_proxy_before_gates": mass,
                "interpolation": "C1 smoothstep settling and dispersion; finite tail to F614",
                "original_field_unchanged_through_frame": 576,
                "foreground_seller_near_plane_clearance_unchanged": True,
                "physical_inference_not_simulation": True,
            },
            "interpretation": "Same bounded near impact cohort settles across descending debris; native image and motion acceptance pending",
        }
    for a, b in zip(NEAR_KEYS, NEAR_KEYS[1:]):
        if a[0] <= frame <= b[0]:
            u = (frame-a[0])/(b[0]-a[0])
            u = u*u*(3.-2.*u)
            peak = a[1]+(b[1]-a[1])*u
            break
    else:
        raise RuntimeError("R19 near-dust interval missing")
    return {"frame": frame, "center_world_m": [2.0, .28, 2.7],
            "sigma_m": [1.3, .30, .7], "peak_per_m": peak,
            "near_start_full_y": [-.06, .12],
            "lower_zero_full_z": [1.65, 2.15],
            "interpretation": "Finite upper impact cohort; actual fragment attenuation is a native image question"}


def _matrix(obj):
    return [list(row) for row in obj.matrix_world]


def _canonical_sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def _native_witness(medium, light):
    material = medium.data.materials[0]
    rows = []
    for node in material.node_tree.nodes:
        values = []
        for socket in node.inputs:
            if not hasattr(socket, "default_value"):
                continue
            value = socket.default_value
            if not isinstance(value, (float, int, str, bool)):
                try:
                    value = list(value)
                except TypeError:
                    value = str(value)
            values.append([socket.name, value])
        attrs = {key: getattr(node, key) for key in
                 ("operation", "interpolation_type", "clamp", "noise_dimensions")
                 if hasattr(node, key)}
        rows.append({"name": node.name, "type": node.bl_idname,
                     "attributes": attrs, "inputs": values})
    links = sorted((link.from_node.name, link.from_socket.identifier,
                    link.to_node.name, link.to_socket.identifier)
                   for link in material.node_tree.links)
    return {"medium_world": _matrix(medium),
            "medium_geometry_sha256": _canonical_sha([list(v.co) for v in medium.data.vertices]),
            "density_graph_sha256": _canonical_sha({"nodes": rows, "links": links}),
            "light_world": _matrix(light), "light_energy": light.data.energy,
            "light_color": list(light.data.color),
            "volume_scatter_only_light": [light.visible_diffuse, light.visible_glossy,
                                           light.visible_transmission, light.visible_volume_scatter]}


def _rebase_density_coordinates(material, matrix):
    """Evaluate the unchanged field coordinates before the one rigid basis map."""
    nodes, links = material.node_tree.nodes, material.node_tree.links
    positions = [n for n in nodes if n.bl_idname == "ShaderNodeNewGeometry"]
    if len(positions) != 1:
        raise RuntimeError("Expected one native world Position source")
    position = positions[0].outputs["Position"]
    old_links = [link for link in links if link.from_socket == position]
    if not old_links:
        raise RuntimeError("Native world Position is unbound")
    inverse = matrix.inverted()
    combine = nodes.new("ShaderNodeCombineXYZ")
    combine.name = "R19 original world coordinates"
    for i in range(3):
        dot = nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        links.new(position, dot.inputs[0])
        dot.inputs[1].default_value = tuple(inverse[i][j] for j in range(3))
        add = nodes.new("ShaderNodeMath")
        add.operation = "ADD"
        links.new(dot.outputs["Value"], add.inputs[0])
        add.inputs[1].default_value = inverse[i][3]
        links.new(add.outputs[0], combine.inputs[i])
    for link in old_links:
        destination = link.to_socket
        links.remove(link)
        links.new(combine.outputs[0], destination)


def _add_upper_near_density(material, state):
    from .crash_atmosphere_refinement import _math, _range
    nodes, links = material.node_tree.nodes, material.node_tree.links
    volume = [n for n in nodes if n.bl_idname == "ShaderNodeVolumePrincipled"]
    positions = [n for n in nodes if n.bl_idname == "ShaderNodeNewGeometry"]
    if len(volume) != 1 or len(positions) != 1:
        raise RuntimeError("Unexpected post-impact density graph")
    socket = volume[0].inputs["Density"]
    if len(socket.links) != 1:
        raise RuntimeError("Expected one existing dust density field")
    old_density = socket.links[0].from_socket
    xyz = nodes.new("ShaderNodeSeparateXYZ")
    links.new(positions[0].outputs["Position"], xyz.inputs[0])
    exponent = 0.
    for i in range(3):
        offset = _math(nodes, links, "SUBTRACT", xyz.outputs[i], state["center_world_m"][i])
        normalized = _math(nodes, links, "DIVIDE", offset, state["sigma_m"][i])
        exponent = _math(nodes, links, "ADD", exponent,
                         _math(nodes, links, "MULTIPLY", normalized, normalized))
    gaussian = _math(nodes, links, "EXPONENT", _math(nodes, links, "MULTIPLY", exponent, -.5))
    extra = _math(nodes, links, "MULTIPLY", gaussian, state["peak_per_m"])
    for axis, limits in [(1, state["near_start_full_y"]), (2, state["lower_zero_full_z"])]:
        extra = _math(nodes, links, "MULTIPLY", extra,
                      _range(nodes, links, xyz.outputs[axis], *limits, 0., 1.))
    combined = _math(nodes, links, "ADD", old_density, extra)
    links.new(combined, socket)


def _apply(scene, result, frame, mode):
    """Called after the same-mode single-camera core, before actors."""
    from car_references.infra import s24_execution_mode_r22 as execution
    import bpy
    from mathutils import Matrix
    from .s24_camera_basis_r18 import rigid_matrix
    from .s24_single_camera_r18 import verify_scene as verify_camera
    from .crash_atmosphere_refinement import _scene_settings
    execution.frame_value(frame)
    frame = _finite_frame(frame)
    verify_sources()
    execution.require(scene, int(frame), mode)
    verify_camera(scene, required=True, mode=mode)
    if scene.get("s24_atmosphere_r19"):
        raise RuntimeError("R19 atmosphere already applied")
    settings = _scene_settings(scene, scene.camera)
    inherited_dust = None
    if frame >= 572.:
        from .impact_dust_tail_r15 import verify_scene as verify_inherited_dust
        # Verify the retained field before deliberately extending its graph.
        # Keep this original proof as history; the new graph is witnessed below.
        inherited_dust = verify_inherited_dust(scene, required=True)
    before = {obj.name: _matrix(obj) for obj in scene.objects}
    matrix = Matrix(rigid_matrix())
    candidate = preimpact_state(frame)
    near = upper_near_state(frame)
    if candidate is not None:
        from .crash_preimpact_smoke import _make_medium
        old = scene.objects.get("S24 pre-impact foreground world haze")
        light = scene.objects.get("S24 white haze broad scatter fill")
        if old is None or light is None:
            raise RuntimeError("Expected the retained pre-impact world field and light")
        old_name = old.name
        old_mesh = old.data
        old_materials = list(old_mesh.materials)
        bpy.data.objects.remove(old, do_unlink=True)
        if old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)
        for material in old_materials:
            if material and material.users == 0:
                bpy.data.materials.remove(material)
        medium = _make_medium(candidate)
        medium.name = old_name
    else:
        medium = scene.objects.get("S24 consolidated warm dust field")
        light = scene.objects.get("S24 broad warm impact scatter")
        if medium is None or light is None:
            raise RuntimeError("Expected the retained post-impact field and light")
        if near is not None:
            _add_upper_near_density(medium.data.materials[0], near)
    _rebase_density_coordinates(medium.data.materials[0], matrix)
    medium.matrix_world = matrix @ medium.matrix_world
    light.matrix_world = matrix @ light.matrix_world
    medium["s24_atmosphere_r19"] = REVISION
    light["s24_atmosphere_r19"] = REVISION
    bpy.context.view_layer.update()
    changed = {medium.name, light.name}
    for name, value in before.items():
        if name not in changed and _matrix(scene.objects[name]) != value:
            raise RuntimeError("R19 atmosphere moved protected geometry: " + name)
    if settings != _scene_settings(scene, scene.camera):
        raise RuntimeError("R19 atmosphere changed protected render/camera/color settings")
    receipt = {
        "schema": execution.schema(REVISION,mode), "frame": frame, "diagnostic_only": mode == execution.DIAGNOSTIC,
        **execution.state_fields(scene,int(frame),mode),
        "module_sha256": _sha(__file__), "data_sha256": DATA_SHA256,
        "base_source_pins": BASE_PINS, "preimpact_state": candidate,
        "inherited_r15_tail_before_refinement": inherited_dust,
        "upper_near_state": near, "medium_object": medium.name,
        "scatter_light": light.name, "rigid_world_basis": [list(r) for r in matrix],
        "one_native_volume": True, "source_raster_used": False,
        "actor_palette_modified": False, "camera_render_settings_changed": False,
        "native_visual_pass": False, "native_motion_pass": False,
    }
    receipt["native_witness"] = _native_witness(medium, light)
    receipt["state_sha256"] = _canonical_sha(receipt)
    scene["s24_atmosphere_r19"] = json.dumps(receipt, sort_keys=True)
    execution.complete(scene,int(frame),mode,'atmosphere',receipt["state_sha256"])
    result["s24_atmosphere_r19"] = receipt
    return receipt


def apply_canary(scene, result, frame):
    from car_references.infra.s24_execution_mode_r22 import DIAGNOSTIC
    return _apply(scene,result,frame,DIAGNOSTIC)


def apply_production(scene, result, frame):
    from car_references.infra.s24_execution_mode_r22 import ORDINARY
    return _apply(scene,result,frame,ORDINARY)


def verify_scene(scene, required=False, *, mode=None):
    if not scene.get("s24_atmosphere_r19"):
        if required:
            raise RuntimeError("Required native R19 atmosphere is missing")
        return None
    verify_sources()
    state = json.loads(scene["s24_atmosphere_r19"])
    digest = state.pop("state_sha256")
    if (_canonical_sha(state) != digest or state["module_sha256"] != _sha(__file__)):
        raise RuntimeError("R19 native atmosphere state/source binding changed")
    from car_references.infra import s24_execution_mode_r22 as execution
    mode = execution.verify_state(scene,int(state["frame"]),state,digest,"atmosphere",REVISION,mode)
    medium = scene.objects.get(state["medium_object"])
    light = scene.objects.get(state["scatter_light"])
    if medium is None or light is None or medium.hide_render or light.hide_render:
        raise RuntimeError("R19 native atmosphere object disappeared")
    actual = _native_witness(medium, light)
    expected = state["native_witness"]
    inherited = state.get("inherited_r15_tail_before_refinement")
    if inherited is not None:
        from .impact_dust_tail_r15 import DECLARATION as dust_declaration
        original = inherited["checked_objects"]
        if (len(original) != 1 or json.loads(medium.get(dust_declaration, "null")) != original[0]
                or float(medium["density_coefficient"]) != original[0]["density_coefficient"]):
            raise RuntimeError("R19 changed the retained R15 temporal-density history")
    for key in ("medium_world", "light_world"):
        errors = [abs(float(a)-float(b)) for row_a, row_b in zip(actual[key], expected[key])
                  for a, b in zip(row_a, row_b)]
        if not all(math.isfinite(v) for v in errors) or max(errors) > 2e-6:
            raise RuntimeError("R19 native world basis changed after save")
    if {k: v for k, v in actual.items() if k not in ("medium_world", "light_world")} != {
            k: v for k, v in expected.items() if k not in ("medium_world", "light_world")}:
        raise RuntimeError("R19 native density, medium or light changed after save")
    return {"schema": execution.schema(REVISION,mode), "frame": state["frame"], "state_sha256": digest,
            "execution_mode":mode,"execution_identity_sha256":state["execution_identity_sha256"],
            "native_density_and_world_basis_verified": True,
            "native_visual_pass": False, "native_motion_pass": False}

