"""Synthetic artifact tests model the actual BA partial-job failure shape.

No reference pixels, network access, Blender or production acceptance fixture.
The real BA20 integration is verified separately against retained GitHub ZIPs.
"""
import copy
import importlib.util
import json
from pathlib import Path
import struct
import tempfile
import unittest
import zipfile
import zlib

MODULE_PATH = Path(__file__).resolve().parent/'recover_partial_outputs.py'
if not MODULE_PATH.is_file():
    MODULE_PATH = Path(__file__).resolve().parents[1]/'recover_partial_outputs.py'
SPEC = importlib.util.spec_from_file_location('recover_partial_outputs', MODULE_PATH)
r = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(r)


def encoded(value):
    return (json.dumps(value, indent=2)+'\n').encode()


def png(color=0):
    def chunk(kind, data):
        return struct.pack('>I', len(data))+kind+data+struct.pack('>I', zlib.crc32(kind+data) & 0xffffffff)
    pixels = (b'\x00'+bytes([color])*48)*16
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR', struct.pack('>IIBBBBB',16,16,8,2,0,0,0))
            +chunk(b'IDAT', zlib.compress(pixels))+chunk(b'IEND', b''))


class Fixture:
    def __init__(self, base):
        self.base = base
        self.job = 'v01-000-000534-000535'
        commit, run, attempt = 'a'*40, 17, 1
        request = {'request_id':'synthetic_partial_fixture','stage':'env_motion','frame_count':623,
                   'frames':[534,535],'width':16,'height':16,'samples':32,'threads':4,'save_blend':True}
        manifest_bytes = encoded({'schema':1,'assets':[]})
        catalog = {'car_references/infra/render_job.py':r.sha(b'driver fixture'),
                   'car_references/video01/environment.py':r.sha(b'environment fixture'),
                   'car_references/assets/manifest.json':r.sha(manifest_bytes)}
        plan = {'schema':1,'git_sha':commit,'request':request,'request_sha256':r.sha(b'request fixture'),
                'builder_module':'car_references.video01.environment','source_hashes':catalog,
                'asset_manifest_sha256':r.sha(manifest_bytes),'asset_cache_key':'car-refs-assets-v1-'+r.sha(b'asset fixture'),
                'jobs':[{'id':self.job,'frames':[534,535],'timeout_minutes':35}]}
        plan['plan_id'] = r.canonical_sha(plan)
        plan_bytes = encoded(plan)
        identity = {'git_sha':commit,'run_id':run,'run_attempt':attempt,'plan_id':plan['plan_id'],
                    'plan_file_sha256':r.sha(plan_bytes),'request_sha256':plan['request_sha256'],
                    'workflow_sha256':r.sha(b'workflow fixture'),'source_catalog_sha256':r.canonical_sha(catalog)}
        common = {'git_sha':commit,'run_id':str(run),'run_attempt':str(attempt)}
        image = png()
        self.images = {'frame_000534.png':image}
        summary = {'frame_zero_based':534,'file':'frame_000534.png','width':16,'height':16,'samples':32,
                   'fps':24.0,'bytes':len(image),'sha256':r.sha(image),'actor_stage_processed':False,
                   'actor_content_included':False,'character_production':None}
        scene = {'file':'VIDEO_01_ENV_V01_S24_F000534.blend','bytes':12,'sha256':r.sha(b'scene fixture')}
        resources = {'packed_images':0,'linked_libraries':0,'unpacked_external_resources':[]}
        snapshot = {**scene,'state_sha256':r.sha(b'scene state fixture'),
                    'status':'PACKED_REOPENED_FRAME_SCENE_NOT_FULL_ANIMATION_PROOF',
                    'resources_before_save':resources,'resources_after_reopen':resources}
        record = {**summary,'shot':'V01_S24','source':{**common,'plan_id':plan['plan_id'],
                    'builder_module':plan['builder_module'],'shot_override':None},'scene_snapshot':snapshot,
                  'builder_metadata':{'frame':534,'reference_sha256':r.REFERENCE_SHA256,'characters_included':False,
                                      'quality_pass':False,'pose_diagnostic_only':False,'pending_quality_items':['VISUAL_REVIEW_OPEN']}}
        receipt = {**common,'id':self.job,'plan_id':plan['plan_id'],'request_id':request['request_id'],
                   'stage':'env_motion','expected_frames':[534,535],'frames':[summary],'scene_files':[scene],
                   'status':'FAILED_PARTIAL_OUTPUT_PRESERVED','missing_frames':[535],'blender_exit_code':1,
                   'error':"RuntimeError('Blender exited1; retained completed prefix')",
                   'visual_status':'NOT_REVIEWED','motion_status':'NOT_REVIEWED','final_status':'NOT_PASS'}
        runtime = {**common,'job_id':self.job,'plan_id':plan['plan_id'],'expected_frames':[534,535],
                   'status':'NOBLE_RUNTIME_READY_NATIVE_RESULT_PENDING','plan_file_sha256':r.sha(plan_bytes),
                   'request_sha256':identity['request_sha256'],'workflow_sha256':identity['workflow_sha256'],
                   'blender_binary_sha256':r.BLENDER_BINARY,'blender_archive_sha256':r.BLENDER_ARCHIVE,
                   'quality':{k:request[k] for k in ('width','height','samples','threads','save_blend')},
                   'dependencies':{'ffmpeg':True}}
        binding = {**common,'job_id':self.job,'status':'FAILED_CLOSED_NO_NATIVE_SUCCESS_CLAIM',
                   'native_step_outcome':'failure','visual_pass':False,'motion_pass':False}
        direct = {**common,'plan_id':plan['plan_id'],'selected_job':{'id':self.job},
                  'request_sha256':identity['request_sha256'],'workflow_sha256':identity['workflow_sha256']}
        driver = {'git_sha':commit,'plan_id':plan['plan_id'],'request':request,'frames':[534,535],
                  'builder_module':plan['builder_module']}
        assets = {**common,'status':'LOCKED_ASSETS_PREPARED_NOT_VISUAL_READY','failures':[],
                  'manifest_sha256':r.sha(manifest_bytes)}
        self.receipts = {'job_receipt.json':receipt,'frame_records.json':[record],
                         'noble_runtime.json':runtime,'noble_runtime_binding.json':binding,'direct_plan.json':direct,
                         'driver_config.json':driver,'asset_preparation.json':assets,
                         'asset_manifest.json':json.loads(manifest_bytes),
                         'resources/F000534_V01_S24.before.json':resources,
                         'resources/F000534_V01_S24.after.json':resources}
        self.manifest = {'schema':r.REQUEST_SCHEMA,'target_use':r.USE,'repository':'fixture/test-only',
                         'original':identity,'plan_job_id':self.job,
                         'plan_artifact':self.archive('direct-plan',{'car_render_plan.json':plan_bytes},1),
                         'jobs':[{'job_id':self.job,'selected_frames':[534]}]}
        self.repack()

    def archive(self, kind, members, artifact_id):
        name=f'car-{kind}-17-1-{self.job}'
        path=self.base/(kind+'.zip')
        with zipfile.ZipFile(path,'w') as zipped:
            for key,value in members.items():
                zipped.writestr(key,value if isinstance(value,bytes) else encoded(value))
        data=path.read_bytes()
        return {'id':artifact_id,'name':name,'path':path.name,'size_in_bytes':len(data),
                'digest':'sha256:'+r.sha(data),'workflow_run':{'id':17,'head_sha':'a'*40}}

    def repack(self):
        job=self.manifest['jobs'][0]
        job['receipt_artifact']=self.archive('receipts',self.receipts,2)
        job['frame_artifact']=self.archive('frames',self.images,3)

    def recover(self):
        return r.recover(self.manifest,self.base)


class PartialRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.f=Fixture(Path(self.temp.name))

    def test_valid_prefix_preserves_failure_and_unresolved_quality(self):
        result=self.f.recover()
        self.assertEqual(result['selected_frames'],[534])
        self.assertEqual(result['jobs'][0]['original_failure']['missing_frames'],[535])
        self.assertEqual(result['jobs'][0]['original_failure']['blender_exit_code'],1)
        self.assertEqual(result['jobs'][0]['original_failure']['status'],'FAILED_PARTIAL_OUTPUT_PRESERVED')
        self.assertFalse(result['entire_job_success_claimed'])
        self.assertFalse(result['environment_gate_pass'])
        self.assertFalse(result['final_video_pass'])

    def test_original_timeout_without_exit_code_stays_failed(self):
        receipt=self.f.receipts['job_receipt.json']
        receipt.pop('blender_exit_code')
        receipt['error']="TimeoutError('Blender stopped before hard job timeout; partial evidence retained')"
        self.f.repack()
        failure=self.f.recover()['jobs'][0]['original_failure']
        self.assertNotIn('blender_exit_code',failure)
        self.assertEqual(failure['status'],'FAILED_PARTIAL_OUTPUT_PRESERVED')

    def test_missing_requested_frame_rejected(self):
        self.f.manifest['jobs'][0]['selected_frames']=[535]
        with self.assertRaisesRegex(ValueError,'missing or invalid'):
            self.f.recover()

    def test_valid_png_with_different_pixels_rejected(self):
        self.f.images['frame_000534.png']=png(255)
        self.f.repack()
        with self.assertRaisesRegex(ValueError,'PNG size/hash/dimensions'):
            self.f.recover()

    def test_missing_native_record_field_rejected(self):
        del self.f.receipts['frame_records.json'][0]['sha256']
        self.f.repack()
        with self.assertRaisesRegex(ValueError,'frame/summary mismatch'):
            self.f.recover()

    def test_frame_from_another_commit_rejected(self):
        self.f.receipts['frame_records.json'][0]['source']['git_sha']='b'*40
        self.f.repack()
        with self.assertRaisesRegex(ValueError,'source provenance'):
            self.f.recover()

    def test_changed_dependency_catalog_rejected(self):
        self.f.manifest['original']['source_catalog_sha256']='f'*64
        with self.assertRaisesRegex(ValueError,'dependencies changed'):
            self.f.recover()

    def test_diagnostic_frame_rejected(self):
        self.f.receipts['frame_records.json'][0]['builder_metadata']['pose_diagnostic_only']=True
        self.f.repack()
        with self.assertRaisesRegex(ValueError,'ordinary environment'):
            self.f.recover()

    def test_cannot_relabel_recovery_as_final(self):
        self.f.manifest['target_use']='FINAL'
        with self.assertRaisesRegex(ValueError,'environment-review'):
            self.f.recover()


if __name__ == '__main__':
    unittest.main()
