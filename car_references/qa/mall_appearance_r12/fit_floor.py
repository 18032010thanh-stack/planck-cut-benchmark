import importlib.util,json,sys
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0,'/workspace/scratch/3b41a2ea166a/research/color_runtime')
root=Path('/workspace/scratch/59542b6d7087')
spec=importlib.util.spec_from_file_location('display_fit',root/'production/car_references/infra/fit_display_color.py');display=importlib.util.module_from_spec(spec);spec.loader.exec_module(display)
proc=display.make_processor('/workspace/scratch/3b41a2ea166a/research/coastal_sky/config.ocio')
data=json.loads((root/'mall_appearance_numeric/roi_scene_linear.json').read_text())['rows']
road=[d for d in data if d['roi'].startswith('road_')]
native=np.array([d['native_ocio']['scene_linear'] for d in road]);target=np.array([d['reference_rgb'] for d in road])/255
coords=[]
for d in road:
 x0,y0,x1,y1=d['rect720'];x=np.linspace(x0,x1,17)/720;y=np.linspace(y0,y1,17)/1280
 X,Y=np.meshgrid(2*x-1,2*y-1);coords.append((X*X,Y*Y))

def predict(p):
 gain=np.exp(p[:3]);lift=p[3];a,b,c=p[4:7]
 raw=np.array([proc.applyRGB((rgb*gain).tolist()) for rgb in native])
 toned=raw+lift*raw*(1-raw)
 vign=np.array([np.mean(np.exp(-a*X2-b*Y2-c*(X2+Y2)**2)) for X2,Y2 in coords])
 return toned*vign[:,None],raw,vign

def residual(p):
 pred,_,_=predict(p)
 return ((pred-target)*255).ravel()

def jac(p):
 cols=[]
 for j in range(len(p)):
  delta=np.zeros(len(p));delta[j]=.001
  cols.append((residual(p+delta)-residual(p-delta))/.002)
 return np.array(cols).T
lo=np.array([np.log(.8)]*3+[0.,0.,0.,0.]);hi=np.array([np.log(2.1),np.log(2.4),np.log(2.4),.35,1.2,1.2,1.2])
best=None
for initial in ([1.9,1.7,1.2,.25,.2,.1,.05],[2.,1.7,1.1,.34,.05,.05,.13]):
 p=np.array(initial,dtype=float);p[:3]=np.log(p[:3]);r=least_squares(residual,p,jac=jac,bounds=(lo,hi),max_nfev=200)
 if best is None or np.linalg.norm(r.fun)<np.linalg.norm(best.fun):best=r
p=best.x;pred,raw,vig=predict(p);gain=np.exp(p[:3]);result={'scope':'Forward AgX floor radiance proxy plus low-parameter display lift and vignette; not an actual render','paving_scene_linear_gain':gain.tolist(),'maximum_ramp_rgb':(gain*np.array([.42,.36,.23])).tolist(),'display_lift':float(p[3]),'vignette_a_b_c':p[4:].tolist(),'fixed_center':[.5,.5],'rms_display_channel_error':float(np.sqrt(np.mean((pred-target)**2))*255),'rows':[{'roi':d['roi'],'reference_rgb':d['reference_rgb'],'native_rgb':d['native_rgb'],'model_scene_only_rgb':(raw[i]*255).tolist(),'display_vignette_mean':float(vig[i]),'model_finished_rgb':(pred[i]*255).tolist(),'residual_rgb':((pred[i]-target[i])*255).tolist()} for i,d in enumerate(road)]}
out=root/'mall_appearance_numeric/floor_fit.json';out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
