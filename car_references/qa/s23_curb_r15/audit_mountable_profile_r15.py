"""One exact-source mountable-curb feasibility calculation; no optimizer."""
from collections import Counter
from pathlib import Path
import hashlib
import importlib.util
import json
import math
import sys

import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO/'car_references/qa/departure_r13'))
import compare_early_curb_options_r15 as AB
from car_references.video01 import city_mountable_curb_profile_r15 as P
from car_references.video01 import departure_physical_clock_r15 as CLOCK
from car_references.video01 import departure_wheel_motion_r13 as PHASE
from car_references.video01 import widebody_rear_derivative_r13 as WIDE

HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def surface_height(x):
    points = np.asarray(P.profile_points())
    return np.interp(x, points[:, 0], points[:, 1], left=0., right=P.TOP_Z_M)


def exact_contact(points, edges):
    """Max height-minus-tire-Z over each actual piecewise-linear triangle.

    Clipping a tire triangle by every profile break leaves a linear objective
    on each piece. Its extrema are original vertices or crossed source edges.
    This therefore does not replace a tire surface with a hub or wheel bbox.
    """
    xx = np.asarray(P.profile_points())[:, 0]
    aa, bb = points[edges[:, 0]], points[edges[:, 1]]
    crossing = ((aa[:, 0, None]-xx)*(bb[:, 0, None]-xx) < 0.)
    edge_ids, knot_ids = np.nonzero(crossing)
    t = (xx[knot_ids]-aa[edge_ids, 0])/(bb[edge_ids, 0]-aa[edge_ids, 0])
    crossed = aa[edge_ids]+t[:, None]*(bb[edge_ids]-aa[edge_ids])
    candidates = np.concatenate((points, crossed))
    top = surface_height(candidates[:, 0])
    score = top-candidates[:, 2]
    index = int(np.argmax(score))
    point = candidates[index]
    if not P.Y_SCOPE_M[0] <= point[1] <= P.Y_SCOPE_M[1]:
        raise RuntimeError('Contact left the finite concrete segment; no infinite-floor fallback')
    lift = max(0., float(score[index]))
    after = point+np.array((0., 0., lift))
    k = min(len(xx)-2, max(0, int(np.searchsorted(xx, point[0])-1)))
    zz = np.asarray(P.profile_points())[:, 1]
    slope = (zz[k+1]-zz[k])/(xx[k+1]-xx[k]) if xx[0] <= point[0] < xx[-1] else 0.
    normal = np.array((-slope, 0., 1.)); normal /= np.linalg.norm(normal)
    return {'minimum_rigid_tire_z_lift_m': lift,
            'exact_tire_contact_before_lift_world_m': point.tolist(),
            'exact_tire_contact_after_lift_world_m': after.tolist(),
            'highest_structural_surface_z_m': float(top[index]),
            'surface_normal_world': normal.tolist(),
            'gap_after_lift_m': float(after[2]-top[index]),
            'contact_is_source_vertex': bool(index < len(points)),
            'tire_triangle_edges_clipped': len(edges),
            'no_tire_surface_below_highest_surface_after_minimum_lift': bool(float((top-(candidates[:, 2]+lift)).max()) <= 1e-12)}


def boundary_rows():
    result = []
    for frame, points, uncertainty, provenance in (
        (500, [(267, 1470), (391, 1700), (494, 1910)], 12., 'earlier nonblind ground annotation; X uncertainty'),
        (503, [(255, 1485), (470, 1860)], 10., 'independent source-only boundary segment; perpendicular uncertainty'),
    ):
        for label, x, z in (('beige_upper_joint', P.TOP_EDGE_X_M, P.TOP_Z_M),
                             ('actual_ramp_toe', P.TOP_EDGE_X_M-P.RAMP_WIDTH_M, 0.)):
            seg = AB.project(frame, [(x, -4., z), (x, 1., z)])
            line = np.cross(np.r_[seg[0], 1.], np.r_[seg[1], 1.])
            line /= np.linalg.norm(line[:2])
            residual = [float(line@np.r_[p, 1.]) for p in points]
            result.append({'frame': frame, 'profile_edge': label, 'source_points_px': points,
                           'perpendicular_residuals_px': residual,
                           'source_uncertainty_px': uncertainty, 'provenance': provenance,
                           'uncertainty_axis': 'X at same Y' if frame == 500 else 'perpendicular',
                           'equivalent_perpendicular_uncertainty_px': uncertainty*abs(float(line[0])) if frame == 500 else uncertainty,
                           'source_top_vs_toe_unresolved': True})
    return result


