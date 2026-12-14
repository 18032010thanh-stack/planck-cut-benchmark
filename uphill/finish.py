"""Finish our native PNGs and assemble their 454-frame film; never reads reference pixels."""
import argparse
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont, ImageOps, PngImagePlugin

ROOT = Path(__file__).resolve().parents[1]
FPS, COUNT, SIZE = 24, 454, (1080, 1920)
SCHEMA = 'uphill.native-finish/v1'
CUES_PATH = Path(__file__).with_name('audio_cues.json')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@lru_cache(maxsize=32)
def font(kind, size):
    if kind == 'ja':
        path = Path(os.environ.get('UPHILL_CJK_FONT', '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'))
        if not path.exists():
            raise RuntimeError('Japanese subtitle requires fonts-noto-cjk or UPHILL_CJK_FONT')
        return ImageFont.truetype(str(path), size, index=0)
    path = ROOT / 'fonts' / ('Lilita.ttf' if kind == 'title' else 'Montserrat.ttf')
    value = ImageFont.truetype(str(path), size)
    if kind != 'title':
        value.set_variation_by_name(b'Bold')
    return value


@lru_cache(maxsize=1)
def cues():
    return json.loads(CUES_PATH.read_text())['cues']


def centered(draw, body, y, kind, size, color, stroke=0, max_width=980):
    face = font(kind, size)
    while draw.textbbox((0, 0), body, font=face, stroke_width=stroke)[2] > max_width:
        size -= 1
        face = font(kind, size)
    draw.text((540, y), body, font=face, anchor='mm', fill=color,
              stroke_width=stroke, stroke_fill='black')


def radial_blur(im, frame):
    """Conservative full-picture zoom blur; source F288/303/319/320/335.

    The source keeps its optical center relatively clear, not an actor mask.
    Fixed extent avoids inventing a pulse/ramp from five sampled frames.
    Native geometry is unchanged; all typography is composited afterward.
    """
    import numpy as np
    cx, cy = ((.50, .48) if frame < 320 else (.54, .47))
    cx, cy = cx * im.width, cy * im.height
    samples, extent = 17, .065
    total = np.asarray(im, dtype=np.float32).copy()
    for sample in range(1, samples):
        inverse = 1.0 / (1.0 + extent * sample / (samples - 1))
        layer = im.transform(im.size, Image.Transform.AFFINE,
                             (inverse, 0, cx * (1 - inverse),
                              0, inverse, cy * (1 - inverse)),
                             resample=Image.Resampling.BILINEAR)
        total += np.asarray(layer, dtype=np.float32)
    return Image.fromarray(np.rint(total / samples).astype(np.uint8))


def curb_vignette(im):
    """U08 source endpoints F124/F143 retain dark top/bottom optical falloff.

    The fixed profile is a visual reconstruction, not measured lens calibration.
    It affects only the rendered picture; title and dialogue stay sharp/bright.
    """
    import numpy as np
    yy=np.arange(im.height,dtype=np.float32)[:,None]/max(1,im.height-1)
    xx=np.arange(im.width,dtype=np.float32)[None,:]/max(1,im.width-1)
    distance=np.abs((yy-.50)/.50)
    t=np.clip((distance-.40)/.60,0.,1.)
    vertical=1.-.86*t*t*(3.-2.*t)
    horizontal=1.-.12*np.abs((xx-.5)/.5)**4
    factor=vertical*horizontal
    values=np.asarray(im,dtype=np.float32)*factor[...,None]
    return Image.fromarray(np.clip(np.rint(values),0,255).astype(np.uint8))


def process_frame(input_png, out_png, frame):
    """Process one native GHA render once. Called directly by uphill.render."""
    if type(frame) is not int or not 1 <= frame <= COUNT:
        raise ValueError('Frame must be an integer from 1 to 454')
    source, destination = Path(input_png), Path(out_png)
    if source.resolve() == destination.resolve():
        raise ValueError('Native input and finished output must differ')
    with Image.open(source) as opened:
        if opened.size != SIZE:
            raise ValueError(f'{source}: expected {SIZE}, got {opened.size}')
        if opened.info.get('uphill_finish_schema'):
            raise ValueError('This PNG is already finished; do not apply overlays twice')
        im = opened.convert('RGB')
    if 124 <= frame <= 143:
        im = curb_vignette(im)
    if 288 <= frame <= 335:
        im = radial_blur(im, frame)
    if frame in (394, 395, 396, 397):
        im = ImageOps.grayscale(im).point(lambda p: 255 if p >= 128 else 0)
        if frame in (395, 396):
            im = ImageOps.invert(im)
        im = im.convert('RGB')
    draw = ImageDraw.Draw(im)
    draw.rounded_rectangle((226, 243, 854, 412), radius=12, fill=(255, 255, 0))
    centered(draw, 'FIRST TIME DRIVING', 285, 'title', 69, 'black', max_width=602)
    centered(draw, 'MANUAL UPHILL:', 361, 'title', 69, 'black', max_width=602)
    for cue in cues():
        if cue['start_frame'] <= frame <= cue['end_frame']:
            for line in cue['lines']:
                centered(draw, line['text'], line['center_y'],
                         'ja' if line['language'] == 'ja' else 'subtitle',
                         line.get('font_size', 52), 'white', 5)
    metadata = PngImagePlugin.PngInfo()
    metadata.add_text('uphill_finish_schema', SCHEMA)
    metadata.add_text('frame', str(frame))
    metadata.add_text('native_sha256', sha(source))
    metadata.add_text('cue_sha256', sha(CUES_PATH))
    destination.parent.mkdir(parents=True, exist_ok=True)
    im.save(destination, pnginfo=metadata)
    return destination


