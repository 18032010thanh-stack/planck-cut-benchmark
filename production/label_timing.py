"""Deterministic source-caption opacity evaluation for the R03 native HUD.

Reads the adjacent labels.json evidence once. No Blender dependency, rendering,
image processing, camera changes or mutation of other production files.

Public API:
    label_state(film, frame) -> {
        'lower_label': str,          # empty string outside a caption interval
        'lower_opacity': float,
        'question_opacity': float,
        'outro': {
            'final_title': float, 'final_scale': float,
            'final_explain': float, 'final_count': float, 'final_no': float,
        },
    }

Frames are zero-based integers. Every display interval is end exclusive.
Fitted fade curves are evaluated only inside their caption's interval, even
when a fit extrapolates one or two frames before the exact source switch.
"""
from bisect import bisect_right
from functools import lru_cache
import json
from operator import index
from pathlib import Path


_OUTRO_KEYS={
    'title':'final_title',
    'size':'final_scale',
    'explanation':'final_explain',
    'cuts':'final_count',
    'no_further':'final_no',
}
_FILMS=('strawberry','watermelon')


def _clamp(value):
    return max(0.0,min(1.0,float(value)))


def _ease(value,kind):
    u=_clamp(value)
    if kind=='linear':return u
    if kind=='smoothstep':return u*u*(3.0-2.0*u)
    if kind=='ease_out_quad':return 1.0-(1.0-u)*(1.0-u)
    if kind=='ease_in_quad':return u*u
    raise ValueError('Unsupported measured caption easing: %r'%kind)


def _fade_in(frame,start,full,easing):
    if full<=start:return 1.0
    return _ease((frame-start)/(full-start),easing)


def _visible(row,frame):
    return row['start_frame']<=frame<row['end_frame']


@lru_cache(maxsize=1)
def _timing():
    data=json.loads(Path(__file__).with_name('labels.json').read_text(encoding='utf-8'))
    compiled={}
    for film in _FILMS:
        record=data[film]
        labels=record['lower_labels']
        starts=tuple(row['start_frame']for row in labels)
        if starts!=tuple(sorted(starts)):
            raise ValueError('Caption intervals must be sorted for '+film)
        for i,row in enumerate(labels):
            if row['end_frame']<=row['start_frame']:
                raise ValueError('Empty caption interval for '+film)
            if i and labels[i-1]['end_frame']>row['start_frame']:
                raise ValueError('Overlapping caption intervals for '+film)
        outro={_OUTRO_KEYS[row['key']]:row for row in record['outro']}
        if set(outro)!=set(_OUTRO_KEYS.values()):
            raise ValueError('Expected all five measured final-card elements for '+film)
        compiled[film]={
            'source_frames':record['source_frames'],
            'labels':labels,'starts':starts,
            'question':record['opening_question'],'outro':outro,
        }
    return compiled


def label_state(film,frame):
    """Return source-aligned caption strings and opacity values in [0,1].

    Negative frames and frames at/after the source-picture end return no text
    and zero opacity. The strawberry's two-frame molecular teaser is handled
    by its measured interval in labels.json, not a special animation shortcut.
    """
    if film not in _FILMS:
        raise ValueError('film must be strawberry or watermelon, got %r'%film)
    frame=index(frame)
    result={
        'lower_label':'','lower_opacity':0.0,'question_opacity':0.0,
        'outro':{key:0.0 for key in _OUTRO_KEYS.values()},
    }
    data=_timing()[film]
    if frame<0 or frame>=data['source_frames']:
        return result

    i=bisect_right(data['starts'],frame)-1
    if i>=0:
        row=data['labels'][i]
        if _visible(row,frame):
            result['lower_label']=row['label']
            curve=row.get('opacity_curve')
            if curve:
                alpha=_fade_in(frame,curve['start_frame'],curve['full_frame'],curve['ease'])
            elif row.get('fade_in_frames',0)>0:
                start=row.get('fade_in_start_frame',row['start_frame'])
                alpha=_fade_in(frame,start,start+row['fade_in_frames'],
                               row.get('fade_in_ease','linear'))
            else:
                alpha=1.0
            if row.get('fade_out_frames',0)>0:
                duration=row['fade_out_frames']
                start=row.get('fade_out_start_frame',row['end_frame']-duration)
                alpha*=1.0-_fade_in(frame,start,start+duration,
                                   row.get('fade_out_ease','linear'))
            result['lower_opacity']=_clamp(alpha)

    row=data['question']
    if _visible(row,frame):
        alpha=1.0
        if row.get('fade_in_frames',0)>0:
            start=row.get('fade_in_start_frame',row['start_frame'])
            alpha=_fade_in(frame,start,start+row['fade_in_frames'],
                           row.get('fade_in_ease','linear'))
        if row.get('fade_out_frames',0)>0:
            start=row['fade_out_start_frame']
            alpha*=1.0-_fade_in(frame,start,start+row['fade_out_frames'],
                               row.get('fade_out_ease','linear'))
        result['question_opacity']=_clamp(alpha)

    for key,row in data['outro'].items():
        if not _visible(row,frame):continue
        alpha=_fade_in(frame,row['start_frame'],row['full_opacity_start_frame'],
                       row.get('fade_in_ease','linear'))
        if row.get('fade_out_frames',0)>0:
            duration=row['fade_out_frames']
            start=row.get('fade_out_start_frame',row['end_frame']-duration)
            alpha*=1.0-_fade_in(frame,start,start+duration,
                               row.get('fade_out_ease','linear'))
        result['outro'][key]=_clamp(alpha)
    return result
