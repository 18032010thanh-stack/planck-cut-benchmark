"""Build editable Blender conform with relative media references and cut markers."""
import bpy,os,sys,json
from pathlib import Path
def conform(path,filename,start,stop,media,markers):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name='Astra | Edit'
    scene.render.resolution_percentage=100
    scene.render.resolution_x=1080;scene.render.resolution_y=1920;scene.render.fps=24
    scene.frame_start=1;scene.frame_end=stop-start
    scene.view_settings.view_transform='Standard'
    scene.render.image_settings.file_format='FFMPEG';scene.render.ffmpeg.format='MPEG4'
    scene.render.ffmpeg.codec='H264';scene.render.ffmpeg.audio_codec='AAC'
    scene.render.ffmpeg.constant_rate_factor='HIGH'
    scene.render.filepath='//Master.mp4'
    seq=scene.sequence_editor_create()
    for tag,frame in markers:
        scene.timeline_markers.new(tag,frame=frame+1-start)
    for kind,name,channel,t,src in media:
        loc=os.path.abspath(os.path.join(path,src))
        if kind=='sound':
            elem=seq.sequences.new_sound(name,loc,channel,t-start+1)
            elem.sound.filepath='//'+src
        else:
            elem=seq.sequences.new_movie(name,loc,channel,t-start+1)
            elem.filepath='//'+src
    if bpy.context.screen:
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                area.type='SEQUENCE_EDITOR'
                if hasattr(area.spaces.active,'view_type'):
                    area.spaces.active.view_type='SEQUENCER_PREVIEW'
    for n in ['ink.py','figure.py','test.py','edit.py','action.py','music.py']:
        if os.path.isfile(n):
            t=bpy.data.texts.load(os.path.abspath(n));t.filepath=''
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(path,filename)),compress=True,relative_remap=False)
