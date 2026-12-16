from pathlib import Path as D
from PIL import Image,ImageDraw,ImageFont
import numpy as np, subprocess,json,re
from scipy.ndimage import binary_erosion
metrics={}
sheet=Image.new('RGB',(1200,1210),'#182331');d=ImageDraw.Draw(sheet)
for j,title in enumerate(['Gốc HD','R02','R03','Sai lệch R03']):d.text((30+300*j,10),title,font=ImageFont.truetype('DejaVuSans.ttf',24),fill='white')
for f,y,w,transform,points in [(45,1040,440,'',[(55,85),(75,56),(145,26),(249,25),(289,77),(280,173),(288,184),(279,236),(233,264),(233,285),(281,276),(299,284),(326,330),(392,355),(395,383),(378,420),(363,430),(313,444),(312,693),(345,863),(345,880),(104,880),(90,690),(87,550),(80,503),(62,443),(37,400),(31,362),(42,318),(80,285),(108,274),(140,277),(140,264),(90,251),(58,146)]),(41,920,520,'translate(-28 10) scale(1.1)',[(10,55),(23,33),(63,22),(116,18),(140,45),(136,95),(140,103),(137,133),(113,148),(113,156),(134,157),(134,166),(148,168),(204,207),(206,223),(196,246),(159,246),(158,390),(171,500),(39,500),(35,309),(20,249),(6,224),(3,201),(5,176),(17,166),(43,153),(62,153),(62,149),(32,139),(11,82)])]:
 p=D('rear.svg').read_text()
 if f==41:p=re.sub('<g id="hand".*?</g>','',p)
 svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920"><g transform="translate(0 {y}) {transform}">{p}</g></svg>'
 D(f'{f}.svg').write_text(svg)
 subprocess.run(['inkscape',f'{f}.svg',f'--export-filename={f}.png'],check=True,stderr=subprocess.DEVNULL)
 m=Image.new('1',(1080,1920));k=2 if f==41 else 1
 ImageDraw.Draw(m).polygon([(a*k,y+b*k) for a,b in points],1);m.save(f'manual{f}.png');m=np.array(m)
 ims=[Image.open(f'ref{f}.png').convert('RGB')]
 for path in [f'../out/F{f:04}.png',f'{f}.png']:
  a=Image.open(path).convert('RGBA');b=Image.new('RGB',a.size,'#ebe7df');b.paste(a,mask=a.getchannel('A'));ims.append(b);v=np.array(a.getchannel('A'))>=128
  stats={}
  cuts=[0,330,375,434,480] if f==45 else [0,306,355,430,480]
  for part,s,e in [('all',0,480),*zip(['head','arm','torso','lower'],cuts,cuts[1:])]:
   u,t=m[s*4:e*4],v[s*4:e*4];stats[part]=round(float((u&t).sum()/(u|t).sum()),4)
  metrics[path]=stats
 if f==45:Image.alpha_composite(Image.open('../clean45.png').convert('RGBA'),a).save('Composite45.png')
 z=np.zeros((1920,1080,3),np.uint8);z[m]=[255,166,46];z[v]=[39,196,248];z[m&v]=205;ims.append(Image.fromarray(z))
 for j,b in enumerate(ims):sheet.paste(b.crop((0,y,w,1920)).resize((280,560)),(10+300*j,50 if f==45 else 625))
sheet.save('Astra-HD.png');print(metrics);D('metrics.json').write_text(json.dumps(metrics,indent=2))
