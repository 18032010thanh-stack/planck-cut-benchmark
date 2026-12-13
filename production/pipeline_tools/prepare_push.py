#!/usr/bin/env python3
"""Produce reviewed GitHub Git-tree payloads; does not write remote state."""
import argparse
import base64
import hashlib
import json
import sys
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--root', type=Path, default=Path.cwd())
    p.add_argument('--out', type=Path)
    a = p.parse_args()
    root = a.root.resolve()
    paths = sorted((root / 'production').rglob('*')) + [root / '.github/workflows/planck-fruit.yml']
    text, binary = [], []
    allowed = {'.py', '.json', '.md', '.sh', '.txt', '.ttf', '.otf', '.png', '.jpg', '.jpeg', '.exr', '.hdr', '.blend', '.yml'}
    forbidden_parts = {'__pycache__', 'outputs', 'artifacts', 'reference', 'references', 'upload', '.git'}
    for path in paths:
        if not path.is_file() or any(x in forbidden_parts for x in path.parts):
            continue
        if path.suffix not in allowed:
            continue
        if path.name == 'Montserrat-Variable.ttf':
            continue
        if path.stat().st_size > 40 * 1024 * 1024:
            raise ValueError(f'Review asset before public upload; larger than 40 MiB: {path.name}')
        rel = str(path.relative_to(root))
        raw = path.read_bytes()
        mode = '100755' if path.suffix == '.sh' else '100644'
        if path.suffix in {'.py', '.json', '.md', '.sh', '.txt', '.yml'}:
            text.append({'path': rel, 'mode': mode, 'type': 'blob', 'content': raw.decode('utf-8')})
        else:
            binary.append({'path': rel, 'mode': mode, 'type': 'blob', 'encoding': 'base64',
                           'content': base64.b64encode(raw).decode(), 'sha256': hashlib.sha256(raw).hexdigest()})
    assert any(x['path'] == 'production/render.py' for x in text), 'Scene entry is absent'
    payload = {'texts': text, 'binaries': binary,
               'summary': {'text_files': len(text), 'binary_files': len(binary),
                           'paths': [x['path'] for x in text + binary]}}
    value = json.dumps(payload, ensure_ascii=False)
    if a.out:
        a.out.write_text(value)
        print(json.dumps(payload['summary']))
    else:
        print(value)


if __name__ == '__main__':
    main()
