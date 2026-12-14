"""S13 directional daylight balance after verified glass shadow transport.

Actual R6E raised floor brightness by about40 display levels but also raised
source-dark wall/floor regions. Finite geometric irradiance estimates find the
Sun supplies only8–11% of sampled direct light at the main bright floor targets;
large window/doorway/fill AREA lights dominate after transparent shadows work.

Keep that working parallel-pane transport and its measured grid direction.
Use a narrow solar disc and one constant direct/ambient energy ratio for the
whole shot. No floor material, exposure, geometry, source pixels, camera or
animated pendant is changed. The irradiance estimates omit world/indirect
light and the actual shader response: native352/357 remain mandatory gates.
"""
import json
import math

from production.environment_s13_daylight import (
    prepare_s13_daylight, VERSION as TRANSPORT_VERSION,
    TARGET_DIRECTION, MATERIAL_NAME, _direction, _graph_hash,
)

VERSION = 's13-directional-daylight-balance-03-candidate'
MARKER = 'master_s13_sunlight_revision'
SOURCE_SCENE_SHA256 = 'f5d46bd4621ed832f9bce151e6248a5c7354ab0304699e181feaa773b7addf41'
SUN_NAME = 'V2 directional afternoon sunlight'
BASE_SUN = .65*4.8
TARGET_SUN = 37.44
BASE_ANGLE = .045
TARGET_ANGLE = .00918
FILL_FACTOR = .5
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


def prepare_s13_sunlight(scene,scene_id):
    """Call after prepare_environment; owns only8 existing lights.

The earlier transport helper may already have run once on this fresh scene.
This function also prepares it if needed, and then validates it before edits.
Do not call the old transport preparation again after this energy rebalance.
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
    if revision==VERSION:
        _require(scene.get('master_s13_daylight_revision')==TRANSPORT_VERSION and
                 glass.name==MATERIAL_NAME and
                 _graph_hash(glass)==scene.get('master_s13_glass_graph_sha256') and
                 (_direction(sun)-TARGET_DIRECTION).length<2e-5 and
                 _same(sun.data.energy,TARGET_SUN) and _same(sun.data.angle,TARGET_ANGLE,1e-7) and
                 all(_same(areas[n].data.energy,value*FILL_FACTOR) for n,value in AREA_BASE_ENERGIES.items()),
                 'Prepared S13 directional balance no longer matches its guarded state')
        return json.loads(scene['master_s13_sunlight_evidence'])
    # The source-guarded previous helper verifies the glass/shadow estimator,
    # unchanged camera branch, native windows and prepared energy before edits.
    transport = prepare_s13_daylight(scene,'S13')
    _require(scene.get('master_environment_revision')=='workshop-daylight-04-candidate' and
             scene.get('master_s13_daylight_revision')==TRANSPORT_VERSION,
             'S13 sunlight balance requires the inspected environment/transport order')
    _require(_same(sun.data.energy,BASE_SUN) and _same(sun.data.angle,BASE_ANGLE,1e-7) and
             all(_same(areas[n].data.energy,value) for n,value in AREA_BASE_ENERGIES.items()),
             'S13 source direct/fill calibration changed')
    _require(all(_same(q.data.spread,math.pi,1e-6) and q.data.shape=='DISK'
                 for q in areas.values()),'S13 daylight emitter shape/spread changed')
    before = {q.name:float(q.data.energy) for q in [sun,*areas.values()]}
    original_glass_hash = _graph_hash(glass)
    # No angle/position fitting to texture noise: retain the measured upper
    # left-wall grid. Only the disc diameter and direct/fill balance change.
    sun.data.energy = TARGET_SUN
    sun.data.angle = TARGET_ANGLE
    for name,value in AREA_BASE_ENERGIES.items():areas[name].data.energy = value*FILL_FACTOR
    _require(_graph_hash(glass)==original_glass_hash,'S13 glass was unexpectedly modified')
    evidence = dict(version=VERSION,scene='S13',source_scene_sha256=SOURCE_SCENE_SHA256,
                    visual_gate='CANDIDATE_REQUIRES_NATIVE_352_357',frames=[336,366],
                    transport_version=transport['version'],
                    retained_direction=list(TARGET_DIRECTION),sun_strength=TARGET_SUN,
                    sun_diameter_radians=TARGET_ANGLE,daylight_area_factor=FILL_FACTOR,
                    original_energies=before,
                    prepared_energies={q.name:float(q.data.energy) for q in [sun,*areas.values()]},
                    unchanged_glass_graph_sha256=original_glass_hash,
                    preserved=['all geometry and contact surfaces','camera and animation',
                               'window/camera glass shader','floor/wall materials','world shader',
                               'exposure and color management','animated pendant lights',
                               'sun direction, color and physical opaque blockers'],
                    basis='actual R6E vsR6B photometry plus finite direct irradiance/occluder audit',
                    limits='Numeric irradiance omits world/indirect light, bump/BSDF and display response. '
                           'Several source-bright floor samples remain blocked by native sill/wall strips. '
                           'Native left-wall clipping, floor contrast and actor shadows must be reviewed.')
    scene[MARKER] = VERSION
    scene['master_s13_sunlight_evidence'] = json.dumps(evidence,sort_keys=True)
    return evidence
