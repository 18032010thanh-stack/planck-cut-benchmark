"""Numeric all-ray environment candidate; no bpy, render, or source pixels.

The sky quadrature is a primary-equation estimate, not native transport.
Parameters describe one fixed world field per shot, independent of the car.
"""
from __future__ import annotations

import argparse
import copy
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('angular_audit', HERE/'angular_environment_audit.py')
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)

DUST = 1.0
CLEAR_FACTOR = .5
CLOUD_ADDITION = 1.0
HORIZON_Z = (0.0, .1)


def gate(directions):
    t = np.clip((directions[:, 2]-HORIZON_Z[0])/(HORIZON_Z[1]-HORIZON_Z[0]), 0, 1)
    return t*t*(3-2*t)


def fields(frame, directions, physics, coeff, xyz, cloud, kloof):
    old = A.old_physical_field(frame, directions, physics, coeff, xyz, kloof)
    reduced = copy.deepcopy(physics)
    name = ('S08 physical Nishita aligned to actual SUN' if frame == 181
            else 'Day physical Nishita without duplicate solar disc')
    node = next(n for n in reduced['world']['graph']['nodes'] if n['name'] == name)
    node['properties']['dust_density'] = DUST
    dust = A.old_physical_field(frame, directions, reduced, coeff, xyz, kloof)
    _, cover = A.camera_cloud_field(frame, directions, physics, cloud)
    h = gate(directions)
    return old, dust, cover, h


def normalized(old, altered, h, directions, omega):
    """Keep lower-world/horizon baseline; solve one neutral up-Y gain."""
    keep = old*(1-h[:, None])
    variable = altered*h[:, None]
    target = A.irradiance(old, directions, omega)['up']['Y']
    fixed = A.irradiance(keep, directions, omega)['up']['Y']
    denominator = A.irradiance(variable, directions, omega)['up']['Y']
    gain = (target-fixed)/denominator
    return keep+gain*variable, float(gain)


def summarize(old, new, directions, omega):
    before = A.irradiance(old, directions, omega)
    after = A.irradiance(new, directions, omega)
    return {'baseline_irradiance': before, 'candidate_irradiance': after,
            'Y_change_fraction': {k: after[k]['Y']/before[k]['Y']-1 for k in before},
            'RGB_ratio': {k: (np.array(after[k]['RGB'])/before[k]['RGB']).tolist() for k in before},
            'pointwise_radiance_Y_ratio': A.stats((new@A.LUMA)/(old@A.LUMA))}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--workspace', type=Path, required=True)
    p.add_argument('--nishita-source', type=Path, required=True)
    p.add_argument('--kloof-hdr', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    repo = args.workspace/'production'
    inherited = A.load(HERE/'ANGULAR_ENVIRONMENT_NUMERIC.json')
    assert A.sha(args.nishita_source) == A.NISHITA_SHA
    assert A.sha(args.kloof_hdr) == A.KLOOF_SHA
    cloud_path = repo/'car_references/assets/sky/cloud_layers_2k.hdr'
    assert A.sha(cloud_path) == A.CLOUD_SHA
    spec = importlib.util.spec_from_file_location('inherited_hdr_reader', repo/'car_references/qa/probes/audit_lookout_sky_numeric.py')
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    cloud, kloof = reader.read_hdr(cloud_path), reader.read_hdr(args.kloof_hdr)
    xyz = np.array(inherited['xyz_matrix'])
    coeff = A.parse_spectral_constants(args.nishita_source)
    report = {'schema': 'V01_R12_COHERENT_REFLECTION_ENVIRONMENT_NUMERIC_R01',
              'script_sha256': A.sha(__file__), 'angular_math_sha256': A.sha(HERE/'angular_environment_audit.py'),
              'baseline_Q_source': A.Q_SHA, 'reference_pixels_used': False,
              'Blender_executed': False, 'render_calls': 0,
              'parameters': {'new_dust_density': DUST, 'clear_scalar': CLEAR_FACTOR,
                             'cloud_scalar_addition': CLOUD_ADDITION,
                             'horizon_old_to_new_z_smoothstep': HORIZON_Z,
                             'cloud_coverage': 'Exact existing camera mask, including its altitude gate and S15 max .76',
                             'gain_method': 'One neutral scalar per shot; preserve estimated unoccluded upper-hemisphere upward Y'},
              'status': 'NUMERIC_SANITY_ONLY_NATIVE_GATE_OPEN', 'frames': {},
              'limits': inherited['limits']+[
                  'The 3:1 full-cloud/clear modulation is a conservative authored weather contrast, not recovered source radiometry.',
                  'Changing this environment intentionally changes all non-camera ray illumination, including diffuse and volume.',
                  'An identical camera-visible field is preserved; cloud topology is shared but its artistic camera colour grade is not treated as HDR radiance.']}
    for frame, job in ((181, 2), (290, 5)):
        folder = args.workspace/f'evidence/r12q/car-receipts-49183610489-1-v01-{job:03}-{frame:06}-{frame:06}/paint_components/F{frame:06}'
        physics = A.load(folder/'production_scene_fingerprint_payload.json')
        convergence = []
        for nz, na in ((48, 192), (96, 384)):
            directions, omega = A.hemisphere(nz, na)
            old, dust, cover, h = fields(frame, directions, physics, coeff, xyz, cloud, kloof)
            dust_only, dust_gain = normalized(old, dust, h, directions, omega)
            full, gain = normalized(old, dust*(CLEAR_FACTOR+CLOUD_ADDITION*cover[:, None]), h, directions, omega)
            convergence.append({'grid': [nz, na], 'neutral_gain': gain,
                                'dust_only_gain': dust_gain,
                                'dust_only': summarize(old, dust_only, directions, omega),
                                'full_candidate': summarize(old, full, directions, omega)})
        # Report a wide fixed-angle cone as a holdout, not only a selected image ROI.
        center = np.array(inherited['frames'][str(frame)]['reflected_ray_centroid'])
        directions, omega = A.hemisphere(96, 384)
        cone = directions@center >= np.cos(np.radians(20))
        old, dust, cover, h = fields(frame, directions[cone], physics, coeff, xyz, cloud, kloof)
        gain = convergence[-1]['neutral_gain']
        new = old*(1-h[:, None])+dust*(CLEAR_FACTOR+CLOUD_ADDITION*cover[:, None])*h[:, None]*gain
        report['frames'][str(frame)] = {
            'physics_sha256': A.sha(folder/'production_scene_fingerprint_payload.json'),
            'convergence': convergence,
            'gain_relative_coarse_fine_change': convergence[0]['neutral_gain']/gain-1,
            'fixed_world_holdout_cone': {'center': center.tolist(), 'radius_degrees': 20,
                'direction_samples': int(cone.sum()), 'cloud_coverage': A.stats(cover),
                'radiance_Y_ratio': A.stats((new@A.LUMA)/(old@A.LUMA))},
            'runtime_gain': gain,
            'old_lower_hemisphere_preserved_by_mix_gate': True}
        print(json.dumps({'frame': frame, 'gain': gain,
                          'gain_convergence_relative': report['frames'][str(frame)]['gain_relative_coarse_fine_change'],
                          'five_axis_Y_delta': convergence[-1]['full_candidate']['Y_change_fraction'],
                          'broad_cone_Y_ratio': report['frames'][str(frame)]['fixed_world_holdout_cone']['radiance_Y_ratio']}))
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
