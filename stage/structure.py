import meshink as m, bpy, math,json
from mathutils import Vector as V,Matrix
from ink import *
import ink
from figure import prof,palm
X=V((1,0,0));Y=V((0,1,0));Z=V((0,0,1))
def mat(name,rgb):
 material=bpy.data.materials.get(name)
 if not material:
  material=bpy.data.materials.new(name);material.use_nodes=True
  material.node_tree.nodes.get('Principled BSDF').inputs[0].default_value=(*rgb,1)
 return material
def prop(f,name,base,tip,width,color,box=None):
 a=V(base);b=V(tip)
 import bmesh
 mesh=bpy.data.meshes.new(name)
 bm=bmesh.new()
 if box:bmesh.ops.create_cube(bm,size=1)
 else:bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=14,radius1=width,radius2=width,depth=(b-a).length)
 bm.to_mesh(mesh);bm.free()
 o=bpy.data.objects.new(name,mesh);m.scene.collection.objects.link(o)
 o.location=(a+b)*.5
 if box:o.scale=box
 else:o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()
 o.name='Astra.%04d.%s'%(f,name)
 o.data.materials.append(mat('Stage '+name,color));m.held(o,f)
 return o
def pin(f,name,loc):
 o=bpy.data.objects.new('Anchor.%04d.%s'%(f,name),None);m.scene.collection.objects.link(o)
 o.location=loc;o.empty_display_type='CROSS' if False else 'PLAIN_AXES';o.empty_display_size=.05;o.hide_render=True;o.hide_viewport=True
 return o
def v(p):return [round(x,6) for x in p]
def memo(notes,f,action,target,contacts,force,stance,J):
 notes.append(dict(frame=f,action=action,scene=m.scene.name,camera=m.C.name,cam_xyz=v(m.eye),target=target,support=stance,force=v(force),contact=[v(x) for x in contacts],depth=[round(m.depth(x),6) for x in contacts],joints={k:v(q) for k,q in J.items()}))
 for i,pnt in enumerate(contacts):pin(f,action+str(i),pnt)
def joint(a,b,u,l,hint):
 d=b-a;t=d.normalized();n=hint-t*hint.dot(t)
 if n.length<.00001:n=t.orthogonal()
 k=(u*u-l*l+d.length_squared)/(2*max(.0001,d.length))
 return a+t*k+n.normalized()*sqrt(max(0,u*u-k*k))
def surface(name,origin,target):
 # Intersect the evaluated object or its entire linked hierarchy, never its projected bounding box.
 o=m.scene.objects[name];D=(target-origin).normalized();h=[]
 for q in [o,*o.children_recursive]:
  if q.type!='MESH' or q.hide_render:continue
  inv=q.matrix_world.inverted_safe()
  ok,co,no,index=q.ray_cast(inv@origin,(inv.to_3x3()@D).normalized())
  if ok:
   p=q.matrix_world@co
   h.append(((p-origin).length,p,q.name))
 if h:return min(h,key=lambda a:a[0])[1:]
 return None,None
def nearest(name,pt):
 o=m.scene.objects[name];h=[]
 for q in [o,*o.children_recursive]:
  if q.type!='MESH' or q.hide_render:continue
  ok,co,no,index=q.closest_point_on_mesh(q.matrix_world.inverted_safe()@pt)
  if ok:
   p=q.matrix_world@co;h.append(((p-pt).length,p,q.name))
 if h:return min(h,key=lambda a:a[0])[1:]
 raise ValueError((name,m.scene.frame_current))
