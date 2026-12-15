"""Editable native phone game: open rings, coins, score and completion mascot.
No source image, screenshot, texture atlas or generated image is loaded here.
"""
from pathlib import Path
import math

COLORS={'cream':'F4E7CE','paper':'FFE0AE','ink':'392B26','white':'FFFFFF','gold':'E3A311',
        'yellow':'FFE15B','blue':'158CCB','purple':'793AB6','orange':'CA692A','red':'AF3038',
        'green':'2F9564','cyan':'26A6CE','brown':'A35A2F','brown_dark':'66361F',
        'brown_light':'D28A49','muzzle':'FFEAC5','pink':'EE6B61','button':'6DC847'}

def build_phone_game(scene,context,phone,e):
    import bpy
    from mathutils import Matrix,Vector
    from canary_geometry import cube
    from native_curve_geometry_r01 import parse_path,srgb
    width,height=.063,.134
    front_y=float(phone.get('screen_front_y_m',-.00145))
    made=[];materials={}
    def mat(role):
        if role in materials:return materials[role]
        hexa=COLORS[role];rgba=tuple(srgb(int(hexa[i:i+2],16)/255) for i in (0,2,4))+(1,)
        m=bpy.data.materials.new('V02 phone native UI '+role);m.diffuse_color=rgba;m.use_nodes=True;m.node_tree.nodes.clear()
        n=m.node_tree.nodes.new('ShaderNodeEmission');n.inputs['Color'].default_value=rgba
        o=m.node_tree.nodes.new('ShaderNodeOutputMaterial');m.node_tree.links.new(n.outputs[0],o.inputs['Surface']);materials[role]=m;return m
    def tag(obj,label):
        obj.parent=phone;obj['v02_native_phone_ui']=True;obj['v02_phone_ui_part']=label
        obj['source_frame_observed']=e['frame'];obj['source_image_pixels']=False;made.append(obj.name);return obj
    def pos(u,v,layer=0):return ((u-.5)*width,front_y-layer*.000012,.075+(.5-v)*height)
    for obj in phone.children_recursive:
        if obj.type=='MESH' and obj.name.split('.')[0]=='screen':
            obj.data.materials.clear();obj.data.materials.append(mat('cream'))
    screen=cube('V02 native cream phone screen',(0,front_y+.00015,.075),(width,.0003,height),mat('paper' if e['game_phase']=='completion' else 'cream'),.0035)
    tag(screen,'screen')
    def curve(name,points,color,thickness=.00065,layer=2,closed=False):
        d=bpy.data.curves.new('V02 UI '+name,'CURVE');d.dimensions='3D';d.bevel_depth=thickness;d.bevel_resolution=3;d.resolution_u=12;d.use_fill_caps=True
        s=d.splines.new('POLY');s.points.add(len(points)-1)
        for p,(u,v) in zip(s.points,points):p.co=(*pos(u,v,layer),1)
        s.use_cyclic_u=closed;o=bpy.data.objects.new('V02 UI '+name,d);scene.collection.objects.link(o);d.materials.append(mat(color))
        # Native screen graphics retain round image contours but only a thin
        # relief in screen-normal depth, so labels cannot sink into UI strokes.
        o.scale.y=.04;o.location.y=(front_y-layer*.000012)*.96
        tag(o,name);return o
    def ring(name,u,v,radius,color,angle=0,gap=78,layer=4,thickness=.00062):
        points=[]
        for i in range(36):
            a=math.radians(angle+gap/2+i*(360-gap)/35)
            points.append((u+radius*math.cos(a),v+radius*width/height*math.sin(a)))
        curve(name,points,color,thickness,layer)
        # Small native pin terminals explain the game joints.
        for k,(a,b) in enumerate((points[0],points[-1])):
            curve(name+' terminal '+str(k),[(a-.010,b-.004),(a+.010,b+.004)],color,thickness*1.12,layer+1)
    def fill(name,path,color,layer=3):
        nodes,closed=parse_path(path)
        if not closed:raise ValueError('Phone fill must be closed')
        d=bpy.data.curves.new('V02 UI '+name,'CURVE');d.dimensions='2D';d.fill_mode='BOTH';d.resolution_u=16;d.render_resolution_u=24
        s=d.splines.new('BEZIER');s.bezier_points.add(len(nodes)-1);s.use_cyclic_u=True
        for p,n in zip(s.bezier_points,nodes):
            def xy(a):return ((a[0]-.5)*width,(.5-a[1])*height,0)
            p.co=xy(n['p']);p.handle_left_type='FREE';p.handle_right_type='FREE';p.handle_left=xy(n['l']);p.handle_right=xy(n['r'])
        o=bpy.data.objects.new('V02 UI '+name,d);scene.collection.objects.link(o);d.materials.append(mat(color))
        o.location=(0,front_y-layer*.000012,.075);o.rotation_euler.x=math.pi/2;tag(o,name);return o
    def ellipse(name,u,v,rx,ry,color,layer=3):
        k=.55228475
        p=f'M {u+rx} {v} C {u+rx} {v+k*ry} {u+k*rx} {v+ry} {u} {v+ry} C {u-k*rx} {v+ry} {u-rx} {v+k*ry} {u-rx} {v} C {u-rx} {v-k*ry} {u-k*rx} {v-ry} {u} {v-ry} C {u+k*rx} {v-ry} {u+rx} {v-k*ry} {u+rx} {v} Z'
        return fill(name,p,color,layer)
    fonts=Path(context['root'])/'car_references/video02/fonts'
    font_path=fonts/'Montserrat_700Bold.ttf'
    font=bpy.data.fonts.load(str(font_path)) if font_path.is_file() else None
    def text(name,body,u,v,size,color='ink',layer=7,maxwidth=.9):
        d=bpy.data.curves.new('V02 UI '+name,'FONT');d.body=str(body);d.align_x='CENTER';d.align_y='CENTER';d.size=1
        if font:d.font=font
        o=bpy.data.objects.new('V02 UI '+name,d);scene.collection.objects.link(o);d.materials.append(mat(color));bpy.context.view_layer.update()
        bb=[Vector(p) for p in o.bound_box];lo=Vector((min(p.x for p in bb),min(p.y for p in bb),0));hi=Vector((max(p.x for p in bb),max(p.y for p in bb),0))
        scale=min(size*height/max(hi.y-lo.y,1e-8),maxwidth*width/max(hi.x-lo.x,1e-8))
        o.parent=phone;o.matrix_parent_inverse=Matrix.Identity(4)
        o.matrix_basis=Matrix.Translation(pos(u,v,layer))@Matrix.Rotation(math.pi/2,4,'X')@Matrix.Scale(scale,4)@Matrix.Translation(-(lo+hi)/2)
        o['v02_native_phone_ui']=True;o['v02_editable_ui_text']=str(body);made.append(o.name);return o
    def coin(name,u,v):
        ellipse(name+' gold',u,v,.029,.017,'gold',6);ellipse(name+' light',u-.006,v-.003,.018,.012,'yellow',7)
    if e['game_phase']!='completion':
        text('level label','Level',.105,.074,.017,maxwidth=.18);text('level number',e['level'],.105,.10,.022,maxwidth=.18)
        curve('score gold pill',[(.35,.073),(.67,.073)],'gold',.0013,3)
        curve('score yellow fill',[(.35,.073),(.49,.073)],'yellow',.00132,4)
        text('live score',e['counter'],.51,.073,.022,layer=8,maxwidth=.27)
        text('moon control','C',.81,.074,.023,maxwidth=.055)
        ring('settings cog',.92,.073,.026,'brown',0,0,7,.00045)
        if e['coin_count']:
            curve('coin count pill',[(.055,.145),(.20,.145)],'white',.0012,4)
            coin('collected coin',.065,.145);text('coin count',e['coin_count'],.15,.145,.023,maxwidth=.07)
        for i,u in enumerate([.36,.73]):
            curve('booster rim '+str(i),[(u-.044,.892),(u+.044,.892),(u+.055,.924),(u+.04,.944),(u-.04,.944),(u-.055,.925)],'gold',.00055,5,True)
            for j,c in enumerate(['purple','orange','purple']):curve('booster '+str(i)+' stripe '+str(j),[(u-.03+j*.018,.927),(u-.005+j*.018,.902)],c,.00065,7)
            ellipse('booster red count '+str(i),u+.052,.884,.027,.013,'red',8);text('booster count '+str(i),e['booster_counts'][i],u+.052,.885,.016,'white',10,.04)
        if e['shot']=='V02_S12':
            rings=[('lower left',.22,.715,.12,'blue',270),('lower center',.52,.672,.13,'purple',270),('lower right',.81,.742,.12,'blue',315)]
            if e['game_phase'] in ('red_and_lower','upper_burst'):rings += [('upper red',.51,.49,.135,'red',235),('upper orange',.27,.56,.12,'orange',320)]
            if e['game_phase']=='last_two':rings=rings[1:]
            if e['game_phase']=='last_burst':rings=rings[2:]
            for i,(name,u,v,r,c,a) in enumerate(rings):
                ring(name,u,v,r,c,a+8*math.sin((e['frame']-229)*.32+i),layer=4)
                if c=='blue':coin(name+' reward',u,v)
            if e['game_phase'] in ('red_and_lower','upper_burst','last_burst'):
                center=(.40,.44) if e['game_phase']!='last_burst' else (.58,.69)
                phase=(e['frame']%11)/11
                for i in range(18):
                    a=i*2.399963;r=.04+((i*7)%17)/120+phase*.04
                    ellipse('native ring pop '+str(i),center[0]+r*math.cos(a),center[1]+r*.47*math.sin(a),.011,.0055,'blue' if e['frame']<238 else ('red' if e['frame']<247 else 'purple'),8)
        else:
            rings=[('blue upper',.18,.25,.105,'blue',270),('orange upper',.19,.35,.105,'orange',165),
                   ('blue bridge',.42,.35,.115,'blue',90),('purple top right',.76,.25,.105,'purple',150),
                   ('red right',.84,.34,.105,'red',0),('blue right cup',.70,.41,.115,'blue',270),
                   ('red lower left',.20,.58,.105,'red',170),('green lower left',.18,.69,.112,'green',90),
                   ('purple lower middle',.44,.69,.115,'purple',90),('orange lower',.64,.64,.115,'orange',90),
                   ('blue lower',.65,.78,.118,'blue',270),('green lower right',.88,.69,.112,'green',0)]
            if e['frame']>=608:rings=[r for r in rings if r[0]!='red lower left']
            if e['frame']>=632:rings=[r for r in rings if r[0]!='green lower left']
            for name,u,v,r,c,a in rings:ring(name,u,v,r,c,a+(14*math.sin((e['frame']-589)*.3) if name=='green lower left' else 0))
            for i,(points,c) in enumerate([
              ([(.47,.39),(.48,.52),(.80,.52),(.82,.58)],'orange'),
              ([(.51,.58),(.51,.54),(.85,.54),(.86,.62)],'red'),
              ([(.70,.35),(.70,.31),(.76,.30)],'green'),
              ([(.68,.68),(.67,.78)],'blue'),
              ([(.20,.72),(.13,.80),(.055,.75)],'green')]):
                if i==4 and e['frame']>=606:continue
                curve('native bent ring connector '+str(i),points,c,.00059,5)
            coin('top ring reward',.18,.25);coin('middle ring reward',.19,.35)
            if 608<=e['frame']<=620 or e['frame']>=632:
                u,v=(.18,.69) if e['frame']<632 else (.22,.76)
                for i in range(17):
                    a=i*2.399963;r=.04+((i*5)%13)/110
                    ellipse('level38 pop '+str(i),u+r*math.cos(a),v+r*.47*math.sin(a),.010,.005,'red' if e['frame']<632 else 'green',8)
        if e['praise']:
            color='green' if e['praise']=='Great!' else ('cyan' if e['praise']=='Excellent!' else 'purple')
            v=.69 if e['shot']=='V02_S12' else (.79 if e['frame']>=632 else .67)
            text('native praise',e['praise'],.40,v,.041,color,16,.65)
    else:
        phase=e['mascot_phase'];base=.47 if phase in ('standing','jump') else .32
        shift=-.055*math.sin((e['frame']-995)*math.pi/9) if phase=='jump' else 0
        # Reusable squirrel made only of editable filled cubic curves.
        def squirrel_path(name,path,color,layer):
            import re
            tokens=re.findall(r'[MLCQZ]|[-+]?(?:\d*\.\d+|\d+)',path);out=[];at=0
            for token in tokens:
                if token in 'MLCQZ':out.append(token);at=0
                else:
                    value=float(token)
                    if at%2:value+=base-.47+shift
                    out.append(str(value));at+=1
            return fill(name,' '.join(out),color,layer)
        squirrel_path('Squirrel large curved tail','M .46 .56 C .19 .67 .18 .51 .25 .40 C .10 .45 .12 .62 .30 .65 Q .40 .66 .49 .60 Z','brown_dark',4)
        squirrel_path('Squirrel tail warm stripe','M .42 .58 C .23 .63 .22 .51 .25 .43 C .18 .50 .21 .64 .38 .62 Z','brown_light',5)
        squirrel_path('Squirrel torso','M .45 .43 Q .56 .40 .60 .51 Q .66 .60 .53 .61 Q .42 .61 .42 .52 Z','brown',6)
        squirrel_path('Squirrel cream belly','M .49 .46 Q .56 .45 .58 .52 Q .61 .59 .54 .59 Q .47 .57 .49 .46 Z','muzzle',7)
        squirrel_path('Squirrel left ear','M .41 .37 Q .36 .31 .39 .30 Q .44 .31 .45 .36 Z','brown',7)
        squirrel_path('Squirrel right ear','M .55 .35 Q .55 .28 .59 .31 Q .62 .34 .59 .39 Z','brown',7)
        squirrel_path('Squirrel head','M .40 .37 Q .47 .31 .57 .36 Q .64 .40 .59 .46 Q .55 .50 .46 .47 Q .38 .44 .40 .37 Z','brown_light',8)
        squirrel_path('Squirrel muzzle','M .42 .40 Q .47 .38 .50 .42 Q .55 .38 .59 .41 Q .63 .47 .54 .48 Q .45 .48 .42 .44 Z','muzzle',9)
        squirrel_path('Squirrel left eye white','M .42 .37 Q .45 .34 .47 .38 Q .48 .41 .45 .42 Q .42 .40 .42 .37 Z','white',9)
        squirrel_path('Squirrel right eye white','M .52 .37 Q .55 .33 .57 .37 Q .59 .41 .55 .42 Q .52 .41 .52 .37 Z','white',9)
        for name,u,v,rx,ry,col,layer in [('left pupil',.455,.385,.014,.018,'ink',10),('right pupil',.555,.382,.015,.019,'ink',10),('nose',.51,.425,.025,.013,'ink',11)]:
            ellipse('Squirrel '+name,u,v+base-.47+shift,rx,ry,col,layer)
        squirrel_path('Squirrel happy mouth','M .47 .444 Q .53 .46 .57 .435 Q .55 .476 .52 .478 Q .49 .472 .47 .444 Z','brown_dark',10)
        squirrel_path('Squirrel front tooth','M .512 .451 L .542 .448 L .54 .461 L .515 .463 Z','white',11)
        squirrel_path('Squirrel raised paw','M .57 .50 Q .66 .48 .67 .44 Q .69 .42 .70 .45 Q .72 .51 .60 .54 Z','brown',7)
        squirrel_path('Squirrel front foot','M .54 .58 Q .66 .57 .66 .59 Q .66 .62 .56 .63 Z','brown_dark',7)
        if phase in ('standing','jump'):
            ring('completion free green ring',.69,.37+base-.47+shift,.10,'green',0,0,9,.00085)
        else:
            fill('You Did It ribbon tails','M .19 .40 L .28 .42 L .76 .40 L .83 .43 L .79 .47 L .84 .49 L .74 .49 L .28 .49 L .17 .52 L .20 .47 L .15 .44 Z','red',13)
            fill('You Did It banner','M .24 .415 Q .49 .385 .78 .415 L .78 .485 Q .50 .457 .24 .49 Z','pink',14)
            text('You Did It!','You Did It!',.51,.445,.041,'white',17,.53)
            text('completion SCORE','SCORE',.52,.54,.018,'brown',14,.25)
            text('completion score',e['win_score'],.52,.58,.050,'ink',14,.47)
            if phase=='score':
                text('completion compliment','You performed exceptionally well',.51,.642,.016,'ink',14,.83)
                text('completion compliment 2','this round!',.51,.671,.016,'ink',14,.55)
                ellipse('native completion medal',.52,.745,.05,.027,'gold',12)
                ellipse('native medal light',.52,.740,.035,.020,'cream',13)
                text('completion rank','GOLD',.52,.790,.018,'brown',14,.22)
                text('completion remaining','Only 3 levels left!',.54,.899,.017,'brown',14,.75)
                curve('completion progress frame',[(.17,.936),(.82,.936)],'brown',.0012,13)
                curve('completion green progress',[(.18,.936),(.70,.936)],'button',.0009,14)
                for i in range(10):curve('completion progress tick '+str(i),[(.19+i*.057,.929),(.19+i*.057,.943)],'cream',.00012,15)
        for i in range(22):
            u=.08+((i*37)%83)/100;v=.14+((i*31+e['frame']*2)%60)/100
            ellipse('completion confetti '+str(i),u,v,.006,.0025,['green','blue','pink','gold'][i%4],12)
    return {'schema':'V02_NATIVE_PHONE_GAME_R01','frame':e['frame'],'shot':e['shot'],
            'game_phase':e['game_phase'],'level':e['level'],'counter':e['counter'],
            'native_objects':made,'native_object_count':len(made),'source_images_in_scene':False,
            'independently_authored_editable_geometry':True,'source_pixel_match_pass':False,
            'image_round_pass':False,'motion_round_pass':False}
