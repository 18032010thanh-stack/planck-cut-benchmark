#!/usr/bin/env python3
"""One depth-aware own-render composite. Reference pixels only appear separately."""
from pathlib import Path
import json,hashlib,time
import numpy as np
from PIL import Image,ImageFilter,ImageDraw,ImageFont
ROOT=Path('/workspace/scratch/2a63329d9da4');OUT=Path(__file__).resolve().parent
RAW=Path('/workspace/scratch/2a63329d9da4/project/V1/evidence/roof_r21/attempt1/frame_0287.png')
PARAMS={'haze_density_per_m':.018,'haze_start_m':2.5,'haze_opacity_cap':.24,'airlight_srgb':[.88,.85,.79],'sky_depth_threshold_m':1e8,'sky_white_srgb':[1.,1.,1.],'actor_protect_dilate_radius_pixels':1,'actor_protect_feather_sigma_pixels':.65,'sky_edge_sigma_pixels':.35,'glow_sigma_pixels':[3.2,9.0],'glow_linear_strengths':[.18,.06],'glow_color_linear':[1.,.96,.88]}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def srgb_linear(x):return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def linear_srgb(x):return np.where(x<=.0031308,x*12.92,1.055*np.maximum(x,0)**(1/2.4)-.055)
def blur(x,radius):
 # PIL GaussianBlur supports L/RGB; quantization here affects only blur masks.
 return np.asarray(Image.fromarray(np.round(np.clip(x,0,1)*255).astype(np.uint8),'L').filter(ImageFilter.GaussianBlur(radius)),dtype=np.float64)/255

t0=time.perf_counter();rgb=np.array(Image.open(RAW).convert('RGB'),dtype=np.float64)/255
z=np.load(OUT/'depth_0287.npy').astype(np.float64);actor=np.load(OUT/'actor_0287.npy').astype(np.float64)
assert rgb.shape[:2]==z.shape==actor.shape==(640,360)
sky=(~np.isfinite(z))|(z>=PARAMS['sky_depth_threshold_m'])
sky_alpha=blur(sky.astype(float),PARAMS['sky_edge_sigma_pixels'])
actor_binary=(actor>.01).astype(np.uint8)*255
actor_dilate=np.array(Image.fromarray(actor_binary,'L').filter(ImageFilter.MaxFilter(3)),dtype=np.float64)/255
protect=np.maximum(actor_dilate,blur(actor_dilate,PARAMS['actor_protect_feather_sigma_pixels']))
finite_z=np.where(sky,PARAMS['haze_start_m'],z)
haze=np.clip(1-np.exp(-PARAMS['haze_density_per_m']*np.maximum(finite_z-PARAMS['haze_start_m'],0)),0,PARAMS['haze_opacity_cap'])
haze*=1-protect
linear=srgb_linear(rgb)
air=srgb_linear(np.array(PARAMS['airlight_srgb']))
result=linear*(1-haze[:,:,None])+air*haze[:,:,None]
# Sky classification comes exclusively from Blender Z. Geometry pixels are not replaced.
white=np.array(PARAMS['sky_white_srgb'])
sky_alpha*=1-protect
result=result*(1-sky_alpha[:,:,None])+white*sky_alpha[:,:,None]
glow=np.zeros_like(z)
for sigma,strength in zip(PARAMS['glow_sigma_pixels'],PARAMS['glow_linear_strengths']):
 glow+=blur(sky.astype(float),sigma)*strength
glow*=1-protect
result+=glow[:,:,None]*np.array(PARAMS['glow_color_linear'])
result=np.clip(linear_srgb(result),0,1)
# Actor protection is exact in the dilated core, including its black ink.
result[actor_dilate>.5]=rgb[actor_dilate>.5]
target=OUT/'V1_R21_0287_DEPTH_CANDIDATE.png';Image.fromarray(np.round(result*255).astype(np.uint8)).save(target)
for name,data in [('ACTOR_PROTECT',protect),('SKY_ID',sky.astype(float)),('DEPTH_DISPLAY',np.clip(z/20,0,1)),('HAZE_OPACITY',haze/.24)]:
 Image.fromarray(np.round(data*255).astype(np.uint8)).save(OUT/(name+'.png'))

# Only the comparison sheet reads the reference image; it is never a grading input.
ref=Image.open(ROOT/'packaging/V1/lighting_pilot/REFERENCE_0287.png').convert('RGB')
raw_im=Image.open(RAW).convert('RGB');cand_im=Image.open(target).convert('RGB')
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',19)
small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14)
sheet=Image.new('RGB',(1080,710),(24,24,24));draw=ImageDraw.Draw(sheet)
for col,(label,im) in enumerate([('Reference frame 287',ref),('V1 R21 raw Blender',raw_im),('V1 own-depth composite',cand_im)]):
 draw.text((col*360+10,8),label,fill='white',font=font)
 sheet.paste(im.resize((360,640),Image.Resampling.LANCZOS),(col*360,38))
draw.text((12,686),'One fixed pilot. Actor protected by Blender ID. No reference pixels in candidate.',fill=(210,210,210),font=small)
sheet.save(OUT/'REFERENCE_RAW_DEPTH_CANDIDATE.jpg',quality=97)
mask_sheet=Image.new('RGB',(1440,680),(24,24,24));d=ImageDraw.Draw(mask_sheet)
for col,(label,path) in enumerate([('Blender Z / 20m','DEPTH_DISPLAY.png'),('Blender actor ID protection','ACTOR_PROTECT.png'),('Infinite-depth sky','SKY_ID.png'),('Depth haze / cap0.24','HAZE_OPACITY.png')]):
 d.text((col*360+8,7),label,fill='white',font=small);mask_sheet.paste(Image.open(OUT/path).convert('RGB'),(col*360,34))
mask_sheet.save(OUT/'PASS_MASKS.jpg',quality=97)
protected=actor_dilate>.5;non_sky=~sky
metrics={'schema':1,'candidate_count':1,'canonical_pipeline_modified':False,'method':'Own Blender Z/ObjectIndex pass compositing; Beer-Lambert distance-based post haze, infinite-depth white sky, restrained image-space glow; not a volumetric beauty rerender.','parameters':PARAMS,'raw_path':str(RAW),'raw_sha256':sha(RAW),'candidate':target.name,'candidate_sha256':sha(target),'pass_report':'PASS_RENDER_METRICS.json','source_reference_used_in_transform':False,'same_frame_and_resolution':True,'actor_protected_pixels':int(protected.sum()),'actor_max_channel_delta_8bit':(float(np.abs(result[protected]-rgb[protected]).max()*255) if np.any(protected) else 0.0),'sky_pixels':int(sky.sum()),'haze_opacity_quantiles':np.quantile(haze[non_sky],[0,.5,.9,1]).tolist(),'new_clipped_pixels_outside_sky':int(((result.max(2)>.999)&(rgb.max(2)<.995)&non_sky).sum()),'post_seconds':round(time.perf_counter()-t0,3),'limitations':['Z is a first-hit depth; post haze does not simulate light shadowing or depth-dependent multiple scattering.','One-sample ID/depth edges require scrutiny before native resolution use.','Sky classification cannot detect light transmitted through a finite-distance glass surface.','Different geometry/camera/asset proportions remain unchanged.']}
(OUT/'COMPOSITE_METRICS.json').write_text(json.dumps(metrics,indent=2)+'\n')
print(json.dumps(metrics,indent=2))
