"""Readonly spatial interpretation of the frozen Q component capture.

This is QA, not a renderer, paint patch, re-decoder or a production colour grade.
The main processor owns EXR validation, float decoding and pass reconstruction.
This supplement reuses its verified decoded bytes and geometry/math helpers.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

PROCESSOR_SHA = '43c0c4ae6a5988be4a24ebc54cf49ec485fc2b9c6f07f3b7e0c0a932af5053cf'
CONFIG_SHA = '6a072a5e34fb520a35ee858b3b46271504ddd325fc112d2a78a8be75ea333f56'
SOURCE_SHA = '6682b411b5e07eb15c18cf05691506623e4081b4'
REFERENCE_SHA = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
RECEIPT_SHA = {
    181: '2cfa91952cdeafd74749a94d60bb64e9a2dac7020f02d6ad1f534526ba8606a2',
    290: 'efa758a9e1b2966b4a966062e741b132ca177002e1d1da676c86ff0e3d316ccf',
}
JOBS = {181: 2, 290: 5}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n')


def load(path):
    return json.loads(Path(path).read_text())


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--workspace', type=Path, required=True)
    p.add_argument('--ocio-runtime', type=Path, required=True)
    p.add_argument('--ocio-config', type=Path, required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    p.add_argument('--private-preview-dir', type=Path, required=True)
    a = p.parse_args()
    a.output_dir.mkdir(parents=True, exist_ok=True)
    processor_file = Path(__file__).resolve().parents[1] / 'analyze_native_components.py'
    if a.private_preview_dir.resolve().is_relative_to(processor_file.parents[3]):
        raise ValueError('Reference-bearing preview directory must be outside the public production repository')
    a.private_preview_dir.mkdir(parents=True, exist_ok=True)
    assert sha(processor_file) == PROCESSOR_SHA
    spec = importlib.util.spec_from_file_location('frozen_q_component_processor', processor_file)
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    assert sha(a.ocio_config) == CONFIG_SHA
    sys.path.insert(0, str(a.ocio_runtime))
    import PyOpenColorIO as ocio
    cfg = ocio.Config.CreateFromFile(str(a.ocio_config))
    cfg.validate()
    group = ocio.GroupTransform()
    group.appendTransform(ocio.LookTransform(src='Linear Rec.709', dst='Linear Rec.709',
                                            looks='AgX - Medium High Contrast'))
    group.appendTransform(ocio.DisplayViewTransform(src='Linear Rec.709', display='sRGB', view='AgX'))
    cpu = cfg.getProcessor(group).getDefaultCPUProcessor()

    def display(array):
        # Always copy; never mutate the retained scene-linear measurement planes.
        value = np.array(array, dtype=np.float32, order='C', copy=True)
        h, w, channels = value.shape
        cpu.apply(ocio.PackedImageDesc(value, w, h, channels))
        return value

    def preview(array):
        # Clipping occurs only at the diagnostic display PNG boundary.
        return Image.fromarray(np.uint8(np.clip(array, 0, 1) * 255 + .5))

    reference = a.workspace / 'handoff/05_PRIVATE_INPUT/VIDEO_01_REFERENCE.mp4'
    assert sha(reference) == REFERENCE_SHA
    result = {
        'schema': 'V01_R12Q_ACTUAL_CLEAN_PAINT_SPATIAL_EVIDENCE_R01',
        'source_sha': SOURCE_SHA, 'run_id': 49183610489, 'attempt': 1,
        'processor_sha256': PROCESSOR_SHA, 'supplement_sha256': sha(__file__),
        'reference_video_sha256': REFERENCE_SHA,
        'display': {'OCIO_version': ocio.__version__, 'config_sha256': CONFIG_SHA,
                    'config_source': 'https://github.com/blender/blender/blob/v4.3.2/release/datafiles/colormanagement/config.ocio',
                    'look': 'AgX - Medium High Contrast', 'view': 'AgX', 'device': 'sRGB',
                    'exposure': 0, 'gamma': 1,
                    'luts': {x.name: sha(x) for x in sorted((a.ocio_config.parent / 'luts').iterdir()) if x.is_file()},
                    'limitation': 'Offline display preview is numerically checked against native PNG; dithering/processor implementation prevents byte identity. Linear measurements do not depend on this transform.'},
        'selection': {
            'paint_and_hood': 'Frozen processor Cryptomatte >=.99, Combined alpha >=.99, central native hood triangle interiors within5mm; no altered tolerance.',
            'display_pale': 'Actual final native PNG encoded-sRGB weighted Y>=.65 and minRGB/maxRGB>=.65; a stated ROI definition, not perceptual whiteness or a similarity score.',
            'broad': 'Exclude reflected-ray angle <=10 degrees from recorded SUN; report 5/10/20-degree and display threshold sensitivities.',
            'source_pixels_used_for_masks_or_shader': False,
            'energy': 'Linear Rec.709 Y. BSDF and origin are separate marginal decompositions, never multiplied or added together.',
        },
        'production_changes': False, 'Blender_executed': False, 'extra_render_calls': 0,
        'visual_pass': False, 'whole_video_QA_round_increment': 0, 'frames': {},
    }
    for frame, job in JOBS.items():
        suffix = f'49183610489-1-v01-{job:03}-{frame:06}-{frame:06}'
        evidence = a.workspace / f'evidence/r12q/car-receipts-{suffix}/paint_components/F{frame:06}'
        decoded = a.workspace / f'research/clean_paint_r12/actual_q/F{frame:06}'
        receipt_path = evidence / 'component_probe_receipt.json'
        assert sha(receipt_path) == RECEIPT_SHA[frame]
        report_path = decoded / 'NATIVE_COMPONENT_ANALYSIS.json'
        main_report = load(report_path)
        assert main_report['processor_sha256'] == PROCESSOR_SHA
        assert main_report['integrity']['receipt_sha256'] == RECEIPT_SHA[frame]
        assert main_report['analysis']['status'] == 'ACTUAL_COMPONENT_DATA_ANALYZED_NOT_VISUAL_PASS'
        assert main_report['dimensions'] == [720, 1280]
        passes = {}
        for name, rec in main_report['decode_records'].items():
            path = decoded / f'decoded_linear_gbrapf32le/{name}.f32'
            assert path.stat().st_size == rec['decoded_bytes'] == 720 * 1280 * 4 * 4
            assert sha(path) == rec['decoded_sha256']
            passes[name] = np.memmap(path, dtype='<f4', mode='r', shape=(4, 1280, 720))
        assert len(passes) == 26
        get = lambda name: m.rgb(passes[name])
        receipt, physics, hood_data = [load(evidence / name) for name in
            ('component_probe_receipt.json', 'production_scene_fingerprint_payload.json',
             'native_hood_normals_and_contact.json')]
        assert physics['view']['view_transform'] == 'AgX'
        assert physics['view']['look'] == 'AgX - Medium High Contrast'
        assert physics['view']['exposure'] == 0 and physics['view']['gamma'] == 1
        assert not physics['view']['use_curve_mapping'] and not physics['view']['use_white_balance']
        paint, _ = m.validate_masks(passes)
        hood, faces, hood_info = m.hood_membership(get('position_xyz'), paint, hood_data)
        assert hood_info == main_report['analysis']['hood_mask']
        angle, normal_length, ray_info = m.ray_geometry(get('position_xyz'), get('normal_xyz'), physics, receipt)
        assert ray_info == main_report['analysis']['reflection_geometry']
        png_path = a.workspace / f'evidence/r12q/car-frames-{suffix}/frame_{frame:06}.png'
        native = Image.open(png_path).convert('RGB')
        native_rgb = np.asarray(native, dtype=np.float64) / 255
        native_Y = native_rgb @ m.LUMA
        native_ratio = native_rgb.min(axis=2) / np.maximum(native_rgb.max(axis=2), 1e-12)
        groups = {name: get('lightgroup_' + name).astype(np.float64) for name in ('world', 'sun', 'other')}
        lobes = m.bsdf_radiance(get)
        lobe_detail = {f'{family}_{direction}': get(f'{family}_color').astype(np.float64) * get(f'{family}_{direction}')
                       for family in ('diffuse', 'glossy', 'transmission') for direction in ('direct', 'indirect')}
        before, after, noisy = [get(name) for name in ('glare_input', 'glare_output', 'noisy_image')]
        pre_display, post_display = display(before), display(after)
        pre_Y, post_Y, noisy_Y = before @ m.LUMA, after @ m.LUMA, noisy @ m.LUMA
        pre_dY, pre_dr = pre_display @ m.LUMA, pre_display.min(axis=2) / np.maximum(pre_display.max(axis=2), 1e-12)
        same_display_pale_before = (pre_dY >= .65) & (pre_dr >= .65)
        pixel_groups = np.stack([groups[n] @ m.LUMA for n in ('world', 'sun', 'other')], axis=2)
        pixel_fractions = pixel_groups / np.maximum(pixel_groups.sum(axis=2, keepdims=True), 1e-12)
        pale = hood & (native_Y >= .65) & (native_ratio >= .65)
        masks = {'hood_core': hood, 'hood_SUN_cone_2deg': hood & (angle <= 2),
                 'hood_outside_10deg': hood & (angle > 10), 'hood_outside_20deg': hood & (angle > 20),
                 'native_display_pale': pale, 'native_display_pale_outside_10deg': pale & (angle > 10)}

        def summarize(mask):
            before_sum = float(pre_Y[mask].sum())
            row = {**m.mask_extent(mask), 'fraction_of_accepted_hood': float(mask.sum()/hood.sum()),
                   'BSDF_marginal': m.energy_components(lobes, mask),
                   'BSDF_direct_indirect_marginal': m.energy_components(lobe_detail, mask),
                   'light_origin_marginal': m.energy_components(groups, mask),
                   'pre_glare_linear_Y': m.finite_stats(pre_Y[mask]),
                   'angle_to_SUN_degrees': m.finite_stats(angle[mask]),
                   'native_encoded_display_Y': m.finite_stats(native_Y[mask]),
                   'native_encoded_display_minRGB_over_maxRGB': m.finite_stats(native_ratio[mask]),
                   'glare_Y_sum_delta_fraction_of_input': (float((post_Y-pre_Y)[mask].sum()/before_sum) if before_sum else None),
                   'glare_Y_pixel_delta_fraction': m.finite_stats(((post_Y-pre_Y)/np.maximum(pre_Y,1e-12))[mask]),
                   'denoise_Y_sum_delta_fraction_of_noisy': (float((pre_Y-noisy_Y)[mask].sum()/noisy_Y[mask].sum()) if mask.any() else None),
                   'pixel_origin_fractions': {n: m.finite_stats(pixel_fractions[...,i][mask]) for i,n in enumerate(('world','sun','other'))},
                   'already_display_pale_before_glare': int(np.count_nonzero(mask & same_display_pale_before))}
            return row

        regions = {name: summarize(mask) for name, mask in masks.items()}
        sensitivity = []
        for threshold_Y in (.60, .65, .70):
            for ratio in (.60, .65, .70):
                for degrees in (5, 10, 20):
                    sel = hood & (native_Y >= threshold_Y) & (native_ratio >= ratio) & (angle > degrees)
                    sensitivity.append({'encoded_Y_min': threshold_Y, 'encoded_ratio_min': ratio,
                        'angle_to_SUN_min_degrees': degrees, 'pixels': int(sel.sum()),
                        'light_origin_Y_fractions': m.energy_components(groups, sel).get('linear_Y_fraction'),
                        'BSDF_Y_fractions': m.energy_components(lobes, sel).get('linear_Y_fraction')})
        # Normal diagnostics distinguish smooth imported normals from isolated boundary/motion outliers.
        rows = [r for r in hood_data['native_faces'] if r['source_face'] != hood_data['protected_contact_face']]
        normals = get('normal_xyz').astype(np.float64)
        geo = np.asarray([r['geometric_normal_world'] for r in rows], dtype=np.float64)
        geo /= np.linalg.norm(geo, axis=1, keepdims=True)
        normal_error = np.full(hood.shape, np.nan)
        normal_error[hood] = np.degrees(np.arccos(np.clip(np.sum(geo[faces[hood]] * normals[hood] / normal_length[hood,None], axis=1), -1, 1)))
        bad = hood & (normal_error > 90)
        bad_faces, bad_counts = np.unique(faces[bad], return_counts=True)
        normals_summary = {
            'all_hood_geometric_vs_averaged_Normal_pass_angle_degrees': m.finite_stats(normal_error[hood]),
            'broad_pale_geometric_vs_averaged_Normal_pass_angle_degrees': m.finite_stats(normal_error[masks['native_display_pale_outside_10deg']]),
            'over_90_degree_pixels': int(bad.sum()),
            'over_90_degree_source_face_counts': {str(rows[i]['source_face']): int(n) for i,n in zip(bad_faces,bad_counts)},
            'limitation': 'Normal is filtered/sample-averaged; Position is unfiltered first-sample. Motion and triangle boundaries can mismatch. These are not per-vertex source-normal errors or an instruction to change normals.',
        }
        board_path = a.private_preview_dir / f'F{frame:06}_SOURCE_NATIVE_COMPONENTS.jpg'
        source_bytes = subprocess.run(['ffmpeg', '-hide_banner', '-v', 'error', '-nostdin', '-i', str(reference),
            '-vf', f'select=eq(n\\,{frame}),scale=720:1280:flags=lanczos', '-frames:v', '1', '-f', 'rawvideo',
            '-pix_fmt', 'rgb24', 'pipe:1'], check=True, capture_output=True).stdout
        assert len(source_bytes) == 720*1280*3
        source_img = Image.frombytes('RGB', (720,1280), source_bytes)
        crop = (50, 560, 580, 930)
        panels = [('SOURCE / same frame / private QA only', source_img),
                  ('Q NATIVE ACTUAL / render not accepted', native),
                  ('ACTUAL before glare / AgX preview', preview(pre_display)),
                  ('ACTUAL after glare / AgX preview', preview(post_display)),
                  ('ACTUAL WORLD marginal / same display', preview(display(groups['world']))),
                  ('ACTUAL SUN marginal / same display', preview(display(groups['sun'])))]
        board = Image.new('RGB', (1080, 1248), '#191d22')
        draw = ImageDraw.Draw(board)
        draw.text((14, 10), f'F{frame:06} | same-render EXR evidence | components are NOT separate new renders', fill='white')
        for i, (label, im) in enumerate(panels):
            x, y = (i % 2)*540, 38+(i//2)*398
            draw.text((x+6, y), label, fill='white')
            board.paste(im.crop(crop), (x+5,y+22))
        draw.text((14,1235), 'Component display values are nonlinear; use linear numeric marginals, never add these previews.', fill='white')
        board.save(board_path, quality=94)
        # Visualize only the measured pixels; keep rejected/motion samples visibly separate.
        overlay = np.asarray(native).copy()
        overlay[hood] = (overlay[hood]*.75 + np.array([25,185,70])*.25).astype(np.uint8)
        overlay[masks['native_display_pale_outside_10deg']] = (np.asarray(native)[masks['native_display_pale_outside_10deg']]*.25 + np.array([255,30,220])*.75).astype(np.uint8)
        overlay[hood & (angle<=2)] = [0,225,255]
        mask_image = Image.fromarray(overlay).crop(crop)
        mask_canvas = Image.new('RGB',(1060,820),'#191d22')
        md=ImageDraw.Draw(mask_canvas)
        md.text((12,10),f'F{frame:06} measurement mask | green: accepted hood | magenta: pale + angle>10deg | cyan: angle<=2deg',fill='white')
        mask_canvas.paste(mask_image.resize((1060,740),Image.Resampling.NEAREST),(0,40))
        md.text((12,793),'Mask derives from native passes; reference pixels never enter it. Grey/red unmarked pixels may be rejected.',fill='white')
        mask_path=a.output_dir/f'F{frame:06}_SPATIAL_MASK.jpg';mask_canvas.save(mask_path,quality=94)
        native_board = Image.new('RGB', (1080, 1248), '#191d22')
        nd = ImageDraw.Draw(native_board)
        nd.text((14,10),f'F{frame:06} | native same-render EXR evidence | NO REFERENCE PIXELS',fill='white')
        native_panels=[('Q NATIVE measurement mask / no reference pixels',Image.fromarray(overlay))]+panels[1:]
        for i,(label,im) in enumerate(native_panels):
            x,y=(i%2)*540,38+(i//2)*398
            nd.text((x+6,y),label,fill='white')
            native_board.paste(im.crop(crop),(x+5,y+22))
        nd.text((14,1235),'Component display values are nonlinear; use linear numeric marginals, never add these previews.',fill='white')
        native_board_path = a.output_dir/f'F{frame:06}_NATIVE_COMPONENTS.jpg'
        native_board.save(native_board_path,quality=94)
        main_copy = a.output_dir / f'F{frame:06}_COMPONENT_ANALYSIS.json'
        main_copy.write_bytes(report_path.read_bytes())
        delta = np.abs(post_display-native_rgb)
        result['frames'][str(frame)] = {
            'receipt_sha256': RECEIPT_SHA[frame], 'main_component_analysis_sha256': sha(main_copy),
            'native_PNG_sha256': sha(png_path), 'cached_decoded_files_verified': 26,
            'hood_mask': hood_info, 'regions': regions, 'sensitivity_grid': sensitivity,
            'normal_diagnostic': normals_summary,
            'offline_AgX_vs_actual_PNG_absolute_RGB_error_paint': m.finite_stats(delta[paint]),
            'offline_AgX_vs_actual_PNG_absolute_RGB_error_hood': m.finite_stats(delta[hood]),
            'display_pale_before_glare_total_hood': int(np.count_nonzero(hood & same_display_pale_before)),
            'world_graph': {'nodes': [{'name':n['name'],'type':n['type'],
                'key_properties': {k:v for k,v in n['properties'].items() if k in ('sky_type','sun_disc','sun_rotation','sun_elevation','sun_size','blend_type','operation')},
                'inputs':n.get('inputs')} for n in physics['world']['graph']['nodes']],
                'links':physics['world']['graph']['links']},
            'native_clean_paint_graph_sha256': sha(evidence/'native_clean_paint_graph.json'),
            'public_native_only_previews': [{'file': x.name,'sha256':sha(x),'contains_reference_pixels':False}
                                           for x in (native_board_path,mask_path)],
            'private_reference_comparison_excluded_from_Git': {'file':str(board_path),'sha256':sha(board_path),
                                                               'contains_reference_pixels':True,'public_commit_allowed':False},
        }
        print(json.dumps({'frame':frame,'regions':{k:{'pixels':v['pixels'],
            'origin':v['light_origin_marginal'].get('linear_Y_fraction'),
            'bsdf':v['BSDF_marginal'].get('linear_Y_fraction'),
            'glare_fraction':v['glare_Y_sum_delta_fraction_of_input'],
            'already_pale_before_glare':v['already_display_pale_before_glare']} for k,v in regions.items()}}))
    dump(a.output_dir/'SPATIAL_COMPONENT_ANALYSIS.json',result)


if __name__ == '__main__':
    main()
