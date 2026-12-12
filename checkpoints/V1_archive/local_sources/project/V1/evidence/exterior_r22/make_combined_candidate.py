from pathlib import Path
import json,hashlib,numpy as np
BASE=Path('/workspace/scratch/2a63329d9da4/project/V1');OUT=BASE/'evidence/exterior_r22'
s=(BASE/'build_roof_r21_candidate.py').read_text()
# Exact root-tested S02 contour patch, kept separate from global rig edits.
soft=(BASE/'build_cross_soft_candidate.py').read_text()
poly_header='def poly(name,pts,ma,depth=0,parent=None,outline=True,weight=.012):\n'
soft_block=soft.split(poly_header,1)[1].split("    if name in ['eyelid'",1)[0]
assert len(soft_block.splitlines())==8
s=s.replace(poly_header,poly_header+soft_block,1)
(OUT/'S02_CONTOUR_PATCH.txt').write_text(soft_block)
fit=json.loads((OUT/'S15_CAMERA_FIT.json').read_text());C=np.array(fit['camera']);target=np.array(fit['target']);lens=fit['lens']
fw=target-C;fw/=np.linalg.norm(fw);right=np.cross(fw,[0,0,1]);right/=np.linalg.norm(right);up=np.cross(right,fw)
u,v=.38,.90;ray=fw+(u-.5)*20.25/lens*right+(.5-v)*36/lens*up;edge=C+ray*(-C[2]/ray[2]);horiz=fw.copy();horiz[2]=0;horiz/=np.linalg.norm(horiz)
center=edge-right*1.10+horiz*.16;center[2]=3.4;angle=float(np.arctan2(right[1],right[0]))
# Neck fill is behind original head and collar geometry, only for the green actor.
s=s.replace("        self.head=empty(name+' head',(.065,-.055,1.41),self.body)","        self.neck=None\n        if friend:\n            self.neck=empty(name+' neck bridge',(.065,0,0),self.body)\n            poly('polo skin neck bridge',[(-.055,1.53),(.055,1.53),(.08,1.38),(-.08,1.38)],skin,.018,self.neck,False)\n        self.head=empty(name+' head',(.065,-.055,1.41),self.body)")
s=s.replace("        profile=gesture.startswith('highfive')", "        profile=gesture.startswith('highfive')\n        if self.neck:kf(self.neck,f,loc=(-.022 if profile else .065,0,0))")
# Existing pose controls are changed only when the S16 'remote' gesture is used.
s=s.replace("elif gesture=='remote':aa=[.1,.08];ff=[2.5,0]", "elif gesture=='remote':aa=[.55,.08];ff=[1.60,0]")
s=s.replace("closed_hand=gesture in ['cross','sweep'] or (gesture in ['jump','land'] and i==0)", "closed_hand=gesture in ['cross','sweep'] or (gesture in ['jump','land','remote'] and i==0)")
s=s.replace("            kf(self.hands[i],f,loc=", "            if gesture=='remote' and i==0:wrist=.15-aa[i]-ff[i]\n            kf(self.hands[i],f,loc=")
s=s.replace("gesture in ['headkneel','grimace','push','kneel']", "gesture in ['headkneel','grimace','push','kneel','remote']")
s=s.replace("gesture in ['headkneel','push','kneel']", "gesture in ['headkneel','push','kneel','remote']")
s=s.replace("        for i,eye in enumerate(self.eyes):", "        if gesture=='remote':closed=False\n        for i,eye in enumerate(self.eyes):")
s=s.replace("for ob in self.eye_inside[i]:kf(ob,f,scale=(.001,.001,.001)if closed else(1,1,1))", "for ob in self.eye_inside[i]:kf(ob,f,scale=(1,1,.40) if gesture=='remote' else (.001,.001,.001)if closed else(1,1,1))")
# Physical door-reveal slab, visible only in S15; its right edge is ray fitted.
slab="\n# R22 S15-only door occlusion: physical geometry, hidden for every other shot.\n"
slab+=f"s15_pillar=cube('S15 warehouse door reveal',{tuple(float(x)for x in center)!r},(2.2,.32,6.8),charcoal)\n"
slab+=f"s15_pillar.rotation_euler.z={angle!r};s15_pillar['r22_s15_occluder']=True\nvisible_range([s15_pillar],414,432)\n\n"
s=s.replace('# GARAGE: common layout for ruin and renovated state, staged at X=100.', slab+'# GARAGE: common layout for ruin and renovated state, staged at X=100.')
old="        cam_key(f,(XW+3.75,5.4,3.6),(XW+3.3,1.5,1.6),26)\n        hero_ext_back.pose(f,(XW+4.2,3.9,0),1.1,'idle',phase,1.35,billboard=.25);friend_ext.pose(f,(XW+3.2,1.4,0),2.85,'question',phase,1.0,billboard=.45);vis=[hero_ext_back,friend_ext]"
new=f"        cam_key(f,{tuple(fit['camera'])!r},{tuple(fit['target'])!r},{fit['lens']!r})\n        hero_ext_back.pose(f,(XW+4.2,3.9,0),1.1,'idle',phase,1.35,billboard=.25);friend_ext.pose(f,({fit['friend_x']!r},{fit['friend_y']!r},0),2.85,'question',phase,1.0,billboard=.45);vis=[hero_ext_back,friend_ext]"
assert old in s;s=s.replace(old,new)
s=s.replace("cam_key(f,(XW+3,2.1,2.0),(XW+3,5.1,1.85),43)", "cam_key(f,(46.8,1.8,2.9),(47.9,5.5,1.8),32.5)")
s=s.replace("hero_ext.pose(f,(XW+3.3,5.1,0),-.08,'remote',phase,1.2)", "hero_ext.pose(f,(XW+3.3,5.1,0),-.28,'remote',phase,1.2)")
s=s.replace("visible_range(descendants(remote),433,445)", "visible_range(descendants(remote),433,445)\nfor f,ss in [(1,1),(432,1),(433,.60),(445,.60),(446,1),(599,1)]:kf(remote,f,scale=(ss,)*3)")
s=s.replace("cam_key(f,(G+.8,10,2.1),(G+1.1,6.8,1.55),17.5)", "cam_key(f,(G-.5,10.8,2.0),(G+1.1,6.8,1.55),27)")
s=s.replace("a=-3.048;approach=", "a=math.atan2(-1.6,-4.0);approach=")
s=s.replace("a,'highfiveR',phase,1.25,contact=contact)", "a,'highfiveR',phase,1.05,contact=contact)")
path=BASE/'build_repair_r22_candidate.py';path.write_text(s)
meta={'revision':'R22_combined_candidate','base_R20_sha256':hashlib.sha256((BASE/'build.py').read_bytes()).hexdigest(),'base_R21_sha256':hashlib.sha256((BASE/'build_roof_r21_candidate.py').read_bytes()).hexdigest(),'candidate_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'s15_camera_fit':fit,'s15_pillar':{'ground_edge_target_uv':[u,v],'world_ground_edge':edge.tolist(),'center':center.tolist(),'rotation_z':angle,'dimensions':[2.2,.32,6.8],'visibility':[414,432]},'s16_camera':{'position':[46.8,1.8,2.9],'target':[47.9,5.5,1.8],'lens':32.5},'s16_pose':'Existing arm/forearm/wrist controls, curled grip, calm mouth, half-open eyes; root scale unchanged1.2, remote scale.6 only433–445','s23_camera':{'position':[99.5,10.8,2.0],'target':[101.1,6.8,1.55],'lens':27},'s23_stage':{'contact_center':[101.1,6.8],'axis_radians':float(np.arctan2(-1.6,-4.0)),'hero_scale':1.05,'friend_scale':1.05,'contact_frame':589,'timing_unchanged':True},'new_neck':'Green character only. Skin trapezoid behind existing head/collar; no original rig dimensions or existing vertices changed.','s02_contour_patch_sha256':hashlib.sha256(soft_block.encode()).hexdigest(),'planned_selective_ranges':[[12,35],[186,475],[506,531],[582,599]]}
(OUT/'R22_SOURCE_CHANGES.json').write_text(json.dumps(meta,indent=2)+'\n')
print(json.dumps({'candidate':str(path),'sha256':meta['candidate_sha256'],'pillar':meta['s15_pillar']},indent=2))
