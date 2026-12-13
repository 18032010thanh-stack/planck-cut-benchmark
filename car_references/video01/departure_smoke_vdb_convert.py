"""System-Python OpenVDB conversion; no Blender import and no fluid solver."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import time


def convert(input_path, output_path, metadata_path, receipt_path):
    import numpy as np
    import pyopenvdb as vdb

    started = time.perf_counter()
    array = np.load(input_path, allow_pickle=False)
    meta = json.loads(Path(metadata_path).read_text())
    if array.dtype != np.dtype('float32') or array.ndim != 3 or not array.flags.c_contiguous:
        raise ValueError('VDB input must be C-contiguous float32 XYZ density')
    if not np.isfinite(array).all() or array.min() < 0 or not np.any(array > 0):
        raise ValueError('Invalid or empty density field')
    array_sha = hashlib.sha256(array.tobytes()).hexdigest()
    if array_sha != meta['field_xyz_sha256'] or list(array.shape) != meta['shape_xyz']:
        raise RuntimeError('Density input differs from its declared identity')
    origin = np.asarray(meta['grid_origin_world_m'], dtype=float)
    voxel = float(meta['voxel_size_m'])
    if origin.shape != (3,) or not np.isfinite(origin).all() or voxel <= 0:
        raise ValueError('Invalid voxel transform')

    grid = vdb.FloatGrid()
    grid.name = 'density'
    grid.gridClass = vdb.GridClass.FOG_VOLUME
    transform = vdb.createLinearTransform(voxelSize=voxel)
    transform.translate(tuple(map(float, origin)))
    grid.transform = transform
    grid.copyFromArray(array, tolerance=0.0)
    grid['recipe'] = meta['recipe']
    grid['frame_zero_based'] = int(meta['frame_zero_based'])
    grid['field_xyz_sha256'] = array_sha
    grid['history_sha256'] = meta['history_sha256']
    grid['source'] = 'Own analytic world-space tire-history density; no source imagery'
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    vdb.write(str(output_path), grids=[grid])

    # Verify the actual serialized grid, not merely the in-memory producer.
    loaded = vdb.read(str(output_path), gridname='density')
    decoded = np.zeros_like(array)
    loaded.copyToArray(decoded, ijk=(0, 0, 0))
    error = float(np.max(np.abs(decoded-array)))
    if error != 0.0 or hashlib.sha256(decoded.tobytes()).hexdigest() != array_sha:
        raise RuntimeError('OpenVDB density round-trip is not float32-exact')
    probes = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1),
              tuple(int(v)-1 for v in array.shape)]
    world_probes = []
    for index in probes:
        actual = np.asarray(loaded.transform.indexToWorld(tuple(map(float, index))))
        expected = origin+voxel*np.asarray(index)
        if not np.allclose(actual, expected, rtol=0, atol=1e-9):
            raise RuntimeError('OpenVDB XYZ/world transform differs from the native world')
        world_probes.append({'index_xyz': list(index), 'world_m': actual.tolist()})
    active = int(loaded.activeVoxelCount())
    if active != int(np.count_nonzero(array)) or float(loaded.background) != 0.0:
        raise RuntimeError('Clear voxels were not kept inactive with zero background')
    peak_index = tuple(map(int, np.unravel_index(int(np.argmax(array)), array.shape)))
    peak_decoded = float(loaded.getConstAccessor().getValue(peak_index))
    if peak_decoded != float(array[peak_index]):
        raise RuntimeError('VDB peak witness does not match XYZ array indexing')
    raw = Path(output_path).read_bytes()
    result = {'schema': 'V01_NATIVE_VDB_CONVERSION_R01',
              'recipe': meta['recipe'], 'frame_zero_based': meta['frame_zero_based'],
              'grid_name': loaded.name, 'grid_class': str(loaded.gridClass),
              'grid_type': type(loaded).__name__, 'shape_xyz': list(array.shape),
              'field_xyz_sha256': array_sha, 'vdb_sha256': hashlib.sha256(raw).hexdigest(),
              'vdb_bytes': len(raw), 'active_voxels': active,
              'inactive_voxels': int(array.size)-active, 'background_density': 0.0,
              'roundtrip_max_abs_error': error, 'world_transform_probes': world_probes,
              'peak_index_xyz': list(peak_index), 'peak_density_per_m': peak_decoded,
              'active_bbox_index_xyz': [list(v) for v in loaded.evalActiveVoxelBoundingBox()],
              'python_vdb_module': str(getattr(vdb, '__file__', 'unknown')),
              'conversion_seconds': round(time.perf_counter()-started, 4)}
    Path(receipt_path).write_text(json.dumps(result, indent=2, sort_keys=True)+'\n')
    print(json.dumps({'status': 'VDB_CONVERSION_AND_ROUNDTRIP_PASS',
                      'frame': result['frame_zero_based'], 'active_voxels': active,
                      'seconds': result['conversion_seconds']}), flush=True)
    return result


def main():
    parser = argparse.ArgumentParser()
    for name in ('input', 'output', 'metadata', 'receipt'):
        parser.add_argument('--'+name, required=True)
    args = parser.parse_args()
    convert(args.input, args.output, args.metadata, args.receipt)


if __name__ == '__main__':
    main()
