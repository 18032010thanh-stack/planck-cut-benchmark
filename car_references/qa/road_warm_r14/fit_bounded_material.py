"""Three-parameter material estimate from actual native AOVs; no rendering.

The original frame is private analysis input. Only numeric aggregate colour
and bounded reflectance parameters are saved. Fresh native indirect lighting
must be checked separately.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy.optimize import least_squares


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--decoded',type=Path,required=True)
    parser.add_argument('--source-frame',type=Path,required=True)
    parser.add_argument('--ocio-runtime',type=Path,required=True)
    parser.add_argument('--ocio-config',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    sys.path.insert(0,str(args.ocio_runtime))
    import PyOpenColorIO as ocio
    config=ocio.Config.CreateFromFile(str(args.ocio_config))
    transform=ocio.GroupTransform()
    transform.appendTransform(ocio.LookTransform(src='Linear Rec.709',dst='Linear Rec.709',looks='AgX - Medium High Contrast'))
    transform.appendTransform(ocio.DisplayViewTransform(src='Linear Rec.709',display='sRGB',view='AgX'))
    processor=config.getProcessor(transform).getDefaultCPUProcessor()
    roi=np.s_[1000:1180,200:420]

    def rgb(name):
        planes=np.memmap(args.decoded/(name+'.f32'),dtype='<f4',mode='r',shape=(4,1280,720))
        return np.asarray(planes[[2,0,1]].transpose(1,2,0)[roi],float)

    def display(value):
        output=np.ascontiguousarray(value,dtype=np.float32).copy()
        pixels=output.reshape(1,-1,3)
        processor.apply(ocio.PackedImageDesc(pixels,pixels.shape[1],1,3))
        return output

    colour=rgb('diffuse_color')
    irradiance=rgb('diffuse_direct')+rgb('diffuse_indirect')
    combined=rgb('combined_pre_compositor')
    remainder=combined-colour*irradiance
    factor=.8+.4*np.clip((colour@np.array([.2126,.7152,.0722])-.02)/.38,0,1)
    source=Image.open(args.source_frame).convert('RGB').resize((720,1280),Image.Resampling.LANCZOS)
    target=np.array(source,float)[roi].mean((0,1))/255

    def predict(parameter):
        return display(remainder+irradiance*(factor[...,None]*parameter)).mean((0,1))

    fit=least_squares(lambda p:(predict(p)-target)*255,[.5,.2,.08],
        bounds=([.001]*3,[.8]*3),max_nfev=35,diff_step=.001)
    report={'schema':'S08_WARM_ROAD_BOUNDED_MATERIAL_REPRODUCTION_R14',
        'source_frame_sha256':hashlib.sha256(args.source_frame.read_bytes()).hexdigest(),
        'ocio_config_sha256':hashlib.sha256(args.ocio_config.read_bytes()).hexdigest(),
        'ROI720':[200,1000,420,1180],'source_mean_display_RGB255':(target*255).tolist(),
        'native_T_forward_mean_RGB255':(display(combined).mean((0,1))*255).tolist(),
        'candidate_frozen_transport_mean_RGB255':(predict(fit.x)*255).tolist(),
        'low_linear_RGB':(fit.x*.8).tolist(),'high_linear_RGB':(fit.x*1.2).tolist(),
        'ramp_positions':[.02,.4],'nfev':fit.nfev,'success':bool(fit.success),
        'source_pixels_saved':False,'Blender_or_render_executed':False,
        'visual_pass':False,'motion_pass':False,
        'limitation':'Frozen T transport is an estimate; actual native interreflection and X camera/field differ.'}
    args.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':'NUMERIC_ESTIMATE_ONLY','nfev':fit.nfev,'native_pending':True}))


if __name__=='__main__':
    main()
