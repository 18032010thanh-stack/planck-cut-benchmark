"""Replace only car groups in root's immutable integrated diagnostic scenes."""
import bpy,sys,time,json,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));import hero_cars_r05_normals as C
BASE=HERE.parents[2]/'qa/foundation/garage/attempt1';OUT=HERE/'integrated_r05_normals';OUT.mkdir(exist_ok=True)
source_bytes=(HERE/'hero_cars_r05_normals.py').read_bytes();(OUT/'RENDER_SOURCE_HERO_CARS.py').write_bytes(source_bytes)
records=[]
for f in (489,):
    file=BASE/f'V2_GARAGE_{f}.blend';bpy.ops.wm.open_mainfile(filepath=str(file));S=bpy.context.scene;before_camera=[list(row)for row in S.camera.matrix_world];transforms={}
    for name in ('V3_GTR','V3_NSX'):
        root=bpy.data.objects[name];transforms[name]=root.matrix_world.copy()
        for o in list(root.children_recursive):bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.objects.remove(root,do_unlink=True)
    g,_=C.build_gtr(corrected=True);n,_=C.build_nsx(corrected=True);g.matrix_world=transforms['V3_GTR'];n.matrix_world=transforms['V3_NSX'];bpy.context.view_layer.update()
    S.render.resolution_x=540;S.render.resolution_y=960;S.render.resolution_percentage=100;S.cycles.samples=24;S.cycles.use_denoising=True;S.render.threads_mode='FIXED';S.render.threads=4;S.render.filepath=str(OUT/f'frame_{f:04d}.png')
    t=time.time();bpy.ops.render.render(write_still=True);records.append({'frame':f,'seconds':time.time()-t,'base_scene_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'camera_unchanged':before_camera==[list(row)for row in S.camera.matrix_world],'paint_normal_repair':json.loads(g.get('paint_normal_repair','[]')),'car_root_transforms':{k:[list(row)for row in m]for k,m in transforms.items()},'scope':'Only car groups replaced. Existing room/camera/light/world retained.'})
    text=bpy.data.texts.new('CAR_R04_SOURCE.py');text.write(source_bytes.decode())
(OUT/'RECEIPT.json').write_text(json.dumps({'module_sha256':hashlib.sha256(source_bytes).hexdigest(),'records':records},indent=2))
