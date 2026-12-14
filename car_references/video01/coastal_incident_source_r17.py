"""Bounded incident cloud source; preserve R16 optical material and motion.

AE restored optical columns but the R12 transfer still multiplied their
source by the amber clear sky in the VIEW direction. Its F309/F316 fully-lit
red ratio is only .90365. Increasing material cannot make that endpoint a
bright neutral cloud. This helper changes one camera-world source socket.

An achromatic incident boundary of 2.1 scene-linear units uses the existing
daylight reference level, with the retained diffuse lower boundary .20.
This is an explicit illumination modelling assumption, not measured
radiometry or a new physical SUN. R16's same-density light moment still
provides every local source variation. The existing 316--329 convex dusk
transition is the only time weighting. All physical illumination, camera,
geometry, cloud material, seeds, paths, optical images and opacity remain.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from . import coastal_radiance_refinement as radiance
from . import coastal_cloudlet_density_r15 as diffuse

SCHEMA = "V01_S16_INCIDENT_CLOUD_SOURCE_R17_R01"
BASE_RADIANCE_SHA256 = "b908f10df25abe7fc214a8d0bfcc3e5eee296e3d9b56f4a6bc85736caf7b1542"
R16_DENSITY_SHA256 = "bac64bf79f0103a8aa605aac8057b57ae76df30284c60d155992c65ace4428a2"
INCIDENT_BOUNDARY_RGB = (2.1, 2.1, 2.1)
LOWER_BOUNDARY_FRACTION = diffuse.DIFFUSE_LOWER_BOUNDARY
PROPERTY = "coastal_incident_source_r17_json"
PREFIX = "S16 INCIDENT R17 "


def source_rgb(fraction):
    """View-independent source from an already integrated material light moment."""
    fraction = float(fraction)
    if not math.isfinite(fraction) or not 0. <= fraction <= 1.:
        raise ValueError("R17 requires the retained bounded source moment in [0,1]")
    return tuple(v*(LOWER_BOUNDARY_FRACTION+(1.-LOWER_BOUNDARY_FRACTION)*fraction)
                 for v in INCIDENT_BOUNDARY_RGB)


def contract(frame):
    state = radiance.radiance_state(frame)
    if hashlib.sha256(Path(radiance.__file__).read_bytes()).hexdigest() != BASE_RADIANCE_SHA256:
        raise RuntimeError("R17 incident source requires the exact reviewed AE radiance baseline")
    old = radiance.radiance_bound()
    # The old bound's high + alpha*max(0, low-high) is >= its high term.
    # Thus it also bounds the unchanged sky behind this lower cloud. A mix
    # between that sky and our bounded source cannot exceed either endpoint.
    upper = max(old["camera_value_upper"], max(INCIDENT_BOUNDARY_RGB))
    if old["threshold_preserved"] != 10. or not upper < 9.99:
        raise RuntimeError("R17 does not preserve the existing glare10 envelope")
    return {
        "schema": SCHEMA, "frame_zero_based": float(frame),
        "source_rgb_at_fraction0": source_rgb(0.), "source_rgb_at_fraction1": source_rgb(1.),
        "incident_boundary_rgb_scene_linear": INCIDENT_BOUNDARY_RGB,
        "boundary_level_basis": "Existing daylight reference2.1, achromatic cloud scattering boundary; explicitly inferred, not measured radiometry",
        "lower_boundary_fraction_retained": LOWER_BOUNDARY_FRACTION,
        "source_independent_of_view_direction": True,
        "source_uses_existing_same_density_direct_plus_diffuse_moment": True,
        "new_time_keys_or_density_fit": False,
        "existing_early_radiance_weight": state["early_radiance_weight"],
        "existing_dusk_transition_and_exact_late_branch_retained": True,
        "glare_threshold": 10., "conservative_camera_radiance_upper": upper,
        "bound_method": "Convex replacement source <=2.1; unchanged clear/high/halo term <= exact prior interval bound; unchanged dusk convex blend",
        "baseline_radiance_sha256": BASE_RADIANCE_SHA256,
        "retained_density_sha256": R16_DENSITY_SHA256,
        "reference_images_or_AI": False, "visual_pass": False, "motion_pass": False,
    }


def refine_incident_cloud_source(frame, world=None):
    from . import layered_cloud_refinement as layers
    layers._native_only()
    import bpy
    scene = bpy.context.scene
    world = world or scene.world
    if world != scene.world or world is None or not world.use_nodes:
        raise RuntimeError("R17 requires the current native S16 node world")
    if PROPERTY in scene or any(node.name.startswith(PREFIX) for node in world.node_tree.nodes):
        raise RuntimeError("R17 incident cloud source already exists in this scene")
    proof = contract(frame)
    baseline = json.loads(scene.get("coastal_radiance_refinement_json", "{}"))
    if (baseline.get("module_sha256") != BASE_RADIANCE_SHA256
            or baseline.get("frame_zero_based") != float(frame)
            or baseline.get("camera_ray_only") is not True
            or baseline.get("finite_cloud_native_binding", {}).get("connected_density_module_sha256") != R16_DENSITY_SHA256):
        raise RuntimeError("R17 requires the native AE R16 density and R12 camera-only radiance binding")
    if proof["existing_early_radiance_weight"] == 0.:
        proof.update(applied=False, reason="EXACT_PROTECTED_LATE_BRANCH", added_nodes=0)
        scene[PROPERTY] = json.dumps(proof, sort_keys=True)
        return proof
    nodes, links = world.node_tree.nodes, world.node_tree.links

    def required(name, kind):
        node = nodes.get(name)
        if node is None or node.bl_idname != kind:
            raise RuntimeError("R17 missing reviewed native node: " + name)
        return node

    mix = required("S16 RADIANCE R12 unchanged low opacity transfer", "ShaderNodeMixRGB")
    prior_low = required("S16 RADIANCE R12 low cloud RGB source radiance", "ShaderNodeMixRGB")
    moments = required("S16 LAYERED low optical channels", "ShaderNodeSeparateColor")
    prior_link = list(mix.inputs[2].links)
    if (mix.blend_type != "MIX" or mix.use_clamp or prior_low.blend_type != "MULTIPLY"
            or len(prior_link) != 1 or prior_link[0].from_socket != prior_low.outputs[0]
            or moments.mode != "RGB"):
        raise RuntimeError("R17 source socket differs from the reviewed direction-coloured AE transfer")

    def protected_state():
        return {
            "camera": (scene.camera.as_pointer(), tuple(tuple(row) for row in scene.camera.matrix_world)),
            "view": tuple(getattr(scene.view_settings, key) for key in ("view_transform", "look", "exposure", "gamma")),
            "objects": tuple(sorted((o.name, o.type, o.as_pointer(), o.data.as_pointer() if o.data else 0,
                                      tuple(tuple(row) for row in o.matrix_world)) for o in scene.objects)),
            "lights": tuple(sorted((d.name, d.as_pointer(), d.type, d.energy, tuple(d.color)) for d in bpy.data.lights)),
            "images": tuple(sorted((i.name, i.as_pointer(), tuple(i.size), i.colorspace_settings.name, i.alpha_mode) for i in bpy.data.images)),
            "world": world.as_pointer(),
        }

    before = protected_state()
    old_names = {n.name for n in nodes}
    old_links = {(l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier) for l in links}
    removed = (prior_low.name, prior_low.outputs[0].identifier, mix.name, mix.inputs[2].identifier)
    endpoints = []
    for label, value in (("diffuse lower incident boundary", source_rgb(0.)),
                         ("unattenuated incident boundary", source_rgb(1.))):
        node = nodes.new("ShaderNodeRGB"); node.name = PREFIX + label; node.label = node.name
        node.outputs[0].default_value = (*value, 1.)
        endpoints.append(node)
    source = nodes.new("ShaderNodeMixRGB"); source.name = PREFIX + "same-material incident source"
    source.label = source.name; source.blend_type = "MIX"; source.use_clamp = False
    links.new(moments.outputs["Green"], source.inputs[0])
    links.new(endpoints[0].outputs[0], source.inputs[1])
    links.new(endpoints[1].outputs[0], source.inputs[2])
    links.remove(prior_link[0]); links.new(source.outputs[0], mix.inputs[2])
    retained_links = {(l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier)
                      for l in links if l.from_node.name in old_names and l.to_node.name in old_names}
    if retained_links != old_links-{removed} or protected_state() != before:
        raise RuntimeError("R17 modified a protected field, world link, object, light, camera or image")
    if (len(list(source.inputs[0].links)) != 1
            or source.inputs[0].links[0].from_socket != moments.outputs["Green"]
            or mix.inputs[2].links[0].from_socket != source.outputs[0]):
        raise RuntimeError("R17 source moment/output failed actual native socket verification")
    proof.update(applied=True, added_nodes=3, module_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                 removed_old_link=list(removed), all_other_existing_world_links_exact=True,
                 physical_lights_camera_objects_images_unchanged=True,
                 density_depth_opacity_seed_path_weather_and_source_moment_unchanged=True,
                 native_low_source_socket_verified=True,
                 source_function="(0.20+0.80*same_density_light_moment)*[2.1,2.1,2.1]",
                 status="CANDIDATE_REQUIRES_ACTUAL_F309_VISUAL_REVIEW_THEN_CONTINUOUS_HOLDOUT316")
    scene[PROPERTY] = json.dumps(proof, sort_keys=True)
    return proof
