"""S13 bounded daylight-contrast candidate after actual R6M floor-grid review.

The working glass transport is retained. Actual R6J proves that the former
z/x=.25 direction lights the opposite wall as well as the desired floor. A
global steeper direction lets the existing ceiling/window aperture shade that
wall while admitting the source-bright floor regions. That direction and Sun
strength stay fixed. A broader effective angular source softens the native
mullion grid; the existing70W front indirect fill is redirected downward under
the ceiling with a bounded spread. It fills the floor beneath opaque window
piers without directly lighting the side walls. No light or power is added.

The clipped source floor does not identify a solar disk diameter. Angular size
and the bounce-emitter layout are explicit physical inference, not source
measurements. No geometry, contact, camera, material, world, exposure, actor,
image or pendant animation changes. Native352/357 remain mandatory.
"""
import json
import math
from mathutils import Vector

from production.environment_s13_daylight import (
    prepare_s13_daylight, VERSION as TRANSPORT_VERSION,
    TARGET_DIRECTION as TRANSPORT_DIRECTION, MATERIAL_NAME, _direction, _graph_hash,
)

VERSION = 's13-soft-daylight-floor-bounce-05-candidate'
MARKER = 'master_s13_sunlight_revision'
SOURCE_SCENE_SHA256 = 'f5d46bd4621ed832f9bce151e6248a5c7354ab0304699e181feaa773b7addf41'
SUN_NAME = 'V2 directional afternoon sunlight'
BASE_SUN = .65*4.8
TARGET_DIRECTION = Vector((1., -.25, 1.01)).normalized()
TARGET_SUN = 11.5083
BASE_ANGLE = .045
TARGET_ANGLE = .08
FILL_FACTOR = .5
FLOOR_FILL_NAME = 'V2 front indirect daylight fill'
FLOOR_FILL_LOCATION = (.65, 5.5, 4.45)
FLOOR_FILL_SIZE = (2.8, 5.)
FLOOR_FILL_SPREAD = math.radians(40.)
BASE_FILL_LOCATION = (0., .5, 3.700000047683716)
BASE_FILL_ROTATION = (1.3986055850982666, 0., 0.)
AREA_BASE_ENERGIES = {
    'V2 window daylight':1960.,
    'V2 doorway daylight':950.,
    'V2 broad window aperture fill':86.25,
    'V2 broad window aperture fill.001':86.25,
    'V2 broad window aperture fill.002':86.25,
    'V2 front indirect daylight fill':140.,
    'V4 rear soft reflected daylight':72.,
}


def _require(value,message):
    if not value:raise ValueError(message)


def _same(value,expected,tolerance=2e-5):
    return abs(float(value)-float(expected))<=tolerance


def _vector_same(actual,expected,tolerance=2e-5):
    return all(_same(a,b,tolerance) for a,b in zip(actual,expected))


def _floor_fill_prepared(light):
    return (light.parent is None and not light.constraints and
            light.animation_data is None and
            _vector_same(light.location,FLOOR_FILL_LOCATION) and
            _vector_same(light.rotation_euler,(0.,0.,0.)) and
            _vector_same(light.scale,(1.,1.,1.)) and
            light.data.shape=='RECTANGLE' and
            _same(light.data.size,FLOOR_FILL_SIZE[0]) and
            _same(light.data.size_y,FLOOR_FILL_SIZE[1]) and
            _same(light.data.spread,FLOOR_FILL_SPREAD))


