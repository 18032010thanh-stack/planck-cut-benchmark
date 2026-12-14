#!/usr/bin/env python3
"""Read-only T1 fan reconstruction from actual receipt and locked source.

No bpy, BMesh, Blender subprocess, render, geometry mutation, or normal-input
perturbation. Reproduces the pinned Blender4.3.2 codec in NumPy float32 and
compares an explicit adjacent-face permutation as a proposed basis change.
"""
from __future__ import annotations
import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np


PIVOT = 11642
EXPECTED_FACES = (9243, 9244, 9245, 9415, 10466, 10475)
SWAP = (9243, 9244)
F = np.float32


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def normalize(v):
    v = np.asarray(v, dtype=np.float32)
    return v/np.linalg.norm(v)


def safe_acos_approx(v):
    """Blender4.3.2 BLI_math_base.hh polynomial, float32 intermediate values."""
    v = F(v); m = abs(v)
    m = F(1)-F(F(1)-m) if m < F(1) else F(1)
    polynomial = F(F(1.5707963267)+m*F(F(-.213300989)+m*F(F(.077980478)+m*F(-.02164095))))
    a = F(np.sqrt(F(1)-m)*polynomial)
    return F(math.pi)-a if v < 0 else a


def as_short(value):
    return int(np.floor(F(F(value)*F(32767)+F(.5))))


def encode_decode(space, supplied):
    n, ref, ortho = (space[k] for k in ('normal', 'reference', 'orthogonal'))
    ra, rb = space['ref_alpha'], space['ref_beta']
    # All six native target directions are identical. The wrapper normalizes
    # each, and the per-fan setter averages them in float32 before encoding.
    target = normalize(supplied)
    average = np.zeros(3, dtype=np.float32)
    for _ in EXPECTED_FACES:
        average += target
    average *= F(1./len(EXPECTED_FACES))
    assert not np.all(np.abs(n-average) <= F(1e-4))
    ca = F(n@average); a = safe_acos_approx(ca); pi2 = F(2*math.pi)
    ai = as_short(-(pi2-a)/(pi2-ra)) if a > ra else as_short(a/ra)
    projected = normalize(average-n*ca)
    cb = F(ref@projected)
    snapped = bool(cb >= F(.9999))
    if snapped:
        bi = 0
    else:
        b = safe_acos_approx(cb)
        if F(ortho@projected) < 0:
            b = pi2-b
        bi = as_short(-(pi2-b)/(pi2-rb)) if b > rb else as_short(b/rb)
    af, bf = F(ai)/F(32767), F(bi)/F(32767)
    alpha = F((ra if af > 0 else pi2-ra)*af)
    beta = F((rb if bf > 0 else pi2-rb)*bf)
    result = n*np.cos(alpha)+ref*np.sin(alpha)*np.cos(beta)+ortho*np.sin(alpha)*np.sin(beta)
    return {'normalized_supplied': target.tolist(), 'float32_fan_average': average.tolist(),
            'cos_alpha': float(ca), 'cos_beta': float(cb), 'beta_snap': snapped,
            'signed_projected_beta_radians': float(math.atan2(float(ortho@projected), float(ref@projected))),
            'short2': [ai, bi], 'predicted_output': result.tolist(),
            'target_vector_error': float(np.linalg.norm(result-np.asarray(supplied))),
            'code_model_limits': 'Pinned formulas and observed face normals; NumPy is not claimed bit-identical to compiled Blender SIMD'}


