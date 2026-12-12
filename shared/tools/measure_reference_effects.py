"""Measure reference pixels only; measurements never become candidate image pixels."""
from pathlib import Path
import argparse,hashlib,json,subprocess
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--reference',required=True);p.add_argument('--output',required=True);a=p.parse_args()
w,h=270,480
cmd=['ffmpeg','-v','error','-i',a.reference,'-vf',f'scale={w}:{h}:flags=area','-an','-f','rawvideo','-pix_fmt','rgb24','-']
proc=subprocess.Popen(cmd,stdout=subprocess.PIPE);frames=[]
while True:
 raw=proc.stdout.read(w*h*3)
 if not raw:break
 assert len(raw)==w*h*3
 frames.append(np.frombuffer(raw,np.uint8).reshape(h,w,3).copy())
assert proc.wait()==0;assert len(frames)==599
base=frames[23].astype(np.float64);title_slice=(slice(72,93),slice(56,214));btitle=base[title_slice];mask=btitle.mean(axis=2)<24
results=[]
for i,f in enumerate(frames):
 im=f.astype(np.float64);grey=im.mean(axis=2);title=im[title_slice];scene=grey[105:,:];alpha=np.median(((title-btitle)/(255-btitle+1e-8))[mask]);
 result={'frame':i+1,'time':i/24,'mean':float(grey.mean()),'std':float(grey.std()),'scene_q01':float(np.quantile(scene,.01)),'scene_median':float(np.median(scene)),'scene_white_fraction':float((scene>245).mean()),'title_black_median':float(np.median(title[mask])),'title_white_alpha_estimate':float(np.clip(alpha,0,1)),'frame_difference':float(np.abs(im-frames[i-1].astype(np.float64)).mean()) if i else 0}
 results.append(result)
# The masks/crops exist only for measurement and are not copied into finishing assets.
out={'source':str(Path(a.reference).resolve()),'source_sha256':hashlib.sha256(Path(a.reference).read_bytes()).hexdigest(),'frames':599,'fps':24,'measurement_resolution':[w,h],'title_roi_xyxy':[56,72,214,93],'title_black_mask_pixel_count':int(mask.sum()),'measurements':results}
Path(a.output).write_text(json.dumps(out,indent=2))
for lo,hi in [(145,175),(330,370),(575,599)]:
 print('WINDOW',lo,hi)
 for r in results[lo-1:hi]:print(r['frame'],round(r['mean'],1),round(r['std'],1),round(r['scene_q01'],1),round(r['scene_white_fraction'],3),round(r['title_white_alpha_estimate'],3),round(r['frame_difference'],1))
