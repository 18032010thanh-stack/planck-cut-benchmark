"""Numerical audit of native note basis vs reconstructed parent-local matrices.
No Blender execution. The actual P guard omitted numeric errors; this is a
float32 mechanism reconstruction, not an exact native failure measurement.
"""
from pathlib import Path
import hashlib, json, sys
import numpy as np
from scipy.spatial.transform import Rotation
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from car_references.video01.currency_motion import evaluate_money_tracks, project_paper
CAMERA_NATIVE=(3.2954561710357666,-9.62829303741455,1.2722359895706177)
EULER_NATIVE=(1.4905604124069214,-.003706660820171237,.3494245111942291)
Q=1920*41/36

def pixels(points):
 p=points.astype(np.float64);return np.stack((540+Q*p[:,0]/-p[:,2],960-Q*p[:,1]/-p[:,2]),axis=1)

def run():
 camera=np.eye(4,dtype=np.float32);camera[:3,:3]=Rotation.from_euler('xyz',EULER_NATIVE).as_matrix().astype(np.float32);camera[:3,3]=CAMERA_NATIVE
 inverse=np.linalg.inv(camera).astype(np.float32)
 gate=(-36/41/2*1080/1920,36/41/2*1080/1920,-36/41/2,36/41/2)
 records=[]
 for frame in range(383,388):
  for pose in evaluate_money_tracks(frame):
   verts,faces,uv,location,bounds,depths=project_paper(pose,gate)
   if bounds[2]<0 or bounds[0]>1 or bounds[3]<0 or bounds[1]>1:continue
   points=np.concatenate((np.asarray(verts,dtype=np.float32),np.ones((len(verts),1),dtype=np.float32)),axis=1)
   old=np.eye(4,dtype=np.float32);old[:3,:3]=Rotation.from_euler('xyz',pose['rotation']).as_matrix().astype(np.float32);old[:3,3]=location
   new=old.copy();new[:3,:]*=np.float32(.5)
   before=(old@points.T).T[:,:3];after=(new@points.T).T[:,:3]
   old_reconstructed=inverse@(camera@old);new_reconstructed=inverse@(camera@new)
   before_bad=(old_reconstructed@points.T).T[:,:3];after_bad=(new_reconstructed@points.T).T[:,:3]
   records.append({'frame':frame,'note_id':pose['id'],'vertex_count':len(verts),
    'direct_basis_pixel_error':float(np.max(np.abs(pixels(before)-pixels(after)))),
    'direct_basis_similarity_error_m':float(np.max(np.abs(after-before*.5))),
    'reconstructed_parent_world_pixel_error':float(np.max(np.abs(pixels(before_bad)-pixels(after_bad)))),
    'reconstructed_translation_error_m':float(np.max(np.abs(old_reconstructed[:3,3]-old[:3,3])))})
 assert all(r['direct_basis_pixel_error']<=.005 and r['direct_basis_similarity_error_m']<=1e-6 for r in records)
 return {'schema':'V01_CURRENCY_OPTICAL_BASIS_R12_01','actual_failed_source':'0f3496150b9dc6b2373583ce7a4549d316720b63',
  'actual_failed_run':49181784361,'actual_failed_frames':[383,387],
  'native_numeric_error_not_recorded_by_old_guard':True,
  'primary_source_urls':['https://github.com/blender/blender/blob/v4.3.2/source/blender/makesrna/intern/rna_object.cc','https://github.com/blender/blender/blob/v4.3.2/source/blender/blenkernel/intern/object.cc'],
  'mechanism':'matrix_local reads inverse(parent world) @ object world; matrix_basis reads native authored transforms. Identity parent inverse and ordinary unconstrained object parenting establish the optical frame directly.',
  'method_limit':'NumPy float32 matrices with SciPy Euler conversion approximate the arithmetic; this is not native Mathutils execution and not a measurement of P numeric guard values.',
  'native_camera_provenance':'P native_F000390 builder_metadata camera; F383–390 camera holds the same pose.',
  'scope':'Change verification coordinates only; original factor=.5 location/scale mutation, camera, paper mesh/UV/shader/IDs/visibility and all four tolerances preserved.',
  'thresholds':{'pixel':.005,'ray':1e-6,'normal':2e-6,'similarity_m':1e-6},
  'record_count':len(records),'max_direct_basis_pixel_error':max(r['direct_basis_pixel_error'] for r in records),
  'max_reconstructed_parent_world_pixel_error':max(r['reconstructed_parent_world_pixel_error'] for r in records),
  'records':records,'local_Blender_executed':False,'visual_pass':False,'motion_pass':False,
  'status':'PURE_MECHANISM_PROOF_NATIVE_RETRY_383_387_REQUIRED'}
if __name__=='__main__':
 result=run();out=Path(__file__).with_name('V01_R12_CURRENCY_OPTICAL_BASIS_AUDIT.json');out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k] for k in ['record_count','max_direct_basis_pixel_error','max_reconstructed_parent_world_pixel_error','status']}))
