#!/usr/bin/env python3
"""Independent numerical checks for the native-only transition editor.

Run from the repository root. This never invokes Blender or reads footage.
The translation truth is an analytic boundary-zero displacement, not an
expected output copied from the implementation under test.
"""
from __future__ import annotations

import ast
import copy
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from car_references.infra import phone_road_semantic_transition_r14 as editor
from car_references.infra import phone_road_native_semantics_r14 as capture
from car_references.infra.plan import validate_request


def rejected(call):
    try:
        call()
    except (ValueError, RuntimeError):
        return True
    raise AssertionError('An invalid contract was silently accepted')


def main():
    anchors = np.array([[.24,.65],[.42,.67],[.58,.65],[.75,.68],
                        [.25,.94],[.73,.92],[.33,.45],[.64,.46]])
    displacement = np.array([.035,-.018])
    envelope = lambda p: (np.sin(np.pi*p[...,0])*np.sin(np.pi*p[...,1]/(16/9)))**2
    targets = anchors+envelope(anchors)[:,None]*displacement
    fit = editor.fit_displacement(anchors,targets)
    grid = np.stack(np.meshgrid(np.linspace(0,1,31),np.linspace(0,16/9,47)),axis=-1)
    actual = editor.evaluate_map(fit,grid)
    expected = grid+envelope(grid)[...,None]*displacement
    error = float(np.max(np.abs(actual-expected)))
    assert error < 1.e-12
    assert np.max(np.abs(actual[[0,-1]]-grid[[0,-1]])) < 1.e-12
    assert np.max(np.abs(actual[:,[0,-1]]-grid[:,[0,-1]])) < 1.e-12
    _, map_proof = editor.sampling_map(fit,72,128)
    first = np.full((128,72,3),[21,80,171],np.uint8)
    second = np.full((128,72,3),[211,147,33],np.uint8)
    output,_ = editor.semantic_blend(first,second,anchors*1080,targets*1080,.43)
    alpha = editor.spatial_alpha(72,128,.43)[...,None]
    assert np.array_equal(output,np.rint((1-alpha)*first+alpha*second).astype(np.uint8))
    for weight,truth in ((0.,first),(1.,second)):
        result,_=editor.semantic_blend(first,second,anchors*1080,targets*1080,weight)
        assert np.array_equal(result,truth)
    previous=np.zeros((32,18))
    for weight in np.linspace(0,1,101):
        current=editor.spatial_alpha(18,32,float(weight))
        assert np.all(current>=previous-1.e-14)
        previous=current
    collapsed=anchors.copy();collapsed[1]=collapsed[0]
    rejected(lambda:editor.fit_displacement(collapsed,targets))
    request=json.loads((ROOT/'car_references/direct_render_request.json').read_text())
    request['s07_semantic_transition_frames']=[145,147,149]
    request['frames']=[32,145,147,149,329]
    request['chunks']=[{'frames':[frame],'timeout_minutes':35,
                       'frame_reservation_seconds':[900]} for frame in request['frames']]
    request['max_parallel']=5
    validate_request(request)
    invalid=[]
    for values in ([143],[147,145],[True],[152]):
        candidate=copy.deepcopy(request);candidate['s07_semantic_transition_frames']=values
        invalid.append(rejected(lambda:validate_request(candidate)))
    helper_sha=hashlib.sha256(Path(capture.__file__).read_bytes()).hexdigest()
    components=[]
    for shot in ('V01_S07','V01_S08'):
        components.append({'shot':shot,'native_transition_semantics':{
            'frame_zero_based':147,'schema':capture.SCHEMA,'shot':shot,
            'coordinate_gate':[1080,1920],'module_sha256':helper_sha,'scene_mutated':False,
            'landmarks':[{'id':key,'pixel1080':point.tolist()} for key,point in zip(capture.LANDMARK_IDS,anchors*1080)]}})
    components[0]['native_transition_semantics']['shot']='V01_S08'
    rejected(lambda:editor.finish(Path('never-written.png'),{'method':editor.SCHEMA},components,147,ROOT))
    for path in (Path(editor.__file__),Path(capture.__file__),ROOT/'car_references/infra/plan.py'):
        compile(path.read_text(),str(path),'exec')
    driver=ROOT/'car_references/infra/render_job.py'
    tree=ast.parse(driver.read_text())
    source=next(ast.literal_eval(node.value) for node in tree.body if isinstance(node,ast.Assign)
                and any(isinstance(t,ast.Name) and t.id=='DRIVER' for t in node.targets))
    compile(source,'embedded_GitHub_Blender_driver','exec')
    report={'schema':'S07_SEMANTIC_EDIT_PURE_PREFLIGHT_R14',
            'editor_sha256':hashlib.sha256(Path(editor.__file__).read_bytes()).hexdigest(),
            'native_capture_sha256':helper_sha,
            'independent_enveloped_translation_max_error':error,
            'fixed_boundary_and_sampled_no_fold':map_proof,
            'constant_RGB_spatial_blend_exact':True,'endpoints_exact':True,
            'temporal_alpha_monotonic_101_samples':True,'geometry_identity_rejection':True,
            'native_observation_shot_mismatch_rejected_before_IO':True,
            'request_invalid_rejected':len(invalid),'AST_and_embedded_driver_compile':True,
            'actual_GitHub_native_capture_and_visual_motion_pass':False}
    destination=Path(__file__).with_name('PREFLIGHT.json')
    destination.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'pure_checks':'PASS','native_or_visual_pass':False,'report':str(destination)}))


if __name__=='__main__':
    main()
