"""Pure guard tests; these deliberately do not import or execute Blender."""
from array import array
import copy
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from car_references.infra.generated_image_resources import (
    GeneratedImageIntegrityError,
    compare_generated_image_resources,
    inspect_generated_image_resources,
)

NAME = 'Yaris licensed atlas DRL region R02'


class Pixels:
    def __init__(self, values):
        self.values = array('f', values)

    def __len__(self):
        return len(self.values)

    def foreach_get(self, target):
        target[:] = self.values


def image(name=NAME, *, values=(0.0, 0.25, 0.75, 1.0, 0.5, 0.0, 1.0, 1.0),
          source='GENERATED', filepath='', users=1, fake=False, packed=True,
          image_type='IMAGE', is_float=False):
    payload = SimpleNamespace(data=b'fake-test-container') if packed else None
    return SimpleNamespace(
        name=name, source=source, filepath=filepath, users=users,
        use_fake_user=fake, type=image_type, is_multiview=False,
        size=(2, 1), channels=4, is_float=is_float,
        colorspace_settings=SimpleNamespace(name='Non-Color'),
        alpha_mode='STRAIGHT', use_view_as_render=False, pixels=Pixels(values),
        packed_file=payload,
        packed_files=[SimpleNamespace(packed_file=payload)] if payload else [],
    )


class GeneratedImageResourceGuards(unittest.TestCase):
    def snapshot(self, images):
        return inspect_generated_image_resources((NAME,), images=images)

    def test_exact_fractional_pixels_and_expected_mask(self):
        a = self.snapshot([image()])
        b = self.snapshot([image()])
        proof = compare_generated_image_resources(a, b)
        self.assertEqual(proof['status'], 'EXACT_GENERATED_IMAGE_REOPEN_PASS')
        self.assertEqual(a['images'][0]['decoded_channel_statistics'][0]['fractional_unit_values'], 1)
        self.assertFalse(a['images'][0]['is_float'])

    def test_file_backed_unused_fake_only_and_viewers_are_excluded(self):
        selected = self.snapshot([
            image(), image('ordinary photo', source='FILE', filepath='//photo.png'),
            image('unused', users=0), image('fake-only', users=1, fake=True),
            image('Render Result', image_type='RENDER_RESULT'),
            image('Viewer Node', source='VIEWER', image_type='COMPOSITING'),
        ])
        self.assertEqual([value['name'] for value in selected['images']], [NAME])

    def test_missing_unreferenced_or_unpacked_expected_mask_fails(self):
        for items in ([], [image(users=0)], [image(users=1, fake=True)], [image(packed=False)]):
            with self.subTest(items=items):
                with self.assertRaises(GeneratedImageIntegrityError):
                    self.snapshot(items)

    def test_tiny_float_change_is_not_hidden_by_byte_cast(self):
        a = self.snapshot([image(is_float=True)])
        changed = image(is_float=True)
        changed.pixels.values[1] += 0.000001
        b = self.snapshot([changed])
        with self.assertRaisesRegex(GeneratedImageIntegrityError, 'decoded_float32_sha256'):
            compare_generated_image_resources(a, b)

    def test_png_quantization_is_not_silently_accepted(self):
        a = image()
        a.pixels.values[1] = 0.5
        b = copy.deepcopy(a)
        b.pixels.values[1] = 128.0 / 255.0
        with self.assertRaisesRegex(GeneratedImageIntegrityError, 'quantization'):
            compare_generated_image_resources(self.snapshot([a]), self.snapshot([b]))

    def test_changed_container_with_equal_decoded_pixels_is_explicit(self):
        a = image()
        b = image()
        b.packed_file.data = b'different-container-same-decoded-pixels'
        proof = compare_generated_image_resources(self.snapshot([a]), self.snapshot([b]))
        self.assertFalse(proof['images'][0]['packed_payloads_exact'])
        self.assertTrue(proof['images'][0]['decoded_pixels_exact'])

    def test_serialization_source_label_changes_are_recorded(self):
        before = self.snapshot([image()])
        after = self.snapshot([image(source='FILE', filepath='//packed-mask.png')])
        proof = compare_generated_image_resources(before, after)
        self.assertEqual(proof['images'][0]['source_before_after'], ['GENERATED', 'FILE'])

    def test_interpretation_changes_fail(self):
        a = self.snapshot([image()])
        for field, value in [('colorspace', 'sRGB'), ('is_float', True),
                             ('dimensions', [1, 2]), ('channels', 3),
                             ('alpha_mode', 'PREMUL')]:
            b = copy.deepcopy(a)
            b['images'][0][field] = value
            with self.subTest(field=field):
                with self.assertRaises(GeneratedImageIntegrityError):
                    compare_generated_image_resources(a, b)

    def test_lost_packed_payload_or_added_native_image_fails(self):
        a = self.snapshot([image()])
        b = copy.deepcopy(a)
        b['images'][0]['packed_present'] = False
        with self.assertRaises(GeneratedImageIntegrityError):
            compare_generated_image_resources(a, b)
        b = self.snapshot([image(), image('unexpected native mask')])
        with self.assertRaises(GeneratedImageIntegrityError):
            compare_generated_image_resources(a, b)

    def test_invalid_pixels_and_unsupported_buffers_fail(self):
        candidates = [image(values=(float('nan'),) * 8), image(source='TILED')]
        multiview = image()
        multiview.is_multiview = True
        candidates.append(multiview)
        for candidate in candidates:
            with self.subTest(source=candidate.source):
                with self.assertRaises(GeneratedImageIntegrityError):
                    self.snapshot([candidate])


if __name__ == '__main__':
    unittest.main()
