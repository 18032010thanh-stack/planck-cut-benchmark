"""Pure fixed-world/F515 proof. No Blender, renderer, optimizer or source pixels.

Run from the repository root. The licensed E46 is only required for
--check-exact-tire, which reproduces the separate pre-native curb witness.
"""
from pathlib import Path
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import importlib.util
import json
import math
import sys

import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from car_references.video01 import city_ground_registration_r15 as W
from car_references.video01 import departure_contour_candidate_r15 as F
from car_references.video01 import widebody_rear_derivative_r13 as D
from car_references.video01 import city_traffic_motion_r13 as OLD_TRAFFIC
from car_references.video01 import departure_joint_native_r15 as BIND

OUT = Path(__file__).resolve().parent
SOURCE_FRAME_SHA256 = {
    '500': '142ceeff805674188e0b1ff3ab316ea0a0211b07f6318e624ebc31c693b5c062',
    '515': '251ee83e501cdae1f28472a7ff3b1319f88519f28c0315619aaa4c5485f0cbee',
    '530': '7be90f896bcc6219ed4a3fb356a10cf3c16e5dcf6678ba01ed0cc0d9d247a141'}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def basis(frame):
    s = F.camera_state(frame)
    origin = np.array(s['location']); forward = np.array(s['target'])-origin
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, (0., 0., 1.)); right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    return origin, right, up, forward, s['lens']*1920/36


def project(frame, point):
    origin, right, up, forward, focal = basis(frame)
    q = np.array(point)-origin
    return np.array((540+focal*(q@right)/(q@forward), 960-focal*(q@up)/(q@forward)))


def signed_point_polygon_distance(point, polygon):
    p = np.array(point[:2]); poly = np.array(polygon)
    edges = np.roll(poly, -1, axis=0)-poly
    t = np.clip(np.einsum('ij,ij->i', p-poly, edges)/np.einsum('ij,ij->i', edges, edges), 0., 1.)
    distance = min(np.linalg.norm(p-poly-t[:, None]*edges, axis=1))
    cross = edges[:, 0]*(p-poly)[:, 1]-edges[:, 1]*(p-poly)[:, 0]
    return float(-distance if np.all(cross >= -1e-10) or np.all(cross <= 1e-10) else distance)


def wheel_hubs(frame):
    rows = []
    for kind in ('ego', 'van', 'yaris'):
        if kind == 'ego':
            state = F.vehicle_state(frame); root = state['location']; yaw = state['yaw']
            pivots = D.candidate_pivots()
        else:
            state = F.traffic_state(kind, frame); root = state['location_m']; yaw = state['yaw_radians']
            # Only the exact already-normalized asset hardpoints are reused;
            # none of the rejected OLD_TRAFFIC motion functions is called.
            pivots = (OLD_TRAFFIC.VAN_WHEELS if kind == 'van' else
                      {name: tuple(v*state['asset_scale'] for v in row[:3])
                       for name, row in OLD_TRAFFIC.YARIS_WHEELS.items()})
        c, s = math.cos(yaw), math.sin(yaw)
        for name, p in pivots.items():
            rows.append({'kind': kind, 'wheel': name,
                         'hub_world_m': (root[0]+c*p[0]-s*p[1], root[1]+s*p[0]+c*p[1], root[2]+p[2])})
    return rows


