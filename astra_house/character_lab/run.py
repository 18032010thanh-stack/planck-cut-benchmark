from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np, subprocess,json,sys,hashlib
from masks import P
out=Path('out');out.mkdir(exist_ok=True)
def render(i):
 s=Path(f'input/F{i:04}.svg').read_text()
 assert 'M-51 243' in s and s.count('<g ')==1
 p=out/f'F{i:04}.svg'
 p.write_text(s[:s.index('<path')]+Path('rear.svg').read_text()+'</g></svg>')
 subprocess.run(['inkscape',str(p),'--export-filename='+str(p.with_suffix('.png'))],check=True)
for i in range(36,54):render(i)
m=Image.new('1',(270,480));ImageDraw.Draw(m).polygon(P[1],1);m.save(out/'reference-proxy.png');m=np.array(m)
a=Image.open(out/'F0045.png').convert('RGBA')
a.getchannel('A').save(out/'character-alpha.png')
v=np.array(a.resize((270,480)))[:,:,3]>127
stats={}
for part,y,z in [('all',0,480),('head',0,330),('shoulders',330,375),('torso',375,434),('lower',434,480)]:
 x,t=m[y:z],v[y:z];stats[part]=round(float((x&t).sum()/(x|t).sum()),4)
print(stats);(out/'proxy.json').write_text(json.dumps(stats,indent=2))
d=np.zeros((480,270,3),np.uint8);d[m]=[255,160,50];d[v]=[40,190,255];d[m&v]=220
Image.fromarray(d).save(out/'delta.png')
if len(sys.argv)>1:
 bg=Image.open(sys.argv[1]).convert('RGBA');assert bg.size==a.size
 Image.alpha_composite(bg,a).convert('RGB').save(out/'composite.png')
if len(sys.argv)>2:
 f=sys.argv[2];info=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-of','json',f]))['streams'][0]
 from fractions import Fraction
 if (info['width'],info['height'],Fraction(info['avg_frame_rate']))!=(1080,1920,24) or int(info.get('nb_frames',0))!=599:raise ValueError('Check source format and timing')
 subprocess.run(['ffmpeg','-loglevel','error','-y','-i',f,'-vf','select=eq(n\\,44)','-frames:v','1',str(out/'candidate45.png')],check=True)
 print('Verify source identity and trace candidate45 manually before HD approval',hashlib.sha256(Path(f).read_bytes()).hexdigest())
