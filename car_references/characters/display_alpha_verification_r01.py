"""Host verification for explicit S10/S22 native unrefracted transport passes."""
from pathlib import Path
import math

METHOD='S10_NATIVE_UNREFRACTED_THIN_SHEET_THREE_PASS_R02'
S22_METHOD='S22_NATIVE_UNREFRACTED_THIN_SHEET_THREE_PASS_R03'
COMPOSITION='DISPLAY_LINEAR_NATIVE_BLACK_BASE_PLUS_EMISSION_TRANSPORT_R02'
POLICY='ORIGINAL_OPAQUE_ENVIRONMENT_RETAINED_NATIVE_TRANSPARENT_CONTRIBUTIONS_UNDENOISED'
KINDS=['ENVIRONMENT_AGX_ACTOR_CAMERA_INVISIBLE','ENVIRONMENT_AGX_ACTOR_CAMERA_BLACK',
       'ACTOR_STANDARD_NATIVE_UNREFRACTED_TRANSPORT']


def verify(split,receipt_dir,*,frame,width,height,scope,activation,module_sha256,helper_sha256):
    from car_references.infra import display_split_verification as base
    method=METHOD if 204<=frame<=217 else S22_METHOD if 475<=frame<=489 else None
    if (method is None or scope!='VERIFIED_GATE_PRODUCTION_ACTOR'
            or split.get('schema')!=base.SCHEMA or split.get('frame')!=frame or split.get('scope')!=scope
            or split.get('pose_diagnostic_only')is not False or split.get('production_actors')is not True
            or split.get('consumed_environment_activation')!=activation
            or split.get('execution_environment')!='GITHUB_ACTIONS_BLENDER'
            or split.get('native_optical_method')!=method
            or not isinstance(helper_sha256,str)or len(helper_sha256)!=64
            or split.get('native_alpha_layer_helper_sha256')!=helper_sha256):
        raise ValueError('Three-pass transport identity/source/frame admission differs')
    for key in('visual_pass','motion_pass','contact_pass','environment_gate_pass','final_video_pass',
               'refraction_supported'):
        if split.get(key)is not False:
            raise ValueError('Native alpha layers cannot grant visual/refraction acceptance')
    required_true=('runtime_state_restored_exactly','original_saved_scene_preserved',
                   'actor_non_camera_ray_flags_preserved','camera_geometry_dof_motion_unchanged',
                   'foreground_unsupported_materials_rejected','constant_scalar_alpha_supported',
                   'original_environment_denoising_preserved','transmission_supported',
                   'unrefracted_tinted_thin_sheet_supported')
    if (any(split.get(k)is not True for k in required_true)or split.get('native_scene_renders')!=3
            or split.get('reference_pixels_or_ai_generated_images_used')is not False
            or split.get('alpha_representation')!='PNG_UNASSOCIATED_STRAIGHT_CHANNELS'
            or split.get('composition_space')!=COMPOSITION or split.get('denoising_policy')!=POLICY):
        raise ValueError('Three-pass transport state/opacity/denoising contract differs')
    passes=split.get('passes',[])
    if len(passes)!=3 or[row.get('kind')for row in passes]!=KINDS:
        raise ValueError('All three independently rendered native transport passes are required')
    checked=[]
    for row in passes:
        path=base.evidence_path(receipt_dir,row['file'],frame)
        info=base.png_info(path,width=width,height=height,bits=16,channels=4)
        if info['sha256']!=row.get('sha256')or info['bytes']!=row.get('bytes'):
            raise ValueError('Native alpha pass bytes differ')
        if (not isinstance(row.get('render_seconds'),(int,float))or not math.isfinite(row['render_seconds'])
                or row['render_seconds']<=0 or row.get('actor_non_camera_flags_preserved')is not True):
            raise ValueError('Native alpha pass timing or original ray flags missing')
        checked.append({'file':row['file'],**info,'render_seconds':row['render_seconds']})
    total=split.get('render_seconds')
    if not isinstance(total,(int,float))or not math.isfinite(total)or abs(sum(row['render_seconds']for row in passes)-total)>.000002:
        raise ValueError('All three native render times must be counted exactly once')
    before=base.read(base.evidence_path(receipt_dir,split['state_before_file'],frame))
    after=base.read(base.evidence_path(receipt_dir,split['state_after_file'],frame))
    if before!=after or base.canonical(before)!=split.get('state_before_sha256')or base.canonical(after)!=split.get('state_after_sha256'):
        raise ValueError('Native alpha before/after state restoration differs')
    if before['frame']!=frame or before['render']['resolution']!=[width,height,100]:
        raise ValueError('Native alpha state frame or dimensions differ')
    if any(row.get('type')=='MESH'and not row.get('polygon_material_indices_sha256')for row in before['objects']):
        raise ValueError('Native alpha mesh material indices are not fingerprinted')
    controls=before.get('native_alpha_render_controls',{})
    original=controls.get('cycles_denoising')
    if (not isinstance(original,bool)or not controls.get('view_layer_denoising')
            or[row.get('cycles_denoising')for row in passes]!=[original,False,False]):
        raise ValueError('Native alpha denoising changed the opaque environment or transparent contributions')
    pre_path=base.evidence_path(receipt_dir,split['occlusion_preflight_file'],frame);pre=base.read(pre_path)
    if (base.sha(pre_path)!=split['occlusion_preflight_sha256']or pre.get('frame')!=frame
            or pre.get('schema')!='CAR_NATIVE_UNREFRACTED_TRANSPORT_PREFLIGHT_R02'
            or pre.get('module_sha256')!=helper_sha256 or pre.get('core_module_sha256')!=module_sha256
            or pre.get('status')!='NATIVE_UNREFRACTED_TRANSPORT_SUPPORTED_ALL_OTHER_SURFACES_SEPARATED'
            or pre.get('refraction_supported')is not False or pre.get('unrefracted_tinted_thin_sheet_supported')is not True
            or pre.get('original_world_volume_absent')is not True or not pre.get('actor_original_emission_materials')
            or pre.get('unsupported_materials')!=split.get('unsupported_background_materials')
            or not pre.get('actor_envelopes')or not pre.get('native_material_classifications')):
        raise ValueError('Native transport material/geometry preflight identity differs')
    static=pre['static_projection']
    if static['camera_type']not in{'PERSP','ORTHO'}or static['dof']or static['motion_blur']:
        raise ValueError('Native alpha preflight admits unsupported projection')
    for row in pre['unsupported_materials']:
        proof=row['proof']
        if (row['could_occlude_actor']is not False or proof['proven_no_foreground_overlap']is not True
                or proof['unresolved_triangles']!=0 or proof['first_unresolved_triangles']
                or proof['screen_margin']!=.01 or proof['depth_margin']!=1e-5
                or sum(proof['separation_counts'].values())!=proof['selected_triangles']):
            raise ValueError('Native alpha unsupported foreground is unresolved')
        refined=proof['separation_counts'].get('SEPARATED_FROM_EVERY_ACTOR_CONTROL_ENVELOPE',0)
        if refined and(proof.get('refined_actor_count')!=len(pre['actor_envelopes'])
                or sum(proof.get('refined_pair_separation_counts',{}).values())!=refined*len(pre['actor_envelopes'])):
            raise ValueError('Native alpha foreground proof omits actor/triangle pairs')
    for obj in pre['native_material_classifications']:
        for slot in obj['slots']:
            mode=slot.get('mode')
            if mode not in{'OPAQUE','UNIT_TRANSPARENT','SCALAR_ALPHA','NATIVE_UNREFRACTED_THIN_SHEET','UNSUPPORTED'}:
                raise ValueError('Unknown native alpha material classification')
            if mode=='SCALAR_ALPHA':
                proof=slot['proof'];alpha=proof.get('alpha')
                if (proof.get('contract')!='DIRECT_PRINCIPLED_CONSTANT_ALPHA_NO_REFRACTION_R01'
                        or not isinstance(alpha,(int,float))or not math.isfinite(alpha)or not 0<=alpha<=1
                        or proof.get('alpha_linked')is not False or proof.get('transmission_weight')!=0.
                        or proof.get('volume')is not False or proof.get('displacement')is not False
                        or proof.get('refractive_or_colored_transmission')is not False):
                    raise ValueError('Native scalar opacity contract was broadened')
            if mode=='NATIVE_UNREFRACTED_THIN_SHEET':
                proof=slot['proof'];tint=proof.get('tint_rgba',[])
                if (proof.get('contract')not in{'NATIVE_CONSTANT_UNREFRACTED_TRANSPARENT_TINT_R02','NATIVE_UNREFRACTED_TINT_PLUS_ORIGINAL_OPAQUE_FRESNEL_R02'}
                        or len(tint)!=4 or any(not isinstance(x,(int,float))or not math.isfinite(x)or not 0<=x<=1 for x in tint)
                        or tint[3]!=1. or proof.get('refraction')is not False or proof.get('volume')is not False
                        or proof.get('displacement')is not False):
                    raise ValueError('Native tinted sheet contract was broadened')
                if proof.get('opaque_branch')is not None and(proof['opaque_branch']not in(1,2)
                        or proof.get('original_factor_geometry_and_backface_graph_copied_exactly')is not True
                        or not proof.get('mix_node')or not proof.get('opaque_node')):
                    raise ValueError('Native sheet original reflection/Fresnel graph was not retained')
    metrics=split.get('alpha_metrics',{})
    maximum=metrics.get('maximum_native_actor_alpha');minimum=metrics.get('minimum_native_actor_alpha')
    radiance=metrics.get('maximum_native_additive_linear_radiance')
    if (not isinstance(maximum,(int,float))or not math.isfinite(maximum)or maximum>1
            or not isinstance(minimum,(int,float))or not math.isfinite(minimum)or minimum<0
            or not isinstance(radiance,(int,float))or not math.isfinite(radiance)or radiance<0
            or metrics.get('colored_background_complement_approximated')is not False
            or metrics.get('native_original_background_and_reflections_in_black_base')is not True
            or metrics.get('zero_actor_coverage_environment_channels_preserved')is not True
            or metrics.get('native_rendered_channels_only')is not True or metrics.get('actor_visible_pixels',0)<=0):
        raise ValueError('Native transported alpha or original environment preservation failed')
    composite_path=base.evidence_path(receipt_dir,split['retained_composite_file'],frame)
    composite=base.png_info(composite_path,width=width,height=height,bits=8,channels=3)
    if (composite['sha256']!=split.get('retained_composite_sha256')or composite['sha256']!=split.get('composite_sha256')
            or composite['bytes']!=split.get('retained_composite_bytes')):
        raise ValueError('Native three-pass retained composite differs')
    local=base.read(base.evidence_path(receipt_dir,'receipts/display_split/F%06d/receipt.json'%frame,frame))
    if local!=split:raise ValueError('Independent native alpha receipt differs from original frame record')
    return {'passes':checked,'native_scene_renders':3,'render_seconds':total,
            'state_restored_exactly':True,'state_sha256':base.canonical(before),
            'occlusion_preflight_sha256':base.sha(pre_path),'occlusion_preflight_checked':True,
            'native_optical_method':method,'denoising_policy':POLICY,
            'retained_composite':{'file':split['retained_composite_file'],**composite}}
