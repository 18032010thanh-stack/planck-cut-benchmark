"""Shared source-measured S24 actor/cash placement; pure math, no Blender.

The held actor enlarges about the IMAGE CENTRE, canvas (270,480), relative
to canonical source F622. This differs from its head animation pivot.
Measurements are face-image similarity fits checked against the hanging
cash hand. They are layout evidence, not native anatomy/contact acceptance.
No source image, mask, extracted contour or texture is stored here.

Frames540/580/606 were excluded from the interpolation anchors and used as
independent layout holdouts. F560 is severely obscured by the source flash;
its direct image fit is rejected and its placement is inferred from the
visible states on either side. Adjacent key interpolation is LINEAR; no
easing overshoot or separate cash drift is introduced.
"""
from __future__ import annotations

from bisect import bisect_left
import math

REVISION = "CAR_V01_S24_EDITORIAL_PLACEMENT_R01"
SOURCE_SHA256 = "f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92"
FRAME_START, FRAME_END = 534, 622
CANVAS = (540.0, 960.0)
PIVOT_CANVAS = (270.0, 480.0)
CANONICAL_CASH_PINCH = (145.0, 814.0)

# Measured source frames; deliberately excludes540,580,606 holdouts and560.
# Normalized fit residuals and independent holdout errors live in the
# accompanying SOURCE_VALIDATION JSON, not in an invented native-pass flag.
SCALE_ANCHORS = (
    (534, 0.790773109214850),
    (546, 0.810082225869651),
    (552, 0.820943185630446),
    (558, 0.832215175633782),
    (564, 0.843121707277713),
    (570, 0.855617382369408),
    (576, 0.868683948190220),
    (582, 0.882573251095435),
    (588, 0.897157644799634),
    (594, 0.912607463845590),
    (600, 0.929133893832521),
    (612, 0.965386540724628),
    (618, 0.985519185807093),
    (622, 1.0),
)
_ANCHOR_FRAMES = tuple(row[0] for row in SCALE_ANCHORS)


def _frame(frame):
    if isinstance(frame, bool):
        raise ValueError("S24 source frame must be an integer")
    value = float(frame)
    if not math.isfinite(value) or not value.is_integer():
        raise ValueError("S24 source frame must be a finite integer")
    value = int(value)
    if not FRAME_START <= value <= FRAME_END:
        raise ValueError("S24 placement is defined only for source frames534--622")
    return value


def _bracket(frame):
    frame = _frame(frame)
    i = bisect_left(_ANCHOR_FRAMES, frame)
    if i < len(SCALE_ANCHORS) and SCALE_ANCHORS[i][0] == frame:
        return SCALE_ANCHORS[i], SCALE_ANCHORS[i]
    return SCALE_ANCHORS[i - 1], SCALE_ANCHORS[i]


def scale_at(frame):
    """Uniform source layout scale relative to canonical F622."""
    frame = _frame(frame)
    (f0, s0), (f1, s1) = _bracket(frame)
    return s0 if f0 == f1 else s0 + (s1 - s0) * (frame - f0) / (f1 - f0)


def placement_at(frame):
    """Exactly the placement dictionary accepted by build_candidate()."""
    return {
        "scale": scale_at(frame),
        "rotation_degrees": 0.0,
        "translation_canvas": [0.0, 0.0],
        "pivot_canvas": list(PIVOT_CANVAS),
    }


def transform_canvas(point, frame):
    """Use this same similarity for every actor point and its held prop."""
    if len(point) != 2 or not all(math.isfinite(float(v)) for v in point):
        raise ValueError("Expected a finite two-coordinate canvas point")
    scale = scale_at(frame)
    return [p + scale * (float(v) - p) for p, v in zip(PIVOT_CANVAS, point)]


def cash_pinch_canvas(frame):
    return transform_canvas(CANONICAL_CASH_PINCH, frame)


def receipt_at(frame):
    frame = _frame(frame)
    lower, upper = _bracket(frame)
    return {
        "schema": REVISION,
        "frame": frame,
        "reference_canonical_frame": 622,
        "source_sha256": SOURCE_SHA256,
        "placement": placement_at(frame),
        "cash_pinch_canvas_540x960": cash_pinch_canvas(frame),
        "cash_pinch_uv_top_left": [v / c for v, c in zip(cash_pinch_canvas(frame), CANVAS)],
        "source_anchor_frames": [lower[0], upper[0]],
        "source_measurement_kind": (
            "INFERRED_THROUGH_SOURCE_FLASH" if frame == 560 else
            "MEASURED_SOURCE_FACE_SIMILARITY" if lower == upper else
            "INTERPOLATED_BETWEEN_MEASURED_SOURCE_FRAMES"
        ),
        "source_hand_holdouts_reviewed": [540, 580, 606],
        "status": "SOURCE_LAYOUT_CANDIDATE_PENDING_NATIVE_ACTOR_AND_CASH_QA",
        "native_visual_pass": False,
        "native_contact_pass": False,
        "metric_support_pass": False,
    }
