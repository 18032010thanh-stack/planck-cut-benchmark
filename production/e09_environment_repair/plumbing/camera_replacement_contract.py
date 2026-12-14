"""Validate the exact E08-to-E09 camera-only replacement proof; no rendering."""
import ast
import difflib
import hashlib
import json
from pathlib import Path
import re

BASELINE_SOURCE = 'ded5aa7f4ed2be0068571355abf961dcfb0b6ff0'
BASELINE_CONTRACT_SHA = 'a82701a8b2f9236a152c992b605e96df141a77861c0c14a8dd393ffcb2369d9f'
METHOD = 'pinned baseline audit + one revised454 replay; baseline replay only for changed-native frames'
MODE = 'DECLARED_CAMERA_ONLY_E09_REPAIR'
FIXED = {'uphill/'+x for x in ('native.py','city.py','cabin.py','vehicles.py','prepare_assets.py',
         'decode_meshopt.mjs','asset_manifest.json','finish.py','audio_cues.json','requirements.txt',
         'REFERENCE_CONTRACT.json')}
MEASURED = FIXED | {'uphill/scene.py','uphill/native_equivalence.py'}


def require(ok, message):
    if not ok: raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return digest(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode())


def valid_hash(value):
    return isinstance(value,str) and re.fullmatch('[0-9a-f]{64}',value) is not None


def outside_function_hash(code, name):
    module=ast.parse(code)
    require(any(isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name==name
                for n in module.body),'Missing required source callable')
    module.body=[n for n in module.body if not isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) or n.name!=name]
    # Ignore the empty Python3.12+ type_params field when comparing Python3.11 source.
    return digest(ast.dump(module,include_attributes=False).replace(', type_params=[]','').encode())


def read_files(base, names):
    return {name:(Path(base)/name).read_bytes() for name in names}


