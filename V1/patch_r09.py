from pathlib import Path
p=Path(__file__).with_name('build.py');s=p.read_text()
# Authored knee joints preserve editable lower-leg anatomy for the renovation actions.
s=s.replace("self.legs=[]\n        for side", "self.legs=[];self.shins=[]\n        for side")
a=s.index("            poly('trouser',");b=s.index("        poly('hoodie body'",a)
s=s[:a]+'''            poly('trouser thigh',[(-.13,.03),(.13,.03),(.105,-.32),(.075,-.37),(-.11,-.37),(-.14,-.31)],GREY,.018,leg,weight=.013)
            poly('trouser thigh light',[(-.02,.0),(.11,.0),(.08,-.32),(-.03,-.32)],GREY_L,.005,leg,False)
            shin=empty(name+f' knee {side}',(0,-.012,-.34),leg);self.shins.append(shin)
            poly('trouser shin',[(-.105,.03),(.10,.03),(.11,-.25),(.065,-.34),(-.12,-.33),(-.14,-.27)],GREY,.012,shin,weight=.012)
            poly('trouser shin light',[(-.02,.015),(.085,.015),(.08,-.25),(.02,-.30),(-.04,-.28)],GREY_L,.003,shin,False)
            poly('white sneaker',[(-.14,-.24),(.10,-.25),(.13,-.35),(.10,-.41),(-.17,-.41),(-.2,-.36)],SHOE,-.015,shin)
''' +s[b:]
s=s.replace("poly('head',face,skin,-.01,self.head,weight=.015)", "poly('head',face,HAIR if back else skin,-.01,self.head,weight=.013)")
s=s.replace("def pose(self,f,loc,face_angle=0,gesture='idle',phase=0,scale=1):", "def pose(self,f,loc,face_angle=0,gesture='idle',phase=0,scale=1,billboard=0):")
s=s.replace("        kf(self.root,f,loc=(loc[0],loc[1],loc[2]+bob),rot=(0,0,face_angle),scale=(scale,)*3)", "        pitch=0\n        if billboard:\n            d=cam.location-Vector((loc[0],loc[1],loc[2]+1.1*scale));pitch=-math.atan2(d.z,max(.1,math.hypot(d.x,d.y)))*billboard;face_angle=math.atan2(d.x,-d.y)\n        kf(self.root,f,loc=(loc[0],loc[1],loc[2]+bob),rot=(pitch,0,face_angle),scale=(scale,)*3)")
s=s.replace("elif gesture=='shrug':aa=[1.05,-1.05];ff=[1.0,-1.0]", "elif gesture=='shrug':aa=[.9,-.9];ff=[2.8,-2.8]")
s=s.replace("elif gesture=='head':aa=[2.6,-2.6];ff=[1.3,-1.3]", "elif gesture in ['head','headkneel']:aa=[2.6,-2.6];ff=[1.3,-1.3];legs=[1.2,-1.2] if gesture=='headkneel' else [0,0]")
s=s.replace("elif gesture=='sweep':aa=[-.75,.66];ff=[-.7,-.45];tilt=.04*math.sin(phase*7)", """elif gesture=='sweep':
            targetx=.33+math.sin(phase*10)*.075;aa=[];ff=[]
            for side,z in [(-1,1.16),(1,1.0)]:
                dx=targetx-side*.29;dz=z-1.28;L1=.35;L2=.31
                elbow=-math.acos(max(-.999,min(.999,(dx*dx+dz*dz-L1*L1-L2*L2)/(2*L1*L2))))
                aa.append(math.atan2(-dx,-dz)-math.atan2(L2*math.sin(elbow),L1+L2*math.cos(elbow)));ff.append(elbow)
""")
s=s.replace("elif gesture=='kneel':aa=[-.4,.35];ff=[-.7,.7];legs=[1.1,-1.1];tilt=.08", "elif gesture=='kneel':aa=[-.4,.35];ff=[-.7,.7];legs=[1.2,-1.2];tilt=.08")
s=s.replace("loc=(0,0,-.4 if gesture=='kneel' else 0)","loc=(0,0,-.25 if gesture in ['kneel','headkneel'] else 0)")
s=s.replace("kf(self.legs[i],f,rot=(0,legs[i],0))", "kf(self.legs[i],f,rot=(0,legs[i],0));kf(self.shins[i],f,rot=(0,-legs[i] if gesture in ['kneel','headkneel'] else (-.55*abs(math.sin(phase*17+i*math.pi)) if gesture=='run' else 0),0))")
s=s.replace("for x in [-23,-12,-1,11,22,36,57,68]:", "for x in [-28,-10,10,30,57,68]:")
needle="# Four distinct candidate facades around a consistent street, kept in separate cells."
s=s.replace(needle,"""# The accepted-property dialogue retains the observed nearby timber pole/signal.
cyl('park dialogue utility pole',(9.5,11.5,0),(9.5,11.5,8),.13,wood)
cube('park crossing signal',(6.8,10.2,1.8),(.32,.22,.66),metal,.055)
for z in [1.61,1.82,2.03]:cube('signal dark visor',(6.8,10.04,z),(.36,.24,.05),metal,.02)

"""+needle)
# Genuine appearance of the first property, matching the observed first handful of frames.
s=s.replace("cottage(0);mansion(20);modern(-20)", "cottage(0);mansion(20);modern(-20)\nvisible_range(house_stages[0],4,599)")
s=s.replace("hero_work=Cartoon('HERO_RENOVATE',(G,3,0))", "hero_work=Cartoon('HERO_RENOVATE',(G,3,0))\nhero_work_back=Cartoon('HERO_RENOVATE_BACK',(G,3,0),back=True)")
s=s.replace("friend_ext=Cartoon('FRIEND_AT_DOOR'", "hero_ext_back=Cartoon('HERO_AT_DOOR_BACK',(XW+3.3,5.15,0),back=True)\nfriend_ext=Cartoon('FRIEND_AT_DOOR'")
s=s.replace("chars=[hero,hero_back,hero_work,hero_ext,friend_ext,hero_final,friend_final]", "chars=[hero,hero_back,hero_work,hero_work_back,hero_ext,hero_ext_back,friend_ext,hero_final,friend_final]")
s=s.replace("lerp((18.7,-2.8,0),(-21.2,-2.8,0),u)","lerp((17.6,-2.8,0),(-22.2,-2.8,0),u)")
s=s.replace("hero_back.pose(f,(-21.2,-2.8,0)","hero_back.pose(f,(-22.2,-2.8,0)")
s=s.replace("cam_key(f,(8,4.3,2.05),(8,8,2.0),38)","cam_key(f,(8,5.0,2.0),(8,8,2.0),44)")
s=s.replace("cam_key(f,(G+.7,-1.5,2.4),(G,4,1.9),25);hero_work.pose(f,(G+.1,4,.0),0,'head'", "cam_key(f,(G+.7,-1.5,2.4),(G,4,1.9),35);hero_work.pose(f,(G+.1,4,.0),0,'headkneel'")
s=s.replace("hero_work.pose(f,(G+.35,3.5,0),0,'sweep',phase,1.25);vis=[hero_work]", "hero_work_back.pose(f,(G+.35,3.5,0),0,'sweep',phase,1.25);vis=[hero_work_back]")
s=s.replace("kf(broom,f,loc=(G+.35+math.sin(t*10)*.15,3.35,0),rot=(0,0,math.sin(t*10)*.08))", "kf(broom,f,loc=(G+.35+(.33+math.sin(t*10)*.075)*1.5625,3.35,.015),rot=(0,0,0))")
s=s.replace("hero_work.pose(f,(G,4,1.5*math.sin(math.pi*u)),0,'jump',phase,1.15);vis=[hero_work]", "hero_work_back.pose(f,(G,4,1.5*math.sin(math.pi*u)),0,'jump',phase,1.15);vis=[hero_work_back]")
s=s.replace("kf(broom,f,loc=(G,3.8,1.3+1.4*math.sin(math.pi*u)),rot=(0,-1.4,0))", "kf(broom,f,loc=(G+.7,3.8,2.2+1.5*math.sin(math.pi*u)),rot=(0,.1,0))")
s=s.replace("cyl('wood broom handle',(-.45,0,1.25),(.75,0,.12)","cyl('wood broom handle',(0,0,1.65),(0,0,.12)")
s=s.replace("cube('broom head',(.77,0,.10)","cube('broom head',(0,0,.10)")
s=s.replace("(.53+i*.021,0,.1),(.53+i*.021,0,.01)","(-.25+i*.021,0,.1),(-.25+i*.021,0,.01)")
s=s.replace("cam_key(f,(XW+2.3,5.3,5.7),(XW+1.9,2.0,.4),26)","cam_key(f,(XW+2.3,5.3,5.7),(XW+1.9,2.0,1.0),31)")
s=s.replace("hero_ext.pose(f,(XW+3.25,4.2,0),1.1,'idle',phase,1.18);friend_ext.pose(f,(XW+1.7,2.0,0),2.85,'shrug',phase,1.2);vis=[hero_ext,friend_ext]", "hero_ext_back.pose(f,(XW+3.25,4.2,0),1.1,'idle',phase,1.18,billboard=.8);friend_ext.pose(f,(XW+1.7,2.0,0),2.85,'shrug',phase,1.2,billboard=.8);vis=[hero_ext_back,friend_ext]")
p.write_text(s)
