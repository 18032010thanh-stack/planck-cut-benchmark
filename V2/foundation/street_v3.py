"""Warehouse surroundings with reference-observed pole/wire/street anchors."""
import bpy,bmesh,math
from mathutils import Vector
from architecture_v3 import box,rod,material
from asset_import import import_asset

def cable(name,points,mat,radius=.014):
    d=bpy.data.curves.new(name,'CURVE');d.dimensions='3D';d.resolution_u=20;d.bevel_depth=radius;d.bevel_resolution=2
    s=d.splines.new('BEZIER');s.bezier_points.add(len(points)-1)
    for p,v in zip(s.bezier_points,points):p.co=v;p.handle_left_type=p.handle_right_type='AUTO'
    o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o);d.materials.append(mat);return o

def build_surroundings(exterior=False):
    roots=[]
    for loc,height,angle in [((11,6,0),9,.4),((12,13,0),10,2.3),((-7,-1,0),10,1.2),((-7,12,0),12,2.8)]:
        root,objects=import_asset('plane-tree',loc,target_height=height,rotation=angle);roots.append(root)
        bpy.context.view_layer.update()
        for ob in objects:
            if ob.type!='MESH':continue
            bm=bmesh.new();bm.from_mesh(ob.data)
            cut=[v for v in bm.verts if -4.32<(ob.matrix_world@v.co).x<4.32 and -.45<(ob.matrix_world@v.co).y<18.45 and (ob.matrix_world@v.co).z<6.5]
            if cut:bmesh.ops.delete(bm,geom=cut,context='VERTS');bm.to_mesh(ob.data);ob.data.update()
            bm.free();ob['derivation']='Source tree positioned outdoors; foliage intersecting actual warehouse volume pruned'
    if not exterior:return roots
    grass=material('V2 muted distant green verge',(.10,.18,.055),.97);box('V2 distant ground',(0,12,-.19),(100,65,.12),grass)
    wood=material('V2 utility pole weathered timber',(.21,.16,.075),.84);steel=material('V2 street pole galvanized steel',(.30,.32,.33),.36,.65);black=material('V2 cable dark rubber',(.008,.007,.006),.8)
    # Positions are ground intersections of the observed F135 pole foot pixels.
    x,y=6.1422,6.4330;rod('V2 wooden utility pole',(x,y,0),(x,y,7.7),.09,wood,14)
    for z in [6.8,7.25]:
        box('V2 utility pole crossarm',(x,y,z),(1.35,.10,.13),wood,.015)
        for dx in [-.5,0,.5]:rod('V2 ceramic wire insulator',(x+dx,y,z),(x+dx,y,z+.16),.04,steel,12)
    for i in range(4):
        dx=(i-1.5)*.28;cable('V2 overhead power cable '+str(i),[(-16+dx,-9,10.5),(-3+dx,.3,7.8),(x+dx,y,7.25),(15+dx,18,7.8)],black,.012)
    px,py=8.1455,-2.4352;rod('V2 near streetlight mast',(px,py,0),(px,py,7.2),.055,steel,16)
    cable('V2 streetlight curved arm',[(px,py,6.9),(px,py,7.25),(px-.55,py,7.45),(px-1.1,py,7.5)],steel,.055)
    box('V2 streetlight lamp head',(px-1.15,py,7.47),(.42,.20,.12),steel,.04)
    curb_red=material('V2 faded red curb paint',(.25,.045,.034),.9)
    for i in range(12):box('V2 faded red curb segment',(-7.4+i*1.3,-3.82,.03),(.82,.018,.10),curb_red,.008)
    for yy in [-4.03,-4.18]:box('V2 street edge white paint',(0,yy,-.073),(50,.065,.006),material('V2 worn road edge paint',(.57,.57,.52),.9))
    # Pavement joints are recessed dark hairlines with small physical widths.
    joint=material('V2 pavement joint',(.085,.085,.08),.95)
    for x in [-7.5+i*.8 for i in range(20)]:box('V2 pavement contraction joint',(x,-1.85,.002),(.009,3.65,.003),joint)
    for y in [-3.0,-2.2,-1.4,-.6]:box('V2 pavement transverse joint',(0,y,.002),(16,.009,.003),joint)
    far_pavement=material('V2 opposite sidewalk muted grey',(.30,.30,.28),.93)
    box('V2 opposite sidewalk',(0,-16.3,-.07),(70,4.0,.14),far_pavement,.02)
    box('V2 opposite curb',(0,-14.34,-.01),(70,.15,.18),far_pavement,.01)
    for x,y,h in [(-9,-20,10),(-2,-20.5,8),(5,-20,10),(12,-21,12)]:
        root,obs=import_asset('plane-tree',(x,y,-.06),target_height=h,rotation=x*.15);roots.append(root)
    distant=material('V2 distant neutral neighbourhood facade',(.32,.34,.31),.9)
    glazing=material('V2 distant neighbourhood glass',(.075,.11,.13),.3,.25)
    box('V2 distant low-rise context building',(-14,-27,2.6),(14,7,5.2),distant,.06)
    for x in [-19,-16.5,-14,-11.5,-9]:
        for z in [1.5,3.8]:box('V2 distant building window',(x,-23.48,z),(1.4,.035,1.5),glazing,.02)
    return roots
