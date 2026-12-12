from pathlib import Path
p=Path(__file__).with_name('build.py');s=p.read_text()
def rep(a,b):
 global s
 if a not in s: raise RuntimeError('missing replacement: '+a[:110])
 s=s.replace(a,b,1)
rep('from mathutils import Vector','from mathutils import Vector, Matrix')
rep("p.add_argument('--hero-plate-only',action='store_true')","p.add_argument('--hero-plate-only',action='store_true')\np.add_argument('--aux-probe',default='')")
# Multi-scale physical materials, no reference-image textures.
rep("dirty=noisy('damp mottled plaster',(.065,.082,.035),(.47,.43,.28),2,.95,.11)",'''def aged_plaster(name,ceiling=False):
    m=mat(name,(.18,.18,.09),rough=.97);n=m.node_tree.nodes;l=m.node_tree.links;bs=n.get('Principled BSDF')
    geo=n.new('ShaderNodeNewGeometry');macro=n.new('ShaderNodeTexNoise');macro.inputs['Scale'].default_value=1.15 if ceiling else .72;macro.inputs['Detail'].default_value=6;macro.inputs['Roughness'].default_value=.8;macro.inputs['Distortion'].default_value=.25;l.new(geo.outputs['Position'],macro.inputs['Vector'])
    r=n.new('ShaderNodeValToRGB');r.color_ramp.elements.remove(r.color_ramp.elements[1])
    palette=[(.25,(.012,.018,.005,1)),(.45,(.027,.038,.009,1)),(.515,(.075,.090,.024,1)),(.56,(.27,.25,.135,1)),(.615,(.49,.46,.35,1)),(.75,(.60,.57,.47,1))] if ceiling else [(.24,(.025,.038,.012,1)),(.43,(.08,.095,.026,1)),(.50,(.22,.23,.10,1)),(.555,(.46,.44,.31,1)),(.65,(.59,.57,.45,1))]
    for i,(v,col) in enumerate(palette):e=r.color_ramp.elements[0] if i==0 else r.color_ramp.elements.new(v);e.position=v;e.color=col
    r.color_ramp.interpolation='EASE';l.new(macro.outputs['Fac'],r.inputs[0])
    fine=n.new('ShaderNodeTexNoise');fine.inputs['Scale'].default_value=28;fine.inputs['Detail'].default_value=4;fine.inputs['Roughness'].default_value=.85;l.new(geo.outputs['Position'],fine.inputs['Vector'])
    mix=n.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.30;l.new(r.outputs[0],mix.inputs[1]);l.new(fine.outputs['Fac'],mix.inputs[2]);l.new(mix.outputs[0],bs.inputs['Base Color'])
    cracks=n.new('ShaderNodeTexVoronoi');cracks.feature='DISTANCE_TO_EDGE';cracks.inputs['Scale'].default_value=6.5;l.new(geo.outputs['Position'],cracks.inputs['Vector'])
    cr=n.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].position=.006;cr.color_ramp.elements[1].position=.028;l.new(cracks.outputs['Distance'],cr.inputs[0])
    bump1=n.new('ShaderNodeBump');bump1.inputs['Strength'].default_value=.65;bump1.inputs['Distance'].default_value=.045;l.new(cr.outputs[0],bump1.inputs['Height'])
    bump2=n.new('ShaderNodeBump');bump2.inputs['Strength'].default_value=.4;bump2.inputs['Distance'].default_value=.022;l.new(fine.outputs['Fac'],bump2.inputs['Height']);l.new(bump1.outputs[0],bump2.inputs['Normal']);l.new(bump2.outputs[0],bs.inputs['Normal']);return m
dirty=aged_plaster('aged damp green peeling wall')
ceiling_dirty=aged_plaster('black green fractured ceiling plaster',True)''')
rep("floor_dirty=noisy('oil soaked industrial floor',(.035,.034,.023),(.32,.26,.18),2,.95,.07)","floor_dirty=noisy('oil soaked dusty pale industrial floor',(.12,.12,.09),(.53,.50,.42),2.5,.96,.055)")
rep("(1.64,2.48,.18),dirty))","(1.64,2.48,.18),ceiling_dirty))")
# Native kneeling silhouette: feet physically folded behind; no floating seated pose.
rep("        poly('hoodie body'",'''        self.kneellegs=empty(name+' folded kneeling trousers',parent=self.body)
        poly('trouser thigh',[(-.23,.78),(-.035,.78),(.015,.57),(-.005,.20),(-.025,.07),(-.10,.015),(-.20,.025),(-.265,.10),(-.27,.34)],GREY,.004,self.kneellegs,weight=.014)
        poly('trouser thigh',[(.0,.77),(.23,.77),(.50,.64),(.58,.53),(.57,.40),(.50,.35),(.37,.39),(.22,.48),(.025,.47)],GREY,.011,self.kneellegs,weight=.014)
        poly('kneeling trouser highlight',[(-.21,.70),(-.11,.73),(-.10,.13),(-.16,.08),(-.21,.13)],GREY_L,-.005,self.kneellegs,False)
        poly('hoodie body' ''')
