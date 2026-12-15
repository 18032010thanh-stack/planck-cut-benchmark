import sys
from pathlib import Path
from types import SimpleNamespace
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from car_references.characters import display_split_r01 as split


class DisplaySplitTests(unittest.TestCase):
    def test_zero_coverage_preserves_environment_exactly(self):
        background = np.array([[[.17, .53, .91, 1.]]], dtype=np.float32)
        actor = np.array([[[1., .1, .2, 0.]]], dtype=np.float32)
        np.testing.assert_array_equal(split.display_linear_over(background, actor), background)

    def test_half_alpha_is_applied_once_in_display_linear_space(self):
        background = np.array([[[0., 0., 0., 1.]]])
        actor = np.array([[[1., 0., 0., .5]]])
        actual = split.display_linear_over(background, actor)[0, 0]
        self.assertAlmostEqual(actual[0], 1.055 * .5 ** (1/2.4) - .055, places=12)
        np.testing.assert_array_equal(actual[1:], [0., 0., 1.])

    def test_transparent_environment_is_not_silently_supported(self):
        with self.assertRaises(ValueError):
            split.display_linear_over(np.zeros((1, 1, 4)), np.zeros((1, 1, 4)))

    def test_failed_native_builder_restores_temporary_view(self):
        original = dict(split.STANDARD, view_transform='AgX', look='AgX - Medium High Contrast')
        scene = SimpleNamespace(view_settings=SimpleNamespace(**{k:v for k,v in original.items() if k!='display_device'}),
            display_settings=SimpleNamespace(display_device='sRGB'), objects={})
        def failing_builder(scene, result, frame):
            self.assertEqual(split.view_state(scene), split.STANDARD)
            raise RuntimeError('Expected native construction failure')
        with self.assertRaisesRegex(RuntimeError, 'Expected native construction failure'):
            split.build_method_under_standard(scene, {'shot_id':'V01_S11'}, 226, failing_builder)
        self.assertEqual(split.view_state(scene), original)

    def test_wrong_frame_shot_or_production_cannot_enter_split(self):
        for frame, result in [(225, {'shot_id':'V01_S11'}), (226, {'shot_id':'V01_S15'}),
                              (285, {'shot_id':'V01_S15','character_activation':{'id':'not-a-method'}})]:
            with self.subTest(frame=frame, result=result), self.assertRaises(ValueError):
                split.build_method_under_standard(None, result, frame, None)


if __name__ == '__main__':
    unittest.main()
