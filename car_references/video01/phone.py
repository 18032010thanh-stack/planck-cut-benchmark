"""Native phone body/UI and same-frame reconstructed camera capture.

Layout landmarks are measured from the supplied film, but no film pixels are
used in any material. All icons are curves/meshes; the only screen image is a
fresh GitHub Blender render of the reconstructed scene.
"""
import json
import hashlib
import math
from pathlib import Path

import bpy

from . import common


def _emission(name, color):
    material=bpy.data.materials.get(name)
    if material:return material
    material=bpy.data.materials.new(name);material.use_nodes=True
    nodes=material.node_tree.nodes;nodes.clear()
    out=nodes.new('ShaderNodeOutputMaterial');em=nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value=(*color[:3],1)
    if name=='Phone UI white flat':
        # Native emissive UI must remain white after the scene view transform.
        # R04 strength1 produced visibly grey status/app/capture lettering.
        em.inputs['Strength'].default_value=4.0
    material.node_tree.links.new(em.outputs[0],out.inputs['Surface'])
    return material


def build_phone(cam,source_camera=None,progress=0,sold=False):
    distance=.55
    # Source F131 body bounds: x232..900/y378..1724 at1080x1920.
    # The later app shot grows slightly as the phone moves toward the viewer.
    frame=int(bpy.context.scene.get('reference_frame',131))
    growth=1.0 if frame<350 else 1.035
    shift_y=0. if frame<350 else -25.
    white=_emission('Phone UI white flat',(1,1,1))
    black=_emission('Phone bezel black flat',(.001,.001,.001))
    green=_emission('Phone UI dark green',(.003,.035,.008))
    blue=_emission('Phone Photo blue',(.035,.19,.80))
    charcoal=_emission('Phone selector charcoal',(.015,.015,.017))
    grey=_emission('Phone secondary gray',(.34,.34,.34))

    def xy(point,depth):
        width,height=common._view_dimensions(cam,depth)
        x=566+(point[0]-566)*growth
        y=1051+(point[1]-1051)*growth+shift_y
        return ((x/1080-.5)*width,(.5-y/1920)*height,0.)

    def finish(ob,depth):
        ob.parent=cam;ob.location=(0,0,-depth);ob.rotation_euler=(0,0,0)
        ob.visible_shadow=False;ob.visible_glossy=False;ob.visible_diffuse=False
        ob['provenance']='Native Blender phone geometry/UI, no reference pixels'
        return ob

    def polygon(name,points,material,depth,uv_bounds=None):
        mesh=bpy.data.meshes.new('Phone '+name+' mesh')
        mesh.from_pydata([xy(p,depth) for p in points],[],[tuple(range(len(points)))])
        mesh.materials.append(material);mesh.update()
        if uv_bounds:
            left,top,w,h=uv_bounds
            uv=mesh.uv_layers.new(name='Full screen image UV')
            for poly in mesh.polygons:
                for li in poly.loop_indices:
                    px,py=points[mesh.loops[li].vertex_index]
                    uv.data[li].uv=((px-left)/w,1-(py-top)/h)
        ob=bpy.data.objects.new('Phone '+name,mesh);bpy.context.scene.collection.objects.link(ob)
        return finish(ob,depth)

    def rounded(name,left,top,w,h,r,material,depth,screen=False):
        points=[]
        for cx,cy,start in [(left+w-r,top+r,-90),(left+w-r,top+h-r,0),
                            (left+r,top+h-r,90),(left+r,top+r,180)]:
            for i in range(13):
                a=math.radians(start+i*90/12);points.append((cx+r*math.cos(a),cy+r*math.sin(a)))
        return polygon(name,points,material,depth,(left,top,w,h) if screen else None)

    def circle(name,cx,cy,r,material,depth):
        return polygon(name,[(cx+r*math.cos(k*math.tau/64),cy+r*math.sin(k*math.tau/64)) for k in range(64)],material,depth)

    def line(name,points,radius,material,depth,closed=False):
        data=bpy.data.curves.new('Phone '+name,'CURVE');data.dimensions='3D'
        data.bevel_depth=radius*common._view_dimensions(cam,depth)[1]/1920*growth
        data.bevel_resolution=3;data.resolution_u=1
        spline=data.splines.new('POLY');spline.points.add(len(points)-1)
        for p,q in zip(spline.points,points):p.co=(*xy(q,depth),1)
        spline.use_cyclic_u=closed
        ob=bpy.data.objects.new('Phone '+name,data);bpy.context.scene.collection.objects.link(ob)
        data.materials.append(material);return finish(ob,depth)

    def text(label,cx,cy,height,material=white,limit=None,bold=False,rotation=0):
        depth=distance-.006
        font=common.REPO/'shared/fonts/Montserrat_700Bold.ttf'
        if not font.is_file():raise FileNotFoundError('Pinned phone UI font is missing: '+str(font))
        ob=common.text3d('Phone UI '+label,label,(0,0,0),height*common._view_dimensions(cam,depth)[1]/1920,
                         material,rotation=(0,0,0),font=font)
        ob.data.extrude=0;finish(ob,depth);ob.location=(*xy((cx,cy),depth)[:2],-depth)
        ob.rotation_euler.z=rotation
        bpy.context.view_layer.update()
        desired=height*common._view_dimensions(cam,depth)[1]/1920*growth
        if ob.dimensions.y>0:ob.scale=(desired/ob.dimensions.y,)*3
        bpy.context.view_layer.update()
        if limit and ob.dimensions.x>limit*common._view_dimensions(cam,depth)[0]/1080*growth:
            factor=limit*common._view_dimensions(cam,depth)[0]/1080*growth/ob.dimensions.x
            ob.scale*=factor
        if label=='Photo' and scene.get('shot_id')=='V01_S07' and 125<=frame<=151:
            # H125/H129 show intermittent missing glyphs: this text and the
            # blue selected button both occupied camera-local z=-.544m.
            # Move only the completed flat text face .1mm toward the viewer.
            # Its curve, scale, XY placement, font and all other UI stay intact.
            # Include the same-frame outgoing S07 component at144..151.
            ob.location.z += .0001
            ob['s07_photo_label_depth_clearance_m']=.0001
            ob['s07_photo_label_depth_basis']='H125/H129 actual coplanar glyph loss; native recheck pending'
        return ob

    body=rounded('body',232,378,668,1346,100,black,distance)
    screen_material=bpy.data.materials.new('Same-frame Blender phone capture');screen_material.use_nodes=True
    nodes,links=screen_material.node_tree.nodes,screen_material.node_tree.links;nodes.clear()
    out=nodes.new('ShaderNodeOutputMaterial');em=nodes.new('ShaderNodeEmission');texture=nodes.new('ShaderNodeTexImage')
    texture.name='Auxiliary screen render';texture.extension='EXTEND'
    image=bpy.data.images.new('V01_PENDING_AUXILIARY_CAPTURE',360,640)
    image.generated_color=(0,0,0,1);texture.image=image
    links.new(texture.outputs['Color'],em.inputs['Color']);links.new(em.outputs[0],out.inputs[0])
    screen=rounded('live camera screen',246,394,640,1193,90,screen_material,distance-.002,True)
    # Deliberately author full 0..1 face UVs: Blender cube atlas UVs would crop
    # the screen to one sixth of the auxiliary photograph.
    bpy.context.view_layer.update()
    if source_camera is None:
        source_camera=bpy.data.objects.new('V01 phone capture camera',cam.data.copy())
        bpy.context.scene.collection.objects.link(source_camera)
        source_camera.matrix_world=cam.matrix_world.copy();source_camera.data.dof.use_dof=False
    scene=bpy.context.scene
    scene['auxiliary_camera']=source_camera.name;scene['auxiliary_image']=image.name
    scene['auxiliary_exclude_prefixes']=json.dumps(['Phone','Reference title','Title yellow'])
    scene['phone_layout_reference']='Native F131 measured UI; generated camera texture only'
    scene['phone_font_source']='shared/fonts/Montserrat_700Bold.ttf'
    scene['phone_font_license']='SIL Open Font License 1.1; shared/fonts/Montserrat-OFL.txt'
    scene['phone_font_sha256']=hashlib.sha256((common.REPO/'shared/fonts/Montserrat_700Bold.ttf').read_bytes()).hexdigest()

    rounded('top notch',450,403,215,65,29,black,distance-.004)
    text('6:39',344,439,25)
    for k in range(3):rounded('cellular bar',711+k*9,438-k*4,4,8+k*4,1,white,distance-.004)
    for rad in (10,17):
        line('wifi arc',[(768+rad*math.cos(a),446+rad*math.sin(a)) for a in [math.radians(220+i*100/16) for i in range(17)]],2,white,distance-.004)
    circle('wifi point',768,445,2.6,white,distance-.004)
    rounded('battery',795,421,42,24,7,_emission('Phone battery pale',(.55,.65,.26)),distance-.004)
    text('47',813,434,17,black)
    circle('close green',300,533,33,green,distance-.004)
    line('close slash1',[(289,522),(311,544)],4,white,distance-.005)
    line('close slash2',[(289,544),(311,522)],4,white,distance-.005)
    circle('flash green',828,528,33,green,distance-.004)
    polygon('flash bolt',[(829,508),(817,532),(828,530),(821,549),(840,524),(828,526)],white,distance-.005)
    text('A',842,543,14)
    for radius in (43,28):
        line('SellRaze hexagon',[(405+radius*math.cos(math.radians(10)+k*math.tau/6),552+radius*math.sin(math.radians(10)+k*math.tau/6)) for k in range(6)],4,white,distance-.005,True)
    text('SellRaze',618,555,66,white,300,True)
    for cx,cy,a in [(389,783,180),(743,783,270),(743,1128,0),(389,1128,90)]:
        line('capture bracket',[(cx+43*math.cos(math.radians(a+i*90/12)),cy+43*math.sin(math.radians(a+i*90/12))) for i in range(13)],2.3,white,distance-.004)
    text('Capture item',565,1268,40,white,300,True)
    circle('shutter outer',574,1444,65,white,distance-.004)
    circle('shutter separator',574,1444,60,grey,distance-.005)
    circle('shutter inner',574,1444,55,white,distance-.006)
    for cx,label in [(337,'UPLOAD'),(821,'ROTATE')]:
        circle(label+' green',cx,1448,33,green,distance-.004)
        text(label,cx,1511,16,white,100,True)
    rounded('upload photograph outline',320,1435,33,28,6,white,distance-.005)
    rounded('upload photograph inside',325,1440,23,18,3,green,distance-.006)
    circle('upload sun',341,1444,3,white,distance-.007)
    polygon('upload mountain',[(325,1458),(332,1448),(338,1455),(343,1451),(349,1458)],white,distance-.007)
    for start in (-75,105):
        pts=[(821+16*math.cos(math.radians(start+i*140/15)),1448+16*math.sin(math.radians(start+i*140/15))) for i in range(16)]
        line('rotate arrow arc',pts,3.2,white,distance-.005)
        p=pts[-1];polygon('rotate arrow head',[p,(p[0]-8,p[1]-3),(p[0]-3,p[1]+7)],white,distance-.006)
    rounded('selector border',401,1592,343,84,39,grey,distance-.004)
    rounded('selector track',405,1596,335,76,35,charcoal,distance-.005)
    rounded('photo selected',410,1602,163,64,31,blue,distance-.006)
    text('Photo',491,1634,21,white,105,True);text('Video',651,1634,21,grey,105)
    if sold:
        # First visible in F383; root supplies the observed onset.
        red=_emission('Phone SOLD red',(1,.008,.008))
        stamp=text('SOLD',563,950,110,red,405,True,rotation=-.13)
        line('SOLD stamp border',[(342,875),(780,875),(780,1025),(342,1025)],5,red,distance-.007,True)
    scene['phone_screen_bounds_reference_px']=json.dumps([246,394,886,1587])
    return {'body':body,'screen':screen,'camera':source_camera}
