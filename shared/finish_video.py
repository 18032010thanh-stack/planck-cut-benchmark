"""Common measured transitions, typography and exact reference-audio mux.

This program never uses reference picture pixels in either candidate video.
The reference file is opened only as the explicitly retained audio source.
"""
from pathlib import Path
import argparse, hashlib, json, math, shutil, subprocess, sys, time
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE/'tools'))
from post_effects import CandidateEffects, flash_filters, stream_frames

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
    # ASS centiseconds must not round an exact24fps boundary into the next picture.
    n=math.floor(t*100+1e-8);cs=n%100;s=(n//100)%60;m=(n//6000)%60;h=n//360000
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
Style: Default,Montserrat,78,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,4,0,5,30,30,20,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    for a,b,text in spec['caption_cues_seconds']:
        head += f'Dialogue: 0,{ass_time(a)},{ass_time(b)},Default,,0,0,0,,{{\\pos(540,1285)}}{text}\n'
    path.write_text(head,encoding='utf8')

def metadata(path):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(path)]))

def verify_audio_timing(reference, output):
    """Compare every copied AAC packet's timing, including priming metadata."""
    records=[]
    stream_keys=('codec_name','sample_rate','channels','time_base','start_pts','duration_ts')
    for path in (reference,output):
        data=json.loads(subprocess.check_output([
            'ffprobe','-v','error','-select_streams','a:0','-show_packets','-show_streams',
            '-show_entries','packet=pts,dts,duration,size,flags,side_data_list:stream='+','.join(stream_keys),
            '-of','json',str(path)]))
        stream=data['streams'][0]
        records.append({'stream':{key:stream.get(key) for key in stream_keys},
                        'packets':data['packets']})
    if records[0]!=records[1]:
        raise ValueError('Copied audio packet timing, priming metadata or sizes differ from the reference')
    record=records[0]
    return {'all_packet_pts_dts_duration_and_sizes_identical':True,
            'priming_side_data_identical':True,'packet_count':len(record['packets']),
            'stream':record['stream'],
            'packet_timing_sha256':hashlib.sha256(json.dumps(record,sort_keys=True,separators=(',',':')).encode()).hexdigest()}

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--picture-master',required=True);p.add_argument('--reference-audio',required=True)
    p.add_argument('--output',required=True);p.add_argument('--variant',choices=['V1','V2'],required=True)
    p.add_argument('--no-captions',action='store_true');p.add_argument('--crf',type=int,default=16)
    p.add_argument('--preview',action='store_true',help='Finish a lower-resolution full-timeline diagnostic preview; never label it final')
    p.add_argument('--hero-plates',help='Directory containing own RGBA frames0141 through0161')
    p.add_argument('--hero-plate',help='Own static RGBA hero0155; reported limitation versus animated sequence')
    p.add_argument('--park-plate',help='Own clean park155 with identical S08 camera')
    p.add_argument('--warehouse-plates',help='Own continuing S07 camera frames0155 through0161')
    p.add_argument('--effects-spec',default=str(BASE/'reference_effects.json'))
    p.add_argument('--depth-passes',help='Verified own Blender Z/ID/roof-scope pass directory for frames200–356')
    p.add_argument('--frame-manifest',help='Assembly frame_manifest.json; required to bind optional depth to the beauty source')
    a=p.parse_args();started=time.monotonic();out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True)
    work=out.parent/(out.stem+'_finish');work.mkdir(exist_ok=True)
    spec=json.loads((BASE/'reference_spec.json').read_text());overlay=work/'title_overlay.png'
    captions=work/'captions.ass';write_ass(captions,spec)
    fontsrc=Path('/usr/share/fonts/truetype/artifacts/montserrat/Montserrat_700Bold.ttf')
    if fontsrc.exists() and not (BASE/'fonts/Montserrat_700Bold.ttf').exists():shutil.copy2(fontsrc,BASE/'fonts/Montserrat_700Bold.ttf')
    master_info=metadata(a.picture_master)
    master_video=next(x for x in master_info['streams'] if x['codec_type']=='video')
    assert int(master_video['nb_frames'])==599, 'Picture master must contain all599 rendered frames'
    width,height=int(master_video['width']),int(master_video['height'])
    if a.preview:
        assert width*16==height*9 and width>=180 and width%2==0 and height%2==0
        assert 'PREVIEW' in out.stem.upper(), 'A diagnostic preview must be labelled PREVIEW in its filename'
    else:
        assert (width,height)==(1080,1920), 'Final delivery requires native1080x1920'
    assert master_video['avg_frame_rate']=='24/1'
    title_overlay(overlay,width,height)
    plate_root=Path(a.picture_master).parent
    hero_sequence=a.hero_plates or (str(plate_root/'hero_plates') if (plate_root/'hero_plates').is_dir() else None)
    hero_static=a.hero_plate or (str(plate_root/'hero_plate_0155.png') if (plate_root/'hero_plate_0155.png').exists() else None)
    park_plate=a.park_plate or str(plate_root/'park_plate_0155.png')
    warehouse_plates=a.warehouse_plates or (str(plate_root/'warehouse_plates') if (plate_root/'warehouse_plates').is_dir() else None)
    effects_spec=json.loads(Path(a.effects_spec).read_text())
    processor=CandidateEffects(width,height,effects_spec,hero_sequence,hero_static,park_plate,warehouse_plates)
    if a.depth_passes:
        if not a.frame_manifest:
            raise ValueError('--depth-passes requires the verified --frame-manifest')
        from depth_composite import DepthComposite
        processor.depth_composite=DepthComposite(a.depth_passes,a.variant,(width,height),a.frame_manifest)
    typographic=work/'picture_with_type.mp4'
    filt=f'[0:v][1:v]overlay=shortest=1'
    if not a.no_captions:filt+=f",ass=filename='{captions.as_posix()}':fontsdir='{(BASE/'fonts').as_posix()}'"
    global_flash=flash_filters(effects_spec)
    if global_flash:filt+=','+global_flash
    filt+='[picture]'
    # Candidate frames are streamed; only the transition and impact span is
    # modified in Python. The native sequence is not expanded to599 PNG files.
    command=['ffmpeg','-v','warning','-f','rawvideo','-pix_fmt','rgb24','-s',f'{width}x{height}','-r','24','-i','pipe:0',
             '-loop','1','-framerate','24','-i',str(overlay),'-filter_complex',filt,'-map','[picture]','-an',
             '-c:v','libx264','-preset','medium','-threads','4','-crf',str(a.crf),'-pix_fmt','yuv420p','-r','24',
             '-frames:v','599','-movflags','+faststart','-y',str(typographic)]
    (work/'encode_command.json').write_text(json.dumps(command,indent=2))
    with open(work/'encode.log','w') as encode_log:
        encoder=subprocess.Popen(command,stdin=subprocess.PIPE,stderr=encode_log)
        try:
            stream_frames(a.picture_master,encoder.stdin,processor)
            encoder.stdin.close()
            if encoder.wait()!=0:raise RuntimeError(f'Finishing encoder failed; see {work}/encode.log')
        finally:
            if encoder.poll() is None:
                encoder.terminate();encoder.wait()
    # Separate mux prevents the video frame limit from truncating the source AAC tail.
    subprocess.run(['ffmpeg','-v','warning','-i',str(typographic),'-i',a.reference_audio,'-map','0:v:0','-map','1:a:0',
                    '-c','copy','-movflags','+faststart','-y',str(out)],check=True)
    info=metadata(out);v=next(x for x in info['streams'] if x['codec_type']=='video');au=next(x for x in info['streams'] if x['codec_type']=='audio')
    assert int(v['nb_frames'])==599
    assert (int(v['width']),int(v['height']))==(width,height)
    assert v['avg_frame_rate']=='24/1'
    assert abs(float(au['duration'])-25.007891)<0.001
    subprocess.run(['ffmpeg','-v','error','-i',str(out),'-f','null','-'],check=True)
    audio_hashes=[]
    for source in [a.reference_audio,str(out)]:
        audio_hashes.append(subprocess.check_output(['ffmpeg','-v','error','-i',source,'-map','0:a:0','-c:a','copy','-f','hash','-hash','sha256','-'],text=True).strip())
    assert audio_hashes[0]==audio_hashes[1], 'AAC packet payload changed'
    audio_timing=verify_audio_timing(a.reference_audio,out)
    receipt={'variant':a.variant,'output':out.name,'sha256':sha(out),'bytes':out.stat().st_size,
             'picture_master_sha256':sha(a.picture_master),'reference_audio_source_sha256':sha(a.reference_audio),
             'audio_packet_hash':audio_hashes[0],'audio_payload_identical_to_supplied_reference':True,
             'audio_timing_verification':audio_timing,
             'picture_frames':599,'fps':24,'resolution':[width,height],
             'deliverable_type':'DIAGNOSTIC_FULL_TIMELINE_PREVIEW' if a.preview else 'NATIVE_RESOLUTION_FINAL_CANDIDATE',
             'video_duration':float(v['duration']),'audio_duration':float(au['duration']),
             'container_duration':float(info['format']['duration']),
             'postproduction':'Own Blender RGBA hero and clean park plates, measured two-stage dissolve, global renovation flash, procedural scene-only impact burst, newly typeset title/captions. No reference picture pixels used.',
             'effects_spec_sha256':sha(a.effects_spec),'effect_plate_provenance':processor.plate_receipt,
             'post_modified_scene_frames':processor.used_frames,
             'global_white_flash_frames':list(map(int,effects_spec['renovation_flash']['alpha'])),
             'effect_limitations':([effects_spec['dissolve']['remaining_difference']] if not warehouse_plates else [])+[effects_spec['impact']['inference']]+([processor.plate_receipt['hero_motion']] if not hero_sequence else []),
             'depth_atmosphere':processor.depth_composite.receipt if processor.depth_composite else None,
             's09_background_radial':processor.radial.receipt if processor.radial else None,
             'depth_compositor_source_sha256':sha(BASE/'tools/depth_composite.py') if processor.depth_composite else None,
             'status':'TECHNICAL_PASS_REQUIRES_VISUAL_QA','elapsed_seconds':time.monotonic()-started,
             'audio_rights':'Supplied reference soundtrack reused for this requested private comparison. No independent commercial rights established.'}
    if processor.depth_composite:
        receipt['postproduction']+=' Warehouse atmosphere uses this variant\'s own native Blender depth/actor-ID/roof-scope passes with exact source binding and a fixed fade; no reference image is sampled.'
    if processor.radial:
        receipt['postproduction']+=' S09 background radial motion uses own native-curve coverage and normalized actor-excluding resampling of own Blender pixels; the actor core is preserved exactly before typography.'
        receipt['effect_limitations'].append('Depth haze and image-space skylight glow approximate atmosphere; they do not simulate shadowed light shafts or multiple volumetric scattering.')
    out.with_suffix('.receipt.json').write_text(json.dumps(receipt,indent=2))
    print(json.dumps(receipt,indent=2))

if __name__=='__main__':main()
