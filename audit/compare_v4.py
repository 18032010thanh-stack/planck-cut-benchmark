"""Build exact-frame evidence panels; never generates production scene pixels."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import subprocess
from PIL import Image, ImageDraw, ImageFont


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--render-root', required=True)
    p.add_argument('--reference', required=True)
    p.add_argument('--output', required=True)
    p.add_argument('--commit', required=True)
    p.add_argument('--run', required=True)
    p.add_argument('--frames', default='')
    a = p.parse_args()
    out = Path(a.output); out.mkdir(parents=True, exist_ok=True)
    cache = out / 'reference'; cache.mkdir(exist_ok=True)
    selected = set(map(int, a.frames.split(','))) if a.frames else None
    found = {}
    for f in sorted(Path(a.render_root).rglob('frame_*.png')):
        if {'hero_plates', 'warehouse_plates'}.intersection(f.parts):
            continue
        m = re.fullmatch(r'frame_(\d{4})\.png', f.name)
        if m and (selected is None or int(m[1]) in selected):
            n = int(m[1])
            if n in found and digest(found[n]) != digest(f):
                raise ValueError(f'Ambiguous versions of frame {n}: {found[n]} / {f}')
            found[n] = f
    if not found:
        raise ValueError('No actual render frames found')
    missing = sorted(n for n in found if not (cache / f'frame_{n:04d}.png').exists())
    if missing:
        select = '+'.join(f'eq(n\\,{n-1})' for n in missing)
        subprocess.run(['ffmpeg', '-v', 'error', '-i', a.reference, '-vf',
                        f'select={select},scale=540:960', '-fps_mode', 'passthrough',
                        '-y', str(cache / 'decode_%04d.png')], check=True)
        decoded = sorted(cache.glob('decode_*.png'))
        if len(decoded) != len(missing):
            raise ValueError('Exact reference extraction count differs')
        for n, f in zip(missing, decoded):
            f.rename(cache / f'frame_{n:04d}.png')
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 21)
    small = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 16)
    rows = []
    for n, f in sorted(found.items()):
        ref = cache / f'frame_{n:04d}.png'
        original = Image.open(f).convert('RGB')
        panel = Image.new('RGB', (1128, 1052), (18, 23, 30)); d = ImageDraw.Draw(panel)
        d.text((16, 12), 'REFERENCE / VIDEO GOC', font=font, fill='white')
        d.text((572, 12), 'V2 / BLENDER GITHUB', font=font, fill='white')
        d.text((16, 41), f'F{n:04d} | {(n-1)/24:.3f}s | exact decoded index {n-1}', font=small, fill=(181,196,212))
        d.text((572, 41), f'{original.width} x {original.height} native | {a.commit[:7]}', font=small, fill=(181,196,212))
        panel.paste(Image.open(ref).convert('RGB'), (16, 72))
        panel.paste(original.resize((540,960), Image.Resampling.LANCZOS), (572,72))
        d.text((16, 1034), f'Run {a.run} | raw scene before title, captions and measured post effects', font=small, fill=(181,196,212))
        target = out / f'COMPARE_F{n:04d}.jpg'; panel.save(target, quality=94)
        rows.append({'frame': n, 'time_seconds': (n-1)/24, 'source_decoded_index': n-1,
                     'render_path': str(f.resolve()), 'render_sha256': digest(f),
                     'native_resolution': list(original.size), 'panel': target.name,
                     'panel_sha256': digest(target)})
    manifest = {'reference_sha256': digest(a.reference), 'run_id': a.run,
                'source_commit': a.commit, 'rows': rows,
                'status': 'COMPARISON_EVIDENCE_REQUIRES_DIRECT_VISUAL_REVIEW'}
    (out / 'COMPARISON_MANIFEST.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print(json.dumps({'pairs': len(rows), 'output': str(out.resolve())}))


if __name__ == '__main__':
    main()
