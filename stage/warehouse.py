from structure import *
from figure import kneel
import figure
import structure as structure_module
from motion_master.drawing_views import scoped_work_head
from pathlib import Path
from motion_master.action_templates import sample_action,solve_pose,placed,rotated,projected_joint_pole,LENGTHS,bind_endgrip_broom,fixed_segment_end_on_ray
_contracts=json.loads((Path(__file__).parents[1]/'motion_master/reference_contracts.json').read_text())['contracts']
_frame_contract={f:c for c in _contracts for f in range(c['frame_range'][0],c['frame_range'][1]+1)}
def exposure(f):return _frame_contract[f]
def on_floor(xy):return support_surface(m.ground(*xy))[0]
def bind_grips(pose,target,indices=None):
 """Physical contact retarget; unreachable results are errors, never limb stretching."""
 indices=pose['contact_hands'] if indices is None else indices
 pose['grips']=[tuple(nearest(target,V(p))[0]) if i in indices else p for i,p in enumerate(pose['grips'])]
 pose['contact_targets']={str(i):target for i in indices}
 return pose
def left_wall_target(pose):
 candidates=[]
 for o in m.scene.objects:
  if o.type=='MESH' and not o.hide_render and 'left wall' in o.name.lower():
   point,_=nearest(o.name,V(pose['grips'][0]));candidates.append(((point-V(pose['grips'][0])).length,o.name))
 if not candidates:raise ValueError(('active physical left wall missing',m.scene.frame_current))
 return min(candidates)[1]
def visible_wall_contact(xy):
 """Contact the first real wall/pier face on the measured camera ray.

 The earlier nearest-left-wall binding could put a palm behind an intervening
 pilaster. This owns only a hand target, never camera, actor depth or geometry.
 """
 candidates=[];ray=m.cast(*xy,1)
 for o in m.scene.objects:
  if o.type!='MESH' or o.hide_render:continue
  if not any(t in o.name.lower() for t in ('wall','pilaster','pier')):continue
  point,mesh=surface(o.name,m.eye,ray)
  if point is not None:candidates.append(((point-m.eye).length,point,mesh))
 if not candidates:raise ValueError(('measured wall contact has no physical face',m.scene.frame_current,xy))
 _,point,mesh=min(candidates,key=lambda x:x[0])
 return point,mesh
def broom_head(f,t):
 """One rigid rail view plus individually flexible, fixed-length bristle bundles."""
 brush=V(t['brush']);socket=V(t['socket']);yaw=t.get('head_yaw_rad',.70)
 along=X*cos(yaw)+Y*sin(yaw);across=-X*sin(yaw)+Y*cos(yaw)
 width=t['head_width_m'];h=t['bristle_height_m'];center=brush+along*.055
 railcenter=center+Z*(h+.020)
 rail=prop(f,'floor broom rounded wood rail',railcenter,railcenter,0,(.17,.115,.065),(1,1,1))
 rail.data.transform(Matrix.Diagonal((width,.075,.055,1)))
 rail.rotation_euler.z=yaw
 bevel=rail.modifiers.new('wood edge radius','BEVEL');bevel.width=.008;bevel.segments=2
 rail.data.materials[0].node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.88
 prefixes=('V2 photographed splinter','V2 continuous layered','V2 dense layered','V2 tangled rotted','V2 foundation floor')
 candidates=[]
 for ob in m.scene.objects:
  if ob.type!='MESH' or ob.hide_render or not ob.name.startswith(prefixes):continue
  bb=[ob.matrix_world@V(v) for v in ob.bound_box]
  if max(v.x for v in bb)<center.x-.29 or min(v.x for v in bb)>center.x+.29 or max(v.y for v in bb)<center.y-.29 or min(v.y for v in bb)>center.y+.29:continue
  candidates.append(ob)
 def below(tip,start):
  hits=[];origin=V((tip.x,tip.y,start.z+.005))
  for ob in candidates:
   inv=ob.matrix_world.inverted_safe();hit,co,no,index=ob.ray_cast(inv@origin,(inv.to_3x3()@(-Z)).normalized())
   if not hit:continue
   pt=ob.matrix_world@co;normal=(inv.to_3x3().transposed()@no).normalized()
   if normal.z<.30:continue
   hits.append((pt.z,pt,ob.name))
  return max(hits,key=lambda v:v[0])[1:] if hits else (None,None)
 vertices=[];faces=[];materials=[];evidence=[]
 def bundle(start,rest_tip,radius,shade,anchor=False):
  end=rest_tip.copy();surface_pt,obj=below(rest_tip,start)
  compression=0.
  if surface_pt is not None and surface_pt.z>end.z:
   compression=surface_pt.z-end.z
   end.z=surface_pt.z
   # An outside-crop floor rest tip can meet higher active debris. The
   # fixed-length fiber bends onto that actual surface; the shaft, socket
   # and both hand contacts never move. Evidence records the corrected tip.
  length=(rest_tip-start).length;delta=end-start
  if delta.length<length*.5:raise ValueError(('bristle fold exceeds authored60deg bend range; repair head placement',f,compression,obj))
  if delta.length>length+1e-6:raise ValueError(('bristle would stretch',f,length,delta.length))
  bend=across-delta.normalized()*across.dot(delta.normalized())
  if bend.length<1e-8:bend=along
  bend.normalize();bow=sqrt(max(0.,length*length/4-delta.length_squared/4))
  mid=(start+end)*.5+bend*bow
  path=[start,mid,end];indices=[]
  for j,pt in enumerate(path):
   tangent=(path[min(j+1,2)]-path[max(j-1,0)]).normalized();a=along-tangent*along.dot(tangent)
   if a.length<1e-7:a=across
   a.normalize();b=tangent.cross(a).normalized();r=radius*(.82 if j==0 else 1 if j==1 else .73)
   ring=[]
   for k in range(5):ring.append(len(vertices));vertices.append(tuple(pt+(a*cos(k*tau/5)+b*sin(k*tau/5))*r))
   indices.append(ring)
  faces.append(tuple(reversed(indices[0])));materials.append(shade)
  for j in range(2):
   for k in range(5):faces.append((indices[j][k],indices[j][(k+1)%5],indices[j+1][(k+1)%5],indices[j+1][k]));materials.append(shade)
  faces.append(tuple(indices[-1]));materials.append(shade)
  evidence.append({'tip':v(end),'rest_tip':v(rest_tip),'surface':obj if compression>0 or (surface_pt is not None and abs(surface_pt.z-end.z)<.002) else None,'compression_m':compression,'two_segment_length_error_m':abs((mid-start).length+(end-mid).length-length),'anchor_fiber':anchor,'bend_angle_rad':math.acos(min(1.,delta.length/length))})
 for row in range(3):
  for col in range(23):
   u=(col-11)/22*width*.94;vrow=(row-1)*.022
   start=center+along*u+across*vrow+Z*(h-.006)
   # Fan and a deterministic uneven lower edge give separate fibers, not a
   # painted rectangular slab. Rest lengths and yaw repeat during source holds.
   fringe=.004*(1+((col*7+row*5)%4))
   tip=center+along*(u*1.11)+across*(vrow*1.18)+Z*fringe
   bundle(start,tip,.0048+(col%3)*.0007,(col+row)%3)
 # The original bound brush point is an actual interior fiber tip, retained
 # exactly; it is never replaced by a memo somewhere near the new mesh.
 bundle(socket-Z*.006,brush,.0049,1,anchor=True)
 mesh=bpy.data.meshes.new('floor broom separate bristle bundles');mesh.from_pydata(vertices,[],faces);mesh.update()
 ob=bpy.data.objects.new('Astra.%04d.floor broom flexible bristles'%f,mesh);m.scene.collection.objects.link(ob)
 for k,color in enumerate(((.025,.017,.010),(.034,.023,.014),(.043,.030,.018))):
  material=mat('Stage floor broom bristle fiber '+str(k),color);material.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.94;mesh.materials.append(material)
 for polygon,index in zip(mesh.polygons,materials):polygon.material_index=index
 m.held(ob,f)
 tips=[m.screen(V(row['tip'])) for row in evidence]
 return {'profile':'house_sweep_broom.brush_view.v03','rail_yaw_rad':yaw,'rail_endpoints_540x960':[list(m.screen(railcenter-along*width/2)),list(m.screen(railcenter+along*width/2))],'socket':v(socket),'brush_anchor':v(brush),'bundle_count':len(evidence),'max_compression_m':max(row['compression_m'] for row in evidence),'max_fiber_length_error_m':max(row['two_segment_length_error_m'] for row in evidence),'tip_screen_bounds':[list(map(min,zip(*tips))),list(map(max,zip(*tips)))],'fiber_contacts':evidence,'actual_anchor_tip':next(row['tip'] for row in evidence if row['anchor_fiber']),'actual_anchor_surface':next(row['surface'] for row in evidence if row['anchor_fiber']),'status':'GEOMETRY_ONLY_NATIVE_FIBER_APPEARANCE_PENDING'}
