"""Offline full-gate, genuine native-chain and archive safety preflight."""
from pathlib import Path
import ast
import copy
import hashlib
import json
import os
import stat
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'car_references/infra'))
import assemble_github_v01 as helper
import finish_v01_private_audio as private
import generate_full_direct_workflow as generator
import generate_direct_workflow as original

base={'request_id':'offline_full_v01_assembly_probe','stage':'env_full','frames':list(range(623)),
      'width':1080,'height':1920,'samples':32,'save_blend':True,'max_parallel':2,
      'threads':4,'chunk_size':24,'render_timeout_minutes':180,'direct_runner_hosts':['ubuntu-24.04']}
helper.validate_full_request(base)
negative=[]
for stage in ('env_canary','env_motion','actor_canary','actor_motion'):
 negative.append(('stage_'+stage,{'stage':stage}))
negative += [('partial',{'frames':list(range(622))}),('extra',{'frames':list(range(624))}),
 ('boolean_frame',{'frames':[False]+list(range(1,623))}),('save_off',{'save_blend':False}),
 ('dimensions',{'width':720,'height':1280}),('no_actor',{'stage':'final'}),
 ('audit',{'audit_mode':True}),('override',{'native_shot_overrides':{'143':8}}),
 ('probe',{'component_probe_frames':[181]}),('wheel',{'s24_foreground_wheel_bridge_diagnostic_frames':[606]}),
 ('unknown_diagnostic',{'unknown_diagnostic_frames':[1]})]
rejected=[]
for name,patch in negative:
 changed=copy.deepcopy(base);changed.update(patch)
 try:helper.validate_full_request(changed)
 except ValueError:rejected.append(name)
 else:raise AssertionError('Full gate accepted '+name)

