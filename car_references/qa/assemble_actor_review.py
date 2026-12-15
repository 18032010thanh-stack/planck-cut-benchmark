"""Assemble a native actor review from explicitly selected original GitHub frames.

This is a review intermediate, never a final or an environment-only delivery.
Original producer plans determine display-split eligibility. Failed producer
jobs remain failed even when their individually verified outputs are retained.
"""
from __future__ import annotations
import argparse
import ast
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import sys
import zipfile
from fractions import Fraction

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'car_references/infra'))

SCHEMA = 'CAR_V01_NATIVE_ACTOR_REVIEW_INTEGRATION_R01'
ADMISSION = 'EXACT_NATIVE_PRODUCTION_SELECTION_FOR_REVIEW'
PARTIAL_POLICY = 'KEEP_FAILED_JOB_VALIDATE_ONLY_SELECTED_NATIVE_ACTOR_FRAMES'
REFERENCE = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
PROFILE = {'width':720, 'height':1280, 'samples':32}
FRAME_COUNT = 623
RECEIPTS = ('job_receipt.json','frame_records.json','noble_runtime.json',
            'noble_runtime_binding.json','direct_plan.json','driver_config.json',
            'asset_preparation.json','asset_manifest.json')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value, size=64):
    return isinstance(value,str) and re.fullmatch('[0-9a-f]{%d}' % size,value) is not None


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def source_file(root, relative):
    require(isinstance(relative,str),'Missing original source-copy path')
    p=Path(relative)
    require(not p.is_absolute() and '..' not in p.parts and p.parts[:3]==('car_references','qa','actor_review_sources'),
            'Original source copies must remain in the actor review QA directory')
    p=(Path(root)/p).resolve()
    require(p.is_relative_to((Path(root)/'car_references/qa/actor_review_sources').resolve()) and p.is_file(),
            'Original source copy is missing or outside QA')
    return p


def original_production_scope(module_bytes, expected_sha):
    """Read the two published scope forms as data; never execute old source."""
    require(hashlib.sha256(module_bytes).hexdigest()==expected_sha,'Original display module bytes differ from the producer plan')
    tree=ast.parse(module_bytes.decode('utf-8'))
    assignments=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PRODUCTION_SHOTS' for t in n.targets)]
    if not assignments:
        require(not any(isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name=='build_production_under_standard' for n in tree.body),
                'Unrecognized original production-split scope form')
        require(not any(isinstance(n,ast.Name) and n.id in ('PRODUCTION_SHOTS','PRODUCTION_FRAMES') for n in ast.walk(tree)),
                'Legacy method-only source has an ambiguous production scope')
        return {'module_sha256':expected_sha,'contract':'METHOD_ONLY_NO_PRODUCTION_SPLIT','shots':{}}
    require(len(assignments)==1,'Original production scope is assigned more than once')
    expr=assignments[0].value
    template=ast.parse("{frame: shot for shot, start, end in () for frame in range(start, end + 1)}",mode='eval').body
    require(isinstance(expr,ast.DictComp) and len(expr.generators)==2,'Unrecognized production scope expression')
    ranges=ast.literal_eval(expr.generators[0].iter)
    normalized=ast.parse(ast.unparse(expr),mode='eval').body
    normalized.generators[0].iter=template.generators[0].iter
    require(ast.dump(normalized,include_attributes=False)==ast.dump(template,include_attributes=False),
            'Production scope expression is not the reviewed explicit inclusive range form')
    derived=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PRODUCTION_FRAMES' for t in n.targets)]
    require(len(derived)==1 and ast.dump(derived[0].value,include_attributes=False)==ast.dump(ast.parse('frozenset(PRODUCTION_SHOTS)',mode='eval').body,include_attributes=False),
            'Production frame set is not derived from the original exact shot map')
    for node in tree.body:
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)) or node in assignments+derived:
            continue
        require(not any(isinstance(n,ast.Name) and n.id in ('PRODUCTION_SHOTS','PRODUCTION_FRAMES') for n in ast.walk(node)),
                'Original production scope is modified after declaration')
    shots={}
    require(isinstance(ranges,tuple) and bool(ranges),'Empty production scope ranges')
    for item in ranges:
        require(isinstance(item,tuple) and len(item)==3,'Invalid source scope range')
        shot,start,end=item
        require(isinstance(shot,str) and re.fullmatch('V01_S[0-9]{2}',shot) and type(start)is int and type(end)is int and 0<=start<=end<623,
                'Invalid source scope frame or shot')
        for frame in range(start,end+1):
            require(frame not in shots,'Overlapping original production scope ranges')
            shots[frame]=shot
    return {'module_sha256':expected_sha,'contract':'EXPLICIT_GATED_PRODUCTION_SPLIT','shots':shots}


