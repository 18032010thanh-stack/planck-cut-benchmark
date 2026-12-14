"""World-anchored analytic VDB wake with birth-indexed R12 eddies.

Original tire histories, native volume resources and portable sidecars are
retained. Continuous swept capsules and absolute extinction erosion are
replaced by finite age-driven eddies and coherent spatial air channels.
Camera, shared lights, vehicle and render profile remain protected.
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
from . import departure_smoke_eddies as eddy_source


VERSION = 'V01_S23_ANALYTIC_SPARSE_VDB_R18_COHERENT_FILAMENTS'
VOXEL_SIZE_M = .040
DENSITY_GAIN = 3.2
CLEAR_DENSITY_BELOW = 1e-4  # Only numerical storage cleanup, not morphology.
S23_MINIMUM_VOLUME_BOUNCES = 2
FILAMENT_MASS_SCALE = 2.25
SMOKE_COLOR = (.94, .95, .96, 1.)
MAX_DENSE_VOXELS = 12000000
CONVERTER_TIMEOUT_SECONDS = 180


def _smooth(values):
    return eddy_source.smooth(values)


def history_identity(state):
    payload = {k: state[k] for k in ('birth_frames', 'tire_tracks_world_m',
                                     'rear_contact_car_local_m')}
    return hashlib.sha256(json.dumps(payload, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def field_state_from_history(state):
    """Compact eddy domain; original tire birth poses remain immutable."""
    import numpy as np
    if state is None:
        return None
    result = {key: copy.deepcopy(state[key]) for key in (
        'frame', 'reference_range', 'birth_frames', 'tire_tracks_world_m',
        'rear_contact_car_local_m', 'oldest_age_seconds', 'segments_per_track',
        'no_fixed_origin_drift_stream', 'preroll_inference')}
    for key in ('emission_birth_frames', 'emission_tire_tracks_world_m'):
        if key in state:
            result[key] = copy.deepcopy(state[key])
    result['eddies'] = eddy_source.release_eddies(result)
    low, high = eddy_source.bounded_support(result, VOXEL_SIZE_M)
    origin = np.floor(low/VOXEL_SIZE_M)*VOXEL_SIZE_M
    shape = np.ceil((high-origin)/VOXEL_SIZE_M).astype(int)+1
    if np.prod(shape) > MAX_DENSE_VOXELS:
        raise RuntimeError('S23 VDB field exceeded its bounded memory budget')
    result.update(recipe=VERSION, history_sha256=history_identity(state),
        voxel_size_m=VOXEL_SIZE_M, grid_origin_world_m=origin.tolist(),
        shape_xyz=shape.tolist(),
        grid_last_sample_world_m=(origin+(shape-1)*VOXEL_SIZE_M).tolist(),
        xy_bounds_world_m=[origin[:2].tolist(), (origin+(shape-1)*VOXEL_SIZE_M)[:2].tolist()],
        world_z_bounds_m=[float(origin[2]), float(origin[2]+(shape[2]-1)*VOXEL_SIZE_M)],
        density_profile={
            'kind': 'Finite birth-indexed anisotropic eddies with compact smooth support',
            'history_combination': 'MAXIMUM, not additive overlaps',
            'release_interval_frames': eddy_source.RELEASE_INTERVAL_FRAMES,
            'stable_birth_samples': 'Original unsimplified history, no future samples',
            'continuous_capsule_support_removed': True,
            'age_growth_advection_and_fade': True,
            'undiluted_age_seconds': eddy_source.UNDILUTED_AGE_SECONDS,
            'mature_cohort_dilution': 'Maturity ellipsoid-volume product / current product; young cores unchanged',
            'new_air_masks_or_changed_noise': True},
        noise_recipe={
            'kind': 'Coherent world 3D air channels plus finer boundary structure',
            'coarse_scale_per_m': 1.15, 'fine_scale_per_m': 3.80,
            'coarse_weight': .76, 'fine_weight': .24,
            'density_modulation': 'smoothstep(.36,.68,mix); zero floor',
            'filament_recipe': 'Multiply coherent world-space two-scale filaments; fixed2.25 mean-mass compensation',
            'filament_scales_per_m': [5.2,8.0],
            'filament_vertical_multipliers': [1.6,1.25],
            'filament_weights': [.7,.3],
            'filament_smooth_interval': [.44,.62],
            'filament_mass_scale': FILAMENT_MASS_SCALE,
            'world_drift_m_per_second': [.13, -.035, .07],
            'shader_4D_equivalence_claimed': False},
        density_topology_filter={
            'kind': 'Spatial air channels inside finite soft eddies, independent of density gain',
            'absolute_density_gate_removed': True,
            'positive_noise_floor_removed': True,
            'camera_space_mask_used': False},
        status='CANDIDATE_PENDING_NATIVE_R18_FILAMENTS_AND_CONTINUOUS_MOTION')
    return result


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
    # One coherent world field is shared by all eddies, so overlapping births
    # cannot fill each other's air channels. No threshold of density is used.
    elapsed = (state['frame']-500)/24.
    x, y, z = x-.13*elapsed, y+.035*elapsed, z-.07*elapsed
    mix = .76*_value_noise(x, y, z, 1.15, 10723)+.24*_value_noise(x, y, z, 3.8, 64891)
    coarse = _smooth((mix-.36)/.32)
    # The smallest lattice spacing has2.5 samples in the0.040m native grid;
    # native temporal aliasing still requires actual review. Both use the same world
    # advection as the large channels; no random seed or key changes perframe.
    # A single fixed compensation preserves near-original integrated mass;
    # there is no frame-dependent exposure, density fit or camera mask.
    fine = (.7*_value_noise(x,y,z*1.6,5.2,3917)
            +.3*_value_noise(x,y,z*1.25,8.0,9167))
    return coarse*_smooth((fine-.44)/.18)*FILAMENT_MASS_SCALE


def density_at_points(points, state, gain=None):
    """Pure analytic probe of the same finite field used in the VDB bake."""
    import numpy as np
    v = np.asarray(points, dtype=float)
    if state is None:
        return np.zeros(v.shape[:-1])
    support = eddy_source.support_at_points(v, state['eddies'])
    ground = _smooth((v[..., 2]-.006)/.054)
    result = support*ground*_modulation(v[..., 0], v[..., 1], v[..., 2], state)
    result *= DENSITY_GAIN if gain is None else float(gain)
    lo = np.asarray(state['grid_origin_world_m']); hi = np.asarray(state['grid_last_sample_world_m'])
    return np.where(np.all((v >= lo) & (v <= hi), axis=-1), result, 0.)


def bake_density(state, gain=None):
    """Bake bounded local eddy supports, then evaluate noise at active voxels."""
    import numpy as np
    started = time.perf_counter()
    gain = DENSITY_GAIN if gain is None else float(gain)
    shape = tuple(state['shape_xyz']); origin = np.asarray(state['grid_origin_world_m'])
    support = np.zeros(shape, dtype=np.float32)
    # Evaluate each cloud only inside its small conservative AABB. A single
    # full-domain scan per cloud would waste time along the long departure.
    for eddy in state['eddies']:
        if eddy['amplitude'] <= 0.:
            continue
        low, high = eddy_source.bounded_support({'eddies': [eddy]}, VOXEL_SIZE_M)
        first = np.maximum(0, np.floor((low-origin)/VOXEL_SIZE_M).astype(int))
        last = np.minimum(shape, np.ceil((high-origin)/VOXEL_SIZE_M).astype(int)+1)
        if np.any(last <= first):
            continue
        axes = [origin[i]+np.arange(first[i], last[i])*VOXEL_SIZE_M for i in range(3)]
        xyz = np.stack(np.meshgrid(*axes, indexing='ij'), axis=-1)
        local = eddy_source.support_at_points(xyz, [eddy]).astype(np.float32)
        slices = tuple(slice(int(a), int(b)) for a, b in zip(first, last))
        np.maximum(support[slices], local, out=support[slices])
    active = np.nonzero(support > 0.)
    xyz = [origin[i]+active[i]*VOXEL_SIZE_M for i in range(3)]
    values = support[active].astype(float)*gain
    values *= _smooth((xyz[2]-.006)/.054)*_modulation(*xyz, state)
    values[values < CLEAR_DENSITY_BELOW] = 0.
    density = np.zeros(shape, dtype=np.float32)
    density[active] = values.astype(np.float32)
    if not np.isfinite(density).all() or not np.any(density > 0):
        raise RuntimeError('S23 analytic VDB bake is empty or non-finite')
    positive = density > 0
    proof = {'recipe': VERSION, 'frame_zero_based': int(state['frame']),
        'history_sha256': state['history_sha256'], 'shape_xyz': list(shape),
        'grid_origin_world_m': origin.tolist(), 'voxel_size_m': VOXEL_SIZE_M,
        'field_xyz_sha256': hashlib.sha256(density.tobytes()).hexdigest(),
        'axis_order': 'array[i,j,k] maps to VDB index(i,j,k) and native world XYZ',
        'density_gain': gain, 'peak_density_per_m': float(density.max()),
        'density_volume_integral_m2': float(density.astype(float).sum()*VOXEL_SIZE_M**3),
        'dense_voxels': int(density.size), 'active_voxels': int(positive.sum()),
        'active_fraction': float(positive.mean()), 'dense_bytes': int(density.nbytes),
        'eddy_count': len(state['eddies']), 'clear_below_per_m': CLEAR_DENSITY_BELOW,
        'density_topology_filter': copy.deepcopy(state['density_topology_filter']),
        'density_calibration': {
            'basis': 'R18 coherent filaments retain R12 birth histories, support and age dilution. One fixed2.25 mass compensation is calibrated against the actual515 baseline field and independently checked over the shot; no source alpha or visual match is inferred.',
            'fixed_global_gain': DENSITY_GAIN,
            'production_field_camera_dependent': False,
            'native_canary_frames': [515, 522, 530]},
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
    receipt = {'schema': VERSION, 'status': 'CANDIDATE_FILAMENTS_PENDING_NATIVE_515_AND_FULL_MOTION',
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
            'reason': 'Actual AE plumes remained grey and smooth. Permit one more physical volume interaction together with the fixed filament field; no emission or shadow disable'},
        'camera_world_m': camera_world, 'camera_density': camera_density,
        'smoke_color_linear': list(SMOKE_COLOR), 'emission_strength': 0.,
        'build_convert_import_pack_seconds': round(time.perf_counter()-started, 4),
        'reference_pixels_used': False, 'simulation_state_required': False,
        'speedup_claimed': False}
    medium['departure_smoke_diagnostics_json'] = json.dumps(receipt, sort_keys=True)
    return receipt
