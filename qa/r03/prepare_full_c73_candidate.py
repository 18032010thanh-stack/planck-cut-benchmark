"""Prepare unapproved full599 requests/proofs from immutable R03 plans.

Read-only with respect to production requests, gates, GitHub and Blender. The
three reuse entries deliberately remain unapproved. Root owns activation.
"""
import copy
import hashlib
import heapq
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT.parent
sys.path.insert(0, str(ROOT / 'infra'))
from fetch_prior import required_jobs
from foundation_v3 import dependencies_for_foundation
from reuse_policy import freeze_approvals, quality
from scope_policy import validate_production_scope


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def ranges(values):
    result = []
    for frame in sorted(values):
        if result and frame == result[-1][1] + 1:
            result[-1][1] = frame
        else:
            result.append([frame, frame])
    return result


def write(name, value):
    path = ROOT / 'qa/r03' / name
    path.write_text(json.dumps(value, indent=2) + '\n')
    return path


OLD_EVIDENCE = """The complete50-to51 scene diff covers12 files. Changes are
confined conservatively to S03 ink36–53; S05 drawing/trajectory69–85; relaxed
hands, S09 focus, machine material/engine staging and work poses155–321; the
engine/raised-palm return366; reverse dialogue416–427; room camera/chair532–548;
and the final inward step599. The c73 head is selected only310–311 inside that
already excluded interval. No selected old frame intersects those intervals.
hands.RELAXED is used only by S08 perfect-pose hands, including changed hero
auxiliary; no old auxiliary is accepted. S07 beauty141–154 has no actors and
keeps its camera, architecture, exterior, lights and materials. Roof335–345
controls/support/camera are unchanged by this batch. S23 preserves profile
artwork, palette, environment, lighting and camera through598; the new final
step starts after598.5. Its17 integer plus3 shutter samples match at rounded
1e-7m world geometry, corroborating branch/visibility scope, not pixel identity.
The chair transform is invoked only for S20. Ruin/engine geometry is hidden in
the reused clean-room shots. Camera changes are S09/S20 only. build_v3 adds the
final-step module only to embedded source text; the manifest declares it in
the complete closure. Original architecture/assets/textures/render profile
and shared camera-motion dependencies remain unchanged. Full candidate QA
will inspect every remaining changed picture instead of treating old pixels
as a newly rendered correction."""

NEW_EVIDENCE = """Only poses_ab.py differs between immutable Risk04 d8 and
Risk05 c73 scene snapshots. Independently drawn right3-down head/neck contours
are selected only by kneel_front_left at310–311. Hood, body, arms, grips, legs,
shoes, placement and support stay unchanged. Native integrated production
cache/bake checks confirm310/311 use the new view while352/353 preserve the
prior geometry. The report binds poses_ab, film_actors and pose_support hashes.
No newly rendered Risk04 beauty is310/311. No auxiliary pose uses this work
family: hero141–161 is the same corrected S08 perfect pose, and park155 plus
warehouse155–161 have no actors. Camera, lighting, assets/materials, renderer
and all other50 scene dependency hashes are identical. All29 Risk04 auxiliary
images therefore remain reusable. Post-only flash changes are outside the51
native dependencies and are separately hashed in finishing receipts."""