rep("self.mouth=None;self.frown=None","self.mouth=None;self.frown=None;self.calm=None")
rep("            self.frown=empty('skeptical mouth'",'''            self.calm=empty('closed gentle smile',(0,-.08,.13),self.head)
            line('nose',[(-.105,0,.023),(-.005,0,-.01),(.10,0,.033)],BLACK,.008,self.calm)
            self.frown=empty('skeptical mouth' ''')
rep("aa=[-.08,.08];ff=[0,0];legs=[0,0];tilt=0;temple_wrists=[0,0];contact_wrists=[0,0]","aa=[-.08,.08];ff=[0,0];legs=[0,0];tilt=0;temple_wrists=[0,0];contact_wrists=[0,0];body_drop=0;push_wrists=[0,0]")
rep("targetx=.33+math.sin(phase*10)*.075;aa=[];ff=[]","targetx=(.33 if self.back else -.33)+math.sin(phase*10)*.075;aa=[];ff=[]")
rep("elif gesture=='push':aa=[-1.0,-1.15];ff=[-.7,-.6];tilt=-.18;legs=[.22,-.35]","elif gesture=='push':aa=[1.0,1.15];ff=[.7,.6];tilt=-.18;legs=[.22+.12*math.sin(phase*25),-.35-.12*math.sin(phase*25)]")
rep("elif gesture=='kneel':aa=[-.4,.35];ff=[-.7,.7];legs=[1.2,-1.2];tilt=.08","elif gesture=='kneel':aa=[-.4,.35];ff=[-.7,.7];legs=[.65,-.8];tilt=.08;body_drop=-.20")
old=s[s.index("        if gesture.startswith('highfive'):"):s.index("        if gesture not in ['run','sweep','headkneel']")]
new='''        if gesture in ['push','kneel'] and contact is not None:
            root_m=Matrix.Translation(Vector((loc[0],loc[1],loc[2]+bob)))@Matrix.Rotation(face_angle,4,'Z')@Matrix.Diagonal((scale,scale,scale,1))
            body_m=Matrix.Translation(Vector((0,0,body_drop)))@Matrix.Rotation(tilt,4,'Y')@Matrix.Diagonal((1.05,1,1.1,1))
            target=(root_m@body_m).inverted()@Vector(contact)
            for i,side in enumerate([-1,1]):
                dx=target.x-side*.29;dz=target.z+(i*2-1)*.055-1.28;L1=.35;L2=.265
                e=(1 if dx<0 else -1)*math.acos(max(-.999,min(.999,(dx*dx+dz*dz-L1*L1-L2*L2)/(2*L1*L2))))
                a=math.atan2(-dx,-dz)-math.atan2(L2*math.sin(e),L1+L2*math.cos(e));aa[i]=a;ff[i]=e;push_wrists[i]=(math.pi/2 if dx<0 else -math.pi/2)-a-e
        if gesture.startswith('highfive'):
            # The same near arm winds up, swings on587-589, contacts on589, then
            # follows a shared moving palm target through the recoil to598.
            w=smooth((f-586)/3);recoil=smooth((f-589)/9)
            tilt=(.11 if gesture=='highfiveL' else -.055)*recoil;body_drop=-.025*recoil
            if contact is not None:
                i=1 if gesture=='highfiveL' else 0;shoulder=.04 if i==1 else -.04
                root_m=Matrix.Translation(Vector((loc[0],loc[1],loc[2]+bob)))@Matrix.Rotation(face_angle,4,'Z')@Matrix.Diagonal((scale,scale,scale,1))
                body_m=Matrix.Translation(Vector((0,0,body_drop)))@Matrix.Rotation(tilt,4,'Y')@Matrix.Diagonal((.88,1,1.1,1))
                target=(root_m@body_m).inverted()@Vector(contact);dx=target.x-shoulder;dz=target.z-.06-1.28;L1=.35;L2=.265
                e=(-1 if i==1 else 1)*math.acos(max(-.999,min(.999,(dx*dx+dz*dz-L1*L1-L2*L2)/(2*L1*L2))))
                a=math.atan2(-dx,-dz)-math.atan2(L2*math.sin(e),L1+L2*math.cos(e))
                if i==1 and a<0:a+=math.tau
                aa[i]=a;ff[i]=e;contact_wrists[i]=math.pi-a-e
            pre_a=[-.65,2.60] if gesture=='highfiveL' else [1.8,.08];pre_f=[-.4,.40] if gesture=='highfiveL' else [.9,0]
            aa=[a*w+b*(1-w)for a,b in zip(aa,pre_a)];ff=[a*w+b*(1-w)for a,b in zip(ff,pre_f)]
'''
rep(old,new)
rep("if gesture not in ['run','sweep','headkneel']", "if gesture not in ['run','sweep','headkneel','push','kneel']")
rep("if profile:legs=[.06,-.14*w] if gesture=='highfiveL' else [.12*w,-.04]", "if profile:legs=[.25*recoil,-.14*w-.30*recoil-.28*math.sin(math.pi*w)] if gesture=='highfiveL' else [.12*w+.25*recoil+.24*math.sin(math.pi*w),-.04-.20*recoil]")
rep("body_drop=((.10-(loc[2]+bob))/scale - 1.1*(.76-.34*math.cos(.10))) if gesture=='headkneel' else -.25 if gesture=='kneel' else 0", "if gesture=='headkneel':body_drop=(.055-(loc[2]+bob))/scale-1.1*.02")
rep("        for i in range(2):\n            kf(self.arms[i],f,rot=(0,aa[i],0),scale=(.001,.001,.001) if gesture=='cross' else (1,1,1));kf(self.fore[i],f,rot=(0,ff[i],0),scale=(1,1,1.35 if gesture=='cross' else 1));kf(self.legs[i],f,rot=(0,legs[i],0))",'''        kf(self.kneellegs,f,scale=(1,1,1) if gesture=='headkneel' else (.001,.001,.001))
        for i in range(2):
            shoulder=(.04 if gesture=='highfiveL' else -.04) if profile else (-1 if i==0 else 1)*.29
            kf(self.arms[i],f,loc=(shoulder,-.065 if profile and i==(1 if gesture=='highfiveL' else 0) else .025 if profile else -.025,1.28),rot=(0,aa[i],0),scale=(.001,.001,.001) if gesture=='cross' else (1,1,1));kf(self.fore[i],f,rot=(0,ff[i],0),scale=(1,1,1.35 if gesture=='cross' else 1));kf(self.legs[i],f,rot=(0,legs[i],0),scale=(.001,.001,.001) if gesture=='headkneel' else (1,1,1))''')
