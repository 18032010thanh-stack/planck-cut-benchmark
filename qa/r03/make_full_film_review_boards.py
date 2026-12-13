"""Produce labelled, exact-frame private QA boards and own-render evidence.

Only review boards include reference pixels. The actual-only contact sheet is
safe to keep with the project's own render evidence. No Blender render occurs.
"""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FONT = Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def extract(video, frames, folder):
    folder.mkdir(parents=True, exist_ok=True)
    expression = '+'.join(f'eq(n\\,{frame-1})' for frame in frames)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(video), '-vf',
                    'select='+expression+',scale=270:480:flags=lanczos',
                    '-vsync', '0', str(folder/'sample_%03d.png')], check=True)
    images = sorted(folder.glob('sample_*.png'))
    if len(images) != len(frames):
        raise ValueError('Missing selected source/video frame')
    return dict(zip(frames, images))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if sha(args.reference) != json.loads((ROOT/'shared/source_identity.json').read_text())['source_sha256']:
        raise ValueError('Wrong original video')
    shots = json.loads((ROOT/'shared/reference_spec.json').read_text())['shots']
    if [f for s in shots for f in range(s['start'],s['end']+1)] != list(range(1,600)):
        raise ValueError('Shot schedule must cover all599 pictures')
    anchors = {str(s.get('id',f'S{i+1:02d}')): sorted({s['start'],(s['start']+s['end'])//2,s['end']})
               for i,s in enumerate(shots)}
    selected = sorted({f for values in anchors.values() for f in values})
    args.output.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype(str(FONT),18)
    small = ImageFont.truetype(str(FONT),15)
    records=[]
    with tempfile.TemporaryDirectory(prefix='frames_',dir=args.output) as temp:
        ref = extract(args.reference, selected, Path(temp)/'reference')
        actual = extract(args.candidate, selected, Path(temp)/'actual')
        overview = Image.new('RGB',(1080,6*520),(20,25,33))
        od = ImageDraw.Draw(overview)
        for index,(shot,frames) in enumerate(anchors.items()):
            board = Image.new('RGB',(len(frames)*540,528),(20,25,33));draw=ImageDraw.Draw(board)
            for column,frame in enumerate(frames):
                x=540*column
                draw.text((x+8,3),f'{shot} F{frame:04d} {(frame-1)/24:.6f}s',font=font,fill='white')
                draw.text((x+8,26),'REFERENCE',font=small,fill='#bac3ce')
                draw.text((x+278,26),'ACTUAL V2',font=small,fill='#bac3ce')
                board.paste(Image.open(ref[frame]).convert('RGB'),(x,48))
                board.paste(Image.open(actual[frame]).convert('RGB'),(x+270,48))
            target=args.output/f'{shot}_SOURCE_VS_V2.jpg';board.save(target,quality=94,subsampling=0)
            mid=frames[len(frames)//2];ox=(index%4)*270;oy=(index//4)*520
            od.text((ox+8,oy+4),f'{shot} F{mid:04d}',font=font,fill='white')
            overview.paste(Image.open(actual[mid]).convert('RGB'),(ox,oy+40))
            records.append({'shot':shot,'frames':frames,'times':[(f-1)/24 for f in frames],
                            'path':target.name,'sha256':sha(target),'reference_pixels':True,
                            'classification':'PRIVATE_COMPARISON_NOT_PRODUCTION_INPUT'})
        sheet=args.output/'ACTUAL_23_SCENE_CONTACT_SHEET.jpg';overview.save(sheet,quality=94,subsampling=0)
    receipt={'candidate_sha256':sha(args.candidate),'reference_sha256':sha(args.reference),
             'frame_mapping':'F is decoded zero-based indexF-1 at(F-1)/24seconds',
             'downsampled_review_tile_size':[270,480], 'interpolation':False,
             'total_scenes':len(shots),'anchor_frame_count':len(selected),
             'boards':records,'actual_only_sheet':{'path':sheet.name,'sha256':sha(sheet),
                                                   'reference_pixels':False},
             'note':'These exact-time scene anchors support full-video review, not a claim of inspecting every frame in still form.',
             'tool_sha256':sha(Path(__file__))}
    (args.output/'REVIEW_BOARDS_MANIFEST.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({'scenes':len(shots),'anchors':len(selected),'directory':str(args.output.resolve())}))


if __name__=='__main__':main()
