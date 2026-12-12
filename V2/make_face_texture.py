"""Repaint UV texture for the downloaded CC0 casual-walker mesh (no new geometry)."""
from PIL import Image,ImageDraw
from pathlib import Path
P=Path(__file__).parent/'assets'
for who,skin in [('hero',(229,159,131)),('friend',(194,128,73))]:
 im=Image.new('RGB',(4096,1024),skin)
 for j in range(4):
  d=ImageDraw.Draw(im); ox=j*1024
  def poly(p,c):d.polygon([(ox+x,y) for x,y in p],fill=c)
  def line(p,c=(10,7,5),w=24):d.line([(ox+x,y) for x,y in p],fill=c,width=w,joint='curve')
  def el(b,c):d.ellipse((ox+b[0],b[1],ox+b[2],b[3]),fill=c)
  # subtle second skin plane; precise brows and linework painted onto imported UVs.
  poly([(780,0),(1024,0),(1024,1024),(740,1024)],tuple(int(x*.94) for x in skin))
  line([(190,310),(265,280),(374,290)],w=32);line([(620,289),(750,276),(825,310)],w=32)
  if j in (0,2):
   line([(190,410),(280,426),(377,410)],w=29);line([(620,410),(720,426),(825,410)],w=29)
  else:
   el((205,365,373,499),(9,6,5));el((637,365,805,499),(9,6,5));el((250,382,309,433),(255,255,250));el((678,382,737,433),(255,255,250))
  line([(480,475),(455,543),(514,554)],w=12)
  if j==0:
   line([(355,681),(495,664),(642,682)],w=19)
  else:
   el((290,610,730,800),(9,7,6));el((318,620,704,749),(255,255,250));poly([(315,610),(710,610),(690,661),(326,661)],(255,255,250));line([(330,712),(500,733),(692,712)],w=9)
 im.save(P/(who+'_face_paint.png'))