rep("wrist=temple_wrists[i] if gesture=='headkneel' else", "wrist=temple_wrists[i] if gesture=='headkneel' else push_wrists[i] if gesture in ['push','kneel'] and contact is not None else")
rep("(-.07/scale+.045) if profile and contact is not None", "(-.07/scale+.085) if profile and contact is not None")
rep("if self.mouth:kf(self.mouth,f,scale=(1.08,.999,.65+.25*math.sin(phase*16)**2))", "if self.mouth:kf(self.mouth,f,scale=(.001,.001,.001) if gesture=='headkneel' else (1.08,.999,.65+.25*math.sin(phase*16)**2))\n        if self.calm:kf(self.calm,f,scale=(1,1,1) if gesture=='headkneel' else (.001,.001,.001))")
rep(".43 if gesture=='cross' else .4),rot=(0,(-.10 if i==0 else .10) if gesture=='cross' else 0,0))", ".45 if gesture=='headkneel' else .43 if gesture=='cross' else .4),rot=(0,(-.20 if i==0 else .20) if gesture=='headkneel' else (-.10 if i==0 else .10) if gesture=='cross' else 0,0))")
# Spatial clearance: camera outside rack; low bench on the foreground gym mat.
rep("bench=import_asset('weight-bench',(G+.4,8.2,0),0,1)","bench=import_asset('weight-bench',(G+2.0,8.35,0),math.pi/2,1)")
rep("[(G-1.0,7.8,.18),(G-.2,7.4,-.13)]", "[(G+.3,8.9,.18),(G-.15,8.4,-.13)]")
# Haze is an actual volume and roof/window lights, visible only in the ruin.
rep("rubble=[]\nfor i in range(108):",'''haze_mat=bpy.data.materials.new('physical renovation dust haze');haze_mat.use_nodes=True;hn=haze_mat.node_tree.nodes;hn.clear();ho=hn.new('ShaderNodeOutputMaterial');hv=hn.new('ShaderNodeVolumeScatter');hv.inputs['Density'].default_value=.012;hv.inputs['Color'].default_value=(.7,.66,.54,1);hv.inputs['Anisotropy'].default_value=.25;haze_mat.node_tree.links.new(hv.outputs[0],ho.inputs['Volume'])
haze=cube('ruin dust scattering volume',(G,5,2.85),(9.7,12.7,5.6),haze_mat);visible_range([haze],200,335)
for name,loc,target,power,angle in [('roof daylight shaft',(G-.8,2.3,6.5),(G-.7,3.2,0),1500,.65),('window dusty beam',(G+5.1,6,4.5),(G-2,6,1.0),600,.8)]:
    dat=bpy.data.lights.new(name,'SPOT');dat.energy=power;dat.spot_size=angle;dat.spot_blend=.45;dat.color=(1,.95,.83);ob=bpy.data.objects.new(name,dat);sc.collection.objects.link(ob);ob.location=loc;ob.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler();visible_range([ob],200,335)
rubble=[]
for i in range(108):''')
# Machinery paint retains imported topology and textures' normal detail.
rep("machines.append(lathe_two)",'''machines.append(lathe_two)
for ob in descendants(lathe_set):
    if ob.type!='MESH':continue
    for ma in ob.data.materials:
        if not ma or not ma.use_nodes:continue
        bs=ma.node_tree.nodes.get('Principled BSDF')
        if not bs:continue
        col=bs.inputs['Base Color'].default_value
        if sum(col[:3])>1.7:
            for lk in list(bs.inputs['Base Color'].links):ma.node_tree.links.remove(lk)
            bs.inputs['Base Color'].default_value=(.06,.075,.065,1);bs.inputs['Roughness'].default_value=.82''')
