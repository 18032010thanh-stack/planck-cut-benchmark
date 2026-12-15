"""Reject incomplete, changed, or broadened S10 native optical evidence."""
from pathlib import Path
import copy,sys,unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from car_references.infra import display_split_verification as check
from car_references.characters import display_alpha_verification_r01 as alpha_check
from car_references.characters.test_display_split_verification import HostVerificationTests as _HostFixture, png, dump

class AlphaHostCases(unittest.TestCase):
    _replan = _HostFixture._replan
    def setUp(self):
        self.frame=204
        _HostFixture.setUp(self)
        def remap(value):
            if isinstance(value,dict):return{k:remap(v)for k,v in value.items()}
            if isinstance(value,list):return[remap(v)for v in value]
            if isinstance(value,str):return value.replace('F000226','F000204').replace('frame_000226','frame_000204').replace('V01_S11','V01_S10')
            return 204 if type(value)is int and value==226 else value
        new=self.evidence.with_name('F000204');self.evidence.rename(new);self.evidence=new
        (self.output/'frames/frame_000226.png').rename(self.output/'frames/frame_000204.png')
        for name in('state','declaration','native','record'):
            setattr(self,name,remap(getattr(self,name)))
        # Restore intentional aliases after transforming each fixture record.
        self.record['builder_metadata']['character_display_split']=self.declaration
        self.record['builder_metadata']['character_display_split_native']=self.native
        self.record['character_display_split_native']=self.native
        self.state['native_alpha_render_controls']={'cycles_denoising':True,'view_layer_denoising':{'Fixture':True}}
        for name in('state.before.json','state.after.json'):dump(self.evidence/name,self.state)
        self.native.update(native_optical_method=alpha_check.METHOD,native_alpha_layer_helper_sha256='f'*64,
            native_scene_renders=3,render_seconds=3.,transmission_supported=True,composition_space=alpha_check.COMPOSITION,
            constant_scalar_alpha_supported=True,refraction_supported=False,unrefracted_tinted_thin_sheet_supported=True,
            denoising_policy=alpha_check.POLICY,original_environment_denoising_preserved=True,
            state_before_sha256=check.canonical(self.state),state_after_sha256=check.canonical(self.state),
            alpha_metrics={'maximum_native_actor_alpha':1.,'minimum_native_actor_alpha':0.,
                'maximum_native_additive_linear_radiance':.8,'colored_background_complement_approximated':False,'native_original_background_and_reflections_in_black_base':True,'zero_actor_coverage_environment_channels_preserved':True,
                'native_rendered_channels_only':True,'actor_visible_pixels':2})
        passes=[]
        for i,kind in enumerate(alpha_check.KINDS):
            name='native_layer%d.png'%i;info=png(self.evidence/name,16,4)
            passes.append({'file':self._file(name),'kind':kind,'render_seconds':1.,**info,
                           'cycles_denoising':i==0,'actor_non_camera_flags_preserved':True})
        self.native['passes']=passes
        self.declaration.update(transmission_supported=True,native_optical_method=alpha_check.METHOD,native_alpha_layer_helper_sha256='f'*64)
        self.plan['source_hashes']['car_references/characters/display_alpha_layers_r01.py']='f'*64
        self.record['render_seconds']=3.;self.record['shot']='V01_S10';self._replan()
        self.preflight={'schema':'CAR_NATIVE_UNREFRACTED_TRANSPORT_PREFLIGHT_R02','frame':204,'module_sha256':'f'*64,'core_module_sha256':'c'*64,
            'status':'NATIVE_UNREFRACTED_TRANSPORT_SUPPORTED_ALL_OTHER_SURFACES_SEPARATED',
            'refraction_supported':False,'unrefracted_tinted_thin_sheet_supported':True,'original_world_volume_absent':True,
            'actor_original_emission_materials':[{'object':'UNIT_TEST_NATIVE_ACTOR','surface':'DIRECT_OPAQUE_EMISSION'}],
            'actor_envelopes':[{'object':'UNIT_TEST_NATIVE_ACTOR'}],'unsupported_materials':[],
            'static_projection':{'camera_type':'PERSP','dof':False,'motion_blur':False},
            'native_material_classifications':[{'object':'UNIT_TEST_ALPHA_FOREGROUND','slots':[{'mode':'SCALAR_ALPHA','proof':{
                'contract':'DIRECT_PRINCIPLED_CONSTANT_ALPHA_NO_REFRACTION_R01','alpha':.75,'alpha_linked':False,
                'transmission_weight':0.,'volume':False,'displacement':False,'refractive_or_colored_transmission':False}}]}]}
        self._write_preflight()
        from car_references.video01 import mall_appearance_refinement as mall
        recipe=mall.finishing_recipe(204);module_sha=check.sha(mall.__file__)
        self.plan['source_hashes']['car_references/video01/mall_appearance_refinement.py']=module_sha
        self.record['builder_metadata']['mall_appearance_refinement']={
            'applied':True,'frame':204,'shot':10,'module_sha256':module_sha,
            'display_finishing_recipe':recipe,'display_finishing_applied_in_scene':False}
        self.record['mall_display_finishing']={**recipe,'applied':True,'module_sha256':module_sha,
            'pass_role':'main_beauty','width':2,'height':1,'mode':'RGB',
            'input_sha256':self.native['composite_sha256'],'output_sha256':'a'*64,
            'alpha_sha256_before':None,'alpha_sha256_after':None,'idempotent_existing_output':False,
            'transmission_range':[.9,1.],'film_only_min_transmission':.99,
            'status':'DISPLAY_FINISH_APPLIED_NATIVE_AND_MOTION_QA_PENDING'}
        self.record['mall_display_finishing'].update(width=self.plan['request']['width'],height=self.plan['request']['height'])
        self.record['display_fade_finishing']['input_sha256']='a'*64
        self._replan()

    def _file(self,name):return 'receipts/display_split/F%06d/'%self.frame+name
    def _write_preflight(self):
        dump(self.evidence/'preflight.json',self.preflight);self.native['occlusion_preflight_sha256']=check.sha(self.evidence/'preflight.json')
    def run_check(self):
        dump(self.evidence/'receipt.json',self.native)
        return check.verify_artifacts(self.record,self.output,plan=self.plan,frame=self.frame,run_id='UNIT_TEST_RUN',run_attempt='1')

    def _s22_fixture(self,frame=475):
        def remap(value):
            if isinstance(value,dict):return{k:remap(v)for k,v in value.items()}
            if isinstance(value,list):return[remap(v)for v in value]
            if isinstance(value,str):return value.replace('F000204','F%06d'%frame).replace('frame_000204','frame_%06d'%frame).replace('V01_S10','V01_S22')
            return frame if type(value)is int and value==204 else value
        new=self.evidence.with_name('F%06d'%frame);self.evidence.rename(new);self.evidence=new
        (self.output/'frames/frame_000204.png').rename(self.output/'frames'/('frame_%06d.png'%frame))
        self.frame=frame
        for name in('state','declaration','native','record','preflight'):
            setattr(self,name,remap(getattr(self,name)))
        self.record['builder_metadata']['character_display_split']=self.declaration
        self.record['builder_metadata']['character_display_split_native']=self.native
        self.record['character_display_split_native']=self.native
        for row in(self.declaration,self.native):row['native_optical_method']=alpha_check.S22_METHOD
        self.record['builder_metadata'].pop('mall_appearance_refinement')
        self.record.pop('mall_display_finishing')
        self.record['display_fade_finishing']['input_sha256']=self.native['composite_sha256']
        for name in('state.before.json','state.after.json'):dump(self.evidence/name,self.state)
        self.native['state_before_sha256']=self.native['state_after_sha256']=check.canonical(self.state)
        self._write_preflight()

    def test_s10_three_pass_host_fixture_preserves_nonacceptance(self):
        r=self.run_check();self.assertEqual(r['native_passes']['native_scene_renders'],3);self.assertFalse(r['native_image_visual_pass'])
    def test_s10_helper_must_match_immutable_source(self):
        self.plan['source_hashes']['car_references/characters/display_alpha_layers_r01.py']='0'*64;self._replan()
        with self.assertRaisesRegex(ValueError,'immutable source plan'):self.run_check()
    def test_s10_native_transport_render_cannot_be_missing(self):
        self.native['passes'].pop()
        with self.assertRaisesRegex(ValueError,'three independently'):self.run_check()
    def test_s10_all_three_times_counted(self):
        self.native['render_seconds']=2.
        with self.assertRaisesRegex(ValueError,'three native render times'):self.run_check()
    def test_s10_independently_denoised_transparent_pass_rejected(self):
        self.native['passes'][2]['cycles_denoising']=True
        with self.assertRaisesRegex(ValueError,'denoising'):self.run_check()
    def test_s10_actual_foreground_refraction_contract_cannot_expand(self):
        self.preflight['native_material_classifications'][0]['slots'][0]['proof']['transmission_weight']=.1;self._write_preflight()
        with self.assertRaisesRegex(ValueError,'opacity contract'):self.run_check()
    def test_s10_invalid_transported_alpha_rejected(self):
        self.native['alpha_metrics']['maximum_native_actor_alpha']=1.01
        with self.assertRaisesRegex(ValueError,'transported alpha'):self.run_check()
    def test_s10_unrestored_denoising_rejected(self):
        after=copy.deepcopy(self.state);after['native_alpha_render_controls']['cycles_denoising']=False;dump(self.evidence/'state.after.json',after)
        self.native['state_after_sha256']=check.canonical(after)
        with self.assertRaisesRegex(ValueError,'state restoration'):self.run_check()

    def test_real_mall_step_is_verified_before_fade_without_quality_acceptance(self):
        result=self.run_check()
        self.assertTrue(result['mall_finishing_step']['source_bound_recipe_checked'])
        self.assertFalse(result['mall_finishing_step']['pixel_regeneration_claimed'])
        self.assertFalse(result['native_image_visual_pass'])

    def test_missing_required_mall_step_cannot_be_omitted(self):
        self.record.pop('mall_display_finishing')
        with self.assertRaisesRegex(ValueError,'mall finishing source'):self.run_check()

    def test_mall_recipe_cannot_change_between_source_and_finish(self):
        self.record['mall_display_finishing']['tone_k']=.36
        with self.assertRaisesRegex(ValueError,'mall finishing source'):self.run_check()

    def test_mall_module_must_be_in_original_plan(self):
        self.plan['source_hashes']['car_references/video01/mall_appearance_refinement.py']='0'*64;self._replan()
        with self.assertRaisesRegex(ValueError,'mall finishing source'):self.run_check()

    def test_mall_step_cannot_bypass_native_input_or_fade_output(self):
        self.record['mall_display_finishing']['input_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'mall finishing source'):self.run_check()
        self.record['mall_display_finishing']['input_sha256']=self.native['composite_sha256']
        self.record['display_fade_finishing']['input_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'composite/fade/title'):self.run_check()

    def test_s22_has_explicit_source_bound_method_and_no_mall_grade(self):
        self._s22_fixture()
        r=self.run_check()
        self.assertEqual(r['native_passes']['native_optical_method'],alpha_check.S22_METHOD)
        self.assertIsNone(r['mall_finishing_step'])
        self.assertFalse(r['native_image_visual_pass'])

    def test_s22_cannot_relabel_the_s10_method(self):
        self._s22_fixture()
        self.declaration['native_optical_method']=alpha_check.METHOD
        with self.assertRaisesRegex(ValueError,'immutable source plan'):self.run_check()

    def test_s22_cannot_enable_refracting_glass(self):
        self._s22_fixture(489)
        self.native['refraction_supported']=True
        with self.assertRaisesRegex(ValueError,'refraction acceptance'):self.run_check()

    def test_s22_does_not_expand_to_retained_later_frames(self):
        self._s22_fixture(490)
        with self.assertRaisesRegex(ValueError,'outside'):self.run_check()


if __name__=='__main__':
    unittest.main()
