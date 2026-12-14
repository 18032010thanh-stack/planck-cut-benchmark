"""Read-only source456/466 patch association; no camera or motion fit.

Inputs are the already viewed exact source frames. Source466 was saved from
the VideoTool-returned PNG, not newly extracted/transformed footage. No source
pixels are packaged in this QA directory or used by production.
"""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.signal import fftconvolve

PATCHES={'housing_recess':(690,175,780,270),
    'housing_upper_shoulder':(510,76,690,180),
    'roof_left_material':(100,390,300,570),
    'side_rail':(765,725,915,815),'far_wall':(920,420,1050,600),
    'door_top':(250,1320,490,1390),'upper_rim':(990,960,1070,1100)}


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source456',type=Path,required=True)
    ap.add_argument('--source466',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args()
    if sha(args.source456)!='317b3608636a00418e3a15ef387d6241cf12c13aab4d1a123e836396bdd700e8':
        raise ValueError('Source456 differs from the exact viewed source frame')
    if sha(args.source466)!='40de228c1778aca62cb977dd4231bf2dfb905d8f85348dd51dc2847a3cbcecf6':
        raise ValueError('Source466 differs from the viewed VideoTool return')
    a=np.array(Image.open(args.source456).convert('L'),float)
    b=np.array(Image.open(args.source466).convert('L'),float)
    if a.shape!=(1920,1080) or b.shape!=a.shape:raise ValueError('Use exact full-resolution source raster')
    rows=[]
    for name,(x0,y0,x1,y1)in PATCHES.items():
        lo=[max(0,x0-60),max(0,y0-60)];hi=[min(b.shape[1],x1+60),min(b.shape[0],y1+60)]
        t=a[y0:y1,x0:x1];s=b[lo[1]:hi[1],lo[0]:hi[0]];t=t-t.mean()
        sums=fftconvolve(s,np.ones(t.shape),mode='valid')
        sums2=fftconvolve(s*s,np.ones(t.shape),mode='valid')
        variance=np.maximum(sums2-sums*sums/t.size,0)
        numer=fftconvolve(s,t[::-1,::-1],mode='valid');denom=np.sqrt(variance*np.sum(t*t))
        score=np.divide(numer,denom,out=np.zeros_like(numer),where=denom>1e-10)
        loc=np.unravel_index(np.argmax(score),score.shape);value=float(score[loc])
        y,x=np.where(score>=value-.005)
        span=[int(x.min()+lo[0]-x0),int(y.min()+lo[1]-y0),
              int(x.max()+lo[0]-x0),int(y.max()+lo[1]-y0)]
        rows.append({'label':name,'reference_frame456_patch_xyxy':[x0,y0,x1,y1],
            'source466_best_translation_px':[int(loc[1]+lo[0]-x0),int(loc[0]+lo[1]-y0)],
            'normalized_correlation':value,'search_radius_px':60,
            'near_peak_within_0_005_translation_bbox_xyxy':span,
            'near_peak_candidate_translations':int(len(x)),
            'aperture_or_texture_ambiguity_if_span_exceeds10px':span[2]-span[0]>10 or span[3]-span[1]>10,
            'not_a_camera_fit':True})
    out={'schema':'V01_CABIN_SOURCE456_466_STATIC_PATCH_DIAGNOSTIC',
        'processor_sha256':sha(Path(__file__)),
        'source456_png_sha256':sha(args.source456),
        'source466_VideoTool_returned_png_sha256':sha(args.source466),
        'source_original_video_sha256':'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92',
        'pixels_are_private_not_packaged':True,'rows':rows,
        'limits':['Translation-only patch association, not complete optical flow or recovered camera.',
            'Near-peak span is a descriptive score plateau, not a statistical confidence interval.',
            'Patches selected away from title/actors where possible; edge clipping and texture changes limit confidence.',
            'The slanted rail and rim have aperture ambiguity: their2D displacement is not a reliable independent camera pin.',
            'Source camera motion, object motion and compositing are not separated by this two-frame test.']}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
    print(json.dumps(rows))


if __name__=='__main__':main()
