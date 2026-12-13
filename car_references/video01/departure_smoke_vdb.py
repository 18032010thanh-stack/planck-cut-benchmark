"""World-anchored analytic VDB wake, replacing the rejected S23 atlas shader.

The exact existing two rear-tire histories are retained.  Density morphology
is a declared new two-scale value-noise recipe, not a claimed 4D Noise bake.
The R03 correction removes weak connecting density while preserving the
existing billow cores. Camera, lights, vehicle, samples and voxel spacing stay
fixed; one explicitly recorded S23 volume bounce allows bounded scattering.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from . import departure_smoke_refinement as history_source


VERSION = 'V01_S23_ANALYTIC_SPARSE_VDB_R03_SEPARATED_BILLOWS'
VOXEL_SIZE_M = .040
DENSITY_GAIN = 4.6  # Retain R02 core gain; R03 carves unsupported inter-billow density.
CLEAR_DENSITY_BELOW = 1e-4
# Actual R07 fields at rho1.0/m contain7 lobes in F515 and16 in F530; their
# .05/.5 supports instead formed the continuous blanket seen in the movie.
# The largest density due solely to the old positive noise floor is only
# .18*.86*4.6=.71208/m, so the clear threshold removes that floor completely.
BILLOW_CLEAR_DENSITY_PER_M = 1.0
BILLOW_PRESERVE_DENSITY_PER_M = 1.5
S23_MINIMUM_VOLUME_BOUNCES = 1
SMOKE_COLOR = (.94, .95, .96, 1.)
MAX_DENSE_VOXELS = 12000000
CONVERTER_TIMEOUT_SECONDS = 180


def _smooth(values):
    import numpy as np
    x = np.clip(values, 0., 1.)
    return x*x*(3.-2.*x)


def history_identity(state):
    payload = {k: state[k] for k in ('birth_frames', 'tire_tracks_world_m',
                                     'rear_contact_car_local_m')}
    return hashlib.sha256(json.dumps(payload, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def field_state_from_history(state):
    """Pure new density domain; tire centers and birth times are untouched."""
    import numpy as np
    if state is None:
        return None
    result = {key: copy.deepcopy(state[key]) for key in (
        'frame', 'reference_range', 'birth_frames', 'tire_tracks_world_m',
        'rear_contact_car_local_m', 'oldest_age_seconds', 'segments_per_track',
        'no_fixed_origin_drift_stream', 'preroll_inference')}
    age = float(state['oldest_age_seconds'])
    radius = .17+.48*math.sqrt(age)
    centre = .14+.14*age
    sigma = .13+.14*age
    points = np.asarray(state['tire_tracks_world_m']).reshape(-1, 3)
    low = np.r_[points[:, :2].min(axis=0)-radius-.12, 0.0]
    high = np.r_[points[:, :2].max(axis=0)+radius+.12, centre+3.5*sigma]
    origin = np.floor(low/VOXEL_SIZE_M)*VOXEL_SIZE_M
    shape = np.ceil((high-origin)/VOXEL_SIZE_M).astype(int)+1
    if np.prod(shape) > MAX_DENSE_VOXELS:
        raise RuntimeError('S23 VDB field exceeded its bounded memory budget')
    result.update(recipe=VERSION, history_sha256=history_identity(state),
                  voxel_size_m=VOXEL_SIZE_M, grid_origin_world_m=origin.tolist(),
                  shape_xyz=shape.tolist(),
                  grid_last_sample_world_m=(origin+(shape-1)*VOXEL_SIZE_M).tolist(),
                  xy_bounds_world_m=[origin[:2].tolist(),
                      (origin+(shape-1)*VOXEL_SIZE_M)[:2].tolist()],
                  world_z_bounds_m=[float(origin[2]),
                      float(origin[2]+(shape[2]-1)*VOXEL_SIZE_M)],
                  density_profile={'radius': '.17+.48*sqrt(age_seconds)',
                      'centre_height': '.14+.14*age_seconds',
                      'vertical_sigma': '.13+.14*age_seconds',
                      'history_combination': 'MAXIMUM, not additive overlaps',
                      'purpose': 'Low spreading billows observed in F515 and F530; growth is inferred'},
                  noise_recipe={'kind': 'Deterministic 3D quintic value noise; two scales',
                      'coarse_scale_per_m': 1.25, 'fine_scale_per_m': 3.80,
                      'coarse_weight': .68, 'fine_weight': .32,
                      'density_modulation': '.18+.82*smoothstep(.30,.72,mix)',
                      'world_drift_m_per_second': [.07, -.04, .09],
                      'shader_4D_equivalence_claimed': False},
                  density_topology_filter={
                      'kind': 'Core-preserving smooth extinction gate after the world field',
                      'clear_at_or_below_per_m': BILLOW_CLEAR_DENSITY_PER_M,
                      'unchanged_at_or_above_per_m': BILLOW_PRESERVE_DENSITY_PER_M,
                      'noise_floor_only_upper_bound_per_m': .18*.86*DENSITY_GAIN,
                      'purpose': 'Source-visible road gaps and separated billows; no camera-space mask'},
                  status='CANDIDATE_PENDING_NATIVE_VDB_IMPORT_PACKING_IMAGE_AND_MOTION')
    return result


def _xy_envelope(x, y, state):
    import numpy as np
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    density = np.zeros_like(x)
    centre = np.zeros_like(x)
    sigma = np.full_like(x, .13)
    births = state['birth_frames']
    for track in state['tire_tracks_world_m']:
        for i, (a, b) in enumerate(zip(track, track[1:])):
            dx, dy = b[0]-a[0], b[1]-a[1]
            length2 = dx*dx+dy*dy
            u = np.clip(((x-a[0])*dx+(y-a[1])*dy)/length2, 0., 1.) if length2 > 1e-12 else np.zeros_like(x)
            age = np.maximum(0., (state['frame']-(births[i]+u*(births[i+1]-births[i])))/24.)
            radius = .17+.48*np.sqrt(age)
            r2 = (x-a[0]-u*dx)**2+(y-a[1]-u*dy)**2
            radial = np.clip(1.-r2/(radius*radius), 0., 1.)**1.5
            weight = _smooth(age/.075)*_smooth((1.95-age)/.55)
            candidate = weight*(.86-.19*np.minimum(age/1.65, 1.))*radial
            chosen = candidate > density
            density = np.where(chosen, candidate, density)
            centre = np.where(chosen, .14+.14*age, centre)
            sigma = np.where(chosen, .13+.14*age, sigma)
    return density, centre, sigma


def _hash_corner(x, y, z, seed):
    import numpy as np
    mask = np.uint64(0xffffffff)
    n = ((x.astype(np.int64).astype(np.uint64)*np.uint64(73856093)) ^
         (y.astype(np.int64).astype(np.uint64)*np.uint64(19349663)) ^
         (z.astype(np.int64).astype(np.uint64)*np.uint64(83492791)) ^ np.uint64(seed)) & mask
    n = (n ^ (n >> np.uint64(13)))*np.uint64(1274126177) & mask
    n = n ^ (n >> np.uint64(16))
    return (n & mask).astype(np.float64)/4294967295.


def _value_noise(x, y, z, scale, seed):
    import numpy as np
    x, y, z = np.broadcast_arrays(np.asarray(x)*scale, np.asarray(y)*scale,
                                  np.asarray(z)*scale)
    base = [np.floor(v).astype(np.int64) for v in (x, y, z)]
    fraction = [v-b for v, b in zip((x, y, z), base)]
    fade = [v*v*v*(v*(v*6.-15.)+10.) for v in fraction]
    value = np.zeros_like(x, dtype=float)
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                weight = (fade[0] if a else 1.-fade[0])*(fade[1] if b else 1.-fade[1])*(fade[2] if c else 1.-fade[2])
                value += weight*_hash_corner(base[0]+a, base[1]+b, base[2]+c, seed)
    return value


def _modulation(x, y, z, state):
    elapsed = (state['frame']-500)/24.
    x, y, z = x+.07*elapsed, y-.04*elapsed, z+.09*elapsed
    mix = .68*_value_noise(x, y, z, 1.25, 10723)+.32*_value_noise(x, y, z, 3.8, 64891)
    return .18+.82*_smooth((mix-.30)/.42)


def _separate_billow_density(values):
    """Remove connecting wings; dense source-field cores remain exactly equal."""
    weight=_smooth((values-BILLOW_CLEAR_DENSITY_PER_M)/
                   (BILLOW_PRESERVE_DENSITY_PER_M-BILLOW_CLEAR_DENSITY_PER_M))
    return values*weight


def density_at_points(points, state, gain=None):
    """Pure analytic density probe, including the declared new noise."""
    import numpy as np
    v = np.asarray(points, dtype=float)
    if state is None:
        return np.zeros(v.shape[:-1])
    density, centre, sigma = _xy_envelope(v[..., 0], v[..., 1], state)
    ground = _smooth((v[..., 2]-.006)/.054)
    result = density*np.exp(-.5*((v[..., 2]-centre)/sigma)**2)*ground
    result *= _modulation(v[..., 0], v[..., 1], v[..., 2], state)
    result *= DENSITY_GAIN if gain is None else float(gain)
    result = _separate_billow_density(result)
    lo = np.asarray(state['grid_origin_world_m']); hi = np.asarray(state['grid_last_sample_world_m'])
    return np.where(np.all((v >= lo) & (v <= hi), axis=-1), result, 0.)


def bake_density(state, gain=None):
    """One scalar XYZ field; noise evaluated once per active voxel, not per ray."""
    import numpy as np
    started = time.perf_counter()
    gain = DENSITY_GAIN if gain is None else float(gain)
    shape = tuple(state['shape_xyz']); origin = np.asarray(state['grid_origin_world_m'])
    xs = origin[0]+np.arange(shape[0])*VOXEL_SIZE_M
    ys = origin[1]+np.arange(shape[1])*VOXEL_SIZE_M
    x, y = np.meshgrid(xs, ys, indexing='ij')
    peak, centre, sigma = _xy_envelope(x, y, state)
    active_xy = peak > 0.
    ax, ay = x[active_xy], y[active_xy]
    ap, ac, az = peak[active_xy], centre[active_xy], sigma[active_xy]
    density = np.zeros(shape, dtype=np.float32)
    for k in range(shape[2]):
        z = origin[2]+k*VOXEL_SIZE_M
        ground = float(_smooth((z-.006)/.054))
        if ground == 0.:
            continue
        values = gain*ap*np.exp(-.5*((z-ac)/az)**2)*ground*_modulation(ax, ay, z, state)
        values = _separate_billow_density(values)
        values[values < CLEAR_DENSITY_BELOW] = 0.
        density[:, :, k][active_xy] = values.astype(np.float32)
    if not np.isfinite(density).all() or not np.any(density > 0):
        raise RuntimeError('S23 analytic VDB bake is empty or non-finite')
    active = density > 0
    proof = {'recipe': VERSION, 'frame_zero_based': int(state['frame']),
             'history_sha256': state['history_sha256'], 'shape_xyz': list(shape),
             'grid_origin_world_m': origin.tolist(), 'voxel_size_m': VOXEL_SIZE_M,
             'field_xyz_sha256': hashlib.sha256(density.tobytes()).hexdigest(),
             'axis_order': 'array[i,j,k] maps to VDB index(i,j,k) and native world XYZ',
             'density_gain': gain, 'peak_density_per_m': float(density.max()),
             'density_volume_integral_m2': float(density.astype(float).sum()*VOXEL_SIZE_M**3),
             'dense_voxels': int(density.size), 'active_voxels': int(active.sum()),
             'active_fraction': float(active.mean()), 'dense_bytes': int(density.nbytes),
             'clear_below_per_m': CLEAR_DENSITY_BELOW,
             'density_topology_filter': copy.deepcopy(state['density_topology_filter']),
             'density_calibration': {
                 'basis': 'R02 core gain retained; R03 topology filter evaluated against dense-billow and clear-road rays. Source alpha is not measurable from one composite.',
                 'witness_pixels_720': [[300, 1050], [500, 1200], [600, 1050]],
                 'historical_R02_unscaled_analytic_tau_before_filter': [.525188, .169292, .336732],
                 'historical_R02_inferred_median_tau_target': 1.55,
                 'historical_tau_not_claimed_for_R03': True,
                 'fixed_global_gain': DENSITY_GAIN,
                 'production_field_camera_dependent': False},
             'bake_seconds': round(time.perf_counter()-started, 4),
             'source_pixels_used': False, 'simulation_or_previous_frame_needed': False}
    return density, proof


def validate_packed_volume_resources():
    """Verify the canonical disk sidecar and its optional archived packed bytes.

    Blender4.3.2 BKE_volume_load requires the filesystem path even when a
    Volume has packed_file bytes.  Packing is not a replacement for this file.
    The root driver performs the final relative-path handoff immediately before
    saving, and validates the packaged relative file after reopening the blend.
    """
    import bpy
    scene_dir_value = os.environ.get('CAR_NATIVE_SCENE_DIR')
    if not scene_dir_value:
        raise RuntimeError('CAR_NATIVE_SCENE_DIR is required for portable VDB resources')
    scene_dir = Path(scene_dir_value).resolve()
    results = []
    for volume in bpy.data.volumes:
        if volume.get('departure_smoke_vdb') != VERSION:
            continue
        relative = volume.get('artifact_relative_vdb_path', '')
        relative_path = Path(relative)
        if (relative_path.is_absolute() or '..' in relative_path.parts or
                len(relative_path.parts) != 2 or relative_path.parts[0] != 'volumes' or
                relative_path.suffix != '.vdb'):
            raise RuntimeError('S23 VDB sidecar does not have a canonical artifact-relative path')
        sidecar = (scene_dir/relative_path).resolve()
        if not sidecar.is_relative_to(scene_dir/'volumes') or not sidecar.is_file():
            raise RuntimeError('S23 canonical VDB sidecar is absent from the scene artifact')
        sidecar_sha = hashlib.sha256(sidecar.read_bytes()).hexdigest()
        if sidecar_sha != volume.get('source_vdb_sha256'):
            raise RuntimeError('S23 canonical VDB sidecar differs from the converter identity')
        runtime_path = Path(bpy.path.abspath(volume.filepath)).resolve()
        if runtime_path != sidecar:
            raise RuntimeError('S23 native Volume still points outside its declared canonical sidecar')
        if not volume.packed_file:
            raise RuntimeError('S23 VDB resource is not packed')
        packed_sha = hashlib.sha256(volume.packed_file.data).hexdigest()
        if packed_sha != sidecar_sha:
            raise RuntimeError('S23 archived packed bytes differ from its canonical VDB sidecar')
        if not volume.grids.load():
            raise RuntimeError('S23 canonical VDB grid load failed: '+volume.grids.error_message)
        if volume.grids.error_message:
            raise RuntimeError('S23 canonical VDB reported a grid error: '+volume.grids.error_message)
        grids = list(volume.grids)
        if len(grids) != 1 or grids[0].name != 'density':
            raise RuntimeError('S23 VDB does not expose exactly the density grid')
        results.append({'volume': volume.name, 'grid': grids[0].name,
                        'packed_sha256': packed_sha, 'grid_count': len(grids),
                        'packed_bytes': volume.packed_file.size,
                        'artifact_relative_vdb_path': relative_path.as_posix(),
                        'sidecar_sha256': sidecar_sha, 'sidecar_bytes': sidecar.stat().st_size,
                        'runtime_storage': 'DISK_SIDECAR; packed bytes are archival',
                        'native_filepath_is_relative': volume.filepath.startswith('//')})
    return results


def _material():
    import bpy
    mat = bpy.data.materials.new('S23 explicit VDB white-scattering density')
    mat.use_nodes = True; mat.cycles.homogeneous_volume = False
    mat.cycles.volume_step_rate = 1.0
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    info = nodes.new('ShaderNodeVolumeInfo')
    principled = nodes.new('ShaderNodeVolumePrincipled')
    output = nodes.new('ShaderNodeOutputMaterial')
    principled.inputs['Density Attribute'].default_value = ''
    principled.inputs['Color Attribute'].default_value = ''
    principled.inputs['Color'].default_value = SMOKE_COLOR
    principled.inputs['Absorption Color'].default_value = (0., 0., 0., 1.)
    principled.inputs['Anisotropy'].default_value = .10
    principled.inputs['Emission Strength'].default_value = 0.
    links.new(info.outputs['Density'], principled.inputs['Density'])
    links.new(principled.outputs['Volume'], output.inputs['Volume'])
    if not principled.inputs['Density'].is_linked or principled.inputs['Density Attribute'].default_value:
        raise RuntimeError('S23 VDB density is missing or could be multiplied twice')
    return mat


def refine_departure_smoke(camera, frame, pose_at_progress, legacy_diagnostics=None):
    """Drop-in replacement for the rejected helper; call after legacy S23 puffs."""
    base = history_source.departure_smoke_state(frame, pose_at_progress)
    if base is None:
        return {'status': 'SKIPPED_OUTSIDE_S23', 'frame': int(frame), 'scene_mutated': False}
    import bpy
    import numpy as np
    started = time.perf_counter(); scene = bpy.context.scene
    if any(obj.get('departure_smoke_vdb') == VERSION for obj in scene.objects):
        raise RuntimeError('S23 VDB refinement already applied')
    retired = [obj for obj in scene.objects if obj.type == 'MESH'
        and obj.name.startswith('Deterministic rear tire smoke')
        and 'birth_phase' in obj and 'age_phase' in obj
        and abs(float(obj.get('reference_smoke_radius_scale', 0.))-2.2) < 1e-6
        and any(mat and mat.use_nodes and any(n.bl_idname == 'ShaderNodeVolumePrincipled'
                for n in mat.node_tree.nodes) for mat in obj.data.materials)]
    if not retired:
        raise RuntimeError('S23 VDB expects the identified legacy radius2.2 tire streams')
    bpy.context.view_layer.update()
    settings_before = history_source._settings(scene, camera)
    # R07 used single scattering and its bright-albedo cores still read gray.
    # One additional permitted volume interaction is scoped to this shot;
    # never reduce a larger setting selected by another accepted workflow.
    scene.cycles.volume_bounces=max(int(scene.cycles.volume_bounces),S23_MINIMUM_VOLUME_BOUNCES)
    expected_settings=copy.deepcopy(settings_before)
    expected_settings['volume_bounces']=int(scene.cycles.volume_bounces)
    retired_set = set(retired)
    preserved = [(obj, tuple(v for row in obj.matrix_world for v in row))
                 for obj in scene.objects if obj not in retired_set]
    retired_names = [obj.name for obj in retired]
    state = field_state_from_history(base)
    if state['history_sha256'] != history_identity(base):
        raise RuntimeError('S23 VDB changed the original tire histories')
    density, field_proof = bake_density(state)
    converter = Path(__file__).with_name('departure_smoke_vdb_convert.py')
    python = os.environ.get('CAR_OPENVDB_PYTHON', '/usr/bin/python3')
    scene_dir_value = os.environ.get('CAR_NATIVE_SCENE_DIR')
    if not scene_dir_value:
        raise RuntimeError('CAR_NATIVE_SCENE_DIR must be provided by the render driver')
    scene_dir = Path(scene_dir_value).resolve()
    sidecar_dir = scene_dir/'volumes'
    sidecar_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='s23-native-vdb-') as directory:
        folder = Path(directory)
        array_path, meta_path = folder/'density.npy', folder/'field.json'
        vdb_path, proof_path = folder/'density.vdb', folder/'conversion.json'
        np.save(array_path, density, allow_pickle=False)
        meta_path.write_text(json.dumps(field_proof, sort_keys=True))
        command = [python, str(converter), '--input', str(array_path), '--output', str(vdb_path),
                   '--metadata', str(meta_path), '--receipt', str(proof_path)]
        completed = subprocess.run(command, check=False, capture_output=True, text=True,
                                   timeout=CONVERTER_TIMEOUT_SECONDS)
        if completed.returncode != 0:
            raise RuntimeError('System-Python OpenVDB converter failed: '+completed.stderr[-4000:])
        conversion = json.loads(proof_path.read_text())
        if conversion['field_xyz_sha256'] != field_proof['field_xyz_sha256']:
            raise RuntimeError('S23 converter returned a different source field')
        relative_vdb = ('volumes/V01_S23_density_F%06d_%s.vdb' %
                        (frame, conversion['vdb_sha256'][:20]))
        canonical_vdb = scene_dir/relative_vdb
        if canonical_vdb.exists():
            if hashlib.sha256(canonical_vdb.read_bytes()).hexdigest() != conversion['vdb_sha256']:
                raise RuntimeError('S23 canonical VDB filename collides with different serialized bytes')
        else:
            pending = canonical_vdb.with_suffix('.pending')
            try:
                shutil.copyfile(vdb_path, pending)
                if hashlib.sha256(pending.read_bytes()).hexdigest() != conversion['vdb_sha256']:
                    raise RuntimeError('VDB sidecar changed while copying to the artifact directory')
                os.replace(pending, canonical_vdb)
            finally:
                if pending.exists():
                    pending.unlink()
        bpy.ops.object.volume_import(filepath=str(canonical_vdb), use_sequence_detection=False,
            relative_path=False,
            align='WORLD', location=(0., 0., 0.), rotation=(0., 0., 0.), scale=(1., 1., 1.))
        medium = bpy.context.object
        if medium is None or medium.type != 'VOLUME':
            raise RuntimeError('OpenVDB import did not create a native Volume')
        medium.name = 'S23 native analytic sparse tire-wake VDB'
        volume = medium.data
        medium['departure_smoke_vdb'] = VERSION
        medium['reference_role'] = 'Source-observed white tire wake with native world depth'
        volume['departure_smoke_vdb'] = VERSION
        volume['source_vdb_sha256'] = conversion['vdb_sha256']
        volume['source_field_xyz_sha256'] = field_proof['field_xyz_sha256']
        volume['artifact_relative_vdb_path'] = relative_vdb
        volume['runtime_requires_disk_sidecar'] = True
        volume.materials.clear(); volume.materials.append(_material())
        if hasattr(volume.render, 'step_size'):
            volume.render.step_size = 0.0  # Native voxel-derived step, not old AABB fallback.
        bpy.context.view_layer.update()
        if not np.allclose(np.asarray(medium.matrix_world), np.eye(4), rtol=0, atol=1e-7):
            raise RuntimeError('S23 world-space VDB received an extra object transform')
        bpy.ops.file.pack_all()
        packed_proofs = validate_packed_volume_resources()
        if len(packed_proofs) != 1:
            raise RuntimeError('S23 native packed volume count is not one')
    # Only the converter's temporary source is gone.  Blender4.3.2 loads grids
    # from the canonical artifact sidecar, never from Volume.packed_file alone.
    volume.grids.unload()
    if not volume.grids.load():
        raise RuntimeError('Canonical VDB sidecar reload failed: '+volume.grids.error_message)
    packed_proofs = validate_packed_volume_resources()
    for obj in retired:
        mesh = obj.data; materials = list(mesh.materials)
        bpy.data.objects.remove(obj, do_unlink=True)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
        for material in materials:
            if material and material.users == 0:
                bpy.data.materials.remove(material)
    bpy.context.view_layer.update()
    if expected_settings != history_source._settings(scene, camera):
        raise RuntimeError('S23 VDB changed settings beyond its declared minimum volume bounce')
    for obj, matrix in preserved:
        if tuple(v for row in obj.matrix_world for v in row) != matrix:
            raise RuntimeError('S23 VDB moved a pre-existing scene object')
    camera_world = list(camera.matrix_world.translation)
    camera_density = float(density_at_points([camera_world], state)[0])
    if camera_density != 0.:
        raise RuntimeError('S23 wake unexpectedly contains the camera')
    receipt = {'schema': VERSION, 'status': 'CANDIDATE_PENDING_NATIVE_515_522_530_AND_FULL_MOTION',
        'module_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'converter_sha256': hashlib.sha256(converter.read_bytes()).hexdigest(),
        'state': state, 'field': field_proof, 'conversion': conversion,
        'packed_volume_resources': packed_proofs,
        'canonical_sidecar_reload_after_converter_temp_removal': True,
        'artifact_relative_vdb_path': relative_vdb,
        'runtime_requires_disk_sidecar': True,
        'relative_filepath_handoff': 'Root driver sets //artifact_relative_vdb_path immediately before save; reload only after reopen',
        'packed_memory_only_loading_claimed': False,
        'native_volume_object': medium.name, 'native_shader_nodes': 3,
        'explicit_density_wiring': 'VolumeInfo.Density -> Principled.Density; Density Attribute empty',
        'density_attribute_double_multiplication': False,
        'native_volume_step': 'Automatic from0.040m VDB voxel; material rate1; scene step unchanged',
        'retired_puff_count': len(retired), 'retired_object_ids': retired_names,
        'legacy_diagnostics_superseded': copy.deepcopy(legacy_diagnostics),
        'rejected_atlas_evidence': {'F515_sampling_render_seconds': 384.773,
            'F515_sampling_total_seconds': 423.655,
            'result': 'No useful visibility gain; source retained and density default not blamed'},
        'preserved_object_pose_count': len(preserved),
        'camera_render_settings_before': settings_before,
        'camera_render_settings_after': expected_settings,
        'only_declared_render_setting_change': {
            'volume_bounces_before': settings_before['volume_bounces'],
            'volume_bounces_after': expected_settings['volume_bounces'],
            'scope': 'S23 only; samples, resolution, device, camera, color management and volume step preserved',
            'reason': 'R07 white-albedo cores appeared gray under single scattering; bounded physical scattering, no emission or shadow disable'},
        'camera_world_m': camera_world, 'camera_density': camera_density,
        'smoke_color_linear': list(SMOKE_COLOR), 'emission_strength': 0.,
        'build_convert_import_pack_seconds': round(time.perf_counter()-started, 4),
        'reference_pixels_used': False, 'simulation_state_required': False,
        'speedup_claimed': False}
    medium['departure_smoke_diagnostics_json'] = json.dumps(receipt, sort_keys=True)
    return receipt
