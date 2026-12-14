"""Exercise admitted float rounding and real tampering without Blender."""
from pathlib import Path
import contextlib
import copy
import hashlib
import io
import json
import sys

ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from car_references.infra import foreground_wheel_bridge_diagnostic_r19 as wrapper
I=[[float(i==j)for j in range(4)]for i in range(4)]
baseline={'native_meshes':{wrapper.MESH:{'geometry_uv_normals_slots_sha256':'geometry',
    'materials':['material'],
    'authored_transform':{'parent':wrapper.PIECE,'parent_type':'OBJECT','parent_bone':'',
        'constraint_count':0,'matrix_basis':copy.deepcopy(I),'matrix_parent_inverse':copy.deepcopy(I)},
    'derived_transform':{'matrix_local':copy.deepcopy(I),'matrix_world':copy.deepcopy(I),
                         'parent_world':copy.deepcopy(I)}}},
    'actual_camera':{'matrix_world':copy.deepcopy(I),'lens_mm':43.},
    'physics':{'world_center_m':[.6,5.7,.32]},
    'actual_native_contact':{'minimum_surface_gap_m':.000025},
    'native_ground_sha256':'unchanged_ground'}
with contextlib.redirect_stdout(io.StringIO()):
 normalized,guard=wrapper.verify_witness(baseline,copy.deepcopy(baseline),'pure_exact')
 assert normalized==baseline and guard['status'].startswith('PASS')
 rounded=copy.deepcopy(baseline)
 rounded['native_meshes'][wrapper.MESH]['derived_transform']['matrix_local'][0][3]=1e-7
 normalized,guard=wrapper.verify_witness(baseline,rounded,'pure_roundoff')
 assert normalized==baseline
 entries=guard['mesh_checks'][wrapper.MESH]['matrix_local_changed_entries']
 assert len(entries)==1 and entries[0]['absolute_delta']==1e-7
 mutations=[]
 def change(path,value):
  row=copy.deepcopy(rounded);target=row
  for key in path[:-1]:target=target[key]
  target[path[-1]]=value;mutations.append((path,row))
 mesh=['native_meshes',wrapper.MESH]
 change(mesh+['geometry_uv_normals_slots_sha256'],'changed_geometry')
 change(mesh+['materials'],['changed_material'])
 change(mesh+['authored_transform','matrix_basis',0,3],1e-8)
 change(mesh+['authored_transform','matrix_parent_inverse',0,3],1e-8)
 change(mesh+['authored_transform','constraint_count'],1)
 change(mesh+['authored_transform','parent_type'],'BONE')
 change(mesh+['derived_transform','matrix_local',0,3],2.1e-6)
 change(mesh+['derived_transform','matrix_local',0,3],float('nan'))
 change(mesh+['derived_transform','matrix_world',0,3],1e-8)
 change(mesh+['derived_transform','parent_world',0,3],1e-8)
 change(['actual_camera','lens_mm'],43.001)
 change(['physics','world_center_m',2],.321)
 change(['actual_native_contact','minimum_surface_gap_m'],.001)
 change(['native_ground_sha256'],'changed_ground')
 for path,row in mutations:
  try:wrapper.verify_witness(baseline,row,'pure_tamper')
  except RuntimeError:pass
  else:raise AssertionError('Tampering accepted: '+str(path))
out={'schema':'S24_WHEEL_R19_NATIVE_WITNESS_PURE_GUARD_CHECK',
 'exact_identity_accepted':True,'derived_local_roundoff_with_full_equations_accepted':True,
 'original_delta_recorded':entries,'matrix_entry_limit_unchanged':2e-6,
 'tampered_fields_rejected':[path for path,_ in mutations],
 'negative_count':len(mutations),'native_Blender_used':False,'native_reopen_pass':False,
 'wrapper_sha256':hashlib.sha256(Path(wrapper.__file__).read_bytes()).hexdigest()}
path=Path(__file__).with_name('NATIVE_WITNESS_GUARD_PREFLIGHT.json');path.write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'status':'PASS_PURE_GUARD_NOT_NATIVE_ACCEPTANCE','negative_count':len(mutations)}))