def main():
    decoder = REPO/'car_references/qa/audit_v01_s02_physical_numeric.py'
    spec = importlib.util.spec_from_file_location('exact_mountable_tire', decoder)
    D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
    parts, radii = D.native_parts()
    tire = np.concatenate([p['vertices'] for p in parts if p['wheel'] == 'rear_left' and
                           p['spin'] and p['material'] == 'tire-low'])
    triangles = AB.tire_indices(D.ASSET)
    edges = np.unique(np.sort(np.concatenate((triangles[:, [0, 1]], triangles[:, [1, 2]],
                                            triangles[:, [2, 0]])), axis=1), axis=0)
    phase = PHASE.wheel_motion_state(500)['wheels']['rear_left']['distance_m']/radii['rear_left']
    pivot, oldpivot = np.asarray(WIDE.candidate_pivots()['rear_left']), np.asarray(WIDE.SOURCE_PIVOTS['rear_left'])
    frames = np.arange(500., 515.00001, .03125)
    rows = []
    for frame in frames:
        state = CLOCK.vehicle_state(float(frame))
        distance = CLOCK.wheel_distance(CLOCK.physical_time(float(frame)), 'rear_left')
        angle = phase+distance/radii['rear_left']
        local = D.rotate_x(tire-oldpivot, angle)+pivot
        world = D.rotate_z(local, state['yaw'])+state['location']
        contact = exact_contact(world, edges)
        authored = P.wheel_lift_state(float(frame))
        gap = authored['rear_left_lift_m']-contact['minimum_rigid_tire_z_lift_m']
        rows.append({'frame': float(frame), 'physical_time_seconds': CLOCK.physical_time(float(frame)), **contact,
                     'authored_C2_lift_state': authored, 'authored_lift_minus_minimum_clearance_m': gap,
                     'authored_tire_interpenetration': bool(gap < -1e-7),
                     'authored_tire_surface_gap_over_5mm_is_airborne_or_unloaded': bool(gap>.005)})
    lifts = np.array([r['minimum_rigid_tire_z_lift_m'] for r in rows])
    dt = .03125/24*CLOCK.FACTOR
    speed = np.gradient(lifts, dt); acceleration = np.gradient(speed, dt)
    active = [r for r in rows if r['minimum_rigid_tire_z_lift_m'] > 1e-8]
    shape = P.finite_geometry()
    counts = Counter(tuple(sorted((a,b))) for face in shape['faces'] for a,b in zip(face, face[1:]+face[:1]))
    vertices = np.asarray(shape['vertices'])
    volume = sum(float(vertices[face[0]]@np.cross(vertices[face[i]],vertices[face[i+1]]))/6.
                 for face in shape['faces'] for i in range(1,len(face)-1))
    peak_accel_index = int(np.argmax(abs(acceleration)))
    xx = np.linspace(P.TOP_EDGE_X_M-P.RAMP_WIDTH_M, P.TOP_EDGE_X_M, 10001)
    discretization_error = max(abs(P.actual_mesh_height(x)-P.analytic_height(x)) for x in xx)
    source_read = HERE/'INDEPENDENT_SOURCE_503_506_508_BOUNDARY_READ.json'
    exact_bounds = [r for r in rows if r['frame'] in (500.,501.,502.,503.,504.,505.,506.,507.,508.,509.,510.,515.)]
    report = {'schema': 'V01_R15_ONE_MOUNTABLE_CURB_EXACT_FEASIBILITY_01',
              'source_asset_sha256': sha(D.ASSET), 'source_tire_vertices': len(tire),
              'source_tire_triangles': len(triangles), 'profile_contract': P.contract(),
              'shared_clock_sha256': CLOCK.CLOCK_SHA256, 'physical_clock_factor': CLOCK.FACTOR,
              'source_geometry_camera_XY_path_spin_unchanged': True,
              'checks': {'source_read_exact': sha(source_read)==P.SOURCE_READ_SHA256,
                         'exact_licensed_asset': sha(D.ASSET)==WIDE.SOURCE_SHA256,
                         'finite_concrete_all_edges_have_two_faces': all(n==2 for n in counts.values()),
                         'finite_concrete_outward_winding_positive_volume': volume>0.,
                         'all_exact_tire_contact_gaps_pass_after_minimum_lift': all(r['no_tire_surface_below_highest_surface_after_minimum_lift'] for r in rows),
                         'F515_vehicle_unchanged': rows[-1]['minimum_rigid_tire_z_lift_m']==0.},
              'max_profile_meshing_height_error_m': discretization_error,
              'finite_concrete_volume_m3': volume,
              'active_contact_frames': [active[0]['frame'],active[-1]['frame']] if active else None,
              'peak_record': max(rows,key=lambda r:r['minimum_rigid_tire_z_lift_m']),
              'minimum_clearance_envelope_peak_speed_m_per_s': float(abs(speed).max()),
              'minimum_clearance_envelope_peak_acceleration_m_per_s2': float(abs(acceleration).max()),
              'minimum_clearance_envelope_peak_acceleration_frame': rows[peak_accel_index]['frame'],
              'acceleration_already_in_physical_tau_not_to_divide_again': True,
              'envelope_not_authored_C2_suspension_motion': True,
              'one_authored_C2_clearance_envelope': {
                  'minimum_lift_minus_clearance_m': min(r['authored_lift_minus_minimum_clearance_m'] for r in rows),
                  'maximum_tire_surface_gap_m': max(r['authored_lift_minus_minimum_clearance_m'] for r in rows),
                  'interpenetrating_samples': sum(r['authored_tire_interpenetration'] for r in rows),
                  'samples_gap_over_5mm': sum(r['authored_tire_surface_gap_over_5mm_is_airborne_or_unloaded'] for r in rows),
                  'peak_vertical_speed_m_per_s': max(abs(r['authored_C2_lift_state']['vertical_speed_m_per_s']) for r in rows),
                  'peak_vertical_acceleration_m_per_s2': max(abs(r['authored_C2_lift_state']['vertical_acceleration_m_per_s2']) for r in rows),
                  'mass_spring_tire_compliance_force_solution': False,
                  'physical_contact_pass': False},
              'boundary_projection': boundary_rows(), 'integer_frame_examples': exact_bounds, 'samples': rows,
              'other_three_wheels_and_body_suspension_not_authored': True,
              'geometry_native_installed': False, 'source_colour_split_recovered': False,
              'ordinary_physics_pass': False, 'visual_pass': False, 'native_motion_pass': False}
    output = HERE/'ONE_MOUNTABLE_CURB_PROFILE_FEASIBILITY_R15.json'
    output.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'checks':report['checks'], 'active':report['active_contact_frames'],
        'peak':report['peak_record'],'speed':report['minimum_clearance_envelope_peak_speed_m_per_s'],
        'acceleration':report['minimum_clearance_envelope_peak_acceleration_m_per_s2'],
        'C2_envelope':report['one_authored_C2_clearance_envelope'],
        'meshing_error':discretization_error,'samples':[{k:r[k] for k in ('frame','minimum_rigid_tire_z_lift_m')} for r in exact_bounds],
        'boundary':report['boundary_projection'],'report_sha256':sha(output)},indent=2))


if __name__=='__main__':
    main()
