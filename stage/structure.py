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
 if not abs(u-l)+1e-7<d.length<u+l-1e-7:
  raise ValueError(('unreachable limb; repair action binding, never stretch',tuple(a),tuple(b),d.length,u,l))
 if n.length<.00001:n=t.orthogonal()
 k=(u*u-l*l+d.length_squared)/(2*max(.0001,d.length))
 return a+t*k+n.normalized()*sqrt(max(0,u*u-k*k))
def support_surface(point,name='V2 foundation floor',clearance=0):
 """Contact an explicitly named physical support, excluding FX/actor ray hits."""
 if any(s in name.lower() for s in ('dust','smoke','volume','actor','astra.')):
  raise ValueError(('non-physical support role',name))
 p=V(point);q,hit=surface(name,p+Z*2,p-Z*2,include_hidden=True)
 if q is None:raise ValueError(('support not found',name,tuple(p)))
 return q+Z*clearance,hit
def projected_debris_support(x,y):
 """Bind a drawn sole pixel to an upward physical debris surface on its camera ray.

 FX and generic scene ray hits are excluded. A missing valid surface is returned
 as missing evidence, never replaced with an unrelated nearest point.
 """
 prefixes=('V2 photographed splinter','V2 continuous layered','V2 dense layered','V2 tangled rotted','V2 foundation floor')
 D=(m.cast(x,y,1)-m.eye).normalized();hits=[]
 for q in m.scene.objects:
  if q.type!='MESH' or q.hide_render or not q.name.startswith(prefixes):continue
  inv=q.matrix_world.inverted_safe();ok,co,no,index=q.ray_cast(inv@m.eye,(inv.to_3x3()@D).normalized())
  if not ok:continue
  normal=(inv.to_3x3().transposed()@no).normalized()
  if normal.z<.30:continue
  point=q.matrix_world@co;hits.append(((point-m.eye).length,point,q.name,normal))
 if not hits:return None,None,None
 _,point,name,normal=min(hits,key=lambda h:h[0]);return point,name,normal
def surface(name,origin,target,include_hidden=False):
 # Intersect the evaluated object or its entire linked hierarchy, never its projected bounding box.
 o=m.scene.objects[name];D=(target-origin).normalized();h=[]
 for q in [o,*o.children_recursive]:
  if q.type!='MESH' or (q.hide_render and not include_hidden):continue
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
# Authored garment widths in the existing 520-art-units/metre convention.
# The rear view exposes a small white heel; front views expose the shoe top.
_SWEEP_GARMENT_PROFILES = {
    'front': (58, 54, 54, 108),
    'rear': (54, 51, 51, 28),
    'far_front': (56, 51, 52, 80),
    'threequarter': (62, 60, 62, 70),
}


def _sweep_leg_xy(point):
    return V(m.screen(point))


def _sweep_leg_normal(a, b):
    delta=b-a
    return V((-delta.y, delta.x)).normalized()


def _sweep_leg_pair(point):
    return f'{point.x:.6f} {point.y:.6f}'


def draw_sweep_leg(hip, knee, ankle, sole, scale, profile, index):
    """One contour follows both solved leg segments; no drawn knee seam."""
    view=profile.split('.')[1]
    wh,wk,wc,cuff_height=_SWEEP_GARMENT_PROFILES[view]
    h,k,a,f=map(_sweep_leg_xy,(hip,knee,ankle,sole))
    up=(a-f).normalized()
    angle=math.atan2(up.x,-up.y)
    # The rounded shoes are drawn behind the trouser hem. Their lowest outline
    # remains at the original sole guide, including the four-unit half stroke.
    ink.push(f.x,f.y,angle,scale,scale)
    if view=='rear':
        ink.p('M-53 -43 Q0 -38 51 -44 L58 -20 Q54 -5 18 -4 L-32 -5 Q-60 -7 -58 -23Z','e1e2dc',8)
    elif view=='threequarter':
        ink.p('M-58 -96 Q-9 -90 47 -99 L62 -55 Q72 -28 39 -10 Q1 -4 -43 -8 Q-83 -13 -83 -35 Q-80 -59 -58 -96Z','e1e2dc',8)
        ink.p('M-58 -90 Q-50 -69 -59 -47 Q-68 -23 -37 -11 Q-78 -15 -77 -35 Q-76 -59 -58 -90Z','b8b9b5')
    else:
        ink.push(0,0,0,1,cuff_height/108)
        ink.p('M-50 -116 Q-7 -105 47 -117 L56 -63 Q63 -31 27 -7 Q3 -4 -20 -7 Q-53 -12 -59 -48Z','e1e2dc',8)
        ink.p('M-47 -108 L-32 -105 Q-43 -70 -32 -40 Q-25 -18 -8 -8 Q-48 -14 -53 -48Z','b8b9b5')
        ink.pop()
    ink.pop()

    cuff=f+up*cuff_height*scale
    n0=_sweep_leg_normal(h,k);n1=_sweep_leg_normal(k,cuff)
    middle=n0+n1
    nk=middle.normalized() if middle.length>1e-6 else n1
    # The far/near side retains the existing painted order and body surface.
    width_factor=.94 if index==0 else 1.
    wh,wk,wc=[w*scale*width_factor for w in (wh,wk,wc)]
    hl,hr=h+n0*wh,h-n0*wh
    kl,kr=k+nk*wk,k-nk*wk
    cl,cr=cuff+n1*wc,cuff-n1*wc
    # Round only the knee corner; a single outline avoids the old capsule seam.
    left_in=hl.lerp(kl,.72);left_out=kl.lerp(cl,.30)
    right_in=cr.lerp(kr,.70);right_out=kr.lerp(hr,.28)
    hem=cuff-up*7*scale
    path=(f'M{_sweep_leg_pair(hl)} L{_sweep_leg_pair(left_in)} Q{_sweep_leg_pair(kl)} {_sweep_leg_pair(left_out)} '
          f'L{_sweep_leg_pair(cl)} Q{_sweep_leg_pair(hem)} {_sweep_leg_pair(cr)} L{_sweep_leg_pair(right_in)} '
          f'Q{_sweep_leg_pair(kr)} {_sweep_leg_pair(right_out)} L{_sweep_leg_pair(hr)} Z')
    ink.p(path,'767577' if index==0 else '676668',7*scale)