def overhead_broom_head(f,t):
 """One physically backed flat brush, with a dark working face and gray rear.

 The source-visible front/back appearance is produced by actual face normals,
 never by frame-switched colors. The fixed head size and mounting transform are
 A+B construction inference; the shaft, palm contacts and source holds remain
 owned by the action binding. No environment depth bypass or source pixels.
 """
 from mathutils import Euler
 socket=V(t['socket']);shaft_axis=(socket-V(t['top'])).normalized()
 across=V(t['head_cross_axis']);depth_axis=shaft_axis.cross(across).normalized()
 base_rotation=Matrix((across,depth_axis,shaft_axis)).transposed()
 angles=t['head_mount_rotation_degrees']
 rotation=base_rotation@Euler(tuple(math.radians(a) for a in angles),'XYZ').to_matrix()
 head_across,head_depth,head_up=[rotation.col[i].copy() for i in range(3)]
 width=t['head_width_m'];height=t['head_face_height_m'];depth=t['head_depth_m']
 origin=socket+shaft_axis*t['head_mount_neck_m']
 low=-height*t['head_anchor_fraction'];high=low+height;backing_thickness=.014
 # A small real mount joins the fixed shaft socket to the rear of the panel.
 mount=origin+head_depth*(-depth*.5+backing_thickness)
 prop(f,'overhead brush angled mount',socket,mount,.012,(.035,.030,.024))
 center=origin+head_up*((low+high)*.5)+head_depth*(-depth*.5+backing_thickness*.5)
 board=prop(f,'overhead broom backed panel',center,center,0,(.36,.345,.31),(width,backing_thickness,height))
 board.rotation_euler=rotation.to_euler()
 palette=[mat('Stage backed brush weathered gray rear',(.36,.345,.31)),
          mat('Stage backed brush dark working face',(.018,.013,.009)),
          mat('Stage backed brush worn edge',(.045,.032,.021))]
 board.data.materials.clear()
 for material in palette:
  node=material.node_tree.nodes.get('Principled BSDF');node.inputs['Roughness'].default_value=.92
  if 'Specular IOR Level' in node.inputs:node.inputs['Specular IOR Level'].default_value=.15
  board.data.materials.append(material)
 for polygon in board.data.polygons:
  polygon.material_index=0 if polygon.normal.y<-.5 else 1 if polygon.normal.y>.5 else 2
 bevel=board.modifiers.new('worn backing corners','BEVEL');bevel.width=.003;bevel.segments=2
 # Short, dense fiber bundles grow from the backing's actual working surface.
 # The physical opaque backing closes gaps; no painted or camera-plane mask.
 vertices=[];faces=[];materials=[];tips=[]
 for row in range(21):
  for col in range(19):
   x=((col-9)/18+(0.18 if row%2 else -.18)/18)*width*.90
   z=low+height*(.05+.90*row/20)
   start=origin+head_across*x+head_up*z+head_depth*(-depth*.5+backing_thickness-.001)
   tip=start+head_depth*(t['bristle_height_m']-.002*((col*7+row*5)%3))
   tip+=head_across*((col%3-1)*.001)+head_up*((row%3-1)*.001)
   direction=(tip-start).normalized();a=head_across-direction*head_across.dot(direction);a.normalize();b=direction.cross(a).normalized()
   radius=.006+(col%3)*.0005;first=len(vertices)
   for point,r in ((start,radius*.82),(tip,radius)):
    for k in range(5):vertices.append(tuple(point+(a*cos(k*tau/5)+b*sin(k*tau/5))*r))
   faces.append(tuple(first+i for i in reversed(range(5))));materials.append((row+col)%3)
   faces.append(tuple(first+5+i for i in range(5)));materials.append((row+col)%3)
   for k in range(5):faces.append((first+k,first+(k+1)%5,first+5+(k+1)%5,first+5+k));materials.append((row+col)%3)
   tips.append(tip)
 mesh=bpy.data.meshes.new('backed flat brush physical bristle bundles');mesh.from_pydata(vertices,[],faces);mesh.update()
 ob=bpy.data.objects.new('Astra.%04d.overhead broom bristles'%f,mesh);m.scene.collection.objects.link(ob)
 for k,color in enumerate(((.014,.010,.006),(.018,.013,.008),(.023,.017,.011))):
  material=mat('Stage backed brush dark fiber '+str(k),color);node=material.node_tree.nodes.get('Principled BSDF');node.inputs['Roughness'].default_value=.96
  if 'Specular IOR Level' in node.inputs:node.inputs['Specular IOR Level'].default_value=.1
  mesh.materials.append(material)
 for polygon,index in zip(mesh.polygons,materials):polygon.material_index=index
 m.held(ob,f)
 # This is an actual point on the new head. External load remains unproved.
 t['brush']=v(max(tips,key=lambda point:head_up.dot(point-origin)))
 pixels=[m.screen(p) for p in tips]
 return {'profile':t['profile'],'head_appearance_profile':t['head_appearance_profile'],
  'head_dimensions_m':[width,height,depth],'fiber_length_m':t['bristle_height_m'],
  'fixed_shaft_length_m':t['shaft_length_m'],'rigid_head_axes':[v(head_across),v(head_depth),v(head_up)],
  'head_mount_neck_m':t['head_mount_neck_m'],'head_mount_origin':v(origin),
  'head_mount_rotation_degrees':list(angles),'fiber_count':len(tips),
  'front_back_materials':'physical dark bristle face + weathered gray backing rear; no per-frame color switch',
  'tip_screen_bounds':[list(map(min,zip(*pixels))),list(map(max,zip(*pixels)))],
  'actual_brush_top_world':list(t['brush']),
  'physical_environment_contact':'UNPROVEN; no ceiling/vine load asserted',
  'status':'GEOMETRY_ONLY_NATIVE_APPEARANCE_PENDING'}

def draw_broom(f,pose):
 t=pose['tool'];top=V(t['top']);brush=V(t['brush'])
 if t.get('profile')=='house_overhead_broom.endgrip.v04':
  if not t['visible']:return 'actor.free_raised_hand; source tool not visible'
  socket=V(t['socket']);shaft=prop(f,'end-grip ash handle',top,socket,.018,(.25,.19,.105))
  pose['tool_head_evidence']=overhead_broom_head(f,t)
  return shaft.name
 if t.get('profile')=='house_sweep_broom.v02':
  socket=V(t['socket']);shaft=prop(f,'dark ash floor handle',top,socket,.018,(.15,.14,.10))
  pose['tool_head_evidence']=broom_head(f,t)
  return shaft.name
 axis=(brush-top).normalized()
 shaft=prop(f,'ash handle',top,brush-axis*.055,.021,(.43,.235,.067))
 for name,offset,rgb,size in [('broom shoe',.105,(.145,.075,.04),(.39,.085,.06)),('broom bristles',.045,(.25,.18,.11),(.37,.08,.09))]:
  point=brush-axis*offset;o=prop(f,name,point,point,0,rgb,size)
  o.rotation_euler.y=atan2(axis.x,axis.z)
 return shaft.name
