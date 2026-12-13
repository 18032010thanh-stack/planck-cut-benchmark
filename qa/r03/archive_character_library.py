"""Archive the current native character library from real production scenes.

Run with Blender4.3.2 and --python, followed by -- --output DIR
--dependency-template IMMUTABLE_PLAN. The template supplies the exact reviewed
dependency closure, source identity and render quality. Current bytes must
match that immutable plan; a stale fixed dependency count is never accepted.
This helper never invokes a renderer and never changes production source.
"""
import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace

import bpy

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'V2/foundation'))
sys.path.insert(0,str(ROOT/'infra'))
import build_v3
import film_actors
from reuse_policy import quality
from foundation_v3 import dependency_paths,audit_local_imports


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',required=True)
    parser.add_argument('--dependency-template',required=True)
    parser.add_argument('--shots',default='')
    parser.add_argument('--skip-auxiliary',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    out=Path(args.output).resolve();out.mkdir(parents=True,exist_ok=True)
    template_path=Path(args.dependency_template).resolve()
    template=json.loads(template_path.read_text())
    dependency_names=sorted(template['variant_dependency_hashes']['V2'])
    required_names,dependency_manifest,_=dependency_paths(ROOT)
    assert dependency_names==sorted(required_names),'Immutable plan differs from the complete current dependency closure'
    import_records=audit_local_imports(ROOT,dependency_manifest)
    dependencies={name:sha(ROOT/name) for name in dependency_names}
    assert dependencies==template['variant_dependency_hashes']['V2'],'Archive source differs from the immutable final plan'
    render_quality=quality(template['request'],'V2')
    identity=hashlib.sha256(json.dumps({'files':dependencies,'quality':render_quality},sort_keys=True).encode()).hexdigest()
    assert identity==template['variant_source_ids']['V2'],'Native archive identity differs from immutable plan identity'
    sources={name:hashlib.sha256(raw).hexdigest() for name,raw in build_v3.SOURCE_SNAPSHOT.items()}
    required={'V2/foundation/art_v3/highfive_final_step.py',
              'V2/foundation/art_v3/pose_support.py',
              'V2/foundation/art_v3/pose_support.json',
              'V2/foundation/art_v3/character_bible.json'}
    required|={name for name in dependency_names if name.startswith('V2/foundation/art_v3/')}
    assert required<=set(sources),'An authored character dependency is missing from the embedded source snapshot'
    assert all(sources[name]==dependencies[name] for name in sources),'Embedded source snapshot differs from the locked dependency bytes'
    settings=SimpleNamespace(samples=render_quality['samples'],width=1080,height=1920)
    manifest_path=out/'CHARACTER_LIBRARY_MANIFEST.json'
    manifest={'schema':1,'status':'NATIVE_LIBRARY_ARCHIVE_IN_PROGRESS_NOT_A_RENDER',
              'source_variant_id':identity,'dependency_template_plan':str(template_path),
              'dependency_template_plan_sha256':sha(template_path),
              'identity_note':'Exact immutable plan closure/quality/source hashes verified; recomputed current identity equals the plan identity.',
              'dependency_hashes':dependencies,'quality':render_quality,
              'dependency_count':len(dependencies),'local_imports_verified':len(import_records),
              'required_embedded_character_sources':sorted(required),
              'embedded_source_hashes':sources,'archive_method':'Actual build_shot contexts, then character collections/actions/camera only',
              'rendered':False,'items':[],
              'reuse_limit':'Baked poses retain their original shot camera and physical contact guides. Loading a library does not retarget supports to another car or beam. Rebuild the actual shot or author a new contact drawing for changed geometry.'}
    if manifest_path.exists():
        old=json.loads(manifest_path.read_text())
        assert old['source_variant_id']==identity,'Refuse to mix library source identities'
        manifest['items']=old['items']
    def freeze_check():
        assert {name:sha(ROOT/name) for name in dependency_names}==dependencies,'Frozen scene source changed during archive'
    def persist():
        manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    def save_context(shot,scene,metadata):
        arts=[d for group in film_actors._SYSTEMS.get(scene.as_pointer(),{}).values() for d in group]
        entry={'shot':shot,'frame_range':[scene.frame_start,scene.frame_end],
               'actor_collections':len(arts),'native_curve_objects':sum(len(d.layers) for d in arts),
               'source_variant_id':identity,'rendered':False}
        if not arts:
            entry['status']='NO_MAIN_BEAUTY_ACTORS_IN_THIS_INTERVAL'
            entry['note']='Any hero dissolve at141–154 is preserved in the separate actual auxiliary context.'
            return entry
        collections={d.collection for d in arts}
        objects={ob for col in collections for ob in col.objects}
        actions=set()
        for ob in objects|{scene.camera}:
            if ob.animation_data and ob.animation_data.action:actions.add(ob.animation_data.action)
            keys=getattr(ob.data,'shape_keys',None) if ob.data else None
            if keys and keys.animation_data and keys.animation_data.action:actions.add(keys.animation_data.action)
        texts=set()
        for name,raw in build_v3.SOURCE_SNAPSHOT.items():
            text=bpy.data.texts.get('SOURCE_'+name)
            if text is None:
                text=bpy.data.texts.new('SOURCE_'+name);text.write(raw.decode('utf-8'))
            assert hashlib.sha256(text.as_string().encode()).hexdigest()==sources[name],name
            texts.add(text)
        external=set()
        for row in metadata.get('actor_frame_records',[]):
            for actor in row.get('actors',[]):
                if actor.get('physical_support_object'):external.add(actor['physical_support_object'])
                surface=actor.get('surface_contact') or {}
                if isinstance(surface,dict):
                    for key in ['object','object_name','surface_object']:
                        if surface.get(key):external.add(surface[key])
                binding=actor.get('exterior_contact_binding') or {}
                for contact in binding.get('contacts',[]):external.add(contact['object'])
        context={'shot':shot,'source_variant_id':identity,
                 'actual_scene_name':scene.name,'frame_range':entry['frame_range'],
                 'camera_object':scene.camera.name,
                 'external_binding_target_names':sorted(external),
                 'rebuild_entry':'build_v3.build_shot(shot,args), with locked assets and the exact dependency/source manifest embedded in this archive',
                 'reuse_limit':manifest['reuse_limit'],'actor_frame_records':metadata.get('actor_frame_records',[]),
                 'embedded_source_hashes':sources,'native_action_count':len(actions)}
        context_text=bpy.data.texts.new('R03_CHARACTER_LIBRARY_CONTEXT.json')
        context_text.write(json.dumps(context,ensure_ascii=False,indent=2)+'\n');texts.add(context_text)
        for d in arts:
            d.root['library_source_variant_id']=identity
            d.root['library_original_shot']=shot
            d.root['library_support_retargeting']='Not automatic; original baked contact context retained'
        file=out/(shot+'_CHARACTERS.blend')
        bpy.data.libraries.write(str(file),collections|actions|texts|{scene.camera},fake_user=True,compress=True)
        with bpy.data.libraries.load(str(file),link=False) as (available,unused):
            assert len(available.collections)==len(collections)
            assert {'SOURCE_'+name for name in required}<=set(available.texts),'Saved library omitted required authored character source'
            loaded_counts={'collections':len(available.collections),'objects':len(available.objects),
                           'actions':len(available.actions),'texts':len(available.texts),'cameras':len(available.cameras)}
        entry.update({'status':'NATIVE_DATABLOCKS_SAVED_AND_HEADER_READBACK_PASS',
                      'path':file.name,'bytes':file.stat().st_size,'sha256':sha(file),
                      'native_actions':len(actions),'external_binding_target_names':sorted(external),
                      'readback_counts':loaded_counts})
        return entry
    selected=args.shots.split(',') if args.shots else [s[0] for s in build_v3.SHOTS]
    for shot in selected:
        old=next((r for r in manifest['items'] if r['shot']==shot),None)
        if old and (not old.get('path') or sha(out/old['path'])==old['sha256']):continue
        freeze_check();scene,metadata=build_v3.build_shot(shot,settings)
        entry=save_context(shot,scene,metadata)
        manifest['items']=[r for r in manifest['items'] if r['shot']!=shot]+[entry]
        persist();print('CHARACTER_LIBRARY_SHOT '+json.dumps({k:entry[k] for k in ['shot','status','native_curve_objects','bytes'] if k in entry}),flush=True)
    if not args.skip_auxiliary and not any(r['shot']=='AUX_HERO_0141_0161' for r in manifest['items']):
        # This is the exact transparent hero-plate construction in build_v3,
        # which intentionally has no environment. S12 was built above with
        # its actual Object_4; no generic blank replaces a physical contact.
        freeze_check();film_actors._SYSTEMS.clear();bpy.ops.wm.read_factory_settings(use_empty=True)
        scene=bpy.context.scene;scene.name='R03_ACTUAL_HERO_AUXILIARY_CONTEXT'
        build_v3.configure(scene,settings);camera=build_v3.install_camera(scene,'S08',range(141,186))
        scene.frame_start=141;scene.frame_end=161
        film_actors.install_actor_for_frame(scene,155,camera,force_stage='S08_PERFECT')
        scene.frame_set(155)
        for ob in scene.objects:
            if ob.get('authored_curve') and not ob.hide_render:
                for frame in [141,154]:
                    ob.hide_render=False;ob.hide_viewport=False
                    ob.keyframe_insert('hide_render',frame=frame);ob.keyframe_insert('hide_viewport',frame=frame)
        records=[]
        for frame in range(141,162):
            records.append({'frame':frame,'actors':film_actors.install_actor_for_frame(scene,frame,camera,force_stage='S08_PERFECT')})
        scene.render.film_transparent=True;build_v3.embed_sources(scene,'AUX_HERO_141_161')
        entry=save_context('AUX_HERO_0141_0161',scene,{'actor_frame_records':records})
        manifest['items'].append(entry);persist();print('CHARACTER_LIBRARY_AUXILIARY '+json.dumps(entry),flush=True)
    freeze_check()
    manifest['status']='COMPLETE_NATIVE_CHARACTER_ARCHIVE_NO_RENDER_NO_FINAL_FILM_APPROVAL'
    manifest['actor_archives']=sum(bool(r.get('path')) for r in manifest['items'])
    manifest['complete_main_shot_coverage']=sorted(r['shot'] for r in manifest['items'] if r['shot'].startswith('S'))==sorted(s[0] for s in build_v3.SHOTS)
    persist()
    archive=out/'DREAM_HOUSE_V2_R03_CHARACTER_LIBRARIES.zip'
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        z.write(manifest_path,manifest_path.name)
        for row in manifest['items']:
            if row.get('path'):z.write(out/row['path'],row['path'])
    receipt={'archive':str(archive),'bytes':archive.stat().st_size,'sha256':sha(archive),
             'manifest_sha256':sha(manifest_path),'source_variant_id':identity,
             'main_shots':23,'actor_archives':manifest['actor_archives'],'rendered':False,
             'complete_main_shot_coverage':manifest['complete_main_shot_coverage']}
    (out/'ARCHIVE_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print('CHARACTER_LIBRARY_COMPLETE '+json.dumps(receipt),flush=True)


if __name__=='__main__':main()