def prepare_s13_sunlight(scene,scene_id):
    """Call after prepare_environment; owns only8 existing lights.

The earlier transport helper may already have run once on this fresh scene.
This function also prepares it if needed, and then validates it before edits.
Do not call the old transport preparation again after this direction/balance.
"""
    if scene_id!='S13':return None
    revision = scene.get(MARKER)
    _require(revision in (None,VERSION),'A different S13 sunlight balance is already applied')
    sun = scene.objects.get(SUN_NAME)
    areas = {name:scene.objects.get(name) for name in AREA_BASE_ENERGIES}
    _require(sun is not None and sun.type=='LIGHT' and sun.data.type=='SUN',
             'Missing S13 source sunlight')
    _require(all(q is not None and q.type=='LIGHT' and q.data.type=='AREA' for q in areas.values()),
             'Missing S13 source daylight AREA light')
    for q in [sun,*areas.values()]:
        _require(not q.hide_render and q.name in scene.view_layers[0].objects and
                 q.data.users==1 and not q.data.use_nodes and q.data.diffuse_factor==1.,
                 'Unexpected S13 active light ownership/visibility: '+q.name)
        _require(not (q.data.animation_data and (q.data.animation_data.action or q.data.animation_data.drivers)),
                 'S13 static daylight light has acquired animation: '+q.name)
    glass = scene.objects['RESTORED V2 window clear glazing 0'].data.materials[0]
    floor_fill = areas[FLOOR_FILL_NAME]
    if revision==VERSION:
        _require(scene.get('master_s13_daylight_revision')==TRANSPORT_VERSION and
                 glass.name==MATERIAL_NAME and
                 _graph_hash(glass)==scene.get('master_s13_glass_graph_sha256') and
                 (_direction(sun)-TARGET_DIRECTION).length<2e-5 and
                 _same(sun.data.energy,TARGET_SUN) and _same(sun.data.angle,TARGET_ANGLE,1e-7) and
                 all(_same(areas[n].data.energy,value*FILL_FACTOR) for n,value in AREA_BASE_ENERGIES.items()) and
                 _floor_fill_prepared(floor_fill),
                 'Prepared S13 directional balance no longer matches its guarded state')
        return json.loads(scene['master_s13_sunlight_evidence'])
    # The source-guarded previous helper verifies the glass/shadow estimator,
    # unchanged camera branch, native windows and prepared energy before edits.
    transport = prepare_s13_daylight(scene,'S13')
    _require(scene.get('master_environment_revision')=='workshop-daylight-04-candidate' and
             scene.get('master_s13_daylight_revision')==TRANSPORT_VERSION,
             'S13 sunlight balance requires the inspected environment/transport order')
    _require((_direction(sun)-TRANSPORT_DIRECTION).length<2e-5 and
             _same(sun.data.energy,BASE_SUN) and _same(sun.data.angle,BASE_ANGLE,1e-7) and
             all(_same(areas[n].data.energy,value) for n,value in AREA_BASE_ENERGIES.items()),
             'S13 source direct/fill calibration changed')
    _require(all(_same(q.data.spread,math.pi,1e-6) and q.data.shape=='DISK'
                 for q in areas.values()),'S13 daylight emitter shape/spread changed')
    _require(floor_fill.parent is None and not floor_fill.constraints and
             floor_fill.animation_data is None and
             _vector_same(floor_fill.location,BASE_FILL_LOCATION) and
             _vector_same(floor_fill.rotation_euler,BASE_FILL_ROTATION) and
             _vector_same(floor_fill.scale,(1.,1.,1.)) and
             _same(floor_fill.data.size,5.5),
             'Unexpected original S13 front indirect-fill binding')
    before = {q.name:float(q.data.energy) for q in [sun,*areas.values()]}
    original_direction = list(_direction(sun))
    original_glass_hash = _graph_hash(glass)
    original_fill = dict(location=list(floor_fill.location),
                         rotation_euler=list(floor_fill.rotation_euler),
                         shape=floor_fill.data.shape,size=floor_fill.data.size,
                         size_y=floor_fill.data.size_y,spread=floor_fill.data.spread,
                         color=list(floor_fill.data.color))
    # The former wall-grid prior is rejected by actual R6J. One held global
    # direction controls all31 frames; opaque aperture geometry remains real.
    sun.rotation_euler = TARGET_DIRECTION.to_track_quat('Z', 'Y').to_euler('XYZ')
    sun.data.energy = TARGET_SUN
    sun.data.angle = TARGET_ANGLE
    for name,value in AREA_BASE_ENERGIES.items():areas[name].data.energy = value*FILL_FACTOR
    # Reuse the existing indirect-daylight emitter with the same70W/color.
    # Its downward spread reaches the central/right floor but not the sidewalls.
    floor_fill.location = FLOOR_FILL_LOCATION
    floor_fill.rotation_euler = (0.,0.,0.)
    floor_fill.data.shape = 'RECTANGLE'
    floor_fill.data.size,floor_fill.data.size_y = FLOOR_FILL_SIZE
    floor_fill.data.spread = FLOOR_FILL_SPREAD
    _require(_graph_hash(glass)==original_glass_hash,'S13 glass was unexpectedly modified')
    evidence = dict(version=VERSION,scene='S13',source_scene_sha256=SOURCE_SCENE_SHA256,
                    visual_gate='CANDIDATE_REQUIRES_NATIVE_352_357',frames=[336,366],
                    transport_version=transport['version'],
                    transport_prepared_direction=original_direction,
                    target_direction=list(TARGET_DIRECTION),sun_strength=TARGET_SUN,
                    elevation_degrees=math.degrees(math.asin(TARGET_DIRECTION.z)),
                    normalization='v04 axis/strength unchanged; nominal unobstructed Sun floor estimate5.498 retained, with small angular cosine/Fresnel variation',
                    sun_diameter_radians=TARGET_ANGLE,daylight_area_factor=FILL_FACTOR,
                    angular_source_inference='0.08rad effective daylight softness; source clipped floor does not measure solar diameter',
                    floor_fill_before=original_fill,
                    floor_fill_after=dict(name=FLOOR_FILL_NAME,location=list(floor_fill.location),
                        rotation_euler=list(floor_fill.rotation_euler),shape=floor_fill.data.shape,
                        size=floor_fill.data.size,size_y=floor_fill.data.size_y,
                        spread=floor_fill.data.spread,energy=floor_fill.data.energy,
                        color=list(floor_fill.data.color)),
                    floor_fill_inference='existing indirect-daylight70W redistributed downward under the ceiling, limited cone; no extra light/power',
                    original_energies=before,
                    prepared_energies={q.name:float(q.data.energy) for q in [sun,*areas.values()]},
                    unchanged_glass_graph_sha256=original_glass_hash,
                    preserved=['all geometry and contact surfaces','camera and animation',
                               'window/camera glass shader','floor/wall materials','world shader',
                               'exposure and color management','animated pendant lights',
                               'sun color and physical opaque blockers'],
                    basis='actual R6M/source floor profiles, angular visibility sweep and existing-fill quadrature;10dark-wall targets stay outside direct emission',
                    limits='Numeric irradiance omits world/indirect light, bump/BSDF and display response. '
                           'The fill may indirectly brighten walls through floor bounce; exact clipped response is unknown. '
                           'Native wall darkness, broad floor contrast and conduit shadows require352/357 review; no similarity score.')
    scene[MARKER] = VERSION
    scene['master_s13_sunlight_evidence'] = json.dumps(evidence,sort_keys=True)
    return evidence