def sweep_grasp_joints(p):
 view=p['sweep_grasp_view']
 if min(m.depth(V(p['chest']))-m.depth(V(g)) for g in p['grips'])<.03:raise ValueError('source-visible front grasp lies behind torso')
 base=dict(p);old_axis=V(p.get('shoulder_axis') or (1,0,0)).normalized();C=V(p['chest'])
 base['grips']=[tuple(C+old_axis*(i*2-1)*.148-V((0,0,.42))) for i in range(2)]
 J=solve_pose(base)
 right=V((m.M[0][0],m.M[1][0],0)).normalized();away=V((m.M[0][2],m.M[1][2],0)).normalized()
 axis=(right*view['camera_axis'][0]+away*view['camera_axis'][1]).normalized();report=[]
 for i,xy in enumerate(view['wrist_pixels']):
  A=C+axis*(i*2-1)*.148;P=V(p['grips'][i]);ray=m.cast(*xy,1)-m.eye;off=m.eye-P
  aa=ray.dot(ray);bb=2*ray.dot(off);cc=off.dot(off)-.061**2;disc=bb*bb-4*aa*cc
  if disc<0:raise ValueError(('measured wrist ray unreachable from fixed palm',i,disc))
  choices=[]
  for z in ((-bb-math.sqrt(disc))/(2*aa),(-bb+math.sqrt(disc))/(2*aa)):
   W=m.cast(*xy,z)
   try:fit=projected_joint_pole(A,W,.333,.318,view['elbow_pixels'][i],m.screen,p['elbow_hints'][i],angle_limit=math.pi)
   except ValueError:continue
   E=V(fit['joint']);choices.append((fit['residual_px'],W,E,fit))
  if not choices:raise ValueError(('measured view has no fixed-arm wrist solution',i))
  _,W,E,fit=min(choices,key=lambda row:row[0])
  if fit['residual_px']>8:raise ValueError(('source grasp joint fit exceeds bounded view',i,fit['residual_px']))
  for name,v in (('shoulder',A),('wrist',W),('elbow',E),('palm',P)):J[name+str(i)]=tuple(v)
  report.append({'index':i,'shoulder_pixel':list(m.screen(A)),'wrist_pixel':list(m.screen(W)),'elbow_pixel':list(m.screen(E)),'elbow_residual_px':fit['residual_px'],'palm_length_error_m':abs((P-W).length-.061),'pole':fit['pole']})
 return J


def sweep_grasp_pose(f,notes,label,objectname,hip,chest,feet,grips,direction=1,look='side',bend=0,mode='grip',support='V2 foundation floor',force=-Z,elbows=None,knees=None,neck=None,free=False,pose_joints=None,hand_modes=None,expression='mad',neck_axis=None,binding=None,contact_hands=(0,1),foot_frames=None,foot_profile='standard',arm_order='standard'):
 # S12 opt-in A+B native drawing. The path vocabulary and fixed joint solver
 # match world_pose. Head, torso and legs share one body-joint surface;
 # each arm stays independent, so its30mm relief cannot pull body paint in front
 # of a real handle. No tool overlay, image, or bone scaling is used.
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
 def use_surface(points,contact_index=None):
  cel.zones=[];cel.surface=None
  for point in points:cel.mark(point,115*s)
  if contact_index is not None:
   wrist,cp=W[contact_index],grips[contact_index]
   for point in (wrist,cp,cp+(cp-wrist)*.73):cel.zones.append((*P(point),m.depth(point)-.030,0))
 def bar(a,b,ra,rb,c):
  x=P(a);y=P(b)
  if math.dist(x,y)<.1:return
  taper(x,y,s*(ra+5),s*(rb+5),ink.K)
  taper(x,y,s*ra,s*rb,c)
 def drawleg(i):
  use_surface([hip,chest,facecenter,*K1,*feet])
  if foot_profile.startswith('s12_sweep_soft.'):
   structure_module.draw_sweep_leg(H[i],K1[i],ankles[i],feet[i],s,foot_profile,i)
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
  use_surface([A[i],E[i],W[i],grips[i]],i if i in contact_hands else None)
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
 if arm_order=='near_arm1':
  drawarm(0)
 else:
  drawarm(1)
  if arm_order=='behind_torso':drawarm(0)
  elif arm_order!='standard':raise ValueError(('unknown arm draw order',arm_order))
 use_surface([hip,chest,facecenter,*K1,*feet])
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
 use_surface([hip,chest,facecenter,*K1,*feet])
 up=V(neck_axis).normalized() if neck_axis is not None else Z
 bar(chest+up*.061,facecenter-up*.068,31,38,SK if look!='back' else R)
 push(*P(facecenter),bend,d*s,s)
 if look=='side':structure_module.prof(False,0,expression)
 else:ink.face('back' if look=='back' else expression,.04,.28,0,0,0)
 pop()
 if arm_order=='standard':drawarm(0)
 elif arm_order=='near_arm1':drawarm(1)
 cel.done()
 notes[-1]['native_contact_surface']={'profile':'sweep.common_body_independent_arms.v03',
  'body_controls':'head torso legs share pelvis chest head knees soles surface; native paint order retained',
  'hand_controls':'own shoulder elbow wrist palm plus original contact relief',
  'no_source_pixels':True,'native_2d_paths':True}
 if arm_order=='near_arm1':notes[-1]['native_contact_surface']['arm_order']='near_arm1'


