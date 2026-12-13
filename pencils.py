"""Create an additional editable Grease Pencil pose library from the analytical ink rig.
One key per frame, no imported footage. Stroke contours flattened to < 0.55 screen units.
"""
import bpy,os,math
import ink
from ink import actor,begin,hand
assert os.environ.get('GITHUB_ACTIONS')=='true'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.resolution_x=1080;sc.render.resolution_y=1920;sc.render.resolution_percentage=100;sc.render.fps=24
sc.view_settings.view_transform='Standard'
cam=bpy.data.cameras.new('Film Gate');cam.type='ORTHO';cam.ortho_scale=9.60
camera=bpy.data.objects.new('Portrait',cam);sc.collection.objects.link(camera);camera.location.z=10;sc.camera=camera
bank=getattr(bpy.data,'grease_pencils_v3',None) or getattr(bpy.data,'grease_pencils')
if hasattr(bpy.data,'grease_pencils_v3'):bank=bpy.data.grease_pencils_v3
gp=bank.new('Ink library')
ob=bpy.data.objects.new('Wardrobe | Red + Green',gp);sc.collection.objects.link(ob)
if hasattr(gp,'stroke_depth_order'):gp.stroke_depth_order='2D'
layer=gp.layers.new('Poses',set_active=True)
layer.use_lights=False
cache={};records=[]
def rgba(c):
    rgb=ink.col(c)
    return tuple(v**2.2 for v in rgb[:3])+(rgb[-1],)
def style(fill,stroke):
    pair=(fill,stroke)
    if pair in cache:return cache[pair]
    m=bpy.data.materials.new((fill or 'n/a')+' | '+(stroke or 'n/a'))
    bpy.data.materials.create_gpencil_data(m)
    d=m.grease_pencil;d.show_stroke=bool(stroke);d.show_fill=bool(fill)
    if fill:d.fill_color=rgba(fill)
    if stroke:d.color=rgba(stroke)
    ob.data.materials.append(m);i=len(cache);cache[pair]=i
    return i
def record(c,w,k):
    ctx=ink.ctx
    m=ctx.get_matrix()
    sx,sy=m.transform_distance(1,0)
    radius=max(.0001,math.hypot(sx,sy)*w/400)
    ctx.set_tolerance(.48)
    points=[]
    idx=style(c,k if w else None)
    for code,xy in ctx.copy_path_flat():
        if code==0 or code==3:
            if len(points)>=2:records.append((idx,points,radius,code==3))
            points=[]
        if code in (0,1):
            x,y=m.transform_point(*xy)
            points.append(((x-540)/200,(960-y)/200,0))
    if len(points)>=2:records.append((idx,points,radius,False))
    ctx.new_path()
ink.paint=record

import action,json
action.phon=json.load(open('audio/jaw.json'))
for name,f in action.markers:sc.timeline_markers.new(name,frame=f)
for fr in range(1,600):
        records.clear()
        action.cast(fr)
        d=layer.frames.new(fr).drawing
        if not records:continue
        d.add_strokes([len(q[1]) for q in records])
        for stroke,(idx,pts,r,cyc) in zip(d.strokes,records):
            stroke.cyclic=cyc;stroke.material_index=idx
            for point,xyz in zip(stroke.points,pts):
                point.position=xyz;point.opacity=1;point.radius=r
        if hasattr(d,'tag_positions_changed'):d.tag_positions_changed()
bpy.context.view_layer.objects.active=ob
ob.select_set(True)
sc.frame_start=1;sc.frame_end=599;sc.frame_set(1)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.overlay.show_overlays=False
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('delivery/Astra-Ink.blend'),compress=True)

bpy.ops.wm.open_mainfile(filepath=os.path.abspath('delivery/Astra-Ink.blend'))
assert len(bpy.context.scene.objects['Wardrobe | Red + Green'].data.layers[0].frames)==599
from timeline import conform
conform('delivery','Astra-Edit.blend',1,600,[('movie','S01',1,1,'Astra.mp4'),('sound','Stereo',2,1,'mix.wav')],action.markers)
sc=bpy.context.scene
for name,f in action.markers[1:]:
    for st in sc.sequence_editor.sequences_all:
        if st.type=='MOVIE' and st.frame_final_start<f<st.frame_final_end:st.frame_final_end=f
    st=sc.sequence_editor.sequences.new_movie(name,os.path.abspath('delivery/Astra.mp4'),1,1)
    st.filepath='//Astra.mp4';st.frame_offset_start=f-1
sc.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('delivery/Astra-Edit.blend'),compress=True,relative_remap=False)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('delivery/Astra-Edit.blend'))
assert sorted((st.frame_final_start,st.frame_final_end-1) for st in bpy.context.scene.sequence_editor.sequences_all if st.type=='MOVIE')==[tuple(v['frames']) for v in action.rows.values()]
