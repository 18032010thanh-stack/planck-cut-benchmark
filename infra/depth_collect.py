"""Verify complete157-frame, scene-bound depth arrays and create compact delivery."""
import argparse,hashlib,json,shutil,sys,time
from pathlib import Path
import numpy as np
from depth_plan import validate_request
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shared/tools'))
from depth_scope import canonical_hash

def sha256(path):
 h=hashlib.sha256()
 with Path(path).open('rb')as f:
  for block in iter(lambda:f.read(1048576),b''):h.update(block)
 return h.hexdigest()

def validate_npz(path,row,source,resolution):
 assert path.stat().st_size==row['bytes']and sha256(path)==row['sha256'],'NPZ SHA/bytes differ'
 with np.load(path,allow_pickle=False)as data:
  required={'depth_mm','actor_mask','roof_sky_scope','frame','resolution','source_scene_sha256','camera_hash'}
  assert required<=set(data.files),'Depth NPZ keys missing'
  assert int(data['frame'])==row['frame'] and data['resolution'].tolist()==resolution
  assert str(data['source_scene_sha256'])==source['source_scene_sha256']
  assert str(data['camera_hash'])==row['camera_hash']
  shape=(resolution[1],resolution[0])
  assert data['depth_mm'].dtype==np.uint16 and data['depth_mm'].shape==shape
  assert data['actor_mask'].dtype==np.uint8 and data['actor_mask'].shape==shape
  assert data['roof_sky_scope'].dtype==np.bool_ and data['roof_sky_scope'].shape==shape
  assert np.all((data['actor_mask']==0)|(data['actor_mask']==255)),'Actor mask must be exact binary0/255'
  assert not np.any(data['roof_sky_scope']&(data['depth_mm']!=65535)),'Roof sky scope contains finite geometry'
  assert np.any(data['depth_mm']!=65535),'Depth frame is entirely infinity'

def collect(plan,downloaded,output):
 started=time.perf_counter();request=validate_request(plan['request']);output.mkdir(parents=True,exist_ok=True)
 report={'schema':1,'component':'depth_auxiliary_assembly','run_id':plan['run_id'],
         'pipeline_source_id':plan['pipeline_source_id'],'variants':{},'status':'INCOMPLETE'}
 for variant in request['variants']:
  source=request['sources'][variant];rows={};receipts=[]
  target=output/variant;target.mkdir(parents=True,exist_ok=True)
  for path in sorted(downloaded.rglob('depth_receipt.json')):
   receipt=json.loads(path.read_text())
   if receipt.get('variant')!=variant or receipt.get('source_id')!=plan['pipeline_source_id']:continue
   if receipt.get('status')!='TECHNICAL_DEPTH_PASS':continue
   assert receipt['source_scene_sha256']==source['source_scene_sha256'] and receipt['beauty_source_id']==source['beauty_source_id']
   manifest=json.loads((path.parent/'DEPTH_CHUNK_MANIFEST.json').read_text())
   metrics=json.loads((path.parent/'DEPTH_RENDER_METRICS.json').read_text())
   assert manifest['resolution']==request['resolution'] and manifest['fps']==24
   assert manifest['source_scene_sha256']==source['source_scene_sha256'] and manifest['beauty_source_id']==source['beauty_source_id']
   assert metrics['builder_executed']is False and metrics['autoexec_enabled']is False and metrics['source_scene_unchanged']is True
   met={r['frame']:r for r in metrics['frames']}
   for row in manifest['frames']:
    frame=row['frame'];assert frame in request['frames']
    file=path.parent/row['path'];assert file.parent==path.parent,'Depth filename must remain within chunk'
    validate_npz(file,row,source,request['resolution'])
    assert canonical_hash(met[frame]['camera'])==row['camera_hash'],'Recorded camera hash differs'
    assert met[frame]['finite_depth_saturated_pixels']==0 and met[frame]['max_rounding_error_mm']<=.50000001
    if frame in rows:
     assert rows[frame]['sha256']==row['sha256'],'Conflicting depth duplicate across source attempts'
     continue
    dest=target/f'frame_{frame:04d}.npz';shutil.copyfile(file,dest)
    rows[frame]={**row,'path':dest.name}
   receipt_copy=target/'receipts'/f"{receipt['id']}-attempt{receipt['run_attempt']}";receipt_copy.mkdir(parents=True,exist_ok=True)
   for name in ('depth_receipt.json','DEPTH_RENDER_METRICS.json','DEPTH_CHUNK_MANIFEST.json'):
    shutil.copyfile(path.parent/name,receipt_copy/name)
   receipts.append(str(receipt_copy.relative_to(output)))
  missing=sorted(set(request['frames'])-set(rows));assert not missing,f'{variant}:missing own-depth frames{missing}'
  manifest={'schema':1,'variant':variant,'resolution':request['resolution'],'fps':24,'depth_units':'millimetres',
            'sky_value':65535,'source_scene_sha256':source['source_scene_sha256'],'beauty_source_id':source['beauty_source_id'],
            'frames':[rows[f]for f in request['frames']]}
  manifest_path=target/'DEPTH_MANIFEST.json';manifest_path.write_text(json.dumps(manifest,indent=2))
  report['variants'][variant]={'complete':True,'frames':157,'manifest':str(manifest_path.relative_to(output)),
       'manifest_sha256':sha256(manifest_path),'bytes':sum(row['bytes']for row in rows.values()),
       'source_scene_sha256':source['source_scene_sha256'],'beauty_source_id':source['beauty_source_id'],'receipts':receipts}
 report.update({'status':'COMPLETE_OWN_DEPTH_ARRAYS','wall_seconds':time.perf_counter()-started})
 (output/'DEPTH_DELIVERY_RECEIPT.json').write_text(json.dumps(report,indent=2));return report

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--plan',type=Path,default=Path('depth_plan.json'))
 parser.add_argument('--downloaded',type=Path,default=Path('downloaded_depth'));parser.add_argument('--output',type=Path,default=Path('depth_delivery'))
 args=parser.parse_args();print(json.dumps(collect(json.loads(args.plan.read_text()),args.downloaded,args.output),indent=2))

if __name__=='__main__':main()