def library_pose(f,notes,pose,label,target,support='V2 foundation floor',contract_id=None,force=-Z):
 """A single action binding owns the mannequin; world_pose owns native 2D art."""
 contract=next((c for c in _contracts if c['id']==contract_id),None) if contract_id else exposure(f)
 contract_id=contract['id'] if contract else contract_id
 stance=contract.get('params',{}).get('stance_retarget') if contract else None
 if stance:
  if pose.get('knee_targets'):raise ValueError('stance pole retarget cannot silently override an explicit kneeling family')
  pose=dict(pose);order=stance['foot_permutation']
  pose['feet']=[pose['feet'][i] for i in order]
  if pose.get('foot_frames'):pose['foot_frames']=[pose['foot_frames'][i] for i in order]
  pose['knee_hints']=stance['knee_hints']
 J=sweep_grasp_joints(pose) if pose.get('sweep_grasp_view') else solve_pose(pose)
 binding=dict(reference_contract_id=contract_id,template_id=pose['template_id'],template_version=pose['template_version'],
              reuse_mode='retarget',character_profile_id='dream_house.red_hoodie.hero',phase=pose['phase'],
              phase_to_frame=contract['exposure_holds'] if contract else [[f,f]],coordinate_space='scene metres; support/object-local retarget',
              owner='motion_master.action_templates + warehouse binding',status='CANDIDATE_AWAITING_NATIVE_VISUAL_QA',
              contact_hands=pose['contact_hands'],reason_for_deviation=pose['observation'])
 binding['contact_targets']=pose.get('contact_targets',{str(i):target for i in pose['contact_hands']})
 if pose.get('derived_from'):binding['derived_from']=pose['derived_from'];binding['reuse_mode']='A+B'
 if stance:binding['stance_retarget']=stance
 with scoped_work_head(pose.get('drawing_view'),structure_module):
  draw_pose=sweep_grasp_pose if pose.get('sweep_contact_surface') else world_pose
  draw_pose(f,notes,label,target,V(pose['hip']),V(pose['chest']),list(map(V,pose['feet'])),list(map(V,pose['grips'])),
             pose['direction'],pose['look'],pose['head_tilt'],support=support,force=force,neck=V(pose['head']),
             pose_joints=J,hand_modes=pose['hand_modes'],expression=pose['expression'],neck_axis=pose['neck_axis'],
             binding=binding,contact_hands=pose['contact_hands'],foot_frames=pose.get('foot_frames'),foot_profile=pose.get('foot_profile','standard'),arm_order=pose.get('arm_order','standard'))
 notes[-1]['projected_landmarks_540x960']={k:[round(x,3) for x in m.screen(V(v))] for k,v in J.items()}
 notes[-1]['support_points']=pose['support_points']
 if pose.get('contact_evidence'):notes[-1]['contact_evidence']=pose['contact_evidence']
 if pose.get('view_retarget'):notes[-1]['view_retarget']=pose['view_retarget']
 if pose.get('drawing_view'):notes[-1]['native_2d_head_view']=dict(pose['drawing_view'],status='CANDIDATE_NATIVE_VISUAL_QA_REQUIRED',physical_head_anchor_unchanged=True)
 if pose.get('source_hidden_hands'):
  gaps={str(i):m.depth(V(pose['grips'][i]))-.030-m.depth(V(pose['chest'])) for i in pose['source_hidden_hands']}
  if min(gaps.values())<=.02:raise ValueError(('source-hidden grip would be drawn ahead of torso contact depth',f,gaps))
  notes[-1]['rear_arm_occlusion']={'draw_order':pose.get('arm_order'),'hidden_hands':pose['source_hidden_hands'],'depth_gap_after_contact_zone_m':gaps,'status':'DEPTH_ORDER_GEOMETRY_ONLY_NATIVE_OCCLUSION_PENDING'}
 if pose.get('foot_frames'):
  notes[-1]['rigid_foot_frames']=pose['foot_frames']
  notes[-1]['foot_drawing_profile']=pose['foot_profile']
 if pose.get('support_probes'):
  probes={}
  for role,(joint_name,offset) in pose['support_probes'].items():
   intended=V(J[joint_name])+V(offset);physical,mesh=support_surface(intended,support)
   residual=(physical-intended).length
   if residual>.001:raise ValueError(('structural support missed physical surface',f,role,residual))
   probes[role]={'joint':joint_name,'offset':list(offset),'point':v(physical),'mesh':mesh,'error_m':residual,
                 'projected_pixel':list(m.screen(physical)),'status':'STRUCTURAL_CONTACT_ON_PHYSICAL_SURFACE_NATIVE_CONTOUR_PENDING'}
  notes[-1]['physical_support_probes']=probes
 return notes[-1]
def jackpot(f,notes):
 q=0 if f<=250 else 1
 art=kneel(f,describe=True)
 # The camera is already authored by build.stage and remains fixed here.
 # These are observed action exposures, not a universal planted-knee landmark:
 # the early clasp loads a folded rear knee; the later gesture loads the near knee.
 contact_exposure=next(x for x in exposure(f)['params']['knee_contact_exposures'] if x['frame_range'][0]<=f<=x['frame_range'][1])
 phase=contact_exposure['phase'];target_xy=contact_exposure['target_xy'];knee_local=contact_exposure['knee_local']
 knee,knee_support,knee_normal=projected_debris_support(*target_xy)
 if knee is None:raise ValueError(('measured knee has no upward physical support',f,target_xy))
 x,y=m.screen(knee);z=m.depth(knee)
 x0=169+64*q;y0=354+69*q
 t=-.27*(1-q);u,vv=knee_local
 dx=x-(x0+(u*cos(t)-vv*sin(t))*.714);dy=y-(y0+(u*sin(t)+vv*cos(t))*.714)
 def drawn_xy(local):
  return (x0+dx+(local[0]*cos(t)-local[1]*sin(t))*.714,
          y0+dy+(local[0]*sin(t)+local[1]*cos(t))*.714)
 rest=m.cast(x,y,z-.06)
 shoe_xy=None;sole=None;sole_support=None;sole_normal=None
 if f<=250:
  # This is the actual ink.leg sole landmark after the shared drawing transform.
  # An unrelated nearest board cannot stand in for this rendered contact.
  local=(91,630) if f<=250 else (158-22*q+15,601-105*q-max(0,f-251)*25+41)
  shoe_xy=drawn_xy(local)
  sole,sole_support,sole_normal=projected_debris_support(*shoe_xy)
 elif art:
  # A folded white shoe is visible below the far knee, but the source does not
  # establish a load-bearing sole contact. Keep its observed drawing position
  # and do not mark an unrelated floor point as a second physical support.
  shoe_xy=drawn_xy(art['free_sole'])
 # One rigid placement of the authored 2D pose. Both visible supports bind the
 # same drawing pixels to actual upward surfaces; no unrelated nearest-point memo.
 cel=m.Cel(f,'Kneel',m.depth(rest))
 cel.mark(knee,142)
 if sole is not None:cel.mark(sole,45)
 figure.shadow=lambda *a:None
 push(dx,dy);kneel(f);pop();cel.done()
 a=m.cast(*drawn_xy(art['head'] if art else (6,0)),m.depth(rest));h=m.cast(*drawn_xy(art['hips'] if art else (0,336)),m.depth(rest))
 J={'head':a,'hips':h,'weight_knee':knee}
 if shoe_xy is not None:J['free_shoe_landmark']=sole if sole is not None else m.cast(*shoe_xy,m.depth(rest))
 for i in (-1,1):
  if art:shoulder,e,w=art['arms'][0 if i==-1 else 1]
  else:
   u=11 if f<=252 else 0
   w=(i*(94+u),8-u) if f>=251 else ((5,154) if i==-1 else (22,119))
   e=(156*i,169) if f>=251 else ((-112,238) if i==-1 else (167,162))
   shoulder=(i*84,150) if f>=251 else ((-82,147) if i==-1 else (84,154))
  for name,xy in [('shoulder',shoulder),('elbow',e),('wrist',w)]:
   J[name+str(i)]=m.cast(*drawn_xy(xy),m.depth(rest))
 memo(notes,f,'kneel + clasp' if f<=250 else 'kneel + opening hands' if f<=252 else 'kneel + temples',knee_support,[knee]+([sole] if sole is not None else []),-Z,knee_support,J)
 notes[-1]['drawing_contact_bindings']={'weight_knee':{'phase':phase,'authored_local_contact':list(knee_local),'reference_pixel':list(target_xy),'measurement_uncertainty_px':5,'target':knee_support,'point':v(knee),'normal':v(knee_normal),'projected_pixel':list(m.screen(knee)),'status':'DRAWING_POINT_TIED_TO_UPWARD_PHYSICAL_SURFACE_NATIVE_QA_PENDING'},
  'free_sole':{'projected_pixel':list(shoe_xy) if shoe_xy else None,'target':sole_support,'point':v(sole) if sole is not None else None,'normal':v(sole_normal) if sole_normal is not None else None,'status':'DRAWING_POINT_TIED_TO_UPWARD_PHYSICAL_SURFACE_NATIVE_QA_PENDING' if sole is not None else 'NOT_VISIBLE' if shoe_xy is None else 'VISIBLE_FOLDED_FOOT_CONTACT_UNCONFIRMED' if art else 'CONTACT_UNVERIFIED'}}
 notes[-1]['local_art_landmarks_540x960']={'head_anchor':list(drawn_xy(art['head'] if art else (6,0))),'pelvis_anchor':list(drawn_xy(art['hips'] if art else (0,336))),'loaded_knee':list(drawn_xy(knee_local)),'free_sole':list(shoe_xy) if shoe_xy else None}
 if art:
  notes[-1]['source_view_profile']={'id':art['id'],'local_fixed_length_chains':art['chains'],'inference':art['inference'],
   'foot_evidence':art['foot_evidence'],'scope':'251–252 only; projected fixed181/171 arms and194/192 legs, native2D drawing; geometry proof is not final visual QA'}
 notes[-1]['support_retarget_scope']='measured 2D exposure placement with real support; camera unchanged; world head/hip/joint reconstructions are diagnostic, not fixed-limb art certification'
