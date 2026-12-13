import json,sys,importlib.util,math
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0,'/workspace/scratch/3b41a2ea166a/research/color_runtime')
root=Path('/workspace/scratch/59542b6d7087');spec=importlib.util.spec_from_file_location('fitdisplay',root/'production/car_references/infra/fit_display_color.py');display=importlib.util.module_from_spec(spec);spec.loader.exec_module(display)
proc=display.make_processor('/workspace/scratch/3b41a2ea166a/research/coastal_sky/config.ocio')
data=[d for d in json.loads((root/'mall_appearance_numeric/roi_scene_linear.json').read_text())['rows'] if d['roi'].startswith('sky_')]
cam=json.loads((root/'evidence/r11_mall/car-receipts-49163408282-1-v01-002-000195-000195/frame_records.json').read_text())[0]
M=np.array(cam['camera']['matrix_world']).reshape(4,4);right,up,forward=M[:3,0],M[:3,1],-M[:3,2]
sun=-np.array(cam['builder_metadata']['mall_lighting_refinement']['key_after']['ray_direction']);sun/=np.linalg.norm(sun)
xyz=[];phase=[];vig=[]
for d in data:
 x0,y0,x1,y1=d['rect720'];x=np.linspace(x0,x1,17)/720;y=np.linspace(y0,y1,17)/1280;X,Y=np.meshgrid(x,y)
 rays=forward[None,None,:]+right[None,None,:]*((X-.5)*720/(1280*38/36))[...,None]+up[None,None,:]*((.5-Y)*1280/(1280*38/36))[...,None]
 rays/=np.linalg.norm(rays,axis=-1)[...,None];xyz.append(rays)
 dot=np.sum(rays*sun,axis=-1);phase.append(((1+.2**2)/(1+.2**2-2*.2*dot))**1.5)
 nx2=(2*X-1)**2;ny2=(2*Y-1)**2;vig.append(np.exp(-.036*nx2-.039*ny2-.158*(nx2+ny2)**2))
native=np.array([d['native_ocio']['scene_linear'] for d in data]);target=np.array([d['reference_rgb'] for d in data])/255

def predict(p):
 base=p[:3];amp=p[3:6];scale=p[6];rows=[];gains=[]
 for i,rays in enumerate(xyz):
  gain=(base[None,None,:]+amp[None,None,:]*np.exp(-np.maximum(0,rays[...,2])[...,None]/scale))*phase[i][...,None]
  G=np.mean(gain,axis=(0,1));gains.append(G)
  raw=np.array(proc.applyRGB((native[i]*G).tolist()));finished=(raw+.35*raw*(1-raw))*np.mean(vig[i]);rows.append(finished)
 return np.array(rows),np.array(gains)

def fun(p):return ((predict(p)[0]-target)*255).ravel()
def jac(p):
 cols=[]
 for j in range(len(p)):
  v=np.zeros(len(p));v[j]=.001;cols.append((fun(p+v)-fun(p-v))/.002)
 return np.array(cols).T
fit=least_squares(fun,[.60,.66,.46,2.3,2.2,1.5,.075],jac=jac,bounds=([.25]*3+[0]*3+[.035],[1.2]*3+[3.2]*3+[.20]),max_nfev=250)
p=fit.x;pred,gain=predict(p);result={'scope':'Effective post-volume sky multiplier numerical proxy; native world multiplication requires canary verification','base_rgb':p[:3].tolist(),'horizon_amplitude_rgb':p[3:6].tolist(),'altitude_scale':float(p[6]),'hg_g':.2,'key_source_direction':sun.tolist(),'rms_display_channel_error':float(np.sqrt(np.mean((pred-target)**2))*255),'rows':[{'roi':d['roi'],'reference_rgb':d['reference_rgb'],'native_rgb':d['native_rgb'],'mean_view_ray_z':float(np.mean(xyz[i][...,2])),'mean_effective_gain_rgb':gain[i].tolist(),'world_background_gain_rgb_assuming_85percent_background':(1+(gain[i]-1)/.85).tolist(),'model_finished_rgb':(pred[i]*255).tolist(),'residual_rgb':((pred[i]-target[i])*255).tolist()} for i,d in enumerate(data)]}
(root/'mall_appearance_numeric/sky_fit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
