"""Fit reference-observed image landmarks to an explicit perspective hypothesis.

This does not recover a unique original camera or metric building dimensions.
The metric scale is fixed by the stated room-width hypothesis. Only numerical
measurements are shared by V1/V2; no authored V1 geometry is exported here.
"""
from pathlib import Path
import json, math, hashlib
import numpy as np
from scipy.optimize import least_squares

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'measurements' / 'warehouse_layout.json'
WIDTH, HEIGHT = 1080, 1920

def basis(yaw, pitch, roll):
    forward = np.array([math.sin(yaw)*math.cos(pitch), math.cos(yaw)*math.cos(pitch), math.sin(pitch)])
    right = np.cross(forward, [0., 0., 1.]); right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    return np.column_stack((right*math.cos(roll)+up*math.sin(roll), up*math.cos(roll)-right*math.sin(roll), forward))

def project(points, parameters):
    cam = np.asarray(parameters[:3]); yaw,pitch,roll,lens = parameters[3:]
    camera = (np.asarray(points)-cam) @ basis(yaw,pitch,roll)
    focal_pixels = lens / 36 * HEIGHT
    return np.column_stack((WIDTH/2 + focal_pixels*camera[:,0]/camera[:,2], HEIGHT/2 - focal_pixels*camera[:,1]/camera[:,2]))

def fit(points, pixels, initial, bounds, priors=()):
    points=np.asarray(points); pixels=np.asarray(pixels)
    def residual(p):
        r=(project(points,p)-pixels).ravel()
        return np.r_[r, [(p[index]-value)*weight for index,value,weight in priors]]
    solved=least_squares(residual,initial,bounds=bounds,max_nfev=5000,loss='soft_l1',f_scale=12)
    predicted=project(points,solved.x)
    errors=np.linalg.norm(predicted-pixels,axis=1)
    x,y,z,yaw,pitch,roll,lens=solved.x
    forward=basis(yaw,pitch,roll)[:,2]
    return {'position_m':[x,y,z], 'target_m':(np.array([x,y,z])+forward*10).tolist(),
            'yaw_pitch_roll_radians':[yaw,pitch,roll], 'lens_mm':lens,
            'sensor_fit':'VERTICAL','sensor_height_mm':36,
            'observations':[{'world_m':a.tolist(),'reference_xy_px':b.tolist(),'predicted_xy_px':c.tolist(),'error_px':float(e)} for a,b,c,e in zip(points,pixels,predicted,errors)],
            'rms_landmark_error_px':float(np.sqrt(np.mean(errors**2))), 'max_landmark_error_px':float(max(errors)),
            'success':bool(solved.success)}

def main():
    # F358: six structural points in the empty renovated shell. The top of the
    # back wall is partly hidden by the beam; observation uncertainty is 8–15px.
    room={'width_m':8.0,'depth_m':18.0,'inside_ceiling_m':4.8,'outside_roof_m':6.1,
          'metric_status':'INFERRED_SCALE_HYPOTHESIS_NOT_MEASURED_ORIGINAL',
          'front_y_m':0.0,'back_y_m':18.0,'window_wall_x_m':4.0}
    # The first fit used a 6m bay hypothesis and placed the camera outside the
    # shell. Actual Blender evidence showed the foreground floor/ceiling edge.
    # Resolve that depth/focal ambiguity with the camera inside the same 18m
    # building and the observed near pilaster at Y=9.25m. This remains inferred.
    points=[[-4,18,4.8],[4,18,4.8],[-4,18,0],[4,18,0],[-4,9.25,0],[-4,9.25,4.8]]
    pixels=[[303,783],[737,783],[312,1033],[718,1033],[65,1134],[51,574]]
    interior=fit(points,pixels,[-.1,2.0,1.55,0,0,0,15.6],
                 ([-2,1,1,-.3,-.3,-.08,10],[2,3,3.5,.3,.3,.08,25]),
                 priors=[(5,0,200)])
    # F135: front-left, front-right and side-back vertical building corners.
    extpoints=[[-4,0,0],[-4,0,6.1],[4,0,0],[4,0,6.1],[4,18,0],[4,18,6.1]]
    extpixels=[[121,1122],[134,663],[633,1154],[635,552],[990,1079],[990,766]]
    exterior=fit(extpoints,extpixels,[14,-23,2.3,-.42,.03,0,32],
                 ([4,-50,.2,-1.4,-.5,-.15,10],[35,-5,8,-.05,.5,.15,90]),
                 priors=[(5,0,100)])
    data={'schema':'dream-house-reference-layout/v1','reference_sha256':'edf32e522b2791bbf5b9ebe9f69cda1f0f50ab259db08e43feaff5dbadce7ac4',
          'coordinate_system':'Z up, front facade Y=0, interior +Y, windows on +X',
          'image_dimensions':[WIDTH,HEIGHT],'pixel_origin':'top_left','frame_indexing':'one_based',
          'evidence_type':'manual structural landmarks from actual reference; numerical camera hypothesis',
          'room':room,'shots':{'S07_F135':exterior,'S13_F358':interior},
          'quality_state':'CALIBRATION_CANDIDATE_REQUIRES_BLENDER_IMAGE_COMPARISON',
          'limitations':['Single-view metric reconstruction is not unique. Width8m/depth18m and pilasterY9.25m are declared hypotheses.','Point residual measures selected architectural anchors only, not complete image similarity.','The exterior roof is higher than the interior ceiling in this hypothesis; full multi-shot consistency remains to verify.','F358 contains exposure/flash processing; only structural edges are used.'],
          'revision_reason':'Actual attempt1 Blender image exposed the floor and ceiling boundary because the first camera hypothesis sat outside the room; revised depth/focal hypothesis retains measured anchors with camera inside.'}
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps({k:{q:v[q] for q in ['position_m','lens_mm','rms_landmark_error_px','max_landmark_error_px']} for k,v in data['shots'].items()},indent=2))

if __name__=='__main__':main()
