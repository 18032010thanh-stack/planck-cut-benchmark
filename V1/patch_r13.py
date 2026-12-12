from pathlib import Path
p=Path(__file__).with_name('build.py');s=p.read_text()
s=s.replace("self.legs=[];self.shins=[]", "self.legs=[];self.shins=[];self.feet=[]")
s=s.replace("poly('white sneaker',[(-.14,-.24),(.10,-.25),(.13,-.35),(.10,-.41),(-.17,-.41),(-.2,-.36)],SHOE,-.015,shin)","foot=empty(name+f' ankle {side}',(0,-.015,-.34),shin);self.feet.append(foot)\n            poly('white sneaker',[(-.14,.10),(.10,.09),(.13,-.01),(.10,-.07),(-.17,-.07),(-.2,-.02)],SHOE,0,foot)")
s=s.replace("poly('head',face,HAIR if back else skin,-.01,self.head,weight=.013)","self.face_mesh=poly('head',face,HAIR if back else skin,-.01,self.head,weight=.013)")
s=s.replace("def pose(self,f,loc,face_angle=0,gesture='idle',phase=0,scale=1,billboard=0):", "def pose(self,f,loc,face_angle=0,gesture='idle',phase=0,scale=1,billboard=0,contact=None):")
s=s.replace("        aa=[-.08,.08];ff=[0,0];legs=[0,0];tilt=0", "        aa=[-.08,.08];ff=[0,0];legs=[0,0];tilt=0;temple_wrists=[0,0];contact_wrists=[0,0]\n        portrait=(12<=f<=35 or 54<=f<=68 or 86<=f<=117 or 141<=f<=199 or 433<=f<=445)")
s=s.replace("legs=[.15,-1.45] if gesture=='headkneel' else [0,0]", "legs=[.10,-math.pi/2] if gesture=='headkneel' else [0,0]")
needle="        if gesture.startswith('highfive'):\n            w=smooth((f-588)/4)"
replacement="""        if gesture=='headkneel':
            # Palm centres are derived from the actual authored face bounds after
            # the full-body head rescale. The wrists solve a two-link arm chain.
            xs=[v.co.x for v in self.face_mesh.data.vertices];zs=[v.co.z for v in self.face_mesh.data.vertices]
            for i,side in enumerate([-1,1]):
                finger_angle=-2.8 if side<0 else 2.8
                tx=self.head.location.x+((min(xs)+.035) if side<0 else (max(xs)-.035))*.76
                tz=self.head.location.z+(min(zs)+(max(zs)-min(zs))*.72)*.70
                tx-=(-math.sin(finger_angle)*.06);tz-=(-math.cos(finger_angle)*.06)
                dx=tx-side*.29;dz=tz-1.28;L1=.35;L2=.265
                e=(1 if side<0 else -1)*math.acos(max(-.999,min(.999,(dx*dx+dz*dz-L1*L1-L2*L2)/(2*L1*L2))))
                a=math.atan2(-dx,-dz)-math.atan2(L2*math.sin(e),L1+L2*math.cos(e));aa[i]=a;ff[i]=e;temple_wrists[i]=finger_angle-a-e
        if gesture.startswith('highfive'):
            if contact is not None:
                i=1 if gesture=='highfiveL' else 0;side=1 if i==1 else -1
                delta=Vector(contact)-Vector((loc[0],loc[1],loc[2]+bob))
                tx=(delta.x*math.cos(face_angle)+delta.y*math.sin(face_angle))/(scale*.88)
                tz=delta.z/(scale*1.1)-.06
                dx=tx-side*.29;dz=tz-1.28;L1=.35;L2=.265
                e=(-1 if i==1 else 1)*math.acos(max(-.999,min(.999,(dx*dx+dz*dz-L1*L1-L2*L2)/(2*L1*L2))))
                a=math.atan2(-dx,-dz)-math.atan2(L2*math.sin(e),L1+L2*math.cos(e));aa[i]=a;ff[i]=e
                contact_wrists[i]=(-math.pi if i==1 else math.pi)-a-e
            w=smooth((f-588)/4)"""
