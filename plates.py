import os,sys,subprocess,json,hashlib,bpy
from pathlib import Path
assert os.getenv('GITHUB_ACTIONS')
paths=json.load(open('MANIFEST.json'))
sets=[[7,24,36,40,43,46],[60,69,72,75,79,100],[135,175,181,182,183,184],[185,188,191,194,255],[263,270,277,283,288],[294,299,304,309,313],[318,322,326,330,334],[220],[336,339,343,349,355,361,366],[395,423],[440,443,446,451,456,461,470],[489,516,540,555],[574,588]]
out=Path('out');out.mkdir(exist_ok=True)
seen=set()
for f in sets[int(sys.argv[1])]:
 k,v=next((k,v) for k,v in paths.items() if v['frames'][0]<=f<=v['frames'][1])
 aid=v['pack']
 local=Path('environments')/v['file']
 if not local.is_file() and not Path(str(aid)).exists():
  os.environ['PACK']=subprocess.check_output(['gh','api',f'repos/{os.environ["GITHUB_REPOSITORY"]}/actions/artifacts/{aid}','--jq','.name'],text=True).strip()
  subprocess.run(['gh','run','download',str(v['run']),'--name',os.environ['PACK'],'--dir',str(aid)],check=True)
 if k not in seen:
  file=local if local.is_file() else next(Path(str(aid)).rglob(v['file']))
  assert hashlib.sha256(file.read_bytes()).hexdigest()==v['sha']
  bpy.ops.wm.open_mainfile(filepath=str(file.resolve()),load_ui=False,use_scripts=False)
  s=bpy.context.scene;assert not any('art_actor_id' in ob for ob in s.objects)
  s.cycles.samples=9;s.cycles.use_denoising=True;s.render.resolution_percentage=100
  s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
  s.render.use_persistent_data=True
  seen.add(k)
 s.frame_set(f);bpy.context.view_layer.update()
 s.render.filepath=str((out/('%04d.png'%f)).resolve());bpy.ops.render.render(write_still=True)
 print(k,f,'verified',v['sha'],flush=True)
