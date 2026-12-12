"""Verify complete real PNG coverage before producing duration-matched H.264 deliverables."""
import datetime,hashlib,json,shutil,subprocess,sys
from pathlib import Path
from PIL import Image
plan=json.loads(Path('render_plan.json').read_text());r=plan['request'];out=Path('delivery');out.mkdir(exist_ok=True)
report={'request_id':r['request_id'],'source_id':plan['source_id'],'stage':r['stage'],'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'variants':{},'visual_review':'NOT_REVIEWED'}
for variant in r['variants']:
 records=[];files={}
 for receipt in Path('downloaded').rglob('receipt.json'):
  v=json.loads(receipt.read_text())
  if v.get('variant')!=variant:continue
  if v.get('source_id')!=plan['variant_source_ids'][variant]:continue # Preserve unrelated snapshots but never mix their pixels.
  assert v.get('width')==r['width'] and v.get('height')==r['height']
  records.append(v)
  for f in v.get('frames',[]):
   p=receipt.parent/f['path'];actual=hashlib.sha256(p.read_bytes()).hexdigest()
   assert actual==f['sha256'],f'Corrupt frame {p}'
   if f['frame'] in files:assert files[f['frame']][1]==actual,'Conflicting render bytes'
   files[f['frame']]=(p,actual)
 expected=sorted(set(r['frames'])) if r['stage']=='probe' else list(range(1,r['total_frames']+1))
 missing=sorted(set(expected)-set(files))
 report['variants'][variant]={'complete':not missing,'missing_frames':missing,'frame_count':len(files),'sum_render_wall_seconds':sum(x['wall_seconds'] for x in records),'sum_asset_preparation_seconds':sum(x['asset_preparation_seconds'] for x in records),'jobs':records}
 if missing:continue
 vout=out/variant;vout.mkdir(exist_ok=True)
 for idx in expected:
  path=files[idx][0]
  with Image.open(path) as img:img.load();assert img.size==(r['width'],r['height'])
  target=vout/f'frame_{idx:04d}.png'
  if target.exists():target.unlink()
  shutil.copy2(path,target)
 if r['stage']!='probe':
  title='VIDEO_V1_HYBRID.mp4' if variant=='V1' else 'VIDEO_V2_FREE_ASSET.mp4'
  if r['stage']=='preview':title=title.replace('.mp4','_PREVIEW.mp4')
  command=['ffmpeg','-y','-hide_banner','-loglevel','warning','-framerate',str(r['fps']),'-start_number','1','-i',str(vout/'frame_%04d.png')]
  audio=r.get('audio_file')
  if audio:
   assert Path(audio).is_file(),f'Missing authorized audio {audio}'
   command+=['-i',audio,'-map','0:v:0','-map','1:a:0','-af',f"apad,atrim=duration={r['total_frames']/r['fps']}",'-c:a','aac','-b:a','192k']
  command+=['-frames:v',str(r['total_frames']),'-c:v','libx264','-preset','slow','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart','-r',str(r['fps']),str(out/title)]
  subprocess.run(command,check=True)
  probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(out/title)]))
  vs=next(x for x in probe['streams'] if x['codec_type']=='video');assert int(vs['nb_read_frames'])==r['total_frames']
  assert vs['width']==r['width'] and vs['height']==r['height']
  subprocess.run(['ffmpeg','-v','error','-i',str(out/title),'-f','null','-'],check=True)
  report['variants'][variant]['video']={'name':title,'sha256':hashlib.sha256((out/title).read_bytes()).hexdigest(),'probe':probe}
 for blend in Path('downloaded').rglob('*.blend'):
  if variant in blend.parts:
   shutil.copy2(blend,out/(variant+'_scene.blend'));break
(out/'delivery_receipt.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:{x:y for x,y in v.items() if x!='jobs'} for k,v in report['variants'].items()},indent=2))
assert all(v['complete'] for v in report['variants'].values()),'Incomplete render coverage; no final claim.'
