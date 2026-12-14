"""Reproduce private reference coordinate tracking; no Blender or rendering.

Pass exact zero-based source PNGs in --frames-dir. This script writes only
coordinate measurements. Original source frames must not be committed or
used as scene assets. They may be extracted privately with FFmpeg.
"""
from pathlib import Path
import argparse
import json,numpy as np
from PIL import Image
from scipy.signal import fftconvolve
parser=argparse.ArgumentParser()
parser.add_argument('--frames-dir',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
P=args.frames_dir
frames=[335,340,343,350,354,355,357,360,365,370,376,382,383,384,385,386,387,392]
g={f:np.array(Image.open(P/f'source_{f:06d}.png').convert('RGB'),float)@np.array([.2126,.7152,.0722]) for f in frames}
# Rectangles exclude all actors/UI in their anchor. Later occlusion is rejected.
features=[
('early_cloud_ribbon',343,(770,199,851,249),'far_sky'),
('early_palm_crown',343,(1010,78,1065,143),'palm'),
('early_palm_trunk',343,(1017,387,1067,451),'palm'),
('city_roof_right',343,(707,524,776,565),'far_architecture'),
('city_roof_left',343,(511,521,554,561),'far_architecture'),
('car_left_lamps',343,(231,918,289,964),'car'),
('car_right_lamps',343,(520,923,605,981),'car'),
('car_right_fog',343,(542,1022,594,1074),'car'),
('later_cloud',360,(402,12,477,91),'far_sky'),
('later_cloud_core',360,(423,32,461,67),'far_sky'),
('later_palm_high',360,(944,139,995,204),'palm'),
('later_palm_crown_right',360,(1000,70,1065,132),'palm'),
('later_palm_top_right',360,(1044,2,1078,49),'palm'),
('later_road_left',360,(26,1035,126,1112),'ground'),
]
TITLE=(139,282,941,373)
def overlap(a,b):
 x0,y0,x1,y1=a;u0,v0,u1,v1=b;return max(0,min(x1,u1)-max(x0,u0))*max(0,min(y1,v1)-max(y0,v0))/max((x1-x0)*(y1-y0),1)
def ncc(t,s):
 h,w=t.shape;n=h*w;k=np.ones((h,w));t=t-t.mean();ss=fftconvolve(s,k,mode='valid');ss2=fftconvolve(s*s,k,mode='valid');num=fftconvolve(s,t[::-1,::-1],mode='valid');return num/np.sqrt(np.maximum((ss2-ss*ss/n)*np.sum(t*t),1e-12))
rows=[]
for name,anchor,rect,kind in features:
 x0,y0,x1,y1=rect;t0=g[anchor][y0:y1,x0:x1];centre=np.array([(x0+x1)/2,(y0+y1)/2]);pr=np.array([540.,960.]);focal=lambda f:1-.0078*(f-343)
 for f in frames:
  if f==anchor:continue
  row={'feature':name,'kind':kind,'anchor':anchor,'anchor_rect':rect,'anchor_center':centre.tolist(),'frame':f};pred_scale=focal(f)/focal(anchor);pred=pr+(centre-pr)*pred_scale
  pred_rect=[pred[0]-t0.shape[1]*pred_scale*.5,pred[1]-t0.shape[0]*pred_scale*.5,pred[0]+t0.shape[1]*pred_scale*.5,pred[1]+t0.shape[0]*pred_scale*.5]
  reason=None
  if min(pred_rect[:2])<0 or pred_rect[2]>1080 or pred_rect[3]>1920:reason='predicted_source_frame_edge_clips_feature'
  if overlap(pred_rect,TITLE)>.05:reason='persistent_title_occlusion'
  if anchor==343 and f>=358 and kind in ('car','far_architecture'):reason='foreground_phone_covers_world_landmark'
  if f>=388:reason='opaque_white_transition_no_background_evidence'
  if reason:row.update(valid=False,reason=reason);rows.append(row);continue
  half=np.array([t0.shape[1],t0.shape[0]])*(pred_scale+.11)*.5+35
  left,top=np.floor(np.maximum([0,0],pred-half)).astype(int);right,bottom=np.ceil(np.minimum([1080,1920],pred+half)).astype(int);search=g[f][top:bottom,left:right];best=None
  for scale in np.arange(max(.45,pred_scale-.10),min(1.5,pred_scale+.10)+1e-5,.004):
   size=(max(2,round(t0.shape[1]*scale)),max(2,round(t0.shape[0]*scale)));t=np.asarray(Image.fromarray(t0.astype('float32'),'F').resize(size,Image.Resampling.BICUBIC))
   if min(np.array(search.shape)-t.shape)<0:continue
   rr=ncc(t,search);iy,ix=np.unravel_index(np.argmax(rr),rr.shape);score=float(rr[iy,ix]);
   if best is None or score>best[0]:best=(score,float(scale),ix,iy,t.shape,rr)
  if best is None:row.update(valid=False,reason='search_clipped');rows.append(row);continue
  score,scale,ix,iy,shape,rr=best;offset=[]
  for axis,i in [(1,ix),(0,iy)]:
   if i>0 and i<rr.shape[axis]-1:
    v=rr[iy,ix-1:ix+2] if axis==1 else rr[iy-1:iy+2,ix];den=v[0]-2*v[1]+v[2];off=.5*(v[0]-v[2])/den if den else 0
   else:off=0.
   offset.append(float(off))
  c=np.array([left+ix+offset[0]+shape[1]/2,top+iy+offset[1]+shape[0]/2]);actual_rect=[c[0]-shape[1]/2,c[1]-shape[0]/2,c[0]+shape[1]/2,c[1]+shape[0]/2]
  valid=score>=.90 and overlap(actual_rect,TITLE)<.05
  if abs(scale-(pred_scale-.1))<.006 or abs(scale-(pred_scale+.1))<.006:valid=False;reason='scale_search_boundary'
  elif not valid:reason='low_NCC_or_occlusion'
  row.update(valid=valid,reason=reason if not valid else None,matched_center=c.tolist(),scale=scale,ncc=score,delta_px=(c-centre).tolist(),search_rect=[int(left),int(top),int(right),int(bottom)],actual_rect=actual_rect,initial_scale_prediction_only=pred_scale)
  rows.append(row)
  if valid and f>=382:print(name,f,'s',round(scale,4),'NCC',round(score,4),'center',[round(v,2) for v in c])
args.output.write_text(json.dumps({'reference_sha256':'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92','method':'Scale-grid NCC on full-resolution exact source luminance; independent cloud/palm/architecture/car/ground anchor patches','scale_step':.004,'NCC_acceptance':.90,'rows':rows},indent=2,default=lambda v:v.item() if isinstance(v,np.generic) else v)+'\n')
