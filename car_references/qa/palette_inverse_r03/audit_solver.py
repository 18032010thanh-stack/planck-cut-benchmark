"""Pure solver regression checks; actual Blender AgX proof remains required."""
from pathlib import Path
import hashlib,json,math
from car_references.characters.palette_inverse_solver_r03 import solve_palette,PaletteConvergenceError,REVISION,TOLERANCE_8BIT


def audit():
    inputs=0
    matrix=((.84,.13,.03),(.08,.88,.04),(.01,.11,.88))
    def evaluate(colors):
        nonlocal inputs
        inputs+=len(colors);rows=[]
        for rgb in colors:
            assert len(rgb)==3 and all(math.isfinite(v) and 0<=v<=16 for v in rgb)
            mix=[sum(matrix[c][a]*rgb[a] for a in range(3)) for c in range(3)]
            rows.append(tuple(round(max(0.,min(1.,1.15*(v/(v+.18))**.74-.05))*65535)/65535 for v in mix))
        return rows
    known={'ochre':(.28,.075,.004),'red':(.22,.002,.001),'skin':(.48,.22,.1),'near_black':(.005,.002,.0)}
    target=dict(zip(known,evaluate(list(known.values()))));initial={k:tuple(v**2.4 for v in target[k]) for k in target}
    colors,display,trace=solve_palette(evaluate,target,initial)
    assert trace['all_roles_within_numeric_tolerance'] and max(trace['final_errors_8bit'].values())<=TOLERANCE_8BIT
    assert 'near_black' in trace['fallback_roles']
    impossible=None
    try:solve_palette(lambda rows:[(.1,.1,.1) for row in rows],{'impossible':(.9,.1,.1)},{'impossible':(.2,.2,.2)})
    except PaletteConvergenceError as error:impossible=error.failures;assert impossible['impossible']>200
    assert impossible is not None
    invalid_rejected=0
    for evaluator in (lambda rows:[],lambda rows:[(float('nan'),0.,0.) for row in rows]):
        try:solve_palette(evaluator,{'x':(.5,.4,.2)},{'x':(.2,.1,.02)})
        except ValueError:invalid_rejected+=1
    assert invalid_rejected==2
    root=Path(__file__).resolve().parents[3];names=['palette_inverse_solver_r03.py','palette_calibration_r02.py']
    return {'schema':'CAR_PALETTE_INVERSE_PURE_PREFLIGHT_R03','passed':True,'solver_revision':REVISION,
            'native_regression_trigger':{'producer_sha':'1f52d7a364de2bcef71f644408534442ede4300b','run_id':49356693937,'frame':309,'role':'hair','source_target_hex':'905907','old_numeric_roundtrip_error_8bit':66.7704280155642,'old_actual_appearance':'olive green instead of observed warm hair'},
            'quantized_cross_channel_and_clipped_model':trace,'nonnegative_bounded_probe_count':inputs,
            'unreachable_colour_rejected':impossible,'invalid_evaluator_rejections':invalid_rejected,
            'production_residual_guard_8bit':TOLERANCE_8BIT,'source_palette_changed':False,
            'actual_Blender_AgX_fix_verified':False,'native_visual_pass':False,'local_Blender_execution':False,
            'files':{name:hashlib.sha256((root/'car_references/characters'/name).read_bytes()).hexdigest() for name in names}}


if __name__=='__main__':
    data=audit();Path(__file__).with_name('PURE_AUDIT.json').write_text(json.dumps(data,indent=2)+'\n');print(json.dumps(data,indent=2))
