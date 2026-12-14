"""Preserve the actual S07 GitHub construction evidence; no Blender invocation."""
import gzip
import hashlib
import json
import math
from pathlib import Path


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def preserve(root, output):
    root, output = Path(root), Path(output)
    integrity = json.loads((root / 'DOWNLOAD_INTEGRITY.json').read_text())
    require(integrity['artifact_id'] == 16706806783 and integrity['archive_sha256'] ==
        '83d22fb9d158b5aa40fd19168051f1592b3dd8122db4f3f7d74b0954017394dd', 'Wrong native artifact')
    require(all(integrity[k] for k in ('github_digest_matched', 'archive_size_matched',
        'zip_crc_pass', 'safe_members_pass')), 'Artifact integrity failure')
    source = '3b80dc760484dd9f44ae23bbf8b2c34fb05eabcf'
    plan = json.loads((root / 'car_render_plan.json').read_text())
    identity = dict(plan); plan_id = identity.pop('plan_id')
    require(sha(json.dumps(identity, sort_keys=True, separators=(',', ':')).encode()) ==
        plan_id and plan['git_sha'] == source, 'Immutable plan mismatch')
    receipts = root / 'car_native_audit/receipts'
    summary = json.loads((receipts / 'native_audit_summary.json').read_text())
    require(summary['git_sha'] == source and summary['run_id'] == '49186659065'
        and summary['plan_id'] == plan_id, 'Native summary identity mismatch')
    require(summary['beauty_render_count'] == summary['auxiliary_render_count'] == 0
        and not summary['saved_scene_reopen_checked'], 'Wrong diagnostic scope')
    require([r['frame'] for r in summary['frames']] == [125, 129, 135, 141, 147], 'Frame scope mismatch')
    report = {'schema': 'R12S_ACTUAL_NATIVE_S07_CONSTRUCTION_REVIEW_01',
        'source_sha': source, 'run_id': 49186659065, 'artifact_id': integrity['artifact_id'],
        'archive_sha256': integrity['archive_sha256'], 'plan_id': plan_id,
        'frames': [], 'preserved_files': [], 'visual_pass': False, 'motion_pass': False,
        'environment_pass': False, 'full_current_video_QA_rounds': 0,
        'scope': 'Five actual Blender 4.3.2 build-only guards; no beauty, auxiliary capture, or save/reopen test.'}
    for row in summary['frames']:
        raw = (receipts / row['receipt']).read_bytes()
        require(sha(raw) == row['receipt_sha256'], 'Native receipt hash mismatch')
        d = json.loads(raw); b = d['builder_metadata']; n = row['frame']
        require(d['source']['git_sha'] == source and d['source']['frame'] == n
            and not d['source']['rendered_pixels_exist'] and d['native_dependency_graph_evaluated'],
            'Native frame identity/evaluation mismatch')
        h = b['handheld_phone']; a = h['S07_rigid_listing_phone']
        require(h['shot'] == 7 and h['frame_zero_based'] == n
            and h['source_metric_applied_once'] and not h['camera_parenting'], 'Wrong physical phone')
        require(a['module_sha256'] == 'ff8626c99bdc38b8ad05e8133cfb00a5e200b972fc2b5c1db6ea0a94dc606a95', 'Wrong S07 helper')
        require(a['main_camera_world_matrix_unchanged'] and a['all_phone_UI_under_one_root']
            and a['metric_applied_only_by_shared_owner'], 'Native preservation guard failed')
        capture = a['capture']
        require(capture['same_absolute_frame_required'] == n and not capture['source_pixels_used']
            and capture['capture_parent'] is None and not capture['handheld_lens_optics_claimed'],
            'Wrong independent same-frame native capture contract')
        require(not b['interaction_registry']['missing_required_anchor_ids'], 'Missing registry anchors')
        contacts = a['native_surface_contacts']
        require(set(contacts) == {'phone_hold', 'phone_shutter', 'phone_bottom_support'}, 'Contact scope mismatch')
        for contact in contacts.values():
            normal, tangent = contact['surface_normal_world'], contact['surface_tangent_world']
            require(contact['contact_binding_kind'] == 'ACTUAL_NATIVE_SURFACE_RAY_HIT'
                and not contact['anatomical_contact_pass'], 'Contact proof mislabelled')
            require(abs(sum(x*x for x in normal)-1) < 1e-5
                and abs(sum(x*x for x in tangent)-1) < 1e-5
                and abs(sum(x*y for x,y in zip(normal,tangent))) < 1e-5, 'Invalid contact basis')
        report['frames'].append({**row, 'outgoing_S07_override': n == 147,
            'native_object_count': d['native_object_count'],
            'case_height_m': h['physical_case_height_m'], 'case_width_m': h['physical_case_width_m'],
            'main_camera_preserved': True, 'single_metric_and_UI_root': True,
            'same_frame_independent_capture_contract': True, 'contacts': contacts,
            'anatomical_contact_pass': False, 'required_continuous_scope': [125, 151]})
    output.mkdir(parents=True, exist_ok=True)
    for member in integrity['members']:
        path = root / member['file']; raw = path.read_bytes()
        require(path.suffix == '.json' and sha(raw) == member['sha256']
            and len(raw) == member['bytes'], 'Preservation member mismatch')
        packed = gzip.compress(raw, compresslevel=9, mtime=0)
        target = output / (member['file'] + '.gz'); target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(packed)
        report['preserved_files'].append({'path': str(target.relative_to(output)),
            'raw_sha256': sha(raw), 'raw_bytes': len(raw), 'gzip_sha256': sha(packed), 'gzip_bytes': len(packed)})
    (output / 'ACTUAL_CONSTRUCTION_REVIEW.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(); p.add_argument('artifact', type=Path); p.add_argument('output', type=Path)
    a = p.parse_args(); result = preserve(a.artifact, a.output)
    print(json.dumps({'run_id': result['run_id'], 'frames': [r['frame'] for r in result['frames']],
        'preserved_files': len(result['preserved_files']), 'visual_pass': False, 'motion_pass': False}))
