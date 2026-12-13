"""Validate real PNG coverage and emit compact, RGB-lossless picture masters.

These masters still require shared transitions, typography, original AAC and QA.
Original PNGs remain in frame artifacts; compact delivery retains their hashes.
"""
import datetime,hashlib,json,shutil,subprocess
from pathlib import Path
from PIL import Image
from reuse_policy import classify_receipt,validate_prior_plan,freeze_approvals

def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def checked_file(folder,record):
 relative=Path(record['path']);assert not relative.is_absolute()
 path=(folder/relative).resolve();path.relative_to(folder.resolve());assert path.is_file()
 actual=digest(path);assert actual==record['sha256'],f'Corrupt artifact: {path}'
 if 'bytes'in record:assert path.stat().st_size==record['bytes']
 return path,actual

def auxiliary_paths():
 return ([f'hero_plates/frame_{f:04d}.png'for f in range(141,162)]+['park_plate_0155.png']
         +[f'warehouse_plates/frame_{f:04d}.png'for f in range(155,162)])

def verify_lossless(video,hashes,size):
 width,height=size;length=width*height*3
 proc=subprocess.Popen(['ffmpeg','-v','error','-i',str(video),'-map','0:v:0','-an','-vsync','0','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
 try:
  for frame in sorted(hashes):
   raw=proc.stdout.read(length);assert len(raw)==length,f'Master ended at{frame}'
   assert hashlib.sha256(raw).hexdigest()==hashes[frame],f'RGB pixels changed at{frame}'
  assert not proc.stdout.read(1),'Extra encoded frame';assert proc.wait()==0,'Master decoding failed'
 finally:
  if proc.poll()is None:proc.terminate();proc.wait()
  proc.stdout.close()

def encode_motion_probes(links,frames,output,variant,request):
 """Provide native-rate clips only for genuinely consecutive probe frames."""
 groups=[]
 for frame in frames:
  if groups and frame==groups[-1][-1]+1:groups[-1].append(frame)
  else:groups.append([frame])
 records=[]
 for group in groups:
  if len(group)<2:continue
  first,last=group[0],group[-1]
  target=output/f'MOTION_{variant}_F{first:04d}_F{last:04d}_24FPS.mp4'
  subprocess.run(['ffmpeg','-y','-v','error','-framerate',str(request['fps']),
                  '-start_number',str(first),'-i',str(links/'frame_%04d.png'),
                  '-frames:v',str(len(group)),'-an','-c:v','libx264','-preset','fast',
                  '-crf','16','-pix_fmt','yuv420p','-threads',str(request.get('threads',4)),
                  '-r',str(request['fps']),'-movflags','+faststart',str(target)],check=True)
  probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames',
                  '-select_streams','v:0','-show_streams','-of','json',str(target)]))['streams'][0]
  assert int(probe['nb_read_frames'])==len(group)
  assert probe['avg_frame_rate']==str(request['fps'])+'/1'
  records.append({'path':target.name,'sha256':digest(target),'first_frame':first,'last_frame':last,
                  'frame_count':len(group),'fps':request['fps'],'source_start_seconds':(first-1)/request['fps'],
                  'status':'ACTUAL_CONSECUTIVE_BLENDER_PROBE_FRAMES_NOT_VISUAL_PASS',
                  'audio':'none; diagnostic picture motion only','interpolated_frames':0})
 return records

def encode_partition_masters(links,frames,hashes,output,variant,request):
 """Keep real frame indices and lossless pixels in separate ready segments."""
 groups=[]
 for frame in frames:
  if groups and frame==groups[-1][-1]+1:groups[-1].append(frame)
  else:groups.append([frame])
 records=[]
 for group in groups:
  first,last=group[0],group[-1]
  target=output/f'PICTURE_PARTITION_{variant}_F{first:04d}_F{last:04d}.mp4'
  subprocess.run(['ffmpeg','-y','-v','error','-framerate',str(request['fps']),
                  '-start_number',str(first),'-i',str(links/'frame_%04d.png'),
                  '-frames:v',str(len(group)),'-an','-c:v','libx264rgb','-preset','medium',
                  '-crf','0','-pix_fmt','rgb24','-threads',str(request.get('threads',4)),
                  '-r',str(request['fps']),'-movflags','+faststart',str(target)],check=True)
  verify_lossless(target,{f:hashes[f]for f in group},(request['width'],request['height']))
  records.append({'path':target.name,'sha256':digest(target),'bytes':target.stat().st_size,
                  'first_frame':first,'last_frame':last,'frame_count':len(group),
                  'fps':request['fps'],'source_start_seconds':(first-1)/request['fps'],
                  'rgb_lossless_verified_frames':len(group),'audio':'none',
                  'status':'PRODUCTION_PARTITION_PICTURES_FULL_VIDEO_PENDING'})
 return records