def world_pose(f,notes,label,objectname,hip,chest,feet,grips,direction=1,look='side',bend=0,mode='grip',support='V2 foundation floor',force=-Z,elbows=None,knees=None,neck=None,free=False):
 # In metres. Solve a shoulder girdle in the frontal or turned plane, two-link elbows,
 # an ankle offset from the sole and knees biased to the force direction.
 ax=X if look!='side' else (Y*.94+X*.34).normalized()
 d=direction;shadow=True;P=m.screen
 facecenter=chest+V((.048*d if look=='side' else 0,0,.265)) if neck is None else neck
 H=[hip+ax*t*.093 for t in (-1,1)]
 A=[chest+ax*t*.148 for t in (-1,1)]
 B=[p+Z*.077 for p in feet]
 K1=knees or [joint(h,b,.451,.442,X*.83*d+Y*(-.31+i*.63)) for i,(h,b) in enumerate(zip(H,B))]
 W=[g-(g-a).normalized()*.061 for g,a in zip(grips,A)]
 E=elbows or [joint(a,w,.333,.318,V(((-1+i*2)*.62,-.22,-1 if mode!='hook' else .22))) for i,(a,w) in enumerate(zip(A,W))]
 J={'pelvis':hip,'chest':chest,'head':facecenter}
 for i in range(2):
  for nm,t in [('shoulder',A),('elbow',E),('wrist',W),('palm',grips),('hip',H),('knee',K1),('ankle',B),('sole',feet)]:J[nm+str(i)]=t[i]
 memo(notes,f,label,objectname,grips,force,support,J)
 s=1/(m.depth(chest)*m.unit*520)
 cel=m.Cel(f,label,m.depth(hip))
 for pt in [hip,chest,facecenter,*K1,*feet,*E,*grips]:cel.mark(pt,115*s)
 if label=='broom stroke' or mode=='press':
  # Finger pads curl around the near half of a 42 mm shaft.
  for wrist,cp in zip(W,grips):
   for q in (wrist,cp,cp+(cp-wrist)*.73):
    cel.zones.append((*P(q),m.depth(q)-.030,0))
 def bar(a,b,ra,rb,c):
  x=P(a);y=P(b)
  if math.dist(x,y)<.1:return
  taper(x,y,s*(ra+5),s*(rb+5),ink.K)
  taper(x,y,s*ra,s*rb,c)
 def drawleg(i):
  color='767577' if not i else '676668'
  bar(H[i],K1[i],47,39,color)
  bar(K1[i],B[i],38,32,color)
  x,y=P(K1[i]);el(x,y,s*37,s*36,color)
  x,y=P(feet[i])
  push(x,y,0,d*s,s)
  p('M-33 -52 Q-8 -48 25 -56 L46 -34 Q83 -27 72 -6 Q49 1 -30 -3 Q-43 -16 -33 -52Z','e8e6dd',5)
  p('M-34 -16 Q30 -9 72 -20 M37 -39 L24 -27 M47 -33 L35 -23',None,3,'6c6868')
  pop()
 def drawarm(i):
  c=L if not i else R
  bar(A[i],E[i],37,32,c);bar(E[i],W[i],32,27,c)
  x,y=P(E[i]);el(x,y,s*30,s*30,c)
  x,y=P(W[i]);u,t=P(grips[i]);angle=atan2(u-x,y-t)
  push(x,y,angle,(1 if i else -1)*s,s)
  p('M-29 10 L-29 -5 27 -6 28 10Z',B,4)
  if mode=='press':
   p('M-21 0 L-26 -34 -22 -56 Q-18 -69 -12 -63 L-8 -41 -5 -70 Q-2 -78 5 -70 L9 -41 12 -63 Q20 -68 21 -52 L23 -33 Q38 -49 40 -40 Q37 -19 19 0Z',SK,4)
  else:
   p('M-23 0 Q-32 -12 -28 -29 Q-25 -52 -14 -46 L-6 -52 4 -49 Q14 -56 20 -45 Q33 -43 29 -27 L18 -3Z',SK,4)
   p('M-13 -45 L-10 -28 M3 -47 L4 -28 M17 -44 L15 -32 M-24 -19 Q-4 -33 10 -18 L3 -12 -12 -15',None,2.8)
  pop()
 for i in (1,0):drawleg(i)
 drawarm(1)
 a,b=P(hip),P(chest);theta=atan2(b[0]-a[0],a[1]-b[1]);height=math.dist(a,b)/s
 push(*a,theta,s,s)
 w=79 if look=='side' else 95
 p(f'M{-w} -5 L{-w-5} {-height+25} Q{-w-5} {-height-50} 0 {-height-42} Q{w+5} {-height-42} {w+4} {-height+13} L{w} 13 Q0 55 {-w} 13Z',R,8)
 p(f'M{-w+4} 0 L{-w} {-height+23} L-29 {-height-17} Q-10 -113 -36 23Z',L)
 p('M-46 5 Q-20 -12 -6 -51 L-11 -14Z',B)
 push(0,-height)
 p('M-85 -20 Q-112 -78 -44 -91 L68 -70 79 -31 Q13 35 -39 31Z',L,6)
 if look=='back':p('M-75 -26 Q4 16 69 -34 Q44 37 0 58 Q-62 28 -75 -26Z',R,5)
 pop();pop()
 bar(chest+Z*.061,facecenter-Z*.068,31,38,SK if look!='back' else R)
 push(*P(facecenter),bend,d*s,s)
 if look=='side':prof(False,0,'mad')
 else:ink.face('back' if look=='back' else 'mad',.04,.28,0,0,0)
 pop();drawarm(0);cel.done()
