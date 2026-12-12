"""Restore the indexed historical V1 work from private archive parts + Git source.

Download the 13 indexed ZIPs into --parts. Supply a full Git checkout containing
the archive checkpoint and source delta with --github-checkout. This script does
not render or execute Blender/source code. All restored bytes must match SHA256.
"""
import argparse,base64,hashlib,json,os,re,subprocess,urllib.request,zipfile
from pathlib import Path

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        while b:=f.read(1048576):h.update(b)
    return h.hexdigest()

def safe_destination(root,relative):
    p=Path(relative)
    if p.is_absolute() or '..' in p.parts:raise ValueError('Unsafe archive path')
    out=(root/p).resolve();out.relative_to(root.resolve());return out

def main():
    p=argparse.ArgumentParser();p.add_argument('--index',type=Path,required=True)
    p.add_argument('--parts',type=Path,required=True);p.add_argument('--destination',type=Path,required=True)
    p.add_argument('--github-checkout',type=Path);p.add_argument('--fetch-github',action='store_true')
    p.add_argument('--prefix',default='');p.add_argument('--verify-only',action='store_true')
    a=p.parse_args();index=json.loads(a.index.read_text());files=[x for x in index['files'] if x['path'].startswith(a.prefix)]
    needed={x['storage']['part'] for x in files if x['storage']['kind']=='archive_blob'}
    for part in index['parts']:
        if part['name'] not in needed:continue
        path=a.parts/part['name']
        assert path.is_file(),f"Download missing part using its owner-private indexed link: {part['name']}"
        assert path.stat().st_size==part['bytes'] and sha(path)==part['sha256'],f'Part integrity mismatch: {path}'
    if a.verify_only:
        print(json.dumps({'verified_parts':len(needed),'selected_files':len(files),'rendered':False}));return
    git_cache={};handles={};restored=[]
    try:
        for rec in files:
            dest=safe_destination(a.destination,rec['path'])
            if dest.exists():
                assert dest.is_file() and sha(dest)==rec['sha256'],f'Refusing to replace different existing file: {dest}'
                continue
            storage=rec['storage']
            if storage['kind']=='archive_blob':
                assert re.fullmatch('blobs/[0-9a-f]{64}',storage['member'])
                name=storage['part']
                if name not in handles:handles[name]=zipfile.ZipFile(a.parts/name)
                data=handles[name].read(storage['member'])
            else:
                blob=rec['git_blob_sha1'];assert re.fullmatch('[0-9a-f]{40}',blob)
                if blob not in git_cache:
                    data=None
                    if a.github_checkout:
                        r=subprocess.run(['git','-C',str(a.github_checkout),'cat-file','blob',blob],capture_output=True)
                        if r.returncode==0:data=r.stdout
                        elif (a.github_checkout/storage['path']).is_file():data=(a.github_checkout/storage['path']).read_bytes()
                    if data is None and a.fetch_github:
                        headers={'Accept':'application/vnd.github+json','User-Agent':'DreamHouseV1ReadOnlyArchiveRestore'}
                        token=os.environ.get('GITHUB_TOKEN')
                        if token:headers['Authorization']='Bearer '+token
                        with urllib.request.urlopen(urllib.request.Request(storage['api_url'],headers=headers),timeout=60) as r:
                            payload=json.load(r)
                        assert payload['sha']==blob and payload['encoding']=='base64'
                        data=base64.b64decode(payload['content'])
                    assert data is not None,'Provide the published Git checkpoint/source delta checkout; no source renderer is executed.'
                    git_cache[blob]=data
                data=git_cache[blob]
            assert len(data)==rec['bytes'] and hashlib.sha256(data).hexdigest()==rec['sha256'],f'File integrity mismatch: {rec["path"]}'
            dest.parent.mkdir(parents=True,exist_ok=True)
            tmp=dest.with_name(dest.name+'.archive-partial');tmp.write_bytes(data);tmp.replace(dest)
            restored.append(rec['path'])
    finally:
        for z in handles.values():z.close()
    receipt={'restored_files':len(restored),'selected_files':len(files),'all_restored_sha256_verified':True,
             'renderer_executed':False,'visual_approval':False,'scope':'Historical V1, production stopped; active final V2 only.'}
    a.destination.mkdir(parents=True,exist_ok=True)
    (a.destination/'V1_ARCHIVE_RESTORE_RECEIPT.json').write_text(json.dumps(receipt,indent=2))
    print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
