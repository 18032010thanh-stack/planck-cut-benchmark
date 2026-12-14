"""Download and lock a licensed existing burger; deterministic full coverage."""
import argparse,hashlib,json,os,struct,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FRAMES=3224
COSTS=[(221,65),(357,70),(913,78),(1263,95),(1447,155),(1595,130),(1721,87),(1897,81),(2073,82),(2102,46),(2184,35),(2421,154),(2598,90),(2814,71),(3223,186)]
URL='https://grab3d.com/dl/burger/'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    assert os.environ.get('GITHUB_ACTIONS')=='true'
    for path in (ROOT/'hamburger').glob('*.py'):compile(path.read_bytes(),str(path),'exec')
    for path in (ROOT/'production').rglob('*.py'):compile(path.read_bytes(),str(path),'exec')
    out=ROOT/'burger-input';out.mkdir(exist_ok=True)
    for name in ('manifest.json','LICENSE.txt','burger.glb'):
        subprocess.run(['curl','--proto','=https','--fail','--show-error','--silent','--location','--connect-timeout','15','--max-time','120','--retry','2',URL+name,'-o',str(out/name)],check=True)
    meta=json.loads((out/'manifest.json').read_text());license=(out/'LICENSE.txt').read_text();p=out/'burger.glb'
    assert meta['slug']=='burger' and meta['extras']['license']=='CC0-1.0'
    assert meta['origin']['method']=='procedural' and meta['origin']['ai_content'] is False
    assert 'CC0 1.0' in license and 'No' in license and 'generative AI model produced the geometry or textures directly' in license
    assert p.stat().st_size==meta['files']['glb']['bytes']
    assert sha(p)=='fd987a15ade432d05c07dc54c5861cc0b70fdbae14b13415633b491b86a25555', 'Inspected licensed asset revision changed'
    data=p.read_bytes();magic,version,length=struct.unpack_from('<4sII',data)
    assert magic==b'glTF' and version==2 and length==len(data)
    n,kind=struct.unpack_from('<I4s',data,12);assert kind==b'JSON'
    g=json.loads(data[20:20+n].decode())
    assert g.get('meshes') and g.get('materials') and g.get('images')
    assert all('uri' not in x or x['uri'].startswith('data:') for x in g.get('images',[])+g.get('buffers',[])), 'Asset must be self-contained'
    lock={'sha256':sha(p),'source':URL+'burger.glb','license':'CC0-1.0','manifest_sha256':sha(out/'manifest.json'),
          'license_sha256':sha(out/'LICENSE.txt'),'publisher_origin':meta['origin'],'declared_triangles':meta['triangles'],
          'file_bytes':p.stat().st_size,'glb_meshes':len(g['meshes']),'glb_materials':len(g['materials']),'glb_images':len(g['images'])}
    (out/'asset_lock.json').write_text(json.dumps(lock,indent=2))
    cfg=json.loads((ROOT/'production/pipeline.json').read_text())
    identity={'runtime':cfg['runtime'],'quality':cfg['quality'],'asset_sha256':lock['sha256'],
      'files':{str(x.relative_to(ROOT)):sha(x) for d in ('production','hamburger') for x in sorted((ROOT/d).rglob('*')) if x.is_file() and x.name!='visual_review.json' and x.suffix not in ('.pyc','.log') and '__pycache__' not in x.parts},
      'width':.134,'fps':60,'size':[1080,1920],'film':'hamburger','total':FRAMES}
    key=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()
    encode=cfg['encode'];video_key=hashlib.sha256(json.dumps({'pixel_key':key,'encode':encode},sort_keys=True).encode()).hexdigest()
    costs=[];prev=0
    for end,cost in COSTS:costs.extend([cost]*(end-prev+1));prev=end+1
    assert len(costs)==FRAMES
    batches=[];start=0;cost=0
    for n in range(0,FRAMES,3):
        next_cost=sum(costs[n:n+3])
        if n>start and cost+next_cost>3900:
            batches.append({'id':f'hamburger-{start:06d}-{n-1:06d}','start':start,'end':n-1,'estimated_seconds':cost});start=n;cost=0
        cost+=next_cost
    batches.append({'id':f'hamburger-{start:06d}-{FRAMES-1:06d}','start':start,'end':FRAMES-1,'estimated_seconds':cost})
    assert [f for r in batches for f in range(r['start'],r['end']+1)]==list(range(FRAMES))
    assert all((r['end']-r['start']+1)%3==0 for r in batches[:-1])
    # A technical preflight alone is not permission to spend 92 runners.
    # Only a recorded review of actual native images for this exact pixel
    # key can unlock full production. The review file itself is not pixel input.
    gate_path=ROOT/'hamburger/visual_review.json'
    gate=json.loads(gate_path.read_text()) if gate_path.exists() else {}
    approved=(gate.get('status')=='PASS_STYLE_PREFLIGHT' and gate.get('pixel_key')==key
              and gate.get('asset_sha256')==lock['sha256']
              and isinstance(gate.get('preflight_artifact_id'),int) and gate['preflight_artifact_id']>0
              and set(gate.get('reviewed_frames',[]))>={0,59,158,222,317,318,432,800,1264,1543,2074,2185,2422,2859,3072}
              and gate.get('compared_both_original_films') is True)
    plan={'schema':'planck-hamburger-candidate/1','stage':'full_native_candidate' if approved else 'visual_preflight','commit':os.environ['GITHUB_SHA'],
      'run_id':os.environ['GITHUB_RUN_ID'],'pixel_key':key,'video_key':video_key,'identity':identity,
      'asset':lock,'config':{'fps':60,'size':[1080,1920],'encode':encode,'films':{'hamburger':{'total_frames':FRAMES}},'quality':cfg['quality']},
      'visual_approved':False,'style_preflight_approved':approved,'style_review':gate if approved else None,
      'batches':sorted(batches,key=lambda r:(-r['estimated_seconds'],r['id']))}
    (out/'plan.json').write_text(json.dumps(plan,indent=2))
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'],'a') as f:
            print('matrix='+json.dumps({'include':plan['batches']},separators=(',',':')),file=f)
            print('approved='+str(approved).lower(),file=f)
    print(json.dumps({'asset':lock,'frame_count':FRAMES,'jobs':len(batches),'pixel_key':key}))
if __name__=='__main__':main()
