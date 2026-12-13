"""Private QA comparison from the supplied reference and actual GitHub PNG.

This output is a labelled evidence board. It is never an input to Blender,
video composition or character drawing. No image synthesis is involved.
"""
import argparse,json,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

def main():
    p=argparse.ArgumentParser();p.add_argument('--frame',type=int,required=True)
    p.add_argument('--render',required=True);p.add_argument('--reference',required=True)
    p.add_argument('--r02-pair');p.add_argument('--output',required=True);p.add_argument('--run',required=True)
    a=p.parse_args();out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True)
    ref=out.parent/('REFERENCE_F%04d.png'%a.frame)
    if not ref.exists():
        subprocess.run(['ffmpeg','-v','error','-i',a.reference,'-vf',f'select=eq(n\\,{a.frame-1})','-frames:v','1','-y',str(ref)],check=True)
    panels=[('SOURCE',Image.open(ref).convert('RGB'))]
    if a.r02_pair:
        pair=Image.open(a.r02_pair).convert('RGB')
        # Handoff boards have a96px header and16px gutter/border.
        panels.append(('R02',pair.crop((1112,96,2192,2016))))
    render=Image.open(a.render).convert('RGB');assert render.size==(1080,1920)
    panels.append(('R03 / REVIEW CANDIDATE',render))
    board=Image.new('RGB',(540*len(panels),1040),(20,24,29));draw=ImageDraw.Draw(board)
    fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    font=ImageFont.truetype(fontpath,21);small=ImageFont.truetype(fontpath,16)
    for i,(label,picture) in enumerate(panels):
        draw.text((540*i+14,12),label,font=font,fill='white')
        board.paste(picture.resize((540,960),Image.Resampling.LANCZOS),(540*i,48))
    draw.text((14,1015),f'F{a.frame:04d}  |  {(a.frame-1)/24:.6f}s  |  Actual Blender / GitHub {a.run}  |  Native 1080 x 1920',font=small,fill=(210,220,231))
    board.save(out,quality=94,subsampling=0)
    print(json.dumps({'frame':a.frame,'board':str(out),'render':a.render,'reference_used_for_QA_only':True}))

if __name__=='__main__':main()
