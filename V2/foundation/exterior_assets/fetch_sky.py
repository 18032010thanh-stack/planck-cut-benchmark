"""Fetch the two pinned original CC0 sky files for source-only GitHub builds."""
from pathlib import Path
import hashlib,json,urllib.request,time

BASE=Path(__file__).resolve().parent/'sky'

def main():
    manifest=json.loads((BASE/'SKY_SOURCE_MANIFEST.json').read_text());records=[]
    for row in manifest['records']:
        path=BASE/row['path'];start=time.monotonic()
        valid=lambda b:len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'] and hashlib.md5(b).hexdigest()==row['md5']
        data=path.read_bytes() if path.exists() else b''
        cached=valid(data)
        if not cached:
            with urllib.request.urlopen(row['url'],timeout=60)as response:data=response.read()
            assert valid(data),'Sky source integrity mismatch: '+row['path']
            path.parent.mkdir(parents=True,exist_ok=True);temporary=path.with_name(path.name+'.partial');temporary.write_bytes(data);temporary.replace(path)
        records.append({'path':str(path),'sha256':row['sha256'],'bytes':len(data),'cache_hit':cached,'seconds':time.monotonic()-start})
    from PIL import Image
    import PIL
    for row in manifest.get('derivatives',[]):
        path=BASE/row['path'];source=BASE/row['source_path']
        assert hashlib.sha256(source.read_bytes()).hexdigest()==row['source_sha256']
        cached=path.exists() and path.stat().st_size==row['bytes'] and hashlib.sha256(path.read_bytes()).hexdigest()==row['sha256']
        if not cached:
            assert PIL.__version__==row['pillow_version'],'Use the pinned Pillow version for byte-identical derivative generation'
            im=Image.open(source).convert('RGB').resize(tuple(row['resolution']),Image.Resampling.LANCZOS)
            im.save(path,format='JPEG',quality=95,subsampling=0,optimize=False,progressive=False)
            assert path.stat().st_size==row['bytes'] and hashlib.sha256(path.read_bytes()).hexdigest()==row['sha256'],'Sky derivative mismatch'
        records.append({'path':str(path),'sha256':row['sha256'],'bytes':path.stat().st_size,'cache_hit':cached,'derivative':True})
    print(json.dumps({'source':'official Poly Haven original HDRI and supplied tonemapped asset','license':'CC0-1.0','records':records},indent=2))
if __name__=='__main__':main()
