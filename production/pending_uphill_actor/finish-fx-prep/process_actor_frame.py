"""Inactive actor-film finisher; run only after native GitHub actor rendering.

Reuse existing finishing helpers without changing the frozen environment.
The four native impact cels arrive after threshold/inversion and before text.
This module does not render, load a scene, or approve any actor or FX result.
"""
import json
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps, PngImagePlugin
from uphill.finish import (COUNT, SIZE, CUES_PATH, centered, cues,
                           curb_vignette, radial_blur, sha)

SCHEMA = 'uphill.native-actor-finish/v1'
FX_STAGE = 'after_threshold_invert_before_typography'


def process_actor_frame(native_png, output_png, frame, *, native_fx=None):
    """Finish once; native_fx pins path, sha256, receipt_path, receipt_sha256."""
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('Production finishing is authorized on GitHub only')
    if type(frame) is not int or not 1 <= frame <= COUNT:
        raise ValueError('Frame must be in the exact454-frame film')
    source, destination = Path(native_png), Path(output_png)
    if source.resolve() == destination.resolve() or destination.exists():
        raise ValueError('A new output path is required')
    with Image.open(source) as opened:
        if opened.size != SIZE or opened.format != 'PNG':
            raise ValueError('Expected a native1080x1920 PNG')
        if opened.info.get('uphill_finish_schema') or opened.info.get('uphill_actor_finish_schema'):
            raise ValueError('The picture is already finished')
        if opened.mode == 'RGBA' and opened.getchannel('A').getextrema() != (255, 255):
            raise ValueError('The combined native picture must be opaque')
        picture = opened.convert('RGB')
    stages = ['native_actor_environment_picture']
    if 124 <= frame <= 143:
        picture = curb_vignette(picture)
        stages.append('curb_vignette')
    if 288 <= frame <= 335:
        picture = radial_blur(picture, frame)
        stages.append('whole_picture_radial_blur')
    impact_frame = frame in (394, 395, 396, 397)
    if impact_frame:
        picture = ImageOps.grayscale(picture).point(lambda p: 255 if p >= 128 else 0)
        stages.append('threshold')
        if frame in (395, 396):
            picture = ImageOps.invert(picture)
            stages.append('invert_picture_once')
        picture = picture.convert('RGB')
    if bool(native_fx) != impact_frame:
        raise ValueError('Exactly F394-F397 require their own native impact exposure')
    fx_record = None
    if native_fx:
        fx_path, receipt_path = Path(native_fx['path']), Path(native_fx['receipt_path'])
        if sha(fx_path) != native_fx['sha256'] or sha(receipt_path) != native_fx['receipt_sha256']:
            raise ValueError('Native impact layer/receipt bytes differ')
        receipt = json.loads(receipt_path.read_text())
        if (receipt.get('schema') != 'uphill.native-impact-fx/v1'
                or receipt.get('frame') != frame
                or receipt.get('png_sha256') != native_fx['sha256']
                or receipt.get('source_commit') != os.environ['GITHUB_SHA']
                or str(receipt.get('run_id')) != os.environ['GITHUB_RUN_ID']):
            raise ValueError('Impact layer is not the exact current native exposure')
        with Image.open(fx_path) as graphic:
            if graphic.format != 'PNG' or graphic.mode != 'RGBA' or graphic.size != SIZE:
                raise ValueError('Impact layer must be a native full-size RGBA PNG')
            picture = Image.alpha_composite(picture.convert('RGBA'), graphic).convert('RGB')
        fx_record = dict(frame=frame, file=fx_path.name, sha256=native_fx['sha256'],
                         producer_receipt=receipt_path.name,
                         producer_receipt_sha256=native_fx['receipt_sha256'], stage=FX_STAGE)
        stages.append('native_impact_rgba_after_polarity')
    draw = ImageDraw.Draw(picture)
    draw.rounded_rectangle((226, 243, 854, 412), radius=12, fill=(255, 255, 0))
    centered(draw, 'FIRST TIME DRIVING', 285, 'title', 69, 'black', max_width=602)
    centered(draw, 'MANUAL UPHILL:', 361, 'title', 69, 'black', max_width=602)
    for cue in cues():
        if cue['start_frame'] <= frame <= cue['end_frame']:
            for line in cue['lines']:
                centered(draw, line['text'], line['center_y'],
                         'ja' if line['language'] == 'ja' else 'subtitle',
                         line.get('font_size', 52), 'white', 5)
    stages.append('sharp_title_and_subtitles')
    raw_sha = sha(source)
    metadata = PngImagePlugin.PngInfo()
    for key, value in {'uphill_actor_finish_schema': SCHEMA, 'frame': str(frame),
                       'actor_free': 'false', 'native_sha256': raw_sha,
                       'cue_sha256': sha(CUES_PATH), 'finish_applied_count': '1',
                       'native_fx_sha256': fx_record['sha256'] if fx_record else ''}.items():
        metadata.add_text(key, value)
    destination.parent.mkdir(parents=True, exist_ok=True)
    picture.save(destination, pnginfo=metadata)
    return dict(schema=SCHEMA, count=1, raw_sha256=raw_sha,
                finished_sha256=sha(destination), fx=fx_record, stage_order=stages)
