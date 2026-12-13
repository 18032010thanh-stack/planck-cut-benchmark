"""S13-only candidate: direct sunlight through the existing physical glass.

The verified room uses 18 mm closed, refractive window panes.  At the old
10-sample setting, all three MNEE opt-ins were disabled.  Increasing the sun
energy could not efficiently recover its transmitted footprint.  This hook
enables Cycles' native shadow-caustic path and lowers the existing sun to the
elevation measured from the reference left-wall footprint.  It changes no
energy, material, camera, mesh, visibility key or actor/contact target.

Call after production.environment.prepare_environment, before actor creation.
Both pre/restoration glass and floor/wall variants are opted in so their
existing visibility animation remains authoritative.  This is a candidate;
only GitHub-rendered 352/357 can establish appearance and render cost.
"""

import json

from mathutils import Vector

VERSION = 's13-direct-window-caustics-01-candidate'
SCENES = ('S13',)
SUN_NAME = 'V2 directional afternoon sunlight'
SOURCE_DIRECTION = Vector((.593442440033, -.461566358805, .659380435944))
# Towards the source of sunlight, in room coordinates.  The 8.006 m window
# to left-wall span drops the 4.65 m top to 2.6485 m at the opposite wall.
# The y shift is 4.4033 m, placing the near visible grid around x0..52,y404..420
# in the original 540x960 framing.  These are geometric bounds, not radiance.
TARGET_DIRECTION = Vector((1., -.55, .25)).normalized()
EXPECTED_PREPARED_ENERGY = .65 * 4.8
CASTERS = tuple(prefix + 'V2 window clear glazing ' + str(i)
                for prefix in ('', 'RESTORED ') for i in range(6))
RECEIVERS = tuple(prefix + name for prefix in ('', 'RESTORED ')
                  for name in ('V2 foundation floor', 'V2 left wall'))
MARKER = 'master_s13_daylight_revision'


def _close(actual, expected, epsilon=2e-5):
    return (Vector(actual) - Vector(expected)).length <= epsilon


def _direction(sun):
    # No parent/constraints/delta rotation are admitted below.  Read the RNA
    # transform so immediate idempotence does not depend on a depsgraph tick.
    return (sun.rotation_euler.to_matrix() @ Vector((0, 0, 1))).normalized()


def prepare_s13_daylight(scene, scene_id):
    """Apply one deterministic physical-light candidate, with source guards."""
    if scene_id not in SCENES:
        return None
    sun = scene.objects.get(SUN_NAME)
    if sun is None or sun.type != 'LIGHT' or sun.data.type != 'SUN':
        raise ValueError('S13 source sun identity changed')
    if (sun.parent or sun.constraints or sun.rotation_mode != 'XYZ'
            or not _close(sun.delta_rotation_euler, (0, 0, 0))):
        raise ValueError('S13 sun transform is no longer the inspected static XYZ transform')
    if sun.animation_data and (sun.animation_data.action or sun.animation_data.drivers):
        raise ValueError('S13 sun object now has animation')
    if sun.data.animation_data and (sun.data.animation_data.action or sun.data.animation_data.drivers):
        raise ValueError('S13 sun data now has animation')
    if abs(sun.data.energy - EXPECTED_PREPARED_ENERGY) > .002:
        raise ValueError('S13 daylight must follow the inspected environment preparation')
    targets = {name: scene.objects.get(name) for name in CASTERS + RECEIVERS}
    if any(obj is None or obj.type != 'MESH' for obj in targets.values()):
        raise ValueError('S13 physical glass/floor/wall identity changed')
    for name in CASTERS:
        obj = targets[name]
        if len(obj.data.vertices) != 8 or len(obj.data.polygons) != 6 or obj.modifiers:
            raise ValueError('S13 closed window pane topology changed: ' + name)
        if len(obj.data.materials) != 1:
            raise ValueError('S13 window material slots changed: ' + name)
        material = obj.data.materials[0]
        bsdfs = [n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'] if material and material.use_nodes else []
        if (material is None or material.name != 'V2 clean intact clear glass'
                or len(bsdfs) != 1
                or abs(bsdfs[0].inputs['Transmission Weight'].default_value - 1) > 1e-6
                or abs(bsdfs[0].inputs['IOR'].default_value - 1.5) > 1e-6
                or abs(bsdfs[0].inputs['Roughness'].default_value - .04) > 1e-5):
            raise ValueError('S13 refractive window material changed: ' + name)
    marker = scene.get(MARKER)
    if marker is not None:
        if (marker != VERSION or not _close(_direction(sun), TARGET_DIRECTION)
                or not sun.data.cycles.is_caustics_light
                or not all(targets[n].cycles.is_caustics_caster for n in CASTERS)
                or not all(targets[n].cycles.is_caustics_receiver for n in RECEIVERS)):
            raise ValueError('S13 daylight marker does not match actual state')
        return json.loads(scene['master_s13_daylight_evidence'])
    if not _close(_direction(sun), SOURCE_DIRECTION):
        raise ValueError('S13 source sun orientation changed before daylight preparation')
    if (sun.data.cycles.is_caustics_light
            or any(targets[n].cycles.is_caustics_caster for n in CASTERS)
            or any(targets[n].cycles.is_caustics_receiver for n in RECEIVERS)):
        raise ValueError('S13 source caustic opt-ins changed before preparation')
    # All guards precede mutation.  Glass and receiver surfaces remain native.
    energy = float(sun.data.energy)
    color = list(sun.data.color)
    sun.rotation_euler = TARGET_DIRECTION.to_track_quat('Z', 'Y').to_euler('XYZ')
    sun.data.cycles.is_caustics_light = True
    for name in CASTERS:
        targets[name].cycles.is_caustics_caster = True
    for name in RECEIVERS:
        targets[name].cycles.is_caustics_receiver = True
    evidence = dict(version=VERSION, scene='S13', visual_gate='NOT_REVIEWED',
                    source_direction=list(SOURCE_DIRECTION),
                    target_direction=list(TARGET_DIRECTION),
                    unchanged_energy=energy, unchanged_color=color,
                    casters=list(CASTERS), receivers=list(RECEIVERS),
                    method='native Cycles MNEE shadow caustics',
                    render_cost='unmeasured until GitHub canary')
    scene[MARKER] = VERSION
    scene['master_s13_daylight_evidence'] = json.dumps(evidence, sort_keys=True)
    return evidence
