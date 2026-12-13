"""Resolve exact exterior-ink support on the limiting real rubble piece."""
from pathlib import Path
import bpy,sys,json,hashlib
from mathutils import Vector
from types import SimpleNamespace
from bpy_extras.object_utils import world_to_camera_view
QA_ROOT=Path(__file__).resolve().parents[2];ART_ROOT=Path(sys.argv[sys.argv.index('--')+1])
sys.path[:0]=[str(ART_ROOT/'V2/foundation')]
from build_v3 import configure
from film_environment import build_environment
from cameras_v3 import install_camera
from motion import surface_depth
p=QA_ROOT/'qa/r03/final_repair_evidence/s11_outer_support_candidate.json';prior=json.loads(p.read_text());bound=prior['maximum_allowed_camera_depth_m'];row=next(x for x in prior['all_visible_shoe_and_nearby_leg_vertices']if x['max_required_depth_reduction_m']==prior['minimum_uniform_depth_reduction_m']);world=Vector(row['limiting_sample']['world_m'])
bpy.ops.wm.read_factory_settings(use_empty=True);scene=bpy.context.scene;configure(scene,SimpleNamespace(samples=4,width=1080,height=1920));install_camera(scene,'S11');scene.frame_set(249);bpy.context.view_layer.update();cam=scene.camera
pix=world_to_camera_view(scene,cam,world);anchor=(pix.x*540,(1-pix.y)*960);print('EXACT_INK_ANCHOR',anchor,flush=True)
build_environment('S11',249);scene.frame_set(249);bpy.context.view_layer.update();name=row['limiting_sample']['hit_mesh'];D0,c0=surface_depth(scene,anchor,name,0)
vv=cam.data.view_frame(scene=scene);hx=max(abs(v.x/v.z)for v in vv);hy=max(abs(v.y/v.z)for v in vv);ray=cam.matrix_world.to_3x3()@Vector(((anchor[0]/540-.5)*2*hx,(.5-anchor[1]/960)*2*hy,-1));den=Vector(c0['normal_world']).dot(ray)
clearance=max(.003,(D0-bound)*(-den)+.001);D,c=surface_depth(scene,anchor,name,clearance)
out={'schema':1,'rendered':False,'status':'EXACT_INK_SUPPORT_CANDIDATE_NOT_APPLIED','frame_scope':[249,250],'parent_derived_report_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'support_anchor_canvas':list(anchor),'support_anchor_kind':'Actual extended front-shoe outer ink contour at the limiting exposed splinter surface; no silhouette change.','support_object':name,'ground_clearance_m':clearance,'depth_m':D,'required_maximum_depth_m':bound,'margin_to_all_contours_bound_m':bound-D,'contact':c,'contact_at_zero_clearance':c0,'old_depth_m':prior['actor_before']['depth_m'],'whole_drawing_uniform_depth_scale_ratio':D/prior['actor_before']['depth_m'],'scope_note':'Only249–250 root depth/support anchor changes; later251–262 knee remains unchanged.','geometry_file_hashes':{n:hashlib.sha256((ART_ROOT/n).read_bytes()).hexdigest()for n in ['V2/foundation/film_environment.py','V2/foundation/ruin_v3.py','V2/foundation/cameras_v3.py']}}
pout=QA_ROOT/'qa/r03/final_repair_evidence/s11_ink_support_candidate.json';pout.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2),flush=True)
