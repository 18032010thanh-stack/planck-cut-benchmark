"""Read-only K181 road decomposition and original licensed map statistics."""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from car_references.qa.clean_paint_r12 import analyze_native_components as N
from car_references.qa.outward_sky_r13.audit_outward_field import weights
from car_references.qa.observed_sky_r13.audit_bounded_field import shader_weight
from car_references.video01 import sunset_outward_field_r13 as SKY
from car_references.video01 import sunset_road_albedo_r13 as C


def stats(v):
    v = np.asarray(v, float)
    return {'count': int(v.size), 'mean': float(v.mean()),
        'p05_p50_p95': np.quantile(v, [.05, .5, .95]).tolist(),
        'min': float(v.min()), 'max': float(v.max())}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--workspace', type=Path, required=True)
    parser.add_argument('--asset-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    capture = args.workspace/'evidence/r13k/car-receipts-49236129621-1-v01-002-000181-000181/paint_components/F000181'
    decoded = args.workspace/'research/observed_sky_r13/k181_actual'
    analysis_path = decoded/'NATIVE_COMPONENT_ANALYSIS.json'
    analysis = json.loads(analysis_path.read_text())
    assert analysis['frame'] == 181
    assert analysis['native_probe_sha256'] == '3e2c51c8762f9e9fca93014fe8280516f360f8ede025dfd8dfb97f4d4f4902f9'
    physics_path = capture/'production_scene_fingerprint_payload.json'
    physics = json.loads(physics_path.read_text())
    names = ('position_xyz', 'normal_xyz', 'combined_pre_compositor', 'environment_camera_background',
        'diffuse_color', 'diffuse_direct', 'diffuse_indirect', 'glossy_color', 'glossy_direct',
        'glossy_indirect', 'lightgroup_world', 'lightgroup_sun', 'lightgroup_other')
    hashes, data = {}, {}
    for name in names:
        path = decoded/'decoded_linear_gbrapf32le'/(name+'.f32')
        hashes[name] = N.sha256(path)
        assert hashes[name] == analysis['decode_records'][name]['decoded_sha256']
        data[name] = N.rgb(np.memmap(path, mode='r', dtype='<f4', shape=(4, 1280, 720))).astype(float)
    position, normal = data['position_xyz'], data['normal_xyz']
    owner = next(o for o in physics['objects'] if o['name'] == C.OWNER)
    assert owner['materials'] == [C.MATERIAL]
    owners = [o['name'] for o in physics['objects'] if C.MATERIAL in o['materials']]
    assert owners == [C.OWNER]
    inv = np.linalg.inv(np.array(owner['matrix']))
    local = position@inv[:3, :3].T+inv[:3, 3]
    box_top = ((np.abs(local[..., 0]) < 4.) & (np.abs(local[..., 1]) < 255.)
               & (np.abs(local[..., 2]-.1) < .0005))
    valid = box_top & (np.linalg.norm(normal, axis=-1) > .98) & (data['environment_camera_background'].max(-1) < 1e-5)
    mask = np.zeros((1280, 720), bool); mask[1000:1180, 200:420] = True; mask &= valid
    assert int(mask.sum()) == 39600
    camera = np.array(physics['camera']['matrix'])[:3, 3]
    normals = normal[mask]; normals /= np.linalg.norm(normals, axis=1)[:, None]
    view = camera-position[mask]; view /= np.linalg.norm(view, axis=1)[:, None]
    rays = 2.*np.sum(normals*view, axis=1)[:, None]*normals-view
    diffuse = data['diffuse_color']*(data['diffuse_direct']+data['diffuse_indirect'])
    glossy = data['glossy_color']*(data['glossy_direct']+data['glossy_indirect'])
    bsdf_y = (diffuse+glossy)@N.LUMA
    world, sun, other = (data['lightgroup_'+n] for n in ('world', 'sun', 'other'))
    light_y = (world+sun+other)@N.LUMA
    _, sky_data = SKY.load_profile()
    kw, nw = shader_weight(rays, sky_data), weights(rays, sky_data)[0]
    observed = {'native_patch_xyxy': [200, 1000, 420, 1180], 'native_dimensions': [720, 1280],
        'verified_deck_top_hits': int(mask.sum()), 'deck_dimensions_m': [8., 510., .2],
        'normal_tilt_from_vertical_degrees': stats(np.degrees(np.arccos(np.clip(normals[:, 2], -1., 1.)))),
        'NdotV': stats(np.sum(normals*view, axis=1)),
        'ideal_reflection_azimuth_degrees': stats(np.degrees(np.arctan2(rays[:, 1], rays[:, 0]))),
        'ideal_reflection_elevation_degrees': stats(np.degrees(np.arcsin(np.clip(rays[:, 2], -1., 1.)))),
        'native_diffuse_color_RGB_mean': data['diffuse_color'][mask].mean(0).tolist(),
        'native_diffuse_color_Y': stats(data['diffuse_color'][mask]@N.LUMA),
        'native_diffuse_direct_color_excluded_Y': stats(data['diffuse_direct'][mask]@N.LUMA),
        'native_diffuse_indirect_color_excluded_Y': stats(data['diffuse_indirect'][mask]@N.LUMA),
        'native_combined_Y': stats(data['combined_pre_compositor'][mask]@N.LUMA),
        'BSDF_marginals': {k: float((v[mask]@N.LUMA).sum()/bsdf_y[mask].sum()) for k, v in [('diffuse', diffuse), ('glossy', glossy)]},
        'lightgroup_marginals': {k: float((v[mask]@N.LUMA).sum()/light_y[mask].sum()) for k, v in [('WORLD', world), ('SUN', sun), ('other', other)]},
        'ideal_reflection_K_plateau_count': int(np.count_nonzero(kw == 1.)),
        'ideal_reflection_outward_plateau_count': int(np.count_nonzero(nw == 1.)),
        'ideal_rays_are_not_rough_BRDF_transport': True}
    material = physics['materials'][C.MATERIAL]
    graph = material['graph']; nodes = {n['name']: n for n in graph['nodes']}
    assert ['Color Ramp', 'Color', 'Principled BSDF', 'Base Color'] in graph['links']
    assert ['Image Texture', 'Color', 'Color Ramp', 'Fac'] in graph['links']
    rough_values = {row[0]: row[2] for row in nodes['Map Range']['inputs']}
    assert abs(rough_values['To Min']-.82) < 1e-6 and abs(rough_values['To Max']-.94) < 1e-6
    maps = []
    for name, (filename, colourspace, digest) in C.TEXTURES.items():
        path = args.asset_root/'car_references/assets/maps/concrete_floor_02'/filename
        assert N.sha256(path) == digest
        image = np.asarray(Image.open(path).convert('RGB'), float)/255.
        if colourspace == 'sRGB':
            image = np.where(image <= .04045, image/12.92, ((image+.055)/1.055)**2.4)
        maps.append({'filename': filename, 'sha256': digest, 'interpretation': colourspace,
            'RGB_mean': image.mean((0, 1)).tolist(), 'Y': stats(image@N.LUMA),
            'scope': 'Whole licensed texture, not identical filtered native road texels'})
    original_review_path = REPO/'car_references/qa/observed_sky_r13/ACTUAL_K181_REVIEW.json'
    original_review = json.loads(original_review_path.read_text())
    report = {'schema': 'V01_R13_S08_NATIVE_ROAD_MATERIAL_CAUSE_R01',
        'status': 'ACTUAL_NATIVE_CAUSE_REVIEW_SUPPORTS_ONE_FACTOR_ALBEDO_CANARY',
        'native_run_id': 49236129621, 'native_source_commit': '947b0721642c9a1c419a65a53c230f2a27ae153a',
        'native_frame': 181, 'native_producer_sha256': analysis['native_probe_sha256'],
        'analysis_sha256': N.sha256(analysis_path), 'physics_sha256': N.sha256(physics_path),
        'decoded_pass_hashes_verified': hashes, 'script_sha256': N.sha256(__file__),
        'candidate_helper_sha256': N.sha256(C.__file__), 'native_patch': observed,
        'actual_material_graph': graph, 'exclusive_native_material_owner': owners,
        'original_licensed_maps': maps,
        'decision': 'Bypass only authored dark ramp; preserve original diffuse texture bytes and all roughness/bump/mapping/scene state.',
        'source_patch_display_values_from_verified_K_review': original_review['fixed_road_patch'],
        'verified_K_review_sha256': N.sha256(original_review_path),
        'physical_interpretation': [
            'The actual fixed patch has normal tilt below0.72degrees; this does not support a gross normal/geometry correction.',
            'Existing roughness is0.82..0.94. The glossy share does not imply a low-roughness texture bug.',
            'The patch has61.59percent diffuse energy and38.41percent glossy energy; broader ground masks must not be substituted.',
            'Nearly all patch lighting is WORLD. Independent light-group and BSDF fractions must not be multiplied.',
            'Almost all ideal reflections already sample the calibrated field. The outward correction is a sky-border repair, not a road-light compensation.',
            'The dark orange ramp and low diffuse colour are direct, mutable material evidence. The original texture is a bounded existing prior, not measured source albedo.'],
        'limits': ['Normal and Position are sample-averaged/first-hit diagnostics under native motion blur; the precise rough-BSDF incident distribution is not recoverable from these passes.',
            'Diffuse Color is a native BSDF-weighted component; it must not be called an absolute measured Base Color or radiometric source albedo.',
            'Whole-image texture statistics are not the same filtered texels as the native patch; their ratio is not a guaranteed brightness multiplier.',
            'No source-video pixels or native AOVs enter the production material.',
            'F166/F181 canaries and source-aligned motion must assess texture, warmth, brightness and illumination changes.'],
        'production_hook_changed': False, 'Blender_executed': False, 'render_calls': 0,
        'visual_pass': False, 'motion_pass': False}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
    print(json.dumps({'status': report['status'], 'native_patch': observed, 'map_summaries': maps}, indent=2))


if __name__ == '__main__':
    main()
