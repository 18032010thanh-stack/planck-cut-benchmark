"""Inactive native VDB bridge for the frozen common physical-clock field.

The converter, voxel size, density recipe and volume material remain exact.
This module creates a fresh field after actual widened-tread/road validation;
it does not relabel an old VDB or retire already-built production smoke.
"""
from copy import deepcopy
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import time

from . import departure_physical_clock_r15 as CLOCK
from . import departure_physical_smoke_r15 as SMOKE
from . import departure_smoke_vdb as FIELD
from . import departure_smoke_refinement as SETTINGS

VERSION = 'V01_R15_PHYSICAL_CLOCK_NATIVE_VDB_01'
CONVERTER_SHA256 = '57208f26e8432f557efcddaaa68a55cecf9885457c85aeeeeb97e0798bb0d534'
SETTINGS_SHA256 = '4db897db8e9ed77b826ace04a9b0c9ca5c29531eadaea5d9f3b508981befe66e'


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def converter_metadata(state, field_proof):
    """Extend, never mutate, the pure bake receipt with the converter contract."""
    SMOKE._validate_field(state)
    same = ('frame_zero_based', 'physical_time_seconds', 'clock_contract_sha256',
            'history_sha256', 'eddy_sha256', 'shape_xyz', 'grid_origin_world_m', 'voxel_size_m')
    if field_proof.get('schema') != SMOKE.VERSION or any(field_proof.get(k) != state[k] for k in same):
        raise RuntimeError('Physical converter metadata has mixed field/history provenance')
    if (field_proof.get('density_gain') != FIELD.DENSITY_GAIN
            or field_proof.get('clear_below_per_m') != FIELD.CLEAR_DENSITY_BELOW
            or not isinstance(field_proof.get('field_xyz_sha256'), str)
            or len(field_proof['field_xyz_sha256']) != 64):
        raise RuntimeError('Physical converter metadata has changed field units or identity')
    result = deepcopy(field_proof)
    result.update(recipe=SMOKE.VERSION, native_bridge_schema=VERSION,
                  source_pure_field_proof_sha256=CLOCK._digest(field_proof))
    return result


def validate_conversion(conversion, metadata, vdb_path):
    """Check the actual converter receipt and bytes, including SI grid transform."""
    if (conversion.get('schema') != 'V01_NATIVE_VDB_CONVERSION_R01'
            or conversion.get('recipe') != SMOKE.VERSION
            or conversion.get('frame_zero_based') != metadata['frame_zero_based']
            or conversion.get('field_xyz_sha256') != metadata['field_xyz_sha256']
            or conversion.get('shape_xyz') != metadata['shape_xyz']
            or conversion.get('grid_name') != 'density'
            or conversion.get('grid_type') != 'FloatGrid'
            or conversion.get('roundtrip_max_abs_error') != 0.
            or conversion.get('background_density') != 0.
            or conversion.get('active_voxels') != metadata['active_voxels']
            or conversion.get('peak_density_per_m') != metadata['peak_density_per_m']
            or _sha(vdb_path) != conversion.get('vdb_sha256')
            or Path(vdb_path).stat().st_size != conversion.get('vdb_bytes')):
        raise RuntimeError('Physical native VDB conversion/serialized identity mismatch')
    probes = conversion.get('world_transform_probes', [])
    indices = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1],
               [int(v)-1 for v in metadata['shape_xyz']]]
    if [p.get('index_xyz') for p in probes] != indices:
        raise RuntimeError('Physical VDB transform witnesses are incomplete')
    for row in probes:
        expected = [a+metadata['voxel_size_m']*b for a, b in
                    zip(metadata['grid_origin_world_m'], row['index_xyz'])]
        if max(abs(a-b) for a, b in zip(row['world_m'], expected)) > 1e-9:
            raise RuntimeError('Physical VDB transform differs from actual world metres')
    if not str(conversion.get('python_vdb_module', '')).endswith('.so'):
        raise RuntimeError('Physical VDB receipt has no native system OpenVDB module')
    return True


