#!/usr/bin/env python3
"""Pure scalar/geometry audit for S16 layered clouds; never invokes Blender.

No render or candidate mask image is created here. A licensed HDR array is
sampled for statistical predictions only. Actual packed RGBA8 images and
before/after reopen proof are exclusively produced by the GitHub builder.
"""
from __future__ import annotations
import argparse
import colorsys
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.optimize import minimize_scalar


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def descriptor(field):
    detail = field-gaussian_filter(field, 16., mode='reflect')
    dy, dx = np.gradient(gaussian_filter(detail, 1.2, mode='reflect'))
    covariance = np.array([[np.mean(dx*dx), np.mean(dx*dy)], [np.mean(dx*dy), np.mean(dy*dy)]])
    values, vectors = np.linalg.eigh(covariance)
    tangent = vectors[:, 0]
    angle = (math.degrees(math.atan2(tangent[1], tangent[0]))+90.) % 180.-90.
    variance = np.mean(detail*detail)
    return {'coherence': float((values[1]-values[0])/(values.sum()+1e-14)),
            'tangent_degrees_image_y_down': angle,
            'frequency_energy_per_variance': float(values.sum()/(variance+1e-14)),
            'detail_rms': float(math.sqrt(variance))}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[3])
    p.add_argument('--evidence', type=Path, required=True)
    p.add_argument('--licensed-hdr-array', type=Path, required=True)
    p.add_argument('--research', type=Path, required=True)
    p.add_argument('--ocio-config', type=Path, required=True)
    p.add_argument('--ocio-runtime', type=Path)
    p.add_argument('--verified-4k-hdr', type=Path)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    sys.path.insert(0, str(args.repo))
    if args.ocio_runtime:
        sys.path.insert(0, str(args.ocio_runtime))
    from car_references.video01 import layered_cloud_refinement as cloud
    from car_references.video01.beach_camera_refinement import camera_basis, pixel_ray, project_native
    from car_references.video01.coastal_palette import palette_for_frame, COASTAL_PALETTES
    from car_references.video01.cloud_structure_refinement import remap_palette_altitudes
    from car_references.infra.fit_display_color import make_processor
    processor = make_processor(args.ocio_config)

    def rays(frame, rectangle, step):
        x0, y0, x1, y1 = rectangle
        xx, yy = np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step))
        basis = camera_basis(frame)
        d = (np.array(basis['forward']) + ((xx-540.)/basis['focal_pixels'])[..., None]*basis['right']
             + ((960.-yy)/basis['focal_pixels'])[..., None]*basis['up'])
        return d/np.linalg.norm(d, axis=-1)[..., None]

    # Licensed source statistics only: no candidate image is encoded or saved.
    rgb = np.load(args.licensed_hdr_array)
    h, w = rgb.shape[:2]
    assert (h, w) == (1024, 2048) and np.isfinite(rgb).all()
    logarithm = np.log(np.maximum(rgb@np.array((.2126, .7152, .0722)), 1e-4))
    extended = np.concatenate((logarithm, logarithm[::-1]), axis=0)
    ky = np.fft.fftfreq(2*h)[:, None]
    kx = np.fft.rfftfreq(w)[None, :]
    kernel = np.exp(-2*np.pi*np.pi*((h*3/180*ky)**2+(w*4/360*kx)**2))
    broad = np.fft.irfft2(np.fft.rfft2(extended)*kernel, s=extended.shape)[:h]

    def low_samples(direction, frame):
        q = cloud.plane_coordinates(direction, frame, 'low')
        c, s = math.cos(cloud.LOW_TEXTURE_ROTATION_Z), math.sin(cloud.LOW_TEXTURE_ROTATION_Z)
        vx, vy = c*q[..., 0]-s*q[..., 1], s*q[..., 0]+c*q[..., 1]
        norm = np.sqrt(vx*vx+vy*vy+1.)
        z = 1./norm
        u = (.5-np.arctan2(vy, vx)/math.tau) % 1.
        v = np.arccos(z)/math.pi
        coords = [v*h-.5, u*w-.5]
        samples = np.stack([map_coordinates(rgb[..., i], coords, order=1, mode='grid-wrap') for i in range(3)], axis=-1)
        mx, mn = samples.max(axis=-1), samples.min(axis=-1)
        saturation = (mx-mn)/np.maximum(mx, 1e-8)
        coverage = np.clip((.57-saturation)/.35, 0., 1.)
        gate = np.clip((z-math.sin(math.radians(12.)))/(math.sin(math.radians(20.))-math.sin(math.radians(12.))), 0., 1.)
        coverage *= gate*gate*(3.-2.*gate)
        luma = samples@np.array((.2126, .7152, .0722))
        residual = np.log(np.maximum(luma, 1e-4))-map_coordinates(broad, coords, order=1, mode='grid-wrap')
        source = np.clip(.5+residual/.75, 0., 1.)
        alpha = coverage*cloud.low_bank_envelope(q)*cloud.LOW_OPACITY_MAX
        return alpha, source, z, luma

    result = {'schema': 'V01_R12_S16_LAYERED_CLOUD_CANDIDATE_AUDIT_R01',
              'scope': 'Pure scalar point statistics and source analysis, no local Blender or render; no candidate image generated',
              'candidate_module_sha256': sha(args.repo/'car_references/video01/layered_cloud_refinement.py'),
              'probe_sha256': sha(__file__), 'recipe_sha256': cloud.RECIPE_SHA256,
              'frame_range': [293, 332], 'fps': 24, 'visual_pass': False, 'motion_pass': False,
              'source_reference_sha256': 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92',
              'frozen_coastal_atmosphere_sha256': sha(args.repo/'car_references/video01/coastal_atmosphere.py'),
              'camera_helper_sha256': sha(args.repo/'car_references/video01/beach_camera_refinement.py'),
              'palette_sha256': sha(args.repo/'car_references/video01/coastal_palette.py'),
              'recipe': cloud.recipe_contract(), 'states': [cloud.cloud_state(f) for f in (293, 300, 309, 316, 324, 329, 332)],
              'licensed_analysis_input': {'path': str(args.licensed_hdr_array), 'sha256': sha(args.licensed_hdr_array),
                                        'dimensions': [w, h], 'source_contract': cloud.CLOUD_LAYERS_2K,
                                        'numeric_prediction_not_native_decoded_pixel_identity': True},
              'native_images': {'expected_names': [cloud.HIGH_IMAGE_NAME, cloud.LOW_IMAGE_NAME],
                                'high_dimensions': list(cloud.HIGH_IMAGE_SIZE),
                                'actual_hashes': None,
                                'hash_status': 'Only actual GitHub generated encoded/packed/decoded hashes can establish image identity',
                                'native_save_reopen_required': True},
              'frames': [], 'source_photometry': []}
    # Full frame-range coverage, using a modest point grid rather than producing a sky image.
    for frame in range(293, 333):
        d = rays(frame, [80, 24, 1000, 250], 8.)
        tau, moment = cloud.high_optical_state(d, frame)
        alpha, source, z, luma = low_samples(d, frame)
        multiplier = cloud.radiance_multiplier(tau, moment, alpha, source)
        result['frames'].append({'frame': frame,
             'high_tau_p50_p90_p99_max': np.percentile(tau, [50, 90, 99, 100]).tolist(),
             'high_opacity_gt_0_01_fraction': float(((1.-np.exp(-tau))>.01).mean()),
             'low_bank_opacity_mean': float(alpha.mean()),
             'low_opacity_gt_0_05_fraction': float((alpha>.05).mean()),
             'low_opacity_gt_0_2_fraction': float((alpha>.2).mean()),
             'multiplier_p1_p10_p50_p90_p99': np.percentile(multiplier, [1, 10, 50, 90, 99]).tolist(),
             'dark_fraction_below_0_98': float((multiplier<.98).mean()),
             'bright_fraction_above_1_02': float((multiplier>1.02).mean()),
             'lower_clamp_fraction': float((multiplier<=.65+1e-7).mean()),
             'upper_clamp_fraction': float((multiplier>=1.35-1e-7).mean()),
             'source_HDR_sample_elevation_min_degrees': float(np.degrees(np.arcsin(z.min()))),
             'source_HDR_sample_luma_p99_max': np.percentile(luma, [99, 100]).tolist()})
    # Fine point descriptor only, matching the prior 720-wide comparison scale.
    d = rays(329, [80, 24, 1000, 250], 1.5)
    tau, moment = cloud.high_optical_state(d, 329)
    high_only = cloud.radiance_multiplier(tau, moment, 0., .5)
    result['cirrus_numeric_descriptor'] = {
        'roi_source_px': [80, 24, 1000, 250], 'sample_step_source_px': 1.5,
        'optical_opacity': descriptor(1.-np.exp(-tau)),
        'signed_scalar_radiance': descriptor(high_only),
        'limit': 'Field descriptor, not native display morphology or perceptual similarity'}
    # Advection equivariance and camera-only displacement: a fixed material point
    # follows one common plane velocity, independently of the camera basis.
    rng = np.random.default_rng(120016)
    xy = rng.uniform([-3., -4.], [3., 1.], size=(160, 2))
    u, v = cloud.world_to_filament_uv(xy[:, 0], xy[:, 1])
    expected_tau, expected_moment = cloud.optical_depth_uv(u, v)
    errors = []
    for frame in (293., 300.125, 309., 316.75, 324., 329., 332.):
        state = cloud.cloud_state(frame)
        world = (xy+np.asarray(state['high']['offset_XY_over_H']))*cloud.HIGH_HEIGHT_M
        points = np.column_stack((world, np.full(len(xy), cloud.HIGH_HEIGHT_M)))
        direction = points-np.asarray(state['camera_origin_world'])
        got_tau, got_moment = cloud.high_optical_state(direction, frame)
        errors.append(float(max(np.max(abs(got_tau-expected_tau)), np.max(abs(got_moment-expected_moment)))))
    result['advection_equivariance'] = {'sample_count': len(xy), 'frames_including_subframes': [293.,300.125,309.,316.75,324.,329.,332.],
                                        'max_tau_or_moment_error': max(errors),
                                        'frame_reseed_birth_or_opacity_fade': False}
    assert max(errors) < 1e-10
    # Exact clear value and full analytic transfer bounds, including dark source functions.
    t, fraction, al, sl = np.meshgrid(np.linspace(0., .8, 23), np.linspace(0., 1., 11),
                                     np.linspace(0., .9, 11), np.linspace(0., 1., 11), indexing='ij')
    vals = cloud.radiance_multiplier(t, t*fraction, al, sl)
    clear = cloud.radiance_multiplier(0., 0., 0., .5)
    assert float(clear) == 1. and vals.min() >= .65 and vals.max() <= 1.35
    palette_max = max(c for pal in COASTAL_PALETTES.values() for _, rgb in pal for c in rgb)
    result['radiance_bound'] = {'input_grid_samples': int(vals.size), 'minimum': float(vals.min()), 'maximum': float(vals.max()),
                               'clear_sky': float(clear), 'palette_component_upper': palette_max,
                               'sky_value_upper': palette_max*1.35, 'frozen_glare_threshold': 10.,
                               'headroom': 10.-palette_max*1.35,
                               'spectral_colour_match_proven': False}
    # Sparse-builder support vs dense exact field on near-support and random points.
    uu, vv = [], []
    for row in cloud.FILAMENTS:
        uc, vc, length, sigma, strength, bend, slope, phase = row
        uu.extend(uc+rng.uniform(-1.9, 1.9, 30)*length*.5)
        vv.extend(vc+rng.uniform(-.25, .25, 30))
    uu, vv = np.asarray(uu), np.asarray(vv)
    exact_tau, exact_moment = cloud.optical_depth_uv(uu, vv)
    sparse_tau, sparse_moment = np.zeros_like(uu), np.zeros_like(uu)
    support_bounds = []
    for row in cloud.FILAMENTS:
        uc, vc, length, sigma, strength, bend, slope, phase = row
        reach = .5*length*1.65
        lateral = abs(slope)*reach+abs(bend)*reach*reach+.0085+.025+.020*(1.65+.3)**1.3+6*sigma
        support_bounds.append([uc-reach, uc+reach, vc-lateral, vc+lateral])
        keep = (abs(uu-uc)<=reach)&(abs(vv-vc)<=lateral)
        for amount, fraction in cloud._filament_components(uu[keep], vv[keep], row):
            sparse_tau[keep] += amount
            sparse_moment[keep] += amount*fraction
    error = max(float(np.max(abs(sparse_tau-exact_tau))), float(np.max(abs(sparse_moment-exact_moment))))
    bounds = np.asarray(support_bounds)
    assert bounds[:, 0].min() > cloud.HIGH_U_BOUNDS[0] and bounds[:, 1].max() < cloud.HIGH_U_BOUNDS[1]
    assert bounds[:, 2].min() > cloud.HIGH_V_BOUNDS[0] and bounds[:, 3].max() < cloud.HIGH_V_BOUNDS[1]
    assert error < 1e-6
    result['sparse_native_builder_support'] = {'point_count': len(uu), 'maximum_omitted_tau_or_moment': error,
            'all_support_inside_native_atlas': True, 'support_extents_uv': [bounds[:, 0].min(), bounds[:, 1].max(), bounds[:, 2].min(), bounds[:, 3].max()],
            'RGBA8_tau_half_step': .8/(2*255), 'no_native_image_was_built': True}
    # Focused point checks cover every authored strand and local density maxima,
    # without constructing the native atlas or saving a candidate mask.
    peak_u, peak_v = [], []
    for row in cloud.FILAMENTS:
        uc,vc,length,sigma,strength,bend,slope,phase=row
        du=np.linspace(-length*.65,length*.65,51)
        center=vc+slope*du+bend*du*du+.006*np.sin(7*du+phase)+.0025*np.sin(24*du+1.7*phase)
        peak_u.extend(np.repeat(uc+du,9))
        peak_v.extend((center[:,None]+sigma*np.linspace(-2.5,2.5,9)[None,:]).ravel())
    peak_tau, peak_moment=cloud.optical_depth_uv(np.asarray(peak_u),np.asarray(peak_v))
    assert peak_tau.max()<cloud.HIGH_TAU_ENCODING_MAX
    result['optical_depth_encoding_point_guard']={'focused_points':len(peak_u),
        'maximum_tau_observed':float(peak_tau.max()),'encoding_ceiling':cloud.HIGH_TAU_ENCODING_MAX,
        'limit':'Point analysis only; native builder separately checks the entire actual atlas before encoding'}
    # Quantize only isolated point samples. This is not a generated mask image.
    encoded_r=np.rint(peak_tau/.8*255)/255
    encoded_g=np.rint(peak_moment/.8*255)/255
    exact_m=cloud.radiance_multiplier(peak_tau,peak_moment,0.,.5)
    decoded_m=cloud.radiance_multiplier(encoded_r*.8,encoded_g*.8,0.,.5)
    result['point_encoding_error']={'sample_count':len(peak_u),
        'multiplier_absolute_error_p50_p99_max':np.percentile(abs(exact_m-decoded_m),[50,99,100]).tolist(),
        'bilinear_and_native_filtering_included':False,'native_image_generated':False}
    result['atlas_sampling'] = []
    def atlas_uv(pixel):
        ray = pixel_ray(pixel, 329)
        q = cloud.plane_coordinates(ray, 329, 'high')
        u, v = cloud.world_to_filament_uv(*q)
        return np.array([(u-cloud.HIGH_U_BOUNDS[0])/(cloud.HIGH_U_BOUNDS[1]-cloud.HIGH_U_BOUNDS[0]),
                         (v-cloud.HIGH_V_BOUNDS[0])/(cloud.HIGH_V_BOUNDS[1]-cloud.HIGH_V_BOUNDS[0])])
    for y in (40., 135., 220., 430., 610., 700.):
        center = atlas_uv((540., y))
        jac = np.stack((atlas_uv((541., y))-center, atlas_uv((540., y+1.))-center), axis=1)
        singular = np.linalg.svd(jac*np.asarray(cloud.HIGH_IMAGE_SIZE)[:, None], compute_uv=False)
        result['atlas_sampling'].append({'source_pixel': [540., y], 'final1080_pixels_per_texel_singular': (1./singular).tolist()})
    # Visually checked small source patches, with comparable heights per frame.
    patches = {300: [('clear', 200, 60), ('bright_cloud', 425, 60), ('dark_cloud', 562, 60)],
               309: [('clear', 80, 120), ('bright_cloud', 566, 120), ('dark_cloud', 638, 120)],
               329: [('clear', 350, 135), ('bright_cloud', 700, 135), ('dark_cloud', 825, 135)]}
    for frame, rows in patches.items():
        source_path = args.evidence/'preview'/('source_%06d.png'%frame)
        image = np.asarray(Image.open(source_path).convert('RGB'))
        pal = remap_palette_altitudes(palette_for_frame(frame))
        for kind, x, y in rows:
            patch = image[y-4:y+5, x-4:x+5].astype(float)
            target = np.median(patch, axis=(0, 1))
            hsv = colorsys.rgb_to_hsv(*(target/255.))
            z = pixel_ray((x, y), frame, normalize=True)[2]
            linear = np.array([np.interp(z, [r[0] for r in pal], [r[1][i] for r in pal]) for i in range(3)])
            display = lambda scale: np.asarray(processor.applyRGB((linear*scale).tolist()))*255.
            optimum = minimize_scalar(lambda scale: np.sum((display(scale)-target)**2), bounds=(.65,1.35), method='bounded')
            result['source_photometry'].append({'frame': frame, 'class_observed': kind, 'center_source_px': [x, y],
                 'rect_source_px': [x-4,y-4,x+5,y+5], 'source_png_sha256': sha(source_path),
                 'median_RGB8': target.tolist(), 'luma_Yprime_RGB8': float(target@[.2126,.7152,.0722]),
                 'hue_degrees': float(hsv[0]*360), 'saturation': float(hsv[1]),
                 'luma_p10_p90': np.percentile(patch@np.array([.2126,.7152,.0722]),[10,90]).tolist(),
                 'palette_OCIO_clear_RGB8': display(1.).tolist(), 'bounded_best_scalar': float(optimum.x),
                 'bounded_best_scalar_RGB8': display(optimum.x).tolist(),
                 'best_scalar_max_channel_error_RGB8': float(np.max(abs(display(optimum.x)-target))),
                 'scalar_does_not_establish_spectral_match': True})
    for filename, key in [('CIRRUS_WIDTH_AND_CAMERA_REMOVAL.json', 'source_widths_and_camera_removed_tracks'),
                          ('SOURCE_WIND_TRACKS.json', 'source_raw_tracks')]:
        path = args.research/filename
        if path.exists():
            result[key] = json.loads(path.read_text())
    search = json.loads((args.research/'EXISTING_SECTOR_SCAN.json').read_text())
    track_rows = result['source_raw_tracks']['tracks']
    selected_modes = [('low_fast', 2000., [r for r in track_rows if 299<=r['frame_from']<=318
        and np.linalg.norm(np.array(r['normalized_plane_displacement'])-[-.050515,.01238])<.02]),
        ('low_slow_alternative', 2000., [r for r in track_rows if 299<=r['frame_from']<=318
        and -.04<r['normalized_plane_displacement'][0]<-.015 and -.035<r['normalized_plane_displacement'][1]<-.005]),
        ('high_late_ambiguous_along_streak', 8000., [r for r in track_rows if 324<=r['frame_from']<=330])]
    result['source_modes_after_camera_removal'] = []
    for label, height, chosen in selected_modes:
        displacement, camera_only = [], []
        for row in chosen:
            points=[]
            for offset,key in ((0,'pixel_from_source'),(1,'pixel_to_source')):
                f=row['frame_from']+offset
                origin=np.asarray(camera_basis(f)['origin'])
                direction=np.asarray(pixel_ray(row[key],f,True))
                points.append(origin+(height-origin[2])/direction[2]*direction)
            displacement.append((points[1]-points[0])[:2]/height)
            camera_only.append(np.asarray(project_native(points[0],row['frame_from']+1)[:2])-row['pixel_from_source'])
        median=np.median(displacement,axis=0)
        result['source_modes_after_camera_removal'].append({'mode':label, 'matches':len(chosen),
            'distinct_pairs':len(set(r['frame_from'] for r in chosen)),
            'inferred_height_m':height,'world_displacement_XY_over_H_per_output_frame_median':median.tolist(),
            'median_source_pixel_displacement':np.median([r['delta_source_px'] for r in chosen],axis=0).tolist(),
            'normalized_residual_p50_p90':np.percentile(np.linalg.norm(np.asarray(displacement)-median,axis=1),[50,90]).tolist(),
            'max_camera_only_pixels_per_frame':float(np.max(np.linalg.norm(camera_only,axis=1))),
            'real_wind_speed_claimed':False})
    result['source_mode_interpretation'] = 'Early pairs contain two consistent modes. Candidate lower bank uses the right/up fast mode; the alternative remains recorded. Late along-streak motion has aperture ambiguity. H/time scale unmeasured.'
    low_scan = json.loads((args.research/'LOW_BANK_SECTOR_SCAN.json').read_text())
    result['lower_bank_sector_selection'] = {'tested_states':len(low_scan),'fixed_yaw_sectors':72,
        'candidate_yaw_degrees':0.,'best_candidates':low_scan[:12],
        'score_targets_are_visual_coverage_estimates_not_segmentation_ground_truth':True,
        'constant_sector_not_per_frame_rotation':True,
        'licensed_sector_inspection_board_sha256':sha(args.research/'CLOUDLAYERS_LOW_SECTOR_INSPECTION.jpg')}
    result['signed_filament_method_rejections'] = json.loads((args.research/'SIGNED_CIRRUS_VARIANTS.json').read_text())
    result['existing_HDR_sector_research'] = {'scan_count': len(search['records']), 'best_sectors': search['best'][:12],
       'selection': 'No existing sector matches persistent fine cirrus; fixed CloudLayers yaw0 selected from a systematic plane-advection coverage scan for the lower broken bank',
       'assets_visually_inspected_in_licensed_original_crops': True,
       'no_new_uninspected_HDR_selected': True}
    result['remaining_required_gates'] = [
        'Actual GitHub construction and exact generated-image save/reopen hashes',
        'Native same-frame F300/F309/F316/F324/F329 comparison against source',
        'All40 frames at24FPS for low-bank exit and high-filament motion, no edge clipping/flicker',
        'Review source-function shadows and unresolved early spectral saturation/upperF309 clear residual',
        'No cloud-morphology PASS before actual motion evidence']
    receipt_path=args.repo/'car_references/qa/data/V01_S16_CLOUDLAYERS_4K_ASSET_RECEIPT.json'
    if receipt_path.exists():
        result['verified_optional_4K_asset_receipt']=json.loads(receipt_path.read_text())
        result['verified_optional_4K_asset_receipt_sha256']=sha(receipt_path)
    result['actual_4K_byte_identity_independently_checked']=False
    result['numeric_low_cloud_statistics_use_locked_2K_not_4K']=True
    if args.verified_4k_hdr:
        payload=args.verified_4k_hdr.read_bytes()
        assert len(payload)==cloud.CLOUD_LAYERS_4K['bytes']
        assert hashlib.sha256(payload).hexdigest()==cloud.CLOUD_LAYERS_4K['sha256']
        assert hashlib.md5(payload).hexdigest()==cloud.CLOUD_LAYERS_4K['official_MD5']
        result['actual_4K_byte_identity_independently_checked']=True
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(json.dumps({'output': str(args.output), 'sha256': sha(args.output), 'module_sha256': result['candidate_module_sha256'],
                      'advection': result['advection_equivariance'], 'bound': result['radiance_bound'],
                      'support': result['sparse_native_builder_support'], 'descriptor': result['cirrus_numeric_descriptor'],
                      'selected_frames': [r for r in result['frames'] if r['frame'] in (293,300,309,316,324,329,332)]}, indent=2))


if __name__ == '__main__':
    main()
