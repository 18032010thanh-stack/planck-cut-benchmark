"""Reference-timed effects applied only to this project's own rendered pictures.

The reference is never opened here. Parameters are scalar observations stored in
reference_effects.json. The two-stage dissolve requires independently rendered
RGBA actor and clean park plates. No video length is added or removed.
"""
from pathlib import Path
import hashlib
import json
import math
import subprocess

from PIL import Image, ImageDraw, ImageOps
from actor_protected_radial import ActorProtectedRadial


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as source:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def inspect_auxiliary_picture(source, kind):
    """Catch this project's known swapped/background-contaminated passes.

    These red-hoodie/coverage checks supplement direct visual review. They do
    not certify silhouette, facial pose, camera or complete object isolation.
    No reference picture or reference-pixel template is used.
    """
    sample=source.convert('RGBA').resize((90,160),Image.Resampling.BOX)
    pixels=list(sample.getdata());count=len(pixels)
    opaque=sum(a>127 for r,g,b,a in pixels)/count
    red=sum(a>127 and r>90 and r>1.8*(g+1) and r>1.8*(b+1)
            for r,g,b,a in pixels)/count
    result={'opaque_fraction':opaque,'red_hoodie_fraction':red,
            'check':'Project-specific semantic smoke check; direct visual QA remains required'}
    if kind=='hero':
        if not .01<opaque<.80:
            raise ValueError(f'Hero isolation failed: opaque coverage {opaque:.3f}; likely background included')
        if red<.01:
            raise ValueError(f'Hero isolation failed: no substantial red-clothed actor ({red:.3f})')
    elif kind in ('park','warehouse'):
        if red>.03:
            raise ValueError(f'Clean {kind} likely contains the red hero ({red:.3f}); inspect visibility animation')
    else:
        raise ValueError('Unknown auxiliary picture kind')
    return result


