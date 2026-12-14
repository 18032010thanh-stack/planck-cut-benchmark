"""Verify and preserve the actual R12Q build-only GitHub artifact, without Blender."""
from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path


def sha(data):
    return hashlib.sha256(data).hexdigest()


def preserve(artifact_root: Path, output: Path):
    integrity = json.loads((artifact_root / 'DOWNLOAD_INTEGRITY.json').read_text())
    assert integrity['artifact_id'] == 16705327876
    assert integrity['archive_sha256'] == 'a15534f5e27758df69dc24a7971755c06f8c77dd45b87daf1145231a5e439e0e'
    assert all(integrity[k] for k in ('github_digest_matched', 'archive_size_matched', 'zip_crc_pass', 'safe_members_pass'))
    source = '6682b411b5e07eb15c18cf05691506623e4081b4'
    receipts = artifact_root / 'car_native_audit/receipts'
    summary = json.loads((receipts / 'native_audit_summary.json').read_text())
    assert summary['git_sha'] == source and summary['run_id'] == '49183610535'
    assert summary['beauty_render_count'] == summary['auxiliary_render_count'] == 0
    assert [r['frame'] for r in summary['frames']] == [36, 181, 290, 383, 387]
    report = {'schema': 'R12Q_ACTUAL_NATIVE_CONSTRUCTION_REVIEW_01', 'source_sha': source,
              'run_id': 49183610535, 'artifact_id': 16705327876,
              'archive_sha256': integrity['archive_sha256'], 'plan_id': summary['plan_id'],
              'frames': [], 'preserved_files': [], 'visual_pass': False, 'motion_pass': False,
              'environment_pass': False, 'full_current_video_QA_rounds': 0,
              'scope': 'Actual Blender 4.3.2 construction/API guards; no beauty or auxiliary pixels.'}
    for r in summary['frames']:
        raw = (receipts / r['receipt']).read_bytes()
        assert sha(raw) == r['receipt_sha256']
        d = json.loads(raw); b = d['builder_metadata']; n = r['frame']
        assert d['source']['git_sha'] == source and d['source']['frame'] == n
        assert not d['source']['rendered_pixels_exist'] and d['native_dependency_graph_evaluated']
        assert d['status'] == 'CONSTRUCTION_GUARDS_EXECUTED_NOT_VISUAL_OR_MOTION_PASS'
        row = dict(r)
        if n == 36:
            a = b['clean_caliper_winding']['calipers']
            assert len(a) == 4
            row['calipers'] = [{k: x[k] for k in ('physical_side', 'triangles', 'opposed_faces_before',
                'opposed_faces_after', 'native_source_position_max_abs_error_m',
                'normal_corner_max_vector_error', 'native_import_already_aligned_no_mutation')} for x in a]
            assert all(x['opposed_faces_after'] == 0 and x['positions_UV_materials_smooth_flags_custom_normal_flag_unchanged'] for x in a)
        if n in (181, 290):
            a = b['component_probe_build_only']; f = b['front_intake_geometry']
            assert len(a['capture_files']) == 26 and a['temporary_diagnostics_restored']
            assert not a['render_capture_completed'] and a['additional_render_calls'] == 0
            assert all(x['file_slot_rna'] == 'NodeOutputFileSlotFile' for x in a['capture_files'])
            row['component_slots'] = 26
            row['temporary_diagnostics_restored'] = True
            row['body_normal_error'] = f['body_evaluated_preservation']['evaluated_unselected_corner_normal_max_vector_error']
            row['grille_normal_error'] = f['grille_evaluated_preservation']['evaluated_unselected_corner_normal_max_vector_error']
            row['source_corner_binding'] = f['component_normal_records']['painted_intake_and_tunnel']['source_seam_identity_binding']
            assert row['body_normal_error'] <= .001 and row['grille_normal_error'] <= .001
        if n in (383, 387):
            a = b['photo_phone_currency_layering']['notes']
            fields = ('all_projected_vertices_max_error_px1080', 'incoming_direction_max_error',
                      'normal_direction_max_error', 'camera_ray_similarity_max_error_m',
                      'legacy_world_reconstructed_pixel_error_px1080')
            row['currency_note_count'] = len(a)
            row['currency_max_errors'] = {k: max(x[k] for x in a) for k in fields}
            row['currency_min_phone_clearance_m'] = min(x['phone_depth_clearance_m'] for x in a)
            assert all(row['currency_max_errors'][k] == 0 for k in fields[:-1])
            assert row['currency_min_phone_clearance_m'] > 0
        report['frames'].append(row)
    output.mkdir(parents=True, exist_ok=True)
    for member in integrity['members']:
        path = artifact_root / member['file']; raw = path.read_bytes()
        assert sha(raw) == member['sha256'] and len(raw) == member['bytes']
        assert path.suffix == '.json'
        packed = gzip.compress(raw, compresslevel=9, mtime=0)
        target = output / (member['file'] + '.gz'); target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(packed)
        report['preserved_files'].append({'path': str(target.relative_to(output)),
            'raw_bytes': len(raw), 'raw_sha256': sha(raw), 'gzip_bytes': len(packed), 'gzip_sha256': sha(packed)})
    (output / 'ACTUAL_CONSTRUCTION_REVIEW.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(); p.add_argument('artifact', type=Path); p.add_argument('output', type=Path)
    a = p.parse_args(); result = preserve(a.artifact, a.output)
    print(json.dumps({k: result[k] for k in ('run_id', 'frames', 'visual_pass', 'motion_pass', 'environment_pass')}, indent=2))
