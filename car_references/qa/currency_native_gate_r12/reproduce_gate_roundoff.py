"""Pure pinned-camera arithmetic reproduction. No Blender execution."""
import hashlib,json,struct
from array import array
from pathlib import Path
from car_references.video01 import currency_motion as motion,currency_optical_layer as fx

def run():
    f32=lambda x:struct.unpack('<f',struct.pack('<f',x))[0]
    rows=[]
    for frame in range(383,403):
        optics=fx.source_optics(frame)
        assert json.loads(json.dumps(optics))==optics
        depth=f32(f32(.5*optics['lens'])/-18.)
        gate=(-.28125/-depth,.28125/-depth,-.5/-depth,.5/-depth)
        proof=fx.native_gate_contract(gate,optics['lens'],720,1280)
        notes=[]
        for pose in motion.evaluate_money_tracks(frame):
            vertices,faces,uv,location,bounds,_=motion.project_paper(pose,gate)
            if bounds[2]<0 or bounds[0]>1 or bounds[3]<0 or bounds[1]>1:continue
            ideal=motion.project_paper(pose,proof['analytic_gate'])[0]
            digest=lambda values:hashlib.sha256(array('f',[x for p in values for x in p]).tobytes()).hexdigest()
            notes.append({'note_id':pose['id'],'native_model_sha256':digest(vertices),'old_analytic_sha256':digest(ideal),
                'location_f32_rounding_error':max(abs(f32(x)-x) for x in location),
                'rotation_f32_rounding_error':max(abs(f32(x)-x) for x in pose['rotation'])})
        assert all(n['location_f32_rounding_error']<1e-7 and n['rotation_f32_rounding_error']<2e-6 for n in notes)
        rejected=False
        try:fx.native_gate_contract([gate[0]+1e-5,*gate[1:]],optics['lens'],720,1280)
        except RuntimeError:rejected=True
        assert rejected
        rows.append({'frame':frame,'gate_contract':proof,'notes':notes,'JSON_optics_roundtrip_exact':True,'bad_optical_gate_rejected':True})
    return rows

if __name__=='__main__':
    actual=run(); expected=json.loads(Path(__file__).with_name('PURE_REPRODUCTION.json').read_text())['frames']
    assert actual==expected
    print(json.dumps({'frames':len(actual),'reproduction_exact':True,'Blender_executed':False,'native_pass':False}))
