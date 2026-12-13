"""Two complete readable paper sheets, scoped to existing native IDs2 and16.

The former five-pin ID2 solve mixed a left eagle surface with a different
right pyramid/border surface. Its single inverted strip is rejected. This
candidate uses two complete rectangular banknotes and the same verified
two-sided material. Source particle identities and mirrored engraving are
not recovered; the note-slot reassignment and hidden poses remain authored.

Each sheet is an isometric generalized cylinder with an oblique bend axis.
A unit-speed centre line is extruded along a straight orthogonal generator.
The planar rectangular metric, aspect and readable UVs are preserved. No
screen warp, cutout, mirrored scan, reference image or new texture is used.

Integration contract: currency_motion._unit_paper must dispatch PROFILE to
unit_paper(curl) BEFORE its legacy one-dimensional strip builder. Thus the
same geometry supplies numerical projection, native meshes and actual UVs.
This module never imports Blender and does not execute a render locally.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path


PROFILE = 'hero2_front_wave'
PAIR_IDS = (2, 16)
HERO_ID = 2
HERO_NAME = 'upper_middle_wave'
CLEAR_FROM_FRAME = 393
DATA_PATH = Path(__file__).with_name('data') / 'currency_pair_r12.json'
DATA_SHA256 = 'f9e48d9732c416949ed6fccb8acb756de551dcd5c06472cb3a714e0de4d2e79c'
_bytes = DATA_PATH.read_bytes()
if hashlib.sha256(_bytes).hexdigest() != DATA_SHA256:
    raise RuntimeError('Currency pair key/metric data differs from its reviewed checkpoint')
_DATA = json.loads(_bytes)
VERSION = _DATA['schema']
ASPECT_RATIO = 6.14 / 2.61
SECTIONS_LONG = 48
SECTIONS_SHORT = 12
if (_DATA['pair_ids'] != list(PAIR_IDS) or
        abs(_DATA['aspect_ratio']-ASPECT_RATIO) > 1e-12 or
        _DATA['sections_long'] != SECTIONS_LONG or
        _DATA['sections_short'] != SECTIONS_SHORT):
    raise RuntimeError('Currency pair data changes identity, topology or physical aspect')

_GAUSS_X = (-.9894009349916499, -.9445750230732326, -.8656312023878318,
            -.755404408355003, -.6178762444026438, -.45801677765722737,
            -.2816035507792589, -.09501250983763744, .09501250983763744,
            .2816035507792589, .45801677765722737, .6178762444026438,
            .755404408355003, .8656312023878318, .9445750230732326,
            .9894009349916499)
_GAUSS_W = (.027152459411754176, .062253523938647456, .0951585116824926,
            .12462897125553407, .1495959888165767, .16915651939500265,
            .18260341504492364, .18945061045506864, .18945061045506864,
            .18260341504492364, .16915651939500265, .1495959888165767,
            .12462897125553407, .0951585116824926, .062253523938647456,
            .027152459411754176)


def _surface(curl):
    if not math.isfinite(curl) or not .01 < abs(curl) <= 1.500001:
        raise RuntimeError('Pair paper bend lies outside the reviewed finite domain')
    selected = 2 if curl > 0 else 16
    return _DATA['notes'][str(selected)], abs(curl)


def _theta(s, amplitude, surface):
    if surface == 'A':
        return amplitude*math.tanh((s-.03)/.25)
    return amplitude*(.72*math.tanh((s+.26)/.20)-.40*math.tanh((s-.28)/.18))


def _centre_line(s, amplitude, surface):
    """Integral of (cos(theta), sin(theta)); derivative has unit norm."""
    x = z = 0.
    for a, weight in zip(_GAUSS_X, _GAUSS_W):
        angle = _theta((a+1.)*s*.5, amplitude, surface)
        x += weight*math.cos(angle)
        z += weight*math.sin(angle)
    return x*s*.5, z*s*.5


def unit_metric_derivatives(x, y, curl):
    """Analytic metric proof at intrinsic physical coordinates, for QA.

    x is in [-.5,.5], y in [-.5/aspect,.5/aspect]. Their directions remain
    orthonormal after bending. Rigid scene placement cannot alter this metric.
    """
    note, amplitude = _surface(curl)
    ca, sa = math.cos(note['axis_radians']), math.sin(note['axis_radians'])
    s = x*ca+y*sa
    theta = _theta(s, amplitude, note['surface_label'])
    tangent = (math.cos(theta)*ca, math.cos(theta)*sa, math.sin(theta))
    generator = (-sa, ca, 0.)
    dx = tuple(ca*a-sa*b for a, b in zip(tangent, generator))
    dy = tuple(sa*a+ca*b for a, b in zip(tangent, generator))
    return dx, dy


def unit_paper(curl):
    """One physical rectangle: native vertices, quads and unchanged UV meaning.

    Signed curl selects the two persistent paper families; magnitude controls
    their smooth flutter. Neither paper is constructed from visible masks.
    The637vertex/576quad grid remains smooth in the existing PROFILE builder.
    """
    note, amplitude = _surface(curl)
    axis = note['axis_radians'];ca, sa = math.cos(axis), math.sin(axis)
    vertices = [];uv = [];faces = []
    for j in range(SECTIONS_LONG+1):
        u = j/SECTIONS_LONG
        for k in range(SECTIONS_SHORT+1):
            v = k/SECTIONS_SHORT
            x, y = u-.5, (v-.5)/ASPECT_RATIO
            s, t = x*ca+y*sa, -x*sa+y*ca
            cx, cz = _centre_line(s, amplitude, note['surface_label'])
            vertices.append((cx*ca-t*sa, cx*sa+t*ca, cz))
            uv.append((u, v))
    mean = tuple(sum(p[k] for p in vertices)/len(vertices) for k in range(3))
    vertices = [tuple(a-b for a, b in zip(p, mean)) for p in vertices]
    stride = SECTIONS_SHORT+1
    for j in range(SECTIONS_LONG):
        for k in range(SECTIONS_SHORT):
            a = j*stride+k
            faces.append((a, a+stride, a+stride+1, a+1))
    if not all(math.isfinite(v) for p in vertices for v in p):
        raise RuntimeError('Non-finite native pair sheet geometry')
    return vertices, faces, uv


def tangent_angle(s, amplitude):
    """Fail closed if an integration accidentally uses the obsolete strip."""
    raise RuntimeError('R12 pair requires currency_motion._unit_paper -> unit_paper(curl); '
                       'the former tangent-only strip is not this geometry')


def _sample(note, frame):
    keys = note['keys']
    if frame <= keys[0]['frame']:
        return keys[0]['position'], keys[0]['rotation'], keys[0]['amplitude']
    for a, b in zip(keys, keys[1:]):
        if frame <= b['frame']:
            t = (frame-a['frame'])/(b['frame']-a['frame'])
            position = tuple(x+(y-x)*t for x, y in zip(a['position'], b['position']))
            rotation = tuple(x+(y-x)*t for x, y in zip(a['rotation'], b['rotation']))
            return position, rotation, a['amplitude']+(b['amplitude']-a['amplitude'])*t
    return keys[-1]['position'], keys[-1]['rotation'], keys[-1]['amplitude']


def override_pair_pose(pose):
    if pose['id'] not in PAIR_IDS:
        return pose
    note = _DATA['notes'][str(pose['id'])]
    if (pose['name'] != note['name'] or pose['parent_track'] != note['parent_track'] or
            abs(pose['distance']-note['input_distance']) > 1e-12):
        raise RuntimeError('Selected currency identity/depth differs from the audited producer')
    result = dict(pose)
    position, rotation, amplitude = _sample(note, int(pose['pose_frame']))
    result.update(u=position[0], v=position[1], width=position[2],
                  rotation=tuple(rotation), distance=note['distance'],
                  curl=amplitude if pose['id'] == 2 else -amplitude,
                  curl_phase=0., twist=0., paper_profile=PROFILE)
    return result


def override_tracks(poses):
    """Protect all36 other identities, poses, profiles, UV meaning and holds."""
    if sorted(pose['id'] for pose in poses) != list(range(38)):
        raise RuntimeError('Currency pair isolation expects the existing38 note identities')

    def protected_bytes(rows):
        return json.dumps([p for p in rows if p['id'] not in PAIR_IDS],
                          sort_keys=True, separators=(',', ':')).encode('utf-8')

    before = protected_bytes(poses)
    result = [override_pair_pose(pose) for pose in poses]
    if protected_bytes(result) != before:
        raise RuntimeError('Currency pair refinement changed one of the protected36 notes')
    selected = {p['id']:p for p in result if p['id'] in PAIR_IDS}
    for original in poses:
        if original['id'] not in PAIR_IDS:
            continue
        for key in ('id','name','parent_track','opacity','pose_frame','status'):
            if selected[original['id']][key] != original[key]:
                raise RuntimeError('Currency pair changes a protected identity or cadence field')
    selected[2]['hero2_refinement'] = {
        'schema':VERSION, 'data_sha256':DATA_SHA256, 'selected_ids':list(PAIR_IDS),
        'other_track_count_unchanged':36,
        'protected_other36_pose_sha256':hashlib.sha256(before).hexdigest(),
        'protected_other36_exact':True, 'configured_track_count':38,
        'applied_after_support_pose_generation':True,
        'paper':'Two complete isometric generalized cylinders with fixed diagonal bend axes',
        'geometry_contract':'project_paper and native builder share unit_paper(curl), no proxy',
        'UV':'Original normalized rectangle; standard readable two-sided verified scans',
        'face_assignment':'Existing reverse on positive-normal face, obverse on back; no material copy',
        'identity':'A/B two-paper hypothesis, authored reassignment of existing IDs2 and16',
        'source_uv_status':'Source mirrored engraving is unresolved and is not reproduced',
        'depths_m':{'2':_DATA['notes']['2']['distance'],'16':_DATA['notes']['16']['distance']},
        'selected_depth_change':'Only ID16:0.350->0.215m about the optical centre; same projection, avoids pair intersection',
        'held_pose_frame':selected[2]['pose_frame'], 'clear_from_frame':CLEAR_FROM_FRAME,
        'observed_clear_border_frames':[386,390,392],
        'excluded_engraving_pins':['Old combined five-pin fit','Uncertain B/occluder pyramid at389'],
        'status':'CANDIDATE_PENDING_NATIVE_386_387_390_392_AND_MOTION_QA',
        'limits':['Intermediate B identity/hidden borders remain inferred.',
                  'Readable motif placement cannot exactly match apparently mirrored source engraving.',
                  '38configured notes is an authored population, not a recovered reference count.',
                  'Existing projected-width authoring is retained; metric particle physics is not claimed.'],
    }
    return result
