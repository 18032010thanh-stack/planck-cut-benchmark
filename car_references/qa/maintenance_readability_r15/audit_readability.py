"""Pure-Python R15 invariants; no bpy import or local Blender execution."""
from __future__ import annotations
import argparse
import importlib.util
import json
from pathlib import Path
import random


def audit():
    root = Path(__file__).resolve().parents[2]
    helper = root/'video01/maintenance_surface_readability_r15.py'
    spec = importlib.util.spec_from_file_location('maintenance_readability_r15', helper)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    weights = module.LUMINANCE_WEIGHTS
    luminance = lambda rgb: sum(v*w for v,w in zip(rgb,weights))
    maximum_constant_error = 0.
    changes = []
    for name,index,old in module.PIGMENT_INPUTS:
        new = module.neutral_pigment(old)
        error = abs(luminance(old)-luminance(new))
        maximum_constant_error = max(maximum_constant_error,error)
        assert len(set(new[:3])) == 1 and new[3] == old[3]
        assert 0 <= min(new) <= max(new) <= 1
        changes.append({'node':name,'socket':index,'before':old,'after':new,'luminance_error':error})
    # Arbitrary existing masks can mix these constants over the same red or
    # grime. Linear luminance must remain equal after any such layer ordering.
    rng = random.Random(151214)
    maximum_composited_error = 0.
    for _ in range(10000):
        old = new = tuple(rng.random() for _ in range(3))
        for _,_,pigment in module.PIGMENT_INPUTS:
            alpha = rng.random()
            neutral = module.neutral_pigment(pigment)
            old = tuple((1-alpha)*a+alpha*b for a,b in zip(old,pigment))
            new = tuple((1-alpha)*a+alpha*b for a,b in zip(new,neutral))
        maximum_composited_error = max(maximum_composited_error,abs(luminance(old)-luminance(new)))
    assert maximum_constant_error < 1e-14 and maximum_composited_error < 1e-14
    for invalid in ((-1.,0.,0.,1.), (0.,0.,float('nan'),1.), (0.,0.,0.), (0.,0.,2.,1.)):
        try: module.neutral_pigment(invalid)
        except ValueError: pass
        else: raise AssertionError('Invalid pigment accepted')
    for state in ('clean','repair','bare_metal',None):
        assert module.refine_dirty_mineral_pigments({'root':{'vehicle_state':state}})['applied'] is False
    for frame,shot in ((195,9),(210,10),(218,11),(247,12),(270,14)):
        assert module.redistribute_garage_floor_return(frame,shot)['applied'] is False
    floor = module.FLOOR_RETURN
    assert floor['upward_w'] == floor['budget_before_w']*floor['upward_fraction']
    assert floor['upward_w']+floor['downward_after_w'] == floor['budget_before_w']
    x,y,z = floor['location_world_m'];width,depth=floor['dimensions_m']
    assert -6.5 < x-width/2 < x+width/2 < 12.6
    assert -6.5 < y-depth/2 < y+depth/2 < 8.5
    assert z == .012 and floor['normal_world'] == (0.,0.,1.)
    return {'schema':'V01_R15_READABILITY_PURE_AUDIT','status':'PASS_PURE_INVARIANTS_ONLY',
        'pigment_constants':changes,'max_constant_luminance_error':maximum_constant_error,
        'composite_trials':10000,'max_composite_luminance_error':maximum_composited_error,
        'non_target_states_and_frames_noop_without_bpy':True,
        'fixed_floor_return_parameters':floor,'proxy_power_budget_exact':True,
        'native_geometry_transform_material_proofs':'Embedded runtime guards; pending GitHub Blender',
        'local_blender_used':False,'native_render_completed':False,'visual_pass':False,'motion_pass':False}


if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path)
    args=parser.parse_args();result=audit();body=json.dumps(result,indent=2)+'\n'
    if args.output: args.output.write_text(body)
    print(json.dumps({k:v for k,v in result.items() if k!='pigment_constants'},indent=2))
