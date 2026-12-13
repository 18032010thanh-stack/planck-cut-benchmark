import os,subprocess,json,sys,concurrent.futures,re,hashlib,shutil
from pathlib import Path
assert os.getenv('GITHUB_ACTIONS')=='true'
def gather(frames,runs):
 dest=Path('src');dest.mkdir(exist_ok=True)
 needed=set(frames)
 for f in frames:
  if 141<=f<=161:needed.add(min(154,f))
 def get(rid):
  p=f'repos/{os.environ["GITHUB_REPOSITORY"]}/actions/runs/{rid}/artifacts?per_page=100'
  return json.loads(subprocess.check_output(['gh','api',p]))['artifacts']
 def load(arg):
  rid,name=arg;folder=Path('imports')/str(rid)/name;folder.mkdir(parents=True,exist_ok=True)
  if not list(folder.glob('*.png')):
   subprocess.run(['gh','run','download',str(rid),'-n',name,'-D',str(folder)],check=True)
  return folder
 queue=[]
 for rid in runs:
  for item in get(rid):
   name=item['name']
   mat=re.match(r'native-(\d+)_(\d+)-(\d+)$',name)
   if mat:
    k,a,b=map(int,mat.groups())
    if any(f in needed for f in range(a,b+1)):queue.append((rid,name))
 byfile={}
 with concurrent.futures.ThreadPoolExecutor(5) as pool:
  for folder in pool.map(load,queue):
   for j in folder.glob('*.json'):
    if j.name.startswith('anchors'):continue
    for record in json.load(open(j)):
     k,f,sha=record[:3]
     if f not in needed:continue
     tag='B' if 'Background' in k else 'C' if (folder/('C%04d.png'%f)).exists() else ''
     loc=tag+'%04d.png'%f
     if tag=='' and not 141<=f<=154:byfile.pop('C%04d.png'%f,None)
     if tag=='C' and not 141<=f<=154:byfile.pop('%04d.png'%f,None)
     byfile[loc]=[folder/loc,record]
 for loc,(p,r) in byfile.items():
  if hashlib.sha256(p.read_bytes()).hexdigest()!=r[2]:raise ValueError(loc)
  if not (dest/loc).exists():os.link(p,dest/loc)
 Path('sources.json').write_text(json.dumps({l:r for l,(p,r) in byfile.items()},indent=1))
 print('Files',len(byfile),flush=True)
 for f in needed:assert any((dest/('%s%04d.png'%(tag,f))).exists() for tag in ('','C')),f
if __name__=='__main__':gather(json.loads(sys.argv[1]),json.load(open('stage/runs.json')))