def shaft_grip(top,socket,xy):
 """One measured hand center selects a point on the same physical shaft.

 Small perpendicular error is retained: a visible hand center is not the
 cylinder center. An out-of-segment observation is an error, not a clamp.
 """
 a=V(m.screen(top));b=V(m.screen(socket));pnt=V(xy);axis=b-a
 fraction=(pnt-a).dot(axis)/axis.length_squared
 if not 0<=fraction<=1:raise ValueError(('hand observation outside shaft',xy,fraction))
 z0=m.depth(top);z1=m.depth(socket)
 u=fraction*z0/((1-fraction)*z1+fraction*z0)
 point=top.lerp(socket,u)
 return tuple(point),{'reference_hand_center':xy,'shaft_pixel':list(m.screen(point)),
                      'perpendicular_error_px':(pnt-(a+axis*fraction)).length,'fraction':u}
def reference_floor_broom(pose,spec,depth):
 t=spec['tool'];L=t['shaft_length_m'];h=t['bristle_height_m'];mode=t['mode'];contact=None
 def grip_set(top,socket):
  grips=[];evidence=[]
  for i,xy in enumerate(t['hands']):
   if xy is None:
    frac=t['hidden_fraction'] if mode=='rear_upper' else t['hidden_fractions'][i]
    grips.append(tuple(top.lerp(socket,frac)))
    evidence.append({'source_visibility':'OCCLUDED_NO_MEASURED_HAND_TARGET','fraction':frac})
   else:
    pt,row=shaft_grip(top,socket,xy);grips.append(pt);evidence.append(row)
  return grips,evidence
 if mode in ('planted','outside_crop_ground','outside_crop_support_hold'):
  if mode=='planted':
   brush,mesh,normal=projected_debris_support(*t['brush'])
   if brush is None:raise ValueError(('broom has no upward physical contact',t['brush']))
   socket=brush+Z*h
  elif mode=='outside_crop_support_hold':
   # A source-cropped return keeps its rigid pose while the source's debris
   # state changes. The recorded rest surface is verified at the first hold;
   # actual bristle contact is evaluated below and never asserted when absent.
   brush=V(t['brush_world']);socket=brush+Z*h;mesh=t['support_object'];normal=V(t['support_normal'])
  else:
   socket=m.ground(*t['socket'],h);brush,mesh=support_surface(socket-Z*h)
   socket=brush+Z*h;normal=Z
  ray=m.cast(*t['top'],1)-m.eye;off=m.eye-socket
  aa=ray.dot(ray);bb=2*ray.dot(off);cc=off.dot(off)-L*L;discriminant=bb*bb-4*aa*cc
  if discriminant<0:raise ValueError(('fixed shaft cannot reach observed top ray',mode,discriminant))
  solutions=[]
  for sign in (-1,1):
   distance=(-bb+sign*sqrt(discriminant))/(2*aa)
   if distance<=0:continue
   candidate_top=m.eye+ray*distance;candidate_grips,evidence=grip_set(candidate_top,socket)
   check=dict(pose);check['grips']=candidate_grips
   try:sweep_grasp_joints(check) if check.get('sweep_grasp_view') else solve_pose(check);unreachable=False
   except ValueError:unreachable=True
   solutions.append((unreachable,abs(distance-depth),candidate_top,candidate_grips,evidence))
  if not solutions:raise ValueError(('no positive fixed-shaft solution',mode))
  failed,_,top,grips,evidence=min(solutions,key=lambda x:(x[0],x[1]))
  if failed:raise ValueError(('fixed shaft contact has no reachable body binding',mode))
  contact={'object':mesh,'point':v(brush),'normal':v(normal),'status':'PHYSICAL_UPWARD_SURFACE_NATIVE_BRISTLE_ART_PENDING',
           'source_visibility':'VISIBLE' if mode=='planted' else 'OUTSIDE_CROP_PHYSICAL_INFERENCE'}
 else:
  if mode=='return_plane':
   z=L/(m.unit*math.dist(t['top'],t['socket']));top=m.cast(*t['top'],z);socket=m.cast(*t['socket'],z)
  elif mode=='rear_upper':
   z=depth+t['depth_offset'];top=m.cast(*t['top'],z)
   ray=m.cast(*t['visible_hand'],z)-top;socket=top+ray.normalized()*L
  elif mode=='rear_lower':
   z=depth+t['depth_offset'];socket=m.cast(*t['socket'],z)
   a,b=t['segment'];axis=m.cast(*b,z)-m.cast(*a,z);top=socket-axis.normalized()*L
  else:raise ValueError(('unknown measured broom exposure',mode))
  brush=socket-Z*h
  # A return may lift the brush. Only a nearby real surface gets a rigid
  # vertical retarget; otherwise no floor-contact claim is manufactured.
  physical,mesh,normal=projected_debris_support(*m.screen(brush))
  if physical is not None:
   physical,mesh=support_surface(brush,mesh)
   delta=physical.z-brush.z
   if abs(delta)<=.04:
    shift=Z*delta;top+=shift;socket+=shift;brush+=shift
    contact={'object':mesh,'point':v(brush),'normal':v(normal),'rigid_vertical_retarget_m':delta,
             'status':'NEARBY_PHYSICAL_SURFACE_RETARGET_NATIVE_BRISTLE_ART_PENDING','source_visibility':'PARTLY_OCCLUDED'}
   elif delta>.04:raise ValueError(('broom penetrates actual support; repair tool binding',mode,delta))
  grips,evidence=grip_set(top,socket)
  if contact is None:contact={'point':v(brush),'status':'LIFTED_OR_OCCLUDED_RETURN_CONTACT_UNVERIFIED','source_visibility':'CROPPED_OR_OCCLUDED' if mode.startswith('rear') else 'VISIBLE_RETURN_NO_PROVED_GROUND_CONTACT'}
 pose['grips']=grips
 pose['tool']={'top':tuple(top),'socket':tuple(socket),'brush':tuple(brush),'profile':t['profile'],
               'shaft_length_m':L,'bristle_height_m':h,'head_width_m':t['head_width_m'],'head_yaw_rad':t.get('head_yaw_rad',.70)}
 if mode=='outside_crop_support_hold':
  contact={'rest_surface':mesh,'rest_point':v(brush),'normal':v(normal),
   'status':'HELD_RETURN_ACTUAL_FIBER_CONTACT_PENDING','source_visibility':'OUTSIDE_CROP_INFERRED'}
 return {'mode':mode,'shaft_length_error_m':abs((socket-top).length-L),'grips':evidence,'bristle_contact':contact}
