"""Recover only the pinned V02 assets placed in the selected canary layouts."""
from __future__ import annotations
import argparse,concurrent.futures,json,subprocess,sys,urllib.request
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from environment import project_file,read_json,sha256_file


def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--project-root',type=Path,required=True)
 p.add_argument('--request',default='car_references/video02/canary_request.json')
 p.add_argument('--frame',type=int,action='append',help='Defaults to the explicit requested canary frames')
 args=p.parse_args();root=args.project_root.resolve()
 request,_=read_json(root,args.request);layouts,_=read_json(root,request['layouts']);manifest,mpath=read_json(root,request['asset_manifest'])
 versions=json.loads(subprocess.check_output(['node','-p','JSON.stringify(process.versions)'],text=True))
 if versions.get('node')!='24.24.0' or versions.get('zlib')!='1.4-02826db':
  raise ValueError('Asset preparation requires pinned Node24.24.0/zlib1.4-02826db for exact existing PNG bytes')
 frames=args.frame or request['frames'];needed=set()
 for frame in frames:
  if frame not in request['frames']:raise ValueError('Frame is outside this explicit V02 request')
  needed.update(a['asset_id'] for a in layouts['profiles'][str(frame)]['assets'])
  if layouts['profiles'][str(frame)].get('world_hdri'):
   needed.add(layouts['profiles'][str(frame)]['world_hdri']['asset_id'])
 assets={a['id']:a for a in manifest['assets']}
 def recover(aid):
  a=assets[aid];original=a.get('original_download',a);path=project_file(root,original['path'])
  if not path.is_file() or path.stat().st_size!=original['bytes'] or sha256_file(path)!=original['sha256']:
   path.parent.mkdir(parents=True,exist_ok=True)
   if a.get('source_parts'):
    from native_asset_parts_r01 import recover_parts
    recover_parts(root,a)
   else:
    data=urllib.request.urlopen(a['url'],timeout=45).read()
    import hashlib
    if len(data)!=original['bytes'] or hashlib.sha256(data).hexdigest()!=original['sha256']:
     raise ValueError('Original licensed download hash/size mismatch: '+aid)
    path.write_bytes(data)
  prepared=project_file(root,a['path'])
  if a.get('conversion') and (not prepared.is_file() or sha256_file(prepared)!=a['sha256']):
   converter=root/a['conversion']['decoder_source']
   if not converter.is_file() or sha256_file(converter)!=a['conversion']['decoder_sha256']:
    raise ValueError('Existing shared decoder differs from the pinned preparation source: '+aid)
   subprocess.run(['node',str(converter),str(path),str(prepared)],check=True,capture_output=True,text=True)
  if not prepared.is_file() or prepared.stat().st_size!=a['bytes'] or sha256_file(prepared)!=a['sha256']:
   raise ValueError('Prepared GLB differs from the exact native-canary asset bytes: '+aid+' expected='+a['sha256']+' actual='+(sha256_file(prepared) if prepared.is_file() else 'missing'))
  return {'asset_id':aid,'original_sha256':original['sha256'],'prepared_sha256':a['sha256'],'bytes':a['bytes'],'path':a['path']}
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(recover,sorted(needed)))
 print(json.dumps({'schema':'CAR_VIDEO_02_ASSET_RECOVERY_R01','status':'EXACT_PLACED_ASSET_BYTES_READY','frames':frames,
                   'asset_manifest_sha256':sha256_file(mpath),'assets':rows,'source_match_accepted':False,'final_video_pass':False},indent=2))

if __name__=='__main__':main()