def validate_packed_volume(scene):
    """Strict canonical sidecar + archival bytes + native density/material check."""
    import bpy
    found = [o for o in scene.objects if o.type == 'VOLUME' and o.get('departure_smoke_vdb') == VERSION]
    if len(found) != 1:
        raise RuntimeError('Physical native smoke requires exactly one owned Volume')
    medium = found[0]
    volume = medium.data
    if volume.get('departure_smoke_vdb') != VERSION:
        raise RuntimeError('Physical object/data volume ownership differs')
    if (medium.get('clock_contract_sha256') != CLOCK.CLOCK_SHA256
            or volume.get('clock_contract_sha256') != CLOCK.CLOCK_SHA256):
        raise RuntimeError('Physical native volume clock provenance changed')
    base = os.environ.get('CAR_NATIVE_SCENE_DIR')
    if not base:
        raise RuntimeError('Physical VDB requires CAR_NATIVE_SCENE_DIR')
    base = Path(base).resolve()
    relative = Path(volume.get('artifact_relative_vdb_path', ''))
    if (relative.is_absolute() or '..' in relative.parts or len(relative.parts) != 2
            or relative.parts[0] != 'volumes' or relative.suffix != '.vdb'):
        raise RuntimeError('Physical VDB does not have a canonical scene sidecar')
    path = (base/relative).resolve()
    if not path.is_relative_to(base/'volumes') or not path.is_file():
        raise RuntimeError('Physical VDB canonical sidecar is missing')
    expected = volume.get('source_vdb_sha256')
    if _sha(path) != expected or Path(bpy.path.abspath(volume.filepath)).resolve() != path:
        raise RuntimeError('Physical VDB source path or SHA changed')
    if not volume.packed_file or hashlib.sha256(volume.packed_file.data).hexdigest() != expected:
        raise RuntimeError('Physical VDB packed bytes differ from the real canonical file')
    if not volume.grids.load() or volume.grids.error_message:
        raise RuntimeError('Physical VDB native grid load failed: '+volume.grids.error_message)
    if [g.name for g in volume.grids] != ['density']:
        raise RuntimeError('Physical VDB does not expose exactly the density grid')
    identity = [1. if r == c else 0. for r in range(4) for c in range(4)]
    if max(abs(a-b) for a, b in zip([float(v) for row in medium.matrix_world for v in row], identity)) > 1e-7:
        raise RuntimeError('Physical world VDB gained an object transform')
    if len(volume.materials) != 1 or not volume.materials[0].use_nodes:
        raise RuntimeError('Physical VDB material ownership changed')
    mat = volume.materials[0]
    nodes = list(mat.node_tree.nodes)
    types = sorted(n.bl_idname for n in nodes)
    if types != sorted(('ShaderNodeVolumeInfo', 'ShaderNodeVolumePrincipled', 'ShaderNodeOutputMaterial')):
        raise RuntimeError('Physical VDB native shader graph changed')
    principal = next(n for n in nodes if n.bl_idname == 'ShaderNodeVolumePrincipled')
    links = {(l.from_node.bl_idname, l.from_socket.name, l.to_node.bl_idname, l.to_socket.name) for l in mat.node_tree.links}
    expected_links = {('ShaderNodeVolumeInfo', 'Density', 'ShaderNodeVolumePrincipled', 'Density'),
                      ('ShaderNodeVolumePrincipled', 'Volume', 'ShaderNodeOutputMaterial', 'Volume')}
    if (links != expected_links or principal.inputs['Density Attribute'].default_value
            or principal.inputs['Color Attribute'].default_value
            or abs(principal.inputs['Anisotropy'].default_value-.1) > 1e-7
            or principal.inputs['Emission Strength'].default_value != 0.
            or max(abs(a-b) for a, b in zip(principal.inputs['Color'].default_value, FIELD.SMOKE_COLOR)) > 1e-7
            or max(abs(a-b) for a, b in zip(principal.inputs['Absorption Color'].default_value, (0., 0., 0., 1.))) > 1e-7
            or mat.cycles.homogeneous_volume or mat.cycles.volume_step_rate != 1.):
        raise RuntimeError('Physical VDB altered the unchanged density/scattering material')
    return {'volume_object': medium.name, 'volume_data': volume.name, 'grid_name': 'density',
            'vdb_sha256': expected, 'packed_sha256': expected, 'sidecar_bytes': path.stat().st_size,
            'source_field_xyz_sha256': volume.get('source_field_xyz_sha256'),
            'history_sha256': volume.get('history_sha256'), 'clock_contract_sha256': CLOCK.CLOCK_SHA256,
            'artifact_relative_vdb_path': relative.as_posix(),
            'native_filepath_is_relative': volume.filepath.startswith('//'),
            'runtime_storage': 'DISK_SIDECAR; packed bytes are archival',
            'world_transform_identity': True, 'unchanged_explicit_density_material': True}