def validate_proof(proof, baseline_contract_bytes, baseline_audit_bytes, parent_request_bytes,
                   replacement_request_bytes, revised_files, baseline_scene, baseline_encoder,
                   camera_patch_bytes, measurements_bytes, generator_bytes):
    require(digest(baseline_contract_bytes)==BASELINE_CONTRACT_SHA,'Baseline contract is not the pinned original')
    old=json.loads(baseline_contract_bytes); audit=json.loads(baseline_audit_bytes)
    parent=json.loads(parent_request_bytes); request=json.loads(replacement_request_bytes)
    require(proof.get('schema')=='uphill.camera-replacement-proof/v1' and proof.get('status')=='PASS'
            and proof.get('visual_status')=='PENDING_ACTUAL_FILM_REVIEW',
            'Require a completed technical proof that explicitly remains visually pending')
    require(proof.get('baseline_source_commit')==old['render_source_commit']==BASELINE_SOURCE
            and isinstance(proof.get('revised_source_commit'),str)
            and re.fullmatch('[0-9a-f]{40}',proof['revised_source_commit']) is not None
            and proof['revised_source_commit']!=BASELINE_SOURCE,'Invalid old/new source binding')
    require(proof['parent_request']=={'id':parent['id'],'path':'uphill/request.json','sha256':digest(parent_request_bytes)}
            and digest(parent_request_bytes)==old['request_sha256'] and parent['stage']=='production'
            and parent['id']==old['request_id'],'Parent454 request identity changed')
    replacement=proof['replacement_request']
    require(replacement['path']=='uphill/camera_repair_request.json'
            and replacement['id']==request['id'] and replacement['sha256']==digest(replacement_request_bytes)
            and revised_files[replacement['path']]==replacement_request_bytes
            and request.get('authorized') is True and request.get('stage')=='scoped-repair',
            'Replacement request is not the exact authorized scoped request')
    scope=proof['replacement_frames']
    require(scope and all(type(f) is int and 1<=f<=454 for f in scope) and scope==sorted(set(scope)),
            'Replacement scope must be an explicit sorted unique frame list')
    require(scope==list(range(336,371)) and request.get('parallel')==2
            and request.get('samples')==32 and request.get('retain_native') is True
            and len(request['jobs'])==2, 'E09 requires exactly35 outputs and2 workers')
    require(sorted(f for j in parent['jobs'] for f in j['frames'])==list(range(1,455)), 'Parent coverage differs')
    require(sorted(f for j in request['jobs'] for f in j['frames'])==scope
            and sum(j.get('archive_scene') is True for j in request['jobs'])==1,
            'Replacement workers must cover each declared frame once with one revised archive owner')
    require(proof['baseline_source_hashes']==old['source_hashes'],'Baseline worker source map differs')
    new=proof['revised_source_hashes']
    actual={n:digest(data) for n,data in revised_files.items() if n.startswith('uphill/')
            and Path(n).suffix in {'.py','.json','.mjs','.txt'}}
    require(new==actual,'Revised worker source map differs from the final bound source bytes')
    require(MEASURED<=set(proof['measurement_source_hashes'])
            and all(new.get(n)==h for n,h in proof['measurement_source_hashes'].items()),
            'Measured world/finishing bytes changed during final dispatch binding')
    basis=proof['static_basis']
    motion=proof['motion_correction'];motion_frames=motion['changed_frames']
    roles=motion['roles']
    require(motion['allowed_frames']==[] and motion_frames==[]
            and set(roles)=={'hero_root','hero_wheels','hero_controls'}
            and isinstance(roles['hero_root'],str) and len(roles['hero_wheels'])==4 and len(roles['hero_controls'])==5,
            'E09 forbids motion exceptions; semantic owners must remain explicit')
    require(basis.get('non_camera_changes') is bool(motion_frames)
            and all(old['source_hashes'].get(n)==new.get(n) for n in FIXED)
            and all(old['source_hashes'].get(n)==new.get(n) for n in basis['unchanged_source_paths'])
            and digest(camera_patch_bytes)==basis['camera_patch_sha256'], 'Static/finishing source basis differs')
    patch=''.join(difflib.unified_diff(baseline_scene.decode().splitlines(True),
        revised_files['uphill/scene.py'].decode().splitlines(True),
        fromfile='a/uphill/scene.py',tofile='b/uphill/scene.py')).encode()
    require(patch==camera_patch_bytes,'Recorded camera patch is not the exact original/revised scene diff')
    # No new executable module or changed world/finishing module can hide behind the proof.
    for n in set(old['source_hashes'])|set(new):
        if Path(n).suffix in {'.py','.mjs'} and n!='uphill/scene.py':
            require(old['source_hashes'].get(n)==new.get(n),'Undeclared executable source change: '+n)
    font_hashes={n:h for n,h in old['bundle_files'].items() if n.startswith('fonts/')}
    measured_fonts=proof['measurement_font_hashes']
    require({'fonts/Lilita.ttf','fonts/Montserrat.ttf'}<=set(measured_fonts)
            and all(font_hashes.get(n)==h for n,h in measured_fonts.items())
            and all(digest(revised_files[n])==h for n,h in font_hashes.items()), 'Finishing font bytes changed')
    require(digest(baseline_scene)==old['source_hashes']['uphill/scene.py']
            and digest(baseline_encoder)==old['source_hashes']['uphill/native_equivalence.py'],
            'Original comparison source bytes changed')
    require(outside_function_hash(baseline_scene,'evaluate')==outside_function_hash(revised_files['uphill/scene.py'],'evaluate'),
            'Scene AST outside evaluate differs; this is not the declared handoff')
    require(outside_function_hash(baseline_encoder,'load_equivalence')==outside_function_hash(revised_files['uphill/native_equivalence.py'],'load_equivalence'),
            'Native equivalence AST outside its request-loading guard changed')
    require(digest(baseline_audit_bytes)==proof['baseline_audit_sha256']==old['source_hashes']['uphill/native_equivalence_manifest.json']
            and audit['source_commit']==proof['baseline_audit_source_commit']
            and all(old['source_hashes'].get(n)==h for n,h in audit['source_hashes'].items()),
            'Pinned old audit does not describe the baseline render source')
    new_audit=json.loads(revised_files[request['native_equivalence_manifest']])
    require(request['native_equivalence_manifest']=='uphill/camera_repair_equivalence_manifest.json'
            and digest(revised_files[request['native_equivalence_manifest']])==proof['revised_audit_sha256']
            and all(new.get(n)==h for n,h in new_audit['source_hashes'].items()), 'Revised alias audit source differs')
    mapping=new_audit['frame_to_representative']
    expected_groups={336:list(range(336,361)),361:list(range(361,371))}
    require({int(mapping[str(f)]) for f in scope}==set(expected_groups), 'E09 must render only reps336 and361')
    require({int(mapping[str(j['frames'][0])]):j['frames'] for j in request['jobs']}==expected_groups,
            'E09 workers must own complete ordered25/10-frame groups')
    require(all((int(f) in scope)==(int(rep) in expected_groups) for f,rep in mapping.items()),
            'E09 scope splits a native equivalence group')
    settings=new_audit['settings']
    require(settings['frames']==454 and settings['fps']==24 and settings['resolution']==[1080,1920]
            and settings['samples']==32 and settings['motion_blur'] is False and settings['animated_seed'] is False,
            'E09 native settings differ')
    measured=json.loads(measurements_bytes)
    require(digest(measurements_bytes)==proof['measurement_sha256']
            and measured.get('schema')=='uphill.camera-scope-measurements/v1'
            and measured.get('status')=='MEASURED_PENDING_DISPATCH_BINDING', 'Original measurement evidence differs')
    for key in ('visual_status','baseline_source_commit','baseline_audit_sha256','baseline_audit_source_commit',
                'revised_audit_sha256','replacement_frames','comparison','measurement_source_hashes',
                'measurement_font_hashes','static_basis','motion_correction','frames'):
        require(proof[key]==measured[key],'Final binding altered measured evidence: '+key)
    require(proof['comparison'].get('method')==METHOD and valid_hash(proof['comparison'].get('generator_sha256'))
            and digest(generator_bytes)==proof['comparison']['generator_sha256']
            and proof['comparison'].get('blender_version'), 'Comparison method/evaluator identity missing')
    rows=proof['frames'];require([x['frame'] for x in rows]==list(range(1,455)), 'Proof must contain ordered454 frames')
    require(set(audit['frame_to_representative'])==set(map(str,range(1,455)))
            and set(new_audit['frame_to_representative'])==set(map(str,range(1,455))), 'Audit coverage differs')
    changed=[];observed_motion=[]
    for row in rows:
        f=row['frame']; b=row['baseline_native_sha256']; n=row['revised_native_sha256']
        require(b==audit['state_sha256_by_representative'][str(audit['frame_to_representative'][str(f)])]
                and n==new_audit['state_sha256_by_representative'][str(new_audit['frame_to_representative'][str(f)])]
                and all(valid_hash(h) for h in (b,n,row['revised_non_camera_sha256'])), 'Frame proof/audit hash differs')
        if b==n:
            require(row['baseline_non_camera_basis']=='DERIVED_FROM_EQUAL_FULL_STATE_SHA'
                    and row.get('baseline_non_camera_sha256') in (None,row['revised_non_camera_sha256'])
                    and not row.get('declared_motion_change'),
                    'Equal-state non-camera derivation is not explicit')
        else:
            require(f in scope and row['baseline_non_camera_basis']=='REPLAYED_BASELINE',
                    'Native change outside scope or missing actual baseline replay')
            if row.get('baseline_non_camera_sha256')!=row['revised_non_camera_sha256']:
                require(f in motion_frames and row.get('declared_motion_change') is True
                        and valid_hash(row.get('baseline_preserved_state_sha256'))
                        and row['baseline_preserved_state_sha256']==row.get('revised_preserved_state_sha256')
                        and len(row['baseline_hero_translation'])==len(row['revised_hero_translation'])==3,
                        'Undeclared motion or preserved owner/control/smoke/settings mismatch')
                observed_motion.append(f)
            else:require(not row.get('declared_motion_change'),'Declared motion flag without measured change')
            changed.append(f)
    require(changed==scope,'Replacement outputs must equal the measured camera-change scope')
    require(observed_motion==motion_frames,'Measured launch motion frames differ from explicit proof')
    return {'scope':scope,'changed_native_frames':changed,'parent_request':parent,'replacement_request':request,
            'baseline_contract':old,'revised_audit':new_audit}


