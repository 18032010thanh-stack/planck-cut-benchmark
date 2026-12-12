from pathlib import Path
p=Path(__file__).with_name('build.py');s=p.read_text()
# Back view hair/nape and crossed arms are authored back artwork, not a blank face.
s=s.replace("self.face_mesh=poly('head',face,HAIR if back else skin,-.01,self.head,weight=.013)","self.face_mesh=poly('head',face,skin,-.01,self.head,weight=.013)")
s=s.replace("        self.eyes=[];self.eye_inside=[];self.brows=[];self.mouth=None;self.frown=None", "        if back:poly('back hair and nape',[(-.27,.57),(-.15,.72),(.14,.715),(.27,.59),(.24,.29),(.10,.24),(-.15,.23),(-.24,.27)],HAIR,-.052,self.head,weight=.013)\n        self.eyes=[];self.eye_inside=[];self.brows=[];self.mouth=None;self.frown=None")
s=s.replace("        # Original profile artwork, still native mesh/curve geometry, faces camera-right.", """        self.crossedback=empty(name+' rear crossed arms',parent=self.body)
        poly('back folded left sleeve',[(-.24,1.35),(-.35,1.30),(-.43,1.18),(-.44,1.09),(-.38,1.04),(-.25,1.10),(-.17,1.23)],cloth,-.065,self.crossedback,weight=.015)
        poly('back folded right sleeve',[(.20,1.35),(.33,1.32),(.44,1.21),(.47,1.13),(.45,1.07),(.39,1.04),(.24,1.10),(.13,1.24)],cloth,-.065,self.crossedback,weight=.015)
        poly('back folded hand',[(.21,1.34),(.24,1.40),(.30,1.40),(.35,1.36),(.37,1.30),(.33,1.29),(.30,1.34),(.28,1.31)],skin,-.07,self.crossedback,weight=.007)
        if back:poly('rear hanging hood',[(-.23,1.41),(-.17,1.46),(.19,1.44),(.25,1.39),(.18,1.25),(.06,1.20),(-.07,1.20),(-.18,1.27)],cloth,-.08,self.body,weight=.013)
        # Original profile artwork, still native mesh/curve geometry, faces camera-right.
""")
s=s.replace("scale=(.65,1,.85) if gesture=='cross' else (.001,.001,.001))", "scale=(.65,1,.85) if gesture=='cross' and not self.back else (.001,.001,.001))\n        kf(self.crossedback,f,scale=(.85,1,1) if gesture=='cross' and self.back else (.001,.001,.001))")
# Move utility poles clear of all property facade centres.
s=s.replace("for x in [-18,0,18]:", "for x in [-13,9,31]:")
s=s.replace("[(-35,7+j,7.5),(-18,7+j,7.2),(0,7+j,7.5),(18,7+j,7.2),(35,7+j,7.5)]", "[(-35,7+j,7.3),(-13,7+j,7.5),(9,7+j,7.5),(31,7+j,7.5),(55,7+j,7.3)]")
s=s.replace("for x in [-19,3,24]:", "for x in [-19,7,29]:")
a=s.index('def cottage(x):');b=s.index('def mansion(x):',a)
s=s[:a]+'''def cottage(x):
    objs0=set(bpy.data.objects)
    cube('cottage clapboard house',(x,12.4,1.6),(6,4.8,3.2),whiteplaster)
    # Correct opposing gable slopes: inner edges meet at the ridge, outer edges descend.
    for side in [-1,1]:
        r=cube('main cottage gable roof',(x+side*1.5,12.4,4.6),(4.4,5.4,.15),charcoal);r.rotation_euler.y=side*math.pi/4
    poly('main cottage triangular gable',[(x-3,3.1),(x+3,3.1),(x,6.1)],whiteplaster,9.97,None,False)
    for z in [i*.15 for i in range(1,41)]:
        w=6 if z<=3.1 else max(.05,6*(1-(z-3.1)/3))
        cube('cottage clapboard course',(x,9.94,z),(w,.035,.015),concrete)
    window(x+.15,9.89,4.08,.70,.88,whiteplaster)
    for dx in [-.12,.12]:cube('attic window sash',(x+.15+dx,9.83,4.08),(.022,.035,.85),whiteplaster)
    for z in [3.87,4.08,4.29]:cube('attic glazing bar',(x+.15,9.82,z),(.69,.035,.02),whiteplaster)
    # Smaller projecting front gable with the distinctive arched window.
    cube('cottage left front bay',(x-1.9,9.4,1.4),(2.2,1.3,2.8),whiteplaster)
    poly('left cottage gable',[(x-3,2.8),(x-.8,2.8),(x-1.9,4.0)],whiteplaster,8.73,None,False)
    for side in [-1,1]:
        r=cube('left bay gable roof',(x-1.9+side*.57,9.4,3.4),(1.78,1.6,.12),charcoal);r.rotation_euler.y=side*math.atan2(1.2,1.1)
    for z in [i*.15 for i in range(1,26)]:
        w=2.2 if z<=2.8 else max(.03,2.2*(1-(z-2.8)/1.2))
        cube('bay clapboard course',(x-1.9,8.70,z),(w,.035,.014),concrete)
    arched_window(x-1.9,8.65,1.55,1.2,1.6)
    for xx in [x-2.1,x-1.7]:cube('arched window vertical sash',(xx,8.58,1.55),(.028,.04,1.6),whiteplaster)
    for zz in [1.05,1.55,2.05]:cube('arched window horizontal sash',(x-1.9,8.57,zz),(1.18,.04,.028),whiteplaster)
    # Recessed right porch, two posts, a glazed door and timber deck.
    cube('right porch timber deck',(x+1.0,9.25,.20),(3.8,1.8,.25),wood)
    for xx in [x-.58,x+2.7]:cube('right porch square post',(xx,8.55,1.65),(.12,.12,2.7),whiteplaster,.012)
    r=cube('right porch lean-to roof',(x+1.0,9.2,3.08),(3.8,1.9,.14),charcoal);r.rotation_euler.x=.14
    cube('white glazed entrance door',(x+.25,9.88,1.43),(.78,.09,2.32),whiteplaster,.008)
    cube('door glass',(x+.25,9.82,1.78),(.50,.018,1.25),glass)
    for dx in [-.08,.08]:cube('door glass sash',(x+.25+dx,9.79,1.78),(.018,.025,1.25),whiteplaster)
    for zz in [1.4,1.78,2.15]:cube('door glazing bar',(x+.25,9.78,zz),(.5,.025,.018),whiteplaster)
    cyl('cottage door handle',(x+.52,9.78,1.35),(x+.52,9.72,1.35),.025,silver,12)
    for i in range(2):cube('porch access step',(x+.25,8.2-i*.22,.12-i*.045),(1.2,.45,.15),concrete)
    for xx in [x-7+i*.22 for i in range(65)]:cube('cottage rear picket',(xx,15.1,.85),(.17,.06,1.7),whiteplaster)
    house_stages.append(list(set(bpy.data.objects)-objs0))
''' +s[b:]
old="    roof=cube('slate mansard roof',(x,13,7.15),(10.7,6.8,.6),charcoal,.2)"
new="""    me=bpy.data.meshes.new('sloping mansard shell');me.from_pydata([(x+xx,yy,zz)for xx,yy,zz in [(-5.35,9.6,6.95),(5.35,9.6,6.95),(5.35,16.4,6.95),(-5.35,16.4,6.95),(-4.6,10.5,8.3),(4.6,10.5,8.3),(4.6,15.5,8.3),(-4.6,15.5,8.3)]],[],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]);roof=bpy.data.objects.new('actual sloping slate mansard',me);sc.collection.objects.link(roof);me.materials.append(charcoal)
    cube('mansion roof balustrade rail',(x,9.3,7.39),(10.5,.16,.13),whiteplaster,.02)
    for xx in [x-5+i*.32 for i in range(32)]:
        cyl('roof baluster',(xx,9.3,6.87),(xx,9.3,7.33),.037,whiteplaster,10)
    cube('front dormer',(x-3.8,9.77,7.63),(1.25,.52,.90),whiteplaster,.08)
    line('dormer arched crown',[(x-3.8+.73*math.cos(i*math.pi/24),9.43,7.85+.5*math.sin(i*math.pi/24))for i in range(25)],whiteplaster,.085)
    oval('oval dormer glazing',x-3.8,7.67,.22,.30,glass,9.48,None,True)
    cube('mansion stone terrace',(x,8.9,.25),(10.5,2.2,.5),concrete)
    for xx in [x-4.9+i*.32 for i in range(26)]:cyl('terrace baluster',(xx,7.9,.5),(xx,7.9,1.15),.04,whiteplaster,12)
    cube('terrace handrail',(x-.8,7.9,1.22),(8.3,.17,.13),whiteplaster,.02)
    for i in range(3):cube('mansion entrance step',(x+4,7.45-i*.35,.42-i*.13),(1.7,.5,.20),concrete)
"""
s=s.replace(old,new)
# Distinct OTS framing for the subsequent two houses, based on exact frames47/82.
s=s.replace("cam_key(f,(-1.2,-5.8,2.1),(0,10,2),27);hero_back.pose(f,(-2,-3.3,0),0,'point',phase,1.3)", "cam_key(f,(-1.2,-5.8,2.7),(0,10,2),27);hero_back.pose(f,(-1.8,-2.6,0),0,'cross',phase,1.1)")
s=s.replace("cam_key(f,(18.4,-4.8,2.0),(20,11,3.2),26);hero_back.pose(f,(17.65,-2.8,0),0,'point',phase,1.25)", "cam_key(f,(18.4,-4.8,2.7),(20,11,2.0),26);hero_back.pose(f,(17.92,-1.7,0),0,'cross',phase,1.1)")
s=s.replace("lerp((18.4,-4.8,2),(-21.3,-4.8,2),u),lerp((20,11,3.3),(-20,11,3.3),u),25);hero_back.pose(f,lerp((17.6,-2.8,0),(-22.2,-2.8,0),u),0,'point',phase,1.4)", "lerp((18.4,-4.8,2.7),(-21.4,-4.8,2.75),u),lerp((20,11,2.0),(-20,11,2.0),u),25);hero_back.pose(f,lerp((17.92,-1.7,0),(-21.87,-2.1,0),u),0,'cross',phase,1.1)")
s=s.replace("cam_key(f,(-21.4,-4.8,2),(-20,11,3),25);hero_back.pose(f,(-22.2,-2.8,0),0,'point',phase,1.4)", "cam_key(f,(-21.4,-4.8,2.75),(-20,11,2.0),25);hero_back.pose(f,(-21.87,-2.1,0),0,'cross',phase,1.1)")
p.write_text(s)
