"""Astra offline compositing on GitHub Actions. 1-based. Original excluded from picture graph."""
from pathlib import Path
import base64,subprocess as sp,hashlib,json,sys,os,zipfile,io,shutil,math
from PIL import Image,ImageDraw,ImageFilter,ImageFont,ImageChops
import numpy as np, cairosvg
sys.path.insert(0,'shared')
import ast
# Only non-character typography and impact functions from the frozen project.
for mod,names in [('shared/finish_video.py',('title_overlay','ass_time','write_ass')),('shared/tools/post_effects.py',('flash_filters','_impact'))]:
    source=Path(mod).read_text()
    for fn in ast.walk(ast.parse(source)):
        if isinstance(fn,ast.FunctionDef) and fn.name in names:exec(ast.unparse(fn))
BASE=Path('shared')
from types import SimpleNamespace
from PIL import ImageOps
from cels import draw
RUN=49516213255
REV='b1ad221dba1f4d3d7d00315aea250a3a4cd1bf66'
REPO='repos/18032010thanh-stack/planck-cut-benchmark'
old='60ed1bd5669e7988661d8c84c1b01c6b87a2c29d5c793c4c97281276b5d7e259'
reference='edf32e522b2791bbf5b9ebe9f69cda1f0f50ab259db08e43feaff5dbadce7ac4'
ranges=[[1,9],[10,11],[12,23],[24,35],[36,44],[45,53],[54,68],[69,77],[78,85],[86,101],[102,117],[155,184],[185,193],[194,199],[249,262],[263,271],[272,280],[281,289],[290,298],[299,307],[308,316],[317,325],[326,334],[335,335],[336,344],[345,353],[354,362],[363,366],[367,390],[391,413],[414,432],[433,445],[446,454],[455,463],[464,472],[473,475],[476,484],[485,493],[494,502],[503,505],[506,514],[515,523],[524,531],[582,599]]
spec=json.loads(Path('shared/reference_effects.json').read_text())
root=Path('picture')
delivery=Path('deliver')
for d in [root,delivery,Path('clean'),Path('art'),Path('boards')]:d.mkdir(exist_ok=True)
def digest(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def api(url):return json.loads(sp.check_output(['gh','api',REPO+'/'+url]))
def fetch(i,h):
    z=Path('tmp.zip')
    with z.open('wb') as out:sp.run(['gh','api',REPO+f'/actions/artifacts/{i}/zip'],stdout=out,check=True)
    assert digest(z)==h
    return zipfile.ZipFile(z)
def take_standard():
    with fetch(16671879948,old) as z:
        for n in z.namelist():
            if n in ['PICTURE_MASTER_V2.mp4','DREAM_HOUSE_V2_PREVIEW.mp4','V2/park_plate_0155.png'] or n.startswith('V2/warehouse_plates/') and n.endswith('.png'):z.extract(n)
    assert digest('PICTURE_MASTER_V2.mp4')=='13248aca655387d02478a4d38b1963961268542d7d4aa6bc156a8a9c51ff1683'
    # Only the empty architectural shots S07, S10 and S20-22, before titles/grade.
    sp.run(['ffmpeg','-v','error','-i','PICTURE_MASTER_V2.mp4','-vf', "select='between(n,117,153)+between(n,199,247)+between(n,531,580)'",'-fps_mode','passthrough','-frame_pts','1','clean/base%04d.png'],check=True)
    for f in [*range(118,155),*range(200,249),*range(532,582)]:Path('clean/base%04d.png'%(f-1)).rename('clean/F%04d.png'%f)
    with open('comparison_only.mp4','wb') as fp:
        sp.run(['gh','api','-H','Accept: application/vnd.github.raw+json',REPO+'/git/blobs/8c10d15e53fec5da34e44ab677a6e45fa14b1d4d'],stdout=fp,check=True)
    assert digest('comparison_only.mp4')==reference
def take_native(wanted):
    items=api(f'actions/runs/{RUN}/artifacts?per_page=100')['artifacts']
    seq={};report={}
    for a,b in ranges:
        if not wanted.intersection(range(a,b+1)):continue
        allowed=[x for x in items if x['name'].startswith(f'bg-{a}-{RUN}-') and not x['expired'] and x['workflow_run']['head_sha']==REV and x['workflow_run']['id']==RUN]
        assert allowed,(a,b)
        item=max(allowed,key=lambda x:x['id'])
        with fetch(item['id'],item['digest'].split(':')[1]) as z:
            m=json.loads(z.read(f'map-{a}.json'))
            assert set(map(int,m))==set(range(a,b+1))
            for f,v in m.items():
                assert a<=v<=b
                seq[int(f)]=v
            for v in set(m.values()):z.extract(f'F{v:04}.png','clean')
            for n in z.namelist():
                if n.startswith('ASSET_CREDITS/'):z.extract(n,delivery)
            report[a]=[item['id'],item['digest']]
    (delivery/'provenance.json').write_text(json.dumps(dict(run=RUN,commit=REV,artifacts=report,empty_architecture=16671879948),indent=2))
    return seq
def radial(im,f):
    a=spec['s09_background_radial']
    x,y=a['center_normalized']
    w,h=im.size
    acc=np.zeros((h,w,3),np.float32)
    for z in np.linspace(0,a['zoom_spread_by_frame'][str(f)],a['samples']):
        acc+=np.asarray(im.transform((w,h),Image.Transform.AFFINE,(1-z,0,w*x*z,0,1-z,h*y*z),Image.Resampling.BILINEAR))
    return Image.fromarray(np.rint(acc/a['samples']).astype('uint8'))
def pictures(seq,fs):
    effects=SimpleNamespace()
    effects.size=(1080,1920);effects.spec=spec;effects.impact_cache=None
    cache={}
    for f in fs:
        bg=Image.open('clean/F%04d.png'%seq.get(f,f)).convert('RGB')
        assert bg.size==(1080,1920)
        svg=draw(f).encode()
        key=hashlib.sha256(svg).digest()
        dst=Path('art/F%04d.png'%f)
        if key in cache:os.link(cache[key],dst)
        else:
            cairosvg.svg2png(bytestring=svg,write_to=str(dst))
            cache[key]=dst
        actor=Image.open(dst).convert('RGBA')
        alpha=actor.getchannel('A')
        if 141<=f<=161:
            d=spec['dissolve']
            if f>=155:bg=Image.open(f'V2/warehouse_plates/frame_{f:04}.png').convert('RGB')
            bg=Image.blend(bg,Image.open('V2/park_plate_0155.png').convert('RGB'),d['background_alpha'][str(f)])
            alpha=alpha.point(lambda i:round(i*d['hero_alpha'][str(f)]))
        if 186<=f<=192:
            alpha.save('art/M%04d.png'%f)
            bg=radial(bg,f)
        if 249<=f<=262:
            sh=Image.new('L',bg.size)
            ImageDraw.Draw(sh).ellipse((270,1490 if f<253 else 1570,710,1660 if f<253 else 1760),64)
            bg.paste((22,13,10),(0,0,*bg.size),sh.filter(ImageFilter.GaussianBlur(18)))
        img=Image.composite(actor.convert('RGB'),bg,alpha)
        if 589<=f<=597:img=_impact(effects,img,f)
        img.save(root/f'F{f:04}.png',compress_level=1)
def encode(a,b):
    title_overlay(Path('title.png'))
    write_ass(Path('captions.ass'),json.loads(Path('shared/reference_spec.json').read_text()))
    audio=Path('shared/audio/REFERENCE_AUDIO.m4a')
    assert digest(audio)=='920991e756ad45972bc2e731214ac6e107052752cef38a8fc9be766b1db50202'
    name='Astra_Dream_House' if a==1 and b==599 else f'Astra_{a}_{b}'
    target=delivery/(name+'.mp4')
    filt='[0:v][1:v]overlay=shortest=1,ass=filename=captions.ass:fontsdir=shared/fonts,'+flash_filters(spec)+'[pic]'
    assert len(list(root.glob('F*.png')))==b-a+1
    sp.run(['ffmpeg','-v','error','-framerate','24','-start_number',str(a),'-i','picture/F%04d.png','-loop','1','-framerate','24','-i','title.png','-ss',str((a-1)/24),'-i',str(audio),'-filter_complex',filt,'-map','[pic]','-map','2:a','-c:v','libx264','-crf','15','-preset','fast','-pix_fmt','yuv420p','-c:a','copy','-movflags','+faststart','-shortest',str(target)],check=True)
    probe=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(target)]))['streams']
    v=probe[0];assert (v['width'],v['height'],int(v['nb_frames']),v['r_frame_rate'])==(1080,1920,b-a+1,'24/1') and probe[1]['codec_type']=='audio'
    return target
