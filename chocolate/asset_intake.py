"""Targeted EP04 asset intake: original Quaternius chocolate, never AI imagery."""
import hashlib,json,struct,subprocess
from pathlib import Path
OUT=Path('chocolate-input')
URL='https://mint.gg/examples/library-imports/low-poly-chocolate-bar.glb'
MODEL='https://mint.gg/free-3d-models/low-poly-chocolate-bar'
AUTHOR='https://quaternius.com/packs/ultimatefood.html'
FAQ='https://quaternius.com/faq.html'
def fetch(url,dest):
    subprocess.run(['curl','--fail','--location','--silent','--show-error','--proto','=https','--connect-timeout','15','--max-time','120','--retry','2',url,'-o',str(dest)],check=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    OUT.mkdir(exist_ok=True)
    for name,url in [('model.html',MODEL),('author.html',AUTHOR),('author-faq.html',FAQ),('chocolate.glb',URL)]:fetch(url,OUT/name)
    model=(OUT/'model.html').read_text(errors='replace').lower()
    author=(OUT/'author.html').read_text(errors='replace').lower()
    faq=(OUT/'author-faq.html').read_text(errors='replace').lower()
    assert 'cc0' in model and 'quaternius' in model and 'cc0' in author and 'ultimate food' in author
    assert 'handmade' in faq or 'hand-made' in faq
    p=OUT/'chocolate.glb';data=p.read_bytes()
    assert sha(p)=='0c6f8e18a6c5f6704ae8f8e52855d9c97eff1cf11c8889a979c4fdec341f3e0f','Verified CC0 asset changed'
    magic,version,length=struct.unpack_from('<4sII',data)
    assert magic==b'glTF' and version==2 and length==len(data)
    size,kind=struct.unpack_from('<I4s',data,12);assert kind==b'JSON'
    doc=json.loads(data[20:20+size])
    assert len(doc['meshes'])==1 and len(doc.get('materials',[]))==1
    assert not doc.get('animations')
    assert all('uri' not in x or x['uri'].startswith('data:') for x in doc.get('images',[])+doc.get('buffers',[]))
    tris=0
    for mesh in doc['meshes']:
        for prim in mesh['primitives']:
            assert prim.get('mode',4)==4
            a=doc['accessors'][prim.get('indices',prim['attributes']['POSITION'])]
            tris+=a['count']//3
    assert tris==436,('Published asset geometry changed',tris)
    lock={'source':URL,'model_page':MODEL,'author_page':AUTHOR,'author_faq':FAQ,
          'author':'Quaternius','license':'CC0-1.0','declared_origin':'Handmade Blender model from Ultimate Food Pack',
          'sha256':sha(p),'triangles':tris,'bytes':len(data),
          'evidence_sha256':{name:sha(OUT/name) for name in ('model.html','author.html','author-faq.html')},
          'native_scene_validated':False}
    (OUT/'asset_lock.json').write_text(json.dumps(lock,indent=2))
    print(json.dumps(lock),flush=True)
if __name__=='__main__':main()
