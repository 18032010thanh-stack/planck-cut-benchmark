"""Render one independent native V02 canary, or report preparation blockers.

Outside Blender:
  python car_references/video02/render_canary.py --project-root . --frame 0 --preflight-only
Inside Blender:
  blender -b --factory-startup -t 4 --python car_references/video02/render_canary.py -- \
    --project-root . --frame 0 --out work/v02/000000

An actual render requires an explicit placed scene.  Source registration and
visual review remain pending until the resulting native image is inspected.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
import time
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parent))
from environment import FRAME_COUNT, FPS, SOURCE_SHA256, inspect_inputs, sha256_file, build_scene


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-root', type=Path, required=True)
    parser.add_argument('--request', default='car_references/video02/canary_request.json')
    parser.add_argument('--frame', type=int, required=True)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--preflight-only', action='store_true')
    parser.add_argument('--executor-label', choices=['cloud_blender_cpu', 'github_actions_cpu', 'kaggle_cuda'])
    args = parser.parse_args(argv)
    started = time.monotonic()
    context = inspect_inputs(args.project_root, args.request, args.frame)
    for name in ['environment.py', 'render_canary.py', 'canary_geometry.py', 'asset_adaptations_r04.py',
                 'native_actors_r01.py', 'native_curve_geometry_r01.py', 'native_typography_r01.py']:
        path = Path(__file__).resolve().parent / name
        context['input_sha256']['car_references/video02/' + name] = sha256_file(path)
    if context['layout'].get('native_opening_caller'):
        for name in ['artwork_r01.py', 'v02_passenger_opening_r01.py',
                     'v02_passenger_opening_r02.py','V02_PASSENGER_OPENING_TRACKS_R02.json']:
            relative = 'car_references/video02/art/' + name
            context['input_sha256'][relative] = sha256_file(args.project_root / relative)
    if context['layout'].get('native_driver_phone_cup'):
        context['input_sha256']['car_references/video02/seat_body_support_r03.py']=sha256_file(args.project_root/'car_references/video02/seat_body_support_r03.py')
        for relative in ['car_references/video02/native_driver_r01.py','car_references/video02/driver_props_details_r02.py','car_references/video02/F126_PROP_POSES_R01.json','car_references/video02/art/artwork_r01.py','car_references/video02/art/v02_driver_phone_cup_r01.py','car_references/video02/art/v02_driver_gradient_r01.py']:
            context['input_sha256'][relative]=sha256_file(args.project_root/relative)
    if context['layout'].get('native_driver_s05'):
        for name in ['seat_body_support_r03.py', 'native_driver_s05_r02.py', 'native_driver_r01.py', 'driver_props_details_r02.py', 'S05_PROP_POSES_R02.json', 'F126_PROP_POSES_R01.json', 'art/artwork_r01.py', 'art/v02_driver_phone_cup_r01.py', 'art/v02_driver_gradient_r01.py', 'art/v02_driver_phone_cup_r02.py', 'art/v02_driver_gradient_r02.py', 'art/V02_DRIVER_S05_TRACKS_R02.json']:
            relative='car_references/video02/'+name
            context['input_sha256'][relative]=sha256_file(args.project_root/relative)
    if context['layout'].get('native_passenger_s07'):
        for name in ['native_passenger_s07_r01.py','art/artwork_r01.py','art/v02_passenger_strap_r01.py','art/V02_PASSENGER_STRAP_TRACKS_R01.json']:
            relative='car_references/video02/'+name
            context['input_sha256'][relative]=sha256_file(args.project_root/relative)
    if context['layout'].get('native_passenger_entry'):
        for name in ['native_passenger_entry_r02.py','art/artwork_r01.py',
                     'art/v02_passenger_approach_entry_r01.py','art/V02_PASSENGER_APPROACH_ENTRY_TRACKS_R01.json']:
            relative='car_references/video02/'+name
            context['input_sha256'][relative]=sha256_file(args.project_root/relative)
    if context['layout'].get('native_entry_cabin_action'):
        relative=('car_references/video02/native_entry_cabin_r04.py' if context['layout'].get('native_entry_cabin_revision')=='R04' else 'car_references/video02/native_entry_cabin_r03.py')
        context['input_sha256'][relative]=sha256_file(args.project_root/relative)
    if context['layout'].get('native_pedal_action'):
        module='native_pedal_action_r02.py' if context['layout'].get('native_pedal_revision')=='R02' else 'native_pedal_action_r01.py'
        for name in [module,'art/artwork_r01.py',
                     'art/v02_driver_pedal_r01.py','art/V02_DRIVER_PEDAL_TRACKS_R01.json']:
            relative='car_references/video02/'+name
            context['input_sha256'][relative]=sha256_file(args.project_root/relative)
    if context['layout'].get('native_vehicle_action'):
        relative='car_references/video02/native_vehicle_action_r01.py'
        context['input_sha256'][relative]=sha256_file(args.project_root/relative)
    if context['layout'].get('native_mesh_construction') or context['layout'].get('native_route_world'):
        relative='car_references/video02/native_mesh_construction_r01.py'
        context['input_sha256'][relative]=sha256_file(args.project_root/relative)
    if context['layout'].get('native_route_world'):
        relative='car_references/video02/native_route_world_r01.py'
        context['input_sha256'][relative]=sha256_file(args.project_root/relative)
    if context['layout'].get('native_vehicle_scene'):
        for name in ['native_vehicle_scene_r01.py','native_vehicle_action_r01.py','native_camera_typography_lock_r01.py']:
            relative='car_references/video02/'+name
            context['input_sha256'][relative]=sha256_file(args.project_root/relative)
    if context['layout'].get('native_exterior_actors'):
        for name in ['native_exterior_actors_r01.py','art/artwork_r01.py',
                     'art/v02_passenger_approach_entry_r01.py','art/V02_PASSENGER_APPROACH_ENTRY_TRACKS_R01.json',
                     'art/v02_driver_phone_cup_r01.py']:
            relative='car_references/video02/'+name
            context['input_sha256'][relative]=sha256_file(args.project_root/relative)
    if context['layout'].get('native_opening_effects'):
        relative='car_references/video02/native_opening_effects_r01.py'
        context['input_sha256'][relative]=sha256_file(args.project_root/relative)
    if context['layout'].get('native_railway'):
        for name in ['native_railway_r01.py', 'native_asset_parts_r01.py',
                     'native_curve_geometry_r01.py', 'art/artwork_r01.py', 'native_cabin_text_r01.py',
                     'fonts/CabinJPSubsetBold.otf', 'fonts/CabinJPSubsetBold_LICENSE.txt',
                     'fonts/CabinJPSubsetBold_PROVENANCE.json']:
            relative='car_references/video02/'+name
            context['input_sha256'][relative]=sha256_file(args.project_root/relative)
    if context['layout'].get('native_phone_pov'):
        for name in ['native_phone_pov_r01.py','native_phone_game_r01.py','native_cabin_text_r01.py','art/artwork_r01.py','art/v02_driver_phone_cup_r01.py','art/v02_phone_pov_r01.py','phone_pov_exposures_r01.json','fonts/CabinJPSubsetBold.otf','fonts/CabinJPSubsetBold_LICENSE.txt','fonts/CabinJPSubsetBold_PROVENANCE.json']:
            relative='car_references/video02/'+name
            context['input_sha256'][relative]=sha256_file(args.project_root/relative)
    if context['layout'].get('native_cabin_acting'):
        for name in ['native_cabin_acting_r01.py','native_cabin_gradient_r01.py','native_cabin_text_r01.py','native_cabin_roadside_r01.py',
                     'F126_PROP_POSES_R01.json','art/artwork_r01.py','art/v02_driver_phone_cup_r01.py',
                     'art/v02_passenger_strap_r01.py','art/v02_cabin_acting_r01.py',
                     'art/V02_CABIN_ACTING_EXPOSURES_R01.json',
                     'fonts/CabinJPSubsetBold.otf','fonts/CabinJPSubsetBold_LICENSE.txt',
                     'fonts/CabinJPSubsetBold_PROVENANCE.json']:
            relative='car_references/video02/'+name
            context['input_sha256'][relative]=sha256_file(args.project_root/relative)
    if context['layout'].get('native_typography',{}).get('outline_registration')=='R02':
        relative='car_references/video02/native_typography_registration_r02.py'
        context['input_sha256'][relative]=sha256_file(args.project_root/relative)
    if context['layout'].get('native_typography'):
        for name in ['LuckiestGuy-Regular.ttf','LuckiestGuy-LICENSE.txt','Montserrat_700Bold.ttf','Montserrat-OFL.txt']:
            relative='car_references/video02/fonts/'+name
            context['input_sha256'][relative]=sha256_file(args.project_root/relative)
    summary = {key: context[key] for key in ['schema', 'ready_to_render', 'frame', 'blockers', 'input_sha256', 'visual_review_complete', 'final_video_pass']}
    if args.preflight_only:
        print(json.dumps(summary, indent=2, sort_keys=True))
        return 0 if context['ready_to_render'] else 2
    if not context['ready_to_render']:
        raise ValueError('V02 canary is not yet configured: ' + '; '.join(context['blockers']))
    if args.out is None:
        raise ValueError('--out is required for an actual native canary render')
    if args.executor_label is None:
        raise ValueError('--executor-label must identify the actual native execution environment')
    if args.executor_label == 'github_actions_cpu' and os.environ.get('GITHUB_ACTIONS') != 'true':
        raise ValueError('GitHub Actions execution cannot be claimed outside its actual runner')
    import bpy
    gpu_devices=[]
    if args.executor_label=='kaggle_cuda':
        if not Path('/kaggle/working').is_dir() or not Path('/kaggle/input').is_dir():
            raise ValueError('Kaggle executor requires its actual mounted working/input directories')
        preferences=bpy.context.preferences.addons['cycles'].preferences
        preferences.compute_device_type='CUDA'
        preferences.get_devices()
        for device in preferences.devices:
            device.use=device.type=='CUDA'
            if device.use:gpu_devices.append({'name':device.name,'type':device.type,'id':device.id})
        if not gpu_devices:raise ValueError('Actual Blender CUDA device discovery returned no GPU')
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    blend_path = output / f'frame_{args.frame:06d}.blend'
    png_path = output / f'frame_{args.frame:06d}.png'
    receipt_path = output / 'frame_record.json'
    if any(path.exists() for path in [blend_path, png_path, receipt_path]):
        raise FileExistsError('Use a fresh canary output directory; previous evidence is preserved')
    receipt = {
        'schema': 'CAR_VIDEO_02_NATIVE_CANARY_RECEIPT_R01',
        'status': 'STARTED', 'video': 'V02', 'source_sha256': SOURCE_SHA256,
        'source_frame_count': FRAME_COUNT, 'frame': args.frame, 'fps': FPS,
        'purpose': 'V02_ENVIRONMENT_CANARY', 'input_sha256': context['input_sha256'],
        'shot_id': context['shot'].get('id'), 'blender_version': bpy.app.version_string,
        'blender_build_hash': bpy.app.build_hash.decode('ascii'),
        'execution_environment': args.executor_label.upper(),
        'github_actions_run_id': os.environ.get('GITHUB_RUN_ID') if args.executor_label == 'github_actions_cpu' else None,
        'source_registration_reviewed': context['layout'].get('source_registration_reviewed') is True,
        'missing_layers': context['request'].get('missing_layers_for_environment_canary', []),
        'visual_review_complete': False, 'motion_contact_review_complete': False,
        'complete_sequence_review_complete': False, 'environment_gate_pass': False,
        'production_actors': False, 'final_video_pass': False,
    }
    # Preserve the exact current code/configuration bytes before construction.
    # Asset payloads remain separately pinned; copies are not substituted for
    # source records. Later camera revisions cannot erase this candidate's input.
    for relative, digest in context['input_sha256'].items():
        if '/assets/' in relative:
            continue
        original = args.project_root.resolve() / relative
        if sha256_file(original) != digest:
            raise ValueError('Input changed between preflight and native scene construction: ' + relative)
        snapshot = output / 'source_snapshot' / relative
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        snapshot.write_bytes(original.read_bytes())
    write_json(receipt_path, receipt)
    try:
        scene, imported = build_scene(context)
        receipt['imported_assets'] = imported
        if gpu_devices:
            scene.cycles.device='GPU'
            receipt['actual_blender_cuda_devices']=gpu_devices
        if scene.get('v02_native_world_receipt_json'):
            receipt['native_world']=json.loads(scene['v02_native_world_receipt_json'])
        if scene.get('v02_native_action_receipt_json'):
            receipt['native_action']=json.loads(scene['v02_native_action_receipt_json'])
            receipt['purpose']='V02_NATIVE_VEHICLE_ACTION_CANARY'
        if scene.get('v02_native_actor_receipt_json'):
            receipt['purpose'] = ('V02_INTEGRATED_PHONE_POV_CANARY' if context['layout'].get('native_phone_pov') else 'V02_NATIVE_EXTERIOR_ACTORS_CANARY' if context['layout'].get('native_exterior_actors') else 'V02_INTEGRATED_CABIN_ACTING_CANARY' if context['layout'].get('native_cabin_acting') else 'V02_INTEGRATED_PEDAL_ACTION_CANARY' if context['layout'].get('native_pedal_action') else 'V02_INTEGRATED_PASSENGER_ENTRY_CANARY' if context['layout'].get('native_passenger_entry') else 'V02_INTEGRATED_PASSENGER_WEBBING_CANARY' if context['layout'].get('native_passenger_s07') else 'V02_INTEGRATED_DRIVER_PROP_CANARY' if (context['layout'].get('native_driver_phone_cup') or context['layout'].get('native_driver_s05')) else 'V02_INTEGRATED_OPENING_CALLER_CANARY')
            receipt['native_actor'] = json.loads(scene['v02_native_actor_receipt_json'])
            receipt['actor_content_included'] = True
            receipt['missing_layers'] = [x for x in receipt['missing_layers'] if x not in ('actors','production actors')]
        receipt['native_geometry_adaptations'] = json.loads(scene.get('v02_native_geometry_receipts_json', '[]'))
        if scene.get('v02_native_typography_receipt_json'):
            receipt['native_typography']=json.loads(scene['v02_native_typography_receipt_json'])
            receipt['missing_layers']=[x for x in receipt['missing_layers'] if x not in ('title','dialogue','title and dialogue','title and dialogue overlays')]
        if scene.get('v02_native_railway_receipt_json'):
            receipt['native_railway']=json.loads(scene['v02_native_railway_receipt_json'])
            receipt['purpose']='V02_NATIVE_RAILWAY_ACTION_CANARY'
        if scene.get('v02_native_railway_caption_json'):
            receipt['native_railway_caption']=json.loads(scene['v02_native_railway_caption_json'])
        if scene.get('v02_phone_whip_transition_json'):
            receipt['native_phone_transition']=json.loads(scene['v02_phone_whip_transition_json'])
        scene.render.filepath = str(png_path)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
        blend_sha = sha256_file(blend_path)
        bpy.ops.wm.open_mainfile(filepath=str(blend_path))
        reopened = bpy.context.scene
        if reopened.get('v02_source_sha256') != SOURCE_SHA256 or reopened.frame_current != args.frame:
            raise ValueError('Actual reopened canary scene lost its V02 frame/source binding')
        expected_dimensions = [context['request']['width'], context['request']['height']]
        expected_profile = (*expected_dimensions, 100, context['request']['samples'],
                            context['request']['threads'], 'CYCLES')
        if expected_profile not in ((720, 1280, 100, 32, 4, 'CYCLES'),
                                    (1080, 1920, 100, 32, 4, 'CYCLES')):
            raise ValueError('Requested native profile is outside the two explicit controlled profiles')
        if (reopened.render.resolution_x, reopened.render.resolution_y, reopened.render.resolution_percentage,
            reopened.cycles.samples, reopened.render.threads, reopened.render.engine) != expected_profile:
            raise ValueError('Actual reopened canary scene changed its controlled rendering profile')
        if json.loads(reopened['v02_input_hashes_json']) != context['input_sha256']:
            raise ValueError('Actual reopened scene lost its input hash binding')
        receipt['build_save_reopen_seconds'] = round(time.monotonic() - started, 6)
        receipt['actual_individual_scene_save_reopen'] = True
        receipt['blend'] = {'file': blend_path.name, 'sha256': blend_sha, 'bytes': blend_path.stat().st_size}
        receipt['render_profile'] = {'width': reopened.render.resolution_x, 'height': reopened.render.resolution_y,
                                     'samples': reopened.cycles.samples, 'threads': reopened.render.threads,
                                     'engine': reopened.render.engine, 'device': reopened.cycles.device,
                                     'denoiser': reopened.cycles.denoiser, 'seed': reopened.cycles.seed, 'adaptive_threshold': reopened.cycles.adaptive_threshold}
        if gpu_devices and reopened.cycles.device!='GPU':raise ValueError('Saved scene lost its actual CUDA render device')
        render_start = time.monotonic()
        bpy.ops.render.render(write_still=True)
        receipt['render_seconds'] = round(time.monotonic() - render_start, 6)
        actual_image = bpy.data.images.load(str(png_path), check_existing=False)
        dimensions = list(actual_image.size)
        bpy.data.images.remove(actual_image)
        if dimensions != expected_dimensions:
            raise ValueError('Actual decoded native PNG has unexpected dimensions')
        receipt['png'] = {'file': png_path.name, 'sha256': sha256_file(png_path), 'bytes': png_path.stat().st_size,
                          'width': dimensions[0], 'height': dimensions[1], 'source': 'ACTUAL_BLENDER_NATIVE_RENDER'}
        receipt['status'] = 'NATIVE_CANARY_RENDERED_UNREVIEWED'
        receipt['technical_render_complete'] = True
    except Exception as exc:
        receipt['status'] = 'FAILED_CANARY_EVIDENCE_PRESERVED'
        receipt['technical_render_complete'] = False
        receipt['error'] = {'type': type(exc).__name__, 'message': str(exc)}
        receipt['traceback'] = traceback.format_exc()
        raise
    finally:
        receipt['total_seconds'] = round(time.monotonic() - started, 6)
        write_json(receipt_path, receipt)
    print(json.dumps({'status': receipt['status'], 'frame': args.frame, 'receipt': str(receipt_path),
                      'png': str(png_path), 'total_seconds': receipt['total_seconds']}, indent=2))
    return 0


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    raise SystemExit(main(args))
