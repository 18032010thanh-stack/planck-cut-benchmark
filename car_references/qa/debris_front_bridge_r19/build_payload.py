"""Build one constrained-contact payload from frozen data; no pose optimizer.

Only licensed geometry is decoded. Source pixels never enter this payload.
The inherited source-keyed rotation/XY curve is not a rigid-body simulation.
"""
from pathlib import Path
import argparse
import hashlib
import json

import numpy as np
from scipy.optimize import brentq
from scipy.spatial import ConvexHull

from ...video01 import front_shell_contact_r04 as old
from ...video01 import s24_camera_basis_r18 as basis
from ..debris_r13.front_aero_r03_geometry import read_geometry


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--asset', required=True)
    args = parser.parse_args()
    source = old.payload()
    geometry = read_geometry(args.asset)
    vertices = geometry['vertices'] - geometry['com']
    indices = ConvexHull(vertices).vertices
    hull = vertices[indices]
    yaw = np.array(basis.rigid_matrix())[:3, :3]
    start = next(row for row in source['sampled_motion']
                 if row['frame_zero_based'] == 598)
    center = np.array(basis.rigid_point(start['COM_world_m']))
    velocity = np.array(basis.rigid_vector(start['velocity_world_m_s']))

    def rotation(frame):
        rv = old._bspline(min(frame, 606.), source['rotation_chart_controls_rad'],
                          source['knots_frames'])
        return yaw @ np.array(old._matmul(source['rotation_chart_origin_matrix'],
                                          old._rotation(rv)))

    def gap(frame):
        seconds = (frame - 598.) / 24.
        z = center[2] + velocity[2] * seconds - .5 * 9.81 * seconds * seconds
        return float(z + (hull @ rotation(frame).T)[:, 2].min() - .14)

    # One bracketed geometric event, not a fitted key or an assumed F599.
    grid = np.linspace(598., 600., 2001)
    values = np.array([gap(f) for f in grid])
    crossings = np.flatnonzero((values[:-1] > 0.) & (values[1:] <= 0.))
    if len(crossings) != 1 or not np.all(np.diff(values) < 0.):
        raise RuntimeError('The first true contact is not unique in the declared bracket')
    index = int(crossings[0])
    contact = float(brentq(gap, grid[index], grid[index + 1], xtol=1e-12))
    if max(abs(a - b) for a, b in zip(geometry['com'], source['COM_car_m'])) > 1e-12:
        raise RuntimeError('Frozen geometry COM changed')
    payload = {
        'schema': 'V01_S24_FRONT_TRUE_SURFACE_BRIDGE_R19_PAYLOAD',
        'reference_sha256': source['reference_video_sha256'],
        'asset_sha256': source['asset_sha256'],
        'old_payload_sha256': old.PAYLOAD_SHA256,
        'old_helper_sha256': hashlib.sha256(Path(old.__file__).read_bytes()).hexdigest(),
        'camera_basis_sha256': hashlib.sha256(Path(basis.__file__).read_bytes()).hexdigest(),
        'geometry_source_sha256': hashlib.sha256(Path(__file__).parents[1].joinpath(
            'debris_r13/front_aero_r03_geometry.py').read_bytes()).hexdigest(),
        'frame_range': [587, 622],
        'frozen_flight_through_frame': 598.,
        'source_keyed_static_from_frame': 606.,
        'source_clock_fps': 24.,
        'gravity_m_s2': 9.81,
        'start_COM_world_m': center.tolist(),
        'start_velocity_world_m_s': velocity.tolist(),
        'COM_car_m': geometry['com'].tolist(),
        'original_animation_pivot_car_m': source['original_animation_pivot_car_m'],
        'hull_combined_vertex_indices': indices.tolist(),
        'hull_vertices_relative_COM_car_m': hull.tolist(),
        'actual_geometry_counts': [len(geometry['vertices']), len(geometry['triangles'])],
        'existing_support_object': 'Sale sidewalk slab',
        'existing_support_z_m': .14,
        'existing_support_XY_bounds_m': [1.15, 5.35, -90., 90.],
        'first_contact_frame_inferred': contact,
        'first_contact_bracket': [float(grid[index]), float(grid[index + 1])],
        'first_contact_numeric_gap_m': gap(contact),
        'stable_support_combined_vertex_indices': source[
            'rest_support_source_vertex_indices_in_combined_geometry'],
        'stable_support_barycentrics': source['rest_support_static_barycentrics'],
        'method': 'Keep R04 source-keyed XY and rotation. Preserve whole pose through598 under shared rigid basis. After598, COM Z follows gravity from the inherited velocity until the first exact mesh contact; afterwards support the actual lowest licensed vertex/facet on the unchanged slab. No old quintic air correction is evaluated.',
        'force_simulation_pass': False,
        'contact_force_or_friction_solution_claimed': False,
        'diagnostic_only': True,
        'ordinary_activation': False,
        'native_visual_pass': False,
        'native_contact_pass': False,
        'native_motion_pass': False,
        'optimizer_runs': 0,
    }
    out = Path(__file__).parents[2] / 'video01/data/front_bridge_r19.json'
    out.write_text(json.dumps(payload, indent=2, allow_nan=False) + '\n')
    print(json.dumps({'payload': str(out),
                      'sha256': hashlib.sha256(out.read_bytes()).hexdigest(),
                      'first_contact': contact, 'optimizer_runs': 0}))


if __name__ == '__main__':
    main()
