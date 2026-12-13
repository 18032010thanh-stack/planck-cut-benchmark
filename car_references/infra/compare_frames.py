#!/usr/bin/env python3
"""Frame-synchronous evidence board; FFmpeg/Pillow postprocessing, no rendering.

Reference is an external user-provided input, never a production texture.
Optional polygons exclude the reference character area from environment QA.
No image-distance value is presented as a fidelity percentage.
"""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont, ImageOps


def font(size):
    p=Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
    return ImageFont.truetype(str(p),size) if p.exists() else ImageFont.load_default()


def reference_frame(reference, frame, destination):
    subprocess.run(['ffmpeg','-v','error','-i',str(reference),'-vf',
                    f'select=eq(n\\,{frame})','-frames:v','1','-y',str(destination)],check=True)
    return Image.open(destination).convert('RGB')


def exclude_regions(image, polygons):
    image=image.convert('RGBA')
    overlay=Image.new('RGBA',image.size,(0,0,0,0));draw=ImageDraw.Draw(overlay)
    for poly in polygons:
        points=[(int(x*image.width),int(y*image.height)) for x,y in poly]
        draw.polygon(points,fill=(40,55,70,190),outline=(150,190,215,255),width=2)
    return Image.alpha_composite(image,overlay).convert('RGB')


def build_board(reference, rendered, frames, output, fps=24, masks=None, panel_width=720):
    height=round(panel_width*1920/1080);gap=18;header=120;row_label=65
    board=Image.new('RGB',(panel_width*2+gap*3,header+len(frames)*(height+row_label+gap)),(22,25,30))
    draw=ImageDraw.Draw(board)
    draw.text((gap,14),'VIDEO 01 — ENVIRONMENT CANARY / NOT ACCEPTED',font=font(28),fill='white')
    draw.text((gap,56),'Reference, same source frame',font=font(22),fill=(220,220,220))
    draw.text((panel_width+gap*2,56),'Native Blender, GitHub Actions',font=font(22),fill=(220,220,220))
    if masks:draw.text((gap,86),'Shaded regions: character area excluded from environment QA',font=font(18),fill=(160,193,215))
    with tempfile.TemporaryDirectory() as td:
        for row,frame in enumerate(frames):
            ref=reference_frame(reference,frame,Path(td)/f'{frame}.png')
            path=rendered/f'frame_{frame:06d}.png'
            if not path.exists():raise FileNotFoundError(path)
            render=Image.open(path).convert('RGB')
            polygons=(masks or {}).get(str(frame),[])
            if polygons:ref=exclude_regions(ref,polygons)
            y=header+row*(height+row_label+gap)
            draw.text((gap,y),f'F{frame:04d}  |  {frame/fps:.4f} s  |  RENDER IS A CANDIDATE',font=font(22),fill=(235,205,120))
            for col,im in enumerate([ref,render]):
                im=ImageOps.fit(im,(panel_width,height),method=Image.Resampling.LANCZOS)
                board.paste(im,(gap+col*(panel_width+gap),y+row_label))
    output.parent.mkdir(parents=True,exist_ok=True)
    board.save(output,quality=94,subsampling=0)
    return output


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--reference',type=Path,required=True)
    parser.add_argument('--renders',type=Path,required=True)
    parser.add_argument('--frames',required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--masks',type=Path)
    parser.add_argument('--fps',type=float,default=24)
    parser.add_argument('--panel-width',type=int,default=720)
    args=parser.parse_args()
    masks=json.loads(args.masks.read_text()) if args.masks else None
    frames=[int(f) for f in args.frames.split(',')]
    print(build_board(args.reference,args.renders,frames,args.output,args.fps,masks,args.panel_width))


if __name__=='__main__':main()
