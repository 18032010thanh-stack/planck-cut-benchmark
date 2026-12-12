from pathlib import Path
p=Path(__file__).with_name('build.py');s=p.read_text()
s=s.replace("if slug in ['nissan_skyline_r34']:f=BASE/'assets'/f'{slug}.glb'", "if slug=='nissan_gtr_r35':f=BASE/'assets/decoded/nissan_gtr_r35.glb'\n    elif slug=='nissan_skyline_r34':f=BASE/'assets'/f'{slug}.glb'")
s=s.replace("self.head=empty(name+' head',(0,-.055,1.41),self.body)","self.head=empty(name+' head',(.065,-.055,1.41),self.body)")
s=s.replace("self.head.scale.x=.60","self.head.scale.x=.68")
s=s.replace("face=[(-.23,.53),(-.25,.36),(-.24,.16),(-.18,.035),(-.08,-.02),(.08,-.02),(.19,.06),(.25,.2),(.25,.5),(.15,.59),(-.12,.6)]","face=[(-.23,.53),(-.25,.36),(-.24,.20),(-.21,.14),(-.15,.10),(-.07,.082),(.035,.085),(.13,.11),(.21,.16),(.25,.25),(.25,.5),(.15,.59),(-.12,.6)]")
s=s.replace("[(-.22,.49),(-.22,.18),(-.16,.06),(-.07,.015),(.075,.015),(.15,.08),(.19,.27),(.2,.5)]","[(-.22,.49),(-.22,.22),(-.17,.16),(-.07,.115),(.075,.12),(.16,.17),(.19,.30),(.2,.5)]")
s=s.replace("(0,-.07,.125)","(0,-.07,.18)")
s=s.replace("hair=[(-.26,.40),(-.29,.57),(-.23,.69),(-.08,.72),(.13,.7),(.26,.64),(.27,.50),(.24,.39),(.2,.51),(.09,.535),(-.01,.51),(-.11,.55),(-.23,.535)]","hair=[(-.26,.40),(-.27,.58),(-.15,.72),(.14,.715),(.27,.59),(.24,.42),(.20,.44),(.20,.53),(.07,.555),(-.01,.54),(-.09,.57),(-.23,.55)]")
# Closed eyelids form a downward, relaxed curve instead of a straight narrow slit.
s=s.replace("poly('eyelid',[(-.065,.024),(-.055,.038),(.055,.025),(.063,.005),(.04,-.009),(-.055,-.008)],BLACK,0,eye,False)","poly('eyelid',[(-.066,.018),(-.06,-.002),(-.035,-.016),(.007,-.018),(.04,-.009),(.065,.018),(.056,-.023),(.025,-.037),(-.022,-.036),(-.055,-.025)],BLACK,0,eye,False)")
# A dedicated articulated crossed-arm silhouette is used at the fixed dialogue cut.
needle="    def pose(self,f,loc,face_angle=0,gesture='idle',phase=0,scale=1):"
insert="""        self.crossed=empty(name+' crossed arm pose',parent=self.body)
        poly('cross lower sleeve',[(-.30,1.32),(-.44,1.21),(-.55,1.10),(-.57,1.02),(-.55,.96),(-.49,.94),(-.30,1.0),(.23,1.25),(.26,1.32),(.20,1.37),(.10,1.37),(-.30,1.12)],cloth,-.105,self.crossed,weight=.016)
        poly('cross shoulder right',[(.22,1.39),(.36,1.33),(.47,1.19),(.53,1.02),(.52,.91),(.46,.87),(.34,.94),(.21,1.13)],cloth,-.11,self.crossed,weight=.016)
        poly('cross far hand',[(-.30,1.26),(-.32,1.32),(-.26,1.38),(-.15,1.40),(-.09,1.36),(-.14,1.30)],skin,-.116,self.crossed,weight=.009)
        poly('cross gripping hand',[(.02,1.33),(.07,1.40),(.16,1.40),(.23,1.37),(.29,1.32),(.34,1.28),(.32,1.25),(.28,1.28),(.22,1.32),(.26,1.26),(.22,1.25),(.17,1.30),(.19,1.25),(.15,1.24),(.09,1.29)],skin,-.12,self.crossed,weight=.008)
        poly('cross near forearm',[(-.25,1.40),(-.31,1.37),(-.34,1.32),(-.34,1.26),(-.30,1.20),(.35,.91),(.45,.88),(.51,.93),(.53,1.0),(.49,1.09),(.38,1.16),(-.12,1.39)],cloth,-.135,self.crossed,weight=.017)
        poly('cross sleeve shaded edge',[(-.32,1.27),(-.28,1.22),(.38,.94),(.46,.92),(.50,.98),(.49,1.03),(.43,1.01),(-.24,1.32)],RED_D if not friend else GREEN,-.141,self.crossed,False)
        # Original profile artwork, still native mesh/curve geometry, faces camera-right.
        self.profile=empty(name+' side profile',(.01,-.08,1.41),self.body)
        pf=[(-.20,.53),(-.21,.22),(-.15,.12),(-.05,.08),(.13,.10),(.19,.16),(.17,.23),(.24,.245),(.21,.28),(.30,.31),(.23,.37),(.21,.51),(.10,.61),(-.12,.61)]
        poly('profile face',pf,skin,-.02,self.profile,weight=.013)
        poly('profile angular hair',[(-.21,.32),(-.25,.58),(-.18,.70),(.13,.70),(.23,.61),(.24,.49),(.13,.51),(.04,.55),(-.08,.53),(-.08,.36)],HAIR,-.03,self.profile,weight=.013)
        oval('profile ear',-.09,.31,.038,.057,skin,-.045,self.profile,True)
        line('profile brow',[(.10,-.06,.43),(.16,-.06,.44),(.21,-.06,.42)],BLACK,.01,self.profile)
        line('profile closed eye',[(.11,-.06,.37),(.16,-.06,.35),(.21,-.06,.37)],BLACK,.009,self.profile)
        line('profile smile',[(.13,-.065,.20),(.18,-.065,.20),(.20,-.065,.22)],BLACK,.007,self.profile)
"""
s=s.replace(needle,insert+needle)
s=s.replace("elif gesture=='highfiveL':aa=[-.08,-2.65];ff=[.0,.55]","elif gesture=='highfiveL':aa=[-.08,-2.30];ff=[.0,-.50]")
s=s.replace("elif gesture=='highfiveR':aa=[2.65,.08];ff=[-.55,0]","elif gesture=='highfiveR':aa=[2.30,.08];ff=[.50,0]")
s=s.replace("w=max(0,min(1,(phase-24.208)/.35));w=w*w*(3-2*w)\n            aa=[a*w+b*(1-w)for a,b in zip(aa,[-.08,.08])];ff=[a*w for a in ff]", "w=smooth((f-588)/4)\n            pre_a=[2.9,-.65] if gesture=='highfiveL' else [1.8,.08];pre_f=[1.0,-.4] if gesture=='highfiveL' else [.9,0]\n            aa=[a*w+b*(1-w)for a,b in zip(aa,pre_a)];ff=[a*w+b*(1-w)for a,b in zip(ff,pre_f)]")
s=s.replace("kf(self.body,f,loc=(0,0,-.4 if gesture=='kneel' else 0),rot=(0,tilt,.0))", "profile=gesture.startswith('highfive')\n        kf(self.body,f,loc=(0,0,-.4 if gesture=='kneel' else 0),rot=(0,tilt,.0),scale=(.90 if profile else 1.25,1,1))\n        kf(self.head,f,scale=(.001,.001,.001) if profile else (.68,1,1))\n        kf(self.profile,f,scale=((-1 if gesture=='highfiveR' else 1),1,1) if profile else (.001,.001,.001))\n        kf(self.crossed,f,scale=(1,1,1) if gesture=='cross' else (.001,.001,.001))")
s=s.replace("kf(self.arms[i],f,rot=(0,aa[i],0));", "kf(self.arms[i],f,rot=(0,aa[i],0),scale=(.001,.001,.001) if gesture=='cross' else (1,1,1));")
s=s.replace("wrist=(-1.0*w if i==1 and gesture=='highfiveL' else 1.0*w if i==0 and gesture=='highfiveR' else 0)","wrist=(-.2*w if i==1 and gesture=='highfiveL' else .2*w if i==0 and gesture=='highfiveR' else 0)")
s=s.replace("if self.mouth:kf(self.mouth,f,scale=(.001,.001,.001) if gesture=='cross' else (1,.999,.65+.25*math.sin(phase*16)**2))","if self.mouth:kf(self.mouth,f,scale=(1.08,.999,.65+.25*math.sin(phase*16)**2))")
s=s.replace("if self.frown:kf(self.frown,f,scale=(1,1,1) if gesture=='cross' else (.001,.001,.001))","if self.frown:kf(self.frown,f,scale=(.001,.001,.001))")
s=s.replace("kf(eye,f,scale=(1,1,.4 if closed else 1))","kf(eye,f,scale=(1,1,1 if closed else .7))")
s=s.replace(".365 if gesture=='cross' else .4", ".43 if gesture=='cross' else .4")
s=s.replace("(.12 if i==0 else -.12) if gesture=='cross' else 0", "(-.10 if i==0 else .10) if gesture=='cross' else 0")
s=s.replace("cam_key(f,(8,4.75,2.0),(8,8,2.0),45)","cam_key(f,(8,4.85,2.06),(8,8,2.06),47)")
s=s.replace("for i in range(22):\n    big=i%5==0", "for i in range(60):\n    big=i%12==0")
s=s.replace("random.uniform(1.4,10.4)","random.uniform(-.4,10.4)")
s=s.replace("random.uniform(.35,.60)","random.uniform(.19,.43)")
s=s.replace("lerp((G+.3,-1.8,2.2),(G+.8,.0,2.1),u),(G+.4,7.9,1.15),17", "lerp((G-1.0,-1.8,2.2),(G-.4,.0,2.1),u),(G+1.1,7.9,1.15),18")
a=s.index("car=import_asset('nissan_skyline_r34'");b=s.index("# Existing CC0 supercar",a)
s=s[:a]+"""car=import_asset('nissan_gtr_r35',(G-1.25,3.9,.02),math.pi,1.0)
# Preserve the source R35 body/cabin/wheels and its UV detail. Repaint only named paint.
for o in descendants(car):
    if o.type=='MESH':
        if 'rollcage' in o.name.lower():o.hide_render=True
        if 'spoiler_lw' in o.name.lower():o.scale.x*=.78
        for ma in o.data.materials:
            if not ma or not ma.use_nodes:continue
            n=ma.node_tree.nodes.get('Principled BSDF')
            if not n:continue
            if ma.name.startswith('r35_paint'):
                for link in list(n.inputs['Base Color'].links):ma.node_tree.links.remove(link)
                n.inputs['Base Color'].default_value=(.30,.32,.34,1);n.inputs['Metallic'].default_value=.82;n.inputs['Roughness'].default_value=.24
            if ma.name.startswith('r35_glass'):
                n.inputs['Base Color'].default_value=(.018,.025,.032,1);n.inputs['Alpha'].default_value=1;n.inputs['Transmission Weight'].default_value=.42;n.inputs['Roughness'].default_value=.16
for xx in [-.94,.94]:cube('V1 red lower trim',(xx,0,.22),(.025,3.4,.03),RED,.006,car)
"""+s[b:]
s=s.replace("elif f<=367:","elif f<=366:")
s=s.replace("[(1,185),(368,475)]", "[(1,185),(367,475)]")
s=s.replace("[(186,367),(476,599)]", "[(186,366),(476,599)]")
s=s.replace("cam_key(f,(G+1.6,11.0,2.1),(G+1.6,6.4,1.65),28)\n        hero_final.pose(f,(G+2.65,6.4,0),math.pi,'highfiveL',phase,1.15);friend_final.pose(f,(G+.55,6.4,0),math.pi,'highfiveR',phase,1.15)","cam_key(f,(G-3.5,8.6,2.5),(G+.8,5.4,1.65),31)\n        hero_final.pose(f,(G+1.55,6.3,0),-2.21,'highfiveL',phase,1.15);friend_final.pose(f,(G+.45,4.7,0),-2.21,'highfiveR',phase,1.15)")
s=s.replace("Hero Nissan Skyline R34 is a licensed earlier-generation substitute for the reference R35; model source attribution retained.","Hero Nissan R35 uses Black Snow CC BY 4.0 asset with original geometry, silver material edits and a narrower source wing.")
# Background plate continues the true S07 camera move for the exact dissolve.
needle="    sc.render.film_transparent=True;sc.render.image_settings.color_mode='RGBA'\n    for f in range(141,162):"
repl="""    warehouse_dir=OUT/'warehouse_plates';warehouse_dir.mkdir(exist_ok=True)
    for f in range(155,162):
        sc.frame_set(154)
        t=(f-1)/24
        cam_key(f,lerp((XW-8,-8,2.3),(XW-6,-5.5,2.4),(t-4.98)/1.22),(XW,9,3.1),24)
        sc.render.filepath=str(warehouse_dir/f'frame_{f:04d}.png');bpy.ops.render.render(write_still=True)
    sc.render.film_transparent=True;sc.render.image_settings.color_mode='RGBA'
    for f in range(141,162):"""
s=s.replace(needle,repl)
p.write_text(s)