def exact_tire_witness():
    from car_references.video01 import departure_wheel_motion_r13 as PHASE
    from car_references.video01 import departure_physical_clock_r15 as CLOCK
    path = REPO/'car_references/qa/audit_v01_s02_physical_numeric.py'
    spec = importlib.util.spec_from_file_location('exact_e46_pure_decoder', path)
    decoder = importlib.util.module_from_spec(spec); spec.loader.exec_module(decoder)
    parts, radii = decoder.native_parts()
    vertices = np.concatenate([row['vertices'] for row in parts if row['wheel'] == 'rear_left'
                               and row['spin'] and row['material'] == 'tire-low'])
    pivot = np.array(D.SOURCE_PIVOTS['rear_left']); wide = np.array(D.candidate_pivots()['rear_left'])
    base = PHASE.wheel_motion_state(500)['wheels']['rear_left']['distance_m']/radii['rear_left']
    records = []
    for frame in np.arange(500., 510.00001, .125):
        state = CLOCK.vehicle_state(frame)
        angle = base+CLOCK.wheel_motion_state(frame)['wheels']['rear_left']['distance_from500_m']/radii['rear_left']
        local = decoder.rotate_x(vertices-pivot, angle)+wide
        world = decoder.rotate_z(local, state['yaw'])+np.array(state['location'])
        inside = world[(world[:, 0] > 1.062) & (world[:, 0] < 1.238) &
                       (world[:, 2] > -.018) & (world[:, 2] < .128) & (abs(world[:, 1]) < 90.)]
        if len(inside):
            p = inside[np.argmin(inside[:, 2])]
            records.append({'frame': float(frame), 'vertices_inside_curb_core': len(inside),
                            'minimum_z_m': float(inside[:, 2].min()), 'maximum_x_m': float(inside[:, 0].max()),
                            'point_world_m': p.tolist(),
                            'centre_contact_world_m': CLOCK.rear_contact_at_time(CLOCK.physical_time(frame), 'rear_left')['world_m']})
    return {'asset_sha256': sha(decoder.ASSET), 'part': 'rear_left tire-low', 'vertex_count': len(vertices),
            'curb_inner_guaranteed_core': {'x': [1.062, 1.238], 'z': [-.018, .128],
                'basis': 'Original curb centre X1.15, width.20, top.14, bottom-.03, bevel.012; these points lie inside the guaranteed inset solid'},
            'rows': records, 'native_Blender_executed': False,
            'scope': 'Exact licensed tire vertices under frozen candidate transformations; not an evaluated native collision pass',
            'producer_sha256': sha(__file__)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check-exact-tire', action='store_true')
    args = parser.parse_args()
    layout = W.surface_geometry(); checks = {}; meshes = {}
    valid_scope = {'frame': 515, 'shot_id': 'V01_S23', 's23_joint_diagnostic_build': {
        'schema': BIND.BUILD_SCHEMA, 'enabled': True, 'frame_zero_based': 515,
        'excluded_builders': list(BIND.EXCLUDED), 'production_history_guard_unchanged': True,
        'production_motion_callback_supplied': False, 'native_static_candidate_only': True}}
    W.validate_scope(valid_scope, True)
    negative = []
    for key, value in [('frame', 500), ('s23_joint_diagnostic_build', {}),
                       ('s23_physical_clock_diagnostic_build', {'enabled': True})]:
        item = deepcopy(valid_scope); item[key] = value
        try:
            W.validate_scope(item, True); negative.append(False)
        except RuntimeError:
            negative.append(True)
    try:
        W.validate_scope(valid_scope, False); negative.append(False)
    except RuntimeError:
        negative.append(True)
    checks['static_F515_scope_and_four_negative_cases'] = all(negative)
    for name, g in layout.items():
        edges = Counter(tuple(sorted((p[i], p[(i+1) % len(p)]))) for p in g['faces'] for i in range(len(p)))
        meshes[name] = {'vertices': len(g['vertices']), 'faces': len(g['faces']),
                        'top_faces': g['top_face_count'], 'edge_incidence_histogram': dict(Counter(edges.values())),
                        'geometry_sha256': g['geometry_sha256']}
    checks['all_structural_mesh_edges_have_two_faces'] = all(set(row['edge_incidence_histogram']) == {2} for row in meshes.values())
    checks['fixed_world_recipe_deterministic'] = W.geometry_contract() == W.geometry_contract()
    checks['paint_partition_has_only_flush_top_faces'] = len(layout[W.ROAD_NAME]['top_material_indices']) == layout[W.ROAD_NAME]['top_face_count']
    hubs = wheel_hubs(515)
    for row in hubs:
        row['structural_hits_highest_first'] = W.highest_surface(row['hub_world_m'][:2], layout)
    checks['all_12_current_licensed_hubs_have_highest_road_z0'] = len(hubs) == 12 and all(
        row['structural_hits_highest_first'] and row['structural_hits_highest_first'][0] == {'object': W.ROAD_NAME, 'z_m': 0.} for row in hubs)
    probes = {name: W.highest_surface(xy, layout) for name, xy in
              {'curb_over_old_road': (1.15, -3.), 'sidewalk_over_old_road': (2., -3.),
               'real_road': (.5, -3.), 'cross_street_left': (-40., 28.), 'cross_street_right': (40., 28.),
               'seller_S19_S24': (2.1, -.3), 'crash_origin_S24': (2.1, 3.2), 'shadow_caster_palm': (4.5, -14.)}.items()}
    checks['highest_surface_rejects_curb_and_walk_as_road'] = probes['curb_over_old_road'][0]['object'] == 'Sale near curb' and probes['sidewalk_over_old_road'][0]['object'] == 'Sale sidewalk slab'
    checks['junction_arms_are_real_road'] = all(probes[name][0]['object'] == W.ROAD_NAME for name in ('cross_street_left', 'cross_street_right'))
    checks['seller_crash_and_near_caster_keep_walk_height'] = all(probes[name][0]['z_m'] == .14 for name in ('seller_S19_S24', 'crash_origin_S24', 'shadow_caster_palm'))
    observation_path = OUT/'CITY_R13_STATIC_CANDIDATE_PROOF.json'
    observations = json.loads(observation_path.read_text())['ground_foot_observations']
    palms = {row['id']: row for row in W.PALMS}; measurements = []
    for frame, items in observations.items():
        for name, source in items.items():
            predicted = project(int(frame), palms[name]['root'])
            measurements.append({'frame': int(frame), 'palm': name, 'source_px': source['source_foot_pixel1080'],
                'bound_px': source['manual_pixel_bound'], 'predicted_px': predicted.tolist(),
                'residual_px': (predicted-source['source_foot_pixel1080']).tolist()})
    checks['all_independent_palm_feet_within_existing_5px_bounds'] = all(max(abs(v) for v in r['residual_px']) <= r['bound_px'] for r in measurements)
    checks['all_new_palms_have_real_opposite_walk_support'] = all(W.highest_surface(p['root'][:2], layout)[0] == {'object': 'Sale opposite sidewalk', 'z_m': .14} for p in W.PALMS)
    curb_lines = []
    for frame in (500, 515, 530):
        for z in (0., .14):
            points = [project(frame, ((W.FAR_CONSTANT-W.FAR_NORMAL[1]*y)/W.FAR_NORMAL[0], y, z)) for y in (-30., -80.)]
            line = np.cross(np.r_[points[0], 1.], np.r_[points[1], 1.])
            curb_lines.append({'frame': frame, 'z_m': z,
                'predicted_line_y_at_x_px': {str(x): float((-line[0]*x-line[2])/line[1]) for x in (200, 600, 900, 1000)}})
    footprint_path = OUT/'CONTOUR_POSE_SCENE_SINGLE_SOLVE_R15.json'
    footprints = json.loads(footprint_path.read_text())['footprint_checks']['frames']
    clearances = []; palm_van = []
    for row in footprints:
        for kind, polygon in row['footprints_xy_m'].items():
            # Conservative full-height silhouette XY envelope, not a tire or
            # collision surface. Endpoints and regular edge samples are shown.
            points = [tuple(p) for p in polygon]
            points += [tuple(np.array(a)*(1-t)+np.array(b)*t) for a, b in zip(polygon, polygon[1:]+polygon[:1]) for t in (.25, .5, .75)]
            closest = min((min(x-W.far_face(y), W.near_face(y)-x), x, y) for x, y in points)
            clearances.append({'frame': row['frame'], 'kind': kind, 'horizontal_boundary_gap_m': closest[0], 'point_xy_m': closest[1:]})
    for p in W.PALMS:
        d, frame = min((signed_point_polygon_distance(p['root'], row['footprints_xy_m']['van']), row['frame']) for row in footprints)
        palm_van.append({'palm': p['id'], 'minimum_point_to_fullheight_van_footprint_m': d, 'frame': frame,
                         'actual_trunk_surface_collision_not_proven_by_root_distance': True})
    checks['F515_all_three_fullheight_footprints_inside_road_plan'] = all(row['horizontal_boundary_gap_m'] > 0 for row in clearances if row['frame'] == 515)
    checks['all_visible_van_and_yaris_fullheight_footprints_inside_road_plan'] = all(row['horizontal_boundary_gap_m'] > 0 for row in clearances if row['kind'] != 'ego')
    checks['all_fixed_palm_roots_outside_frozen_van_footprint'] = all(row['minimum_point_to_fullheight_van_footprint_m'] > .45 for row in palm_van)
    mast = {'spec': W.MAST, 'projections': {str(frame): {'foot': project(frame, W.MAST['root']).tolist(),
             'top': project(frame, np.array(W.MAST['root'])+(0, 0, W.MAST['height_m'])).tolist()} for frame in (500, 515, 530)},
             'holdout530_source_top_px': [82., 271.], 'holdout530_source_top_bound_px': 10.,
             'holdout530_top_residual_px': (project(530, np.array(W.MAST['root'])+(0, 0, W.MAST['height_m']))-[82., 271.]).tolist(),
             'holdout530_vertical_error_open': True}
    checks['fixed_mast_footprint_has_curb_or_walk_support'] = all(W.highest_surface(
        (W.MAST['root'][0]+W.MAST['base_radius_m']*math.cos(a), W.MAST['root'][1]+W.MAST['base_radius_m']*math.sin(a)), layout)[0]['z_m'] == .14 for a in np.linspace(0., 2*math.pi, 65))
    exact_path = OUT/'CITY_GROUND_R15_EXACT_TIRE_CURB_PREFLIGHT.json'
    if args.check_exact_tire:
        exact = exact_tire_witness(); exact_path.write_text(json.dumps(exact, indent=2, sort_keys=True)+'\n')
    else:
        exact = json.loads(exact_path.read_text())
    checks['known_early_actual_tire_intrusion_preserved_as_open'] = len(exact['rows']) == 41 and exact['rows'][0]['frame'] == 503.25 and exact['rows'][-1]['frame'] == 508.25
    native_protected = {
        'car_references/video01/departure_contour_candidate_r15.py': '2d02ed7d42268cdb074ee8bd1d70935246c23823e6585ac2fda66d70c5325470',
        'car_references/video01/departure_physical_native_r15.py': '8eee18cf61e8f1e47a72b87db7674c11d41dd3cd3636f9e26eac08e114964f29',
        'car_references/video01/departure_physical_native_history_r15.py': '530a21a15c4676d2298f4cb5e47a46ee04882932711d33dccf3d567b87eb5c63',
        'car_references/video01/departure_physical_native_smoke_r15.py': 'f55065cc01c800e899e977352b08d8eb65d7d4af947b2397b7f8a001866b9230'}
    checks['frozen_actor_and_physical_bridge_source_unchanged'] = all(sha(REPO/p) == h for p, h in native_protected.items())
    report = {'schema': 'V01_CITY_GROUND_R15_PURE_PREFLIGHT_01', 'status': 'INACTIVE_F515_NATIVE_DIAGNOSTIC_CANDIDATE',
              'recipe': W.geometry_contract(), 'checks': checks, 'meshes': meshes, 'current_12_hubs': hubs,
              'highest_surface_negative_and_context_probes': probes,
              'source_palm_observation_file_sha256': sha(observation_path), 'old_world_points_discarded': True,
              'source_private_exact_1080x1920_frame_sha256': SOURCE_FRAME_SHA256,
              'source_time_rule': 'frame_zero_based/24 seconds; original reference SHA in recipe',
              'palm_foot_pixel_residuals': measurements, 'palm_van_point_clearance': palm_van,
              'far_curb_source_500_top_edge_points_px': [[600, 916], [1000, 955]],
              'far_curb_source_manual_bound_px': 8, 'far_curb_correspondence_confidence': 'MEDIUM; top step edge, not asphalt colour edge',
              'fixed_far_curb_lines_current_and_holdout': curb_lines,
              'near_curb_source_500_edge_points_px': [[267, 1470], [391, 1700], [494, 1910]],
              'near_curb_source_manual_bound_px': 12, 'near_curb_road_face_x_m': 1.05,
              'fullheight_footprint_source_sha256': sha(footprint_path),
              'road_plan_footprint_current_and_holdout': [r for r in clearances if r['frame'] in (500, 515, 530, 533)],
              'allframe_minimum_conservative_footprint_record': min(clearances, key=lambda x: x['horizontal_boundary_gap_m']),
              'mast': mast, 'exact_licensed_tire_curb_preflight_sha256': sha(exact_path),
              'protected_source': native_protected,
              'pure_check_count': len(checks), 'pure_checks_pass': all(checks.values()),
              'native_geometry_build_and_reopen_pending': True, 'native_frame_scope': [515],
              'motion_pass': False, 'visual_pass': False, 'full_world_registration_pass': False,
              'known_open': ['Actual source tire vertices intersect near curb at503.25..508.25; no physical history activation.',
                  'Far branch width and finite road continuation are explicit world inference, not uniquely recovered.',
                  'Far palm is near the edge of its source foot uncertainty.',
                  'Mast holdout530 top y residual13.03px remains open; no per-frame mast correction.',
                  'Upper facades, old farther palm rows and positive-Y decorative garden remain preserved and unregistered.',
                  'Existing positive-Y grass inset/crosswalks are not retopologized; future S19/S22/S24 holdouts are required.',
                  'A positive full-height footprint gap is conservative plan evidence, not an actual triangle collision pass.']}
    (OUT/'CITY_GROUND_R15_PURE_PROOF.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    print(json.dumps({'checks': checks, 'pass': all(checks.values()), 'F515_footprint': [r for r in clearances if r['frame'] == 515],
                      'palm_van_minimum_m': min(r['minimum_point_to_fullheight_van_footprint_m'] for r in palm_van)}, indent=2))
    if not all(checks.values()):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
