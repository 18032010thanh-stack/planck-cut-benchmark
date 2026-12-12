"""Prepare a reviewable reuse proof and an UNAPPROVED request-entry draft.

This only binds manually supplied dependency/visibility evidence to frozen plans.
It does not infer frame safety or approve the result.
"""
import argparse,json
from pathlib import Path
from reuse_policy import plan_dependencies,quality,ranges_frames,digest

def parse_ranges(text):
 if not text.strip():return[]
 result=[]
 for chunk in text.split(','):
  pair=chunk.strip().split('-');first=int(pair[0]);last=int(pair[-1]);result.append([first,last])
 return result

p=argparse.ArgumentParser();p.add_argument('--prior-plan',required=True);p.add_argument('--current-plan',required=True)
p.add_argument('--variant',choices=['V1','V2'],required=True);p.add_argument('--unchanged-frame-ranges',required=True)
p.add_argument('--affected-frame-ranges',required=True);p.add_argument('--rationale-file',required=True)
p.add_argument('--dependency-evidence-file',required=True);p.add_argument('--auxiliary-unchanged-evidence-file')
p.add_argument('--output',required=True);a=p.parse_args()
old=json.loads(Path(a.prior_plan).read_text());new=json.loads(Path(a.current_plan).read_text());variant=a.variant
before=plan_dependencies(old,variant);after=plan_dependencies(new,variant)
assert quality(old['request'],variant)==quality(new['request'],variant),'Render quality/config changed; selective reuse is not supported'
unchanged=parse_ranges(a.unchanged_frame_ranges);affected=parse_ranges(a.affected_frame_ranges);maximum=new['request']['total_frames']
assert not ranges_frames(unchanged,maximum).intersection(ranges_frames(affected,maximum,allow_empty=True))
rationale=Path(a.rationale_file).read_text();evidence=Path(a.dependency_evidence_file).read_text()
assert len(rationale.strip())>=30 and len(evidence.strip())>=60
auxiliary=Path(a.auxiliary_unchanged_evidence_file).read_text()if a.auxiliary_unchanged_evidence_file else''
if auxiliary:assert len(auxiliary.strip())>=60 and not set(range(141,162)).intersection(ranges_frames(affected,maximum,allow_empty=True))
proof={'schema':1,'variant':variant,'prior_run_id':int(old['run_id']),'prior_source_id':old['variant_source_ids'][variant],
       'current_source_id':new['variant_source_ids'][variant],'prior_dependency_hashes':before,'current_dependency_hashes':after,
       'changed_dependency_files':sorted(key for key in before.keys()|after.keys()if before.get(key)!=after.get(key)),
       'quality':quality(new['request'],variant),'unchanged_frame_ranges':unchanged,'affected_frame_ranges':affected,
       'change_rationale':rationale,'dependency_evidence':evidence,'auxiliary_passes_unchanged':bool(auxiliary),
       'auxiliary_dependency_evidence':auxiliary,'review_status':'DRAFT_REQUIRES_EXPLICIT_ROOT_APPROVAL',
       'prior_plan_sha256':digest(a.prior_plan),'current_plan_sha256':digest(a.current_plan)}
target=Path(a.output);assert not target.is_absolute(),'Output must be repository-relative';target.parent.mkdir(parents=True,exist_ok=True)
target.write_text(json.dumps(proof,indent=2))
entry={'approved':False,'approved_by':None,'variant':variant,'prior_run_id':int(old['run_id']),
       'prior_source_id':proof['prior_source_id'],'frame_ranges':unchanged,'rationale':rationale,
       'dependency_proof_path':target.as_posix(),'dependency_proof_sha256':digest(target),'include_auxiliary':bool(auxiliary)}
target.with_suffix('.request-draft.json').write_text(json.dumps(entry,indent=2))
print(json.dumps({'proof':str(target),'draft_request_entry':str(target.with_suffix('.request-draft.json')),
                  'changed_dependency_files':proof['changed_dependency_files'],'approved':False},indent=2))
