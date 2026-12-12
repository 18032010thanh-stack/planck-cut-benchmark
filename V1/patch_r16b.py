from pathlib import Path
p=Path(__file__).with_name('build.py');s=p.read_text()
def rep(a,b):
 global s
 assert a in s,a[:100];s=s.replace(a,b,1)
rep("cube('warehouse entrance sidepanel',(XW+3.75,5.9,2.8),(4.5,.3,5.6),concrete)","cube('person door left solid pier',(XW+2.125,5.9,2.8),(1.25,.3,5.6),concrete)\ncube('person door right solid pier',(XW+5.025,5.9,2.8),(1.95,.3,5.6),concrete)\ncube('person door lintel',(XW+3.4,5.9,4.05),(1.3,.3,3.1),concrete)")
rep("cube('person doorway',(XW+3.4,5.64,1.25),(1.25,.12,2.5),metal,.025)\ncyl('silver door handle',(XW+3.83,5.55,1.1),(XW+3.83,5.40,1.1),.065,silver)","person_door=empty('person door hinge',(XW+4.025,5.64,0))\ncube('person door leaf',(-.625,0,1.25),(1.25,.12,2.5),metal,.025,person_door)\ncyl('silver door handle',(-1.1,-.1,1.1),(-1.1,-.22,1.1),.045,silver,16,person_door)\nkf(person_door,1,rot=(0,0,0));kf(person_door,366,rot=(0,0,0));kf(person_door,367,rot=(0,0,math.pi/2))")
rep("cam_key(f,(XW+1.2,6.25,4.1),(XW+1.65,1.95,1.7),26)\n        hero_ext_back.pose(f,(XW+2.5,4.0,0),1.1,'idle',phase,1.18,billboard=.25);friend_ext.pose(f,(XW+1.7,2.0,0),2.85,'question',phase,1.2,billboard=.45)","cam_key(f,(XW+3.75,5.4,3.6),(XW+3.3,1.5,1.6),26)\n        hero_ext_back.pose(f,(XW+4.2,3.9,0),1.1,'idle',phase,1.35,billboard=.25);friend_ext.pose(f,(XW+3.2,1.4,0),2.85,'question',phase,1.2,billboard=.45)")
s=s.replace("smooth((f-586)/3)","smooth((f-588)/1)")
rep("'back':[(294,(G-3,8.1,0)),(301,(G-7,-6,0))],\n    'front':[(301,(G-2.3,3,0)),(308,(G-7.3,-6,0))]}","'back':[(308,(G-3,8.1,0)),(310,(G-4.5,-6,0))],\n    'front':[(301,(G-2.3,3,0)),(307,(G-4.5,-6,0))]}")
rep("machine_routes=[[(308,(G+3.3,6.7,.01)),(317,(G+3.4,-6,.01))],[(319,(G-1.5,9.7,.01)),(327,(G-2,-6,.01))]]", "machine_routes=[[(311,(G+3.3,6.7,.01)),(314,(G+3.3,6.7,.01)),(317,(G+3.4,-6,.01))],[(318,(G-1.5,9.7,.01)),(323,(G-1.5,9.7,.01)),(327,(G-2,-6,.01))]]")
rep("    elif f<=308:\n        key='back' if f<=300 else 'front';q=sampled_path(f,car_routes[key])", "    elif f<=300:\n        cam_key(f,(G-1,-2.5,2.4),(G+.8,7.5,2.5),18.5)\n        pos=sampled_path(f,[(294,(G+.5,5.8,0)),(299,(G+2.3,6.3,0)),(300,(G+2.3,6.3,0))]);hero_work_back.pose(f,pos,0,'kneel',phase,1.05);vis=[hero_work_back]\n    elif f<=310:\n        key='front' if f<=307 else 'back';q=sampled_path(f,car_routes[key])")
rep("side=-1 if idx==0 else 1;pos=(q[0]+side*.95,q[1]-.35,0)\n        hero_work.pose(f,pos,0,'kneel',phase,1.0,contact=(q[0]+side*.32,q[1]-.43,.85))", "side=-1 if idx==0 else 1;offset=.95 if idx==0 else 1.35;pos=(q[0]+side*offset,q[1]-.35,0)\n        hero_work.pose(f,pos,0,'kneel',phase,1.0,contact=(q[0]+side*(offset-.63),q[1]-.43,.85))")
rep('for f in range(294,309):','for f in range(301,311):')
rep('visible_range(descendants(wreck2),1,301);visible_range(descendants(wreck),1,308)','visible_range(descendants(wreck2),1,310);visible_range(descendants(wreck),1,307)')
rep("if gesture in ['headkneel','grimace'] else (1.08", "if gesture in ['headkneel','grimace','push','kneel'] else (1.08")
rep("if self.calm:kf(self.calm,f,scale=(1,1,1) if gesture=='headkneel' else", "if self.calm:kf(self.calm,f,scale=(1,1,1) if gesture in ['headkneel','push','kneel'] else")
p.write_text(s)
