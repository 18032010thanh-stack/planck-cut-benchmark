"""Audit original-mesh numeric projection only; never renders or calls Blender."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import numpy as np
from scipy.spatial.transform import Rotation
from car_references.qa.debris_door_r14 import fit_early_door_once as prior
from car_references.qa.debris_door_fast_spin_r15 import fit_long_axis_once as fast
from car_references.video01 import door_fragments_r18 as candidate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--asset', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    selected, _, _, _ = prior.geometry(args.asset)
    full = np.concatenate([g['vertices'][np.unique(g['faces'])] for g in selected])
    skin = next(g for g in selected if g['role'] == 'red_door_source' and len(g['faces']) == 231)
    skin_vertices = skin['vertices'][np.unique(skin['faces'])]
    data = candidate.data()
    origin = np.asarray(prior.asset.ORIGIN)
    pivot = np.asarray(data['pivot_car_local'])
    _, constants = prior.asset.constants()
    rows = {}
    for frame in range(564, 623):
        current = {}
        for key, vertices in [('door_overhead', full), ('door_panel', skin_vertices)]:
            pose = candidate.pose_override(key, frame)
            if pose is None:
                loc, angles = prior.asset.pose_at(constants['POSES']['door_panel'], frame)
            else:
                loc, angles = pose['location_local_m'], pose['rotation_xyz_degrees']
            loc = np.asarray(loc, dtype=float)
            rotated = Rotation.from_euler('xyz', angles, degrees=True).apply(vertices - pivot)
            if key == 'door_panel':
                loc[2] = max(loc[2], -float(rotated[:, 2].min()) + .008)
            elif frame >= 578:
                loc[2] = max(loc[2], -origin[2] - float(rotated[:, 2].min()) + .008)
            world = rotated + loc + origin
            pixels, depth = fast.project(world, frame)
            assert np.isfinite(world).all() and np.isfinite(pixels).all()
            current[key] = {
                'bbox_source_1080_px': np.r_[pixels.min(0), pixels.max(0)].tolist(),
                'min_forward_depth_m': float(depth.min()),
                'min_world_z_m': float(world[:, 2].min()),
                'location_local_m_after_floor': loc.tolist(),
                'original_vertex_count': len(vertices),
            }
            if key == 'door_overhead' and frame >= 575:
                assert pixels[:, 0].max() < 0, (frame, 'early fragment reentered crop')
            if key == 'door_panel':
                assert world[:, 2].min() >= origin[2] + .008 - 1e-12
        rows[str(frame)] = current
    result = {
        'schema': 'R18_ORIGINAL_MESH_NUMERIC_PROJECTION',
        'asset_sha256': hashlib.sha256(args.asset.read_bytes()).hexdigest(),
        'data_sha256': hashlib.sha256(candidate.DATA_PATH.read_bytes()).hexdigest(),
        'frame_scope': [564, 622],
        'early_whole_assembly_off_image_left_from': 575,
        'late_floor_penetration': False,
        'actor_occlusion': 'UNVERIFIED_REQUIRES_NATIVE_ACTOR_IMAGE',
        'native_rendered': False, 'native_visual_pass': False,
        'frames': rows,
    }
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({f: rows[str(f)] for f in (571, 573, 575, 576, 586, 622)}))


if __name__ == '__main__':
    main()
