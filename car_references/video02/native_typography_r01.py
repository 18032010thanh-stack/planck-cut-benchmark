"""Editable native V02 text. No source image or raster letter tracing."""
import math
from pathlib import Path


def build_typography(scene, context):
    import bpy
    from mathutils import Matrix, Vector
    camera=scene.camera
    cfg=context['layout']['native_typography']
    header_depth=float(cfg.get('camera_depth_m',.8))
    if not .02<=header_depth<=1.:raise ValueError('Native typography depth is outside the explicit camera overlay range')
    corners=camera.data.view_frame(scene=scene)
    xmin,xmax=min(p.x/-p.z for p in corners),max(p.x/-p.z for p in corners)
    ymin,ymax=min(p.y/-p.z for p in corners),max(p.y/-p.z for p in corners)
    def point(x,y,depth):
        return camera.matrix_world@Vector(((xmin+(xmax-xmin)*x/540)*depth,
                         (ymax-(ymax-ymin)*y/960)*depth,-depth))
    def ink(name,rgba):
        mat=bpy.data.materials.new(name);mat.use_nodes=True
        mat.node_tree.nodes.clear()
        e=mat.node_tree.nodes.new('ShaderNodeEmission');e.inputs['Color'].default_value=rgba
        e.inputs['Strength'].default_value=1
        out=mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
        mat.node_tree.links.new(e.outputs[0],out.inputs['Surface'])
        return mat
    black=ink('V02 title black',(0,0,0,1))
    white=ink('V02 subtitle white',(1,1,1,1))
    yellow=ink('V02 header yellow',(1,1,0,1))
    def flags(obj):
        for flag in ('visible_diffuse','visible_glossy','visible_shadow','visible_transmission','visible_volume_scatter'):
            if hasattr(obj,flag):setattr(obj,flag,False)
        obj['v02_native_typography']=True
    # Rounded plate is real planar Blender geometry in the camera frustum.
    x0,y0,x1,y1,r=70,121,470,206,6
    pts=[]
    for cx,cy,a in [(x1-r,y0+r,-90),(x1-r,y1-r,0),(x0+r,y1-r,90),(x0+r,y0+r,180)]:
        for n in range(9):
            q=math.radians(a+n*90/8)
            pts.append(point(cx+r*math.cos(q),cy+r*math.sin(q),(.805 if header_depth==.8 else header_depth*1.00625)))
    data=bpy.data.meshes.new('V02 rounded header plate');data.from_pydata(pts,[],[tuple(range(len(pts)))]);data.update()
    plate=bpy.data.objects.new(data.name,data);scene.collection.objects.link(plate);data.materials.append(yellow);flags(plate)
    fontroot=Path(context['root'])/'car_references/video02/fonts'
    headerfont=bpy.data.fonts.load(str(fontroot/'LuckiestGuy-Regular.ttf'))
    captionfont=bpy.data.fonts.load(str(fontroot/'Montserrat_700Bold.ttf'))
    made=[]
    def text(label,body,center,size,maxwidth,font,material,depth=header_depth,offset=0):
        data=bpy.data.curves.new(label,'FONT');data.body=body;data.font=font
        data.align_x='CENTER';data.align_y='CENTER';data.size=1;data.resolution_u=12;data.offset=offset
        obj=bpy.data.objects.new(label,data);scene.collection.objects.link(obj);data.materials.append(material)
        bpy.context.view_layer.update()
        unit=(ymax-ymin)*depth/960
        box=[Vector(v) for v in obj.bound_box]
        lo=Vector((min(v.x for v in box),min(v.y for v in box),0))
        hi=Vector((max(v.x for v in box),max(v.y for v in box),0))
        s=min(size*unit/max(hi.y-lo.y,1e-8),maxwidth*unit/max(hi.x-lo.x,1e-8))
        obj.matrix_world=camera.matrix_world@Matrix.Translation(camera.matrix_world.inverted()@point(*center,depth))@Matrix.Scale(s,4)@Matrix.Translation(-(lo+hi)/2)
        flags(obj);made.append({'object':label,'text':body,'canvas_center':center,'font':font.name,'source':'NATIVE_EDITABLE_FONT'})
        return obj
    text('V02 header line 1','THAT ONE FRIEND WHO',(270,145),29,349,headerfont,black)
    text('V02 header line 2','DRIVES LIKE WE RESPAWN:',(270,183),29,388,headerfont,black)
    cfg=context['layout']['native_typography']
    if cfg.get('dialogue'):
        # The contour is another editable FONT, with offset in font units.
        # Close cabin props can sit before0.8m. Keep dialogue on the same
        # explicit camera overlay plane as its title, preserving legacy S01.
        dialogue_outline_depth=.798 if header_depth==.8 else header_depth*.9975
        dialogue_depth=.797 if header_depth==.8 else header_depth*.99625
        text('V02 dialogue outline',cfg['dialogue'],(270,648),25.3,465,captionfont,black,dialogue_outline_depth,.045)
        text('V02 dialogue',cfg['dialogue'],(270,648),22.8,460,captionfont,white,dialogue_depth)
    return {'schema':'CAR_V02_NATIVE_TYPOGRAPHY_R01','frame':context['frame'],
            'plate_canvas':[x0,y0,x1,y1],'objects':made,
            'actual_source_text_manually_reviewed':True,'native_visual_pass':False}
