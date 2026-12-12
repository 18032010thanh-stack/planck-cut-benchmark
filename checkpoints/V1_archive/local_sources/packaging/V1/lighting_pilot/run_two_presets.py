#!/usr/bin/env python3
"""Internal fixed mathematical post pilot. Does not modify Blender or delivery."""
from pathlib import Path
import hashlib,json
import numpy as np
from PIL import Image,ImageDraw,ImageFont

ROOT=Path('/workspace/scratch/2a63329d9da4');OUT=Path(__file__).resolve().parent
INPUTS={
 'V1_R20_287':ROOT/'project/V1/evidence/release_r20/frame_0287.png',
 'V2_R07_287':ROOT/'project/V2/jump_landing_final_r07/frame_0287.png',
 'V1_R17_194_unchanged_R20':ROOT/'project/V1/evidence/probes_r17/frame_0194.png',
 'V2_R07_194':ROOT/'project/V2/checkpoint_r07b/frame_0194.png',
}
PRESETS={
 'A':{'max_linear_gain':1.32,'black_protection_luma':[0.025,0.16], 'saturated_color_gain_reduction':0.50,'white_balance':[1.008,1.003,0.992],'veil':0.0},
 'B':{'max_linear_gain':1.50,'black_protection_luma':[0.025,0.16], 'saturated_color_gain_reduction':0.50,'white_balance':[1.012,1.004,0.985],'veil':0.065,'veil_color':[0.88,0.86,0.81],'saturated_color_veil_reduction':0.85,'desaturation':0.025},
}
def lum(a):return np.sum(a*np.array([.2126,.7152,.0722]),axis=2)
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def to_linear(a):return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
def to_srgb(a):return np.where(a<=.0031308,12.92*a,1.055*np.maximum(a,0)**(1/2.4)-.055)
def grade(a,preset):
 p=PRESETS[preset];l=lum(a);sat=(np.max(a,axis=2)-np.min(a,axis=2))/np.maximum(np.max(a,axis=2),1e-5)
 toe=smooth(*p['black_protection_luma'],l);mask=toe*(1-p['saturated_color_gain_reduction']*sat)
 x=to_srgb(to_linear(a)*(1+(p['max_linear_gain']-1)*mask[:,:,None]))
 wb=np.array(p['white_balance']);x=x*(1+toe[:,:,None]*(wb-1))
 if p['veil']:
  veil=p['veil']*toe*(1-p['saturated_color_veil_reduction']*sat)
  x=x*(1-veil[:,:,None])+np.array(p['veil_color'])*veil[:,:,None]
  grey=lum(x)[:,:,None];k=p['desaturation']*toe*(1-sat)
  x=x*(1-k[:,:,None])+grey*k[:,:,None]
 return np.clip(x,0,1)
def arr(path):return np.array(Image.open(path).convert('RGB'),dtype=np.float64)/255

def stats(a,b):
 l=lum(a);r=lum(b);sat=(a.max(2)-a.min(2))/np.maximum(a.max(2),1e-5)
 black=l<.025;red=(a[:,:,0]>.35)&(a[:,:,0]>a[:,:,1]*1.6)&(a[:,:,0]>a[:,:,2]*1.35)
 skin=(a[:,:,0]>.44)&(a[:,:,1]>.25)&(a[:,:,2]>.13)&(a[:,:,0]>a[:,:,1]*1.07)&(a[:,:,0]<a[:,:,1]*1.8)&(a[:,:,1]>a[:,:,2]*1.05)&(sat<.65)
 # Scene-wide skin-colour mask is an approximate diagnostic; actor close-up is checked visually.
 h,w=l.shape;floor=np.zeros_like(l,dtype=bool);floor[int(h*.72):int(h*.97),int(w*.42):int(w*.92)]=1
 ga=np.hypot(np.gradient(l,axis=0),np.gradient(l,axis=1));gb=np.hypot(np.gradient(r,axis=0),np.gradient(r,axis=1))
 def masked_mean(x,m):return np.mean(x[m],axis=0).round(6).tolist() if np.any(m) else None
 return {'mean_display_luma_before':float(l.mean()),'mean_display_luma_after':float(r.mean()),
  'black_protected_pixel_count':int(black.sum()),'black_max_channel_delta_8bit':float(np.abs(a[black]-b[black]).max()*255) if np.any(black) else None,
  'red_pixel_count':int(red.sum()),'red_mean_rgb_before':masked_mean(a,red),'red_mean_rgb_after':masked_mean(b,red),
  'approx_skin_color_pixel_count':int(skin.sum()),'approx_skin_mean_rgb_before':masked_mean(a,skin),'approx_skin_mean_rgb_after':masked_mean(b,skin),
  'new_any_channel_clipped_fraction':float(np.mean((b.max(2)>.999)&(a.max(2)<.995))),
  'floor_local_luminance_gradient_ratio':float(gb[floor].mean()/max(ga[floor].mean(),1e-8))}