env=dict(os.environ);env.pop('PYTHONPATH',None)
with tempfile.TemporaryDirectory(prefix='v01-full-assembly-test-')as temporary:
 temp=Path(temporary)
 request=temp/'full.json';request.write_text(json.dumps(base,indent=2)+'\n')
 workflow=temp/'full.yml'
 run=subprocess.run([sys.executable,'-s','car_references/infra/generate_full_direct_workflow.py',
                     '--request',str(request),'--output',str(workflow)],cwd=ROOT,env=env,text=True,capture_output=True)
 if run.returncode:raise RuntimeError(run.stderr)
 text=workflow.read_text()
 assert text.count('  assemble_v01_intermediate:')==1
 assert '    needs: [render]'in text and '    if: ${{ success() }}'in text
 assert 'CAR_ASSEMBLY_TOKEN: ${{ github.token }}'in text
 assert '--audio 'not in text and '--reference 'not in text
 import re
 pins=re.findall(r'uses: ([^\s]+)',text)
 assert pins and all(re.fullmatch(r'[^@]+@[0-9a-f]{40}',pin)for pin in pins)
 at_request=subprocess.check_output(['git','show','1d56a5fb49dbc9453224f3185e220d9f1758dc5c:car_references/direct_render_request.json'],cwd=ROOT)
 ordinary=original.build_workflow((ROOT/'.github/workflows/car-references.yml').read_text(),at_request)
 assert hashlib.sha256(ordinary.encode()).hexdigest()=='fb7c5b7e64e7b5a27b4fa395c0e45048bd4261434c0e08358009363f69757ab0'
 try:generator.build_full_workflow((ROOT/'.github/workflows/car-references.yml').read_text(),at_request)
 except ValueError:rejected.append('canary_cannot_gain_assembly_job')
 else:raise AssertionError('Canary acquired assembly')

 safe=temp/'safe.zip'
 with zipfile.ZipFile(safe,'w')as zipped:zipped.writestr('nested/receipt.json','{}')
 helper.safe_extract(safe,temp/'safe');assert(temp/'safe/nested/receipt.json').read_text()=='{}'
 badcases=[('traversal',[('../escape','x')]),('absolute',[('/escape','x')]),
           ('backslash',[(r'..\escape','x')]),('alias',[('a','x'),('./a','y')])]
 for name,members in badcases:
  archive=temp/(name+'.zip')
  with zipfile.ZipFile(archive,'w')as zipped:
   for path,data in members:zipped.writestr(path,data)
  try:helper.safe_extract(archive,temp/name)
  except ValueError:rejected.append('archive_'+name)
  else:raise AssertionError('Unsafe archive accepted '+name)
 archive=temp/'symlink.zip'
 with zipfile.ZipFile(archive,'w')as zipped:
  entry=zipfile.ZipInfo('link');entry.create_system=3;entry.external_attr=(stat.S_IFLNK|0o777)<<16
  zipped.writestr(entry,'/etc/passwd')
 try:helper.safe_extract(archive,temp/'symlink')
 except ValueError:rejected.append('archive_symlink')
 else:raise AssertionError('Archive symlink accepted')

 # Existing AM14-frame successful native chunk, not a fabricated receipt.
 evidence=ROOT.parent/'evidence/AM'
 plan_path=next(evidence.rglob('car_render_plan.json'));plan=json.loads(plan_path.read_text())
 direct_path=next(evidence.rglob('direct_plan.json'));direct=json.loads(direct_path.read_text())
 job=next(job for job in plan['jobs']if job['id']==direct['selected_job']['id'])
 proof=helper.verify_runtime_binding(direct_path.parent,plan,plan_path,direct['run_id'],direct['run_attempt'],
                                    job,direct['request_sha256'],direct['workflow_sha256'])
 altered=temp/'native_receipts';altered.mkdir()
 for name in helper.RECEIPT_FILES:
  if name!='noble_runtime_binding.json':(altered/name).symlink_to(direct_path.parent/name)
 binding=json.loads((direct_path.parent/'noble_runtime_binding.json').read_text())
 for field,value in [('status','FAILED_CLOSED'),('git_sha','0'*40),('run_attempt','999'),
                     ('frame_records_sha256','0'*64),('job_receipt_sha256','0'*64),
                     ('runtime_sha256','0'*64),('job_id','another-job'),('native_step_outcome','failure')]:
  changed=dict(binding);changed[field]=value;(altered/'noble_runtime_binding.json').write_text(json.dumps(changed))
  try:helper.verify_runtime_binding(altered,plan,plan_path,direct['run_id'],direct['run_attempt'],job,direct['request_sha256'],direct['workflow_sha256'])
  except ValueError:rejected.append('native_binding_'+field)
  else:raise AssertionError('Native binding tamper accepted '+field)

 # Run the actual contact-sheet filter on32 already-rendered GitHub frames.
 # No source media, generated scene or new local Blender render is involved.
 sequence=temp/'sequence';sequence.mkdir()
 for frame in range(32):
  source=next(path for path in (ROOT.parent/'evidence/AF').rglob(f'frame_{frame:06d}.png')if path.parent.name.startswith('car-frames-'))
  (sequence/f'frame_{frame:06d}.png').symlink_to(source)
 sheet=helper.contact_sheet(sequence,temp/'contact_sheet.jpg')
 assert(temp/sheet['file']).stat().st_size>1000

 valid={'schema':helper.SCHEMA,'status':helper.STATUS,'stage':'final','native_kind':'final',
        'private_reference_media_input':False,'final_video_pass':False,
        'video':{'frames':623,'dimensions':[1080,1920],'fps':'24/1'},
        'audio':{'status':'PRIVATE_LOCAL_MUX_PENDING'}}
 private.validate_intermediate(valid)
 for field,value in [('stage','env_full'),('status','FAILED'),('private_reference_media_input',True),
                     ('final_video_pass',True),('native_kind','environment')]:
  changed=copy.deepcopy(valid);changed[field]=value
  try:private.validate_intermediate(changed)
  except ValueError:rejected.append('private_mux_'+field)
  else:raise AssertionError('Private mux admitted '+field)

files=['assemble_github_v01.py','finish_v01_private_audio.py','generate_full_direct_workflow.py']
for name in files:ast.parse((ROOT/'car_references/infra'/name).read_text())
out={'schema':'V01_GITHUB_FULL_ASSEMBLY_PREFLIGHT','status':'PASS_OFFLINE_SCOPE_NOT_ACTUAL_FULL_RENDER',
 'negative_count':len(rejected),'rejected_cases':rejected,'standalone_generator_PYTHONPATH_unset_pass':True,
 'all_actions_fully_pinned':pins,'normal_AT_canary_workflow_byte_identical':True,
 'native_chain_fixture':proof,'contact_sheet_filter_actual_existing_GitHub_PNG_test':True,
 'new_local_Blender_or_AI_image_used':False,'private_media_uploaded':False,
 'actual623_frame_native_assembly_performed':False,'actual_final_actor_bundle_test_pending':True,
 'actual_private_audio_mux_test_pending':True,'files':{name:helper.sha(ROOT/'car_references/infra'/name)for name in files}}
(HERE/'PREFLIGHT.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'status':out['status'],'negative_count':len(rejected),'native_fixture_job':proof['job_id'],
                  'canary_workflow_unchanged':True,'contact_sheet_filter':True}))
