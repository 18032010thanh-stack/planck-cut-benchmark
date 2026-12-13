"""S13 R12 spatial, temporal and smoke-depth audit; never executes Blender.

Run from repository root. Output is numeric evidence, not a visual pass.
The source observations are measured/estimated image coordinates, not textures.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from car_references.video01 import bridge_motion_refinement as M
from car_references.video01 import bridge_refinement as S

# Near (+X) then far(-X). F251..260 fog centres are source colour-component
# centroids in a constrained ROI, cross-checked against exact Video Tool frames.
# Far F254 is only a tiny visible sliver. F261 is a low-confidence manual point
# through the fade and is explicitly excluded from aggregate fit statistics.
FOG_OBSERVATIONS={
 251:[[488.8,1052.5]],252:[[491.9,1051.1]],253:[[503.9,1050.6]],
 254:[[512.6,1050.7],[314.5,1058.2]],255:[[524.8,1049.8],[284.2,1055.0]],
 256:[[540.2,1048.7],[267.1,1054.1]],257:[[560.5,1048.4],[259.,1053.2]],
 258:[[583.9,1048.2],[263.1,1051.6]],259:[[610.,1047.7],[280.3,1050.]],
 260:[[636.9,1047.3],[309.,1047.8]],261:[[665.,1048.],[350.,1047.]],
}
HALO_OBSERVATIONS={
 251:[[500.8,979.7]],252:[[500.9,977.7]],253:[[507.1,978.3]],
 254:[[513.,978.8],[335.7,985.]],255:[[520.3,979.],[310.1,985.7]],
 256:[[534.6,974.4],[293.3,984.]],257:[[555.6,976.2],[279.8,981.3]],
 258:[[574.8,974.1],[280.9,977.7]],259:[[595.1,973.2],[294.3,974.1]],
 260:[[626.3,975.9],[316.6,971.9]],261:[[642.,972.],[356.,974.]],
}
WHEEL_X_OBSERVATIONS={249:630.,250:631.,251:636.,252:650.,253:661.,
                      254:669.,255:675.,256:681.,257:683.}
FOGS=np.array([[.63207491,-2.05668203,.34189561],[-.63103257,-2.05714910,.34023855]])
HALOS=np.array([[.587156711,-1.90783494,.63213345],[-.58744849,-1.90733133,.63223564]])
WHEEL=np.array([M.WHEELS['front_left']])
CAMERA=np.asarray(M.CAMERA_LOCATION)
FORWARD=np.asarray(M.CAMERA_TARGET)-CAMERA;FORWARD/=np.linalg.norm(FORWARD)
RIGHT=np.cross(FORWARD,[0,0,1]);RIGHT/=np.linalg.norm(RIGHT)
UP=np.cross(RIGHT,FORWARD)
FOCAL=1920*35/36


def project(points,pose):
    x,y,angle=pose;c,s=math.cos(angle),math.sin(angle)
    points=points@np.array([[c,s,0],[-s,c,0],[0,0,1]])+np.array([x,y,0])
    delta=points-CAMERA;depth=delta@FORWARD
    return np.column_stack([540+FOCAL*(delta@RIGHT)/depth,960-FOCAL*(delta@UP)/depth])


def baseline(frame):
    def ease(t):t=np.clip(t,0,1);return t*t*(3-2*t)
    u=(frame-249)/12
    return [.85*ease(u),2.-2.2*ease(u/.70),1.55*ease(u/.87)]


def envelope(points,lobes):
    """Exact compact MAX support, before the native shared-noise modulation."""
    density=np.zeros(len(points))
    for state in lobes:
        q=(points-np.asarray(state['world_location']))/np.asarray(state['radii_m'])
        value=np.maximum(0,1-(q*q).sum(1))**2*state['density_m_inverse']
        density=np.maximum(density,value)
    floor=np.clip((points[:,2]-.015)/.07,0,1)
    return density*floor*floor*(3-2*floor)


def partial_optical_depth(target,lobes):
    delta=np.asarray(target)-CAMERA;length=np.linalg.norm(delta)
    positions=CAMERA+np.linspace(0,1,1001)[:,None]*delta
    return float(np.trapezoid(envelope(positions,lobes),dx=length/1000))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True)
    args=parser.parse_args();rows=[];errors={'r07':[],'r12':[]}
    hashes_forward={};hashes_reverse={}
    for frame in range(249,262):
        state=M.motion_state(frame);pose=[*state['position'][:2],state['yaw']]
        row={'frame':frame,'time_seconds':frame/24,'candidate':state,
             'baseline_pose':baseline(frame)}
        for label,points,observations in [('fog',FOGS,FOG_OBSERVATIONS),('outer_halo',HALOS,HALO_OBSERVATIONS)]:
            observed=observations.get(frame)
            row[label]={'observed_pixels':observed,
                'r07_projection':project(points,baseline(frame)).tolist(),
                'r12_projection':project(points,pose).tolist()}
            if label=='fog' and observed is not None and frame<261:
                count=len(observed)
                for revision,p in [('r07',baseline(frame)),('r12',pose)]:
                    errors[revision].extend((project(points,p)[:count]-np.array(observed)).tolist())
        if frame in WHEEL_X_OBSERVATIONS:
            row['near_wheel_x']={'observed_estimate':WHEEL_X_OBSERVATIONS[frame],
                'r07':float(project(WHEEL,baseline(frame))[0,0]),
                'r12':float(project(WHEEL,pose)[0,0]),
                'limit':'Visible moving rim/tread estimate, roughly10..20px uncertainty; source/model overhang differs'}
        lobes=S.wake_states((frame-249)/12,M.rear_tire_emitters,M.front_tire_emitter)
        rear=[lobe for lobe in lobes if lobe['kind']=='rear_wake']
        row['smoke']={'lobe_count':len(lobes),'front_count':len(lobes)-len(rear),
                     'source_contact_height_m':M.EMITTER_HEIGHT_M,'depth_witnesses':{}}
        for name,local in [('windshield',(0,-.50,1.16)),('roof',(.15,.1,1.35)),
                           ('hood',(0,-1.45,.90)),('near_fog',(.632,-2.056,.342)),
                           ('near_front_wheel',(.74,-1.455,.321))]:
            target=M.world_point(frame,local)
            row['smoke']['depth_witnesses'][name]={
                'car_local_point':local,'world_point':target,
                'rear_only_tau_before_target':partial_optical_depth(target,rear),
                'with_front_wisp_tau_before_target':partial_optical_depth(target,lobes)}
        packed=json.dumps({'state':state,'lobes':lobes},sort_keys=True,allow_nan=False).encode()
        hashes_forward[frame]=hashlib.sha256(packed).hexdigest();rows.append(row)
    for frame in range(261,248,-1):
        packed=json.dumps({'state':M.motion_state(frame),'lobes':S.wake_states((frame-249)/12,
            M.rear_tire_emitters,M.front_tire_emitter)},sort_keys=True,allow_nan=False).encode()
        hashes_reverse[frame]=hashlib.sha256(packed).hexdigest()
    states=[M.motion_state(float(frame)) for frame in np.linspace(249,261,241)]
    below=np.array([[x,y,z] for x in [-2,0,2,4] for y in [-2,0,2,4] for z in [-1,0,.014]])
    metrics={}
    for revision,values in errors.items():
        values=np.asarray(values);metrics[revision]={
            'fog_x_rms_px':float(np.sqrt(np.mean(values[:,0]**2))),
            'fog_y_rms_px':float(np.sqrt(np.mean(values[:,1]**2))),
            'fog_xy_coordinate_rms_px':float(np.sqrt(np.mean(values**2))),
            'observed_coordinate_pairs':len(values)}
    hashes={name:hashlib.sha256((ROOT/'car_references/video01'/name).read_bytes()).hexdigest()
            for name in ['bridge_motion_refinement.py','bridge_refinement.py','bridge_lighting_refinement.py']}
    report={'schema':'V01_S13_R12_POSE_DEPTH_NUMERIC_CANDIDATE','status':'NO_VISUAL_OR_MOTION_PASS',
        'reference_sha256':M.REFERENCE_SHA256,'source_e46_sha256':M.ASSET_SHA256,
        'source_review':'Every reference frame249..261 at24fps via Video Tool; matched recoveredR07 stills and sparse motion',
        'baseline_run_id':49155049712,'baseline_source':'5e8832ef0be79a2b26655c2430afa34e1ee4218c',
        'source_hashes':hashes,'camera_preserved':{'location':M.CAMERA_LOCATION,'target':M.CAMERA_TARGET,'lens_mm':35},
        'pose_keys':M.POSE_KEYS,'observation_uncertainty':{
            'fog_centres':'About3..6px except far254 tiny sliver12..18px; 261 manual through fade excluded from aggregates',
            'halos':'About5..12px because visible thin arcs and glow are incomplete; auxiliary constraints',
            'wheel_x':'About10..20px; known source/model overhang residual remains'},
        'optics_projection_metrics_not_similarity_score':metrics,
        'checks':{'reverse_frame_order_is_exact':hashes_forward==hashes_reverse,
                  'all_dense_states_finite':all(math.isfinite(v) for st in states for v in [*st['position'],st['yaw'],st['wheel_spin'],st['steer']]),
                  'ground_z_range':[min(st['position'][2] for st in states),max(st['position'][2] for st in states)],
                  'yaw_monotone':all(b['yaw']>a['yaw'] for a,b in zip(states,states[1:])),
                  'steer_range_radians':[min(st['steer'] for st in states),max(st['steer'] for st in states)],
                  'below_floor_density_zero':bool(np.all(envelope(below,lobes)==0)),
                  'no_blender_process_executed_locally':True},
        'depth_model_limit':'Ray integrals stop at actual rigid car-local witness depth; compact MAX envelope only, before native world noise, BSDFs, lighting and full surface intersections. They are not measured source alpha or rendered opacity.',
        'retained_systems':['licensed vehicle and source UVs','original wheel pivots','aligned visible deck','native portal','24fps shot timing','fixed camera','world tire birth histories','zero smoke density below road'],
        'known_limits':['Source/model front overhang and fog height differ; no mesh warp used to force points.',
                        'Motion blur/steering and light contribution require actual GitHub clips.',
                        'The new native MAX shader changes optical composition; numeric support alone cannot approve morphology.'],
        'canary_frames':[253,256,258],'motion_scope':[249,261],'rows':rows}
    Path(args.output).write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'output':args.output,'metrics':metrics,'checks':report['checks']},indent=2))


if __name__=='__main__':main()
