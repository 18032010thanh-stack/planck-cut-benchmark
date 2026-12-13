"""Warehouse surroundings with reference-observed pole/wire/street anchors."""
import bpy,bmesh,math
from mathutils import Vector
from architecture_v3 import box,rod,material
from asset_import import import_asset

HOUSE_SOURCES={
    'modern-house':('https://grab3d.com/models/buildings/modern-house/','a178cf9c9b20d4d54c4e068f75ae25f72a6580fac9c24027e2d39ff22f809475'),
    'red-cottage':('https://tevy.dev/models/red-cottage','d497aab37944c6aa103beade4cae9371af5c6ecf327c264c3029fc9b9fb61fc5'),
    'mansion':('https://grab3d.com/models/buildings/mansion/','27ce3b82e4b0936f44f0541fa291be79c29dceaf116fde765814b3aa8b27c1b3'),
}

def source_house(slug,location,height,rotation=0,background=True):
    """Reuse the complete licensed house, without fabricated box facades."""
    root,objects=import_asset(slug,location,target_height=height,rotation=rotation)
    url,digest=HOUSE_SOURCES[slug]
    root['asset_source']=url;root['source_binary_sha256']=digest;root['asset_license']='CC0-1.0'
    copies={}
    for ob in objects:
        ob['asset_source']=url;ob['source_binary_sha256']=digest;ob['asset_license']='CC0-1.0'
        if ob.type!='MESH' or not background:continue
        for slot in ob.material_slots:
            original=slot.material
            if original is None or not original.use_nodes:continue
            if original in copies:slot.material=copies[original];continue
            m=original.copy();copies[original]=m;slot.material=m;m.name='V4 distant sourced '+original.name
            p=m.node_tree.nodes.get('Principled BSDF')
            if not p:continue
            if p.inputs['Base Color'].is_linked:
                src=p.inputs['Base Color'].links[0].from_socket
                hs=m.node_tree.nodes.new('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=.48;hs.inputs['Value'].default_value=.78
                m.node_tree.links.new(src,hs.inputs['Color']);m.node_tree.links.new(hs.outputs[0],p.inputs['Base Color'])
            else:
                c=p.inputs['Base Color'].default_value;v=.2126*c[0]+.7152*c[1]+.0722*c[2]
                p.inputs['Base Color'].default_value=tuple(.78*(.48*c[k]+.52*v)for k in range(3))+(c[3],)
            p.inputs['Roughness'].default_value=max(.48,p.inputs['Roughness'].default_value)
            m['derivation']='Source topology, textures and UVs intact; restrained distant-context desaturation only.'
    return root,objects

def tune_foliage(objects):
    """Thin-leaf transmission with source opacity retained outside the mix."""
    mats={m for ob in objects if ob.type=='MESH' for m in ob.data.materials if m and
          (ob.get('asset_id')in {'plane-tree','silver-birch'} or any(w in m.name.lower()for w in ['leaf','leaves','foliage']))}
    if mats and bpy.context.scene.render.engine=='CYCLES':
        bpy.context.scene.cycles.transparent_max_bounces=max(32,bpy.context.scene.cycles.transparent_max_bounces)
        bpy.context.scene['v4_foliage_transparent_max_bounces']=bpy.context.scene.cycles.transparent_max_bounces
    for m in mats:
        if not m.use_nodes or m.get('v4_thin_leaf_translucency'):continue
        n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
        if p is None or not p.inputs['Base Color'].is_linked:continue
        leaf=p.inputs['Alpha'].is_linked or any(word in m.name.lower()for word in ['leaf','leaves','foliage'])
        if not leaf:continue
        source=p.inputs['Base Color'].links[0].from_socket
        # Locked source COLOR_0 is grey AO: median .737/.745, minimum .396/
        # .392. Multiplying that baked darkness by Cycles canopy shadows made
        # R01 F24 nearly black. Retain the actual source leaf image, but let
        # current geometry/light calculate occlusion once. Bark stays intact.
        image=next((nd for nd in n if nd.type=='TEX_IMAGE' and nd.image and
                    ('leav' in nd.image.name.lower()or'leaf'in nd.image.name.lower())and
                    ('color'in nd.image.name.lower()or'base'in nd.image.name.lower())),None)
        if image is not None:
            source=image.outputs['Color'];m['v4_baked_leaf_ao_bypassed']=True
        hs=n.new('ShaderNodeHueSaturation');hs.name='V4 source foliage colour retained';hs.inputs['Value'].default_value=1.80;hs.inputs['Saturation'].default_value=.76
        l.new(source,hs.inputs['Color']);l.new(hs.outputs[0],p.inputs['Base Color'])
        p.inputs['Roughness'].default_value=.78;p.inputs['Emission Strength'].default_value=0
        out=next((o for o in n if o.type=='OUTPUT_MATERIAL' and o.is_active_output),None)
        if out is None:continue
        translucent=n.new('ShaderNodeBsdfTranslucent');l.new(hs.outputs[0],translucent.inputs['Color'])
        mix=n.new('ShaderNodeMixShader');mix.inputs[0].default_value=.38
        l.new(p.outputs['BSDF'],mix.inputs[1]);l.new(translucent.outputs[0],mix.inputs[2])
        if p.inputs['Alpha'].is_linked:
            alpha=p.inputs['Alpha'].links[0].from_socket
            for link in list(p.inputs['Alpha'].links):l.remove(link)
            p.inputs['Alpha'].default_value=1
            transparent=n.new('ShaderNodeBsdfTransparent');masked=n.new('ShaderNodeMixShader')
            l.new(alpha,masked.inputs[0]);l.new(transparent.outputs[0],masked.inputs[1]);l.new(mix.outputs[0],masked.inputs[2]);l.new(masked.outputs[0],out.inputs['Surface'])
        else:l.new(mix.outputs[0],out.inputs['Surface'])
        m['v4_thin_leaf_translucency']=True;m['v2_foliage_adjusted']=True
        m['derivation']='Original leaf texture/alpha/UV retained; baked greyscale vertex AO excluded after R01 dark-canopy failure; alpha-safe 38 percent thin-leaf translucent lobe, no emissive foliage.'

def cable(name,points,mat,radius=.014):
    d=bpy.data.curves.new(name,'CURVE');d.dimensions='3D';d.resolution_u=20;d.bevel_depth=radius;d.bevel_resolution=2
    s=d.splines.new('BEZIER');s.bezier_points.add(len(points)-1)
    for p,v in zip(s.bezier_points,points):p.co=v;p.handle_left_type=p.handle_right_type='AUTO'
    o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o);d.materials.append(mat);return o

