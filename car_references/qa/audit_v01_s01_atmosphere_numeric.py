"""Inspect fixed-world S01 solar/sky candidate without a Blender render."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import math
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
QA=ROOT/'car_references/qa'
def load_module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
A=load_module('s01_atmosphere',ROOT/'car_references/video01/opening_atmosphere.py')
M=load_module('s01_motion',ROOT/'car_references/video01/opening_tracking_motion.py')
L=load_module('s01_context',ROOT/'car_references/video01/location_lookout_context.py')
OLD_RIGHT=np.array([-.016214084482568704,.9998685430917368,0.])
OLD_COEFFICIENTS=np.array([[.8794046491838491,.7648310499583707,.40528853206620996],
 [-6.6686407373804295,-5.854500358440218,-3.0960143785560192],
 [-5.009163608180322,-4.554612462258147,-3.339621060878753],
 [8.591739224068368,9.73745879107887,4.557548908338239]])


def basis(frame):
    state=M.opening_motion_state(frame);loc=np.array(state['camera_location']);forward=np.array(state['target'])-loc
    forward/=np.linalg.norm(forward);right=np.cross(forward,[0.,0.,1.]);right/=np.linalg.norm(right);up=np.cross(right,forward)
    return loc,forward,right,up


def ray(frame,pixel):
    _,f,r,u=basis(frame);v=f+r*(pixel[0]-540.)/(1920.*44./36.)+u*(960.-pixel[1])/(1920.*44./36.)
    return v/np.linalg.norm(v)


def project_direction(frame,direction,position=False):
    loc,f,r,u=basis(frame);d=np.array(direction)-(loc if position else 0.)
    depth=d@f;return [float(540.+1920.*44./36.*(d@r)/depth),float(960.-1920.*44./36.*(d@u)/depth)]


def old_radiance(direction):
    x=direction@OLD_RIGHT;z=direction[2];return np.minimum(np.exp(np.array([1.,x,z,x*z])@OLD_COEFFICIENTS),32.)


def optical_depth(frame,pixel):
    # Intersection with unchanged fixed volume in its road/height basis.
    origin,right,_,_,forward=L.anchor_basis(1);right=np.array(right);forward=np.array(forward)
    loc,_,_,_=basis(frame);direction=ray(frame,pixel);rel=loc-np.array(origin)
    start=0.;stop=float('inf')
    for value,velocity,lo,hi in [(rel@right,direction@right,-450.,450.),(rel@forward,direction@forward,25.,650.),(loc[2],direction[2],-55.,275.)]:
        if abs(velocity)<1.e-12:
            if not lo<=value<=hi:return 0.,0.
        else:
            aa,bb=sorted(((lo-value)/velocity,(hi-value)/velocity));start=max(start,aa);stop=min(stop,bb)
    if stop<=start:return 0.,0.
    t=np.linspace(start,stop,1001);density=np.array([A.haze_density_at_z(loc[2]+q*direction[2]) for q in t])
    return (stop-start)*.00065,float(np.sum((density[:-1]+density[1:])*.5*np.diff(t)))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);parser.add_argument('--color-runtime');parser.add_argument('--color-config');args=parser.parse_args()
    source=json.loads((QA/'V01_R12_S01_INHERITED_SKY_FIT.json').read_text());cpu=None
    if args.color_config:
        if args.color_runtime:sys.path.insert(0,args.color_runtime)
        import PyOpenColorIO as ocio
        config=ocio.Config.CreateFromFile(args.color_config);group=ocio.GroupTransform()
        group.appendTransform(ocio.LookTransform(src='Linear Rec.709',dst='Linear Rec.709',looks='AgX - Medium High Contrast'))
        group.appendTransform(ocio.DisplayViewTransform(src='Linear Rec.709',display='sRGB',view='AgX'));cpu=config.getProcessor(group).getDefaultCPUProcessor()
    oldsun=np.array([-449.,-600.,92.]);oldsun/=np.linalg.norm(oldsun);solar=[]
    for f in (0,7,14):
        camera=source['captured_camera_records'][str(f)];matrix=np.array(camera['matrix_world']).reshape(4,4);loc,forward,_,_=basis(f)
        solar.append({'frame':f,'old_solar_direction_pixel':project_direction(f,oldsun),
          'new_solar_direction_pixel':project_direction(f,A.SOLAR_DIRECTION),
          'actual_finite_disc_pixel':project_direction(f,A.SUN_POSITION,True),
          'inherited_camera_position_max_delta_m':float(np.max(abs(matrix[:3,3]-loc))),
          'inherited_forward_max_component_delta':float(np.max(abs(-matrix[:3,2]-forward)))})
    observations=[];old_errors=[];new_errors=[]
    for row in source['sky_parameter_fit']['observations']:
        f,pixel=row['frame'],row['xy'];direction=ray(f,pixel);new=A.sky_radiance(direction);old=old_radiance(direction)
        receipt={'frame':f,'xy':pixel,'source_rgb8':row['rgb'],'current_world_ray':direction.tolist(),
          'inherited_ray_max_component_delta':float(np.max(abs(direction-row['direction']))),
          'old_sparse_field_scene_rgb':old.tolist(),'new_sparse_field_scene_rgb':list(new)}
        if cpu:
            for tag,value,errors in [('old',old,old_errors),('new',new,new_errors)]:
                display=np.array(cpu.applyRGB(list(value)))*255.;receipt[tag+'_sparse_field_rgb8']=display.tolist();errors.extend(display-row['rgb'])
        observations.append(receipt)
    rays=[];fog=[]
    for f in range(15):
        for pixel in [(70,70),(1010,70),(70,430),(1010,430)]:
            rays.extend(A.sky_radiance(ray(f,pixel)))
            if f in (0,7,14):
                before,after=optical_depth(f,pixel);fog.append({'frame':f,'xy':pixel,'uniform_volume_optical_depth':before,'height_falloff_optical_depth':after})
    rotation=A.nishita_rotation();az=math.pi/2.-rotation;elev=math.asin(A.SOLAR_DIRECTION[2]);recovered=[math.cos(elev)*math.cos(az),math.cos(elev)*math.sin(az),math.sin(elev)]
    report={'schema':'V01_S01_R12_FIXED_SOLAR_SKY_NUMERIC_CANDIDATE','status':'NO_NATIVE_VISUAL_PASS_PENDING_F0_F7_F14_AND_0_14_MOTION',
      'module_sha256':hashlib.sha256((ROOT/'car_references/video01/opening_atmosphere.py').read_bytes()).hexdigest(),
      'reference_sha256':source['reference_sha256'],'solar_projection_rows':solar,'observations':observations,
      'physical_consistency':{'world_Generated':'Pinned Cycles background P=ray_D; Normal=-ray_D',
        'nishita_RNA_rotation':rotation,'nishita_recovered_source_max_error':float(np.max(abs(np.array(recovered)-A.SOLAR_DIRECTION))),
        'camera_and_car_unchanged':True,'sun_energy_and_disc_mesh_unchanged':True,'haze_bounds_unchanged':True},
      'sparse_field_validation':{'finite':bool(np.all(np.isfinite(rays))),'scene_rgb_range':[float(min(rays)),float(max(rays))],
        'oc_io_display_check_performed':cpu is not None,'samples':len(observations),
        'old_display_RGB_rms8bit':float(np.sqrt(np.mean(np.array(old_errors)**2))) if cpu else None,
        'new_display_RGB_rms8bit':float(np.sqrt(np.mean(np.array(new_errors)**2))) if cpu else None},
      'volume_optical_depth_probes':fog,'canary_frames':[0,7,14],
      'limits':['Sparse field RGB residual is not rendered similarity: native volume/glare/clouds/geometry omitted.',
                'Solar core under title has approximately20px observation uncertainty; absolute750m disc distance inferred.',
                'Retained licensed cloud placement/contrast remains approximate and requires additional native review.',
                'No local Blender render; native sun highlights, physical sky illumination and full15frame motion remain unapproved.']}
    Path(args.output).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'output':args.output,'solar_rows':solar,'validation':report['sparse_field_validation'],'physical_consistency':report['physical_consistency']},indent=2))


if __name__=='__main__':main()
