from pathlib import Path
p=Path('project/V2/build.py');s=p.read_text()
s=s.replace("scale=(2.7,.65,1),rot=math.pi/2", "scale=(.65,5,1),rot=math.pi/2")
s=s.replace("for x in [-13,12]:asset('utility-pole','street',(x,3,0),scale=.9)", "for x in [-6,5.5]:asset('utility-pole','street',(x,-4.8,0),scale=.65)")
s=s.replace("CAR,carobs=asset('nissan_gtr_r35','clean',(-1.2,-.6,.03)", "CAR,carobs=asset('nissan_gtr_r35','clean',(1.2,-.6,.03)")
s=s.replace("CAR2.location=(1.35,-.5,0)", "CAR2.location=(-1.35,-.5,0)")
a=s.index("# Exterior factory is adapted")
b=s.index("# Clean room modules",a)
s=s[:a]+'''# Exterior assembly uses only existing architectural meshes: warehouse doors,
# gallery-wall modules, plaster-ceiling panel and the imported industrial windows.
FACTORYMAT=concrete('V2 warehouse exterior dark cladding',(.13,.145,.15),17,.85)
fd,fdobs=asset('warehouse','factory',(0,0,0),scale=1)
bpy.context.view_layer.update()
def extract_fitted_source(src,parent,name,location,dimensions):
 matrix=src.matrix_world.copy();points=[matrix@Vector(v)for v in src.bound_box];lo=Vector(tuple(min(v[i]for v in points)for i in range(3)));hi=Vector(tuple(max(v[i]for v in points)for i in range(3)));origin=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z));size=hi-lo
 root=bpy.data.objects.new(name,None);GROUPS['factory'].objects.link(root);root.location=location;src.parent=root;src.matrix_parent_inverse=Matrix.Identity(4);src.matrix_basis=Matrix.Diagonal((dimensions[0]/size.x,dimensions[1]/size.y,dimensions[2]/size.z,1))@Matrix.Translation(-origin)@matrix;src['derivation']='Existing warehouse component fitted to factory opening';return root
shutter_src=next(o for o in fdobs if o.type=='MESH' and o.name.split('.')[0]=='shutter_1_mesh')
person_src=next(o for o in fdobs if o.type=='MESH' and o.name.split('.')[0]=='door_1_mesh')
DOORS=[extract_fitted_source(shutter_src,fd,'Existing factory roller shutter',(0,-5.03,.02),(6.1,.13,4.2))]
person=extract_fitted_source(person_src,fd,'Existing factory personnel door',(3.25,-5.12,.02),(.83,.12,2.18))
for ob in list(fdobs):
 if ob.type=='MESH' and ob not in [shutter_src,person_src]:bpy.data.objects.remove(ob,do_unlink=True);fdobs.remove(ob)
DOOR_BASE={o.name:o.location.copy()for o in DOORS}
FACTORY_MODULES=[]
for loc,sc,rz in [((-3.6,-5.0,0),(.20,1,1.25),0),((3.5,-5,0),(.27,1,1.25),0),((0,-5,4.2),(2.17,1,.20),0),((-4,1,0),(3.25,1,1.25),math.pi/2),((4,1,0),(3.25,1,1.25),math.pi/2)]:
 root,obs=asset('gallery-wall','factory',loc,scale=sc,rot=rz);assign_mat(obs,FACTORYMAT);FACTORY_MODULES.append(root)
fr,fo=asset('plaster-ceiling-panel','factory',(0,1,5.01),scale=(4.15,6.15,1));assign_mat(fo,DARK);FACTORY_MODULES.append(fr)
''' +s[b:]
s=s.replace("  ob['derivation']='Copied existing window source, removed opposite wall windows, rescaled tall, cleaned material'", """  ob['derivation']='Copied existing window source, removed opposite wall windows, rescaled tall, cleaned material'
  exterior=ob.copy();exterior.data=ob.data.copy();GROUPS['factory'].objects.link(exterior);exterior.name='Existing industrial windows on factory facade';exterior.location.x+=.24;exterior['derivation']='Copy of edited original industrial windows on exterior facade'""")