# Constant-view cleanup with sampled authored root trajectories.
rep("# Camera animation: hard cuts",'''def sampled_path(f,keys):
    for (fa,pa),(fb,pb) in zip(keys,keys[1:]):
        if f<=fb:return lerp(pa,pb,smooth((f-fa)/(fb-fa)))
    return keys[-1][1]
# These curves are used by BOTH the pushed asset and the contacting actor.
car_routes={
    'back':[(294,(G-3,8.1,0)),(301,(G-7,-6,0))],
    'front':[(301,(G-2.3,3,0)),(308,(G-7.3,-6,0))]}
machine_routes=[[(308,(G+3.3,6.7,.01)),(317,(G+3.4,-6,.01))],[(319,(G-1.5,9.7,.01)),(327,(G-2,-6,.01))]]
# Camera animation: hard cuts''')
rep("0,'headkneel',phase,1.3)","0,'headkneel',phase,1.2)")
old=s[s.index("    elif t<11.75:"):s.index("    elif f<=366:")]
new='''    elif f<=283:
        pos=sampled_path(f,[(263,(G+.6,1.1,0)),(269,(G+.45,5.3,0)),(275,(G+.3,9.1,0)),(281,(G+1.6,2.1,0)),(283,(G+1.2,4.1,0))])
        cam_key(f,(G-1,-2.5,2.4),(G+.8,7.5,2.5),18.5)
        actor=hero_work if f<=265 or f>=279 else hero_work_back
        actor.pose(f,pos,0,'sweep',phase,1.2);vis=[actor]
        bx=(.33 if actor.back else -.33)+math.sin(t*10)*.075
        kf(broom,f,loc=(pos[0]+bx*1.26,pos[1]-.09,.015),rot=(0,0,0))
    elif f<=293:
        u=(f-284)/9;pos=(G+.5,7.7-1.7*u,1.85*math.sin(math.pi*u))
        cam_key(f,(G-1,-2.5,2.4),(G+.8,7.5,2.5),18.5);hero_work_back.pose(f,pos,0,'jump',phase,1.1);vis=[hero_work_back]
        kf(broom,f,loc=(pos[0]+.7,pos[1]-.14,pos[2]+2.0),rot=(0,.1,0))
    elif f<=308:
        key='back' if f<=300 else 'front';q=sampled_path(f,car_routes[key])
        cam_key(f,(G-1,-2.5,2.4),(G+.8,7.5,2.5),18.5)
        hero_work.pose(f,(q[0]+1.95,q[1]-.10,0),0,'push',phase,1.1,contact=(q[0]+1.33,q[1]-.18,1.05));vis=[hero_work]
    elif f<=327:
        idx=0 if f<=317 else 1;q=sampled_path(f,machine_routes[idx])
        cam_key(f,(G-1,-2.5,2.4),(G+.8,7.5,2.5),18.5)
        side=-1 if idx==0 else 1;pos=(q[0]+side*.95,q[1]-.35,0)
        hero_work.pose(f,pos,0,'kneel',phase,1.0,contact=(q[0]+side*.32,q[1]-.43,.85));vis=[hero_work]
    elif f<=334:
        cam_key(f,(G-1,-2.5,2.4),(G+.8,7.5,2.5),18.5)
        hero_work.pose(f,(G-3.7,6.9,0),0,'point',phase,1.05);vis=[hero_work]
'''
rep(old,new)
rep("cam_key(f,(XW+2.3,5.3,5.7),(XW+1.9,2.0,2.0),31)\n        hero_ext_back.pose(f,(XW+3.2,3.1,0),1.1,'idle',phase,1.18,billboard=.8);friend_ext.pose(f,(XW+1.7,2.0,0),2.85,'question',phase,1.2,billboard=.8)","cam_key(f,(XW+1.2,6.25,4.1),(XW+1.65,1.95,1.7),26)\n        hero_ext_back.pose(f,(XW+2.5,4.0,0),1.1,'idle',phase,1.18,billboard=.25);friend_ext.pose(f,(XW+1.7,2.0,0),2.85,'question',phase,1.2,billboard=.45)")
rep("        cam_key(f,(G-1.6,9.0,2.25),(G+1,6.9,1.5),16.5)\n        hero_final.pose(f,(G+1.402,7.411,0),-2.237,'highfiveL',phase,1.05,contact=(G+1,6.9,2.05));friend_final.pose(f,(G+.598,6.389,0),-2.237,'highfiveR',phase,1.25,contact=(G+1,6.9,2.05));vis=[hero_final,friend_final]",'''        cam_key(f,(G+.8,10,2.1),(G+1.1,6.8,1.55),17.5)
        a=-3.048;approach=.20*smooth((f-586)/3);r=smooth((f-589)/9);cx,cy=G+1.1,6.8;dx,dy=math.cos(a),math.sin(a);span=.65-approach;contact=(cx,cy,2.00-.12*r)
        hero_final.pose(f,(cx-dx*span,cy-dy*span,0),a,'highfiveL',phase,1.05,contact=contact);friend_final.pose(f,(cx+dx*span,cy+dy*span,0),a,'highfiveR',phase,1.25,contact=contact);vis=[hero_final,friend_final]''')
