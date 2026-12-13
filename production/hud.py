"""Editable native Blender typography and overlay geometry."""
import bpy,math
from pathlib import Path
from common import emission,mesh
ROOT=Path(__file__).parent

def linear(c):return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4

def color(hexstr):
 h=hexstr.lstrip('#');return tuple(linear(int(h[i:i+2],16)/255) for i in (0,2,4))

class HUD:
 def __init__(self,camera):
  self.camera=camera;self.objects={};self.texts={};self.materials={};self.d=.18
  self.fonts={}
  for weight in [500,800,900]:
   p=ROOT/'fonts'/f'Montserrat-{weight}.ttf'
   self.fonts[weight]=bpy.data.fonts.load(str(p)) if p.exists() else bpy.data.fonts.get('Bfont')
  self.add('counter','0',.5,.0883,132,900)
  self.add('cuts','C U T S',.5,.15547,30,800,'#ff625c')
  self.add('question','HOW MANY CUTS UNTIL',.5,.218,46,900)
  self.add('question2','THE PLANCK LENGTH?',.5,.26302,45,900,'#ffcd53')
  self.add('label','A WATERMELON',.5,.7276,47,900)
  self.add('size','32.0 cm',.5,.7800,64,900,'#ff625c')
  self.add('size_word','S I Z E',.5,.8214,19,800)
  self.add('watermark','@NeonBounceHQ',.5,.8633,30,500,'#b0b0b0')
  self.add('final_title','THE PLANCK LENGTH',.5,.3326,56,900,'#ffffff')
  self.add('final_scale','1.6 × 10⁻³⁵ m',.5,.398,90,900,'#ffd25a')
  self.add('final_explain','the smallest length that makes sense\nin physics',.5,.476,29,500)
  self.add('final_count','342 CUTS',.5,.57917,89,900,'#ffffff')
  self.add('final_no','you can’t cut any further',.5,.63984,39,500,'#c9bcff')
 def material(self,h):
  if h not in self.materials:self.materials[h]=emission('HUD_'+h,color(h))
  return self.materials[h]
 def screen_dims(self):
  w=self.camera.data.sensor_width/self.camera.data.lens*self.d
  return w,w*1920/1080
 def add(self,key,body,x,y,px,weight=800,col='#ffffff'):
  d=bpy.data.curves.new('HUD_'+key,'FONT');d.body=body;d.font=self.fonts[weight];d.align_x='CENTER';d.align_y='CENTER';d.resolution_u=8;d.space_line=1.15
  ob=bpy.data.objects.new('HUD_'+key,d);bpy.context.collection.objects.link(ob);ob.parent=self.camera;d.materials.append(self.material(col))
  shadow=d.copy();shadow.materials.clear();shadow.materials.append(self.material('#171318'));so=bpy.data.objects.new('HUD_'+key+'_shadow',shadow);bpy.context.collection.objects.link(so);so.parent=self.camera
  self.texts[key]={'object':ob,'shadow':so,'x':x,'y':y,'px':px,'color':col};self.position(key)
 def position(self,key):
  r=self.texts[key];w,h=self.screen_dims();ob=r['object'];so=r['shadow'];ob.location=((r['x']-.5)*w,(.5-r['y'])*h,-self.d);so.location=(ob.location.x+w*2/1080,ob.location.y-h*4/1920,-self.d-.00002)
  # Font capheight at point-size1 is .72 of em in Montserrat.
  em=r['px']/1920*h/.715;ob.data.size=em;so.data.size=em
  bpy.context.view_layer.update()
  if ob.dimensions.x>w*.94:
   f=w*.94/ob.dimensions.x;ob.scale.x=f;so.scale.x=f
  else:ob.scale.x=so.scale.x=1
 def set(self,key,body=None,col=None,visible=True):
  r=self.texts[key]
  if body is not None:r['object'].data.body=body;r['shadow'].data.body=body
  if col is not None:r['object'].data.materials[0]=self.material(col)
  r['object'].hide_render=not visible;r['shadow'].hide_render=not visible;self.position(key)
 def update(self,t,count,label,size,color='#ff625c',film='watermelon',final_start=48):
  final=t>=final_start
  for k in ['counter','cuts','label','size','size_word']:self.set(k,visible=not final)
  self.set('counter',str(count),visible=not final)
  self.set('cuts',col=color,visible=not final)
  self.texts['label']['y']=.70833 if '\n' in label else .7276
  self.set('label',label,visible=not final)
  self.set('size',size,col=color,visible=not final)
  self.set('question',visible=t<2.85 and not(film=='strawberry' and t<2/60))
  self.set('question2',visible=t<2.85 and not(film=='strawberry' and t<2/60))
  self.set('watermark',visible=True)
  self.set('final_title',visible=t>=final_start+.45)
  self.set('final_scale',visible=t>=final_start+.7)
  self.set('final_explain',visible=t>=final_start+1.2)
  self.set('final_count',('333' if film=='strawberry' else '342')+' CUTS',visible=t>=final_start+2.05)
  self.set('final_no',visible=t>=final_start+2.6)