def verify_original_plan(path,group,root=ROOT,*,profile=None,allowed_stages=None):
    from car_references.infra.character_activation import verify_assembly_actor_mode
    profile=PROFILE if profile is None else profile
    allowed_stages=('actor_canary','actor_motion') if allowed_stages is None else allowed_stages
    require(sha(path)==group['plan_file_sha256'],'Original producer plan file changed')
    plan=read(path);identity=dict(plan);pid=identity.pop('plan_id',None)
    require(canonical(identity)==pid==group['plan_id'] and plan['git_sha']==group['git_sha'],'Original immutable plan/source identity mismatch')
    require(canonical(plan['source_hashes'])==group['source_catalog_sha256'],'Original producer source catalog changed')
    request=plan['request']
    require(request.get('stage') in allowed_stages and request.get('frame_count')==623
            and request.get('save_blend')is True and not request.get('preflight_only')
            and not request.get('audit_mode') and not request.get('native_shot_overrides')
            and not any(v for k,v in request.items() if k.endswith('_diagnostic_frames'))
            and not set(group['selected_frames']).intersection(request.get('component_probe_frames',[])),
            'Only the explicitly admitted saved actor production stages may enter this review')
    require(set(group['selected_frames']).issubset(request['frames']) and all(request.get(k)==v for k,v in profile.items()),
            'Selected frames or native review profile differ from the original plan')
    require(plan.get('builder_module')=='car_references.video01.environment','Unexpected original native builder')
    activation=verify_assembly_actor_mode(plan)
    require(activation is not None and activation.get('reference_sha256')==REFERENCE,'Original plan has no genuine actor activation')
    catalog=plan['source_hashes'];gate_path=activation['environment_gate_file']
    require(catalog.get(gate_path)==activation['environment_gate_sha256'],'Original gate is not pinned by the producer source catalog')
    gate_copy=source_file(root,group['source_files']['environment_gate'])
    require(sha(gate_copy)==activation['environment_gate_sha256'],'Original source-bound gate bytes changed')
    gate=read(gate_copy)
    require(gate.get('schema')=='CAR_V01_ENVIRONMENT_GATE_V1' and gate.get('status')=='V01_ENVIRONMENT_PASS'
            and gate.get('gate_id')==activation['environment_gate_id'] and gate.get('reference_sha256')==REFERENCE
            and gate.get('frame_range')==[0,622] and gate.get('fps')==24 and gate.get('blocking_issues')==[],
            'Original environment gate is not the complete recorded acceptance')
    reviews=gate.get('qa_rounds',[])
    require(len(reviews)==3 and {r.get('scope')for r in reviews}=={'image','motion_contact','complete_sequence'}
            and all(r.get('status')=='PASS' and r.get('evidence')for r in reviews),'Original gate lacks recorded review scopes')
    ranges=gate.get('reviewed_frame_ranges')
    if ranges is not None:
        require(isinstance(ranges,list) and bool(ranges),'Original scoped gate has no reviewed ranges')
        admitted=set();previous_end=-1
        for bounds in ranges:
            require(isinstance(bounds,list) and len(bounds)==2 and all(type(f)is int for f in bounds)
                    and 0<=bounds[0]<=bounds[1]<623 and bounds[0]>previous_end,
                    'Original environment review ranges are invalid or overlap')
            admitted.update(range(bounds[0],bounds[1]+1));previous_end=bounds[1]
        require(set(request['frames']).issubset(admitted),
                'Original producer request exceeds its recorded environment review scope')
    deps=gate.get('environment_source_hashes',{})
    require(len(deps)==activation['validated_environment_dependencies'] and all(catalog.get(k)==v for k,v in deps.items()),
            'Producer environment dependencies do not match its own accepted gate')
    split_path='car_references/characters/display_split_r01.py'
    split_copy=source_file(root,group['source_files']['display_split'])
    scope=original_production_scope(split_copy.read_bytes(),catalog[split_path])
    require(plan['request_sha256']==group['request_sha256'] and plan['asset_manifest_sha256']==catalog['car_references/assets/manifest.json'],
            'Original request/asset identity mismatch')
    return plan,activation,scope


