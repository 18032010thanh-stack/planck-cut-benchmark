"""Create clearly labelled three-way reference / V1 / V2 comparison panels."""
from pathlib import Path
import argparse,hashlib,json
from PIL import Image,ImageDraw,ImageFont

BASE=Path(__file__).resolve().parent

def locate(folder,frame):
    root=Path(folder)
    for name in (f'frame_{frame:04d}.png',f'reference_{frame:04d}.png'):
        direct=root/name
        if direct.is_file():return direct
    hits=[path for path in root.rglob(f'frame_{frame:04d}.png')
          if not {'hero_plates','warehouse_plates'}.intersection(path.relative_to(root).parts)]
    if not hits:hits=list(root.rglob(f'reference_{frame:04d}.png'))
    if not hits:raise FileNotFoundError(f'{folder}: frame{frame}')
    if len(hits)!=1:
        raise ValueError(f'Ambiguous frame{frame}: choose one verified revision directory, not the newest file: '+', '.join(map(str,hits)))
    return hits[0]

def main():
    p=argparse.ArgumentParser();p.add_argument('--reference',required=True);p.add_argument('--v1',required=True);p.add_argument('--v2',required=True)
    p.add_argument('--frames',required=True);p.add_argument('--output',required=True);p.add_argument('--label',default='GRAPHICS REVIEW · ACTUAL BLENDER OUTPUT')
    a=p.parse_args();frames=[int(v)for v in a.frames.split(',')];out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True)
    tile_w=432;tile_h=768;gap=16;hdr=58;foot=40
    im=Image.new('RGB',(3*tile_w+4*gap,len(frames)*(tile_h+hdr+foot)+gap),(15,21,31));d=ImageDraw.Draw(im)
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',23)
    small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
    origins=[]
    for row,frame in enumerate(frames):
        y=gap+row*(tile_h+hdr+foot)
        for col,(folder,label) in enumerate([(a.reference,'VIDEO THAM CHIẾU'),(a.v1,'V1 · HYBRID'),(a.v2,'V2 · FREE ASSET')]):
            x=gap+col*(tile_w+gap);path=locate(folder,frame);pic=Image.open(path).convert('RGB').resize((tile_w,tile_h),Image.Resampling.LANCZOS)
            d.text((x,y),label,fill=(244,246,250),font=font)
            d.text((x,y+29),f'{(frame-1)/24:.3f} s · frame {frame:03d}',fill=(157,174,197),font=small)
            im.paste(pic,(x,y+hdr));origins.append({'frame':frame,'time_seconds':(frame-1)/24,'panel':label,'source':str(path.resolve()),
                'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'original_size':list(Image.open(path).size)})
        d.text((gap,y+hdr+tile_h+9),a.label,fill=(157,174,197),font=small)
    im.save(out,quality=92)
    out.with_suffix('.sources.json').write_text(json.dumps(origins,indent=2,ensure_ascii=False))
    print(str(out.resolve()))

if __name__=='__main__':main()
