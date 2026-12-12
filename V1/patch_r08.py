from pathlib import Path
import json,hashlib
p=Path(__file__).with_name('build.py');s=p.read_text()
s=s.replace("sc.render.threads_mode='AUTO'","sc.render.threads_mode='FIXED'  # Preserve the -t CLI limit for fair measured renders.")
s=s.replace("elif slug=='nissan_skyline_r34':", "elif slug in ['nissan_skyline_r34','honda_nsx_1990']:")
s=s.replace("    me=bpy.data.meshes.new(name);me.from_pydata([(x,depth,z)for x,z in pts]", "    if name in ['eyelid','smiling lips','teeth','curled fingers']:\n        for _ in range(2):pts=[q for i,a in enumerate(pts) for q in [(a[0]*.75+pts[(i+1)%len(pts)][0]*.25,a[1]*.75+pts[(i+1)%len(pts)][1]*.25),(a[0]*.25+pts[(i+1)%len(pts)][0]*.75,a[1]*.25+pts[(i+1)%len(pts)][1]*.75)]]\n    me=bpy.data.meshes.new(name);me.from_pydata([(x,depth,z)for x,z in pts]")
s=s.replace("def oval(name,x,z,rx,rz,ma,depth,parent,outline=False):", "def oval(name,x,z,rx,rz,ma,depth,parent,outline=False):")
s=s.replace("ma,depth,parent,outline)\ndef descendants", "ma,depth,parent,outline,weight=.007)\ndef descendants")
s=s.replace("def line(name,pts,ma=BLACK,thick=.008,parent=None,closed=False):\n    c=", "def line(name,pts,ma=BLACK,thick=.008,parent=None,closed=False):\n    if name in ['brow','profile brow','profile closed eye','nose','profile smile'] and len(pts)==3:\n        aa,bb,cc=pts;pts=[tuple((1-t)**2*aa[k]+2*t*(1-t)*bb[k]+t*t*cc[k] for k in range(3))for t in [i/16 for i in range(17)]]\n    c=")
s=s.replace("(.056,-.023),(.025,-.037),(-.022,-.036),(-.055,-.025)","(.056,-.013),(.025,-.027),(-.022,-.026),(-.055,-.015)")
s=s.replace("kf(self.crossed,f,scale=(1,1,1) if gesture=='cross' else (.001,.001,.001))","kf(self.crossed,f,loc=(0,0,.21),scale=(.65,1,.85) if gesture=='cross' else (.001,.001,.001))")
s=s.replace("x=-34+i*5;h=4+random.random()*9;y=60+random.random()*20", "x=-34+i*5;h=1.4+random.random()*2;y=60+random.random()*20")
s=s.replace("(8,20,5),1800,18", "(8,20,5),4000,18")
# Existing factory windows get actual transmission and exterior trees.
s=s.replace("glass=mat('dark glass',(.06,.13,.16),.5,.12)","glass=mat('dark glass',(.06,.13,.16),.5,.12)\nfactory_glass=mat('factory window glass',(.7,.79,.84),0,.13)\nfactory_glass.node_tree.nodes.get('Principled BSDF').inputs['Transmission Weight'].default_value=1")
s=s.replace("(.035,1.9,3.3),glass)","(.035,1.9,3.3),factory_glass)")
s=s.replace("for yy in [0,2,4,6,8,10]:\n    # Explicit", "for xx,yy in [(G+12,0),(G+15,6),(G+11,12)]:import_asset('plane-tree',(xx,yy,0),random.random()*6,.42)\ncube('outside window park',(G+17,6,-.1),(24,28,.15),grass)\nfor yy in [0,2,4,6,8,10]:\n    # Explicit")
s=s.replace("n.inputs['Metallic'].default_value=.82;n.inputs['Roughness'].default_value=.24", "n.inputs['Metallic'].default_value=.68;n.inputs['Roughness'].default_value=.32;n.inputs['Coat Weight'].default_value=.2;n.inputs['Coat Roughness'].default_value=.25")
s=s.replace("if ma.name.startswith('r35_glass'):","if ma.name=='r35_glass':")
s=s.replace("for xx in [-.94,.94]:cube('V1 red lower trim'", "# Moderate original V1 spoiler, because the verified mirror lacks any source wing.\nwingmat=noisy('carbon fibre wing',(.018,.019,.020),(.04,.041,.042),120,.4,.001)\nfor xx in [-.61,.61]:cube('V1 rear wing pedestal',(xx,1.88,1.15),(.075,.14,.24),metal,.018,car)\ncube('V1 moderate rear wing',(0,1.91,1.29),(1.9,.31,.045),wingmat,.022,car)\nfor xx in [-.94,.94]:cube('V1 wing end plate',(xx,1.91,1.30),(.025,.34,.10),wingmat,.01,car)\nfor xx in [-.94,.94]:cube('V1 red lower trim'")
a=s.index('# Existing CC0 supercar');b=s.index("gym=import_asset",a)
s=s[:a]+'''# Independently downloaded CC BY NSX, edited to the open targa silhouette.
car2=import_asset('honda_nsx_1990',(0,0,0),0,1)
bpy.context.view_layer.update()
for ob in list(descendants(car2)):
    if ob.type!='MESH':continue
    me=ob.data.copy();ob.data=me;bm=bmesh.new();bm.from_mesh(me)
    coords={v:ob.matrix_world@v.co for v in bm.verts}
    remove=[v for v,q in coords.items() if q.z>.64 and -.23<q.y<.67 and abs(q.x)<.59]
    if any(m and m.name.startswith('Material.004') for m in me.materials):remove=[v for v,q in coords.items() if q.y>-.20 and q.z>.48]
    if any(m and m.name.startswith('Material.005') for m in me.materials):remove=list(bm.verts)
    bmesh.ops.delete(bm,geom=remove,context='VERTS');bm.to_mesh(me);bm.free()
    if not len(me.vertices):bpy.data.objects.remove(ob,do_unlink=True);continue
    for ma in me.materials:
        if not ma or not ma.use_nodes:continue
        bs=ma.node_tree.nodes.get('Principled BSDF')
        if bs and ma.name.startswith('Material.003'):
            for lk in list(bs.inputs['Base Color'].links):ma.node_tree.links.remove(lk)
            bs.inputs['Base Color'].default_value=(.73,.75,.75,1);bs.inputs['Metallic'].default_value=.25;bs.inputs['Roughness'].default_value=.28
car2.location=(G+1.35,3.8,.02);car2.rotation_euler.z=math.pi;car2.scale=(1.47,)*3
seatred=mat('red leather NSX seats',(.32,.008,.006),rough=.5)
for xx in [-.27,.27]:
    cube('V1 red sport seat cushion',(xx,.15,.31),(.39,.44,.13),seatred,.065,car2)
    seatback=cube('V1 red sport seat back',(xx,.37,.51),(.36,.13,.42),seatred,.065,car2);seatback.rotation_euler.x=-.15
''' +s[b:]
# Bed: preserve published duvet/pillows but remove its wood furniture style.
s=s.replace("bed.scale.x*=1.55", """bed.scale.x*=1.55
for ob in descendants(bed):
    if ob.type!='MESH':continue
    for ma in ob.data.materials:
        if not ma or not ma.use_nodes:continue
        bs=ma.node_tree.nodes.get('Principled BSDF')
        if not bs:continue
        for lk in list(bs.inputs['Base Color'].links):ma.node_tree.links.remove(lk)
        col=(.035,.038,.04,1) if ma.name.startswith('frame') else (.23,.25,.26,1) if ma.name.startswith('duvet') or ma.name.startswith('throw') else (.42,.43,.42,1)
        bs.inputs['Base Color'].default_value=col;bs.inputs['Roughness'].default_value=.85
    if ob.name.startswith('frame'):
        # Keep the existing lower platform; remove tall wooden head/foot posts.
        bpy.context.view_layer.update();me=ob.data.copy();ob.data=me;bm=bmesh.new();bm.from_mesh(me)
        remove=[v for v in bm.verts if (ob.matrix_world@v.co).z>.47]
        bmesh.ops.delete(bm,geom=remove,context='VERTS');bm.to_mesh(me);bm.free()
""")
# Reuse the imported desk's own monitor rather than placing a second one on it.
s=s.replace("monitor=import_asset('desktop-monitor',(G+3.5,5.8,.76),math.pi/2,1)","""# Native procedural teal wallpaper, no image-generation or source-frame texture.
wallpaper=mat('teal abstract monitor wallpaper',(.03,.32,.34),rough=.5,emit=.4)
n=wallpaper.node_tree.nodes;l=wallpaper.node_tree.links;bs=n.get('Principled BSDF');tex=n.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=3;tex.inputs['Detail'].default_value=1.5;tex.inputs['Roughness'].default_value=.35
coord=n.new('ShaderNodeTexCoord');l.new(coord.outputs['Generated'],tex.inputs['Vector']);r=n.new('ShaderNodeValToRGB');r.color_ramp.elements[0].color=(.005,.055,.065,1);r.color_ramp.elements[1].color=(.40,.75,.73,1);r.color_ramp.elements.new(.55).color=(.025,.28,.32,1);l.new(tex.outputs['Fac'],r.inputs[0]);l.new(r.outputs[0],bs.inputs['Base Color']);l.new(r.outputs[0],bs.inputs['Emission Color'])
for ob in descendants(desk):
    if ob.type=='MESH' and 'screen' in ob.name.lower():ob.data.materials.clear();ob.data.materials.append(wallpaper)
""")
needle="for x in [G-4.45,G-3.6]:import_asset('race-tyre-stack'"
repl="""# Two small free weights in the workout area, with actual cylinders and collars.
for xx,yy,ang in [(G-1.0,7.8,.18),(G-.2,7.4,-.13)]:
    dumbbell=empty('V1 loose dumbbell',(xx,yy,.13));dumbbell.rotation_euler.z=ang
    cyl('dumbbell handle',(-.24,0,0),(.24,0,0),.035,silver,20,dumbbell)
    for side in [-1,1]:cyl('dumbbell weight',(side*.19,0,0),(side*.29,0,0),.14,metal,24,dumbbell)
plantpot=mat('small plant pot',(.15,.16,.14),rough=.7)
cyl('desk plant pot',(G+3.6,6.25,.79),(G+3.6,6.25,.95),.085,plantpot,24)
for i in range(9):
    a=i*2.4;xx=G+3.6+math.cos(a)*.12;yy=6.25+math.sin(a)*.12;zz=1.03+.08*(i%3)
    cyl('plant stem',(G+3.6,6.25,.93),(xx,yy,zz),.006,grass,8)
    leaf=cube('desk plant leaf',(xx,yy,zz),(.13,.035,.045),grass,.015);leaf.rotation_euler.z=a
for x in [G-4.45,G-3.6]:import_asset('race-tyre-stack'"""
s=s.replace(needle,repl)
s=s.replace("elif gesture=='highfiveL':aa=[-.08,-2.30];ff=[.0,-.50]", "elif gesture=='highfiveL':aa=[-.08,-2.18];ff=[.0,-.61]")
s=s.replace("elif gesture=='highfiveR':aa=[2.30,.08];ff=[.50,0]", "elif gesture=='highfiveR':aa=[1.90,.08];ff=[1.15,0]")
s=s.replace("cam_key(f,(G-3.5,8.6,2.5),(G+.8,5.4,1.65),31)\n        hero_final.pose(f,(G+1.55,6.3,0),-2.21,'highfiveL',phase,1.15);friend_final.pose(f,(G+.45,4.7,0),-2.21,'highfiveR',phase,1.15)", "cam_key(f,(G-4.5,9.1,2.5),(G+.8,7.4,1.65),31)\n        hero_final.pose(f,(G+1.014,8.066,0),-1.881,'highfiveL',phase,1.15);friend_final.pose(f,(G+.586,6.734,0),-1.881,'highfiveR',phase,1.2)")
s=s.replace("and a narrower source wing.","and an authored V1 wing (source mirror contains no spoiler).")
s=s.replace("White secondary car uses CC0 supercar and is not an exact make match.","White open-top secondary car derives from CC BY Honda NSX 1990; it is not an exact make match to the reference convertible.")
s=s.replace("sc.render.filepath=str(warehouse_dir/f'frame_{f:04d}.png')", "camd.dof.aperture_fstop=10\n        sc.render.filepath=str(warehouse_dir/f'frame_{f:04d}.png')")
p.write_text(s)
mp=p.with_name('assets_manifest.json');d=json.loads(mp.read_text())
for a in d:
 if a.get('slug') in ['supercar','desktop-monitor']:a['status']='rejected_alternate';a['rejection_reason']='NSX open targa and existing desk monitor used in final current scene.'
 if a.get('slug')=='nissan_gtr_r35':a['modifications']='Lossless compatibility decode; silver paint, cabin glass tint. Original body, wheels, interior/lights retained; authored V1 moderate wing and red lower trim (verified mirror has no source spoiler).'
a={'slug':'honda_nsx_1990','name':'Honda NSX 1990','author':'Lexyc16','source':'https://sketchfab.com/3d-models/honda-nsx-1990-1cc15628a00a4739a6b6c01128927c8d','download':'https://raw.githubusercontent.com/edwinpaul121/Deliverift-Midnight-Noodles/eea34776a150fd4a3a6f44f6de560d2ac35797f5/public/models/car-meridian-sprint.glb','license':'CC-BY-4.0','license_url':'https://creativecommons.org/licenses/by/4.0/','license_evidence':'assets/honda_nsx_1990_SOURCE.json','file':'assets/honda_nsx_1990.glb','sha256':hashlib.sha256((p.parent/'assets/honda_nsx_1990.glb').read_bytes()).hexdigest(),'status':'used','modifications':'Existing roof/glass edited to open targa; body white and authored V1 red seats; normalization and scale. Original source body, wheel, cabin and closed headlight state retained.'}
d=[x for x in d if x.get('slug')!='honda_nsx_1990']+[a];mp.write_text(json.dumps(d,indent=2))
