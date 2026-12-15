"""Explicit failed-prefix admission tests; final assembler is left unchanged."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

from test_recover_partial_outputs import Fixture, encoded, r

HERE=Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
MODULE_PATH=HERE/'assemble_environment_review.py'
if not MODULE_PATH.is_file():MODULE_PATH=HERE.parent/'assemble_environment_review.py'
SPEC=importlib.util.spec_from_file_location('environment_review_under_test',MODULE_PATH)
review=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(review)


class ExplicitPartialAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.fixture=Fixture(self.root)
        self.recovery=self.fixture.recover()
        self.recovery_path=self.root/'car_references/qa/partial_fixture.json'
        self.recovery_path.parent.mkdir(parents=True)
        self.recovery_path.write_bytes(encoded(self.recovery))
        for kind in ('direct-plan','receipts','frames'):
            destination=self.root/(kind+'_extracted');destination.mkdir()
            with zipfile.ZipFile(self.root/(kind+'.zip'))as zipped:zipped.extractall(destination)
        self.plan_path=self.root/'direct-plan_extracted/car_render_plan.json'
        self.plan=json.loads(self.plan_path.read_text());self.job=self.plan['jobs'][0]
        self.group={**self.fixture.manifest['original'],'id':'fixture','selected_frames':[534],
                    'repository':'fixture/test-only','artifacts':self.recovery['original_artifacts']}
        self.declaration={'job_id':self.job['id'],'selected_frames':[534],
                          'path':'car_references/qa/partial_fixture.json',
                          'sha256':r.sha(self.recovery_path.read_bytes()),'recovery_id':self.recovery['recovery_id']}

    def verify(self,declaration=True):
        return review.verify_selected_job_runtime(self.root/'receipts_extracted',self.root/'frames_extracted',
            self.plan,self.plan_path,self.group,self.job,[534],self.declaration if declaration else None,self.root)

    def repin_recovery(self):
        body=dict(self.recovery);body.pop('recovery_id',None)
        self.recovery['recovery_id']=r.canonical_sha(body)
        self.recovery_path.write_bytes(encoded(self.recovery))
        self.declaration.update(sha256=r.sha(self.recovery_path.read_bytes()),recovery_id=self.recovery['recovery_id'])

    def test_failed_prefix_requires_explicit_receipt(self):
        with self.assertRaisesRegex(ValueError,'requires an explicit'):
            self.verify(False)

    def test_valid_explicit_prefix_preserves_failure(self):
        value=self.verify()
        self.assertEqual(value['frames'],[534])
        proof=value['partial_output_recovery']
        self.assertEqual(proof['original_failure']['status'],'FAILED_PARTIAL_OUTPUT_PRESERVED')
        self.assertEqual(proof['original_failure']['missing_frames'],[535])
        self.assertFalse(proof['entire_job_success_claimed'])

    def test_recovery_declaration_cannot_expand_scope(self):
        self.declaration['selected_frames']=[534,535]
        with self.assertRaisesRegex(ValueError,'changed selected job/frame scope'):
            self.verify()

    def test_receipt_bytes_are_pinned(self):
        self.recovery_path.write_bytes(self.recovery_path.read_bytes()+b'\n')
        with self.assertRaisesRegex(ValueError,'receipt bytes changed'):
            self.verify()

    def test_rehashed_false_frame_proof_cannot_replace_actual_evidence(self):
        self.recovery['jobs'][0]['frames'][0]['native_record_sha256']='f'*64
        self.repin_recovery()
        with self.assertRaisesRegex(ValueError,'differ from the admitted recovery proof'):
            self.verify()

    def test_original_artifact_substitution_rejected(self):
        self.group['artifacts']=[dict(row)for row in self.group['artifacts']]
        self.group['artifacts'][-1]['id']=4444
        with self.assertRaisesRegex(ValueError,'artifact identity/digest differs'):
            self.verify()

    def test_unresolved_flags_cannot_be_promoted(self):
        self.recovery['environment_gate_pass']=True
        self.repin_recovery()
        with self.assertRaisesRegex(ValueError,'cannot grant job success'):
            self.verify()

    def test_successful_jobs_still_use_original_strict_binding(self):
        path=self.root/'receipts_extracted/job_receipt.json'
        data=json.loads(path.read_text());data['status']='TECHNICAL_PASS_VISUAL_AND_MOTION_NOT_REVIEWED'
        path.write_bytes(encoded(data))
        with mock.patch.object(review,'verify_runtime_binding',return_value={'strict_route':True})as called:
            self.assertEqual(self.verify(False),{'strict_route':True});called.assert_called_once()
        with self.assertRaisesRegex(ValueError,'successful job cannot be relabelled'):
            self.verify()


if __name__=='__main__':unittest.main()
