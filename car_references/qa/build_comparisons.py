#!/usr/bin/env python3
"""Private same-frame comparison sheets from source video + native PNGs.

Only assembly/resize/labels are performed. Never use these source pixels in a
production Blender scene. Keep generated comparisons private unless source
redistribution rights are established separately. No quality score is implied.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont


def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def frame_files(folder):
    found={}
    for p in Path(folder).rglob('frame_*.png'):
        match=re.fullmatch(r'frame_(\d{6})\.png',p.name)
        if not match:continue
        frame=int(match.group(1))
        if frame in found and digest(p)!=digest(found[frame]):
            raise ValueError(f'Conflicting native pixels for frame{frame}: {found[frame]} and {p}')
        found[frame]=p
    return found


def metadata(path):
    out=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
        '-show_entries','stream=width,height,r_frame_rate,nb_frames,duration','-of','json',str(path)])
    return json.loads(out)['streams'][0]


def extract_reference(path,frames,destination):
    expression='+'.join('eq(n\\,'+str(frame)+')' for frame in frames)
    subprocess.run(['ffmpeg','-v','error','-i',str(path),'-an','-vf','select='+expression,
        '-fps_mode','passthrough',str(destination/'source_%06d.png')],check=True)
    outputs=sorted(destination.glob('source_*.png'))
    if len(outputs)!=len(frames):raise ValueError('Source decoder did not return the exact requested frame count')
    return dict(zip(frames,outputs))


def build_sheets(reference,native_folder,output,frames,revision,run,commit,tile_width=360,pairs_per_sheet=6):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    meta=metadata(reference)
    if meta['r_frame_rate']!='24/1':raise ValueError('This project requires exact24FPS source indexing')
    if meta['width']*16!=meta['height']*9:raise ValueError('Source aspect is not9:16')
    native=frame_files(native_folder)
    missing=sorted(set(frames)-set(native))
    if missing:raise FileNotFoundError('Missing native frames: '+str(missing))
    width=tile_width;height=width*16//9;gap=18;header=62;footer=28
    font_path='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    font=ImageFont.truetype(font_path,19);small=ImageFont.truetype(font_path,14)
    receipts=[];sheets=[]
    with tempfile.TemporaryDirectory(prefix='private_reference_frames_') as tmp:
        source=extract_reference(reference,frames,Path(tmp))
        for page in range(math.ceil(len(frames)/pairs_per_sheet)):
            selected=frames[page*pairs_per_sheet:(page+1)*pairs_per_sheet]
            columns=min(3,len(selected));rows=math.ceil(len(selected)/columns)
            canvas=Image.new('RGB',(columns*(2*width+gap)+gap,rows*(height+header+gap)+footer+gap),(24,27,32))
            draw=ImageDraw.Draw(canvas)
            for i,frame in enumerate(selected):
                col,row=i%columns,i//columns;x=gap+col*(2*width+gap);y=gap+row*(height+header+gap)
                draw.text((x,y),f'F{frame:04d} | {frame/24:09.6f}s | {revision}',font=font,fill=(244,244,244))
                draw.text((x,y+28),'REFERENCE',font=small,fill=(248,215,72))
                draw.text((x+width,y+28),'BLENDER / NATIVE',font=small,fill=(97,222,182))
                a=Image.open(source[frame]).convert('RGB');b=Image.open(native[frame]).convert('RGB')
                if b.width*16!=b.height*9:raise ValueError(f'Native frame{frame} has incorrect aspect')
                canvas.paste(a.resize((width,height),Image.Resampling.LANCZOS),(x,y+header))
                canvas.paste(b.resize((width,height),Image.Resampling.LANCZOS),(x+width,y+header))
                receipts.append({'frame':frame,'timestamp_seconds':frame/24,'native_sha256':digest(native[frame]),
                                 'source_decoded_png_sha256':digest(source[frame]),'native_dimensions':list(b.size)})
            draw.text((gap,canvas.height-footer),f'Run {run} | commit {commit[:12]} | exact frame pairs; diagnostic, not final approval',font=small,fill=(184,193,206))
            path=output/f'{revision}_COMPARE_{page+1:02d}.jpg';canvas.save(path,quality=94,subsampling=0);sheets.append(path)
    record={'reference_sha256':digest(reference),'source_metadata':meta,'revision':revision,'github_run':str(run),
            'commit':commit,'frame_indices':frames,'frames':receipts,'sheets':[{'name':p.name,'sha256':digest(p)}for p in sheets],
            'transforms':'Only aspect-preserving resize for comparison; no retouching/AI/generation/compositing into native frames',
            'privacy':'Contains private supplied source; do not publish these sheets to public GitHub without distribution rights',
            'status':'EVIDENCE_ASSEMBLY_NOT_QUALITY_ACCEPTANCE'}
    receipt=output/f'{revision}_COMPARISON_RECEIPT.json';receipt.write_text(json.dumps(record,indent=2)+'\n')
    return sheets,receipt


def main():
    p=argparse.ArgumentParser();p.add_argument('--reference',required=True);p.add_argument('--native',required=True)
    p.add_argument('--output',required=True);p.add_argument('--frames',required=True);p.add_argument('--revision',required=True)
    p.add_argument('--run',required=True);p.add_argument('--commit',required=True);p.add_argument('--tile-width',type=int,default=360)
    a=p.parse_args();frames=sorted(set(int(x) for x in a.frames.split(',')))
    sheets,receipt=build_sheets(a.reference,a.native,a.output,frames,a.revision,a.run,a.commit,a.tile_width)
    print(json.dumps({'sheets':[str(p)for p in sheets],'receipt':str(receipt)}))

if __name__=='__main__':main()