class CandidateEffects:
    """Small, bounded-memory processor for 21 transition and nine impact frames."""

    def __init__(self, width, height, spec, hero_plates=None, hero_plate=None,
                 park_plate=None, warehouse_plates=None):
        self.size = (width, height)
        self.spec = spec
        self.outgoing = None
        self.impact_cache = None
        self.used_frames = []
        self.depth_composite = None
        self.plate_receipt = {}
        radial = spec.get('s09_background_radial', {})
        self.radial = ActorProtectedRadial(self.size, radial) if radial.get('enabled') else None
        if self.radial:
            self.plate_receipt['s09_background_radial'] = self.radial.receipt
        self.hero_dir = Path(hero_plates) if hero_plates else None
        self.hero_path = Path(hero_plate) if hero_plate else None
        self.park_path = Path(park_plate) if park_plate else None
        self.warehouse_dir = Path(warehouse_plates) if warehouse_plates else None
        if not self.park_path or not self.park_path.is_file():
            raise ValueError('A Blender-rendered clean park plate is required: --park-plate PATH')
        if self.hero_dir:
            expected = [self.hero_dir / f'frame_{frame:04d}.png' for frame in range(141, 162)]
            absent = [str(path) for path in expected if not path.is_file()]
            if absent:
                raise ValueError('Incomplete animated hero plate sequence: ' + ', '.join(absent))
            self.plate_receipt['hero_sequence'] = [
                {'frame': frame, 'path': str(path), 'sha256': sha256(path)}
                for frame, path in zip(range(141, 162), expected)]
            self.plate_receipt['hero_motion'] = '21 independently rendered RGBA frames'
        elif self.hero_path and self.hero_path.is_file():
            self.plate_receipt['hero_plate'] = {
                'path': str(self.hero_path), 'sha256': sha256(self.hero_path)}
            self.plate_receipt['hero_motion'] = (
                'Static own-render plate; timing matches but subtle source idle motion is not reproduced.')
        else:
            raise ValueError('Blender-rendered hero plates are required: --hero-plates DIR or --hero-plate PATH')
        self.park = self._read(self.park_path, 'RGB')
        self.plate_receipt['park_plate'] = {
            'path': str(self.park_path), 'sha256': sha256(self.park_path),
            'semantic_smoke_check':inspect_auxiliary_picture(self.park,'park')}
        if self.warehouse_dir:
            expected = [self.warehouse_dir / f'frame_{frame:04d}.png' for frame in range(155,162)]
            absent = [str(path) for path in expected if not path.is_file()]
            if absent:raise ValueError('Incomplete warehouse continuation plates: '+', '.join(absent))
            self.plate_receipt['warehouse_sequence'] = [
                {'frame':frame,'path':str(path),'sha256':sha256(path)}
                for frame,path in zip(range(155,162),expected)]
            self.plate_receipt['outgoing_camera'] = 'Own S07 camera continuation155–161'
        else:
            self.plate_receipt['outgoing_camera'] = 'Own frame154 held through161; outgoing camera motion is a documented difference'
        # A static plate is useful for probe comparisons; the sequence is preferred.
        self.static_hero = self._read(self.hero_path, 'RGBA', need_alpha=True) if not self.hero_dir else None

    def _read(self, path, mode, need_alpha=False):
        with Image.open(path) as source:
            if source.size != self.size:
                raise ValueError(f'Plate {path} has {source.size}, expected {self.size}; no implicit resizing is allowed')
            if need_alpha and 'A' not in source.getbands():
                raise ValueError(f'Hero plate {path} does not have an alpha channel')
            result = source.convert(mode)
            if need_alpha:
                extrema = result.getchannel('A').getextrema()
                if extrema[0] > 0 or extrema[1] == 0:
                    raise ValueError(f'Hero plate {path} must contain transparent background and visible actor')
                metrics=inspect_auxiliary_picture(result,'hero')
                self.plate_receipt.setdefault('hero_semantic_smoke_checks',{})[str(path)]=metrics
            return result

    def _hero(self, frame):
        if self.hero_dir:
            return self._read(self.hero_dir / f'frame_{frame:04d}.png', 'RGBA', need_alpha=True)
        return self.static_hero

    def _impact(self, picture, frame):
        params = self.spec['impact']['frames'][str(frame)]
        if params.get('repeat_previous'):
            if self.impact_cache is None:
                raise RuntimeError('Impact repeat has no preceding candidate picture')
            return self.impact_cache.copy()
        # Original shader is unknown. This is an explicitly documented scene-only
        # approximation: binary negative luminance with a vertical exposure bias,
        # plus independently constructed irregular radial wedges. Nothing here
        # samples a reference bitmap or replaces the rendered scene with it.
        gray = ImageOps.grayscale(picture)
        width, height = self.size
        threshold = self.spec['impact']['threshold']
        bias = self.spec['impact']['vertical_bias']
        high = self.spec['impact']['light_value']
        rows = bytearray(width * height)
        gray_bytes = gray.tobytes()
        for y in range(height):
            cutoff = round(threshold + bias * (.5 - y / max(1, height - 1)))
            row = gray_bytes[y * width:(y + 1) * width]
            if params['polarity'] == 'negative':
                lut = bytes(high if value <= cutoff else 0 for value in range(256))
            else:
                lut = bytes(0 if value <= cutoff else high for value in range(256))
            rows[y * width:(y + 1) * width] = row.translate(lut)
        result = Image.frombytes('L', self.size, bytes(rows)).convert('RGB')
        cx, cy = self.spec['impact']['center_normalized']
        cx *= width
        cy *= height
        outer = params['outer_radius_height'] * height
        inner = params['inner_radius_height'] * height
        angles = self.spec['impact']['ray_angles_degrees']
        points = []
        for index, degrees in enumerate(angles):
            angle = math.radians(degrees)
            next_angle = math.radians(angles[(index + 1) % len(angles)] + (360 if index == len(angles) - 1 else 0))
            radius = outer * (1 + .11 * math.sin(index * 2.7))
            points.append((cx + math.cos(angle) * radius, cy + math.sin(angle) * radius))
            angle = (angle + next_angle) / 2
            radius = inner * (1 + .16 * math.cos(index * 1.8))
            points.append((cx + math.cos(angle) * radius, cy + math.sin(angle) * radius))
        value = params['ray_value']
        ImageDraw.Draw(result).polygon(points, fill=(value, value, value))
        self.impact_cache = result.copy()
        return result

    def process(self, picture, frame):
        if picture.size != self.size:
            raise ValueError('Picture size changed within the candidate master')
        if self.radial is not None and self.radial.applies(frame):
            picture = self.radial.process(picture, frame)
            self.used_frames.append(frame)
        if self.depth_composite is not None and self.depth_composite.applies(frame):
            picture = self.depth_composite.process(picture, frame)
            self.used_frames.append(frame)
        if frame == 154:
            self.outgoing = picture.copy()
        if 141 <= frame <= 161:
            background_alpha = self.spec['dissolve']['background_alpha'][str(frame)]
            actor_alpha = self.spec['dissolve']['hero_alpha'][str(frame)]
            if frame >= 155:
                if self.outgoing is None:
                    raise RuntimeError('Warehouse endpoint154 was not supplied')
                background = self._read(self.warehouse_dir / f'frame_{frame:04d}.png','RGB') if self.warehouse_dir else self.outgoing
            else:
                background = picture
            background = Image.blend(background, self.park, background_alpha)
            hero = self._hero(frame).copy()
            if actor_alpha < 1:
                hero.putalpha(hero.getchannel('A').point(lambda v: round(v * actor_alpha)))
            picture = Image.alpha_composite(background.convert('RGBA'), hero).convert('RGB')
            self.used_frames.append(frame)
        if 589 <= frame <= 597:
            picture = self._impact(picture, frame)
            self.used_frames.append(frame)
        return picture


