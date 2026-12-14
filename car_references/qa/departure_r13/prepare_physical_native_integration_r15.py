"""Create a narrow integration patch and private snapshots; never apply it.

This generator deliberately reads the current shared files because the parent
may be editing unrelated shots. Its receipt identifies the exact before/after
snapshots; the output patch touches only the new F515 diagnostic gates/hooks.
"""
from pathlib import Path
import argparse
import ast
import difflib
import hashlib
import json

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError('Integration context is not unique; inspect current parent edits: '+old[:80])
    return text.replace(old, new, 1)


def transform(name, text):
    if name.endswith('environment.py'):
        text = replace_once(text, "    's23_joint_native_candidate_json',\n",
                            "    's23_joint_native_candidate_json',\n    's23_physical_clock_native_json',\n")
        text = replace_once(text, '                s23_static_diagnostic=False, s23_joint_diagnostic=False):',
                            '                s23_static_diagnostic=False, s23_joint_diagnostic=False,\n'
                            '                s23_physical_clock_diagnostic=False):')
        text = replace_once(text, '    exclude_s23_motion_history = s23_static_diagnostic or s23_joint_diagnostic\n',
            "    if type(s23_physical_clock_diagnostic) is not bool:\n"
            "        raise ValueError('s23_physical_clock_diagnostic must be boolean')\n"
            "    if s23_physical_clock_diagnostic and (shot != 23 or shot_override is not None\n"
            "            or s23_static_diagnostic or s23_joint_diagnostic or frame != 515):\n"
            "        raise ValueError('Physical-clock native bridge is a distinct F515 diagnostic only')\n"
            "    exclude_s23_motion_history = (s23_static_diagnostic or s23_joint_diagnostic\n"
            "                                  or s23_physical_clock_diagnostic)\n")
        text = replace_once(text, "    if shot_override is not None:\n        receipt['transition_component']={",
            "    if s23_physical_clock_diagnostic:\n"
            "        from .departure_physical_native_r15 import BUILD_KEY, prebuild_contract\n"
            "        receipt[BUILD_KEY] = prebuild_contract(frame)\n"
            "    if shot_override is not None:\n        receipt['transition_component']={")
    elif name.endswith('render_job.py'):
        needle = "    result = module.build_scene(frame, request['width'], request['height'], request['samples'], **arguments)\n"
        text = replace_once(text, needle,
            "    if frame in request.get('s23_physical_clock_diagnostic_frames', []):\n"
            "        if (request['stage'] != 'env_canary'\n"
            "                or config['builder_module'] != 'car_references.video01.environment'\n"
            "                or type(frame) is not int or frame != 515 or shot_override is not None\n"
            "                or request.get('save_blend') is not True\n"
            "                or request.get('s23_pose_diagnostic_frames')\n"
            "                or request.get('s23_joint_diagnostic_frames')\n"
            "                or request.get('audit_mode') or request.get('native_shot_overrides')\n"
            "                or frame in request.get('component_probe_frames', [])):\n"
            "            raise RuntimeError('Physical-clock prebuild requires an explicit saved F515 native diagnostic')\n"
            "        arguments['s23_physical_clock_diagnostic'] = True\n"+needle)
        needle = "    metadata = record_json({k: v for k, v in result.items() if k != 'scene'})\n"
        text = replace_once(text, needle,
            "    if frame in request.get('s23_physical_clock_diagnostic_frames', []):\n"
            "        if request['stage'] != 'env_canary' or transition or shot_override is not None:\n"
            "            raise RuntimeError('Physical-clock diagnostic cannot replace production or transition frames')\n"
            "        from car_references.video01.departure_physical_native_r15 import apply_s23_physical_clock_candidate\n"
            "        apply_s23_physical_clock_candidate(scene, result, frame)\n"+needle)
        needle = '        if dirty_winding_before is not None:\n'
        text = replace_once(text, needle,
            "        if frame in request.get('s23_physical_clock_diagnostic_frames', []):\n"
            "            from car_references.video01.departure_physical_native_r15 import verify_s23_physical_clock_candidate\n"
            "            metadata['s23_physical_clock_native_persistence'] = verify_s23_physical_clock_candidate(scene, frame)\n"+needle)
    elif name.endswith('/plan.py'):
        needle = '    integer(request.get("width"), "width", 16, 7680)\n'
        text = replace_once(text, needle,
            '    if "s23_physical_clock_diagnostic_frames" in request:\n'
            '        physical = request["s23_physical_clock_diagnostic_frames"]\n'
            '        if (not isinstance(physical, list) or physical != [515]\n'
            '                or any(type(v) is not int for v in physical)\n'
            '                or not set(physical).issubset(frames)\n'
            '                or request["stage"] != "env_canary"\n'
            '                or request.get("save_blend") is not True\n'
            '                or request.get("s23_pose_diagnostic_frames")\n'
            '                or request.get("s23_joint_diagnostic_frames")\n'
            '                or request.get("audit_mode") or request.get("native_shot_overrides")\n'
            '                or set(physical).intersection(request.get("component_probe_frames", []))):\n'
            '            raise ValueError("Physical-clock diagnostics require saved F515 only, without production, old pose, audit, transition or same-frame component-probe substitution")\n'+needle)
    elif name.endswith('assemble_motion.py'):
        needle = "    if not needed.issubset(plan['request']['frames']):\n"
        text = replace_once(text, needle,
            "    if needed.intersection(plan['request'].get('s23_physical_clock_diagnostic_frames', [])):\n"
            "        raise ValueError('Physical-clock static diagnostics cannot be certified as accepted motion')\n"+needle)
    elif name.endswith('assemble_video.py'):
        needle = '    if request["frames"] != list(range(FRAME_COUNT)):\n'
        text = replace_once(text, needle,
            '    if request.get("s23_physical_clock_diagnostic_frames"):\n'
            '        raise ValueError("Physical-clock diagnostics cannot enter whole-video assembly")\n'+needle)
    else:
        raise ValueError('Unowned integration file')
    ast.parse(text, filename=name)
    return text


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--snapshot-directory', required=True)
    args = parser.parse_args()
    folder = Path(args.snapshot_directory).resolve()
    names = ['car_references/video01/environment.py', 'car_references/infra/render_job.py',
             'car_references/infra/plan.py', 'car_references/infra/assemble_motion.py',
             'car_references/infra/assemble_video.py']
    patch, rows = [], []
    for name in names:
        before = (ROOT/name).read_text()
        after = transform(name, before)
        for label, text in (('before', before), ('after', after)):
            destination = folder/label/name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(text)
        digest = lambda text: hashlib.sha256(text.encode()).hexdigest()
        rows.append({'path': name, 'before_sha256': digest(before), 'after_sha256': digest(after),
                     'shared_file_was_written': False})
        patch.extend(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
                                         fromfile='a/'+name, tofile='b/'+name, n=3))
    path = HERE/'PHYSICAL_NATIVE_R15_INTEGRATION.patch'
    path.write_text(''.join(patch))
    proof = {'schema': 'R15_PHYSICAL_NATIVE_INTEGRATION_PATCH_01', 'files': rows,
             'patch_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
             'patch_was_applied_to_shared_files': False, 'native_render_executed': False,
             'environment_scope': 'Signature, S23 gate/prebuild declaration and one frame-reset property only; no crash-atmosphere edits',
             'activation_requires_parent_review_and_actual_S515_R02': True}
    (HERE/'PHYSICAL_NATIVE_R15_INTEGRATION_PATCH_PROOF.json').write_text(json.dumps(proof, indent=2)+'\n')
    print(json.dumps({'patch': str(path), 'files': len(rows), 'patch_sha256': proof['patch_sha256']}))


if __name__ == '__main__':
    main()
