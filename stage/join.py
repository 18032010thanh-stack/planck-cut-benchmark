"""Joins intervals after verifying the exposure list. Never imports a reference asset."""
import os,sys,json,subprocess,hashlib,shutil,concurrent.futures,re,zipfile
from pathlib import Path
import imageio_ffmpeg as ff
from PIL import Image
assert os.getenv('GITHUB_ACTIONS')=='true'
exe=ff.get_ffmpeg_exe()
runs=json.load(open('join.queue'))
def call(*args):subprocess.run([exe,'-loglevel','error','-y',*args],check=True)
for d in ('source-reels','movie','validation','mattes','clips','preflash'):Path(d).mkdir(exist_ok=True)
def pull(pair):
 k,rid=pair;path=Path('source-reels')/str(k)
 subprocess.run(['gh','run','download',str(rid),'-p','reel-*','-D',path],check=True)
 return path
manifest={}; reels={};timing={};files={}
with concurrent.futures.ThreadPoolExecutor(4) as ex:
 for root in ex.map(pull,enumerate(runs)):
  for src in root.rglob('*.mp4'):
   if src.stem=='test':continue
   start,end=map(int,src.stem.split('-'))
   reels[start]=(end,src)
   rows=[q.split('\t') for q in src.with_suffix('.tsv').read_text().strip().splitlines()]
   assert [int(q[0]) for q in rows]==list(range(start,end+1))
   timing.update({int(q[0]):q for q in rows})
   files.update(json.load(open(src.with_suffix('.json'))))
   for p in src.parent.glob('*.png'):shutil.copy(p,'mattes')
   for p in src.parent.glob('pre*jpg'):shutil.copy(p,'preflash')
expected=1;listing=[]
for a,(b,src) in sorted(reels.items()):
 assert a==expected,(a,expected)
 listing.extend(["file '%s'"%src,'duration %.12f'%((b-a+1)/24)])
 expected=b+1
assert expected==600
Path('validation/frames.tsv').write_text('\n'.join('\t'.join(timing[f]) for f in range(1,600))+'\n')
Path('validation/native.json').write_text(json.dumps(files,indent=1))
assert len(list(Path('mattes').glob('C*.png')))==21
assert len(list(Path('mattes').glob('M*.png')))==7
Path('list.txt').write_text('\n'.join(listing)+'\n')
film='movie/Astra-Stage.mp4'
call('-f','concat','-safe','0','-i','list.txt','-i','stage/mix5/Stereo.wav','-map','0:v','-map','1:a','-c:v','copy','-video_track_timescale','12288','-c:a','aac','-b:a','240k','-movflags','faststart',film)
call('-i',film,'-map','0:v','-f','framemd5','validation/picture.md5')
assert len([r for r in Path('validation/picture.md5').read_text().splitlines() if not r.startswith('#')])==599
# Real time clips, with an extra unflashed close inspection of the fall and impact.
for a,b,title in [(249,366,'Workshop'),(367,475,'Dialogue_Shutter'),(582,599,'High_Five')]:
 call('-ss',str((a-1)/24),'-i',film,'-t',str((b-a+1)/24),'-vf','scale=720:1280','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','faststart','clips/'+title+'.mp4')
call('-framerate','6','-pattern_type','glob','-i','preflash/pre*.jpg','-pix_fmt','yuv420p','-crf','15','-c:v','libx264','clips/Before-Flash-6fps.mp4')