s=s.replace(needle,replacement)
s=s.replace("        kf(self.body,f,loc=(0,0,-.25 if gesture=='kneel' else -.15 if gesture=='headkneel' else 0)","        body_drop=((.10-(loc[2]+bob))/scale - 1.1*(.76-.34*math.cos(.10))) if gesture=='headkneel' else -.25 if gesture=='kneel' else 0\n        kf(self.body,f,loc=(0,0,body_drop)")
old="kf(self.legs[i],f,rot=(0,legs[i],0));kf(self.shins[i],f,rot=(0,(-1.25 if i==0 else 1.5) if gesture=='headkneel' else -legs[i] if gesture=='kneel' or profile else (-.55*abs(math.sin(phase*17+i*math.pi)) if gesture=='run' else 0),0))"
new="kf(self.legs[i],f,rot=(0,legs[i],0))\n            shin_angle=(-math.pi/2-.10 if i==0 else math.pi/2) if gesture=='headkneel' else -legs[i] if gesture=='kneel' or profile else (-.55*abs(math.sin(phase*17+i*math.pi)) if gesture=='run' else 0)\n            kf(self.shins[i],f,rot=(0,shin_angle,0));kf(self.feet[i],f,rot=(0,-legs[i]-shin_angle if gesture=='headkneel' else 0,0))"
if old not in s:raise SystemExit('missing knee replacement target')
s=s.replace(old,new)
s=s.replace("wrist=(-.2*w if i==1 and gesture=='highfiveL' else .2*w if i==0 and gesture=='highfiveR' else 0)","wrist=temple_wrists[i] if gesture=='headkneel' else contact_wrists[i]*w if profile and contact is not None else (-.2*w if i==1 and gesture=='highfiveL' else .2*w if i==0 and gesture=='highfiveR' else 0)")
s=s.replace("loc=(0,.03 if gesture=='cross' else -.025,-.265)","loc=(0,.03 if gesture=='cross' else (-.07/scale+.045) if profile and contact is not None else -.025,-.265)")
# Across-road park is real geometry in the outgoing high-angle street view.
needle="for x in [-28,-10,10,30,57,68]:"
s=s.replace(needle,"""cube('opposite roadside park',(45,-18,-.11),(54,24,.15),grass)
for xx in [35,41,47,53,59]:import_asset('plane-tree',(xx,-10,0),random.random()*6,.5)
for xx in [39,53]:
    cyl('opposite street utility pole',(xx,-6.9,0),(xx,-6.9,8),.12,wood)
    cube('opposite pole crossarm',(xx,-6.9,7.5),(2.6,.14,.14),wood)
for yy in [-7.3,-6.9,-6.5]:line('opposite street overhead cable',[(29,yy,7.3),(39,yy,7.5),(46,yy,7.2),(53,yy,7.5),(65,yy,7.2)],metal,.012)
"""+needle)
# Physically move the camera into the aisle in front of the rack; it remains in scene.
s=s.replace("bench=import_asset('weight-bench',(G-2.0,8.3,0)","bench=import_asset('weight-bench',(G+.4,8.2,0)")
s=s.replace("for x in range(5):\n    for y in range(4):cube('rubber tile'", "for x in range(9):\n    for y in range(4):cube('rubber tile'")
s=s.replace("cam_key(f,(G-4.5,9.1,2.5),(G+.8,7.4,1.65),31)\n        hero_final.pose(f,(G+1.014,8.066,0),-1.881,'highfiveL',phase,1.15);friend_final.pose(f,(G+.586,6.734,0),-1.881,'highfiveR',phase,1.2)","cam_key(f,(G-1.6,9.0,2.25),(G+1,6.9,1.5),16.5)\n        hero_final.pose(f,(G+1.402,7.411,0),-2.237,'highfiveL',phase,1.05,contact=(G+1,6.9,2.05));friend_final.pose(f,(G+.598,6.389,0),-2.237,'highfiveR',phase,1.25,contact=(G+1,6.9,2.05))")
p.write_text(s)