def flash_filters(spec):
    """After typography, wash all pixels, including title/captions, at measured frames."""
    value = spec['renovation_flash']['target_rgb'][0]
    color = f'0x{value:02x}{value:02x}{value:02x}'
    filters = ','.join(
        f"drawbox=x=0:y=0:w=iw:h=ih:color={color}@{alpha:.9f}:t=fill:enable='eq(n,{int(frame)-1})'"
        for frame, alpha in spec['renovation_flash']['alpha'].items() if alpha > 0)
    # The preceding overlay/ASS chain normally supplies YUV420. drawbox blends
    # a shared chroma sample once for each covered luma pixel in that format:
    # a 2/3 white wash nearly removes all colour instead of retaining 1/3.
    # Packed RGB gives each pixel one blend, preserving the measured alpha and
    # pale yellow title/red hoodie. Empty excerpt ranges need no conversion.
    return 'format=rgb24,' + filters if filters else ''


def stream_frames(picture_master, sink, processor, frame_count=599, fps=24):
    """Decode own master, process bounded frames, stream RGB to the final encoder.

    This keeps at most a handful of uncompressed native frames resident. Source
    frame368 is read one frame early for the observed exterior cut under flash367.
    The frame is still emitted at368 as well; total output remains599 frames.
    """
    width, height = processor.size
    frame_bytes = width * height * 3
    decoder = subprocess.Popen([
        'ffmpeg', '-v', 'error', '-i', str(picture_master), '-map', '0:v:0',
        '-an', '-vsync', '0', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
        stdout=subprocess.PIPE)
    cached = None
    try:
        for frame in range(1, frame_count + 1):
            raw = cached if cached is not None else decoder.stdout.read(frame_bytes)
            cached = None
            if len(raw) != frame_bytes:
                raise RuntimeError(f'Candidate decoder ended at frame{frame}, expected{frame_count}')
            if frame == 367 and processor.spec.get('candidate_exterior_cut_fix', {}).get('enabled'):
                cached = decoder.stdout.read(frame_bytes)
                if len(cached) != frame_bytes:
                    raise RuntimeError('Missing candidate exterior frame368')
                raw = cached
            depth = getattr(processor, 'depth_composite', None)
            radial = getattr(processor, 'radial', None)
            if (141 <= frame <= 161 or 589 <= frame <= 597 or
                    (radial is not None and radial.applies(frame)) or
                    (depth is not None and depth.applies(frame))):
                raw = processor.process(Image.frombytes('RGB', (width, height), raw), frame).tobytes()
            sink.write(raw)
        if decoder.stdout.read(1):
            raise RuntimeError('Candidate master contains more than599 frames')
        if decoder.wait() != 0:
            raise RuntimeError('Candidate picture decoder failed')
    finally:
        if decoder.poll() is None:
            decoder.terminate()
            decoder.wait()
        decoder.stdout.close()