def collect_finished(directory):
    """Require complete matching render receipts; these are evidence, not visual approval."""
    records, reports = {}, []
    for receipt in sorted(directory.rglob('receipt.json')):
        report = json.loads(receipt.read_text())
        if report.get('schema') != 'uphill.native-render/v1':
            continue
        if report.get('technical_status') != 'COMPLETE' or report.get('actor_free') is not True:
            raise ValueError(f'Incomplete or unexpected native receipt: {receipt}')
        reports.append(report)
        for item in report['frames']:
            frame = item['frame']
            if frame in records:
                raise ValueError(f'Duplicate frame {frame}; provide only one production run')
            path = receipt.parent / item['file']
            if path.name != f'F{frame:04d}.png' or not path.is_file():
                raise ValueError(f'Missing canonical finished frame {frame}')
            if sha(path) != item['sha256']:
                raise ValueError(f'Receipt hash mismatch: {path}')
            with Image.open(path) as im:
                if im.size != SIZE or im.info.get('uphill_finish_schema') != SCHEMA:
                    raise ValueError(f'Unexpected size or unfinished PNG: {path}')
                if im.info.get('native_sha256') != item['native_sha256']:
                    raise ValueError(f'Native provenance mismatch: {path}')
            records[frame] = path
    if set(records) != set(range(1, COUNT + 1)):
        missing = sorted(set(range(1, COUNT + 1)) - set(records))
        raise ValueError(f'Need exactly 454 receipted frames. Missing: {missing}')
    for key in ('source_commit', 'request_id', 'run_id'):
        if len({str(r.get(key)) for r in reports}) != 1 or not reports[0].get(key):
            raise ValueError(f'Inconsistent or absent {key}')
    return records, reports


def assemble(frames_dir, output_mp4, audio=None):
    """Assemble already finished GHA frames; effects/text are never applied again."""
    directory, output = Path(frames_dir), Path(output_mp4)
    records, reports = collect_finished(directory)
    output.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg:
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory(prefix='uphill-assemble-') as folder:
        stage = Path(folder)
        for frame, path in records.items():
            (stage / f'F{frame:04d}.png').symlink_to(path.resolve())
        cmd = [ffmpeg, '-hide_banner', '-loglevel', 'warning', '-y', '-framerate', str(FPS),
               '-start_number', '1', '-i', str(stage / 'F%04d.png')]
        if audio:
            cmd += ['-i', str(Path(audio).resolve()), '-map', '0:v:0', '-map', '1:a:0',
                    '-af', f'apad,atrim=duration={COUNT/FPS:.10f}', '-c:a', 'aac', '-b:a', '192k']
        else:
            cmd += ['-an']
        cmd += ['-frames:v', str(COUNT), '-r', str(FPS), '-c:v', 'libx264', '-preset', 'medium',
                '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(output)]
        subprocess.run(cmd, check=True)
    manifest = dict(schema='uphill.assembled/v1', source_commit=reports[0]['source_commit'],
                    request_id=reports[0]['request_id'], run_id=reports[0]['run_id'],
                    frame_count=COUNT, fps=FPS, resolution=list(SIZE), duration_seconds=COUNT/FPS,
                    video_file=output.name, video_sha256=sha(output), actor_free=True,
                    source_reference_pixels_used=False, audio_supplied=bool(audio),
                    audio_sha256=sha(audio) if audio else None, audio_auditioned=False,
                    visual_status='NOT_REVIEWED',
                    frames=[dict(frame=f, sha256=sha(records[f])) for f in range(1, COUNT+1)])
    output.with_suffix('.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('frames_dir', help='Downloaded production artifact directories with receipt.json')
    parser.add_argument('output_mp4')
    parser.add_argument('--audio', help='Optional authorized audio; trimmed/padded to picture length')
    args = parser.parse_args()
    print(assemble(args.frames_dir, args.output_mp4, args.audio))


if __name__ == '__main__':
    main()
