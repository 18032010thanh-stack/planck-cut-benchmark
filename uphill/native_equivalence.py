"""Exact point-frame native-state reuse; regenerate manifest when source changes."""
import hashlib
import json
import math
from pathlib import Path

def _number(value):
    """Exact float serialization; signed zero is visually and algebraically equal."""
    value = float(value)
    if not math.isfinite(value):
        raise ValueError('Nonfinite native state')
    return (0.0 if value == 0.0 else value).hex()


def _matrix(matrix):
    return [_number(x) for row in matrix for x in row]


def native_state(ctx):
    """All transform owners in current scene.evaluate, plus effective camera state.

    The source digest binds this explicit-owner list to the audited implementation.
    Hidden smoke records visibility only; it contributes no pixels or shadows.
    Active smoke is included even when outside the camera's direct view, since it
    may contribute shadows, reflections or indirect light.
    """
    scene, camera, cars, controls = (ctx[k] for k in ('scene','camera','cars','cabin'))
    if scene.get('actor_free') is not True:
        raise ValueError('This reuse signature covers the actor-free environment only')
    if getattr(scene.render, 'use_motion_blur', False):
        raise ValueError('Motion blur requires shutter-interval state, not point-frame equivalence')
    if getattr(scene.cycles, 'use_animated_seed', False):
        raise ValueError('Animated sampling seed would vary between aliased frames')
    owners = [cars['hero'], cars['pickup'], cars['skyline'], *cars['traffic'],
              *cars['hero_wheels'], controls['steering'], controls['gear'],
              *controls['pedals'].values()]
    result = {
        'objects': {o.name: {'matrix_world':_matrix(o.matrix_world),
                             'matrix_basis':_matrix(o.matrix_basis),
                             'hide_render':bool(o.hide_render)} for o in owners},
        'camera': {'matrix_world':_matrix(camera.matrix_world)},
        'smoke': {},
        'samples':int(scene.cycles.samples), 'seed':int(scene.cycles.seed),
        'animated_seed':False, 'motion_blur':False,
    }
    data = camera.data
    for field in ('lens','sensor_width','sensor_height','shift_x','shift_y','clip_start','clip_end','ortho_scale'):
        result['camera'][field] = _number(getattr(data,field))
    result['camera']['type'] = data.type
    result['camera']['sensor_fit'] = data.sensor_fit
    result['camera']['dof_enabled'] = bool(data.dof.use_dof)
    if data.dof.use_dof:
        for field in ('focus_distance','aperture_fstop','aperture_rotation','aperture_ratio'):
            result['camera']['dof_'+field] = _number(getattr(data.dof,field))
        result['camera']['dof_aperture_blades'] = int(data.dof.aperture_blades)
        focus = data.dof.focus_object
        result['camera']['dof_focus_object'] = None if focus is None else {
            'name':focus.name,'matrix_world':_matrix(focus.matrix_world)}
    for puff in ctx['smoke']:
        visible = not puff.hide_render
        result['smoke'][puff.name] = {'visible':visible}
        if visible:
            result['smoke'][puff.name]['matrix_world'] = _matrix(puff.matrix_world)
    return result


def encode_state(ctx):
    return json.dumps(native_state(ctx),sort_keys=True,separators=(',',':')).encode()



def load_equivalence(repo, request):
    """Pure validation; caller still evaluates and compares actual alias states."""
    if not request.get('native_equivalence_manifest'):
        return None
    if request['stage'] not in {'production','scoped-repair'}:
        raise ValueError('Native equivalence requires production or an explicit scoped repair')
    path=(repo/request['native_equivalence_manifest']).resolve()
    if not path.is_relative_to(repo.resolve()):
        raise ValueError('Equivalence manifest must be in the source checkout')
    manifest=json.loads(path.read_text())
    if manifest['schema'] != 'uphill.native-equivalence-audit/v1':
        raise ValueError('Unexpected native equivalence schema')
    for name, expected in manifest['source_hashes'].items():
        if hashlib.sha256((repo/name).read_bytes()).hexdigest()!=expected:
            raise ValueError('Regenerate equivalence after source change: '+name)
    if request.get('samples',32) != manifest['settings']['samples']:
        raise ValueError('Regenerate equivalence for the production sample settings')
    mapping={int(f):int(rep) for f,rep in manifest['frame_to_representative'].items()}
    if set(mapping)!=set(range(1,455)):
        raise ValueError('Equivalence must describe all 454 frames')
    job_by_frame={}
    for job in request['jobs']:
        for frame in job['frames']:
            if frame in job_by_frame:raise ValueError('Duplicate requested output')
            job_by_frame[frame]=job['id']
        positions={frame:i for i,frame in enumerate(job['frames'])}
        for frame in job['frames']:
            rep=mapping[frame]
            if rep not in positions or positions[rep]>positions[frame]:
                raise ValueError('Keep the representative before all its aliases in one worker')
    if request['stage']=='production' and set(job_by_frame)!=set(range(1,455)):
        raise ValueError('Production request must retain all 454 output positions')
    if not job_by_frame or not set(job_by_frame)<=set(mapping):
        raise ValueError('Requested frame scope must be a nonempty subset of the audited film')
    for frame,rep in mapping.items():
        if frame not in job_by_frame:
            continue
        if mapping[rep]!=rep or job_by_frame[frame]!=job_by_frame[rep]:
            raise ValueError('Equivalence groups must remain indivisible between workers')
    return {'mapping':mapping,'manifest_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'manifest_file':path.relative_to(repo).as_posix()}
