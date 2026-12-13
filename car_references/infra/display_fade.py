"""Apply measured edit opacity to native display RGB before the title overlay.

No rendering, source pixels, lighting/exposure or camera mutation. Native
Blender output remains the input; GitHub executes this PNG finishing step.
"""
from pathlib import Path
import hashlib
import math
import os
import subprocess

def apply_display_fade(path,alpha):
    path=Path(path);alpha=float(alpha)
    if not math.isfinite(alpha) or not 0<=alpha<=1:raise ValueError('Invalid display fade opacity')
    before=hashlib.sha256(path.read_bytes()).hexdigest()
    if alpha==1:
        return {'applied':False,'alpha':1.,'input_sha256':before,'output_sha256':before}
    target=path.with_name(path.stem+'.display-fade.png')
    expression='val*%.12g'%alpha
    result=subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(path),
        '-vf','format=rgb24,lutrgb=r='+expression+':g='+expression+':b='+expression,
        '-frames:v','1','-threads','1','-pix_fmt','rgb24',str(target)],capture_output=True,text=True)
    if result.returncode or not target.is_file() or not target.stat().st_size:
        raise RuntimeError('Native display fade failed: '+result.stderr[-1600:])
    os.replace(target,path)
    return {'applied':True,'alpha':alpha,'space':'Blender display-encoded RGB8',
            'order':'Native beauty after display transform; multiply RGB; then unchanged native title overlay',
            'input_sha256':before,'output_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'reference_pixels_used':False,'status':'EXACT_SCALAR_FINISHING_PENDING_NATIVE_VISUAL_QA'}
