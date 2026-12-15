# Editable sequence. Paths in the saved blend remain relative after unpacking.
import bpy,os,sys,json
from pathlib import Path
sc=bpy.context.scene
sc.render.resolution_x=1080
sc.render.resolution_y=1920
sc.render.resolution_percentage=100
sc.render.fps=24
sc.view_settings.view_transform='Standard'
sc.frame_start=1
sc.frame_end=599
seq=sc.sequence_editor_create()
def strip(name,channel,folder,frames):
    st=seq.sequences.new_image(name,os.path.abspath(folder+'/'+frames[0]),channel=channel,frame_start=1)
    for n in frames[1:]:st.elements.append(n)
    st.frame_final_duration=len(frames)
    st.blend_type='ALPHA_OVER'
    return st
data=json.loads(Path('layers/plates.json').read_text())
base=strip('Cycles / environment',1,'layers/clean',[f'F{data[str(f)]:04}.png' for f in range(1,600)])
ink=strip('Astra / cels',2,'layers/art',[f'F{f:04}.png' for f in range(1,600)])
for f,v in [(140,1),(141,.1),(150,1)]:
    ink.blend_alpha=v
    ink.keyframe_insert(data_path='blend_alpha',frame=f)
seq.sequences.new_sound('AAC',os.path.abspath('layers/REFERENCE_AUDIO.m4a'),channel=3,frame_start=1)
for s,f in enumerate([1,12,36,54,69,86,118,155,185,200,249,263,336,367,414,433,446,476,506,532,549,565,582],1):sc.timeline_markers.new('S%02d'%s,frame=f)
for n in ('assemble.py','cels.py','construction.py','dialogue.py'):
    bpy.data.texts.load(os.path.abspath('astra_ink/'+n),internal=True)
sc.frame_set(251)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('layers/Astra_Dream_House.blend'),relative_remap=True)
bpy.ops.file.make_paths_relative()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
bpy.ops.wm.open_mainfile(filepath=bpy.data.filepath,use_scripts=False)
for st in bpy.context.scene.sequence_editor.sequences:
    if st.type=='IMAGE':
        assert len(st.elements)==599 and all((Path(bpy.path.abspath(st.directory))/el.filename).is_file() for el in st.elements)
