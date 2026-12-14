"""Inactive actor-pass handoff: numeric compositor and fail-closed input gate.

No renderer, scene loader, actor importer, artifact downloader or active request.
The future worker must verify producer receipts before calling compose_png().
"""
import ast
import hashlib
import json
import os
from pathlib import Path
import zipfile

import numpy as np
from PIL import Image, PngImagePlugin

from uphill.finish import SIZE, process_frame, sha

ENVIRONMENT = {
    'zip_sha256': '05fcb13c126c7436a91a96b9894a71e32a55c6f96c821669f880424b37d0250a',
    'content_sha256': '1093189163629a0402263333b3c067012ff7103a67134da93172287172204c8c',
    'scene_sha256': '483ba6bb60ebdbd0cedd70cd6acb8b43db636df2faca803a3596030d8b4e59c9',
    'timeline_sha256': '4354121c1211db8d55ba1a56277b97f28e0262c324165987ce64789e57c2427f',
}
ACTOR_COLOR = {'view_transform': 'Standard', 'look': 'Medium High Contrast',
               'exposure': 0, 'gamma': 1, 'encoding': 'sRGB', 'alpha': 'STRAIGHT'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pinned_file(pin, label):
    require(isinstance(pin, dict) and isinstance(pin.get('path'), str)
            and isinstance(pin.get('sha256'), str), 'Missing '+label+' file/hash')
    path = Path(pin['path'])
    require(path.is_file() and not path.is_symlink() and sha(path) == pin['sha256'],
            'Missing or changed '+label)
    return path


def validate_ready_inputs(request, frame):
    """Check supplied files only; never load/bind an actor or a Blender scene."""
    require(request.get('schema') == 'uphill.native-actor-pass-proposal/v1'
            and request.get('authorized') is True and request.get('status') == 'READY_FOR_CANARY',
            'Inactive actor preparation; both Master gates and actor authoring are required')
    require(type(frame) is int and 1 <= frame <= 454 and frame in request['frames'],
            'Frame is outside the explicit request')
    environment = pinned_file(request.get('environment_master'), 'frozen environment')
    require(sha(environment) == ENVIRONMENT['zip_sha256'], 'This proposal uses the exact E09 Master')
    with zipfile.ZipFile(environment) as z:
        manifest = json.loads(z.read('MANIFEST.json'))
        require(manifest['status'] == 'FROZEN_AFTER_ACTUAL_FILM_REVIEW' and manifest['actor_free'] is True
                and manifest['content_sha256'] == ENVIRONMENT['content_sha256'], 'Environment is not frozen')
        for name, key in [('ENVIRONMENT_MASTER.blend', 'scene_sha256'),
                          ('INTERACTION_TIMELINE.json', 'timeline_sha256')]:
            require(hashlib.sha256(z.read(name)).hexdigest() == ENVIRONMENT[key], 'Environment member changed')
    dream = request.get('dream_master')
    dream_path = pinned_file(dream, 'future frozen Dream Character/Motion Master')
    with zipfile.ZipFile(dream_path) as z:
        data = z.read('MASTER_MANIFEST.json')
        master = json.loads(data)
        require(hashlib.sha256(data).hexdigest() == dream.get('manifest_sha256')
                and master['schema'] == 'pip.character-master-manifest/v1'
                and master['status'] == 'FROZEN_VERIFIED_BOUNDED', 'Dream Master is missing or not frozen')
    author = request.get('actor_authoring')
    author_path = pinned_file(author, 'actual actor-authoring module')
    require(author.get('entrypoint') == 'author_frame' and author.get('api') == 'uphill.actor-frame-author/v1',
            'Actual author module must implement the proposed per-frame API')
    require(any(isinstance(n, ast.FunctionDef) and n.name == 'author_frame'
                for n in ast.parse(author_path.read_text()).body), 'Actual author_frame function is missing')
    require(request.get('actor_color') == ACTOR_COLOR, 'Unapproved actor color/alpha interpretation')
    matches = [d for d in request['optical_decisions'] if frame in d['frames']]
    require(len(matches) == 1 and matches[0]['mode'] == 'NO_GLASS_OR_VOLUME_OVERLAP'
            and matches[0]['status'] == 'APPROVED_FOR_CANARY',
            'Glass/volume handling is unsupported without a frame-scoped decision')
    pinned_file(matches[0].get('evidence'), 'actual scoped optical decision')
    return {'environment': dict(ENVIRONMENT), 'dream_master_sha256': sha(dream_path),
            'actor_module_sha256': author['sha256'], 'optical_evidence_sha256': matches[0]['evidence']['sha256']}


def over_srgb(background, actor):
    """RGB8 + straight RGBA8, in linearized display sRGB; no view transform."""
    bg, fg = np.asarray(background), np.asarray(actor)
    require(bg.dtype == fg.dtype == np.uint8 and bg.ndim == fg.ndim == 3
            and bg.shape[2] == 3 and fg.shape == (*bg.shape[:2], 4), 'Need matching RGB8 and straight RGBA8')
    def linear(values):
        values = values.astype(np.float64)/255.
        return np.where(values <= .04045, values/12.92, ((values+.055)/1.055)**2.4)
    alpha = fg[..., 3:4].astype(np.float64)/255.
    mixed = linear(fg[..., :3])*alpha + linear(bg)*(1-alpha)
    encoded = np.where(mixed <= .0031308, 12.92*mixed, 1.055*mixed**(1/2.4)-.055)
    result = np.clip(np.rint(encoded*255), 0, 255).astype(np.uint8)
    # Preserve the exact display bytes at fully transparent/opaque endpoints.
    result[fg[..., 3] == 0] = bg[fg[..., 3] == 0]
    result[fg[..., 3] == 255] = fg[..., :3][fg[..., 3] == 255]
    return result


def compose_png(request, frame, background, actor, raw_output, finished_output):
    """Future GHA worker helper; producer receipt validation belongs to that worker.

    background/actor are exact file pins. Each also pins its producer receipt.
    This helper does not certify holdout geometry, contacts, or optical clearance.
    """
    require(os.environ.get('GITHUB_ACTIONS') == 'true', 'Native film finishing is GitHub-only')
    gates = validate_ready_inputs(request, frame)
    bg = pinned_file(background, 'raw background PNG')
    fg = pinned_file(actor, 'native actor RGBA PNG')
    bg_receipt = pinned_file(background.get('producer_receipt'), 'background producer receipt')
    fg_receipt = pinned_file(actor.get('producer_receipt'), 'actor producer receipt')
    raw, finished = Path(raw_output), Path(finished_output)
    require(len({p.resolve() for p in (bg, fg, raw, finished)}) == 4
            and not raw.exists() and not finished.exists(), 'Outputs must be distinct, new paths')
    with Image.open(bg) as b, Image.open(fg) as a:
        require(b.format == a.format == 'PNG' and b.size == a.size == SIZE
                and b.mode in ('RGB', 'RGBA') and a.mode == 'RGBA', 'Expected native full-size PNG passes')
        require(not b.info.get('uphill_finish_schema') and not a.info.get('uphill_finish_schema'),
                'Cannot merge already-finished PNGs')
        require(not b.info.get('uphill_actor_composite_schema') and not a.info.get('uphill_actor_composite_schema'),
                'Cannot composite an already-merged picture again')
        if b.mode == 'RGBA':
            require(b.getchannel('A').getextrema() == (255, 255), 'Background must be opaque')
        pixels = over_srgb(np.asarray(b.convert('RGB')), np.asarray(a))
    info = PngImagePlugin.PngInfo()
    info.add_text('uphill_actor_composite_schema', 'uphill.native-actor-composite/v1')
    info.add_text('frame', str(frame))
    raw.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(pixels, 'RGB').save(raw, pnginfo=info)
    process_frame(raw, finished, frame)  # Exactly once, after actor/background merge.
    return {'schema': 'uphill.native-actor-composite/v1', 'actor_free': False,
            'frame': frame, 'visual_status': 'NOT_REVIEWED', 'gates': gates,
            'background_sha256': sha(bg), 'background_receipt_sha256': sha(bg_receipt),
            'actor_sha256': sha(fg), 'actor_receipt_sha256': sha(fg_receipt),
            'actor_color': dict(ACTOR_COLOR),
            'request_sha256': hashlib.sha256(json.dumps(request, sort_keys=True, separators=(',', ':'),
                                                       allow_nan=False).encode()).hexdigest(),
            'compositor_sha256': sha(__file__), 'raw_sha256': sha(raw),
            'finished_sha256': sha(finished), 'finish_applied_count': 1,
            'color_operation': 'linearized_display_sRGB_over_then_sRGB; no AgX transform'}