def unique(rows,key,label):
    require(isinstance(rows,list) and all(isinstance(r,dict) and key in r for r in rows),'Missing '+label)
    result={r[key]:r for r in rows};require(len(result)==len(rows),'Duplicate '+label)
    return result


def verify_selected_job(plan,group,job,selected,receipts_dir,frames_dir,scope,activation,plan_path,*,profile=None):
    """Check actual selected bytes without converting a failed job to success."""
    from car_references.infra.assemble_github_v01 import BLENDER_ARCHIVE,BLENDER_BINARY
    from car_references.infra.character_activation import verify_assembly_frame_actor
    from car_references.infra.recover_partial_outputs import png_info
    from car_references.infra.display_split_verification import verify_downloaded
    profile=PROFILE if profile is None else profile
    receipts_dir=Path(receipts_dir);frames_dir=Path(frames_dir)
    data={n:read(receipts_dir/n)for n in RECEIPTS}
    receipt,runtime,binding,direct,driver,assets=(data[n]for n in ('job_receipt.json','noble_runtime.json','noble_runtime_binding.json','direct_plan.json','driver_config.json','asset_preparation.json'))
    for obj in (receipt,runtime,binding,direct,assets):
        require(obj.get('git_sha')==plan['git_sha'] and str(obj.get('run_id'))==str(group['run_id'])
                and str(obj.get('run_attempt'))==str(group['run_attempt']),'Original receipt run/source identity mismatch')
    require(receipt.get('id')==runtime.get('job_id')==binding.get('job_id')==job['id']
            and direct.get('selected_job',{}).get('id')==job['id'],'Original job identity mismatch')
    require(all(obj.get('plan_id')==plan['plan_id']for obj in (receipt,runtime,direct,driver))
            and driver.get('git_sha')==plan['git_sha'] and driver.get('request')==plan['request']
            and driver.get('frames')==job['frames'] and driver.get('builder_module')==plan['builder_module'],
            'Original native driver/plan mismatch')
    request=plan['request']
    require(receipt.get('request_id')==request['request_id'] and receipt.get('stage')==request['stage']
            and receipt.get('expected_frames')==runtime.get('expected_frames')==job['frames'],'Original request coverage mismatch')
    require(runtime.get('plan_file_sha256')==group['plan_file_sha256']
            and runtime.get('request_sha256')==direct.get('request_sha256')==group['request_sha256']
            and runtime.get('workflow_sha256')==direct.get('workflow_sha256')==group['workflow_sha256'],
            'Original native runtime/workflow binding mismatch')
    require(runtime.get('status')=='NOBLE_RUNTIME_READY_NATIVE_RESULT_PENDING'
            and runtime.get('blender_archive_sha256')==BLENDER_ARCHIVE and runtime.get('blender_binary_sha256')==BLENDER_BINARY
            and runtime.get('quality')=={k:request[k]for k in ('width','height','samples','threads','save_blend')}
            and runtime.get('dependencies') and all(v is True for v in runtime['dependencies'].values()),'Original native runtime is not verified')
    require(assets.get('status')=='LOCKED_ASSETS_PREPARED_NOT_VISUAL_READY' and assets.get('failures')==[]
            and assets.get('manifest_sha256')==plan['asset_manifest_sha256']==sha(receipts_dir/'asset_manifest.json'),
            'Original asset preparation is not valid')
    summaries=unique(receipt.get('frames'),'frame_zero_based','native frame summaries')
    records=unique(data['frame_records.json'],'frame_zero_based','native frame records')
    require(set(summaries).issubset(job['frames']) and set(records).issubset(job['frames'])
            and receipt.get('missing_frames')==sorted(set(job['frames'])-set(summaries)),
            'Original selected/invalid/missing frame partition is inconsistent')
    partial_rows=unique(group.get('partial_jobs',[]),'job_id','partial-job declarations')
    partial=partial_rows.get(job['id']);failed=receipt.get('status')=='FAILED_PARTIAL_OUTPUT_PRESERVED'
    if failed:
        require(partial is not None and partial.get('policy')==PARTIAL_POLICY and partial.get('selected_frames')==selected
                and receipt.get('error') and receipt.get('missing_frames') and receipt.get('blender_exit_code')!=0
                and binding.get('status')=='FAILED_CLOSED_NO_NATIVE_SUCCESS_CLAIM'
                and binding.get('native_step_outcome')in ('failure','cancelled'),
                'Partial actor recovery must preserve the exact original failed job and selected scope')
    else:
        require(partial is None and receipt.get('status')=='TECHNICAL_PASS_VISUAL_AND_MOTION_NOT_REVIEWED'
                and receipt.get('blender_exit_code')==0 and receipt.get('missing_frames')==[]
                and binding.get('status')=='NATIVE_TECHNICAL_PASS_RUNTIME_BOUND_NOT_VISUAL_OR_MOTION_PASS'
                and binding.get('native_step_outcome')=='success','Original native job did not pass its own runtime contract')
    for key,name in (('runtime_sha256','noble_runtime.json'),('job_receipt_sha256','job_receipt.json'),('frame_records_sha256','frame_records.json')):
        if not failed or key in binding:
            require(binding.get(key)==sha(receipts_dir/name),'Native runtime-bound receipt bytes changed: '+name)
    require(not any(receipt.get(k)for k in ('frame_receipt_error','scene_error')),'Original job has an unresolved global frame/scene verification error')
    invalid={r.get('frame_zero_based')for r in receipt.get('invalid_frames',[])}
    proofs=[]
    for frame in selected:
        require(frame in summaries and frame in records and frame not in invalid and frame not in receipt['missing_frames'],
                'Selected original actor frame is missing or invalid')
        record,summary=records[frame],summaries[frame]
        require(record.get('file')==summary.get('file')==f'frame_{frame:06d}.png','Selected native filename changed')
        for key in ('sha256','bytes','width','height','samples','fps'):
            require(key in record and record[key]==summary.get(key),'Selected native record/summary mismatch: '+key)
        require(record['fps']==24 and all(record[k]==v for k,v in profile.items()),'Selected frame has a different native review profile')
        source=record.get('source',{})
        require(source.get('git_sha')==plan['git_sha'] and source.get('plan_id')==plan['plan_id']
                and str(source.get('run_id'))==str(group['run_id']) and str(source.get('run_attempt'))==str(group['run_attempt'])
                and source.get('builder_module')==plan['builder_module'] and not source.get('shot_override'),
                'Selected actual PNG has a different native source')
        metadata=record.get('builder_metadata',{})
        require(metadata.get('frame')==frame and metadata.get('reference_sha256')==REFERENCE
                and not record.get('pose_diagnostic_only') and not metadata.get('pose_diagnostic_only'),
                'Diagnostic or source-mismatched actor frame')
        verify_assembly_frame_actor(summary,activation,frame)
        verify_assembly_frame_actor(metadata,activation,frame)
        require(metadata.get('character_production')==summary.get('character_production'),'Original actor coverage differs between full record and summary')
        original_split=frame in scope['shots']
        for actor in metadata['character_production']['actors']:
            calibration=actor.get('display_palette_calibration',{})
            require(actor.get('source_video_sha256')==REFERENCE and not actor.get('pose_diagnostic_only')
                    and calibration.get('maximum_permitted_channel_error_8bit')==.75
                    and calibration.get('all_roles_within_numeric_tolerance')is True,
                    'Native actor source/palette tolerance is not preserved')
            require(calibration.get('view',{}).get('view_transform')==('Standard'if original_split else 'AgX'),
                    'Native palette view differs from the original producer method')
            for color in calibration.get('colors',{}).values():
                value=color.get('max_channel_error_8bit')
                require(isinstance(value,(int,float)) and math.isfinite(value) and value<=.75,'Native palette roundtrip failed its original tolerance')
        png=frames_dir/record['file'];require(png.is_file(),'Actual selected native PNG is unavailable')
        actual=png_info(png.read_bytes())
        require(all(actual[k]==record[k]for k in ('sha256','bytes','width','height')),'Actual selected native PNG size/hash/profile mismatch')
        split_proof=None
        if original_split:
            require(scope['shots'][frame]==record['shot'],'Original source split frame/shot mismatch')
            # Only invoke the current unchanged host checker for an originally
            # required split. Legacy BX ordinary outputs never enter this call.
            from car_references.characters.display_split_r01 import PRODUCTION_SHOTS
            require(PRODUCTION_SHOTS.get(frame)==scope['shots'][frame],'Host checker does not support this original source scope')
            split_proof=verify_downloaded(receipts_dir,plan_path,png,frame)
        else:
            require(not record.get('character_display_split_native') and not metadata.get('character_display_split')
                    and not metadata.get('character_display_split_native'),'An ordinary original frame has undeclared split evidence')
        proofs.append({'frame':frame,'source_group':group['id'],'job_id':job['id'],'file':record['file'],**actual,
                       'fps':24,'samples':record['samples'],'git_sha':plan['git_sha'],'plan_id':plan['plan_id'],
                       'run_id':str(group['run_id']),'run_attempt':str(group['run_attempt']),
                       'native_record_sha256':canonical(record),'summary_sha256':canonical(summary),
                       'original_display_split_required':original_split,'original_display_module_sha256':scope['module_sha256'],
                       'original_job_status':receipt['status'],'original_job_remains_failed':failed,
                       'actual_individual_scene_save_reopen':bool(record.get('scene_snapshot')),
                       'scene_evidence_scope':'ORIGINAL_RUNNER_RECORD_NO_SCENE_ARCHIVE_DOWNLOADED',
                       'display_split_host_check':split_proof,'visual_pass':False,'motion_pass':False,'final_pass':False})
    return {'job_id':job['id'],'selected_frames':selected,'original_job_status':receipt['status'],
            'original_error':receipt.get('error'),'original_missing_frames':receipt.get('missing_frames'),
            'original_invalid_frames':receipt.get('invalid_frames',[]),'original_job_remains_failed':failed,
            'original_quality_flags':{k:receipt.get(k)for k in ('visual_status','motion_status','final_status')},
            'entire_job_promoted':False,'files':{n:sha(receipts_dir/n)for n in RECEIPTS},'frames':proofs}