def save(a,path):Image.fromarray(np.rint(a*255).astype('uint8')).save(path)
records=[];pictures={}
for name,path in INPUTS.items():
 a=arr(path);pictures[(name,'Raw')]=Image.fromarray(np.rint(a*255).astype('uint8'))
 for preset in PRESETS:
  b=grade(a,preset);target=OUT/f'{name}_{preset}.png';save(b,target);pictures[(name,preset)]=Image.open(target).convert('RGB')
  records.append({'input':str(path.relative_to(ROOT)),'input_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'preset':preset,'output':target.name,'output_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'metrics':stats(a,b)})
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14)
ref=Image.open(OUT/'REFERENCE_0287.png').convert('RGB')
sheet=Image.new('RGB',(1440,1374),(24,24,24));d=ImageDraw.Draw(sheet)
for row,name in enumerate(['V1_R20_287','V2_R07_287']):
 y=row*687
 for col,(label,im) in enumerate([('Reference frame 287',ref),('Raw '+name,pictures[(name,'Raw')]),('A: protected exposure lift',pictures[(name,'A')]),('B: warm diffuse lift / veil',pictures[(name,'B')])]):
  d.text((col*360+9,y+5),label,fill='white',font=font)
  sheet.paste(im.resize((360,640),Image.Resampling.LANCZOS),(col*360,y+34))
sheet.save(OUT/'COMPARE_0287_TWO_FIXED_PRESETS.jpg',quality=96)
# Close-up holdout: fixed identical presets, no parameter re-estimation.
hold=Image.new('RGB',(1080,1374),(24,24,24));d=ImageDraw.Draw(hold)
for row,name in enumerate(['V1_R17_194_unchanged_R20','V2_R07_194']):
 for col,preset in enumerate(['Raw','A','B']):
  y=row*687;d.text((col*360+8,y+5),name+' '+preset,fill='white',font=small)
  hold.paste(pictures[(name,preset)].resize((360,640),Image.Resampling.LANCZOS),(col*360,y+34))
hold.save(OUT/'SKIN_INK_HOLDOUT_0194.jpg',quality=96)
report={'schema':1,'purpose':'Internal pilot only; not applied to canonical post or native scene','preset_count':2,'fixed_parameters':PRESETS,'working_space':'Existing tone-mapped RGB PNG decoded with standard sRGB transfer, then fixed math. This is display-referred grading, not recovery of scene-linear HDR or a physical volume simulation.','reference_use':'Reference frame is displayed separately only. No reference pixel or statistic is used in either transformation.','records':records,'limitations':['A fixed colour transform cannot reproduce spatial light shafts, depth scattering, missing geometry or holes.','Skin-colour numeric mask can include warm environment pixels; close-up visual check is required.','No exposure or histogram fit is recomputed per frame.']}
(OUT/'PILOT_METRICS.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'contact':str(OUT/'COMPARE_0287_TWO_FIXED_PRESETS.jpg'),'holdout':str(OUT/'SKIN_INK_HOLDOUT_0194.jpg'),'preset_count':2,'images_generated':len(records)},indent=2))
