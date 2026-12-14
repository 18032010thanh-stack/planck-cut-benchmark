"""Describe current frame-scoped reuse without manufacturing an acceptance gate.

Reads existing GitHub evidence. No Blender, network, source-image generation or
render dispatch occurs. This report is a proposed integration, not an assembler
input until its missing scopes and explicit equivalence reviews are completed.
"""
from pathlib import Path
import ast
import argparse
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
EVIDENCE = ROOT.parent/'evidence'
TARGET = '4e7e4f29cb5e6425ae7e9bbb6fbe10801a7e0854'
REFERENCE = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
GROUPS = {
    'AF': {'retain': [(0,141)], 'review': ['AF_S01_AND_OPENING_CUTS_REVIEW.json', 'AF_S02_COMPLETE_REVIEW.json', 'AF_S03_COMPLETE_REVIEW.json', 'AF_S04_COMPLETE_REVIEW.json', 'AF_S05_CONTINUOUS_REVIEW.json', 'AF_S06_COMPLETE_REVIEW.json', 'AF_S07_COMPLETE_REVIEW.json']},
    'AL': {'retain': [(152,187),(247,292)], 'review': ['AL_S08_POST_TRANSITION_COMPLETE_REVIEW.json','AL_S13_S15_FULL_247_292_MOTION_REVIEW.json']},
    'AM': {'retain': [(293,334),(500,533)], 'review': ['AM_S16_FULL_293_334_MOTION_REVIEW.json','AM_S23_FULL500_533_ACTUAL_REVIEW.json']},
    'AO': {'retain': [(335,382),(423,499)], 'review': ['AO_S17_S18_FULL335_382_ACTUAL_REVIEW.json','AO_S20_FULL423_455_ACTUAL_REVIEW.json','AO_S21_S22_FULL456_499_ACTUAL_REVIEW.json']},
    'AS': {'retain': [(401,401),(410,410),(422,422)], 'review': ['AS_S19_CASH_ACTUAL_REVIEW.json','AS_S19_NATIVE_PROOF_SCOPE.json']},
    'AU': {'retain': [(188,205)], 'review': ['AU_S09_S10_PARTIAL188_205_ACTUAL_REVIEW.json']},
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git_bytes(path):
    return subprocess.check_output(['git','show',TARGET+':'+path],cwd=ROOT)


def relevant(path):
    return (path.startswith(('car_references/video01/','car_references/infra/')) and path.endswith(('.py','.json','.sh'))
            or path in {'car_references/assets/manifest.json','car_references/spec/VIDEO_01_SHOTS.json','shared/tools/render_profile.py',
                        'shared/fonts/FONT_MANIFEST.json','shared/fonts/LuckiestGuy-Regular.ttf','shared/fonts/Montserrat_700Bold.ttf'})


def classification(path):
    name=Path(path).name
    if name in ('assemble_video.py','assemble_motion.py','plan.py','render_job.py'):
        return {'kind':'INFRA_SCOPED_REVIEW_REQUIRED','scope':'New diagnostic admission, ordering, snapshot and persistence paths; no acceptance inferred from these code changes.',
                'basis':'Ordinary request flags are false in retained plans; root review must bind the relevant driver paths.'}
    if name=='setup_dependencies.py':
        return {'kind':'INSTALL_TRANSPORT_ONLY','scope':'Official Ubuntu mirror URI transport and phase timing; native Blender archive/binary pins and successful runtime binding remain exact.'}
    if name in ('crash_debris.py','reaction_cash_r15.py','s24_metric_camera_r17.py','door_fragments_r18.json'):
        return {'kind':'OUTSIDE_RETAINED_SCOPE','affected_frames':[534,622], 'basis':'S24 only; no S24 frame is retained.'}
    if name=='currency_motion.py':
        return {'kind':'SCOPED_CALLSITE_EQUIVALENCE','affected_frames':[393,400],
                'basis':'New left-bright and foreground-role overrides return the prior row outside393..400. All383..400 is excluded pending continuous current review.'}
    if name=='remaining_hand_props.py':
        return {'kind':'SCOPED_CALLSITE_EQUIVALENCE','affected_frames':[[393,422],[534,622]],
                'basis':'New pose/probe only for shot19; S24 reuses its template and exposed the AV scope bug. Both S19 and S24 are excluded. Other shot functions and shot20 branch unchanged.'}
    if name=='departure_smoke_vdb.py':
        return {'kind':'OUTSIDE_EARLIER_RETAINED_SCOPE','affected_frames':[500,533],
                'basis':'AF does not call departure smoke; AM500..533 already contains the current filament implementation.'}
    if name=='location_city.py':
        return {'kind':'SCOPED_CALLSITE_EQUIVALENCE','affected_frames':[393,622],
                'basis':'Sidewalk near edge changes1.15→1.25 only in _road_and_walk; sample_street_motion AST is unchanged. AF lookout is outside city_sale.'}
    if name=='environment.py':
        return {'kind':'SCOPED_CALLSITE_EQUIVALENCE','affected_frames':[[142,151],[293,334],[534,622]],
                'basis':'R21 ordinary UV activation is exactly142..151; retained139..141 and152 remain outside it. Pre-AL cloud-source and S08 coat-order fixes are already represented in AM/AL. Added cleanup names are inert resets. S24 is excluded.'}
    return {'kind':'EXPLICIT_REVIEW_REQUIRED','basis':'No automatic unchanged-frame inference is made for this path.'}


def intervals(frames):
    result=[]
    for frame in sorted(frames):
        if result and result[-1][1]+1==frame: result[-1][1]=frame
        else: result.append([frame,frame])
    return result


def main():
    global TARGET
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target',default=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip())
    TARGET=parser.parse_args().target
    files=subprocess.check_output(['git','ls-tree','-r','--name-only',TARGET],cwd=ROOT,text=True).splitlines()
    target={path:hashlib.sha256(git_bytes(path)).hexdigest() for path in files if relevant(path)}
    groups=[]; frames=[]
    for label,spec in GROUPS.items():
        folder=EVIDENCE/label
        plan_path=next(folder.rglob('car_render_plan.json'));plan=json.loads(plan_path.read_text())
        identity=dict(plan);plan_id=identity.pop('plan_id')
        assert hashlib.sha256(json.dumps(identity,sort_keys=True,separators=(',',':')).encode()).hexdigest()==plan_id
        native={path:digest for path,digest in plan['source_hashes'].items() if relevant(path)}
        changed=[{'path':path,'native_sha256':native.get(path),'target_sha256':target.get(path),**classification(path)}
                 for path in sorted(set(native)&set(target)) if native[path]!=target[path]]
        added=[{'path':path,'target_sha256':target[path]} for path in sorted(set(target)-set(native))]
        removed=[{'path':path,'native_sha256':native[path]} for path in sorted(set(native)-set(target))]
        allowed={f for a,b in spec['retain'] for f in range(a,b+1)}
        jobproofs=[]; found=set()
        for receipt_path in sorted(folder.rglob('job_receipt.json')):
            if not receipt_path.parent.name.startswith('car-receipts-'):continue
            receipt=json.loads(receipt_path.read_text())
            chosen=allowed.intersection(receipt.get('expected_frames',[]))
            if not chosen:continue
            assert receipt['plan_id']==plan_id and receipt['git_sha']==plan['git_sha']
            assert receipt['status']=='TECHNICAL_PASS_VISUAL_AND_MOTION_NOT_REVIEWED' and not receipt['missing_frames']
            records_path=receipt_path.with_name('frame_records.json')
            binding_path=receipt_path.with_name('noble_runtime_binding.json')
            binding=json.loads(binding_path.read_text())
            assert binding['frame_records_sha256']==sha(records_path) and binding['job_receipt_sha256']==sha(receipt_path)
            assert binding['native_step_outcome']=='success'
            full={row['frame_zero_based']:row for row in json.loads(records_path.read_text())}
            for row in receipt['frames']:
                f=row['frame_zero_based']
                if f not in chosen:continue
                assert f not in found
                found.add(f)
                assert full[f]['sha256']==row['sha256']
                assert (row['width'],row['height'],row['samples'],row['fps'])==(720,1280,32,24)
                assert not row.get('pose_diagnostic_only') and not full[f].get('builder_metadata',{}).get('pose_diagnostic_only')
                frames.append({'frame':f,'reuse_group':label,'run_id':str(receipt['run_id']),'run_attempt':int(receipt['run_attempt']),
                               'git_sha':plan['git_sha'],'plan_id':plan_id,'job_id':receipt['id'],'file':row['file'],
                               'sha256':row['sha256'],'bytes':row['bytes'],'width':720,'height':1280,'samples':32,'fps':24,
                               'actual_individual_scene_reopen':full[f].get('scene_snapshot') is not None})
            jobproofs.append({'job_id':receipt['id'],'run_id':str(receipt['run_id']),'run_attempt':int(receipt['run_attempt']),
                              'selected_frames':sorted(chosen),'all_job_frames':receipt['expected_frames'],
                              'job_receipt_sha256':sha(receipt_path),'frame_records_sha256':sha(records_path),
                              'noble_runtime_binding_sha256':sha(binding_path)})
        assert found==allowed,(label,sorted(allowed-found))
        reviews=[]
        for name in spec['review']:
            p=ROOT/'car_references/qa/stage2_20261214'/name
            assert p.is_file()
            reviews.append({'path':str(p.relative_to(ROOT)),'sha256':sha(p)})
        groups.append({'id':label,'git_sha':plan['git_sha'],'plan_id':plan_id,'plan_file_sha256':sha(plan_path),
                       'native_source_hashes':native,'retained_intervals':spec['retain'],'retained_frame_count':len(allowed),
                       'changed_existing_modules':changed,'added_target_modules':added,'removed_modules':removed,
                       'module_equivalence_status':'SCOPED_REUSE_PROPOSED_ROOT_ACCEPTANCE_PENDING',
                       'changed_native_view_requires_only_affected_scope_rerender':True,'actual_review_records':reviews,'jobs':jobproofs})
        print(label, len(allowed), len(changed), flush=True)
    frames.sort(key=lambda row:row['frame']);assert len(frames)==446
    missing=set(range(623))-{row['frame']for row in frames}
    pending=[{'frame_intervals':[[142,151]],'count':10,'reason':'AX49376718530 ordinary R21 UV onset and exact142 incoming extension; diagnostic stills excluded. Unchanged139..141/152 retained.'},
             {'frame_intervals':[[206,246]],'count':41,'reason':'AU49373314981 remaining current AD appearance continuous render/review in progress; first18 accepted source/native motion and retained. Historical M59 is superseded.'},
             {'frame_intervals':[[383,400]],'count':18,'reason':'Currency layout/developable corrections need current continuous native coverage; AV4current stills await review decision.'},
             {'frame_intervals':[[402,409],[411,421]],'count':19,'reason':'AX current ordinary cash19 joins reused AS401410422; no unnecessary rerender of those3stills.'},
             {'frame_intervals':[[534,622]],'count':89,'reason':'Whole S24 camera/debris/atmosphere/contact plus upstream cash recovery; only diagnostic stills exist.'}]
    assert missing=={f for row in pending for a,b in row['frame_intervals']for f in range(a,b+1)}
    result={'schema':'V01_CURRENT_ENVIRONMENT_FRAME_SCOPE_COVERAGE_R01','status':'PARTIAL_SOURCE_SCOPED_REUSE_PROPOSAL_NOT_ENVIRONMENT_GATE',
            'target_source_commit':TARGET,'reference_sha256':REFERENCE,'frame_count':623,'fps':24,'native_review_dimensions':[720,1280],
            'samples':32,'target_render_dependency_hashes':target,'retained_native_candidate_frames':446,
            'current_AU_motion_frames_included':18,'remaining_AU_frames':41,
            'conditionally_after_complete_AU59':487,'remaining_after_AU':136,'missing_or_replaced_intervals':pending,
            'retained_intervals':intervals(row['frame']for row in frames),'source_groups':groups,'frame_sources':frames,
            'excluded_historical_motion':{'run_id':'49241113801','git_sha':'65a82491c6119c231420dd90b0e099cac6e8f456','frames':[188,246],
                                        'reason':'Current maintenance_surface_readability_r15 appearance only has AD5stills untilAU.'},
            'maintenance_current_module':{'path':'car_references/video01/maintenance_surface_readability_r15.py',
                                          'sha256':target['car_references/video01/maintenance_surface_readability_r15.py']},
            'diagnostic_canaries_admitted_to_ordinary_assembly':False,'individual_save_reopen_is_not_implied_for_every_frame':True,
            'current_whole_environment_pass':False,'full623review_performed':False,'three_round_full_environment_QA_complete':False,
            'note':'A newer global commit alone does not invalidate unaffected native frames. Every reused frame still retains its original immutable plan/runtime binding; changed callsites need an explicit frame-scoped equivalence approval.'}
    (HERE/'CURRENT_COVERAGE.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'retained_candidates':446,'conditional_after_AU':487,'remaining_after_AU':136,'target':TARGET}))


if __name__=='__main__':main()
