"""Reproduce source structural NCC measurements; no Blender or image synthesis.

python track_v01_s24_source_camera.py --source VIDEO_01_REFERENCE.mp4 --output tracks.json
Output is a research ledger, not a render or native acceptance receipt.
"""
from pathlib import Path
import argparse,hashlib,json,subprocess,tempfile,math
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter,zoom
from scipy.signal import fftconvolve
REFERENCE_SHA256='f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
FRAMES=[534,546,558,578,590,606,609,622]
FEATURES=[('mast_cap',(439,431),(22,25)),('signal_head',(306,674),(21,52)),('right_light_elbow',(796,650),(29,30)),('right_light_base',(796,1049),(27,18)),('far_palm_base',(274,941),(21,24)),('right_palm_bark',(822,951),(25,24))]

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--source',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
 if hashlib.sha256(args.source.read_bytes()).hexdigest()!=REFERENCE_SHA256:raise ValueError('Reference hash differs from the reviewed source')
 images={};hashes={};rows=[]
 with tempfile.TemporaryDirectory(prefix='s24_source_tracks_') as temporary:
  for frame in FRAMES:
   target=Path(temporary)/f'source_{frame:06}.png'
   subprocess.run(['ffmpeg','-v','error','-i',str(args.source),'-vf',f'select=eq(n\\,{frame})','-fps_mode','vfr','-frames:v','1',str(target),'-y'],check=True)
   hashes[str(frame)]=hashlib.sha256(target.read_bytes()).hexdigest();image=Image.open(target)
   if image.size!=(1080,1920):raise ValueError('Tracking requires the native1080x1920 source')
   a=np.asarray(image.convert('L')).astype(float);images[frame]=a-gaussian_filter(a,4.)
  for name,(x,y),(rx,ry)in FEATURES:
   template=images[534][y-ry:y+ry+1,x-rx:x+rx+1]
   for frame in FRAMES:
    if frame==534:rows.append({'feature':name,'frame':frame,'source_px':[x,y],'scale':1.,'ncc':1.});continue
    expected=1-(frame-534)/88*.16;px=540+(x-540)*expected;py=960+(y-960)*expected
    x0=max(0,int(px)-70);x1=min(1080,int(px)+71);y0=max(0,int(py)-70);y1=min(1920,int(py)+71);crop=images[frame][y0:y1,x0:x1];best=None
    for scale in np.linspace(expected-.09,expected+.09,37):
     t=zoom(template,scale,order=1);t-=t.mean();ones=np.ones(t.shape);energy=fftconvolve(crop*crop,ones,mode='valid');mean=fftconvolve(crop,ones,mode='valid');energy-=mean*mean/t.size
     correlation=fftconvolve(crop,t[::-1,::-1],mode='valid')/np.sqrt(np.maximum(energy,1e-9)*np.sum(t*t));yi,xi=np.unravel_index(correlation.argmax(),correlation.shape);score=float(correlation[yi,xi]);xx=x0+xi+(t.shape[1]-1)/2;yy=y0+yi+(t.shape[0]-1)/2
     if best is None or score>best['ncc']:best={'feature':name,'frame':frame,'source_px':[xx,yy],'scale':float(scale),'ncc':score}
    rows.append(best)
 seeds={r['feature']:np.array(r['source_px'])for r in rows if r['frame']==534};used=[];primary={'signal_head','right_light_elbow','right_light_base','right_palm_bark'}
 for r in rows:
  r['accepted_for_camera_fit']=bool(r['frame']!=534 and r['feature']in primary and r['ncc']>=.65)
  if r['accepted_for_camera_fit']:
   delta=seeds[r['feature']]-[540,960];u=(r['frame']-534)/88;error=np.array(r['source_px'])-seeds[r['feature']];used.append((r,delta,u,error))
 x=np.concatenate([d*u for r,d,u,e in used]);y=np.concatenate([e for r,d,u,e in used]);rate=float(np.dot(x,y)/np.dot(x,x));errors=np.concatenate([e-rate*u*d for r,d,u,e in used])
 output={'source_reference_sha256':REFERENCE_SHA256,'source_png_sha256':hashes,'features':rows,'camera_fit':{'principal_px':[540,960],'rate':rate,'accepted_matches':len(used),'component_RMS_px':float(np.sqrt(np.mean(errors**2)))},'not_render_quality_pass':True,'no_reference_texture_created':True}
 args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(output,indent=2)+'\n');print(json.dumps(output['camera_fit'],indent=2))
if __name__=='__main__':main()
