"""Pack actor-free f553 scene files and render bounded environment proof on GitHub only."""
import argparse, hashlib, json, math, os, sys, time
from pathlib import Path
import bpy
# Blender --python does not put the script directory on sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from astra_environment_verify import validate, SHOTS, build_environment, install_camera, apply_cycles_profile

BASE='36c87bd727e44c91f6d178616a97a6524497be0b'
PROBES={'S01':[7],'S02':[24],'S03':[36,45],'S04':[60],
        'S05':[69,80],'S06':[100],'S07':[135],'S08':[175],
        'S09':[194],'S10':[220],'S11':[255],'S12':[299,318,332],
        'S13':[343,366],'S14':[395],'S15':[423],'S16':[440,445],
        'S17':[461],'S18':[489],'S19':[516],'S20':[540],
        'S21':[555],'S22':[574],'S23':[588]}

def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def check_pack():
    assert not list(bpy.data.libraries), 'External linked libraries remain'
    external=[]
    packed=0
    for im in bpy.data.images:
        if im.source in ('FILE','TILED','SEQUENCE','MOVIE') and im.filepath:
            if im.packed_file or len(im.packed_files):
                packed+=1
            else:external.append(('image',im.name,im.filepath))
    for font in bpy.data.fonts:
        if font.filepath and font.filepath!='<builtin>' and not font.packed_file:
            external.append(('font',font.name,font.filepath))
    assert not external,('Unpacked external files',external)
    assert not list(bpy.data.sounds),'Unexpected audio datablocks'
    return {'packed_images':packed,'unpacked_external_resources':external,'linked_libraries':0}

def main():
    assert os.environ.get('GITHUB_ACTIONS')=='true','GitHub Actions only'
    p=argparse.ArgumentParser()
    p.add_argument('--output',required=True);p.add_argument('--shots',required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    selected=set(a.shots.split(','))
    assert selected and selected<={r[0] for r in SHOTS}
    out=Path(a.output).resolve();proof=out/'proof';scenes=out/'scenes'
    proof.mkdir(parents=True,exist_ok=True);scenes.mkdir(parents=True,exist_ok=True)
    records=[]
    for shot,start,end,*_ in SHOTS:
        if shot not in selected:continue
        t=time.monotonic()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene=bpy.context.scene;scene.name='ASTRA_ENVIRONMENT_ONLY_'+shot
        scene.render.engine='CYCLES';apply_cycles_profile(scene,32,True,4)
        scene.render.resolution_x=1080;scene.render.resolution_y=1920
        scene.render.resolution_percentage=100;scene.render.fps=24;scene.render.fps_base=1
        scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
        scene.render.film_transparent=False
        scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast'
        scene.frame_start=start;scene.frame_end=end;scene.frame_set(start)
        env=build_environment(shot,(start+end)//2)
        install_camera(scene,shot)
        if shot=='S05':
            scene.render.use_motion_blur=True;scene.render.motion_blur_shutter=.45
        before=validate(scene,shot,start,end)
        scene.frame_set(start)
        scene['baseline_commit']=BASE
        scene['quality_gate']='ENVIRONMENT_ONLY_VISUAL_PROBE_NOT_FINAL_QA'
        scene['actor_system']='NONE_NEW_ACTOR_REQUIRED'
        scene['asset_rights']='Preserve bundled asset attribution; Honda NSX NoAI, deterministic Blender rendering only. No reference audio or pictures.'
        # Purge only orphan datablocks before the portability test. Blender
        # can discard unused imported materials/images on save.
        images_initial={im.name:im.users for im in bpy.data.images}
        orphan_count=bpy.data.orphans_purge(do_recursive=True)
        images_after_purge={im.name for im in bpy.data.images}
        orphan_removed=sorted(set(images_initial)-images_after_purge)
        assert before==validate(scene,shot,start,end), ('Orphan purge changed scene',shot)
        scene.frame_set(start)
        bpy.ops.file.pack_all()
        pack_before=check_pack()
        packed_names_before={im.name for im in bpy.data.images if im.packed_file or len(im.packed_files)}
        target=scenes/(scene.name+'.blend')
        bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
        digest=sha(target)
        bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False,use_scripts=False)
        scene=bpy.context.scene
        after=validate(scene,shot,start,end);pack_after=check_pack()
        assert before==after,('Save/reopen changed scene',shot)
        # Validate the resources of the reopened saved file directly.
        # An unused datablock disappearing is not an external dependency.
        packed_names_after={im.name for im in bpy.data.images if im.packed_file or len(im.packed_files)}
        assert packed_names_after.issubset(packed_names_before), ('Unexpected new packed image',shot)
        pack_audit={'orphan_datablocks_purged':orphan_count,
                    'orphan_images_removed':orphan_removed,
                    'packed_images_before_save':pack_before['packed_images'],
                    'packed_images_after_reopen':pack_after['packed_images'],
                    'packed_images_removed_by_save':sorted(packed_names_before-packed_names_after)}
        print('ASTRA_PACK_INVENTORY '+shot+' '+json.dumps(pack_audit),flush=True)
        rec={**after,**pack_after,'pack_inventory_audit':pack_audit,'source_commit':BASE,'run_id':os.environ['GITHUB_RUN_ID'],
             'environment_state':str(env.get('state')),'blend_name':target.name,
             'blend_sha256':digest,'blend_bytes':target.stat().st_size,
             'production_resolution':[1080,1920],'production_samples':32,
             'status':'PACKED_AND_REOPENED_NO_OLD_ACTOR','rendered_probes':[]}
        records.append(rec)
        (proof/'scene_receipt.json').write_text(json.dumps(records,indent=2)+'\n')
        print('ASTRA_PACK_PASS '+shot,flush=True)
        # Only unsaved diagnostic settings are changed; .blend remains native 1080x1920/32.
        scene.render.resolution_percentage=50
        scene.cycles.samples=16
        scene.render.image_settings.color_mode='RGB'
        for f in PROBES[shot]:
            assert start<=f<=end
            scene.frame_set(f);bpy.context.view_layer.update()
            path=proof/('%s_F%04d.png'%(shot,f))
            scene.render.filepath=str(path)
            rt=time.monotonic()
            bpy.ops.render.render(write_still=True)
            assert path.is_file() and path.stat().st_size>0
            rec['rendered_probes'].append({'frame':f,'file':path.name,'sha256':sha(path),'bytes':path.stat().st_size,'seconds':round(time.monotonic()-rt,3),'width':540,'height':960,'samples':16})
            (proof/'scene_receipt.json').write_text(json.dumps(records,indent=2)+'\n')
            print('ASTRA_ENV_PROBE_PASS '+shot+' F'+str(f),flush=True)
        assert sha(target)==digest,'Packed file was unexpectedly modified'
        rec['status']='PACKED_REOPENED_AND_PROBES_RENDERED'
        rec['elapsed_seconds']=round(time.monotonic()-t,3)
        (proof/'scene_receipt.json').write_text(json.dumps(records,indent=2)+'\n')
    assert len(records)==len(selected)
if __name__=='__main__':main()
