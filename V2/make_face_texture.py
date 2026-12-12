"""Author a UV material repaint for the downloaded CC0 casual-walker head.
This is a texture edit of an existing model; no source frame, AI image or new mesh is used.
"""
from PIL import Image,ImageDraw
from pathlib import Path
P=Path(__file__).parent/'assets'
for who,skin in [('hero',(232,165,141)),('friend',(195,137,85))]:
 im=Image.new('RGB',(4096,1024),skin)
 for j in range(4):
  d=ImageDraw.Draw(im);ox=j*1024
  def poly(p,c):d.polygon([(ox+x,y) for x,y in p],fill=c)
  def line(p,c=(12,8,5),w=22):d.line([(ox+x,y) for x,y in p],fill=c,width=w,joint='curve')
  def el(b,c):d.ellipse((ox+b[0],b[1],ox+b[2],b[3]),fill=c)
  def arc(b,a,z,w=24):d.arc((ox+b[0],b[1],ox+b[2],b[3]),a,z,fill=(10,6,4),width=w)
  poly([(805,0),(1024,0),(1024,1024),(775,1024)],tuple(int(x*.93) for x in skin))
  if j==0:
   line([(170,315),(235,275),(335,268)],w=32);line([(630,268),(728,285),(826,338)],w=32)
  else:
   arc((178,260,365,370),188,337,33);arc((640,260,827,370),202,352,33)
  if j in (0,2):
   arc((172,320,376,463),0,180,27);arc((630,320,834,463),0,180,27)
  else:
   el((205,345,367,515),(12,8,5));el((638,345,800,515),(12,8,5));el((248,363,306,422),(255,255,250));el((676,363,734,422),(255,255,250))
  line([(480,459),(466,535),(513,548)],tuple(int(x*.55) for x in skin),w=11)
  mouth=(ox+290,603,ox+741,772)
  d.rounded_rectangle(mouth,radius=65,fill=(12,7,4))
  d.rounded_rectangle((ox+312,626,ox+718,746),radius=42,fill=(255,255,246))
  arc((316,631,711,735),0,180,10)
 im.save(P/(who+'_face_paint.png'))
