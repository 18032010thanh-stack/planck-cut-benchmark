"""Pure clipping/projection check. Does not execute Blender or write imagery."""
from pathlib import Path
import hashlib
import json
import numpy as np
from scipy.spatial.transform import Rotation
from car_references.qa.debris_door_r14 import fit_early_door_once as prior
from car_references.qa.debris_door_fast_spin_r15 import fit_long_axis_once as fast
from car_references.video01 import door_fragments_r18 as poses
from car_references.video01.door_rail_fracture_r20 import CUT_CAR_LOCAL_Z_M


def clipped(triangle):
    result=[]
    for a,b in zip(triangle,np.roll(triangle,-1,axis=0)):
        ina=a[2]>=CUT_CAR_LOCAL_Z_M;inb=b[2]>=CUT_CAR_LOCAL_Z_M
        if ina:
            result.append(a)
        if ina!=inb:
            t=(CUT_CAR_LOCAL_Z_M-a[2])/(b[2]-a[2]);result.append(a+t*(b-a))
    return np.asarray(result)


def main():
    root=Path(__file__).resolve().parents[4]
    asset=root/'coordination/road-bmw-m3-e46.glb'
    selected,records,mirror,centre=prior.geometry(asset)
    full=np.concatenate([g['vertices'][np.unique(g['faces'])] for g in selected])
    polygons=[clipped(t) for g in selected for t in g['vertices'][g['faces']]]
    polygons=[p for p in polygons if len(p)>=3]
    rail=np.unique(np.round(np.concatenate(polygons),10),axis=0)
    assert np.min(rail[:,2])>=CUT_CAR_LOCAL_Z_M-1.e-9
    for p in mirror:
        assert np.linalg.norm(rail-p,axis=1).min()<1.e-8
    skin=next(g for g in selected if g['role']=='red_door_source' and len(g['faces'])==231)
    skin=skin['vertices'][np.unique(skin['faces'])]
    d=poses.data();pivot=np.array(d['pivot_car_local']);origin=np.array(prior.asset.ORIGIN)
    _,constants=prior.asset.constants();rows={}
    for frame in range(564,623):
        row={}
        for key,vertices in [('door_overhead',rail),('door_panel',skin)]:
            pose=poses.pose_override(key,frame)
            loc,angles=(pose['location_local_m'],pose['rotation_xyz_degrees']) if pose else prior.asset.pose_at(constants['POSES']['door_panel'],frame)
            loc=np.array(loc,dtype=float);r=Rotation.from_euler('xyz',angles,degrees=True)
            rotated=r.apply(vertices-pivot)
            if key=='door_panel':
                loc[2]=max(loc[2],-float(rotated[:,2].min())+.008)
            elif frame>=578:
                # Runtime's retained hidden support is determined before the
                # diagnostic cut, so reproduce that exact original envelope.
                original=r.apply(full-pivot)
                loc[2]=max(loc[2],-origin[2]-float(original[:,2].min())+.008)
            world=rotated+loc+origin;pp,depth=fast.project(world,frame)
            assert np.isfinite(world).all() and np.isfinite(pp).all()
            if key=='door_overhead' and frame>=575:
                assert pp[:,0].max()<0,(frame,'early piece reenters')
            if key=='door_panel':
                assert world[:,2].min()>=origin[2]+.008-1.e-10
            row[key]={'bbox_px1080':np.r_[pp.min(0),pp.max(0)].tolist(),
                      'min_world_z_m':float(world[:,2].min()),
                      'minimum_camera_forward_depth_m':float(depth.min())}
        rows[str(frame)]=row
    out={'schema':'S24_R20_PURE_FRACTURE_PROJECTION','status':'PASS_NUMERIC_NATIVE_PENDING',
         'asset_sha256':hashlib.sha256(asset.read_bytes()).hexdigest(),
         'data_sha256':hashlib.sha256(poses.DATA_PATH.read_bytes()).hexdigest(),
         'original_vertex_instances':len(full),'clipped_unique_positions':len(rail),
         'mirror_all130_original_positions_preserved':True,
         'cut_height_car_local_m':CUT_CAR_LOCAL_Z_M,
         'unmodified_full_early_mesh_hidden_support_used':True,
         'frame_scope':[564,622],'early_offscreen_from575':True,
         'late_floor_penetration':False,'frames':rows,
         'native_actor_occlusion_pass':False,'native_visual_pass':False,
         'whole_video_QA_rounds':0,'local_Blender':False,'local_image_rendering':False}
    path=Path(__file__).with_name('PURE_PROJECTION.json')
    path.write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps({'output':str(path),'vertices':len(rail),
                      'frame573':rows['573'],'frame576':rows['576']}))


if __name__=='__main__':
    main()
