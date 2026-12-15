"""Isolated multi-role method stills using the existing native source libraries.

This entry never creates or consumes a production ENV_PASS. The ordinary
production builder is unchanged. Its concrete binding body is reused below,
byte-bound to the reviewed helper, with native diagnostic drawings instead of
production activation. Existing assemblers reject every such method frame.
"""
from __future__ import annotations
import hashlib
import json
import math
import os
from pathlib import Path

FRAMES=frozenset((6,102,116,136,226,241,273,285,395,410,425,496,500))
REFERENCE_SHA256='f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
ROOT=Path(__file__).resolve().parents[2]
ADMISSION=Path(__file__).with_name('MULTI_ROLE_METHOD_ADMISSION_R07.json')

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def validate_admission(frame, shot_id, *, root=ROOT, admission_path=ADMISSION):
    if type(frame) is not int or frame not in FRAMES:
        raise ValueError('Multi-role method frame is outside its exact reviewed allowlist')
    data=json.loads(Path(admission_path).read_text())
    if (data.get('schema')!='CAR_V01_MULTI_ROLE_METHOD_ADMISSION_R07'
            or data.get('status')!='SCOPED_NATIVE_DIAGNOSTICS_ONLY_ENVIRONMENT_GATE_UNCHANGED'
            or data.get('source_sha256')!=REFERENCE_SHA256
            or data.get('frames')!=sorted(FRAMES)
            or data.get('frame_count')!=623 or data.get('fps')!=24
            or any(data.get(k) is not False for k in ('environment_gate_pass','character_method_pass',
                   'final_video_pass','caption_integration_included'))
            or data.get('full_video_qa_rounds_added')!=0):
        raise ValueError('Method admission cannot claim a production or complete quality gate')
    root=Path(root)
    # Same complete dependency selection as the native environment assembler,
    # including JSON geometry/motion data and the exact renderer/font files.
    names={str(p.relative_to(root)) for directory in ('car_references/video01','car_references/infra')
           for p in (root/directory).rglob('*') if p.is_file() and p.suffix in {'.py','.json','.sh'}}
    fixed={'car_references/assets/manifest.json','car_references/spec/VIDEO_01_SHOTS.json',
           'shared/tools/render_profile.py','shared/fonts/FONT_MANIFEST.json',
           'shared/fonts/LuckiestGuy-Regular.ttf','shared/fonts/Montserrat_700Bold.ttf'}
    actual={name:sha(root/name) for name in sorted(names|fixed)}
    if actual!=data.get('environment_source_hashes'):
        raise ValueError('Native environment dependencies changed after scoped method review')
    records=[row for row in data.get('frame_evidence',[]) if row.get('frame')==frame]
    if (len(records)!=1 or records[0].get('shot_id')!=shot_id
            or records[0].get('source_current_visual_review',{}).get('actually_viewed') is not True):
        raise ValueError('Exact source/native frame review is missing or belongs to another shot')
    item=records[0]
    native=item.get('native_environment_provenance',{})
    if (native.get('frame')!=frame or not native.get('original_run_id')
            or len(native.get('sha256',''))!=64 or native.get('samples')!=32
            or [native.get('width'),native.get('height')]!=[720,1280]):
        raise ValueError('Retained exact native environment provenance is incomplete')
    helper=(root/'car_references/characters/production_r03.py').read_text()
    first=helper.index('        contacts = []',helper.index('def build_actors('))
    last=helper.index('\n    bpy.context.view_layer.update()',first)
    if hashlib.sha256(helper[first:last].encode()).hexdigest()!=data['production_binding_body_sha256']:
        raise ValueError('Shared production contact implementation changed; refresh this method entry')
    from .production_r03 import inspect_frame_coverage
    coverage=inspect_frame_coverage(frame,shot_id)
    expected=[(r['actor_id'],r['drawing_id']) for r in item['source_role_specs']]
    observed=[(r['actor_id'],r['drawing_id']) for r in coverage['roles']]
    if coverage['missing'] or observed!=expected:
        raise ValueError('Source-visible roles or their reviewed drawing IDs differ')
    return data,item,coverage