def verify_packaged_replacement(stage, candidate, assembled, timeline):
    """Offline freeze check of preserved proof/receipts; does not claim to rehash absent PNGs."""
    stage=Path(stage)
    def raw(name):return (stage/name).read_bytes()
    def read(name):return json.loads(raw(name))
    pin=candidate.get('camera_replacement_provenance',{})
    require(pin==assembled.get('camera_replacement_provenance')
            and pin.get('file')=='CAMERA_REPLACEMENT_PROVENANCE.json'
            and pin.get('sha256')==digest(raw(pin['file'])),'Camera replacement provenance pairing differs')
    p=read(pin['file']);proof=read('CAMERA_REPLACEMENT_PROOF.json')
    old=read('BASELINE_SOURCE_CONTRACT.json');new=read('REPLACEMENT_SOURCE_CONTRACT.json')
    old_selection=read('BASELINE_SELECTION.json');selection=read('CAMERA_REPLACEMENT_SELECTION.json')
    require(digest(raw('BASELINE_SOURCE_CONTRACT.json'))==BASELINE_CONTRACT_SHA
            and new.get('schema')=='uphill.camera-replacement-source-contract/v1'
            and set(new['bundle_files'])==set(old['bundle_files'])|{
                'uphill/camera_repair_request.json','uphill/camera_repair_equivalence_manifest.json'},
            'Unexpected file in the revised native source/font package')
    files={n:raw(n) for n in new['bundle_files']}
    checked=validate_proof(proof,raw('BASELINE_SOURCE_CONTRACT.json'),raw('BASELINE_NATIVE_AUDIT.json'),
        raw('PARENT_REQUEST.json'),raw('REPLACEMENT_REQUEST.json'),files,raw('BASELINE_SCENE_SOURCE.py'),
        raw('BASELINE_EQUIVALENCE_SOURCE.py'),raw('CAMERA_REPLACEMENT.patch'),
        raw('CAMERA_SCOPE_MEASUREMENTS.json'),raw('MEASUREMENT_GENERATOR.py'))
    require(p.get('schema')=='uphill.camera-replacement-provenance/v1'
            and p.get('mode')==candidate.get('provenance_mode')==assembled.get('provenance_mode')==MODE
            and p['proof_sha256']==digest(raw('CAMERA_REPLACEMENT_PROOF.json'))
            and p['baseline_contract_sha256']==BASELINE_CONTRACT_SHA
            and p['replacement_contract_sha256']==digest(raw('REPLACEMENT_SOURCE_CONTRACT.json'))
            and p['baseline_selection_sha256']==digest(raw('BASELINE_SELECTION.json'))
            and p['replacement_selection_sha256']==digest(raw('CAMERA_REPLACEMENT_SELECTION.json')),
            'Replacement proof/selection/contract hashes differ')
    require(p['baseline_source_commit']==BASELINE_SOURCE and p['revised_source_commit']==proof['revised_source_commit']
            ==candidate['source_commit']==new['render_source_commit']
            and p['replacement_frames']==proof['replacement_frames'],'Replacement source/scope differs')
    for key in ('parent_request','replacement_request'):
        require(p[key]==proof[key]==candidate.get(key)==assembled.get(key),'Request identity differs: '+key)
    require(candidate['request_id']==proof['parent_request']['id']
            and new['request_id']==proof['replacement_request']['id']
            and new['request_sha256']==proof['replacement_request']['sha256']
            and new['source_hashes']==proof['revised_source_hashes']==timeline['source_hashes']
            and all(digest(files[n])==h for n,h in new['bundle_files'].items()),'Revised source bundle differs')
    require(old_selection.get('schema')=='uphill.environment-recovery-selection/v1'
            and old_selection.get('status')=='READY' and old_selection['render_source_commit']==BASELINE_SOURCE
            and old_selection['request_id']==old['request_id'] and old_selection['request_sha256']==old['request_sha256']
            and old_selection['source_contract_sha256']==BASELINE_CONTRACT_SHA,'Baseline selection is not exact/ready')
    require(selection.get('schema')=='uphill.camera-replacement-selection/v1' and selection.get('status')=='READY'
            and selection['proof_sha256']==p['proof_sha256'] and selection['baseline_selection_sha256']==p['baseline_selection_sha256']
            and selection['revised_source_commit']==p['revised_source_commit']
            and selection['replacement_request']==proof['replacement_request'],'Revised selection is not exact/ready')
    configs={
        'baseline':(old,checked['parent_request'],read('BASELINE_NATIVE_AUDIT.json'),old_selection,'worker_receipts',BASELINE_CONTRACT_SHA),
        'replacement':(new,checked['replacement_request'],checked['revised_audit'],selection,'replacement_receipts',p['replacement_contract_sha256'])}
    rows=p['workers'];require(rows==candidate['render_artifacts']==assembled.get('render_artifacts'), 'Producer rows differ')
    require(len({r['artifact_id'] for r in rows})==len(rows),'Duplicate producer artifact')
    by_group={'baseline':{},'replacement':{}};expected_receipts=set();archived=None
    for group,(contract,request,audit,chosen,prefix,contract_sha) in configs.items():
        jobs={j['id']:j for j in request['jobs']};selected={r['job_id']:r for r in chosen['workers']}
        workers=[r for r in rows if r.get('group')==group]
        require(len(chosen['workers'])==len(jobs)==len(workers) and set(selected)==set(jobs)
                and {r['job_id'] for r in workers}==set(jobs),'Incomplete/duplicate producer group')
        for row in workers:
            job=jobs[row['job_id']];key=group+':'+job['id'];source=contract['render_source_commit']
            require(re.fullmatch('[a-z0-9][a-z0-9_-]{0,70}',job['id']) is not None
                    and all(type(row.get(k)) is int and row[k]>0 for k in ('artifact_id','run_id','run_attempt','workflow_job_id'))
                    and all(row.get(k)==v for k,v in selected[job['id']].items())
                    and row['producer_key']==key and row['render_source_commit']==source
                    and valid_hash(row['zip_sha256'])
                    and row['artifact_name']==f"uphill-{row['run_id']}-{job['id']}-{row['run_attempt']}", 'Producer identity differs')
            name=prefix+'/'+job['id']+'.json';expected_receipts.add(name)
            require(row['receipt_file']==name and row['receipt_sha256']==digest(raw(name)),'Preserved receipt bytes changed')
            report=read(name)
            require(report.get('schema')=='uphill.native-render/v1' and report.get('technical_status')=='COMPLETE'
                    and report.get('actor_free') is True and report['job']==job and report['request_id']==contract['request_id']
                    and report['source_hashes']==contract['source_hashes']
                    and int(report['run_id'])==row['run_id'] and int(report['run_attempt'])==row['run_attempt']
                    and report['source_commit']==row['receipt_source_commit']
                    and report['request_path']==('uphill/request.json' if group=='baseline' else proof['replacement_request']['path'])
                    and sorted(f['frame'] for f in report['frames'])==sorted(job['frames']),'Producer receipt identity/coverage differs')
            require(report.get('native_equivalence')==dict(manifest_file=request['native_equivalence_manifest'],
                    manifest_sha256=contract['source_hashes'][request['native_equivalence_manifest']]),'Producer alias audit differs')
            if row['workflow_commit']!=source:
                attname=prefix+'/'+job['id']+'.attestation.json';expected_receipts.add(attname)
                require(row.get('attestation_file')==attname and row.get('attestation_sha256')==digest(raw(attname)),
                        'Different workflow source needs its preserved checkout-source attestation')
                att=read(attname)
                require(att.get('schema')=='uphill.render-source-attestation/v1'
                        and att['render_source_commit']==source and att['workflow_commit']==row['workflow_commit']==report['source_commit']
                        and att['source_contract_sha256']==contract_sha and att['request_sha256']==contract['request_sha256']
                        and att['source_hashes']==contract['source_hashes'] and att['receipt_sha256']==row['receipt_sha256']
                        and att['run_id']==row['run_id'] and att['run_attempt']==row['run_attempt'] and att['job_id']==job['id'],
                        'Workflow/checkout distinction lacks matching immutable evidence')
                if group=='replacement' and job.get('archive_scene'):
                    require(att['interaction_timeline_sha256']==digest(raw('INTERACTION_TIMELINE.json')),'Revised archive attestation differs')
            else:require(report['source_commit']==source and not row.get('attestation_file'),'Ordinary producer source differs')
            aliases={}
            for item in report['frames']:
                f=item['frame'];rep=item['native_representative_frame']
                require(f not in by_group[group] and item['file']==f'F{f:04d}.png'
                        and audit['frame_to_representative'][str(f)]==rep and rep in job['frames']
                        and item['native_reused'] is (f!=rep)
                        and all(valid_hash(item[k]) for k in ('sha256','native_sha256','native_state_sha256')),
                        'Duplicate frame or native alias evidence differs')
                signature=(item['native_sha256'],item['native_state_sha256'])
                require(aliases.setdefault(rep,signature)==signature,'Alias/native receipt hashes differ')
                by_group[group][f]=(key,item)
            if group=='replacement' and job.get('archive_scene'):
                require(archived is None and p['archive_producer_key']==candidate.get('archive_producer_key')==key,
                        'Revised archive owner differs')
                archived=report
    require(len(rows)==sum(len(cfg[1]['jobs']) for cfg in configs.values()),'Undeclared producer group')
    found_receipts={p.relative_to(stage).as_posix() for folder in ('worker_receipts','replacement_receipts')
                    for p in (stage/folder).glob('*.json')}
    require(found_receipts==expected_receipts,'Extra or missing receipt evidence')
    scope=proof['replacement_frames']
    require(sorted(by_group['baseline'])==list(range(1,455)) and sorted(by_group['replacement'])==scope,
            'Original/replacement frame coverage differs')
    require([x['frame'] for x in assembled['frames']]==list(range(1,455)),'Merged frame inventory must be ordered454')
    for item in assembled['frames']:
        group='replacement' if item['frame'] in scope else 'baseline';key,source=by_group[group][item['frame']]
        require(item['producer_key']==key and all(item[k]==source[k] for k in
                ('sha256','native_sha256','native_representative_frame','native_reused')),'Merged frame assignment differs')
    require(p['superseded_baseline_frames']==[dict(frame=f,sha256=by_group['baseline'][f][1]['sha256'],
                producer_key=by_group['baseline'][f][0]) for f in scope],'Superseded original evidence differs')
    require(archived and archived['scene']==timeline['scene']
            and archived['scene']==dict(file='UPHILL_ENVIRONMENT_CANDIDATE.blend',sha256=digest(raw('UPHILL_ENVIRONMENT_CANDIDATE.blend')))
            and archived['interaction_timeline']==candidate['interaction_timeline']
            and archived['interaction_timeline']['sha256']==digest(raw('INTERACTION_TIMELINE.json'))
            and timeline['source_commit']==archived['source_commit'],'Packed scene/timeline is not the revised archive')
    require(p['audio_artifact']==candidate['audio_artifact']
            and p['audio_artifact']['artifact_id']==old['audio']['id']
            and p['audio_artifact']['zip_sha256']==old['audio']['zip_sha256']
            and candidate['audio_sha256']==assembled['audio_sha256']==old['audio']['mix_sha256'],'A01 timing audio identity differs')
    collector=p['collector']
    require(type(collector['run_id']) is int and collector['run_id']>0 and collector['run_id']==int(candidate['run_id'])
            and type(collector['run_attempt']) is int and collector['run_attempt']>0
            and re.fullmatch('[0-9a-f]{40}',collector['workflow_commit']) is not None,'Collector identity differs')
    return collector['run_attempt'],dict(run_identity_role='camera_replacement_collector',
        collector_workflow_commit=collector['workflow_commit'],producer_provenance_sha256=pin['sha256'],
        camera_replacement_proof_sha256=p['proof_sha256'],baseline_source_commit=BASELINE_SOURCE,
        parent_request_sha256=proof['parent_request']['sha256'],replacement_request_sha256=proof['replacement_request']['sha256'])
