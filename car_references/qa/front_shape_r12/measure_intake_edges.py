"""Reproduce the locked appearance probes with authorized source/native PNGs.

This measures visible black/red boundaries, not physical vertex identity.
Input pixels are never copied into the output or used in production.
"""
from pathlib import Path
import argparse
import hashlib
import json

import numpy as np
from PIL import Image


def measure(frame, kind, path):
    image = Image.open(path).convert('RGB')
    if image.size not in ((1080, 1920), (720, 1280)):
        raise ValueError('Unexpected source/native dimensions')
    if kind == 'source' and image.size != (1080, 1920):
        raise ValueError('Source measurement requires full-resolution frame')
    rgb = np.asarray(image.resize((1080, 1920), Image.Resampling.LANCZOS), float)
    rows = []
    for x in ([380, 400, 420] if frame == 181 else [220, 240, 260]):
        red = rgb[:, x-2:x+3, 0].mean(1)
        gradient = np.diff(np.convolve(red, np.ones(3)/3, 'same'))
        a, b = ((1210, 1234) if frame == 181 else
                ((1210, 1260) if kind == 'source' else (1180, 1245)))
        c, d = ((1260, 1298) if frame == 181 else (1250, 1320))
        upper = a+int(np.argmin(gradient[a:b]))
        lower = c+int(np.argmax(gradient[c:d]))
        rows.append({'x': x, 'upper_red_gradient_y': upper+.5,
                     'lower_red_gradient_y': lower+.5, 'height': lower-upper,
                     'gradients': [float(gradient[upper]), float(gradient[lower])]})
    return {'frame': frame, 'kind': kind,
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'rows': rows}


def main():
    parser = argparse.ArgumentParser()
    for frame in (181, 290):
        parser.add_argument(f'--source{frame}', type=Path, required=True)
        parser.add_argument(f'--native{frame}', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    locked = json.loads(Path(__file__).with_name('SOURCE_OBSERVATIONS.json').read_text())
    expected = {(row['frame'], row['kind']): row
                for row in locked['aperture_edge_probe']['rows']}
    result = []
    for frame in (181, 290):
        for kind, arg in (('source', 'source'), ('actual', 'native')):
            row = measure(frame, kind, getattr(args, f'{arg}{frame}'))
            if row['sha256'] != expected[frame, kind]['sha256']:
                raise ValueError('PNG does not match the locked evidence hash')
            if row['rows'] != expected[frame, kind]['rows']:
                raise ValueError('Locked appearance measurements did not reproduce')
            result.append(row)
    args.output.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({'probes': 12, 'locked_measurements_reproduced': True,
                      'not_a_physical_vertex_fit': True}))


if __name__ == '__main__':
    main()
