"""Astra: path construction only, native triangles projected through the active Blender camera.
No image surface, pixels or screen compositing. Depth is measured along the optical axis.
"""
import sys,os,json,math
from pathlib import Path
sys.path.insert(0,os.getcwd())
import bpy,numpy as np,ink,figure
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
from shapely.geometry import LineString,Polygon
from shapely import get_parts
import mapbox_earcut
import cairocffi as cr
def camera(sc):
 global scene,C,M,T,eye,unit
 scene=sc;C=sc.camera;M=C.matrix_world.normalized();T=M.inverted();eye=M.translation.copy()
 unit=C.data.sensor_height/C.data.lens/960
def screen(p):
 a=T@Vector(p);return 270-a.x/a.z/unit,480+a.y/a.z/unit
def depth(p):return -(T@Vector(p)).z
def cast(x,y,z):return M@Vector(((x-270)*z*unit,(480-y)*z*unit,-z))
def ground(x,y,h=0):
 ray=cast(x,y,1)-eye
 return eye+ray*((h-eye.z)/ray.z)
def held(o,fr):
 for f,h in [(fr-1,True),(fr,False),(fr+1,True)]:
  o.hide_render=h;o.hide_viewport=h
  for k in ('hide_render','hide_viewport'):o.keyframe_insert(k,frame=f)
def material(hex):
 name='Astra.Carbon.'+hex
 if name in bpy.data.materials:return bpy.data.materials[name]
 c=ink.col(hex)
 m=bpy.data.materials.new(name);m.diffuse_color=c;m.use_nodes=True
 nt=m.node_tree;nt.nodes.clear()
 e=nt.nodes.new('ShaderNodeEmission')
 e.inputs[0].default_value=[pow((.055+.92*x+.033)/1.055,2.4) for x in c[:3]]+[1]
 nt.links.new(e.outputs[0],nt.nodes.new('ShaderNodeOutputMaterial').inputs[0])
 return m
class Cel:
 def __init__(self,fr,name,z,group=None):
  self.fr=fr;self.name=name;self.z=float(z);self.group=group
  self.vertices=[];self.faces=[];self.colors=[];self.indices=[];self.n=0;self.zones=[]
  # Only store the parametric path. All fill/stroke geometry is evaluated by Blender.
  ink.ctx=cr.Context(cr.RecordingSurface(cr.CONTENT_COLOR_ALPHA,None));ink.ctx.set_tolerance(.22)
  ink.paint=self.record
 def mark(self,point,radius=28):
  x,y=screen(point);self.zones.append((x,y,depth(point),radius))
 def record(self,c,w,k):
  ctx=ink.ctx
  m=ctx.get_matrix();coords=[]
  r=math.hypot(*m.transform_distance(1,0))*w/2
  def add(close):
   if len(coords)<2:return
   if c and len(c)==6 and len(coords)>=3:
    poly=Polygon(coords)
    self.insert(poly if poly.is_valid else poly.buffer(0),c)
   if w:
    line=LineString(coords+[coords[0]] if close else coords)
    self.insert(line.buffer(max(.22,r),quad_segs=4),k)
  for code,v in ctx.copy_path_flat():
   if code in (0,3):add(code==3);coords=[]
   if code in (0,1):coords.append(m.transform_point(*v))
  add(False);ctx.new_path()
 def insert(self,g,color):
  self.n+=1
  if color not in self.colors:self.colors.append(color)
  mid=self.colors.index(color)
  for poly in get_parts(g):
   if poly.is_empty or poly.area<.0003:continue
   a=[np.asarray(q.coords)[:-1] for q in [poly.exterior,*poly.interiors]]
   pts=np.concatenate(a)
   tri=mapbox_earcut.triangulate_float64(pts,np.cumsum([len(i) for i in a],dtype=np.uint32)).reshape((-1,3))
   if not len(tri):continue
   self.faces.extend((tri+len(self.vertices)).tolist());self.indices.extend([mid]*len(tri))
   self.vertices.extend((x,y,self.n) for x,y in pts.tolist())
 def done(self,shadow=True):
  if not self.vertices:return
  a=np.asarray(self.vertices);x,y,n=a.T
  z=np.full(len(x),self.z)
  for u,v,d,r in self.zones:
   q=np.clip(1-(np.hypot(x-u,y-v)-r*.39)/(.61*r),0,1)
   z=z+(d-z)*(q*q*(3-2*q))
  z*=1-0.000009*n
  pts=np.stack([(x-270)*z*unit,(480-y)*z*unit,-z],axis=1)
  mesh=bpy.data.meshes.new(self.name)
  mesh.from_pydata(pts.tolist(),[],self.faces)
  for c in self.colors:mesh.materials.append(material(c))
  mesh.polygons.foreach_set('material_index',np.array(self.indices,dtype=np.int32));mesh.update()
  o=bpy.data.objects.new('Astra.%04d.%s'%(self.fr,self.name),mesh)
  (self.group or scene.collection).objects.link(o);o.matrix_world=M.copy()
  o.visible_diffuse=False;o.visible_glossy=True;o.visible_transmission=True;o.visible_shadow=shadow
  o.pass_index=5;o['drawing']=self.name;o['exposure']=self.fr;o['support_depth']=self.z
  held(o,self.fr)
  return o
