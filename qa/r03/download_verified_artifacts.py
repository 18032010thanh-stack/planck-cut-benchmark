"""Materialize connector-provided frame artifacts and verify their provenance.

The JSON argument contains temporary download URLs supplied by the GitHub
connector. URLs are never persisted in the verification report. This script
performs no GitHub mutation, renderer invocation or asset transformation.
"""
import argparse
import concurrent.futures
import hashlib
import json
import re
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

from PIL import Image


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()


def materialize(item,root,plan):
    name=item['name']
    assert re.fullmatch(r'dreamhouse-frames-\d+-V2-\d+-\d+',name),name
    archive=root/'archives'/(name+'.zip');archive.parent.mkdir(parents=True,exist_ok=True)
    expected=item['digest'].removeprefix('sha256:')
    assert re.fullmatch('[a-f0-9]{64}',expected)
    if not archive.exists() or archive.stat().st_size!=item['size_in_bytes'] or sha(archive)!=expected:
        with urllib.request.urlopen(item['download_url'],timeout=60) as response,archive.open('wb') as out:
            while True:
                block=response.read(1048576)
                if not block:break
                out.write(block)
    assert archive.stat().st_size==item['size_in_bytes'] and sha(archive)==expected,'ZIP identity mismatch'
    target=root/name
    with zipfile.ZipFile(archive) as z:
        for f in z.infolist():
            p=PurePosixPath(f.filename)
            assert not p.is_absolute() and '..' not in p.parts and '\\' not in f.filename
            assert ((f.external_attr>>16)&0o170000)!=0o120000,'ZIP contains a symlink'
        assert z.testzip() is None,'ZIP CRC failure'
        z.extractall(target)
    files=list(target.rglob('receipt.json'));assert len(files)==1,files
    receipt=json.loads(files[0].read_text());folder=files[0].parent
    assert receipt['variant']=='V2'
    assert str(receipt['run_id'])==str(plan['run_id'])
    assert receipt['git_sha']==plan['git_sha']
    assert receipt['source_id']==plan['variant_source_ids']['V2']
    job=next(j for j in plan['jobs'] if j['id']==receipt['id'])
    verified=[]
    for entry in receipt['frames']:
        assert entry['frame'] in job['frames']
        p=(folder/entry['path']).resolve();p.relative_to(folder.resolve())
        assert p.stat().st_size==entry['bytes'] and sha(p)==entry['sha256']
        with Image.open(p) as im:
            im.load();assert im.size==(1080,1920),im.size
        verified.append({'frame':entry['frame'],'path':str(p),'sha256':entry['sha256'],'bytes':entry['bytes']})
    expected_auxiliary=({f'hero_plates/frame_{f:04d}.png' for f in range(141,162)}
                        |{'park_plate_0155.png'}
                        |{f'warehouse_plates/frame_{f:04d}.png' for f in range(155,162)})
    verified_auxiliary=[]
    for entry in receipt.get('auxiliary_files',[]):
        assert entry['path'] in expected_auxiliary,'Unexpected auxiliary family'
        p=(folder/entry['path']).resolve();p.relative_to(folder.resolve())
        assert p.stat().st_size==entry['bytes'] and sha(p)==entry['sha256']
        with Image.open(p) as im:
            im.load();assert im.size==(1080,1920),im.size
            if entry['path'].startswith('hero_plates/'):
                assert im.mode=='RGBA','Hero plate must preserve alpha'
                lo,hi=im.getchannel('A').getextrema()
                assert lo==0 and hi>0,'Hero plate needs transparent and visible pixels'
        verified_auxiliary.append({'relative_path':entry['path'],'path':str(p),
                                   'sha256':entry['sha256'],'bytes':entry['bytes']})
    result={'artifact_id':item['id'],'artifact_name':name,'archive_sha256':expected,
            'archive_bytes':archive.stat().st_size,'zip_crc_verified':True,
            'source_id':receipt['source_id'],'commit':receipt['git_sha'],
            'run_id':receipt['run_id'],'job_id':receipt['id'],
            'receipt_status':receipt['status'],'verified_frames':verified,
            'missing_frames':sorted(set(job['frames'])-{r['frame'] for r in verified}),
            'verified_auxiliary':verified_auxiliary,
            'missing_auxiliary':sorted(expected_auxiliary-{r['relative_path'] for r in verified_auxiliary}) if job.get('auxiliary') else [],
            'render_wall_seconds':receipt.get('wall_seconds'),
            'visual_status':'NOT_REVIEWED'}
    (target/'DOWNLOAD_VERIFICATION.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def main():
    p=argparse.ArgumentParser();p.add_argument('--items-json',required=True)
    p.add_argument('--root',required=True);p.add_argument('--plan',required=True);a=p.parse_args()
    items=json.loads(a.items_json);root=Path(a.root).resolve();root.mkdir(parents=True,exist_ok=True)
    plan=json.loads(Path(a.plan).read_text())
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4,len(items))) as pool:
        futures={pool.submit(materialize,item,root,plan):item for item in items}
        for future in concurrent.futures.as_completed(futures):
            try:print(json.dumps(future.result()),flush=True)
            except Exception as exc:
                print(json.dumps({'artifact_id':futures[future]['id'],'verification_error':repr(exc)}),flush=True)
                raise


if __name__=='__main__':main()
