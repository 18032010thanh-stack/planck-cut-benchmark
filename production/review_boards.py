"""Make private, labelled reference/native QA boards from collected render records.

Never used as a production image generator. Reference frames remain private.
The numerical red-clothing comparison is a placement diagnostic, not a claimed
percentage of perceptual similarity and not an acceptance gate on its own.
"""
from pathlib import Path
import argparse, json, hashlib
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from scipy.ndimage import label, binary_closing


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def red_mask(image):
    a=np.asarray(image.convert('RGB').resize((540,960)),dtype=float)
    r,g,b=a[:,:,0],a[:,:,1],a[:,:,2]
    mask=(r>75)&(r>1.7*(g+4))&(r>1.55*(b+4))&(g<120)&(b<125)
    mask[:200]=False
    components,n=label(binary_closing(mask,iterations=2))
    if not n:return mask&False
    counts=np.bincount(components.ravel());counts[0]=0
    # Two disjoint sleeve/body components can be separated by black outlines.
    selected=np.flatnonzero(counts>=max(10,.035*counts.max()))
    return np.isin(components,selected)


def measure(mask):
    y,x=np.nonzero(mask)
    if not len(x):return None
    return dict(pixels=int(len(x)),bbox=[int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)],
                centroid=[float(x.mean()),float(y.mean())])


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--records',required=True)
    ap.add_argument('--reference',required=True);ap.add_argument('--output',required=True)
    ap.add_argument('--label',default='NATIVE CANDIDATE — NOT YET APPROVED')
    a=ap.parse_args();rows=json.loads(Path(a.records).read_text())
    out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
    fontfile='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    font=ImageFont.truetype(fontfile,21);small=ImageFont.truetype(fontfile,16)
    measurements=[]
    for offset in range(0,len(rows),4):
        subset=rows[offset:offset+4]
        board=Image.new('RGB',(1120,1080),(21,29,39));d=ImageDraw.Draw(board)
        d.text((16,12),a.label,fill='white',font=font)
        for k,row in enumerate(subset):
            f=int(row['frame']);src=Path(a.reference)/f'F{f:04d}.jpg';native=Path(row['path'])
            im0=Image.open(src).convert('RGB');im1=Image.open(native).convert('RGB')
            x=(k%2)*560;y=50+(k//2)*512
            d.text((x+10,y),f"{row.get('scene','')} / F{f:04d}   ORIGINAL           NATIVE",fill=(245,210,132),font=small)
            for j,im in enumerate((im0,im1)):
                board.paste(im.resize((270,480)),(x+5+280*j,y+27))
            ma,mb=red_mask(im0),red_mask(im1);aa,bb=measure(ma),measure(mb)
            union=np.logical_or(ma,mb).sum();intersection=np.logical_and(ma,mb).sum()
            measurements.append(dict(scene=row.get('scene'),frame=f,source_sha256=sha(src),native_sha256=sha(native),
                source_red=aa,native_red=bb,red_iou=float(intersection/union) if union else None,
                centroid_error_px=float(np.linalg.norm(np.array(aa['centroid'])-bb['centroid'])) if aa and bb else None,
                interpretation='Color-mask placement diagnostic only; manual silhouette/contact/art review required',
                visual_gate='NOT_REVIEWED'))
        board.save(out/f'COMPARE_{offset//4+1:02d}.jpg',quality=95)
    (out/'measurements.json').write_text(json.dumps(measurements,indent=2)+'\n')
    print(json.dumps(dict(frames=len(rows),boards=(len(rows)+3)//4,output=str(out))))

if __name__=='__main__':main()