def selected_timeline(manifest):
    """Explicit full-film, S16 and S20 reviews; shot clips cannot satisfy the film."""
    if manifest.get('kind')=='NATIVE_ACTOR_REVIEW_ONLY':
        require(manifest.get('selected_frame_count',623)==623,
                'Complete actor review must select all623 frames')
        return list(range(623))
    allowed={'NATIVE_ACTOR_S16_SHOT_REVIEW_ONLY':('V01_S16',293,332),
             'NATIVE_ACTOR_S20_SHOT_REVIEW_ONLY':('V01_S20',423,455)}
    declared=allowed.get(manifest.get('kind'))
    require(declared is not None,'Only explicit S16 or S20 consecutive shot reviews are supported')
    shot,start,end=declared
    require(manifest.get('shot_id')==shot and manifest.get('original_frame_range')==[start,end]
            and manifest.get('selected_frame_count')==end-start+1,
            'Shot identity, consecutive range or native frame count differs')
    return list(range(start,end+1))


def validate_manifest(manifest,root=ROOT):
    require(manifest.get('schema')==SCHEMA and manifest.get('status')==ADMISSION
            and manifest.get('frame_count')==623
            and manifest.get('fps')==24 and manifest.get('profile')==PROFILE
            and manifest.get('reference_sha256')==REFERENCE and manifest.get('missing_frames')==[]
            and manifest.get('final_video_pass')is False and manifest.get('full_video_qa_rounds')==0,
            'Actor review manifest is incomplete or makes an unsupported delivery/quality claim')
    expected_frames=selected_timeline(manifest)
    return validate_producer_sources(manifest,expected_frames,root)


