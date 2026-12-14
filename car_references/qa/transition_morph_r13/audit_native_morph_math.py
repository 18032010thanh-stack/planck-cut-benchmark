#!/usr/bin/env python3
"""Small analytic arrays only. No image files, OpenCV import or renderer."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path
import stat
import sys
import zipfile

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from car_references.infra.native_transition_morph_r13 import (
    forward_splat, morph_from_fields, transport_jacobian)
from car_references.infra.native_morph_dependency import safe_zip_entries


def audit():
    results = {}
    # A known source patch shifts four pixels between inputs. At u=.5 it
    # must occupy the midpoint, not the inverse-sampling sign error position.
    a, b = np.zeros((12, 16, 3), np.uint8), np.zeros((12, 16, 3), np.uint8)
    a[4:8, 3:6] = (40, 130, 230)
    b[4:8, 7:10] = (40, 130, 230)
    forward = np.zeros((12, 16, 2), np.float32)
    forward[:, :, 0] = 4.
    backward = -forward
    weight = np.ones((12, 16), np.float32)
    baseline = np.rint(.5*a + .5*b).astype(np.uint8)
    midpoint, proof, _ = morph_from_fields(a, b, forward, backward, weight, weight, .5, baseline)
    assert np.array_equal(midpoint[4:8, 5:8], np.broadcast_to([40, 130, 230], (4, 3, 3)))
    assert not np.any(midpoint[4:8, :4]) and not np.any(midpoint[4:8, 10:])
    results['known_translation_has_correct_forward_direction_and_midpoint'] = True
    for alpha, expected in ((0, a), (1, b)):
        output, _, _ = morph_from_fields(a, b, forward, backward, weight, weight, alpha, baseline)
        assert np.array_equal(output, expected)
    results['exact_endpoint_identity'] = True
    zero = np.zeros_like(weight)
    output, _, _ = morph_from_fields(a, b, forward, backward, zero, zero, .5, baseline)
    assert np.array_equal(output, baseline)
    results['unsupported_correspondences_preserve_exact_uniform_baseline'] = True
    # One unsupported component retains its complete native samples. A missing
    # correspondence is never interpreted as permission to erase that layer.
    warped, coverage = forward_splat(a, forward, zero, .5)
    assert np.array_equal(warped, a) and not coverage.any()
    results['componentwise_missing_transport_preserves_original_detail'] = True
    zero_field = np.zeros_like(forward)
    output, _, _ = morph_from_fields(a, b, zero_field, zero_field, weight, weight, .5, baseline)
    assert np.array_equal(output, baseline)
    results['zero_flow_has_no_rounding_only_fake_improvement'] = True
    # Affine transport with positive 1.2x scale is valid; a mirror fold and
    # a >4x expansion are rejected independently of image content.
    yy, xx = np.indices((12, 16), dtype=np.float32)
    field = np.stack((.4*xx, .4*yy), axis=2)
    valid, determinant, minimum, maximum = transport_jacobian(field, .5)
    assert valid.all() and np.allclose(determinant, 1.44, atol=1e-6)
    assert np.allclose(minimum, 1.2, atol=1e-6) and np.allclose(maximum, 1.2, atol=1e-6)
    field[:, :, 0] = -4*xx
    assert not transport_jacobian(field, .5)[0].any()
    field = np.stack((8*xx, 8*yy), axis=2)
    assert not transport_jacobian(field, .5)[0].any()
    results['transport_jacobian_detects_fold_and_excessive_expansion'] = True
    rng = np.random.default_rng(147)
    aa = rng.integers(0, 256, size=(13, 17, 3), dtype=np.uint8)
    bb = rng.integers(0, 256, size=(13, 17, 3), dtype=np.uint8)
    ff = rng.uniform(-3, 3, size=(13, 17, 2)).astype(np.float32)
    ww = rng.uniform(0, 1, size=(13, 17)).astype(np.float32)
    base = np.rint(.36*aa + .64*bb).astype(np.uint8)
    first = morph_from_fields(aa, bb, ff, -ff, ww, 1-ww, .64, base)[0]
    second = morph_from_fields(aa, bb, ff, -ff, ww, 1-ww, .64, base)[0]
    assert np.array_equal(first, second) and first.min() >= 0 and first.max() <= 255
    results['convex_rgb_bounds_and_deterministic_splat'] = True
    ff[0, 0, 0] = np.nan
    try:
        forward_splat(aa, ff, ww, .64)
        raise AssertionError('Nonfinite field was accepted')
    except RuntimeError:
        pass
    results['nonfinite_transport_fails_closed'] = True
    # Artifact and wheel extraction share this safety boundary.
    for name, mode in (('../escape', 0), ('/absolute', 0), ('safe', stat.S_IFLNK | 0o777)):
        memory = io.BytesIO()
        with zipfile.ZipFile(memory, 'w') as archive:
            info = zipfile.ZipInfo(name)
            info.external_attr = mode << 16
            archive.writestr(info, b'bad')
        with zipfile.ZipFile(io.BytesIO(memory.getvalue())) as archive:
            try:
                safe_zip_entries(archive)
                raise AssertionError('Unsafe ZIP member was accepted')
            except RuntimeError:
                pass
    results['artifact_path_traversal_and_symlinks_rejected'] = True
    return {'schema': 'NATIVE_MORPH_ANALYTIC_TRANSPORT_AUDIT_R13', 'checks': results,
            'status': 'PURE_ARITHMETIC_AND_ARCHIVE_GUARDS_PASS_NATIVE_DIS_RUNTIME_PENDING',
            'test_input': 'SMALL_ANALYTIC_NUMERIC_ARRAYS_ONLY', 'opencv_imported': False,
            'native_or_reference_image_read': False, 'renderer_executed': False,
            'visual_pass': False, 'motion_pass': False,
            'module_sha256': {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in (
                'car_references/infra/native_morph_dependency.py',
                'car_references/infra/native_transition_morph_r13.py',
                'car_references/infra/native_transition_morph_job.py')}}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=Path(__file__).with_name('ANALYTIC_TRANSPORT_AUDIT.json'))
    args = parser.parse_args()
    result = audit()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'status': result['status'], 'checks': len(result['checks'])}))
