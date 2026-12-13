"""Isolated f553 environment build/reopen QA. No Blender rendering."""
import argparse, hashlib, json, math, sys
from pathlib import Path
import bpy

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
for p in (HERE, HERE.parent/'candidatecar_v3', PROJECT/'shared/tools'):
    sys.path.insert(0, str(p))

from cameras_v3 import SHOTS, install_camera
from film_environment import build_environment
from render_profile import apply_cycles_profile

ACTOR_MARKERS = ('art_actor_id','art_film_state','authored_curve')
ACTOR_MODULES = ('film_actors','poses_ab','terminal_actions','pose_support','opening_actor_placement')

def validate(scene, shot, start, end):
    leaked=[ob.name for ob in scene.objects if any(k in ob for k in ACTOR_MARKERS)]
    assert not leaked, ('old actor markers',leaked)
    assert not any(k in sys.modules for k in ACTOR_MODULES), 'Old actor modules loaded'
    assert scene.camera and scene.camera.type=='CAMERA'
    assert (scene.frame_start,scene.frame_end)==(start,end)
    assert (scene.render.resolution_x,scene.render.resolution_y,scene.render.fps)==(1080,1920,24)
    states=[]
    for frame in sorted({start,(start+end)//2,end}):
        scene.frame_set(frame);bpy.context.view_layer.update()
        cam=scene.camera
        assert all(math.isfinite(v) for row in cam.matrix_world for v in row)
        assert cam.data.lens>0
        states.append({'frame':frame,'camera_location':list(cam.matrix_world.translation),
                       'camera_lens':cam.data.lens,
                       'visible_meshes':sum(o.type=='MESH' and not o.hide_render for o in scene.objects)})
    missing=[]
    for im in bpy.data.images:
        if im.source=='FILE' and not im.packed_file and im.filepath:
            fp=Path(bpy.path.abspath(im.filepath,library=im.library))
            if not fp.is_file():missing.append(str(fp))
    assert not missing, ('missing image paths',missing)
    assert states[1]['visible_meshes']>0
    return {'shot':shot,'frame_range':[start,end],'objects':len(scene.objects),
            'legacy_actor_markers':leaked,'missing_image_paths':missing,'sampled_states':states}

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--output',required=True)
    p.add_argument('--shots',required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    selected=set(a.shots.split(','))
    assert selected and selected<={row[0] for row in SHOTS}
    out=Path(a.output).resolve();out.mkdir(parents=True,exist_ok=True)
    receipts=[]
    for row in SHOTS:
        shot,start,end=row[:3]
        if shot not in selected:continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene=bpy.context.scene;scene.name='ASTRA_ENVIRONMENT_ONLY_'+shot
        scene.render.engine='CYCLES'
        apply_cycles_profile(scene,32,True,4)
        scene.render.resolution_x=1080;scene.render.resolution_y=1920
        scene.render.resolution_percentage=100;scene.render.fps=24;scene.render.fps_base=1
        scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
        scene.render.film_transparent=False
        scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast'
        scene.frame_start=start;scene.frame_end=end
        scene.frame_set(start)
        env=build_environment(shot,(start+end)//2)
        install_camera(scene,shot)
        if shot=='S05':
            scene.render.use_motion_blur=True;scene.render.motion_blur_shutter=.45
        before=validate(scene,shot,start,end)
        scene.frame_set(start)
        scene['baseline_commit']='36c87bd727e44c91f6d178616a97a6524497be0b'
        scene['quality_gate']='BUILD_ONLY_NOT_VISUAL_PASS'
        target=out/(scene.name+'.blend')
        bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
        digest=hashlib.sha256(target.read_bytes()).hexdigest()
        bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False,use_scripts=False)
        after=validate(bpy.context.scene,shot,start,end)
        assert before==after,('save/reopen changed scene',before,after)
        receipts.append({**after,'environment_state':str(env.get('state')),
                         'blend_sha256':digest,'blend_bytes':target.stat().st_size,
                         'status':'BUILD_AND_REOPEN_PASS_NO_VISUAL_RENDER'})
        target.unlink()
        (out/'environment_only_receipt.json').write_text(json.dumps(receipts,indent=2)+'\n')
        print('ASTRA_ENV_BUILD_PASS '+shot,flush=True)
    assert len(receipts)==len(selected)
if __name__=='__main__': main()