def sweep(f,notes,origin=None,d=1,base=0):
 c=exposure(f);params=c['params'];rear=params['rear'];spec=params['measured_binding']
 if 281<=f<=283:
  # Source near knee bends inward; the old near-straight guide was too lateral.
  spec=dict(spec,knees=[spec['knees'][0],[473,615]])
 pose=sample_action('broom.floor_sweep_loaded.v02',params['phase'],-1 if rear else 1)
 pose['look']='back' if rear else 'front';feet=[];contacts=[]
 if 263<=f<=283:pose['foot_profile']='s12_sweep_soft.'+('rear' if rear else 'threequarter' if f>=279 else 'far_front' if f>=273 else 'front')+'.v01'
 if spec.get('head_view'):pose['drawing_view']=spec['head_view']
 for i,xy in enumerate(spec['soles']):
  foot,mesh,normal=projected_debris_support(*xy)
  if foot is None:raise ValueError(('measured sole has no physical upward support',f,i,xy))
  feet.append(tuple(foot));contacts.append({'role':'sole'+str(i),'point':v(foot),'object':mesh,'normal':v(normal),'projected_pixel':list(m.screen(foot)),'reference_pixel':xy})
 pose['feet']=feet;depth=sum(m.depth(V(ft)) for ft in feet)/2
 offsets=spec.get('depth_offsets',{'pelvis':0,'chest':-.04,'head':-.08})
 for name,xy in spec['body'].items():pose['hip' if name=='pelvis' else name]=tuple(m.cast(*xy,depth+offsets[name]))
 pose['neck_axis']=tuple((V(pose['head'])-V(pose['chest'])).normalized());pose['head_tilt']=spec['tilt']
 if spec.get('shoulder_axis'):pose['shoulder_axis']=tuple(V(spec['shoulder_axis']).normalized())
 pose['arm_order']=spec.get('arm_order','standard');pose['source_hidden_hands']=spec.get('hidden_hands',[])
 # Exact two source exposure families. Hidden/rear grips stay on the
 # already checked path; all other shots retain the default native writer.
 if f in (266,267,281,282,283):pose['sweep_contact_surface']=True
 if 281<=f<=283:
  pose['sweep_grasp_view']={'id':'sweep.front_threequarter_grasp.v01',
   'camera_axis':[.98,.20],'wrist_pixels':[[444,552],[487,575]],
   'wrist_uncertainty_px':3,'elbow_pixels':spec['elbows'],
   'shoulder_depth':'bounded camera-aware anatomical inference; source shoulder centers partly hidden',
   'scope':'arm girdle and wrist view only; original hip/knee/sole solve retained'}
  spec=dict(spec);tool=dict(spec['tool']);spec['tool']=tool
  tool.update(mode='outside_crop_support_hold',brush_world=[2.1600000858306885,5.,.07633447647094727],
   support_object='V2 continuous layered debris terrain',support_normal=[-.34259939193725586,-.09619620442390442,.934543788433075],head_yaw_rad=4.080710686705939)
 tool_evidence=reference_floor_broom(pose,spec,depth)
 if pose.get('sweep_grasp_view'):
  tool_evidence['offscreen_support_inference']={
   'reference_measured':False,'socket_pixel':list(m.screen(V(pose['tool']['socket']))),
   'reason':'source-cropped head; fixed rigid return over actual debris with held exposure',
   'source_visible_constraints':'shaft top and palm observations; fixed shaft and arm lengths',
   'preserved':'actor soles, hips, knees, torso/head anchors and source hold timing'}
 joints=sweep_grasp_joints(pose) if pose.get('sweep_grasp_view') else solve_pose(pose);fits={}
 for kind,field,upper,lower in [('elbow','elbows',.333,.318),('knee','knees',.451,.442)]:
  hints=list(pose[kind+'_hints'])
  for i,xy in enumerate(spec[field]):
   if xy is None:continue
   if kind=='elbow' and pose.get('sweep_grasp_view'):
    fits[kind+str(i)]={'reference_pixel':xy,'residual_px':math.dist(m.screen(V(joints['elbow'+str(i)])),xy),
     'status':'FIXED_ARM_AND_PALM_SOURCE_VIEW_NATIVE_PENDING'}
    continue
   aa=joints[('shoulder' if kind=='elbow' else 'hip')+str(i)];bb=joints[('wrist' if kind=='elbow' else 'ankle')+str(i)]
   fit=projected_joint_pole(aa,bb,upper,lower,xy,lambda point:m.screen(V(point)),hints[i],angle_limit=pi)
   hints[i]=fit['pole'];fits[kind+str(i)]={'reference_pixel':xy,'residual_px':fit['residual_px'],'angle_rad':fit['angle_rad'],'arc_limit_rad':pi,'status':fit['status']}
  pose[kind+'_hints']=hints
 pose['view_retarget']={'method':'fixed-bone IK circle; measured body anchors near actual support depth; no image warp',
                        'reference_uncertainty_px':spec['measurement_uncertainty_px'],'joint_fits':fits,'tool':tool_evidence}
 pose['contact_evidence']={'soles':contacts}
 target=draw_broom(f,pose)
 library_pose(f,notes,pose,c['action_id'],target,support=contacts[0]['object'],force=X*(-1 if rear else 1))
 if 263<=f<=283:
  notes[-1]['early_sweep_garment']={'profile':pose['foot_profile'],'source_hold':c['frame_range'],
   'guides':'solved hip/knee/ankle/sole; continuous native filled contour',
   'near_knee_revision_281_283':281<=f<=283,'native_visual_status':'PENDING_GITHUB'}
 notes[-1]['brush']=list(pose['tool']['brush']);notes[-1]['tool_contact']=tool_evidence['bristle_contact']
 notes[-1]['tool_head_geometry']=pose['tool_head_evidence']
 if pose.get('sweep_grasp_view'):
  head=pose['tool_head_evidence'];contacts=[r for r in head['fiber_contacts'] if r['surface']]
  notes[-1]['grasp_view']=pose['sweep_grasp_view']
  notes[-1]['tool_contact']={
   'status':'ACTUAL_FIBERS_ON_UPWARD_SURFACE' if contacts else 'LIFTED_RETURN_NO_CONTACT_ASSERTED',
   'source_visibility':'OUTSIDE_CROP_INFERRED','actual_contact_fiber_count':len(contacts),
   'actual_surfaces':sorted({r['surface'] for r in contacts}),
   'held_rest_point':list(pose['tool']['brush']),
   'note':'Source hold is retained while debris clears at283; absent support is never certified.'}
  return
 anchor=V(pose['tool_head_evidence']['actual_anchor_tip'])
 if (anchor-V(pose['tool']['brush'])).length>.001:
  notes[-1]['brush_rest_point']=list(pose['tool']['brush']);notes[-1]['brush']=list(anchor)
  notes[-1]['tool_contact']={'object':pose['tool_head_evidence']['actual_anchor_surface'],'point':v(anchor),'rest_point':list(pose['tool']['brush']),'status':'ACTUAL_FLEXIBLE_FIBER_CONTACT_ON_ACTIVE_DEBRIS_NATIVE_QA_PENDING','source_visibility':'OUTSIDE_CROP_PHYSICAL_INFERENCE','reason':'Earlier floorZ0 record was an obstructed rest tip. Fixed-length fiber bends; shaft/socket/grips remain unchanged.'}

def pushcar(f,notes):
 big=303<=f<=305
 if f<303:
  name='wrecked-sedan';pose=placed(sample_action('standing.handwork.v02',direction=-1),tuple(on_floor((260,566))))
  pose['hand_modes']=['press','press'];bind_grips(pose,name)
  return library_pose(f,notes,pose,exposure(f)['action_id'],name,force=-X)
 name='V2 original sourced wreck 0'
 # The source exposes one pushing drawing, held while the scene changes.
 # Evaluated car transforms stay owned by the scene; no cumulative += keyframes.
 probes=[V((-1.51,4.372,1.8)),V((-1.60,4.702,1.8))]
 pts=[surface(name,p,p-Z*2) for p in probes];g=[item[0] for item in pts]
 feet=[on_floor((94,668)),on_floor((136,668))]
 p=(feet[0]+feet[1])*.5
 hip=p+X*.10-Y*.20+Z*.79;ch=hip-X*.08-Y*.27+Z*.51
 world_pose(f,notes,exposure(f)['action_id'],name,hip,ch,feet,g,-1,'front',.17,'press',force=-Y,
            neck=ch+Z*.24-X*.19,expression='effort')
 notes[-1]['mesh']=[i[1] for i in pts]
