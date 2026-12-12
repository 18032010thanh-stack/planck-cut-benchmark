#!/usr/bin/env python3
"""Fetch independently locked free assets and decode existing compressed GLBs.

This does not author meshes. Assets stay under their variant's own directory.
Original and converted SHA-256 identities are recorded separately.
"""
from __future__ import annotations
import argparse,concurrent.futures,datetime,hashlib,json,os,subprocess,sys,tempfile,time,urllib.error,urllib.parse,urllib.request
from pathlib import Path

TOOL_DIR=Path(__file__).resolve().parent

def digest(path:Path)->str:
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()

def local_path(root:Path,relative:str,variant:str)->Path:
 candidate=(root/relative).resolve()
 assert candidate.is_relative_to((root/variant).resolve()),f'Asset path must stay under {variant}: {relative}'
 return candidate

def fetch(asset,root,variant):
 start=time.monotonic();dest=local_path(root,asset['path'],variant)
 expected=asset['sha256'];assert len(expected)==64 and set(expected)<=set('0123456789abcdef')
 result={'id':asset['id'],'path':asset['path'],'source_url':asset['url'],'sha256':expected,'bytes':asset['bytes'],'license':asset['license']}
 if dest.is_file() and dest.stat().st_size==asset['bytes'] and digest(dest)==expected:
  result.update({'downloaded':False,'seconds':time.monotonic()-start});return result
 parsed=urllib.parse.urlsplit(asset['url']);assert parsed.scheme=='https' and parsed.netloc and not parsed.username and not parsed.password
 dest.parent.mkdir(parents=True,exist_ok=True)
 for attempt in range(3):
  temporary=None
  try:
   with tempfile.NamedTemporaryFile(prefix=dest.name+'.',suffix='.partial',dir=dest.parent,delete=False) as output:
    temporary=Path(output.name)
    request=urllib.request.Request(asset['url'],headers={'User-Agent':'DreamHouseAssetPreparation/1.0'})
    with urllib.request.urlopen(request,timeout=60) as response:
     while block:=response.read(1024*1024):output.write(block)
   assert temporary.stat().st_size==asset['bytes'],f"Byte-size mismatch for {asset['id']}"
   assert digest(temporary)==expected,f"SHA-256 mismatch for {asset['id']}; source changed or download damaged."
   os.replace(temporary,dest);result.update({'downloaded':True,'attempts':attempt+1,'seconds':time.monotonic()-start});return result
  except (urllib.error.URLError,TimeoutError) as exc:
   print(json.dumps({'asset_id':asset['id'],'url':asset['url'],'attempt':attempt+1,'elapsed_seconds':time.monotonic()-start,'download_error':repr(exc)}),flush=True)
   if isinstance(exc,urllib.error.HTTPError) and exc.code<500 and exc.code not in (408,429):raise
   if attempt==2:raise
   time.sleep(2**attempt)
  finally:
   if temporary and temporary.exists():temporary.unlink()
 raise RuntimeError('Unreachable')

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--variant',required=True,choices=['V1','V2']);parser.add_argument('--root',type=Path,default=TOOL_DIR.parents[1]);parser.add_argument('--lock',type=Path);parser.add_argument('--only',help='Optional comma-separated locked asset IDs');parser.add_argument('--workers',type=int,default=6);parser.add_argument('--download-only',action='store_true');parser.add_argument('--verify-only',action='store_true');args=parser.parse_args()
 root=args.root.resolve();lock_path=args.lock or TOOL_DIR/f'asset_locks_{args.variant}.json';lock=json.loads(lock_path.read_text());assert lock['variant']==args.variant
 assets=lock['assets'];wanted=set(args.only.split(',')) if args.only else None
 if wanted:
  assert wanted<={a['id'] for a in assets},'Unknown requested asset'
  assets=[a for a in assets if a['id'] in wanted]
 assert assets,'Empty asset selection'
 started=time.monotonic();receipt={'variant':args.variant,'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'lock_sha256':digest(lock_path),'assets':[],'status':'RUNNING'}
 if args.verify_only:
  for a in assets:
   p=local_path(root,a['path'],args.variant);assert p.exists() and p.stat().st_size==a['bytes'] and digest(p)==a['sha256'],f"Missing/incorrect original {a['path']}"
   if a.get('decoded_path'):
    out=local_path(root,a['decoded_path'],args.variant);r=json.loads(Path(str(out)+'.conversion.json').read_text());assert r['input_sha256']==a['sha256'] and digest(out)==r['output_sha256'],f"Missing/incorrect decoded {a['decoded_path']}"
  print(json.dumps({'variant':args.variant,'assets':len(assets),'status':'VERIFIED_EXISTING'},indent=2));return
 target=root/args.variant/'assets'/'preparation_receipt.json';target.parent.mkdir(parents=True,exist_ok=True)
 failures=[];results_by_id={}
 with concurrent.futures.ThreadPoolExecutor(max_workers=max(1,min(8,args.workers))) as pool:
  futures={pool.submit(fetch,a,root,args.variant):a for a in assets}
  for future in concurrent.futures.as_completed(futures):
   asset=futures[future]
   try:
    result=future.result();results_by_id[asset['id']]=result;print(json.dumps(result),flush=True)
   except Exception as exc:
    failures.append({'id':asset['id'],'path':asset['path'],'url':asset['url'],'error':repr(exc),'observed_elapsed_seconds':time.monotonic()-started})
   receipt['assets']=[results_by_id[a['id']] for a in assets if a['id'] in results_by_id]
   receipt['failures']=failures;receipt['elapsed_seconds']=time.monotonic()-started
   target.write_text(json.dumps(receipt,indent=2))
 receipt['download_seconds']=time.monotonic()-started
 if failures:
  receipt.update({'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'wall_seconds':time.monotonic()-started,'status':'FAILED_DOWNLOAD'})
  target.write_text(json.dumps(receipt,indent=2))
  raise RuntimeError('Locked asset downloads failed: '+', '.join(f["id"] for f in failures)+'; see '+str(target))
 if not args.download_only:
  decode_started=time.monotonic();groups={}
  for a in assets:
   if not a.get('decoded_path'):continue
   original=local_path(root,a['path'],args.variant);converted=local_path(root,a['decoded_path'],args.variant)
   prior=Path(str(converted)+'.conversion.json')
   if converted.exists() and prior.exists():
    proof=json.loads(prior.read_text())
    if proof['input_sha256']==a['sha256'] and proof['output_sha256']==digest(converted):continue
   assert original.name==converted.name,'Decoder preserves the original filename.'
   groups.setdefault((original.parent,converted.parent),[]).append(original.stem)
  for (src,dst),slugs in groups.items():
   subprocess.run(['node',str(TOOL_DIR/'decode_glb.cjs'),'--input-dir',str(src),'--output-dir',str(dst),'--only',','.join(slugs)],check=True)
  for a,r in zip(assets,receipt['assets']):
   if a.get('decoded_path'):
    out=local_path(root,a['decoded_path'],args.variant);proof=json.loads(Path(str(out)+'.conversion.json').read_text());assert proof['input_sha256']==a['sha256'];assert digest(out)==proof['output_sha256'];r['decoded_path']=a['decoded_path'];r['decoded_sha256']=proof['output_sha256'];r['decoded_bytes']=out.stat().st_size
  receipt['decode_seconds']=time.monotonic()-decode_started
 receipt.update({'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'wall_seconds':time.monotonic()-started,'status':'PREPARED_VERIFIED_ORIGINALS_AND_CONVERSIONS'})
 target.write_text(json.dumps(receipt,indent=2));print(json.dumps({'variant':args.variant,'assets':len(assets),'downloaded':sum(r['downloaded'] for r in receipt['assets']),'wall_seconds':receipt['wall_seconds'],'status':receipt['status']},indent=2))

if __name__=='__main__':main()
