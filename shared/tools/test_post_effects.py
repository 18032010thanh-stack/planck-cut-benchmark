"""Small synthetic technical check; these files are NOT Blender recreation evidence."""
from pathlib import Path
import argparse
import json
import subprocess
import time

from PIL import Image, ImageDraw
from post_effects import CandidateEffects, flash_filters, stream_frames, sha256


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    output=Path(args.output);output.mkdir(parents=True,exist_ok=True)
    spec=json.loads((Path(__file__).resolve().parents[1]/'reference_effects.json').read_text())
    w,h=108,192;started=time.monotonic()
    hero_dir=output/'hero_plates';hero_dir.mkdir(exist_ok=True)
    warehouse_dir=output/'warehouse_plates';warehouse_dir.mkdir(exist_ok=True)
    for frame in range(141,162):
        im=Image.new('RGBA',(w,h));ImageDraw.Draw(im).rectangle((40,90,68,180),fill=(200,20,20,255))
        im.save(hero_dir/f'frame_{frame:04d}.png')
    for frame in range(155,162):
        Image.new('RGB',(w,h),(32,64,96)).save(warehouse_dir/f'frame_{frame:04d}.png')
    park=output/'park_plate_0155.png';Image.new('RGB',(w,h),(16,160,32)).save(park)
    source=output/'SYNTHETIC_INPUT_ONLY.mkv'
    command=['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','24','-i','pipe:0',
             '-an','-c:v','ffv1','-pix_fmt','bgr0','-frames:v','599','-y',str(source)]
    proc=subprocess.Popen(command,stdin=subprocess.PIPE)
    raw=Image.new('RGB',(w,h),(32,64,96)).tobytes()
    for _ in range(599):proc.stdin.write(raw)
    proc.stdin.close();assert proc.wait()==0
    processor=CandidateEffects(w,h,spec,hero_dir,None,park,warehouse_dir)
    result=output/'SYNTHETIC_POST_ONLY.mkv'
    # Synthetic black title glyph verifies wash ordering without relying on fonts.
    filt='drawbox=x=4:y=4:w=20:h=8:color=black:t=fill,'+flash_filters(spec)
    proc=subprocess.Popen(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','24','-i','pipe:0',
                           '-vf',filt,'-an','-c:v','ffv1','-pix_fmt','bgr0','-frames:v','599','-y',str(result)],stdin=subprocess.PIPE)
    stream_frames(source,proc.stdin,processor);proc.stdin.close();assert proc.wait()==0
    decoded=subprocess.check_output(['ffmpeg','-v','error','-i',str(result),'-f','rawvideo','-pix_fmt','rgb24','-'])
    stride=w*h*3;assert len(decoded)==599*stride
    def pixel(frame,x,y):
        offset=(frame-1)*stride+(y*w+x)*3;return tuple(decoded[offset:offset+3])
    checks={
        '599_frames':len(decoded)//stride,
        'hero_frame140':pixel(140,54,130),
        'hero_frame141':pixel(141,54,130),
        'hero_frame150':pixel(150,54,130),
        'background_frame151':pixel(151,10,130),
        'background_frame156':pixel(156,10,130),
        'background_frame161':pixel(161,10,130),
        'title_before_flash356':pixel(356,8,8),
        'title_flash360':pixel(360,8,8),
        'whole_frame364_corner':pixel(364,100,180),
        'title_white364':pixel(364,8,8),
        'title_after_flash368':pixel(368,8,8),
        'title_during_impact589':pixel(589,8,8),
        'normal_return598':pixel(598,54,130),
    }
    assert checks['hero_frame140']==(32,64,96)
    assert all(abs(a-b)<=1 for a,b in zip(checks['hero_frame141'],(49,60,88)))
    assert checks['hero_frame150']==(200,20,20)
    assert checks['background_frame151']==(32,64,96)
    assert checks['background_frame156']==(24,112,64)
    assert checks['background_frame161']==(16,160,32)
    assert checks['title_before_flash356']==(0,0,0)
    assert all(abs(x-109)<=2 for x in checks['title_flash360'])
    assert checks['title_white364']==(252,252,252)
    assert checks['whole_frame364_corner']==(252,252,252)
    assert checks['title_after_flash368']==(0,0,0)
    assert checks['title_during_impact589']==(0,0,0)
    assert checks['normal_return598']==(32,64,96)
    for a,b in [(589,590),(592,593),(595,596)]:
        assert decoded[(a-1)*stride:a*stride]==decoded[(b-1)*stride:b*stride]
    receipt={'status':'SYNTHETIC_TECHNICAL_PASS_NOT_VISUAL_QA','checks':checks,
             'source_sha256':sha256(source),'output_sha256':sha256(result),
             'duration_seconds':599/24,'fps':24,'elapsed_seconds':time.monotonic()-started,
             'note':'Generated geometric test plates only, not production V1/V2 asset evidence. Audio identity is separately checked by finish_video.py.'}
    (output/'SYNTHETIC_TEST_RECEIPT.json').write_text(json.dumps(receipt,indent=2))
    print(json.dumps(receipt,indent=2))


if __name__=='__main__':main()
