"""Non-render check of the revised camera/actor integration on recovered geometry."""
import sys,json,argparse
from pathlib import Path
import bpy
base=Path(__file__).resolve().parents[1]
for p in [base/'V2/foundation',base/'V2/foundation/art_v3',base/'V2/candidatecar_v3',base/'shared/tools']:sys.path.insert(0,str(p))
from cameras_v3 import install_camera
import film_actors
parser=argparse.ArgumentParser();parser.add_argument('--shot',default='S14',choices=['S14','S17'])
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
shot=args.shot
scene=bpy.context.scene
for ob in list(scene.objects):
    if ob.name.startswith('V2 ART3') or ob.get('authored_curve'):
        bpy.data.objects.remove(ob,do_unlink=True)
camera=install_camera(scene,shot)
start,end,checks=(367,414,[367,395,413]) if shot=='S14' else (446,476,[446,461,475])
records=film_actors.bake_film_actors(scene,range(start,end),camera)
chosen=[row for row in records if row['frame'] in checks]
for row in chosen:
    for actor in row['actors']:
        point=actor.get('contact_world_anchor')
        if point is None or abs(point[2]-.005)>.025:
            raise RuntimeError('Dialogue sole not on ground: '+str(actor))
out=base/f'qa/takeover/integrated_{shot.lower()}_contact_check.json';out.parent.mkdir(exist_ok=True,parents=True)
out.write_text(json.dumps({'status':'NUMERICAL_CONTACT_PASS_VISUAL_PENDING','rendered':False,'geometry_basis':bpy.data.filepath,'rows':chosen,'camera_evidence':scene.get('camera_motion_evidence')},indent=2)+'\n')
print('INTEGRATED_CONTACT_DATA_PASS',out)