def beam(f,notes):
 c=exposure(f)
 front='RESTORED V2 structural concrete beam.002';rear='RESTORED V2 structural concrete beam.003'
 if f<=337:
  pose=placed(sample_action('support.beam_pullup_clearance.v03' if f>=336 else 'support.beam_pullup_hold.v02'),(-1.195,9.47,4.8))
  bind_grips(pose,front)
  return library_pose(f,notes,pose,c['action_id'],front,support=front)
 if f==338:
  pose=sample_action('machine.kneel_handwork.v02')
  pose['grips']=[(.32,-.11,.61),(.34,.11,.62)];pose['hand_modes']=['loose','loose'];pose['contact_hands']=[]
  pose['observation']='One kneeling exposure wholly above front beam; folded shin and soles do not pass through the beam'
  pose=placed(pose,(-.78,9.25,4.8))
  return library_pose(f,notes,pose,c['action_id'],front,support=front)
 if f<=340:
  b=V((-1.01,14.20,4.45));g=[nearest(rear,b+t*.221*X)[0] for t in (-1,1)]
  ch=b-Z*.44;hip=ch-Z*.51+X*.057;feet=[hip+V((-.34,-.28,-.53)),hip+V((.24,.1,-.766))]
  return world_pose(f,notes,c['action_id'],rear,hip,ch,feet,g,1,'back',-.14,'hook',rear,Z)
 if f<=342:
  seat,mesh=nearest(rear,V((-1.033,14.38,4.8)))
  pose=placed(sample_action('support.beam_seated_compact.v02'),tuple(seat))
  return library_pose(f,notes,pose,c['action_id'],rear,support=rear)
 xy=c['visible_landmarks']['loaded_hand']
 loaded,mesh=surface(rear,m.eye,m.cast(*xy,1))
 if loaded is None:raise ValueError(('source loaded hand has no real beam face',f,xy))
 pose=placed(sample_action('support.one_hand_hang_away.v03'),tuple(loaded))
 pose['contact_targets']={'0':mesh}
 pose['contact_evidence']={'loaded_palm':{'reference_pixel':xy,'point':v(loaded),'mesh':mesh,'projected_pixel':list(m.screen(loaded)),'status':'ACTUAL_BEAM_RAY_CONTACT_NATIVE_ART_PENDING'}}
 return library_pose(f,notes,pose,c['action_id'],rear,support=rear)
def work(f,notes):
 c=exposure(f);a=c['adapter'];before=len(notes)
 if a=='jackpot':jackpot(f,notes)
 elif a=='sweep':sweep(f,notes)
 elif a=='vines':vines(f,notes)
 elif a=='pushcar':pushcar(f,notes)
 elif a=='beam':beam(f,notes)
 elif a=='finish':finish_work(f,notes)
 elif a=='slip':slip(f,notes)
 elif a=='raised_car':
  pose=placed(sample_action('gesture.raised_bilateral.v02'),tuple(on_floor((89,590))))
  library_pose(f,notes,pose,c['action_id'],'V2 original sourced wreck 0')
 else:tools(f,notes)
 if len(notes)!=before+1:raise ValueError(('one actor transform owner required',f,len(notes)-before))
 notes[-1]['reference_exposure']={'id':c['id'],'action':c['action_id'],'hold':c['exposure_holds'],'adapter':a,'status':'SOURCE_MEASURED_NATIVE_VISUAL_PENDING'}
def tools(f,notes):
 c=exposure(f);target=None
 if f<=297:
  pose=rotated(sample_action('standing.handwork.v02'),0,look='back')
  pose['grips']=[(.25,-.05,1.45),(.31,.05,1.43)]
  pose=placed(pose,(.16,10.60,0));target='V2 rear lathe large flywheel hub'
 elif f<=299:
  pose=rotated(sample_action('machine.kneel_handwork.v02'),0,look='back')
  pose=placed(pose,tuple(on_floor((447,624))));target='V2 near engine block'
 elif f<=307:
  pose=placed(sample_action('standing.low_handwork_away.v04'),tuple(on_floor((195,537))))
  target='EnvironmentMaster.SecondPipeRiser'
 elif f<=309:
  pose=placed(sample_action('standing.handwork.v02',direction=-1),(1.12,9.72,0));target='V2 rear lathe large flywheel'
  pose['observation']='Standing side handwork; stance moved toward actual flywheel support depth to keep reach physical, source apparent feet require native comparison'
 elif f<=311:
  pose=rotated(sample_action('machine.kneel_handwork.v02'),-pi/2,look='front')
  pose=placed(pose,(1.49,9.10,0));target='V4 cleanup tub folded rim.002'
  pose['grips']=[(x,8.80,.49) for x in (1.32,1.65)]
 elif f<=314:
  pose=rotated(sample_action('floor_work.low_crouch.v02'),0,look='back')
  pose=placed(pose,tuple(on_floor((267,544))));target='body.001'
  pose['contact_hands']=[0,1];pose['hand_modes']=['grip','grip']
 elif f<=316:
  pose=placed(sample_action('standing.relaxed_drape.v02'),tuple(on_floor((148,624))))
  target='actor.free_hands'
 elif f<=319:
  pose=placed(sample_action('kneel.folded_reach_back.v02'),tuple(on_floor((331,545))));target='body.001'
 elif f<=321:
  pose=placed(sample_action('machine.kneel_handwork.v02'),tuple(on_floor((392,584))))
  target='R03 window machine cast lower cabinet'
 elif f<=324:
  pose=placed(sample_action('standing.handwork.v02'),tuple(on_floor((186,536))))
  target='EnvironmentMaster.PipeRiser'
 else:
  pose=placed(sample_action('standing.handwork.v02',direction=-1),tuple(on_floor((230,535))))
  target='EnvironmentMaster.SecondPipeRiser'
  pose['observation']='Standing at actual remaining pipe; soles physically on floor behind low bank. Source apparent boot/scale is ambiguous at this small size; require native occlusion comparison, no tiny-character scaling or unreachable reach'
 unresolved=None
 if pose['contact_hands']:
  if target in m.scene.objects:
   bind_grips(pose,target)
  else:
   unresolved=target;pose['contact_hands']=[]
   pose['observation']='Reference shows nearby small apparatus absent from current environment; free handwork candidate only, physical contact unresolved'
 library_pose(f,notes,pose,c['action_id'],target)
 if unresolved:notes[-1]['unresolved_physical_target']=unresolved
def reference_overhead_broom(pose,spec):
 """Measured endpoint/limb retarget; same body and actual support anchors."""
 if spec.get('shoulder_girdle'):
  pose=dict(pose);girdle=spec['shoulder_girdle']
  pose['work_shoulder_axis']=tuple(girdle['axis'])
  pose['work_shoulder_center']=tuple(V(pose['chest'])+V(girdle['offset_m']))
 loaded=spec['loaded_hand'];depth=m.depth(V(pose['grips'][loaded]))+spec.get('grip_depth_offset_m',0)
 grip=m.cast(*spec['grip_xy'],depth);socket_xy=spec['socket_xy'];ray=m.cast(*socket_xy,1)-m.eye
 socket=V(fixed_segment_end_on_ray(tuple(grip),tuple(m.eye),tuple(ray),1.58,spec['depth_branch']))
 pose=bind_endgrip_broom(pose,tuple(grip),tuple(socket),loaded,
                         second_grip=spec.get('second_hand'),visible=spec['tool_visible'])
 axis=(socket-grip).normalized();slope=spec['rail_slope']
 ray0=m.cast(socket_xy[0]-10,socket_xy[1]-10*slope,1)-m.eye
 ray1=m.cast(socket_xy[0]+10,socket_xy[1]+10*slope,1)-m.eye
 crossaxis=axis.cross(ray0.cross(ray1).normalized()).normalized()
 pose['tool']['head_cross_axis']=tuple(crossaxis)
 J=solve_pose(pose);poles=list(pose.get('elbow_hints') or [(-.62,-.22,-1),(.62,-.22,-1)]);fits={}
 for name,xy in spec['elbows'].items():
  i=int(name);fit=projected_joint_pole(J['shoulder'+name],J['wrist'+name],.333,.318,xy,lambda point:m.screen(V(point)),poles[i],angle_limit=pi)
  poles[i]=fit['pole'];fits[name]={'reference_pixel':xy,'residual_px':fit['residual_px'],'status':fit['status']}
 pose['elbow_hints']=poles
 pose['view_retarget']=dict(pose.get('view_retarget',{}),overhead_end_grip={'grip_reference_pixel':spec['grip_xy'],'socket_reference_pixel':socket_xy,'fixed_shaft_length_m':1.58,'shaft_length_error_m':abs((socket-grip).length-1.58),'loaded_hand':loaded,'second_grip_spacing_m':pose['tool']['second_grip_spacing_m'],'grip_depth_offset_m':spec.get('grip_depth_offset_m',0),'depth_branch':spec['depth_branch'],'elbow_fits':fits,'measured_joint_uncertainty_px':5,'tool_visible':spec['tool_visible'],'body_head_soles_unchanged':True,'visibility_evidence':spec['visibility_evidence'],'status':'REFERENCE_AND_PHYSICAL_GEOMETRY_ONLY_NATIVE_QA_REQUIRED'})
 return pose
