"""Scope/restore tests only; no GitHub actor producer is spoofed or invoked."""
from types import SimpleNamespace
import unittest
from car_references.characters import display_split_r01 as split
from car_references.infra.character_activation import REFERENCE_SHA256


def activation():
    return {'mode':'V01_CHARACTER_PRODUCTION','environment_gate':'PASS','environment_gate_id':'UNIT_TEST_ONLY',
        'environment_gate_file':'car_references/qa/UNIT_TEST_ONLY.json','environment_gate_sha256':'a'*64,
        'reference_sha256':REFERENCE_SHA256,'validated_environment_dependencies':229,
        'acceptance_origin':'RECORDED_ACTUAL_REVIEW_NOT_INFERRED_FROM_RENDER_SUCCESS'}


class ProductionScopeTests(unittest.TestCase):
    def test_exact_visible_frames_exclude_dips_and_other_shots(self):
        self.assertEqual(split.PRODUCTION_FRAMES, frozenset(range(204,218))|frozenset(range(219,233))|frozenset(range(234,247))|frozenset(range(279,291))|frozenset(range(293,333))|frozenset(range(475,490)))
        self.assertEqual(len(split.PRODUCTION_FRAMES),108)
        self.assertEqual(split.FRAMES,frozenset((226,241,285)))
        for frame in (203,218,233,247,278,291,292,333,334,388,474,490,496):
            with self.subTest(frame=frame),self.assertRaisesRegex(ValueError,'explicit source-visible'):
                split.build_production_under_standard(None,{'shot_id':'V01_S11','character_activation':activation()},frame,None)

    def test_added_frames_keep_exact_shot_and_method_boundaries(self):
        for frame in tuple(range(204,218)) + tuple(range(293,333)) + tuple(range(475,490)):
            expected = 'V01_S10' if frame <= 217 else 'V01_S16' if frame <= 332 else 'V01_S22'
            with self.subTest(frame=frame):
                self.assertEqual(split.PRODUCTION_SHOTS[frame],expected)
                with self.assertRaisesRegex(ValueError,'explicit source-visible'):
                    split.build_production_under_standard(None,{'shot_id':'V01_S11','character_activation':activation()},frame,None)
                with self.assertRaisesRegex(ValueError,'exact F226'):
                    split.build_method_under_standard(None,{'shot_id':expected},frame,None)

    def test_added_frames_keep_verified_gate_and_diagnostic_rejections(self):
        for frame,shot in ((204,'V01_S10'),(217,'V01_S10'),(293,'V01_S16'),(309,'V01_S16'),(332,'V01_S16'),(475,'V01_S22'),(489,'V01_S22')):
            for changes in ({'character_activation':None},{'pose_diagnostic_only':True}):
                with self.subTest(frame=frame,changes=changes),self.assertRaises(ValueError):
                    split.build_production_under_standard(None,{'shot_id':shot,'character_activation':activation(),**changes},frame,None)

    def test_production_builder_failure_restores_original_agx(self):
        original=dict(split.STANDARD,view_transform='AgX',look='AgX - Medium High Contrast')
        scene=SimpleNamespace(view_settings=SimpleNamespace(**{k:v for k,v in original.items()if k!='display_device'}),
            display_settings=SimpleNamespace(display_device='sRGB'),objects={})
        result={'shot_id':'V01_S12','character_activation':activation()}
        def fail(scene,result,frame):
            self.assertEqual(split.view_state(scene),split.STANDARD)
            raise RuntimeError('native binding fixture failure')
        with self.assertRaisesRegex(RuntimeError,'native binding fixture failure'):
            split.build_production_under_standard(scene,result,241,fail)
        self.assertEqual(split.view_state(scene),original)

    def test_method_diagnostic_or_unverified_gate_cannot_enter_production(self):
        for changes in ({'pose_diagnostic_only':True},{'character_method_canary':{'actors':['fixture']}},
                        {'character_activation':{'mode':'V01_CHARACTER_PRODUCTION'}}):
            result={'shot_id':'V01_S11','character_activation':activation(),**changes}
            with self.subTest(changes=changes),self.assertRaises(ValueError):
                split.build_production_under_standard(None,result,226,None)

    def test_production_gate_cannot_enter_method_route(self):
        with self.assertRaisesRegex(ValueError,'cannot activate production'):
            split.build_method_under_standard(None,{'shot_id':'V01_S12','character_activation':activation()},241,None)


if __name__=='__main__':unittest.main()