def construct_space(entry, rows, points):
    """Follow the actual closed, smooth, consistently oriented six-face fan."""
    outgoing, incoming = {}, {}
    for face, row in rows.items():
        cycle = row['face_vertices_after']; i = cycle.index(PIVOT)
        outgoing[face], incoming[face] = cycle[(i+1)%3], cycle[(i-1)%3]
    by_outgoing = {vertex: face for face, vertex in outgoing.items()}
    assert len(by_outgoing) == 6 and set(outgoing.values()) == set(incoming.values())
    edges = {v: normalize(points[v]-points[PIVOT]) for v in by_outgoing}
    order, edge_order = [], [outgoing[entry]]
    face = entry
    while True:
        assert face not in order
        order.append(face); edge_order.append(incoming[face])
        face = by_outgoing[incoming[face]]
        if face == entry:
            break
    assert len(order) == 6 and edge_order[0] == edge_order[-1]
    normal = np.zeros(3, dtype=np.float32)
    for k, face in enumerate(order):
        angle = safe_acos_approx(F(edges[edge_order[k]]@edges[edge_order[k+1]]))
        normal += np.asarray(rows[face]['geometric_normal_after'], dtype=np.float32)*angle
    normal = normalize(normal)
    vector = edges[edge_order[0]]
    projection = F(vector@normal)
    assert abs(projection) < F(.9999), 'Actual proposed basis is invalid'
    reference = normalize(vector-normal*projection)
    orthogonal = normalize(np.cross(normal, reference))
    alpha = F(0.)
    for vertex in edge_order[:-1]:
        alpha += safe_acos_approx(F(edges[vertex]@normal))
    alpha /= F(6)
    # This fan is cyclic: other edge == reference edge. Its projected dot is
    # above .9999 and Blender sets ref_beta = 2*pi.
    space = {'normal': normal, 'reference': reference, 'orthogonal': orthogonal,
             'ref_alpha': alpha, 'ref_beta': F(2*math.pi)}
    serial = {k: v.tolist() if isinstance(v, np.ndarray) else float(v) for k, v in space.items()}
    serial.update({'entry_source_face': entry, 'reference_edge': [PIVOT, edge_order[0]],
                   'fan_face_order': order, 'edge_vertex_order': edge_order,
                   'reference_edge_dot_auto_normal': float(projection)})
    return space, serial


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[3])
    p.add_argument('--diagnostic', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    sys.path.insert(0, str(args.repo))
    from car_references.video01.dirty_kidney_winding_refinement import _source_contract
    source = _source_contract()
    actual = json.loads(args.diagnostic.read_text())
    assert actual['run_id'] == '49191807288' or actual['run_id'] == 49191807288
    assert actual['normal_vector_limit_unchanged'] == .008
    assert actual['above_limit_corner_count'] == 6 and actual['changed_sharp_edge_count'] == 0
    assert actual['stage_corner_identity_keys_unchanged'] and actual['edge_keys_unchanged']
    rows = {r['native_polygon']: r for r in actual['top20_largest_corner_errors'] if r['source_vertex'] == PIVOT}
    assert set(rows) == set(EXPECTED_FACES)
    assert all(row['source_raw_face_ids'] == [face] for face, row in rows.items())
    target = np.asarray(rows[9243]['before_normal'])
    measured = np.asarray(rows[9243]['after_normal'])
    assert all(np.array_equal(row['before_normal'], target) and np.array_equal(row['after_normal'], measured)
               for row in rows.values())
    assert all(row['smooth_before'] and row['smooth_after'] and row['selected_for_reverse'] for row in rows.values())
    assert all(not edge['sharp_before'] and not edge['sharp_after'] for row in rows.values() for edge in row['face_edges'])
    vehicle = args.repo/'car_references/video01/vehicle.py'
    tree = ast.parse(vehicle.read_text())
    functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                 and node.name in ('_dirty_panel_position', '_dirty_attachment_position')]
    namespace = {'math': math}
    exec(compile(ast.Module(body=functions, type_ignores=[]), str(vehicle), 'exec'), namespace)
    ids = sorted({v for row in rows.values() for v in row['face_vertices_after']})
    points = {v: np.asarray(namespace['_dirty_attachment_position'](source['positions'][v], 'kidney_grille'),
                            dtype=np.float32) for v in ids}
    assert np.array_equal(points[PIVOT], rows[9243]['position_after'])
    simulations = []
    for entry in EXPECTED_FACES:
        space, serial = construct_space(entry, rows, points)
        simulation = encode_decode(space, target)
        pred = np.asarray(simulation['predicted_output'])
        q = normalize(measured-np.asarray(space['normal'])*(np.asarray(space['normal'])@measured))
        simulation.update({'basis': serial, 'predicted_to_actual_vector_error': float(np.linalg.norm(pred-measured)),
                           'actual_output_azimuth_in_reconstructed_basis_radians': float(math.atan2(
                                float(space['orthogonal']@q), float(space['reference']@q)))})
        simulations.append(simulation)
    # An adjacent swap affects earliest incident-source-face selection only at
    # common vertices of those two faces. Here that intersection is exactly1.
    assert SWAP[1] == SWAP[0]+1
    assert set(source['faces'][SWAP[0]]) & set(source['faces'][SWAP[1]]) == {PIVOT}
    original_order = list(range(len(source['faces'])))
    new_order = original_order.copy(); new_order[SWAP[0]], new_order[SWAP[1]] = new_order[SWAP[1]], new_order[SWAP[0]]
    def first_face(order):
        first = {}
        for source_face in order:
            for vertex in source['faces'][source_face]:
                first.setdefault(vertex, source_face)
        return first
    first_a, first_b = first_face(original_order), first_face(new_order)
    changed = {v: [first_a[v], first_b[v]] for v in first_a if first_a[v] != first_b[v]}
    assert changed == {PIVOT: [9243, 9244]}
    result = {'schema': 'V01_R12_T1_ACTUAL_NORMAL_BETA_AUDIT_R01',
              'scope': 'Read-only pinned-code/numeric analysis; no native Blender run or production mutation',
              'probe_sha256': sha(__file__), 'diagnostic_file': str(args.diagnostic),
              'diagnostic_sha256': sha(args.diagnostic),
              'actual_run_id': actual['run_id'], 'actual_commit': actual['source_commit'],
              'actual_helper_sha256': actual['module_sha256'], 'source_asset_sha256': actual['source_asset_sha256'],
              'actual_max_vector_error': actual['max_vector_error'],
              'actual_unselected_max_vector_error': actual['group_statistics']['unselected']['max'],
              'actual_above_limit_keys': actual['above_limit_corner_keys_and_errors'],
              'actual_before_normal': target.tolist(), 'actual_after_normal': measured.tolist(),
              'actual_middle_normal': rows[9243]['after_bmesh_before_setter_normal'],
              'actual_middle_target_error': rows[9243]['before_to_bmesh_vector_error'],
              'actual_sharp_changes': actual['changed_sharp_edge_count'],
              'actual_position_hash_equal': actual['position_sha256_before'] == actual['position_sha256_after'],
              'deformation_functions_AST_sha256': hashlib.sha256(ast.dump(ast.Module(body=functions, type_ignores=[]),
                      include_attributes=False).encode()).hexdigest(),
              'reconstructed_neighbour_positions_float32': {str(v): points[v].tolist() for v in ids},
              'pivot_position_matches_native_exactly': True,
              'neighbour_position_limit': 'Other6 exact native vertex coordinates were not emitted in T1; reconstructed from hash-locked source and current frozen affine deformation, cast to native float32',
              'fan_simulations': simulations,
              'smallest_proposed_method': {'kind': 'Adjacent source-face record swap9243/9244, preserving both complete triangle cycles and all supplied target directions',
                  'changed_earliest_incident_source_faces': {str(k): v for k, v in changed.items()},
                  'new_first_fan_source_face': 9244, 'new_reference_edge': [11642, 11643],
                  'positions_changed': False, 'triangle_winding_changed_beyond_original_coherent_reversal': False,
                  'sharp_flags_changed': False, 'target_normals_perturbed': False,
                  'normal_limit_changed': False,
                  'required_contract_change': 'Track source-triangle identity through the explicit two-face permutation; persist order and remap normal/material/UV/shell/anomaly receipts, never compare changed polygon indices as original identities',
                  'native_not_yet_executed': True},
              'primary_sources': [
                  'https://github.com/blender/blender/blob/v4.3.2/source/blender/blenkernel/intern/mesh_normals.cc',
                  'https://github.com/blender/blender/blob/v4.3.2/source/blender/blenlib/BLI_math_base.hh'],
              'native_fix_pass': False, 'visual_pass': False}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(json.dumps({'output': str(args.output), 'sha256': sha(args.output),
                      'original_entry': simulations[0], 'proposed_entry': simulations[1]}, indent=2))


if __name__ == '__main__':
    main()