def apply_scoped_method(scene,result,frame):
    if os.environ.get('GITHUB_ACTIONS')!='true':
        raise RuntimeError('Native diagnostic construction requires genuine GitHub Blender execution')
    if result.get('character_activation') or result.get('character_production'):
        raise RuntimeError('Method diagnostics cannot consume or imitate production activation')
    if result.get('frame')!=frame:
        raise ValueError('Native environment and diagnostic source frames differ')
    admission_data,evidence,coverage=validate_admission(frame,result.get('shot_id'))
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    from .production_r03 import _library_spec,_prepare_native_binding,_camera_signature,_matrix,_depth
    from .library_native_r03 import build_native_diagnostic
    from .contact_planes_r02 import bind_group_to_contact_plane
    from .native_candidate import export_landmarks
    bpy.context.view_layer.update()
    camera_before=_camera_signature(scene)
    existing={obj.name:_matrix(obj) for obj in scene.objects}
    prepared=[]
    for role in coverage['roles']:
        spec=_library_spec(role['actor_id'],result['shot_id'],frame)
        if spec.get('source_sha256')!=REFERENCE_SHA256:
            raise ValueError('Drawing belongs to another source video')
        prepared.append((role,spec,_prepare_native_binding(scene,spec)))
    receipts=[]
    drawings=[]
    for role,spec,binding in prepared:
        drawing,receipt=build_native_diagnostic(scene,frame,role['actor_id'],spec,binding['depth_m'])
        drawings.append(drawing)
        contacts = []
        if binding["kind"]=="NATIVE_GROUNDED_VERTICAL_ART_PLANE":
            from .grounded_actor_plane_r03 import bind
            contacts.append(bind(scene,drawing,spec,binding))
        elif binding["kind"]=="NATIVE_SINGLE_VISIBLE_SOLE_ART_PLANE":
            from .single_sole_actor_plane_r03 import bind
            contacts.append(bind(scene,drawing,spec,binding))
        elif binding["kind"]=="NATIVE_KNEELING_GROUND_AND_TOOL_PLANES":
            from .kneeling_actor_plane_r03 import bind
            contacts.append(bind(scene,drawing,spec,binding))
        elif binding["kind"]=="NATIVE_SEATED_OUTLINE_AND_PANEL_CONTACTS":
            from .seated_actor_plane_r03 import bind
            contacts.append(bind(scene,drawing,spec,binding))
        elif binding["kind"]=="NATIVE_AIRBORNE_VERTICAL_ART_PLANE":
            from .vertical_actor_plane_r03 import bind
            contacts.append(bind(scene,drawing,spec,binding))
        if binding["kind"]=="NATIVE_F496_LAYERED_DRIVING_CONTACT_ART":
            from .driving_contact_art_r10 import bind
            contacts.append(bind(scene,drawing,spec,binding))
        if binding["kind"]=="NATIVE_S20_LEANING_WINDOW_ART_PLANE":
            from .window_lean_art_r08 import bind
            contacts.append(bind(scene,drawing,spec,binding))
        handled_contacts=set()
        if spec.get("articulated_panel_contact"):
            from .seated_panel_articulation_r04 import adapt_panel_contact
            adapted_contact=adapt_panel_contact(scene,drawing,spec,binding)
            contacts.append(adapted_contact)
            handled_contacts.update(adapted_contact["handled_contact_groups"])
        for plane in binding["planes"]:
            if plane["group"] in handled_contacts:continue
            # Ground conversion already scaled ink from the original art
            # depth. Restore that baseline before the second projection so
            # a hand's bevel does not get scaled twice by two target depths.
            group=drawing.groups[plane["group"]]
            for obj in drawing.layers:
                if (obj.parent==group and obj.get("shape_role")=="ink stroke"
                        and "ground_art_original_bevel_depth" in obj):
                    obj.data.bevel_depth=float(obj["ground_art_original_bevel_depth"])
            data = bind_group_to_contact_plane(drawing,plane["group"],plane["point"],
                                              plane["normal"],plane["clearance_m"])
            data.update({"native_surface_object":plane["mesh"].name,"native_surface_polygon":plane["polygon"]})
            contacts.append(data)
        receipt["landmarks"] = export_landmarks(drawing,spec,spec["measured_placement"])
        if "cash_anchor" in binding:
            point = binding["cash_anchor"].matrix_world.translation
            hand = Vector(receipt["landmarks"]["cash_pinch"]["world_m"])
            uv = world_to_camera_view(scene,scene.camera,point)
            hand_uv = receipt["landmarks"]["cash_pinch"]["image_uv_top_left"]
            error = math.hypot((uv.x-hand_uv[0])*540.0,(1.0-uv.y-hand_uv[1])*960.0)
            if error>.05:
                raise RuntimeError("Source cash pinch and native bundle diverge in projection")
            contacts.append({"kind":"NATIVE_CASH_ANCHOR_TO_AUTHORED_HAND",
                "native_anchor":binding["cash_anchor"].name,"projection_error_canvas":error,
                "native_cash_point_world_m":list(point),"authored_hand_point_world_m":list(hand),
                "cash_behind_hand_camera_depth_m":_depth(scene,point)-_depth(scene,hand),
                "surface_triangle_verified":False,"contact_pass":False})
        receipt["contact_bindings"] = contacts
        if binding.get("held_cash_actor_depth"):
            receipt["held_cash_actor_depth"] = binding["held_cash_actor_depth"]
        if binding.get("source_crop_actor_depth"):
            receipt["source_crop_actor_depth"] = binding["source_crop_actor_depth"]
        if spec.get("ground_source_evidence"):
            receipt["ground_source_observations"] = spec["ground_source_evidence"]
            receipt["visible_ground_contact_pass"] = False
        receipt["visible_part_scope"] = role["visible_part_scope"]
        receipt["placement_evidence"] = spec["placement_evidence"]
        receipt["native_visibility_quality_pass"] = False
        drawing.root["actor_receipt_json"] = json.dumps(receipt,sort_keys=True)
        receipts.append(receipt)

    bpy.context.view_layer.update()
    if _camera_signature(scene)!=camera_before:
        raise RuntimeError('Scoped actor method moved the native environment camera')
    changed=[name for name,matrix in existing.items()
             if name not in scene.objects or _matrix(scene.objects[name])!=matrix]
    if changed:
        raise RuntimeError('Scoped actor method moved a protected native object: '+repr(changed[:8]))
    if len(receipts)!=len(coverage['roles']) or any(r.get('pose_diagnostic_only') is not True for r in receipts):
        raise RuntimeError('All observed roles must remain explicit native diagnostics')
    summary={'schema':'CAR_V01_MULTI_ROLE_NATIVE_METHOD_R07','frame':frame,'shot_id':result['shot_id'],
        'source_sha256':REFERENCE_SHA256,'pose_diagnostic_only':True,'character_method_pass':False,
        'environment_gate_pass':False,'final_video_pass':False,'native_visual_pass':False,
        'native_motion_pass':False,'contact_pass':False,'full_video_qa_rounds_added':0,
        'actors':receipts,'visible_role_count':len(receipts),'all_reviewed_roles_built':True,
        'environment_transforms_unchanged':True,'protected_native_object_count':len(existing),
        'environment_camera_sha256':hashlib.sha256(json.dumps(camera_before,sort_keys=True).encode()).hexdigest(),
        'admission_sha256':sha(ADMISSION),'production_binding_body_sha256':admission_data['production_binding_body_sha256'],
        'retained_native_environment':evidence['native_environment_provenance'],
        'source_frame_observation':evidence['source_current_visual_review'],
        'remaining_diagnostic_checks':evidence['diagnostic_checks'],
        'caption_integration_included':False,
        'foundation_status':'NATIVE_MULTI_ROLE_METHOD_NOT_ENVIRONMENT_OR_CHARACTER_ACCEPTANCE'}
    result['pose_diagnostic_only']=True
    result['character_method_canary']=summary
    result['character_method_pass']=False
    scene['pose_diagnostic_only']=True
    scene['character_method_canary_json']=json.dumps(summary,sort_keys=True)
    for drawing in drawings:
        drawing.root['canary_receipt_json']=json.dumps(summary,sort_keys=True)
    return summary