def validate_producer_sources(manifest,expected_frames,root=ROOT):
    """Shared immutable producer/artifact pins; caller binds profile and scope."""
    require(re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',manifest.get('repository',''))is not None,'Invalid repository')
    groups=unique(manifest.get('source_groups'),'id','original producer source groups')
    rows=manifest.get('frame_sources')
    require(isinstance(rows,list) and [r.get('frame')for r in rows]==expected_frames,
            'Exactly the declared consecutive native timeline is required; no gaps or substitutions')
    ids=set()
    for row in rows:
        require(row.get('source_group')in groups and row.get('file')==f"frame_{row['frame']:06d}.png"
                and digest(row.get('sha256')) and type(row.get('bytes'))is int and row['bytes']>0
                and re.fullmatch('v01-[0-9]{3}-[0-9]{6}-[0-9]{6}',row.get('job_id',''))is not None,
                'Selected native frame identity is incomplete')
    for name,g in groups.items():
        require(re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]{0,63}',name)is not None and digest(g.get('git_sha'),40)
                and all(digest(g.get(k))for k in ('plan_id','plan_file_sha256','source_catalog_sha256','request_sha256','workflow_sha256')),
                'Original producer source pin is incomplete')
        require(all(re.fullmatch('[1-9][0-9]*',str(g.get(k,'')))for k in ('run_id','run_attempt')),'Invalid producer run/attempt')
        chosen=[r for r in rows if r['source_group']==name]
        require(chosen and g.get('selected_frames')==[r['frame']for r in chosen],'Source group selection does not match the timeline')
        for key in ('environment_gate','display_split'):
            source_file(root,g['source_files'][key])
        selected_jobs={r['job_id']for r in chosen}
        expected={'car-'+kind+'-'+str(g['run_id'])+'-'+str(g['run_attempt'])+'-'+job for job in selected_jobs for kind in ('frames','receipts')}
        artifacts=g.get('artifacts',[]);names=[];plans=[]
        for a in artifacts:
            require(type(a.get('id'))is int and a['id']>0 and a['id']not in ids
                    and type(a.get('size_in_bytes'))is int and a['size_in_bytes']>0
                    and isinstance(a.get('name'),str) and a['name']not in names
                    and re.fullmatch('sha256:[0-9a-f]{64}',a.get('digest',''))is not None,
                    'Artifact is duplicated or lacks an exact archive pin')
            ids.add(a['id']);names.append(a['name'])
            prefix='car-direct-plan-'+str(g['run_id'])+'-'+str(g['run_attempt'])+'-'
            if a['name'].startswith(prefix):
                require(re.fullmatch('v01-[0-9]{3}-[0-9]{6}-[0-9]{6}',a['name'][len(prefix):])is not None,'Invalid plan artifact name')
                plans.append(a['name'])
        require(len(plans)==1 and set(names)==expected|set(plans),'Download exactly selected PNG/receipt archives and one original plan per source group')
        for partial in g.get('partial_jobs',[]):
            require(partial.get('job_id')in selected_jobs and partial.get('policy')==PARTIAL_POLICY
                    and partial.get('selected_frames')==[r['frame']for r in chosen if r['job_id']==partial['job_id']],
                    'Partial-job declaration has an imprecise selected-frame scope')
    return groups


