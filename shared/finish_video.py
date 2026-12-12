"""Common, disclosed typography and exact reference-audio mux for the A/B experiment.

This program never uses reference picture pixels in either candidate video.
The reference file is opened only as the explicitly retained audio source.
"""
from pathlib import Path
import argparse, hashlib, json, shutil, subprocess, time
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent

def sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
    return h.hexdigest()

def title_overlay(path,width=1080,height=1920):
    scale=width/1080
    im=Image.new('RGBA',(width,height),(0,0,0,0));d=ImageDraw.Draw(im)
    font=ImageFont.truetype(str(BASE/'fonts/LuckiestGuy-Regular.ttf'),round(64*scale))
    text="GUY’S DREAM HOUSE:"
    bb=d.textbbox((0,0),text,font=font)
    plate_w=round(642*scale);plate_h=round(87*scale)
    x=(width-plate_w)//2;y=round(284*height/1920)
    d.rounded_rectangle((x,y,x+plate_w,y+plate_h),radius=round(9*scale),fill=(255,255,0,255))
    text_im=Image.new('RGBA',(bb[2]-bb[0]+4,bb[3]-bb[1]+4))
    ImageDraw.Draw(text_im).text((2-bb[0],2-bb[1]),text,font=font,fill=(0,0,0,255))
    targetw=plate_w-round(26*scale);targeth=min(round(64*scale),plate_h-round(13*scale))
    ratio=min(targetw/text_im.width,targeth/text_im.height)
    text_im=text_im.resize((round(text_im.width*ratio),round(text_im.height*ratio)),Image.Resampling.LANCZOS)
    im.alpha_composite(text_im,((width-text_im.width)//2,y+(plate_h-text_im.height)//2+round(3*scale)))
    im.save(path)

def ass_time(t):
    n=round(t*100);cs=n%100;s=(n//100)%60;m=(n//6000)%60;h=n//360000
    return f'{h}:{m:02d}:{s:02d}.{cs:02d}'

def write_ass(path,spec):
    head='''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Montserrat,54,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,4,0,5,30,30,20,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    for a,b,text in spec['caption_cues_seconds']:
        head += f'Dialogue: 0,{ass_time(a)},{ass_time(b)},Default,,0,0,0,,{{\\pos(540,1285)}}{text}\n'
    path.write_text(head,encoding='utf8')

def metadata(path):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(path)]))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--picture-master',required=True);p.add_argument('--reference-audio',required=True)
    p.add_argument('--output',required=True);p.add_argument('--variant',choices=['V1','V2'],required=True)
    p.add_argument('--no-captions',action='store_true');p.add_argument('--crf',type=int,default=16)
    a=p.parse_args();started=time.monotonic();out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True)
    work=out.parent/(out.stem+'_finish');work.mkdir(exist_ok=True)
    spec=json.loads((BASE/'reference_spec.json').read_text());overlay=work/'title_overlay.png';title_overlay(overlay)
    captions=work/'captions.ass';write_ass(captions,spec)
    fontsrc=Path('/usr/share/fonts/truetype/artifacts/montserrat/Montserrat_700Bold.ttf')
    if fontsrc.exists() and not (BASE/'fonts/Montserrat_700Bold.ttf').exists():shutil.copy2(fontsrc,BASE/'fonts/Montserrat_700Bold.ttf')
    typographic=work/'picture_with_type.mp4'
    filt=f'[0:v][1:v]overlay=shortest=1'
    if not a.no_captions:filt+=f",ass=filename='{captions.as_posix()}':fontsdir='{(BASE/'fonts').as_posix()}'"
    filt+='[picture]'
    subprocess.run(['ffmpeg','-v','warning','-i',a.picture_master,'-loop','1','-framerate','24','-i',str(overlay),
                    '-filter_complex',filt,'-map','[picture]','-an','-c:v','libx264','-preset','medium','-crf',str(a.crf),
                    '-pix_fmt','yuv420p','-r','24','-frames:v','599','-movflags','+faststart','-y',str(typographic)],check=True)
    # Separate mux prevents the video frame limit from truncating the source AAC tail.
    subprocess.run(['ffmpeg','-v','warning','-i',str(typographic),'-i',a.reference_audio,'-map','0:v:0','-map','1:a:0',
                    '-c','copy','-movflags','+faststart','-y',str(out)],check=True)
    info=metadata(out);v=next(x for x in info['streams'] if x['codec_type']=='video');au=next(x for x in info['streams'] if x['codec_type']=='audio')
    assert int(v['nb_frames'])==599
    assert (int(v['width']),int(v['height']))==(1080,1920)
    assert v['avg_frame_rate']=='24/1'
    assert abs(float(au['duration'])-25.007891)<0.001
    subprocess.run(['ffmpeg','-v','error','-i',str(out),'-f','null','-'],check=True)
    audio_hashes=[]
    for source in [a.reference_audio,str(out)]:
        audio_hashes.append(subprocess.check_output(['ffmpeg','-v','error','-i',source,'-map','0:a:0','-c:a','copy','-f','hash','-hash','sha256','-'],text=True).strip())
    assert audio_hashes[0]==audio_hashes[1], 'AAC packet payload changed'
    receipt={'variant':a.variant,'output':out.name,'sha256':sha(out),'bytes':out.stat().st_size,
             'picture_master_sha256':sha(a.picture_master),'reference_audio_source_sha256':sha(a.reference_audio),
             'audio_packet_hash':audio_hashes[0],'audio_payload_identical_to_supplied_reference':True,
             'picture_frames':599,'fps':24,'resolution':[1080,1920],
             'video_duration':float(v['duration']),'audio_duration':float(au['duration']),
             'container_duration':float(info['format']['duration']),
             'postproduction':'Common newly typeset title and visible captions; no reference picture pixels used.',
             'status':'TECHNICAL_PASS_REQUIRES_VISUAL_QA','elapsed_seconds':time.monotonic()-started,
             'audio_rights':'Supplied reference soundtrack reused for this requested private comparison. No independent commercial rights established.'}
    out.with_suffix('.receipt.json').write_text(json.dumps(receipt,indent=2))
    print(json.dumps(receipt,indent=2))

if __name__=='__main__':main()
