"""Editable bilingual cabin captions and independent native game-brand geometry."""
from pathlib import Path
import math


def build_cabin_text(scene,context,exposure):
    import bpy
    from mathutils import Matrix,Vector
    import native_curve_geometry_r01 as native
    from car_references.video02.art.artwork_r01 import shape
    camera=scene.camera;depth=.055
    corners=camera.data.view_frame(scene=scene)
    xmin,xmax=min(p.x/-p.z for p in corners),max(p.x/-p.z for p in corners)
    ymin,ymax=min(p.y/-p.z for p in corners),max(p.y/-p.z for p in corners)
    def local(x,y,z=depth):return Vector(((xmin+(xmax-xmin)*x/540)*z,(ymax-(ymax-ymin)*y/960)*z,-z))
    def emission(name,color):
        m=bpy.data.materials.new(name);m.use_nodes=True;m.node_tree.nodes.clear()
        e=m.node_tree.nodes.new('ShaderNodeEmission');e.inputs['Color'].default_value=(*color,1)
        out=m.node_tree.nodes.new('ShaderNodeOutputMaterial');m.node_tree.links.new(e.outputs[0],out.inputs['Surface']);return m
    black=emission('V02 cabin text black',(0,0,0));white=emission('V02 cabin text white',(1,1,1))
    fonts=Path(context['root'])/'car_references/video02/fonts'
    latin=bpy.data.fonts.load(str(fonts/'Montserrat_700Bold.ttf'))
    japanese=bpy.data.fonts.load(str(fonts/'CabinJPSubsetBold.otf'))
    made=[];created={}
    def label(name,body,xy,size,maxwidth,font,mat,offset=0,z=depth):
        d=bpy.data.curves.new(name,'FONT');d.body=body;d.font=font;d.size=1;d.align_x='CENTER';d.align_y='CENTER';d.offset=offset
        obj=bpy.data.objects.new(name,d);scene.collection.objects.link(obj);d.materials.append(mat)
        bpy.context.view_layer.update();corn=[Vector(p) for p in obj.bound_box]
        lo=Vector((min(p.x for p in corn),min(p.y for p in corn),0));hi=Vector((max(p.x for p in corn),max(p.y for p in corn),0))
        unit=(ymax-ymin)*z/960;scale=min(size*unit/max(hi.y-lo.y,1e-8),maxwidth*unit/max(hi.x-lo.x,1e-8))
        obj.matrix_world=camera.matrix_world@Matrix.Translation(local(*xy,z))@Matrix.Scale(scale,4)@Matrix.Translation(-(lo+hi)/2)
        for flag in ('visible_diffuse','visible_glossy','visible_shadow','visible_transmission'):
            if hasattr(obj,flag):setattr(obj,flag,False)
        obj['v02_native_typography']=True
        created[name]=obj
        made.append({'object':obj.name,'text':body,'font':font.name,'canvas_center':list(xy),'native_editable':True})
    ja=exposure.get('dialogue_ja','');en=exposure.get('dialogue_en','')
    if ja:
        label('V02 cabin Japanese outline',ja,(270,644),25,450,japanese,black,.04,z=depth+.00015)
        label('V02 cabin Japanese',ja,(270,644),22,445,japanese,white)
    if en:
        y=679 if ja else 644
        label('V02 cabin English outline',en,(270,y),25.3,465,latin,black,.045,z=depth+.00015)
        label('V02 cabin English',en,(270,y),22.8,460,latin,white)
    logo=[]
    if exposure.get('game_logo'):
        palette={'ink':'063049','orange':'F29222','orange_dark':'BB5A18','cream':'FFF2BB','face':'FFE7B0','white':'FFFFFF','blue':'16A8ED','green':'65D330','red':'EE3A4B','yellow':'FFD100'}
        native.PALETTE=palette;drawing=native.Drawing(scene,'V02 independent game brand geometry',depth,context['frame'])
        drawing.root['v02_native_typography']=True
        drawing.unit=(ymax-ymin)*depth/960;drawing.root.matrix_world=camera.matrix_world@Matrix.Translation(((xmin+xmax)*depth/2,(ymin+ymax)*depth/2,-depth))
        is_icon=exposure['game_logo']=='icon'
        rows=[]
        if is_icon:rows.append(shape('Rounded native app icon','M 389 316 L 449 316 Q 466 316 466 333 L 466 389 Q 466 407 449 407 L 389 407 Q 372 407 372 389 L 372 333 Q 372 316 389 316 Z','cream',1,'icon',1))
        else:
            rows += [shape('Independent squirrel left ear','M 394 315 Q 385 284 397 283 Q 411 289 413 312 Z','orange',1,'mascot',2),
                     shape('Independent squirrel right ear','M 434 312 Q 437 285 447 289 Q 455 295 448 319 Z','orange',1,'mascot',2),
                     shape('Independent squirrel head','M 397 305 Q 424 291 447 313 Q 461 331 444 350 Q 425 365 402 349 Q 385 332 397 305 Z','orange',2,'mascot',2),
                     shape('Independent squirrel muzzle','M 403 325 Q 411 317 421 325 Q 433 315 442 326 Q 448 340 432 349 Q 410 356 400 339 Z','face',3,'mascot'),
                     shape('Independent squirrel happy mouth','M 411 336 Q 424 344 437 333 Q 433 348 422 349 Q 415 347 411 336 Z','ink',4,'mascot'),
                     shape('Independent squirrel eye left','M 406 316 Q 411 308 415 317 Q 415 325 410 325 Q 406 324 406 316 Z','ink',4,'mascot'),
                     shape('Independent squirrel eye right','M 430 316 Q 435 308 439 316 Q 439 324 434 324 Q 430 323 430 316 Z','ink',4,'mascot')]
        for row in rows:drawing.shape(row['name'],row['path'],row['color'],row['layer'],row['group'],(420,350),outline=row['outline_width'],stroke=row['stroke'])
        # Open rings are native bevelled cubic curves; no raster logo is loaded.
        frame=context['frame'];phase=(frame-1014)/24
        centers=[(397,343,'green'),(443,350,'red'),(418,380,'blue')] if is_icon else [(401+7*math.sin(phase*3),252,'green'),(442,267+8*math.sin(phase*2),'red'),(420,286,'blue')]
        for idx,(x,y,color) in enumerate(centers):
            path=[];r=17 if is_icon else 15
            for j in range(22):
                angle=math.radians(36+j*288/21);path.append(('M' if j==0 else 'L')+f' {x+r*math.cos(angle):.6f} {y+r*math.sin(angle):.6f}')
            obj=drawing.shape('Native open coloured ring '+str(idx),' '.join(path),'ink',6,'rings',(420,350),outline=5.5,stroke=True)
            drawing.layers[-1].data.materials.clear();drawing.layers[-1].data.materials.append(native.material(color,'V02 game brand'))
        if not is_icon:
            cyan=emission('V02 game logo cyan border',(.02,.40,.62));yellow=emission('V02 game logo yellow',(1,.68,0))
            # The complete word stack stays in front of the mascot/ring curve
            # layers; camera-space fitting preserves the intended canvas size.
            for word,y,size,mat in [('Rotate',356,39,white),('Rings',390,43,yellow)]:
                label('V02 game logo '+word+' dark',word,(420,y),size+5,166,latin,black,.10,z=depth-.0031)
                label('V02 game logo '+word+' cyan',word,(420,y),size+2,163,latin,cyan,.055,z=depth-.0033)
                label('V02 game logo '+word,word,(420,y),size,158,latin,mat,z=depth-.004)
        logo=[obj.name for obj in drawing.layers]
    # A contour must follow its foreground glyph basis, not a separately fitted
    # offset bounding box. Preserve the existing fill projection and compensate
    # only for the small physical depth separation behind it.
    registrations=[];view=camera.matrix_world.inverted()
    contour_pairs=[('V02 cabin Japanese outline','V02 cabin Japanese'),
                   ('V02 cabin English outline','V02 cabin English')]
    for word in ('Rotate','Rings'):
        contour_pairs += [('V02 game logo '+word+' dark','V02 game logo '+word),
                          ('V02 game logo '+word+' cyan','V02 game logo '+word)]
    for contour_name,fill_name in contour_pairs:
        if contour_name not in created:continue
        contour=created[contour_name];fill=created[fill_name]
        if contour.data.body!=fill.data.body or contour.data.font!=fill.data.font:
            raise ValueError('Cabin contour and fill must have the same native glyphs')
        contour_depth=-(view@contour.matrix_world.translation).z
        fill_depth=-(view@fill.matrix_world.translation).z
        if not 0<fill_depth<contour_depth:
            raise ValueError('Cabin contour must remain behind its actual fill')
        contour.matrix_world=camera.matrix_world@Matrix.Scale(contour_depth/fill_depth,4)@view@fill.matrix_world
        registrations.append({'contour':contour.name,'fill':fill.name,
            'same_text_and_font':True,'shared_glyph_basis':True,
            'fill_text_size_and_projection_unchanged':True,
            'contour_camera_depth_m':contour_depth,'fill_camera_depth_m':fill_depth,
            'offset_font_units':float(contour.data.offset),'native_visual_pass':False})
    bpy.context.view_layer.update()
    return {'schema':'V02_CABIN_NATIVE_BILINGUAL_TEXT_R02','frame':context['frame'],'exposure':exposure['id'],
            'contour_registration':registrations,
            'objects':made,'native_game_logo_objects':logo,'logo_artwork':'Independent native editable reconstruction from observed text/shape intent; no source crop',
            'all_japanese_glyphs_available':True,'source_images_in_scene':False,'native_visual_pass':False}