def vines(f,notes):
 c=exposure(f)
 if f<=285:
  pose=sample_action('broom.overhead_planted_endgrip.v04',phase=0,direction=-1)
  pose['look']='front'
  pose=placed(pose,tuple(on_floor((99,580))))
  pose['observation']='Raised overhead broom behind car; lower body intentionally car-occluded'
  support='V2 foundation floor'
 elif f<=289:
  pose=sample_action('broom.overhead_airborne_endgrip.v04',direction=-1)
  head=(259,392) if f<=287 else (258,373)
  origin=m.cast(*head,8.75)-V(pose['head'])
  pose=placed(pose,tuple(origin));support='AIRBORNE_NO_PLANTED_SUPPORT'
 else:
  pose=sample_action('broom.overhead_landed_endgrip.v04',phase=c['params']['landed_phase'])
  pose=placed(pose,tuple(on_floor(c['params']['root_xy'])));support='V2 foundation floor'
  spec=c['params']['landed_support_view']
  pose['feet']=[tuple(on_floor(xy)) for xy in spec['soles']]
  J=solve_pose(pose);fits=[];poles=[]
  for i,xy in enumerate(spec['knees']):
   fit=projected_joint_pole(J['hip'+str(i)],J['ankle'+str(i)],.451,.442,xy,lambda pt:m.screen(V(pt)),(-1,0,0),angle_limit=pi)
   poles.append(fit['pole']);fits.append(dict(reference_pixel=xy,residual_px=fit['residual_px'],status=fit['status']))
  pose['knee_hints']=poles
  pose['view_retarget']={'method':'source folded-knee projection on fixed-bone hinge circles; same real sole anchors in both landed exposures','knee_fits':fits,'measurement_uncertainty_px':4}
 pose=reference_overhead_broom(pose,c['params']['overhead_end_grip'])
 target=draw_broom(f,pose)
 library_pose(f,notes,pose,c['action_id'],target,support=support)
 notes[-1]['tool_contact']={'object':None,'point':list(pose['tool']['brush']) if pose['tool']['visible'] else None,'status':'ENVIRONMENT_BRUSH_CONTACT_UNPROVEN' if pose['tool']['visible'] else 'SOURCE_TOOL_NOT_VISIBLE_NO_CONTACT_ASSERTION','source_visibility':c['params']['overhead_end_grip']['visibility_evidence']}
 if pose.get('tool_head_evidence'):notes[-1]['native_tool_geometry']=pose['tool_head_evidence']
def finish_work(f,notes):
 c=exposure(f);xy=c['params']['root_xy'];target='actor.free_hands'
 if f<=329:
  pose=rotated(sample_action('standing.handwork.v02',direction=-1),0,look='back')
  pose=placed(pose,tuple(on_floor(xy)));target=left_wall_target(pose)
  bind_grips(pose,target)
 elif f<=331:
  pose=sample_action('standing.handwork.v02',direction=-1);pose['look']='front'
  pose['grips']=[(-.28,-.11,1.27),(-.15,.11,1.21)];pose['contact_hands']=[]
  pose['hand_modes']=['loose','loose'];pose=placed(pose,tuple(on_floor(xy)))
 elif f<=334:
  pose=placed(sample_action('standing.single_contact_open_view.v03',direction=-1),tuple(on_floor(xy)))
  contact,target=visible_wall_contact(c['visible_landmarks']['hand'])
  pose['grips'][0]=tuple(contact);pose['contact_targets']={'0':target}
  pose['contact_evidence']={'loaded_palm':{'reference_pixel':c['visible_landmarks']['hand'],'point':v(contact),'mesh':target,'projected_pixel':list(m.screen(contact)),'status':'FIRST_VISIBLE_PHYSICAL_WALL_FACE_NATIVE_ART_PENDING'}}
 elif f<=348:
  pose=rotated(sample_action('floor_work.low_crouch.v02'),0,look='back');pose=placed(pose,tuple(on_floor(xy)))
 elif f<=351 or f>=357:
  action='work.upright_hand_to_head.v02' if f<=351 else 'work.hand_to_head.v02'
  pose=placed(sample_action(action),tuple(on_floor(xy)));target='actor.head'
 elif f<=353:
  pose=placed(sample_action('floor_work.low_crouch.v02'),tuple(on_floor(xy)))
 else:
  pose=placed(sample_action('work.upright_wall_and_head.v02'),tuple(on_floor(xy)))
  contact,target=visible_wall_contact(c['visible_landmarks']['wall_hand'])
  pose['grips'][0]=tuple(contact);pose['contact_targets']={'0':target,'1':'actor.head'}
  pose['contact_evidence']={'loaded_palm':{'reference_pixel':c['visible_landmarks']['wall_hand'],'point':v(contact),'mesh':target,'projected_pixel':list(m.screen(contact)),'status':'FIRST_VISIBLE_PHYSICAL_WALL_FACE_NATIVE_ART_PENDING'}}
 library_pose(f,notes,pose,c['action_id'],target)
def slip(f,notes):
 # Distinct source exposures: held lunge, backward slip, supine impact, white
 # flash, hard cut to one-knee reaction. The source overrides old pose labels.
 if f<=361:
  action='run.lifted_trailing_stride.v02';xy=(187,558);label='held lunge with lifted trailing foot'
 elif f==362:
  action='fall.slip_recoil.v02';xy=(203,574);label='backward slip recoil near held lunge'
 elif f<=365:
  action='fall.supine_hold.v02';xy=(261,580);label='supine impact hold; face and toes upward'
 else:
  action='kneel.one_knee_reaction.v02';xy=(271,575);label='one-knee reaction after hard cut'
 origin=support_surface(m.ground(*xy))[0]
 pose=sample_action(action)
 if f<=361:origin-=V(pose['feet'][1])
 pose=placed(pose,tuple(origin))
 return library_pose(f,notes,pose,label,'V2 rear lathe large flywheel' if f==366 else 'V2 foundation floor')
def aisle(sc):
 # Depress the loose material only in the swept aisle. The worker stands on actual concrete.
 import numpy as np
 for o in list(sc.objects):
  if o.type!='MESH' or not o.name.startswith(('V2 continuous layered','V2 dense layered','V2 tangled rotted','V2 photographed splinter')):continue
  if o.data.users>1:o.data=o.data.copy()
  n=len(o.data.vertices)
  a=np.empty(3*n,dtype=np.float32);o.data.vertices.foreach_get('co',a)
  transform=np.array(o.matrix_world);inv=np.linalg.inv(transform)
  w=a.reshape((-1,3))@transform[:3,:3].T+transform[:3,3]
  x,y,z=w.T
  q=np.minimum.reduce([x+.71,2.32-x,y-3.85,10.84-y])
  t=np.clip(q/.31,0.,1.)
  w[:,2]=z*(1-t)-t*.022
  b=np.ascontiguousarray((w-transform[:3,3])@inv[:3,:3].T,dtype=np.float32)
  o.data.vertices.foreach_set('co',b.ravel());o.data.update()
