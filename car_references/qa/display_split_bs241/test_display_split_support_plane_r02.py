"""Reject actual foreground and near-contact cases in the refined proof."""
import math
import unittest
from car_references.characters import display_split_r01 as split


class SupportPlaneTests(unittest.TestCase):
    def setUp(self):
        self.bounds = dict(left=.4, right=.6, bottom=.4, top=.6, near=9., far=11.)
        self.actor = {'object': 'sloping native curve', 'bounds': dict(self.bounds),
            'camera_facing_support_plane': {'normal_world': [math.sqrt(.5), 0., math.sqrt(.5)],
                'far_offset_m': -.04, 'near_offset_m': .04, 'camera_offset_m': 7.}}

    def test_sloping_support_plane_proves_behind_without_depth_range_shortcut(self):
        triangle = [(1., 0., -1.2), (1.05, .1, -1.3), (.95, -.1, -1.2)]
        self.assertIsNone(split.triangle_separation(self.bounds, self.actor['bounds']))
        proof = split.per_actor_separation(self.bounds, triangle, [self.actor])
        self.assertEqual(proof[0]['separation'], 'STRICTLY_BEHIND_CAMERA_FACING_ACTOR_SUPPORT_PLANE')

    def test_foreground_or_crossing_triangle_remains_rejected(self):
        for triangle in [[(1., 0., -1.)]*3,
                         [(1., 0., -1.2), (1., .1, -.8), (1., -.1, -1.2)]]:
            with self.subTest(triangle=triangle):
                self.assertIsNone(split.per_actor_separation(self.bounds, triangle, [self.actor]))

    def test_camera_must_be_near_and_original_metric_margin_is_required(self):
        z = (-.04-1e-6)/math.sqrt(.5)
        self.assertIsNone(split.per_actor_separation(self.bounds, [(0., 0., z)]*3, [self.actor]))
        self.actor['camera_facing_support_plane']['camera_offset_m'] = 0.
        self.assertIsNone(split.per_actor_separation(self.bounds, [(0., 0., -2.)]*3, [self.actor]))

    def test_every_actor_must_separate_and_empty_scope_is_not_proof(self):
        triangle = [(1., 0., -1.2)]*3
        other = {'object': 'unproved foreground actor', 'bounds': dict(self.bounds)}
        self.assertIsNone(split.per_actor_separation(self.bounds, triangle, [self.actor, other]))
        self.assertIsNone(split.per_actor_separation(self.bounds, triangle, []))


if __name__ == '__main__':
    unittest.main()