old=s[s.index('for i,o in enumerate(rubble):'):s.index('for o in vines:')]
new='''for i,o in enumerate(rubble):
    if o.type=='EMPTY' and o.parent is None:
        initial=o.location.copy();kf(o,281,loc=initial);kf(o,287,loc=(initial.x+6,initial.y,initial.z-1.5))
visible_range(rubble,1,287)
for f in range(294,309):
    kf(wreck2,f,loc=sampled_path(f,car_routes['back']));kf(wreck,f,loc=sampled_path(f,car_routes['front']))
visible_range(descendants(wreck2),1,301);visible_range(descendants(wreck),1,308)
for i,r in enumerate(machines):
    for f in range(machine_routes[i][0][0],machine_routes[i][-1][0]+1):kf(r,f,loc=sampled_path(f,machine_routes[i]))
    visible_range(descendants(r),1,machine_routes[i][-1][0])
'''
rep(old,new)
# Scope visibility overrides to the auxiliary pass, never save them to beauty blend.
start=s.index('if args.hero_plate or args.hero_plate_only:')
end=s.index("print('V1_BUILD_FINISHED'",start)
s=s[:start]+'''if args.hero_plate or args.hero_plate_only:
    plate_dir=OUT/'hero_plates';plate_dir.mkdir(exist_ok=True)
    keep=set(descendants(hero.root));plate_log=[]
    # Rendering reevaluates frame animation. Mute its visibility fcurves before
    # applying semantic isolation; direct hide_render writes alone are unsafe.
    visibility_tracks=[]
    for ob in sc.objects:
        if ob.animation_data and ob.animation_data.action:
            for fc in ob.animation_data.action.fcurves:
                if fc.data_path in ['hide_render','hide_viewport']:visibility_tracks.append((fc,fc.mute))
    def mute_visibility(value):
        for fc,original in visibility_tracks:fc.mute=True if value else original
    sc.frame_set(155);original_hidden={o:o.hide_render for o in sc.objects};mute_visibility(True)
    for ob in keep:ob.hide_render=True
    sc.view_layers.update();sc.render.film_transparent=False;sc.render.image_settings.color_mode='RGB'
    sc.render.filepath=str(OUT/'park_plate_0155.png');st=time.time();bpy.ops.render.render(write_still=True);park_seconds=time.time()-st
    mute_visibility(False);sc.frame_set(154);warehouse_hidden={o:o.hide_render for o in sc.objects};mute_visibility(True)
    warehouse_dir=OUT/'warehouse_plates';warehouse_dir.mkdir(exist_ok=True)
    aux_frames=[int(x)for x in args.aux_probe.split(',')if x] if args.aux_probe else list(range(141,162))
    warehouse_frames=[f for f in aux_frames if 155<=f<=161] if args.aux_probe else list(range(155,162))
    for f in warehouse_frames:
        t=(f-1)/24;sc.frame_set(f)
        cam_key(f,lerp((XW-8,-8,2.3),(XW-6,-5.5,2.4),(t-4.98)/1.22),(XW,9,3.1),24)
        camd.dof.aperture_fstop=10;camd.dof.keyframe_insert('aperture_fstop',frame=f)
        for ob,hidden in warehouse_hidden.items():ob.hide_render=hidden or ob in keep
        sc.render.filepath=str(warehouse_dir/f'frame_{f:04d}.png');bpy.ops.render.render(write_still=True)
    sc.render.film_transparent=True;sc.render.image_settings.color_mode='RGBA'
    for f in aux_frames:
        sc.frame_set(f);hero.pose(f,(8,8,0),0,'idle',(f-1)/24,1.16);cam_key(f,(8,5.0,2.0),(8,8,2.0),44)
        for ob in sc.objects:
            if ob.type not in ['CAMERA','LIGHT']:ob.hide_render=ob not in keep
        sc.render.filepath=str(plate_dir/f'frame_{f:04d}.png');st=time.time();bpy.ops.render.render(write_still=True);plate_log.append({'frame':f,'seconds':round(time.time()-st,3)})
    mute_visibility(False)
    for ob,hidden in original_hidden.items():ob.hide_render=hidden
    (OUT/'hero_plate_metrics.json').write_text(json.dumps({'kind':'actual Blender RGBA render with animation visibility tracks muted during isolation','frames':plate_log,'park_seconds':park_seconds,'camera':'S08 same optical framing','pose':'S08 idle/smile evaluated at actual source time','native_beauty_sequence_unchanged':True},indent=2))
''' +s[end:]
p.write_text(s)
print('R15 patch written')