def build_native_smoke(scene, camera, frame, history, support):
    import bpy
    import numpy as np
    from .departure_joint_native_r15 import _capture
    started = time.perf_counter()
    SMOKE.validate_history(history)
    if (support.get('history_sha256') != history['history_sha256']
            or support.get('clock_contract_sha256') != CLOCK.CLOCK_SHA256
            or support.get('native_ego_tread_and_history_support_pass') is not True):
        raise RuntimeError('Physical VDB requires measured native widened-tread/history support')
    if any(o.type == 'VOLUME' or 'birth_phase' in o for o in scene.objects):
        raise RuntimeError('Physical smoke may not conceal pre-existing production smoke')
    converter = Path(__file__).with_name('departure_smoke_vdb_convert.py')
    if _sha(converter) != CONVERTER_SHA256 or _sha(SETTINGS.__file__) != SETTINGS_SHA256:
        raise RuntimeError('Physical VDB converter or protected settings witness changed')
    state = SMOKE.field_state_from_history(history)
    density, proof = SMOKE.bake_density(state)
    metadata = converter_metadata(state, proof)
    if hashlib.sha256(density.tobytes()).hexdigest() != metadata['field_xyz_sha256']:
        raise RuntimeError('Physical native field bytes differ from bake proof')
    camera_density = float(SMOKE.density_at_points([list(camera.matrix_world.translation)], state)[0])
    if camera_density != 0.:
        raise RuntimeError('Physical wake unexpectedly contains the actual camera')
    before = _capture(list(scene.objects))
    settings_before = SETTINGS._settings(scene, camera)
    scene.cycles.volume_bounces = max(int(scene.cycles.volume_bounces), FIELD.S23_MINIMUM_VOLUME_BOUNCES)
    expected_settings = deepcopy(settings_before)
    expected_settings['volume_bounces'] = int(scene.cycles.volume_bounces)
    base = os.environ.get('CAR_NATIVE_SCENE_DIR')
    if not base:
        raise RuntimeError('Physical VDB requires a canonical native scene directory')
    scene_dir = Path(base).resolve()
    (scene_dir/'volumes').mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='s23-physical-vdb-') as folder:
        folder = Path(folder)
        array_path, meta_path = folder/'density.npy', folder/'field.json'
        vdb_path, receipt_path = folder/'density.vdb', folder/'conversion.json'
        np.save(array_path, density, allow_pickle=False)
        meta_path.write_text(json.dumps(metadata, sort_keys=True))
        command = [os.environ.get('CAR_OPENVDB_PYTHON', '/usr/bin/python3'), str(converter),
                   '--input', str(array_path), '--output', str(vdb_path),
                   '--metadata', str(meta_path), '--receipt', str(receipt_path)]
        completed = subprocess.run(command, check=False, capture_output=True, text=True,
                                   timeout=FIELD.CONVERTER_TIMEOUT_SECONDS)
        if completed.returncode:
            raise RuntimeError('Physical OpenVDB conversion failed: '+completed.stderr[-4000:])
        conversion = json.loads(receipt_path.read_text())
        validate_conversion(conversion, metadata, vdb_path)
        relative = f'volumes/V01_S23_PHYSICAL_F{int(frame):06d}_{conversion["vdb_sha256"][:20]}.vdb'
        canonical = scene_dir/relative
        if canonical.exists() and _sha(canonical) != conversion['vdb_sha256']:
            raise RuntimeError('Physical sidecar name collides with different bytes')
        if not canonical.exists():
            pending = canonical.with_suffix('.pending')
            try:
                shutil.copyfile(vdb_path, pending)
                if _sha(pending) != conversion['vdb_sha256']:
                    raise RuntimeError('Physical VDB changed during canonical copy')
                os.replace(pending, canonical)
            finally:
                if pending.exists():
                    pending.unlink()
        bpy.ops.object.volume_import(filepath=str(canonical), use_sequence_detection=False,
                                    relative_path=False, align='WORLD', location=(0., 0., 0.),
                                    rotation=(0., 0., 0.), scale=(1., 1., 1.))
        medium = bpy.context.object
        if medium is None or medium.type != 'VOLUME':
            raise RuntimeError('Physical VDB import did not create a native Volume')
        medium.name = 'S23 native physical-clock tire wake'
        volume = medium.data
        medium['departure_smoke_vdb'] = volume['departure_smoke_vdb'] = VERSION
        medium['reference_role'] = 'Physical-clock widened rear-tread wake; diagnostic candidate'
        medium['clock_contract_sha256'] = volume['clock_contract_sha256'] = CLOCK.CLOCK_SHA256
        volume['source_vdb_sha256'] = conversion['vdb_sha256']
        volume['source_field_xyz_sha256'] = proof['field_xyz_sha256']
        volume['history_sha256'] = history['history_sha256']
        volume['artifact_relative_vdb_path'] = relative
        volume['runtime_requires_disk_sidecar'] = True
        volume.materials.clear()
        volume.materials.append(FIELD._material())
        if hasattr(volume.render, 'step_size'):
            volume.render.step_size = 0.
        bpy.context.view_layer.update()
        bpy.ops.file.pack_all()
        validate_packed_volume(scene)
    volume.grids.unload()
    if not volume.grids.load():
        raise RuntimeError('Physical canonical VDB reload failed after temporary files were removed')
    resources = validate_packed_volume(scene)
    if before != _capture([scene.objects[name] for name in before]):
        raise RuntimeError('Physical VDB changed a pre-existing scene object')
    if expected_settings != SETTINGS._settings(scene, camera):
        raise RuntimeError('Physical VDB changed render/camera settings beyond declared volume bounce')
    receipt = {'schema': VERSION, 'frame_zero_based': int(frame), 'clock_contract_sha256': CLOCK.CLOCK_SHA256,
               'history': history, 'state': state, 'pure_field_proof': proof,
               'converter_metadata': metadata, 'conversion': conversion, 'packed_volume': resources,
               'native_support_proof_sha256': CLOCK._digest(support),
               'converter_sha256': CONVERTER_SHA256, 'module_sha256': _sha(__file__),
               'artifact_relative_vdb_path': relative, 'native_volume_object': medium.name,
               'canonical_reload_after_temporary_removal': True, 'legacy_smoke_objects_retired': 0,
               'camera_density': camera_density, 'camera_render_settings_before': settings_before,
               'camera_render_settings_after': expected_settings, 'density_gain_changed': False,
               'all_birth_age_advection_units': 'COMMON_PHYSICAL_SECONDS',
               'build_convert_import_pack_seconds': round(time.perf_counter()-started, 4),
               'native_conversion_pass': True, 'visual_pass': False, 'motion_pass': False}
    medium['departure_smoke_diagnostics_json'] = json.dumps(receipt, sort_keys=True)
    return receipt
