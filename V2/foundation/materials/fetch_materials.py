"""Download exact official Poly Haven CC0 maps, with byte/hash verification."""
from pathlib import Path
import json, urllib.request, hashlib, concurrent.futures, datetime

ROOT=Path(__file__).resolve().parent
ASSETS=['concrete_wall_008','concrete_floor_02','rubble','damaged_concrete_floor_03']

def main():
    jobs=[]
    for asset in ASSETS:
        data=json.loads((ROOT/'research'/f'{asset}_files.json').read_text())
        for channel in ['Diffuse','nor_gl','Rough','Displacement']:
            spec=data[channel]['2k']['jpg']
            jobs.append((asset,channel,spec))
    def download(job):
        asset,channel,spec=job;dest=ROOT/'maps'/asset/Path(spec['url']).name
        dest.parent.mkdir(parents=True,exist_ok=True)
        valid=lambda b:len(b)==spec['size'] and hashlib.md5(b).hexdigest()==spec['md5']
        raw=dest.read_bytes() if dest.exists() else b''
        if not valid(raw):
            raw=urllib.request.urlopen(spec['url'],timeout=45).read()
            if not valid(raw):raise ValueError('Official manifest mismatch: '+str(dest))
            dest.write_bytes(raw)
        return {'asset':asset,'channel':channel,'path':str(dest.relative_to(ROOT)),
                'url':spec['url'],'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
                'official_md5':spec['md5'],'license':'CC0-1.0',
                'asset_page':'https://polyhaven.com/a/'+asset,
                'license_page':'https://polyhaven.com/license',
                'visual_status':'MAP_DOWNLOADED_REQUIRES_RENDER_COMPARISON'}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(download,jobs))
    result={'generated_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'source':'official Poly Haven API file manifest; asset maps only, no website preview images',
            'records':rows}
    (ROOT/'MATERIAL_SOURCE_MANIFEST.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'files':len(rows),'total_bytes':sum(r['bytes'] for r in rows),'all_manifest_checks_passed':True}))

if __name__=='__main__':main()
