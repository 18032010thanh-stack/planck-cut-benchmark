from pathlib import Path
p=Path(__file__).with_name('build.py');s=p.read_text()
s=s.replace("cube('park lawn',(10,13,-.09),(160,19,.14),grass)","cube('park lawn',(10,50,-.09),(160,95,.14),grass)")
s=s.replace("for i in range(24):\n    x=G+random.uniform", "for i in range(48):\n    x=G+random.uniform")
s=s.replace("(x-.05,y,5.7-h)],wood,.025)", "(x-.05,y,5.7-h)],wood,.008)")
s=s.replace("(.16,.025,.07),grass)","(.09,.004,.035),grass)")
s=s.replace("for i in range(60):\n    big=i%12==0", "for i in range(108):\n    big=i%20==0")
# Keep a single coherent main-garage car layout for its rear/front cuts.
s=s.replace("car=import_asset('nissan_gtr_r35',(G-1.25,3.9,.02)","car=import_asset('nissan_gtr_r35',(G+1.3,3.9,.02)")
s=s.replace("car2.location=(G+1.35,3.8,.02)","car2.location=(G-1.3,3.5,.02)")
s=s.replace("u=(t-19.792)/1.25;cam_key(f,lerp((G-4.1,-1,2.4),(G-3.1,.9,2.1),u),(G-.3,6.5,2.0),24)", "u=(t-19.792)/1.25;cam_key(f,lerp((G+2.6,-1.0,2.35),(G+2.4,-.7,2.2),u),(G+.8,6.5,1.9),23)")
s=s.replace("u=(t-21.042)/1.083;cam_key(f,lerp((G+2.4,8.5,2.1),(G+2.9,7.9,2.0),u),(G-1.7,3.9,1.3),23)\n        hero_final.pose(f,(G+2.4,2.9,0),math.pi,'idle',phase,1.1);friend_final.pose(f,(G+.8,2.6,0),math.pi,'idle',phase,1.1)","u=(t-21.042)/1.083;cam_key(f,lerp((G,10.2,2.7),(G,9.9,2.65),u),(G,1.9,1.0),26)\n        hero_final.pose(f,(G+.40,.5,0),math.pi,'idle',phase,1.1);friend_final.pose(f,(G-.40,.5,0),math.pi,'idle',phase,1.1)")
# Raised dark shutter behind the two people, visible from inside.
s=s.replace("final_objs0=set(bpy.data.objects)", """final_objs0=set(bpy.data.objects)
for i in range(23):cube('inside raised shutter slat',(G,-1.48,2.15+i*.16),(7.1,.09,.148),charcoal,.008)
""")
# Office and chair are moved beyond the car noses, not through their geometry.
s=s.replace("desk=import_asset('office-desk',(G+3.5,5.8,0)","desk=import_asset('office-desk',(G+3.5,6.8,0)")
s=s.replace("chair=import_asset('office-chair',(G+2.15,5.8,0),math.pi/2,1)","""chair=import_asset('office-chair',(G+2.15,6.8,0),math.pi/2,1)
for ob in descendants(chair):
    if ob.type!='MESH':continue
    for ma in ob.data.materials:
        if ma and ma.use_nodes:
            bs=ma.node_tree.nodes.get('Principled BSDF')
            if bs:
                for lk in list(bs.inputs['Base Color'].links):ma.node_tree.links.remove(lk)
                bs.inputs['Base Color'].default_value=(.025,.029,.03,1);bs.inputs['Roughness'].default_value=.48
""")
s=s.replace("for yy in [5.1,6.5]:","for yy in [6.1,7.5]:")
s=s.replace("cube('desk keyboard',(G+3.15,5.8,.785),(.2,.57,.025),metal,.015)","")
s=s.replace("(G+3.4,6.42,.78+i*.035)","(G+3.4,7.42,.78+i*.035)")
s=s.replace("(G+3.05,6.3,.78),(G+3.05,6.3,.93)","(G+3.05,7.3,.78),(G+3.05,7.3,.93)")
s=s.replace("(G+3.1,5.3,.78)","(G+3.1,6.3,.78)")
s=s.replace("6.25", "7.25")
s=s.replace("cam_key(f,lerp((G+.8,4,1.8),(G+1.1,4.4,1.7),(t-23.5)/.708),(G+3.4,5.8,1),32)","cam_key(f,lerp((G+.9,8.6,1.75),(G+1.05,8.4,1.7),(t-23.5)/.708),(G+3.3,6.8,.95),34)")
# Neutralise the published orange fabric sheen as well as its base colour.
s=s.replace("bs.inputs['Base Color'].default_value=col;bs.inputs['Roughness'].default_value=.85", "bs.inputs['Base Color'].default_value=col;bs.inputs['Roughness'].default_value=.85\n        bs.inputs['Sheen Tint'].default_value=(.5,.5,.5,1);bs.inputs['Sheen Weight'].default_value=.2")
needle="desk=import_asset('office-desk'"
s=s.replace(needle,"""for ob in list(descendants(bed)):
    if ob.type=='MESH' and ob.name.startswith('pillows'):bpy.data.objects.remove(ob,do_unlink=True)
pillowmat=noisy('neutral grey pillow fabric',(.32,.34,.35),(.42,.44,.45),120,.9,.001)
for xx in [-.255,.255]:
    pillow=cube('V1 horizontal pillow',(xx,.77,.59),(.47,.52,.15),pillowmat,.075,bed);pillow.rotation_euler.x=-.12
cube('V1 dark low bed plinth',(0,0,.20),(1.03,2.18,.35),charcoal,.035,bed)
"""+needle)
# Overhead shot uses one common camera-facing artwork plane to avoid lateral drift.
s=s.replace("d=cam.location-Vector((loc[0],loc[1],loc[2]+1.1*scale));pitch=", "d=cam.rotation_euler.to_quaternion()@Vector((0,0,1));pitch=")
s=s.replace("(XW+1.9,2.0,1.0),31)","(XW+1.9,2.0,2.0),31)")
s=s.replace("hero_ext_back.pose(f,(XW+3.25,4.2,0)","hero_ext_back.pose(f,(XW+3.2,3.1,0)")
# Jackpot occurs near the entrance, in front of the wreck rather than inside it.
s=s.replace("cam_key(f,(G+.7,-1.5,2.4),(G,4,1.9),35);hero_work.pose(f,(G+.1,4,.0),0,'headkneel'", "cam_key(f,(G+1.7,-1.5,3.2),(G+.6,1.6,1.1),28);hero_work.pose(f,(G+.6,1.6,.04),0,'headkneel'")
# One knee drops while the other remains forward; shins remain actual articulated objects.
s=s.replace("legs=[1.2,-1.2] if gesture=='headkneel' else [0,0]", "legs=[.15,-1.45] if gesture=='headkneel' else [0,0]")
s=s.replace("loc=(0,0,-.25 if gesture in ['kneel','headkneel'] else 0)","loc=(0,0,-.25 if gesture=='kneel' else -.15 if gesture=='headkneel' else 0)")
s=s.replace("-legs[i] if gesture in ['kneel','headkneel'] else", "(-1.25 if i==0 else 1.5) if gesture=='headkneel' else -legs[i] if gesture=='kneel' else")
p.write_text(s)
