"""Synthetic host-failure fixtures; these are never native render evidence."""
import copy
import json
from pathlib import Path
import struct
import tempfile
import unittest
import zlib
from car_references.characters import display_split_r01 as split
from car_references.infra import display_split_verification as check
from car_references.infra.character_activation import REFERENCE_SHA256


def dump(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,sort_keys=True)+'\n')


def png(path,bits=8,channels=3):
    def chunk(kind,payload):
        return struct.pack('>I',len(payload))+kind+payload+struct.pack('>I',zlib.crc32(kind+payload)&0xffffffff)
    raw=b''.join(b'\0'+b'\xff'*(2*channels*(bits//8))for _ in range(2))
    data=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',2,2,bits,6 if channels==4 else 2,0,0,0))
    data+=chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')
    path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    return {'sha256':check.sha(path),'bytes':len(data)}


class HostVerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='UNIT_TEST_DISPLAY_SPLIT_')
        self.addCleanup(self.temp.cleanup)
        self.output=Path(self.temp.name);self.evidence=self.output/'receipts/display_split/F000226'
        self.evidence.mkdir(parents=True)
        self.activation={'mode':'V01_CHARACTER_PRODUCTION','environment_gate':'PASS','environment_gate_id':'UNIT_TEST_ONLY',
            'environment_gate_file':'car_references/qa/UNIT_TEST_ONLY.json','environment_gate_sha256':'a'*64,
            'reference_sha256':REFERENCE_SHA256,'validated_environment_dependencies':229,
            'acceptance_origin':'RECORDED_ACTUAL_REVIEW_NOT_INFERRED_FROM_RENDER_SUCCESS'}
        request={'stage':'actor_canary','width':2,'height':2,'samples':32,'save_blend':True,
            'character_activation':{'mode':self.activation['mode'],'gate_file':self.activation['environment_gate_file'],'gate_id':'UNIT_TEST_ONLY'}}
        self.plan={'schema':'UNIT_TEST_ONLY','request':request,'git_sha':'b'*40,'builder_module':'car_references.video01.environment',
            'source_hashes':{'car_references/characters/display_split_r01.py':'c'*64,self.activation['environment_gate_file']:'a'*64},
            'character_activation':self.activation}
        self._replan()
        self.view=dict(split.STANDARD,view_transform='AgX',look='AgX - Medium High Contrast')
        self.state={'frame':226,'view':self.view,'render':{'resolution':[2,2,100],'samples':32,'engine':'CYCLES','device':'CPU'},
            'objects':[{'name':'UNIT_TEST_NATIVE_ACTOR','type':'MESH','polygon_material_indices_sha256':'d'*64}]}
        for name in ['state.before.json','state.after.json']:dump(self.evidence/name,self.state)
        preflight={'schema':'CAR_NATIVE_DISPLAY_SPLIT_OCCLUSION_PROOF_R01','frame':226,'module_sha256':'c'*64,
            'status':'ALL_UNSUPPORTED_SURFACES_PROVED_OUTSIDE_OR_BEHIND_ACTOR','transmission_supported':False,
            'unsupported_materials':[],'actor_envelopes':[{'object':'UNIT_TEST_NATIVE_ACTOR'}],
            'static_projection':{'camera_type':'PERSP','dof':False,'motion_blur':False}}
        dump(self.evidence/'preflight.json',preflight)
        passes=[]
        for name,kind,seconds in [('environment_agx.png',check.KINDS[0],1.25),('actor_standard_rgba.png',check.KINDS[1],.75)]:
            info=png(self.evidence/name,16,4)
            passes.append({'file':self._file(name),'kind':kind,'render_seconds':seconds,**info})
        composite=png(self.evidence/'composite_before_finishing.png')
        final=png(self.output/'frames/frame_000226.png')
        saved=self.output/'scenes/UNIT_TEST_ONLY.blend';saved.parent.mkdir(parents=True);saved.write_bytes(b'UNIT TEST, NOT A BLENDER SOURCE SCENE')
        self.snapshot={'file':saved.name,'sha256':check.sha(saved),'status':'PACKED_REOPENED_FRAME_SCENE_NOT_FULL_ANIMATION_PROOF'}
        self.native={'schema':check.SCHEMA,'frame':226,'scope':split.PRODUCTION_SCOPE,'production_actors':True,'pose_diagnostic_only':False,
            'consumed_environment_activation':self.activation,'execution_environment':'GITHUB_ACTIONS_BLENDER',
            'native_scene_renders':2,'render_seconds':2.,'passes':passes,'runtime_state_restored_exactly':True,
            'original_saved_scene_preserved':True,'actor_non_camera_ray_flags_preserved':True,'camera_geometry_dof_motion_unchanged':True,
            'foreground_unsupported_materials_rejected':True,'reference_pixels_or_ai_generated_images_used':False,
            'alpha_representation':'PNG_UNASSOCIATED_STRAIGHT_CHANNELS','composition_space':'DISPLAY_LINEAR_SRGB_STANDARD_OVER',
            'occlusion_preflight_file':self._file('preflight.json'),'occlusion_preflight_sha256':check.sha(self.evidence/'preflight.json'),
            'unsupported_background_materials':[],'state_before_file':self._file('state.before.json'),
            'state_after_file':self._file('state.after.json'),'state_before_sha256':check.canonical(self.state),'state_after_sha256':check.canonical(self.state),
            'retained_composite_file':self._file('composite_before_finishing.png'),'retained_composite_sha256':composite['sha256'],
            'retained_composite_bytes':composite['bytes'],'composite_sha256':composite['sha256'],
            'original_saved_scene':saved.name,'original_saved_scene_sha256':self.snapshot['sha256'],
            **{key:False for key in ['visual_pass','motion_pass','contact_pass','environment_gate_pass','final_video_pass','transmission_supported']}}
        calibration={'signature':'UNIT_TEST_PALETTE','colors':{'red':{'max_channel_error_8bit':0.}},
            'maximum_permitted_channel_error_8bit':.75,'all_roles_within_numeric_tolerance':True,
            'view':{k:split.STANDARD[k]for k in ['view_transform','look','exposure','gamma','display_device']}}
        actor={'actor_id':'owner','environment_gate_id':'UNIT_TEST_ONLY','display_palette_calibration':calibration}
        coverage={'schema':'CAR_V01_ACTOR_PRODUCTION_R03','frame':226,'environment_gate_id':'UNIT_TEST_ONLY','actors':[actor],
            'actor_stage_processed':True,'actor_content_included':True,
            'visible_coverage':{'expected_actor_roles':1,'built_actor_roles':1,'all_required_drawings_and_bindings_built':True}}
        self.declaration={'schema':check.SCHEMA,'frame':226,'shot_id':'V01_S11','scope':split.PRODUCTION_SCOPE,
            'production_actors':True,'pose_diagnostic_only':False,'consumed_environment_activation':self.activation,'module_sha256':'c'*64,
            'temporary_build_view_restored':True,'original_palette_targets_unchanged':True,'actor_view':split.STANDARD,
            'environment_view':self.view,'actor_objects':['UNIT_TEST_NATIVE_ACTOR'],
            'native_palette_roundtrips':[{'actor_id':'owner','signature':calibration['signature'],'colors':calibration['colors'],
                                        'maximum_permitted_channel_error_8bit':.75}],
            **{key:False for key in ['environment_gate_pass','final_video_pass','transmission_supported','full_sequence_pass']}}
        self.record={'frame_zero_based':226,'blender_frame':226,'shot':'V01_S11','width':2,'height':2,'samples':32,'engine':'CYCLES','device':'CPU',
            'source':{'plan_id':self.plan['plan_id'],'git_sha':self.plan['git_sha'],'run_id':'UNIT_TEST_RUN','run_attempt':'1','builder_module':self.plan['builder_module']},
            'builder_metadata':{'character_display_split':self.declaration,'character_display_split_native':self.native,'character_production':coverage},
            'character_display_split_native':self.native,'render_seconds':2.,'scene_snapshot':self.snapshot,
            'native_main_beauty_sha256':composite['sha256'],'display_fade_finishing':{'alpha':1.,'input_sha256':composite['sha256'],'output_sha256':composite['sha256']},
            'title_overlay':{'raw_beauty_sha256':composite['sha256'],'final_png_sha256':final['sha256']},**final}

    def _file(self,name):return 'receipts/display_split/F000226/'+name
    def _replan(self):
        self.plan.pop('plan_id',None);self.plan['plan_id']=check.canonical(self.plan)
        if hasattr(self,'record'):self.record['source']['plan_id']=self.plan['plan_id']
    def run_check(self):
        dump(self.evidence/'receipt.json',self.native)
        return check.verify_artifacts(self.record,self.output,plan=self.plan,frame=226,run_id='UNIT_TEST_RUN',run_attempt='1')

    def test_complete_production_evidence_checks_without_quality_acceptance(self):
        result=self.run_check()
        self.assertEqual(result['environment_gate_id_consumed'],'UNIT_TEST_ONLY')
        self.assertFalse(result['native_image_visual_pass']);self.assertFalse(result['motion_contact_pass'])
        self.assertEqual(result['native_passes']['native_scene_renders'],2)

    def test_missing_native_pass_file_rejected(self):
        (self.evidence/'actor_standard_rgba.png').unlink()
        with self.assertRaises(FileNotFoundError):self.run_check()

    def test_tampered_native_pass_crc_rejected(self):
        p=self.evidence/'actor_standard_rgba.png';b=bytearray(p.read_bytes());b[-1]^=1;p.write_bytes(b)
        with self.assertRaisesRegex(ValueError,'CRC'):self.run_check()

    def test_wrong_pass_hash_rejected(self):
        self.native['passes'][1]['sha256']='e'*64
        with self.assertRaisesRegex(ValueError,'pass bytes'):self.run_check()

    def test_missing_or_duplicate_pass_time_rejected(self):
        self.native['render_seconds']=1.25
        with self.assertRaisesRegex(ValueError,'times'):self.run_check()

    def test_original_material_indices_or_state_cannot_change(self):
        state=copy.deepcopy(self.state);state['objects'][0]['polygon_material_indices_sha256']='e'*64
        dump(self.evidence/'state.after.json',state);self.native['state_after_sha256']=check.canonical(state)
        with self.assertRaisesRegex(ValueError,'state or before/after'):self.run_check()

    def test_production_cannot_relabel_method_native_passes(self):
        self.native['scope']=split.METHOD_SCOPE;self.native['pose_diagnostic_only']=True;self.native['production_actors']=False
        with self.assertRaisesRegex(ValueError,'identity'):self.run_check()

    def test_gate_hash_remains_bound_to_immutable_plan(self):
        self.plan['source_hashes'][self.activation['environment_gate_file']]='e'*64;self._replan()
        with self.assertRaisesRegex(ValueError,'acceptance file'):self.run_check()

    def test_changed_module_source_rejected(self):
        self.declaration['module_sha256']='e'*64
        with self.assertRaisesRegex(ValueError,'immutable plan'):self.run_check()

    def test_missing_declaration_cannot_fall_back_to_single_agx_beauty(self):
        del self.record['builder_metadata']['character_display_split']
        with self.assertRaisesRegex(ValueError,'lacks'):self.run_check()

    def test_caption_chain_is_included_after_title(self):
        self.record['caption_overlay']={'frame_zero_based':226,'stage':'actor_canary','input_sha256':self.record['title_overlay']['final_png_sha256'],
            'final_png_sha256':self.record['sha256']}
        self.assertTrue(self.run_check()['dialogue_step_present'])
        self.record['caption_overlay']['input_sha256']='e'*64
        with self.assertRaisesRegex(ValueError,'dialogue'):self.run_check()

    def test_original_snapshot_bytes_cannot_change(self):
        (self.output/'scenes/UNIT_TEST_ONLY.blend').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'scene bytes changed'):self.run_check()

    def test_method_requires_no_production_activation_and_stays_diagnostic(self):
        self.plan.pop('character_activation');self.plan['request'].pop('character_activation')
        self.plan['request'].update(stage='env_canary',character_method_diagnostic_frames=[226]);self._replan()
        metadata=self.record['builder_metadata'];coverage=metadata.pop('character_production')
        metadata.update(pose_diagnostic_only=True,character_method_canary={'actors':coverage['actors']})
        for row in (self.declaration,self.native):row.update(scope=split.METHOD_SCOPE,pose_diagnostic_only=True,production_actors=False,consumed_environment_activation=None)
        result=self.run_check();self.assertEqual(result['scope'],split.METHOD_SCOPE);self.assertIsNone(result['environment_gate_id_consumed'])

    def test_ordinary_frame_is_unchanged_but_stray_split_is_rejected(self):
        self.assertIsNone(check.verify_artifacts({},self.output,plan=self.plan,frame=218,run_id='UNIT_TEST_RUN',run_attempt='1'))
        with self.assertRaisesRegex(ValueError,'outside'):
            check.verify_artifacts(self.record,self.output,plan=self.plan,frame=218,run_id='UNIT_TEST_RUN',run_attempt='1')

    def test_downloaded_valid_frame_does_not_promote_its_failed_original_job(self):
        self.run_check()
        receipts=self.output/'receipts';plan_path=self.output/'unit_plan.json'
        dump(plan_path,self.plan);dump(receipts/'frame_records.json',[self.record])
        dump(receipts/'job_receipt.json',{'plan_id':self.plan['plan_id'],'git_sha':self.plan['git_sha'],
            'run_id':'UNIT_TEST_RUN','run_attempt':'1','expected_frames':[226,227],
            'status':'FAILED_PARTIAL_OUTPUT_PRESERVED','scene_files':[self.snapshot]})
        result=check.verify_downloaded(receipts,plan_path,self.output/'frames/frame_000226.png',226)
        self.assertEqual(result['original_job_status_preserved'],'FAILED_PARTIAL_OUTPUT_PRESERVED')
        self.assertFalse(result['entire_job_success_claimed'])


if __name__=='__main__':unittest.main()
