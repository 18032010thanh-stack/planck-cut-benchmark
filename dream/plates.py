"""Render camera keys for the moving multiplane edit."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

KEYS = [
    [7], [24], [36, 45], [60], [80], [100], [135], [175],
    [194], [220], [255], [265, 283, 299, 318, 332], [343, 366],
    [395], [423], [440, 445], [446, 451, 456, 461, 467, 475],
    [489], [516], [540], [555], [574], [588],
]


def run(group):
    manifest = json.loads(Path('dream/inputs.json').read_text())
    Path('plates').mkdir(exist_ok=True)
    for item, frames in zip(manifest, KEYS, strict=True):
        if item['group'] != group:
            continue
        archive = Path('pack.zip')
        if not archive.exists():
            url = f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/actions/artifacts/{item['artifact_id']}/zip"
            subprocess.run(['curl', '-fsSL', '--retry', '3', '-H',
                            'Authorization: Bearer ' + os.environ['GH_TOKEN'],
                            url, '-o', str(archive)], check=True)
        blend = Path(item['blend_name'])
        with zipfile.ZipFile(archive) as source:
            source.extract(blend.name)
        if hashlib.sha256(blend.read_bytes()).hexdigest() != item['blend_sha256']:
            raise ValueError(blend)
        subprocess.run(['blender', '-b', '-t', '4', '--disable-autoexec', str(blend),
                        '--python-exit-code', '1', '-P', __file__, '--',
                        *map(str, frames)], check=True)


if __name__ == '__main__':
    if '--' in sys.argv:
        import bpy
        scene = bpy.context.scene
        scene.render.resolution_percentage = 75
        scene.cycles.samples = 20
        scene.render.image_settings.color_mode = 'RGB'
        for arg in sys.argv[sys.argv.index('--') + 1:]:
            scene.frame_set(int(arg))
            scene.render.filepath = str(Path('plates', arg + '.png').absolute())
            bpy.ops.render.render(write_still=True)
    else:
        run(sys.argv[1])