def compare(target):
    vf=';'.join(f"[{i}:v]scale=540:960,setsar=1,setpts=N/24/TB,drawbox=y=0:h=55:w=iw:color=black@0.65:t=fill,drawtext=text={n}:fontsize=30:fontcolor=white:x=(w-tw)/2:y=10[s{i}]" for i,n in enumerate(['Original','GPT-6 Pro','Astra']))+';[s0][s1][s2]hstack=inputs=3:shortest=1[out]'
    sp.run(['ffmpeg','-v','error','-i','comparison_only.mp4','-i','DREAM_HOUSE_V2_PREVIEW.mp4','-i',str(target),'-filter_complex',vf,'-map','[out]','-map','2:a','-c:v','libx264','-crf','17','-pix_fmt','yuv420p','-c:a','copy','-movflags','+faststart',str(delivery/'Original_Pro_Astra.mp4')],check=True)
def board(fs):
    im=Image.new('RGB',(180*len(fs),320))
    for i,f in enumerate(fs):
        im.paste(Image.open(root/f'F{f:04}.png').resize((180,320)),(i*180,0))
    buf=io.BytesIO();im.save(buf,'JPEG',quality=85)
    data=base64.b64encode(buf.getvalue()).decode()
    for i in range(0,len(data),3500):print(f'BOARD{fs[0]} '+data[i:i+3500])
if __name__=='__main__':
    take_standard()
    fs=list(range(1,600))
    seq=take_native(set(fs))
    pictures(seq,fs)
    master=encode(1,599)
    compare(master)