def verify_shot_timeline(path,expected_frames):
    from car_references.infra import assemble_video as strict
    count=len(expected_frames)
    require(expected_frames in (list(range(293,333)),list(range(423,456))),
            'Unknown native shot timeline')
    metadata=strict.probe(path);stream=strict.video_stream(metadata)
    require((stream['width'],stream['height'])==(720,1280)
            and int(stream.get('nb_read_frames',-1))==count
            and Fraction(stream['avg_frame_rate'])==Fraction(stream['r_frame_rate'])==24
            and abs(float(stream['duration'])-count/24)<2e-6,
            'Shot review must decode to the exact native720x1280 count at24fps')
    timestamps=json.loads(strict.command(['ffprobe','-v','error','-select_streams','v:0','-show_frames',
        '-show_entries','frame=best_effort_timestamp_time','-of','json',str(path)]))['frames']
    require(len(timestamps)==count and all(abs(float(r['best_effort_timestamp_time'])-i/24)<2e-6
                                       for i,r in enumerate(timestamps)),
            'Shot timestamps do not preserve the consecutive original frame grid')
    strict.command(['ffmpeg','-v','error','-xerror','-i',str(path),'-map','0:v:0','-f','null','-'])
    return metadata


def verify_s16_timeline(path):
    return verify_shot_timeline(path,list(range(293,333)))

