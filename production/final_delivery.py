"""Private final-delivery comparisons, after review of the native GitHub film.

Reference media stays local. This does not render a Blender scene or serve as
an inspection substitute: the images produced here are the requested final
comparison sheet. The delivery ZIP contains only MP4s and that large sheet.
"""
from pathlib import Path
import argparse
import hashlib
import io
import json
import shutil
import subprocess
import zipfile

from PIL import Image, ImageDraw, ImageFont

FONT = Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')


def run(args):
    return subprocess.check_output(args, stderr=subprocess.PIPE)


def probe(path, frames):
    data = json.loads(run(['ffprobe', '-v', 'error', '-select_streams', 'v:0',
        '-count_frames', '-show_entries', 'stream=width,height,r_frame_rate,nb_read_frames',
        '-of', 'json', str(path)]))['streams'][0]
    if (int(data['nb_read_frames']), data['r_frame_rate'], data['width'], data['height']) != (frames, '24/1', 1080, 1920):
        raise ValueError('Expected the exact 1080x1920,24fps source/native frame range')
    return data


def frame_image(path, frame):
    data = run(['ffmpeg', '-v', 'error', '-i', str(path), '-vf',
        f'select=eq(n\\,{frame-1}),scale=540:960', '-frames:v', '1',
        '-f', 'image2pipe', '-c:v', 'png', '-threads', '1', '-'])
    return Image.open(io.BytesIO(data)).convert('RGB')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--native-sha256', required=True)
    parser.add_argument('--frames', type=int, choices=(454, 599), required=True)
    parser.add_argument('--name', choices=('DREAM_HOUSE', 'UPHILL'), required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    for path in (args.native, args.reference):
        probe(path, args.frames)
    if hashlib.sha256(args.native.read_bytes()).hexdigest() != args.native_sha256:
        raise ValueError('The native movie differs from the reviewed bytes')
    if args.output.exists():
        raise ValueError('Use a fresh delivery folder')
    args.output.mkdir(parents=True)
    native = args.output / (args.name + '_FINAL.mp4')
    comparison = args.output / (args.name + '_COMPARISON.mp4')
    sheet_path = args.output / (args.name + '_COMPARISON_SHEET.jpg')
    shutil.copyfile(args.native, native)
    filters = []
    for i, label in enumerate(('REFERENCE', 'BLENDER / GITHUB')):
        filters.append(f'[{i}:v]trim=end_frame={args.frames},setpts=PTS-STARTPTS,'
            f'scale=540:960,pad=540:1012:0:52:color=0x131722,'
            f'drawtext=fontfile={FONT}:text={label}:fontcolor=white:fontsize=23:'
            f'x=(w-text_w)/2:y=14[v{i}]')
    filters.append('[v0][v1]hstack=inputs=2[out]')
    run(['ffmpeg', '-v', 'error', '-i', str(args.reference), '-i', str(native),
        '-filter_complex', ';'.join(filters), '-map', '[out]', '-map', '1:a?',
        '-frames:v', str(args.frames), '-r', '24', '-c:v', 'libx264', '-preset', 'medium',
        '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart',
        str(comparison)])
    keys = ([1, 70, 160, 185, 281, 303, 395, 589] if args.frames == 599
            else [1, 43, 100, 246, 336, 361, 396, 435])
    sheet = Image.new('RGB', (2160, 4096), '#131722')
    draw = ImageDraw.Draw(sheet)
    title_font = ImageFont.truetype(str(FONT), 25)
    small_font = ImageFont.truetype(str(FONT), 20)
    for index, f in enumerate(keys):
        x, y = (index % 2)*1080, (index // 2)*1024
        draw.text((x+18, y+7), f'{args.name.replace("_", " ")}  F{f:04d}  {(f-1)/24:.3f}s', font=title_font, fill='white')
        draw.text((x+18, y+36), 'REFERENCE', font=small_font, fill='#bcc8d9')
        draw.text((x+558, y+36), 'BLENDER / GITHUB', font=small_font, fill='#bcc8d9')
        sheet.paste(frame_image(args.reference, f), (x, y+64))
        sheet.paste(frame_image(native, f), (x+540, y+64))
    sheet.save(sheet_path, quality=95, subsampling=0)
    archive = args.output / (args.name + '_VIDEO_PACKAGE.zip')
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_STORED) as z:
        for path in (native, comparison, sheet_path):
            z.write(path, path.name)
    print(json.dumps({'native_sha256':args.native_sha256, 'delivery_zip':str(archive.resolve()),
        'bytes':archive.stat().st_size, 'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
        'members':[native.name, comparison.name, sheet_path.name]}))


if __name__ == '__main__':
    main()
