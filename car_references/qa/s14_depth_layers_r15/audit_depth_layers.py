"""Static projection/depth audit. No Blender, source pixels or image synthesis."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import itertools
import json
import math
from pathlib import Path


def _dot(a,b):return sum(x*y for x,y in zip(a,b))
def _cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def _apply(matrix,point):return tuple(_dot(row,(*point,1.)) for row in matrix[:3])


def project(point,parameters,frame):
    x,d,z,heading,pitch,roll,lens=parameters
    origin=(x,-d-.18*(frame-264.)/12.,z)
    fw=(math.sin(heading)*math.cos(pitch),math.cos(heading)*math.cos(pitch),math.sin(pitch))
    right=(math.cos(heading),-math.sin(heading),0.);up=_cross(right,fw)
    c,s=math.cos(roll),math.sin(roll)
    rr=tuple(c*a+s*b for a,b in zip(right,up));uu=tuple(-s*a+c*b for a,b in zip(right,up))
    delta=tuple(a-b for a,b in zip(point,origin));depth=_dot(delta,fw);assert depth>.025
    k=1920*lens/36.
    return (540+k*_dot(delta,rr)/depth,960-k*_dot(delta,uu)/depth)


def tower_segment_occluders(point,profile,frame=273):
    """Exact ray/registered closed-box test for the three existing tower shells."""
    x,d,z,*_=profile['camera_parameters'];origin=(x,-d-.18*(frame-264.)/12.,z)
    def inverse_xy(matrix,p):
        x,y,z=p;x-=matrix[0][3];y-=matrix[1][3]
        determinant=matrix[0][0]*matrix[1][1]-matrix[0][1]*matrix[1][0]
        return ((matrix[1][1]*x-matrix[0][1]*y)/determinant,
                (-matrix[1][0]*x+matrix[0][0]*y)/determinant,
                (z-matrix[2][3])/matrix[2][2])
    found=[]
    for index,(x,y,w,d,h) in enumerate(((14.5,130.,19.,12.,29.),
                                       (10.3,116.,16.5,12.,18.5),(20.,143.,12.,14.,23.))):
        name='tower_'+str(index);matrix=profile['groups'][name]['matrix_world_delta']
        o=inverse_xy(matrix,origin);q=inverse_xy(matrix,point)
        direction=tuple(a-b for a,b in zip(q,o));lo=(x-w/2,y-d/2,0.);hi=(x+w/2,y+d/2,h)
        near,far=0.,1.
        for axis in range(3):
            if abs(direction[axis])<1e-12:
                if not lo[axis]<=o[axis]<=hi[axis]:near,far=1.,0.;break
            else:
                a,b=sorted(((lo[axis]-o[axis])/direction[axis],(hi[axis]-o[axis])/direction[axis]))
                near=max(near,a);far=min(far,b)
        if near<=far and far>0 and near<1.-1e-6:
            found.append({'tower':name,'near_intersection_fraction':near})
    return found


def audit():
    root=Path(__file__).resolve().parents[2]
    helper=root/'video01/neon_depth_layers_r15.py'
    spec=importlib.util.spec_from_file_location('neon_depth_layers_r15',helper)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    data_path=root/'video01/data/neon_registered_context_r14.json';raw=data_path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==module.REGISTERED_DATA_SHA256
    profile=json.loads(raw);rows=[];max_anchor_error=0.;max_holdout_delta=0.
    for recipe in module.INSTANCES:
        group=recipe['source_group'];scale=recipe['uniform_scale'];matrix=recipe['matrix_world']
        assert group in ('shop_4','shop_5') and 0.5<=scale<=.7
        assert all(abs(matrix[i][j]-(scale if i==j else 0.))<1e-15 for i in range(3) for j in range(3))
        obs=next(row for row in profile['observations_F273'] if row['group']==group)
        point=_apply(matrix,obs['baseline_world_point_m']);pixel=project(point,profile['camera_parameters'],273)
        error=math.dist(pixel,obs['pixel1080']);max_anchor_error=max(max_anchor_error,error)
        old_matrix=profile['groups'][group]['matrix_world_delta']
        old_point=_apply(old_matrix,obs['baseline_world_point_m'])
        old_occluders=tower_segment_occluders(old_point,profile)
        new_occluders=tower_segment_occluders(point,profile)
        assert old_occluders and not new_occluders
        deltas=[]
        for frame in (264,270,273,276):
            old_pixel=project(old_point,profile['camera_parameters'],frame)
            new_pixel=project(point,profile['camera_parameters'],frame)
            delta=math.dist(old_pixel,new_pixel);max_holdout_delta=max(max_holdout_delta,delta)
            deltas.append({'frame':frame,'pixel_delta_to_original_anchor_prediction':delta})
        source=next(row['baseline'] for row in profile['shops'] if 'shop_'+str(row['index'])==group)
        front,depth,x,width,height=source
        corners=[_apply(matrix,p) for p in itertools.product((x-width,x),(front,front+depth),(0.,height))]
        lo=[min(p[i] for p in corners)for i in range(3)];hi=[max(p[i]for p in corners)for i in range(3)]
        assert lo[2]==0. and abs(hi[2]-recipe['instance_shell_height_m'])<1e-12
        assert 140<lo[1]<hi[1]<195 and lo[1]>100
        rows.append({'source_group':group,'original_anchor_world_m':old_point,'instance_anchor_world_m':point,
            'source_anchor_pixel1080':obs['pixel1080'],'instance_anchor_pixel1080':pixel,'anchor_error_px':error,
            'shell_bounds_world_m':[lo,hi],'temporal_holdout_anchor_delta':deltas,
            'original_anchor_tower_occluders':old_occluders,'instance_anchor_tower_occluders':new_occluders})
    assert max_anchor_error<1e-8 and max_holdout_delta<.15
    # Two copies occupy distinct far-street layers and cannot touch the car.
    a,b=rows[0]['shell_bounds_world_m'],rows[1]['shell_bounds_world_m']
    assert a[1][1]<b[0][1]
    office=module.OFFICE_RETURN
    assert max(office['color_linear'][:3])*office['maximum_strength']==office['peak_channel_radiance']
    assert office['peak_channel_radiance']/(.77*office['retained_small_window_patch_strength'])<.035
    for frame,shot in ((263,14),(277,14),(270,13),(270,15)):
        assert not module.refine_neon_depth_layers(frame,shot)['applied']
    return {'schema':'V01_S14_R15_DEPTH_PURE_AUDIT','status':'PASS_PURE_CONSTRAINTS_ONLY',
        'registered_data_sha256':module.REGISTERED_DATA_SHA256,'instances':rows,
        'maximum_design_anchor_error_px':max_anchor_error,
        'maximum_anchor_parallax_delta_to_original_px':max_holdout_delta,
        'original_groups_changed':0,'new_linked_facade_groups':2,
        'new_mesh_image_analytic_light_data':0,'maximum_office_return_channel_radiance':office['peak_channel_radiance'],
        'world_fixed_no_live_camera_fit':True,'new_local_render_or_source_pixels_used':False,
        'native_affine_and_original_group_guards':'Pending GitHub Blender',
        'visual_pass':False,'motion_pass':False,'full_video_qa_rounds_completed':0}


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path);args=parser.parse_args()
    result=audit();body=json.dumps(result,indent=2)+'\n'
    if args.output:args.output.write_text(body)
    print(body)