def assemble(integration_path,work,output):
    from car_references.infra.assemble_github_v01 import GitHubArtifacts
    from car_references.infra import assemble_video as strict
    require(os.environ.get('GITHUB_ACTIONS')=='true','Native actor cross-run collection and encoding require genuine GitHub execution')
    integration_path=Path(integration_path).resolve();manifest=read(integration_path)
    require(sha(integration_path)==os.environ.get('CAR_ACTOR_REVIEW_INTEGRATION_SHA256'),'Workflow and actor review manifest bytes differ')
    require(manifest['repository']==os.environ['GITHUB_REPOSITORY'],'Cross-repository native substitution is forbidden')
    groups=validate_manifest(manifest)
    work=Path(work).resolve();output=Path(output).resolve()
    require(work!=output and not work.is_relative_to(output) and not output.is_relative_to(work),'Work and output directories must be separate')
    for directory in (work,output):
        require(not directory.exists() or not any(directory.iterdir()),'Actor assembly requires fresh owned work/output directories')
        directory.mkdir(parents=True,exist_ok=True)
    expected_frames=selected_timeline(manifest)
    full_film=len(expected_frames)==623
    shot_tag=None if full_film else manifest['shot_id'].removeprefix('V01_')
    selected={r['frame']:r for r in manifest['frame_sources']}
    sequence=work/'sequence';sequence.mkdir()
    frames=[];artifacts=[];jobs=[];producer_proofs=[];bundle=[]
    for name,g in groups.items():
        api=GitHubArtifacts(manifest['repository'],g['run_id'],g['run_attempt'],os.environ.get('CAR_ASSEMBLY_TOKEN'))
        available={a['id']:a for a in api.list()};local={}
        for pin in g['artifacts']:
            actual=available.get(pin['id'])
            require(actual is not None and not actual.get('expired') and actual.get('workflow_run',{}).get('head_sha')==g['git_sha']
                    and all(actual.get(k)==pin[k]for k in ('id','name','digest','size_in_bytes')),
                    'Selected GitHub native artifact differs from its explicit source pin')
            destination=work/name/pin['name'];artifacts.append({'source_group':name,**api.download(actual,destination)});local[pin['name']]=destination
        plan_dir=next(v for k,v in local.items()if k.startswith('car-direct-plan-'))
        plan_path=plan_dir/'car_render_plan.json';plan,activation,scope=verify_original_plan(plan_path,g)
        producer_proofs.append({'source_group':name,'git_sha':plan['git_sha'],'plan_id':plan['plan_id'],
            'source_catalog_sha256':canonical(plan['source_hashes']),'original_activation':activation,
            'original_display_scope':scope,'current_source_equivalence_or_visual_acceptance_inferred':False})
        bundle.append((plan_path,name+'/car_render_plan.json'))
        for key,path in g['source_files'].items():bundle.append((source_file(ROOT,path),name+'/source_'+key+Path(path).suffix))
        job_map={j['id']:j for j in plan['jobs']}
        for jid in sorted({selected[f]['job_id']for f in g['selected_frames']}):
            chosen=[f for f in g['selected_frames']if selected[f]['job_id']==jid]
            suffix=str(g['run_id'])+'-'+str(g['run_attempt'])+'-'+jid
            receipt_dir=local['car-receipts-'+suffix];image_dir=local['car-frames-'+suffix]
            proof=verify_selected_job(plan,g,job_map[jid],chosen,receipt_dir,image_dir,scope,activation,plan_path)
            jobs.append({'source_group':name,**{k:v for k,v in proof.items()if k!='frames'}})
            for row in proof['frames']:
                original=selected[row['frame']]
                require(row['sha256']==original['sha256'] and row['bytes']==original['bytes'],'Selected actual PNG differs from the approved timeline mapping')
                source=image_dir/row['file'];destination=sequence/row['file']
                try:os.link(source,destination)
                except OSError:shutil.copy2(source,destination)
                frames.append(row)
            for filename in RECEIPTS:bundle.append((receipt_dir/filename,name+'/'+jid+'/'+filename))
    frames.sort(key=lambda row:row['frame'])
    require([r['frame']for r in frames]==expected_frames,'Native actual-frame coverage is incomplete after verification')
    video=output/('VIDEO_01_NATIVE_ACTOR_REVIEW_SILENT.mp4'if full_film else f'VIDEO_01_{shot_tag}_NATIVE_ACTOR_REVIEW_SILENT.mp4')
    strict.command(['ffmpeg','-v','error','-y','-framerate','24','-start_number',str(expected_frames[0]),'-i',str(sequence/'frame_%06d.png'),
                    '-frames:v',str(len(expected_frames)),'-an','-c:v','libx264','-crf','12','-preset','medium','-pix_fmt','yuv420p',
                    '-vf','setsar=1','-movflags','+faststart',str(video)])
    timeline=strict.verify_timeline(video,720,1280)if full_film else verify_shot_timeline(video,expected_frames)
    frame_manifest=output/('NATIVE623_ACTOR_FRAME_PROVENANCE.json'if full_film else f'{shot_tag}_NATIVE{len(expected_frames)}_ACTOR_FRAME_PROVENANCE.json')
    frame_manifest.write_text(json.dumps(frames,indent=2)+'\n')
    with zipfile.ZipFile(output/'ORIGINAL_NATIVE_PRODUCER_RECEIPTS.zip','w',compression=zipfile.ZIP_DEFLATED)as z:
        for path,member in bundle:z.write(path,member)
    result={'schema':'CAR_V01_NATIVE_ACTOR_REVIEW_ASSEMBLY_R01',
        'status':'NATIVE623_SILENT_ACTOR_REVIEW_NOT_FINAL'if full_film else f'NATIVE_{shot_tag}_{len(expected_frames)}FRAME_SHOT_REVIEW_NOT_FULL_FILM',
        'selected_frame_count':len(expected_frames),'original_frame_range':[expected_frames[0],expected_frames[-1]],
        'complete623_actor_sequence':full_film,
        'integration_sha256':sha(integration_path),'assembly_git_sha':os.environ.get('GITHUB_SHA'),
        'assembly_run_id':os.environ.get('GITHUB_RUN_ID'),'assembly_run_attempt':os.environ.get('GITHUB_RUN_ATTEMPT'),
        'source_artifacts':artifacts,'original_producer_sources':producer_proofs,'original_jobs':jobs,
        'some_original_jobs_remain_failed':any(j['original_job_remains_failed']for j in jobs),
        'all_selected_frames_are_verified_native_production':True,'decoded_preview_frames_used':False,
        'timeline':timeline,'video_file':video.name,'video_sha256':sha(video),'reference_sha256':REFERENCE,
        'frame_manifest_sha256':sha(frame_manifest),
        'audio_present':False,'private_original_audio_copy_still_required':full_film,'listening_QA_claimed':False,
        'visual_pass':False,'motion_contact_pass':False,'full_video_qa_rounds':0,'final_video_pass':False}
    (output/'ASSEMBLY_RECEIPT.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--integration',type=Path,required=True)
    parser.add_argument('--work',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--check-only',action='store_true')
    args=parser.parse_args()
    if args.check_only:
        groups=validate_manifest(read(args.integration))
        print(json.dumps({'status':'DECLARED_SELECTION_STRUCTURE_CHECKED_NOT_NATIVE_ARTIFACT_OR_QUALITY_PASS',
                          'source_groups':len(groups),'selected_frames':len(selected_timeline(read(args.integration))),
                          'integration_sha256':sha(args.integration)}))
    else:
        require(args.work is not None and args.output is not None,'Work and output directories are required')
        print(json.dumps(assemble(args.integration,args.work,args.output),indent=2))