def main():
 plan=json.loads(Path('render_plan.json').read_text());r=plan['request'];out=Path('delivery');out.mkdir(exist_ok=True)
 approvals=freeze_approvals(r,plan['source_hashes'],plan['variant_source_ids'],dependency_hashes=plan.get('variant_dependency_hashes'))
 audits=[]
 for approval in approvals:
  path=Path('downloaded')/f"prior-{approval['prior_run_id']}"/'plan/render_plan.json'
  assert path.is_file(),f'Missing prior plan: {path}'
  audits.append(validate_prior_plan(approval,json.loads(path.read_text()),plan))
 report={'request_id':r['request_id'],'source_id':plan['source_id'],'stage':r['stage'],
         'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'variants':{},'visual_review':'NOT_REVIEWED',
         'deliverable_type':'RGB_LOSSLESS_PICTURE_MASTER_REQUIRES_SHARED_FINISHING','approved_reuse_audit':audits,
         'source_frame_storage':'Original PNGs retained in dreamhouse-frames artifacts; delivery contains their full hash/provenance ledger.'}
 partition=r.get('production_partition')
 if partition:
  assert plan['active_scope_decision']['mode']=='V2_PARTITIONED_PRODUCTION'
  assert plan['active_scope_decision']['partition_id']==partition['id']
  report['deliverable_type']='NATIVE_PRODUCTION_PARTITION_FULL_VIDEO_PENDING'
  report['production_partition']=partition
  report['full_video_complete']=False
 expected=sorted(set(r['frames']))if r['stage']=='probe'or partition else list(range(1,r['total_frames']+1))
 for variant in r['variants']:
  accepted=[];files={};seen=set()
  for receipt_path in sorted(Path('downloaded').rglob('receipt.json')):
   receipt=json.loads(receipt_path.read_text());policy=classify_receipt(receipt,variant,plan,approvals)
   if not policy:continue
   identity=(receipt.get('run_id'),receipt.get('run_attempt'),receipt.get('id'),receipt.get('source_id'))
   if identity in seen:continue
   seen.add(identity);found=[]
   for item in receipt.get('frames',[]):
    frame=item['frame']
    if frame not in policy['allowed_frames']or frame not in expected:continue
    path,actual=checked_file(receipt_path.parent,item)
    entry={'path':path,'png_sha256':actual,'source_id':receipt['source_id'],'run_id':receipt.get('run_id'),
           'job_id':receipt.get('id'),'git_sha':receipt.get('git_sha'),'reuse_mode':policy['mode'],
           'dependency_proof_sha256':policy['approval']['dependency_proof_sha256']if policy['approval']else None}
    if frame in files:
     old=files[frame]
     if old['reuse_mode']=='EXACT_SOURCE'and policy['mode']!='EXACT_SOURCE':continue
     if old['reuse_mode']==policy['mode']:assert old['png_sha256']==actual,f'Conflicting bytes: {variant} frame{frame}'
    files[frame]=entry;found.append(frame)
   accepted.append({'path':receipt_path,'receipt':receipt,'policy':policy,'accepted_frames':found})
  missing=sorted(set(expected)-set(files));vout=out/variant;vout.mkdir(exist_ok=True)
  current=[x for x in accepted if str(x['receipt'].get('run_id'))==str(plan.get('run_id'))]
  prior=[x for x in accepted if str(x['receipt'].get('run_id'))!=str(plan.get('run_id'))]
  vr={'complete':not missing,'missing_frames':missing,'frame_count':len(files),
      'current_run_render_wall_seconds':sum(x['receipt'].get('wall_seconds',0)for x in current),
      'current_run_asset_preparation_seconds':sum(x['receipt'].get('asset_preparation_seconds',0)for x in current),
      'historical_receipt_render_wall_seconds':sum(x['receipt'].get('wall_seconds',0)for x in prior),
      'historical_cost_note':'Whole prior job measurements, not newly incurred cost or a per-frame allocation.',
      'selectively_reused_frame_count':sum(x['reuse_mode']=='APPROVED_RANGE_REUSE'for x in files.values()),
      'jobs':[{'receipt':x['receipt'],'accepted_frames':x['accepted_frames'],'reuse_mode':x['policy']['mode']}for x in accepted]}
  report['variants'][variant]=vr
  accepted.sort(key=lambda x:(str(x['receipt'].get('run_id'))!=str(plan.get('run_id')),x['policy']['mode']!='EXACT_SOURCE',str(x['path'])))
  auxiliary={};scene=None
  for record in accepted:
   folder=record['path'].parent;receipt=record['receipt'];policy=record['policy']
   scene_records=receipt.get('scene_files',[])
   if not scene_records and policy['mode']=='EXACT_SOURCE':
    scene_records=[{'path':p.name,'sha256':digest(p),'bytes':p.stat().st_size,'legacy_receipt':True}for p in folder.glob('*.blend')]
   if scene is None and policy['mode']=='EXACT_SOURCE'and scene_records:
    source,actual=checked_file(folder,scene_records[0]);target=vout/f'{variant}_scene.blend';shutil.copy2(source,target)
    scene={'path':str(target.relative_to(out)),'sha256':actual,'bytes':target.stat().st_size,'source_id':receipt['source_id'],
           'run_id':receipt.get('run_id'),'legacy_receipt':scene_records[0].get('legacy_receipt',False)}
   if not policy['allow_auxiliary']:continue
   aux_records=receipt.get('auxiliary_files',[])
   if not aux_records and policy['mode']=='EXACT_SOURCE':
    aux_records=[{'path':p,'sha256':digest(folder/p),'bytes':(folder/p).stat().st_size,'legacy_receipt':True}
                 for p in auxiliary_paths()if (folder/p).is_file()]
   for item in aux_records:
    relative=item['path'];assert relative in auxiliary_paths(),f'Unexpected aux path: {relative}'
    if relative in auxiliary:continue
    source,actual=checked_file(folder,item)
    with Image.open(source)as image:
     image.load();assert image.size==(r['width'],r['height'])
     if relative.startswith('hero_plates/'):
      assert 'A'in image.getbands(),'Hero alpha missing';low,high=image.getchannel('A').getextrema();assert low==0 and high>0
    target=vout/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
    auxiliary[relative]={'path':str(target.relative_to(out)),'sha256':actual,'bytes':target.stat().st_size,
                        'source_id':receipt['source_id'],'run_id':receipt.get('run_id'),'reuse_mode':policy['mode'],
                        'dependency_proof_sha256':policy['approval']['dependency_proof_sha256']if policy['approval']else None,
                        'legacy_receipt':item.get('legacy_receipt',False)}
  vr['scene']=scene;vr['auxiliary_files']=[auxiliary[k]for k in sorted(auxiliary)]
  vr['missing_auxiliary_files']=sorted(set(auxiliary_paths())-set(auxiliary))if r.get('auxiliary_render')else[]
  if r.get('auxiliary_render')and vr['missing_auxiliary_files']:vr['complete']=False
  if r.get('save_blend_once')and scene is None:vr['complete']=False;vr['missing_current_source_scene']=True
  if missing:continue
  links=Path('assembly_frames')/variant;links.mkdir(parents=True,exist_ok=True);rgb_hashes={};manifest=[]
  for frame in expected:
   entry=files[frame];source=entry['path']
   with Image.open(source)as image:
    image.load();assert image.size==(r['width'],r['height']);rgb_hashes[frame]=hashlib.sha256(image.convert('RGB').tobytes()).hexdigest()
   target=links/f'frame_{frame:04d}.png'
   if target.exists()or target.is_symlink():target.unlink()
   target.symlink_to(source.resolve())
   if r['stage']=='probe'or r.get('retain_frame_copy',False):shutil.copy2(source,vout/target.name)
   manifest.append({'frame':frame,'png_sha256':entry['png_sha256'],'rgb_sha256':rgb_hashes[frame],
                    **{k:entry[k]for k in ['source_id','run_id','job_id','git_sha','reuse_mode','dependency_proof_sha256']}})
  ledger=vout/'frame_manifest.json';ledger.write_text(json.dumps(manifest,indent=2))
  vr['frame_manifest']={'path':str(ledger.relative_to(out)),'sha256':digest(ledger),'entries':len(manifest)}
  if r['stage']=='probe':
   vr['motion_clips']=encode_motion_probes(links,expected,vout,variant,r)
   continue
  if partition:
   vr['partition_complete']=vr['complete']
   vr['full_video_complete']=False
   vr['pending_full_timeline_frames']=sorted(set(range(1,r['total_frames']+1))-set(expected))
   vr['picture_partition_masters']=encode_partition_masters(links,expected,rgb_hashes,vout,variant,r)
   continue
  master=out/f'PICTURE_MASTER_{variant}.mp4'
  cmd=['ffmpeg','-y','-hide_banner','-loglevel','warning','-framerate',str(r['fps']),'-start_number','1','-i',str(links/'frame_%04d.png'),
       '-an','-frames:v',str(r['total_frames']),'-c:v','libx264rgb','-preset','medium','-crf','0','-pix_fmt','rgb24',
       '-threads',str(r.get('threads',4)),'-movflags','+faststart','-r',str(r['fps']),str(master)]
  subprocess.run(cmd,check=True)
  probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(master)]))
  video=next(x for x in probe['streams']if x['codec_type']=='video')
  assert int(video['nb_read_frames'])==r['total_frames'];assert (video['width'],video['height'])==(r['width'],r['height'])
  verify_lossless(master,rgb_hashes,(r['width'],r['height']))
  vr['picture_master']={'name':master.name,'sha256':digest(master),'bytes':master.stat().st_size,'codec':'libx264rgb CRF0; no audio',
                        'rgb_lossless_verified_frames':len(rgb_hashes),'probe':probe,'status':'PICTURES_ONLY_REQUIRES_FINISHING_AND_VISUAL_QA'}
 (out/'delivery_receipt.json').write_text(json.dumps(report,indent=2))
 print(json.dumps({k:{x:y for x,y in v.items()if x!='jobs'}for k,v in report['variants'].items()},indent=2))
 assert all(v['complete']for v in report['variants'].values()),'Incomplete frame/aux/scene coverage; no final claim.'

if __name__=='__main__':main()