s=s.replace(" for o in DOORS:o.location=DOOR_BASE[o.name].copy()", " for o in DOORS:o.location=DOOR_BASE[o.name].copy()\n road.location.y=-11 if sid in [7,14,15,16,17,19,23] else 3\n for sw in SIDEWALKS:sw.location.y=-5.65 if sid in [7,14,15,16,17,19,23] else -3.5")
s=s.replace("hero((1.8,-4.2,0),.15,'idle',2);friend((.15,-4.7,0),-.35,'shrug',3);camera((-.2,-7.3,1.6),(.9,-4.4,1.15),34)", "hero((1.8,-6.1,0),.15,'idle',2);friend((.15,-6.6,0),-.35,'shrug',3);camera((-.2,-9.0,1.6),(.9,-6.3,1.25),34)")
s=s.replace("hero((1.5,-4.2,0),math.pi*.8,'idle',2);friend((.3,-6,0),0,'shrug',3);camera((3.8,-3.5,5.5),(.5,-6.2,.7),27)", "hero((1.5,-6.1,0),math.pi*.8,'idle',2);friend((.3,-7.0,0),0,'shrug',3);camera((2.5,-5.8,3.6),(.3,-7.0,1.0),30)")
s=s.replace("hero((1.8,-4.2,0),0,'remote',2);vis(REMOTE,True);REMOTE.location=(1.42,-4.48,1.58);REMOTE.rotation_euler=(0,0,.1);camera((1.8,-6.3,1.75),(1.7,-4.2,1.28),42)", "hero((1.8,-6.1,0),0,'remote',2);vis(REMOTE,True);REMOTE.location=(1.42,-6.38,1.58);REMOTE.rotation_euler=(0,0,.1);camera((1.8,-8.2,1.75),(1.7,-6.1,1.55),48)")
s=s.replace("camera((0,-15,2.9),(0,1,2.0),27)", "camera((.4,-10.7,1.6),(0,-5,2.4),27)")
s=s.replace("o.location.z=DOOR_BASE[o.name].z+4.3*smooth/.68", "o.location.z=DOOR_BASE[o.name].z+4.4*u**2.2")
s=s.replace("camera((1.5,-5.5+u*.2,2.2),(-.5,2.6,1.8),24)", "camera((3.3,-5.5+u*.2,2.2),(.3,2.6,1.8),24)")
s=s.replace("groups('clean');hero((-1.1,-4.2,0),math.pi,'idle',2);friend((1,-4.2,0),math.pi,'idle',2);camera((.1,4.1,1.8),(0,-2.5,1.0),24)", "groups('clean','factory');hero((.35,-4.2,0),math.pi,'idle',2);friend((-.4,-4.2,0),math.pi,'idle',2);camera((.1,4.8,1.7),(0,-1.8,1.2),25)\n  for ob in DOORS:ob.location.z=DOOR_BASE[ob.name].z+.35")
s=s.replace("  groups('clean')\n  direction=", "  groups('clean','factory')\n  for ob in DOORS:ob.location.z=DOOR_BASE[ob.name].z+.35\n  direction=")
s=s.replace("camera((-3.55,6.4,2.05),(.1,1.9,1.3),26)", "camera((-1.1,5.4,1.8),(.1,1.3,1.15),26)")
s=s.replace("transforms=[CAM,H['root'],F['root'],BROOM,REMOTE,wreck,wreck2,roof,MACHINE,fixture]+DOORS+OLD_ROOFS", "transforms=[CAM,H['root'],F['root'],BROOM,REMOTE,wreck,wreck2,roof,MACHINE,fixture,road]+DOORS+OLD_ROOFS+SIDEWALKS")
p.write_text(s)