def main():
    paths = {n: BASE / f'r03_risk{n:02d}/plan/render_plan.json' for n in (2, 3, 4, 5)}
    plans = {n: json.loads(path.read_text()) for n, path in paths.items()}
    current = plans[5]
    deps = current['variant_dependency_hashes']['V2']
    source_id = current['variant_source_ids']['V2']
    assert source_id == 'c73b6673df3ee8ab9752801a152e6b84a181d34b0f38283b7e5748c1d2659b93'
    assert {p: sha(ROOT / p) for p in deps} == deps, 'Native source changed after Risk05'
    for plan in plans.values():
        for path, expected in plan['variant_dependency_hashes']['V2'].items():
            blob = subprocess.check_output(['git', 'show', plan['git_sha'] + ':' + path], cwd=ROOT)
            assert hashlib.sha256(blob).hexdigest() == expected, path
    assert 'shared/tools/post_effects.py' not in deps
    identity = {'files': deps, 'quality': quality(current['request'], 'V2')}
    assert hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest() == source_id

    impact = [[36,53], [69,85], [155,321], [366,366], [416,427], [532,548], [599,599]]
    changed = {f for a, b in impact for f in range(a, b + 1)}
    chosen = {2: set(plans[2]['request']['frames']) - changed}
    chosen[3] = (set(plans[3]['request']['frames']) - changed) - chosen[2]
    chosen[4] = set(plans[4]['request']['render_frames']['V2'])
    exact = set(plans[5]['request']['render_frames']['V2'])
    assert [len(chosen[n]) for n in (2,3,4)] == [33,21,34] and exact == {310,311}
    reused = set.union(*chosen.values(), exact)
    fresh = sorted(set(range(1,600)) - reused)
    assert len(reused) == 90 and len(fresh) == 509
    entries, proof_reports, proofs = [], [], {}
    for n in (2,3,4):
        old = plans[n]['variant_dependency_hashes']['V2']
        diff = sorted(k for k in old.keys() | deps.keys() if old.get(k) != deps.get(k))
        assert len(diff) == (1 if n == 4 else 12)
        proof = {
            'schema':1, 'variant':'V2', 'prior_run_id':int(plans[n]['run_id']),
            'prior_source_id':plans[n]['variant_source_ids']['V2'], 'current_source_id':source_id,
            'prior_dependency_hashes':old, 'current_dependency_hashes':deps,
            'changed_dependency_files':diff, 'quality':quality(current['request'],'V2'),
            'unchanged_frame_ranges':ranges(chosen[n]),
            'affected_frame_ranges':[[310,311]] if n == 4 else impact,
            'change_rationale':f'Reuse exactly {len(chosen[n])} existing native Risk{n:02d} pictures outside reviewed changed visibility ranges for the frozen c73 full599 candidate. This draft does not grant approval.',
            'dependency_evidence':NEW_EVIDENCE if n == 4 else OLD_EVIDENCE,
            'auxiliary_passes_unchanged':n == 4,
            'auxiliary_dependency_evidence':NEW_EVIDENCE if n == 4 else 'No old auxiliary is accepted. All29 images must come from Risk04 after its relaxed-hand correction.',
            'review_status':'DRAFT_REQUIRES_ROOT_APPROVAL_AND_ACTUAL_QA',
            'prior_plan_sha256':sha(paths[n]), 'current_plan_sha256':sha(paths[5]),
            'complete_git_blob_audit':{'prior_commit':plans[n]['git_sha'], 'prior_count':len(old), 'current_commit':current['git_sha'], 'current_count':len(deps)},
            'native_precision_limit':'Rounded1e-7m mesh checks corroborate branches and do not prove pixel identity.'}
        p = write(f'reuse_risk{n:02d}_full_c73_proof.json', proof)
        entry = {'approved':False, 'approved_by':None, 'variant':'V2',
                 'prior_run_id':int(plans[n]['run_id']), 'prior_source_id':proof['prior_source_id'],
                 'frame_ranges':proof['unchanged_frame_ranges'], 'rationale':proof['change_rationale'],
                 'dependency_proof_path':str(p.relative_to(ROOT)), 'dependency_proof_sha256':sha(p),
                 'include_auxiliary':n == 4}
        write(f'reuse_risk{n:02d}_full_c73_proof.request-draft.json', entry)
        entries.append(entry)
        proofs[n] = proof
        proof_reports.append({'run_id':int(plans[n]['run_id']), 'frames':len(chosen[n]),
                              'path':str(p.relative_to(ROOT)), 'sha256':sha(p),
                              'changed_dependencies':diff, 'auxiliary':n == 4})

    request = copy.deepcopy(json.loads((ROOT/'qa/r03/full_candidate_request_draft.json').read_text()))
    request.update({'request_id':'v2-r03-ab-full-native-candidate-c73-01',
                    'render_frames':{'V2':fresh}, 'reuse_run_ids':[int(current['run_id'])],
                    'approved_reuse':entries,
                    'notes':'DRAFT ONLY:599 native1080x1920 at24FPS/32samples;509 new and90 prior pictures. Reuse33 Risk02,21 Risk03,34 Risk04,2 exact-source Risk05; all29aux solely Risk04. Root must review corrected graphics/motion and approve phase/source. Post integration/effects/audio remain separately pending. Render one candidate, complete three QA rounds, then promote identical verified bytes if every requirement passes. Current live request and gates are unchanged.'})
    assert quality(request,'V2') == quality(current['request'],'V2')
    assert dependencies_for_foundation(current['source_hashes'],request,'V2',ROOT) == deps
    shots = json.loads((ROOT/'shared/reference_spec.json').read_text())['shots']
    jobs = []
    for shot in shots:
        group = [f for f in fresh if shot['start'] <= f <= shot['end']]
        for i in range(0,len(group),request['chunk_frames']):
            fs = group[i:i+request['chunk_frames']]
            jobs.append({'id':f'V2-{len(jobs):03d}', 'variant':'V2', 'frames':fs,
                         'start':fs[0], 'end':fs[-1], 'auxiliary':False, 'save_scene':not jobs})
    priority = request.get('priority_frames',[])
    jobs.sort(key=lambda j:min([priority.index(f) for f in j['frames'] if f in priority],
                              default=len(priority)+int(j['id'].rsplit('-',1)[1])))
    draft = copy.deepcopy(current)
    draft.update({'request':request, 'jobs':jobs, 'approved_reuse':[], 'unapproved_reuse_drafts':entries,
                  'run_id':None, 'run_attempt':None, 'active_scope_decision':None,
                  'document_status':'DRAFT_NOT_ACTIVATED_NO_QUALITY_APPROVAL',
                  'source_snapshot_from':{'run_id':int(current['run_id']), 'plan_sha256':sha(paths[5])}})
    inspect_plan = copy.deepcopy(draft)
    inspect_plan['approved_reuse'] = [{**entry,'frames':sorted(chosen[n]),'proof':proofs[n]}
                                     for n,entry in zip((2,3,4),entries)]
    needed = {str(plans[n]['run_id']):required_jobs(inspect_plan,plans[n],int(plans[n]['run_id'])) for n in (2,3,4,5)}
    assert {f for rows in needed.values() for job in rows.values() for f in job['frames']} == reused
    auxiliary = [{'run_id':run,'job_id':job} for run,rows in needed.items() for job,item in rows.items() if item['auxiliary']]
    assert auxiliary == [{'run_id':str(plans[4]['run_id']), 'job_id':'V2-009'}]
    try:
        freeze_approvals(request,current['source_hashes'],current['variant_source_ids'],ROOT,current['variant_dependency_hashes'])
        raise RuntimeError('Unapproved entries were admitted')
    except AssertionError as error:
        approval_rejection = str(error)
    try:
        validate_production_scope(request)
        scope_status = 'PHASE_OPENED_BY_ROOT_NO_DRAFT_ACTIVATION'
    except (AssertionError,ValueError) as error:
        scope_status = str(error)
    means = json.loads((BASE/'r03_risk02/FULL599_TIMING_ESTIMATE.json').read_text())['shot_mean_image_seconds']
    slots, durations = [0.0]*20, []
    for job in jobs:
        shot = next(s['id'] for s in shots if s['start'] <= job['start'] <= s['end'])
        duration = 55 + len(job['frames'])*means[shot]
        durations.append(duration)
        heapq.heappush(slots,heapq.heappop(slots)+duration)
    report = {'status':'OFFLINE_SOURCE_AND_REUSE_CLOSURE_VALIDATED_ROOT_QA_APPROVAL_PENDING',
              'source_id':source_id, 'dependency_count':51,
              'post_effects_sha256':sha(ROOT/'shared/tools/post_effects.py'),
              'post_effects_excluded_from_native_closure':True,
              'expected_frames':599, 'new_frames':509, 'reused_frames':90, 'new_jobs':len(jobs),
              'new_auxiliary_jobs':0, 'auxiliary_source_jobs':auxiliary, 'proofs':proof_reports,
              'exact_source_runs':request['reuse_run_ids'], 'reused_frame_list':sorted(reused),
              'required_prior_jobs':needed, 'approval_gate_rejection':approval_rejection,
              'current_phase_check':scope_status,
              'forecast':{'basis':'Actual Risk02 shot means and55seconds/job; no quality reduction',
                          'runner_hours':sum(durations)/3600, 'ideal20slot_elapsed_hours':max(slots)/3600,
                          'max_job_minutes':max(durations)/60,
                          'exclusions':['scheduler queue','prior aux completion','finishing','three full QA rounds']},
              'no_render_invoked':True, 'live_request_unchanged':True}
    write('full_candidate_c73_request_draft.json',request)
    write('full_candidate_c73_plan_draft.json',draft)
    write('full_candidate_c73_validation.json',report)
    print(json.dumps({k:v for k,v in report.items() if k not in ['required_prior_jobs','reused_frame_list']},indent=2))


if __name__ == '__main__':
    main()