def world_pose(f,notes,label,objectname,hip,chest,feet,grips,direction=1,look='side',bend=0,mode='grip',support='V2 foundation floor',force=-Z,elbows=None,knees=None,neck=None,free=False,pose_joints=None,hand_modes=None,expression='mad',neck_axis=None,binding=None,contact_hands=(0,1),foot_frames=None,foot_profile='standard',arm_order='standard'):
 # In metres. Solve a shoulder girdle in the frontal or turned plane, two-link elbows,
 # an ankle offset from the sole and knees biased to the force direction.
 ax=X if look!='side' else (Y*.94+X*.34).normalized()
 d=direction;shadow=True;P=m.screen
 facecenter=chest+V((.048*d if look=='side' else 0,0,.265)) if neck is None else neck
 H=[hip+ax*t*.093 for t in (-1,1)]
 A=[chest+ax*t*.148 for t in (-1,1)]
 ankles=[p+(V(foot_frames[i]['up']).normalized() if foot_frames else Z)*.077 for i,p in enumerate(feet)]
 if pose_joints is not None:
  H=[V(pose_joints['hip'+str(i)]) for i in range(2)]
  A=[V(pose_joints['shoulder'+str(i)]) for i in range(2)]
  ankles=[V(pose_joints['ankle'+str(i)]) for i in range(2)]
  K1=[V(pose_joints['knee'+str(i)]) for i in range(2)]
  W=[V(pose_joints['wrist'+str(i)]) for i in range(2)]
  E=[V(pose_joints['elbow'+str(i)]) for i in range(2)]
 else:
  K1=knees or [joint(h,b,.451,.442,X*.83*d+Y*(-.31+i*.63)) for i,(h,b) in enumerate(zip(H,ankles))]
  W=[g-(g-a).normalized()*.061 for g,a in zip(grips,A)]
  E=elbows or [joint(a,w,.333,.318,V(((-1+i*2)*.62,-.22,-1 if mode!='hook' else .22))) for i,(a,w) in enumerate(zip(A,W))]
 J={'pelvis':hip,'chest':chest,'head':facecenter}
 for i in range(2):
  for nm,t in [('shoulder',A),('elbow',E),('wrist',W),('palm',grips),('hip',H),('knee',K1),('ankle',ankles),('sole',feet)]:J[nm+str(i)]=t[i]
 memo(notes,f,label,objectname,[grips[i] for i in contact_hands],force,support,J)
 errors=[]
 for i in range(2):
  errors += [abs((A[i]-E[i]).length-.333),abs((E[i]-W[i]).length-.318),abs((H[i]-K1[i]).length-.451),abs((K1[i]-ankles[i]).length-.442)]
 notes[-1]['anatomy']={'max_limb_error_m':max(errors),'status':'GEOMETRY_PASS' if max(errors)<.001 else 'GEOMETRY_FAIL'}
 if binding is not None:notes[-1]['motion_binding']=binding
 s=1/(m.depth(chest)*m.unit*520)
 cel=m.Cel(f,label,m.depth(hip))
 for pt in [hip,chest,facecenter,*K1,*feet,*E,*grips]:cel.mark(pt,115*s)
 if contact_hands:
  # Contact depth follows semantic hand roles, not a brittle exact action label.
  # This also applies to reused broom, wall, self/head and beam grips.
  for i in contact_hands:
   wrist,cp=W[i],grips[i]
   for q in (wrist,cp,cp+(cp-wrist)*.73):
    cel.zones.append((*P(q),m.depth(q)-.030,0))
 def bar(a,b,ra,rb,c):
  x=P(a);y=P(b)
  if math.dist(x,y)<.1:return
  taper(x,y,s*(ra+5),s*(rb+5),ink.K)
  taper(x,y,s*ra,s*rb,c)
 def drawleg(i):
  if foot_profile.startswith('s12_sweep_soft.'):
   draw_sweep_leg(H[i],K1[i],ankles[i],feet[i],s,foot_profile,i)
   return
  color='767577' if not i else '676668'
  bar(H[i],K1[i],47,39,color)
  bar(K1[i],ankles[i],38,32,color)
  x,y=P(K1[i]);el(x,y,s*37,s*36,color)
  x,y=P(feet[i])
  angle=0;flip=d
  if foot_frames:
   projected_up=V(P(feet[i]+V(foot_frames[i]['up'])))-V((x,y))
   projected_forward=V(P(feet[i]+V(foot_frames[i]['forward'])))-V((x,y))
   angle=atan2(projected_up.x,-projected_up.y)
   flip=1 if projected_forward.dot(V((cos(angle),sin(angle))))>=0 else -1
  # Named drawing proportions; the ankle and rigid foot axes still come from
  # the structural pose. Default preserves all previously rendered artwork.
  width,height=(1.45,1.12) if foot_profile=='hero_broad_sole' else (1,1)
  push(x,y,angle,flip*s*width,s*height)
  p('M-33 -52 Q-8 -48 25 -56 L46 -34 Q83 -27 72 -6 Q49 1 -30 -3 Q-43 -16 -33 -52Z','e8e6dd',5)
  p('M-34 -16 Q30 -9 72 -20 M37 -39 L24 -27 M47 -33 L35 -23',None,3,'6c6868')
  pop()
 def drawarm(i):
  handmode=hand_modes[i] if hand_modes else mode
  c=L if not i else R
  bar(A[i],E[i],37,32,c);bar(E[i],W[i],32,27,c)
  x,y=P(E[i]);el(x,y,s*30,s*30,c)
  x,y=P(W[i]);u,t=P(grips[i]);angle=atan2(u-x,y-t)
  push(x,y,angle,(1 if i else -1)*s,s)
  p('M-29 10 L-29 -5 27 -6 28 10Z',B,4)
  if handmode in ('press','open'):
   p('M-21 0 L-26 -34 -22 -56 Q-18 -69 -12 -63 L-8 -41 -5 -70 Q-2 -78 5 -70 L9 -41 12 -63 Q20 -68 21 -52 L23 -33 Q38 -49 40 -40 Q37 -19 19 0Z',SK,4)
  elif handmode=='temple':
   p('M-21 3 L-27 -28 -23 -51 Q-21 -61 -15 -56 L-11 -38 -8 -64 Q-4 -72 2 -65 L5 -38 9 -60 Q15 -67 20 -58 L21 -33 25 -48 Q32 -52 34 -41 L29 -13 17 3Z',SK,4)
   p('M-12 -37 L-8 -18 M4 -38 L6 -18 M20 -31 L18 -12',None,2.5)
  elif handmode=='loose':
   p('M-23 2 Q-27 -10 -22 -29 Q-18 -39 -12 -34 L-8 -25 0 -38 Q7 -41 12 -33 L19 -27 Q28 -28 29 -19 L23 -7 15 3Z',SK,4)
   p('M-14 -29 L-9 -16 M0 -33 L4 -19 M15 -27 L16 -15',None,2.4)
  elif handmode=='hook':
   p('M-22 3 L-27 -22 Q-28 -40 -18 -46 L-7 -50 18 -48 Q31 -44 30 -31 L23 -17 17 -20 19 -35 6 -36 1 -20 -5 2Z',SK,4)
   p('M-16 -36 L-15 -21 M-5 -39 L-6 -23 M6 -36 L4 -20',None,2.4)
  else:
   p('M-23 0 Q-32 -12 -28 -29 Q-25 -52 -14 -46 L-6 -52 4 -49 Q14 -56 20 -45 Q33 -43 29 -27 L18 -3Z',SK,4)
   p('M-13 -45 L-10 -28 M3 -47 L4 -28 M17 -44 L15 -32 M-24 -19 Q-4 -33 10 -18 L3 -12 -12 -15',None,2.8)
  pop()
 for i in (1,0):drawleg(i)
 drawarm(1)
 if arm_order=='behind_torso':drawarm(0)
 elif arm_order!='standard':raise ValueError(('unknown arm draw order',arm_order))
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
 up=V(neck_axis).normalized() if neck_axis is not None else Z
 bar(chest+up*.061,facecenter-up*.068,31,38,SK if look!='back' else R)
 push(*P(facecenter),bend,d*s,s)
 if look=='side':prof(False,0,expression)
 else:ink.face('back' if look=='back' else expression,.04,.28,0,0,0)
 pop()
 if arm_order=='standard':drawarm(0)
 cel.done()
