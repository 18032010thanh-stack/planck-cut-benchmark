"""No-render audit of current Uphill native frame equivalence.

Run with Blender --background --factory-startup --python THIS -- REPO ASSETS OUT.
Writes only OUT. The shared source checkout is imported without modification.
"""
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time

import bpy


def digest_sources(repo):
    names = ['scene.py','native.py','city.py','cabin.py','vehicles.py',
             'asset_manifest.json','requirements.txt','prepare_assets.py','decode_meshopt.mjs',
             'render.py','finish.py','plan.py','audit_equivalence.py',
             'interaction_timeline.py','REFERENCE_CONTRACT.json']
    if (repo/'uphill/native_equivalence.py').is_file():
        names.append('native_equivalence.py')
    return {'uphill/'+name:hashlib.sha256((repo/'uphill'/name).read_bytes()).hexdigest() for name in names}


def main():
    repo, assets, output = map(Path,sys.argv[sys.argv.index('--')+1:])
    output.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(repo))
    from uphill.scene import build, evaluate, shot_for, SHOTS
    from uphill.native_equivalence import encode_state
    source_hashes = digest_sources(repo)
    ctx = build(assets,samples=32)
    # Current constructors have no time-dependent simulation, shape animation,
    # material animation or drivers. Reject such additions rather than guessing.
    checked_ids = [*bpy.data.objects,*bpy.data.meshes,*bpy.data.curves,*bpy.data.materials,
                   *bpy.data.worlds,*bpy.data.cameras,*bpy.data.lights,ctx['scene']]
    checked_ids += [m.node_tree for m in bpy.data.materials if m.node_tree]
    for datablock in checked_ids:
        animation=getattr(datablock,'animation_data',None)
        if animation and (animation.action or animation.drivers or animation.nla_tracks):
            raise ValueError('Unexpected pre-existing animation: '+datablock.name)
    started=time.monotonic()
    payloads, representative_by_hash, groups, hashes, mapping = {}, {}, {}, {}, {}
    for frame in range(1,455):
        evaluate(ctx,frame)
        payload=encode_state(ctx)
        digest=hashlib.sha256(payload).hexdigest()
        if digest in payloads and payloads[digest]!=payload:
            raise ValueError('State hash collision')
        payloads[digest]=payload
        representative=representative_by_hash.setdefault(digest,frame)
        groups.setdefault(representative,[]).append(frame)
        hashes[representative]=digest
        mapping[frame]=representative
    if source_hashes != digest_sources(repo):
        raise ValueError('Source changed during audit; regenerate against one fixed revision')
    multi={str(rep):frames for rep,frames in groups.items() if len(frames)>1}
    manifest={
        'schema':'uphill.native-equivalence-audit/v1',
        'status':'native_state_evaluated_no_visual_approval',
        'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=repo,text=True).strip(),
        'source_hashes':source_hashes,
        'blender_audit_version':bpy.app.version_string,
        'method':'Exact evaluated native owner matrices and effective camera data; visible smoke included; disabled effects ignored',
        'scope':'Current actor-free native scene only; finishing is still per output frame',
        'settings':{'fps':24,'frames':454,'resolution':[1080,1920],'samples':32,
                    'cycles_seed':414,'animated_seed':False,'motion_blur':False},
        'counts':{'output_frames':454,'native_renders':len(groups),'avoided_renders':454-len(groups),
                  'native_render_reduction_percent':(454-len(groups))*100/454,
                  'native_render_work_ratio':len(groups)/454,
                  'multi_frame_groups':len(multi),'singleton_groups':sum(len(v)==1 for v in groups.values())},
        'representative_to_aliases':{str(rep):frames[1:] for rep,frames in groups.items()},
        'frame_to_representative':{str(f):rep for f,rep in mapping.items()},
        'state_sha256_by_representative':{str(rep):digest for rep,digest in hashes.items()},
        'shot_summary':[{'shot_index':i,'shot':name,'first':a,'last':b,
                         'output_frames':b-a+1,'native_representatives':sorted({mapping[f] for f in range(a,b+1)})}
                        for i,(a,b,name) in enumerate(SHOTS,1)],
        'runtime_guards':['Source identity must match the regenerated production manifest',
                          'At each alias evaluate its actual frame and compare the runtime native state with its cached representative',
                          'Motion blur and animated sample seed must remain disabled',
                          'No source frame is reused across a visible native-state difference',
                          'Each equivalence group belongs wholly to one worker; every output frame receives its own finish and receipt'],
        'evaluation_seconds':round(time.monotonic()-started,3),
    }
    (output/'native_equivalence_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (output/'native_representatives.json').write_text(json.dumps(list(groups),indent=2)+'\n')
    # Deterministic partition: twenty workers balanced by native representatives.
    # Groups remain indivisible, and frames are sorted so their representative
    # is evaluated and rendered before any alias in that worker.
    jobs=[{'id':'environment-%02d'%(j+1),'native_representatives':[],'frames':[]} for j in range(20)]
    for index,(rep,frames) in enumerate(groups.items()):
        job=jobs[index%20]
        job['native_representatives'].append(rep)
        job['frames'].extend(frames)
    for job in jobs:job['frames'].sort()
    (output/'production_job_partition_example.json').write_text(json.dumps(jobs,indent=2)+'\n')
    print(json.dumps({'counts':manifest['counts'],'multi_frame_groups':multi,
                      'evaluation_seconds':manifest['evaluation_seconds'],'manifest':str(output/'native_equivalence_manifest.json')}),flush=True)


if __name__=='__main__':
    main()