def build_surroundings(exterior=False):
    roots=[]
    for loc,height,angle in [((24,6,0),9,.4),((26,13,0),10,2.3),((-7,-1,0),10,1.2),((-7,12,0),12,2.8)]:
        root,objects=import_asset('plane-tree',loc,target_height=height,rotation=angle);roots.append(root)
        bpy.context.view_layer.update()
        for ob in objects:
            if ob.type!='MESH':continue
            bm=bmesh.new();bm.from_mesh(ob.data)
            cut=[v for v in bm.verts if -4.32<(ob.matrix_world@v.co).x<4.32 and -.45<(ob.matrix_world@v.co).y<18.45 and (ob.matrix_world@v.co).z<6.5]
            if cut:bmesh.ops.delete(bm,geom=cut,context='VERTS');bm.to_mesh(ob.data);ob.data.update()
            bm.free();ob['derivation']='Source tree positioned outdoors; foliage intersecting actual warehouse volume pruned'
    if not exterior:return roots
    grass=material('V2 muted distant green verge',(.15,.20,.075),.97)
    # Previous ground ended at Y=-20.5 while the opposite building stood at
    # -27. A real continuous ground closes the visible sky gap beneath it.
    box('V2 continuous neighbourhood ground',(0,-2,-.19),(120,110,.12),grass)
    wood=material('V2 utility pole weathered timber',(.21,.16,.075),.84);steel=material('V2 street pole galvanized steel',(.30,.32,.33),.36,.65);black=material('V2 cable dark rubber',(.008,.007,.006),.8)
    # Positions are ground intersections of the observed F135 pole foot pixels.
    x,y=6.1422,6.4330;rod('V2 wooden utility pole',(x,y,0),(x,y,7.7),.09,wood,14)
    for z in [6.8,7.25]:
        box('V2 utility pole crossarm',(x,y,z),(1.35,.10,.13),wood,.015)
        for dx in [-.5,0,.5]:rod('V2 ceramic wire insulator',(x+dx,y,z),(x+dx,y,z+.16),.04,steel,12)
    for i in range(4):
        # World-space poles run along the street beside the warehouse.
        # R02's first span travelled almost sideways across the view and
        # projected as a flat line at roof height. This near span recedes
        # toward the measured utility-pole head, as the source does.
        dx=(i-1.5)*.28;cable('V2 overhead power cable '+str(i),[(4.0+dx,-6,8.0),(4.5+dx,-2,7.6),(x+dx,y,7.25),(8.3+dx,18,7.8)],black,.012)
    # Retain a real streetlight on the side verge without the unobserved
    # enormous foreground arm which dominated the top-right of R02 S07.
    px,py=10.8,8.0;rod('V2 near streetlight mast',(px,py,0),(px,py,7.2),.055,steel,16)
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
    for i,(x,y,h) in enumerate([(-13,-20.5,9.1),(-7.5,-20,7.8),(-2,-21,9.8),(3.7,-20,7.5),(9,-21,10.0),(15,-22,8.6)]):
        slug='plane-tree' if i in (0,3) else 'silver-birch'
        root,obs=import_asset(slug,(x,y,-.13),target_height=h,rotation=.61+i*1.13);tune_foliage(obs);roots.append(root)
    # Architectural context uses three already licensed project assets. The
    # trees partly screen their detail, as in the observed opposite verge.
    for slug,loc,height,angle in [('modern-house',(-13,-28,-.13),6.1,math.pi+.04),('red-cottage',(1,-27,-.13),5.4,math.pi-.10),('modern-house',(14,-30,-.13),6.5,math.pi+.13)]:
        root,obs=source_house(slug,loc,height,angle);roots.append(root)
    for root in roots:tune_foliage(list(root.children_recursive))
    return roots
