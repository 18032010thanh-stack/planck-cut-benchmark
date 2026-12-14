"""Private-source registration evidence; writes numbers only, never pixels.

This utility is not an artwork tracer or a rendering stage. It checks the
already visually inspected hold of a source silhouette against nearby integer
translations. Brightness normalization makes a whole-scene fade irrelevant.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates, sobel
from scipy.optimize import minimize


def gradient(path):
    rgb = np.asarray(Image.open(path).convert("RGB"), dtype=np.float32) / 255.
    luminance = rgb @ np.array([.2126, .7152, .0722], dtype=np.float32)
    return np.stack([sobel(luminance, axis=1), sobel(luminance, axis=0)], axis=-1)


def measure(directory, frames, reference, boxes, radius=4):
    canonical = gradient(directory / f"F{reference:04d}.jpg")
    canonical_samples = np.concatenate([canonical[y0:y1, x0:x1].reshape(-1)
                                        for x0, y0, x1, y1 in boxes])
    canonical_norm = np.linalg.norm(canonical_samples)
    assert canonical_norm > 0
    points = np.concatenate([np.stack(np.meshgrid(np.arange(x0, x1), np.arange(y0, y1)), axis=-1).reshape(-1, 2)
                             for x0, y0, x1, y1 in boxes])
    rows = []
    for frame in frames:
        current = gradient(directory / f"F{frame:04d}.jpg")
        scores = []
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                samples = np.concatenate([current[y0+dy:y1+dy, x0+dx:x1+dx].reshape(-1)
                                          for x0, y0, x1, y1 in boxes])
                norm = np.linalg.norm(samples)
                score = float(np.dot(samples, canonical_samples)/(norm*canonical_norm)) if norm else 0.
                scores.append((score, dx, dy))
        scores.sort(reverse=True)
        best = scores[0]
        zero = next(x[0] for x in scores if x[1:] == (0, 0))
        def loss(shift):
            xy = points + shift
            samples = np.stack([map_coordinates(current[:, :, axis], [xy[:, 1], xy[:, 0]], order=1)
                                for axis in (0, 1)], axis=-1).reshape(-1)
            norm = np.linalg.norm(samples)
            return -float(np.dot(samples, canonical_samples)/(norm*canonical_norm)) if norm else 0.
        refined = minimize(loss, list(best[1:]), method="Powell",
                           bounds=[(best[j]-.75, best[j]+.75) for j in (1, 2)],
                           options={"xtol": .001, "ftol": 1e-7, "maxiter": 40})
        shift = refined.x if frame != reference else np.zeros(2)
        rows.append({"frame": frame, "translation_source_px": list(best[1:]),
                     "translation_canvas": [best[1]/2., best[2]/2.],
                     "subpixel_translation_source_px": [round(float(x), 5) for x in shift],
                     "subpixel_translation_canvas": [round(float(x)/2., 5) for x in shift],
                     "subpixel_gradient_cosine": round(-loss(shift), 8),
                     "gradient_cosine_best": round(best[0], 8),
                     "gradient_cosine_identity": round(zero, 8),
                     "identity_to_best_score_gap": round(best[0]-zero, 8)})
    return {
        "schema": "VISUALLY_INSPECTED_SOURCE_HOLD_REGISTRATION_R03",
        "reference_frame": reference,
        "source_frame_size": [1080, 1920], "canvas": [540, 960],
        "regions_source_pixels": boxes, "integer_search_radius_source_px": radius,
        "method": "Signed luminance Sobel x/y gradient cosine, integer search followed by bounded subpixel translation refinement; no optical flow, no source-derived contour or texture",
        "limitation": "Translation evidence supplements direct source inspection. It is not an anatomy, native placement, surface-contact or rendered quality pass.",
        "frames": rows,
        "source_pixels_written": False,
        "local_Blender_execution": False,
        "native_visual_pass": False,
        "full_video_qa_rounds": 0,
    }


def measure_similarity(directory, frames, reference, boxes, pivot_canvas):
    """Explicit uniform scale/rotation/translation; never independent XY scale."""
    canonical = gradient(directory / f"F{reference:04d}.jpg")
    points = np.concatenate([np.stack(np.meshgrid(np.arange(x0, x1, 2), np.arange(y0, y1, 2)), axis=-1).reshape(-1, 2)
                             for x0, y0, x1, y1 in boxes])
    ref = canonical[points[:, 1], points[:, 0]].reshape(-1)
    ref_norm = np.linalg.norm(ref)
    canonical_coarse = gaussian_filter(canonical, sigma=(2., 2., 0.))
    ref_coarse = canonical_coarse[points[:, 1], points[:, 0]].reshape(-1)
    ref_coarse_norm = np.linalg.norm(ref_coarse)
    pivot = np.asarray(pivot_canvas)*2.
    centered = points-pivot
    rows, fits_by_frame = [], {reference: np.array([0., 0., 1., 0.])}
    frame_sequence = sorted(frames, key=lambda frame: (abs(frame-reference), frame))
    for frame in frame_sequence:
        current = gradient(directory / f"F{frame:04d}.jpg")
        current_coarse = gaussian_filter(current, sigma=(2., 2., 0.))
        def loss(parameters, coarse=False):
            dx, dy, scale, angle = parameters
            c, s = np.cos(angle), np.sin(angle)
            matrix = np.array([[c, -s], [s, c]])
            xy = centered @ matrix.T*scale + pivot + [dx, dy]
            selected = current_coarse if coarse else current
            samples = np.stack([map_coordinates(selected[:, :, axis], [xy[:, 1], xy[:, 0]], order=1)
                                for axis in (0, 1)], axis=-1)
            # Compare gradient directions in the canonical coordinate basis.
            samples = (samples @ matrix).reshape(-1)
            norm = np.linalg.norm(samples)
            target, target_norm = (ref_coarse, ref_coarse_norm) if coarse else (ref, ref_norm)
            return -float(np.dot(samples, target)/(norm*target_norm)) if norm else 0.
        # Dense adjacent source frames provide a reliable initialization.
        # A wide Powell line search can jump to a false peak on repeated cap
        # stitches; it is not acceptable to export those fits as a track.
        nearest = min(fits_by_frame, key=lambda known: abs(known-frame))
        initial = fits_by_frame[nearest].copy()
        coarse_simplex = np.vstack([initial, initial + np.diag([2., 2., .004, .004])])
        coarse_fit = minimize(lambda parameters: loss(parameters, True), initial, method="Nelder-Mead",
                              bounds=[(-24., 24.), (-24., 24.), (.94, 1.06), (-.06, .06)],
                              options={"initial_simplex": coarse_simplex, "xatol": .0002,
                                       "fatol": 1e-7, "maxiter": 500})
        start = coarse_fit.x
        simplex = np.vstack([start, start + np.diag([1., 1., .002, .002])])
        fit = minimize(loss, start, method="Nelder-Mead",
                       bounds=[(-24., 24.), (-24., 24.), (.94, 1.06), (-.06, .06)],
                       options={"initial_simplex": simplex, "xatol": .0001,
                                "fatol": 1e-7, "maxiter": 500})
        values = min((fit.x, coarse_fit.x, initial), key=loss) if frame != reference else np.array([0., 0., 1., 0.])
        fits_by_frame[frame] = values
        dx, dy, scale, angle = values
        rows.append({"frame": frame,
                     "placement": {"scale": round(float(scale), 7),
                                   "rotation_degrees": round(float(np.degrees(angle)), 6),
                                   "translation_canvas": [round(float(dx)/2., 6), round(float(dy)/2., 6)],
                                   "pivot_canvas": list(pivot_canvas)},
                     "gradient_cosine": round(-loss([dx, dy, scale, angle]), 8),
                     "coarse_gradient_cosine": round(-loss([dx, dy, scale, angle], True), 8),
                     "identity_gradient_cosine": round(-loss([0., 0., 1., 0.]), 8)})
    rows.sort(key=lambda item: item["frame"])
    return {"schema": "VISUALLY_INSPECTED_SOURCE_SIMILARITY_REGISTRATION_R03",
            "reference_frame": reference, "source_frame_size": [1080, 1920], "canvas": [540, 960],
            "regions_source_pixels": boxes,
            "method": "Signed luminance Sobel gradient cosine; dense adjacent-frame initialization outward from the canonical frame; Gaussian sigma2 source-px coarse initialization then bounded uniform similarity refinement; gradient vectors rotated into the canonical basis",
            "limitation": "Numeric source registration only; inspect scores and source state. No native placement, anatomy, contact or motion-quality pass is implied.",
            "frames": rows, "source_pixels_written": False, "nonuniform_scaling": False,
            "local_Blender_execution": False, "native_visual_pass": False, "full_video_qa_rounds": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames-dir", required=True, type=Path)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--reference", required=True, type=int)
    parser.add_argument("--first", required=True, type=int)
    parser.add_argument("--last", required=True, type=int)
    parser.add_argument("--boxes", required=True, type=json.loads)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--similarity-pivot", type=json.loads)
    args = parser.parse_args()
    if args.similarity_pivot is None:
        result = measure(args.frames_dir, range(args.first, args.last+1), args.reference, args.boxes)
    else:
        result = measure_similarity(args.frames_dir, range(args.first, args.last+1), args.reference,
                                    args.boxes, args.similarity_pivot)
    result["source_video_sha256"] = hashlib.sha256(args.source.read_bytes()).hexdigest()
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"output": str(args.output), "frames": result["frames"]}, indent=2))
