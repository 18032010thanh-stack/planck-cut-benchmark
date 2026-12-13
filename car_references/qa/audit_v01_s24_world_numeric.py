"""S24 native-source context projection/support audit; no Blender rendering."""
from pathlib import Path
import argparse,hashlib,json,math,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2];QA=Path(__file__).parent;sys.path.insert(0,str(ROOT))
from car_references.video01 import reaction_world_details as d,reaction_context_refinement as cam
from native_s24_asset_projection import GLB,alpha_points,world,project
import native_s16_pwa_projection as pwa

def bbox(p):return np.r_[p[:,:2].min(0),p[:,:2].max(0)].tolist()
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--assets',type=Path,default=ROOT/'car_references/assets');args=parser.parse_args();assets=args.assets
 assert digest(assets/'nature-palm-kit.glb')==d.PALM_SHA256
 assert digest(assets/'plane-tree.glb')==d.TREE_SHA256
 palms=GLB(assets/'nature-palm-kit.glb');tree=GLB(assets/'decoded/plane-tree.glb');pwa_pts,pwa_h,_,_=pwa.points();records=[]
 for index,spec in enumerate(d.PALMS):
  if spec['variety']=='PWA':
   crown=np.concatenate([pwa_pts['foliage'],pwa_pts['skirt']]);trunk=pwa_pts['trunk'].copy();axis=np.array(d.PWA_BASE_AXIS)
  else:
   crown,pivot,dim=alpha_points(palms,'PRY','PRY_Foliage');trunk=next(v for name,v,*_ in palms.geometry('PRY')if name=='PRY_Trunk')-pivot;axis=np.array(d.PRY_BASE_AXIS)
  crown=crown.copy();crown[:,:2]-=axis;trunk[:,:2]-=axis;basal=trunk[trunk[:,2]<=.01].copy()
  scale=spec['scale'];attachment=spec['attachment'];delta=spec['shaft_length']-attachment*scale
  crown=crown*scale;crown[:,2]+=delta;trunk=trunk*scale;under=trunk[:,2]<attachment*scale
  trunk[under,2]*=spec['shaft_length']/(attachment*scale);trunk[~under,2]+=delta
  wc=world(crown,spec['root'],1,spec['yaw']);wt=world(trunk,spec['root'],1,spec['yaw']);bnew=basal*scale;bnew[:,2]*=spec['shaft_length']/(attachment*scale);wb=world(bnew,spec['root'],1,spec['yaw'])
  gaps=wb[:,2]-spec['ground_top'];assert gaps.max()<=.0005 and gaps.min()>=-.007
  if index<2:
   margin=float(np.min(.8-np.abs(wb[:,:2]-np.array(spec['root'][:2]))));assert margin>0
   support={'object':'S24 grounded far palm planters','bottom_z':0.,'top_z':.3,'full_basal_footprint_planter_edge_margin_m':margin,'rear_clearance_to_low_building_front_m':57.5-(54.5+.8)}
  else:
   x0,x1,y0,y1=(3.9,12.1,4.,30.)if index==2 else(5.35,54.5,30.,205.)
   assert wb[:,0].min()>x0 and wb[:,0].max()<x1 and wb[:,1].min()>y0 and wb[:,1].max()<y1
   support={'object':'Sale reaction grass inset'if index==2 else'S24 garden parcel ground continuation','top_z':.144,'bounds_xy':[x0,y0,x1,y1]}
  projections={str(f):{'alpha_support_bbox':bbox(project(wc,f,cam)),'basal_bbox':bbox(project(wb,f,cam))}for f in [534,558,606,609,622]}
  records.append({'id':spec['id'],'uniform_scale':scale,'shaft_length_m':spec['shaft_length'],'sampled_alpha_crown_height_m':float(wc[:,2].max()-spec['root'][2]),
                  'source_crown_bbox_606':spec['source_crown_bbox_606'],'source_crown_confidence':spec['source_bbox_confidence'],
                  'native_analytical_projections':projections,'native_basal_gap_m':[float(gaps.min()),float(gaps.max())],'support':support,
                  'alpha_samples':len(crown),'crown_geometry_rigid_plus_uniform_scale':True,'source_UV_materials_atlas_retained':True})
 # Plane-tree source crown is translated rigidly; only its bare bole is shortened.
 leaves,pivot,dim=alpha_points(tree,None,'leaves');trunk=next(v for name,v,*_ in tree.geometry()if name=='trunk')-pivot
 basal=trunk[trunk[:,2]<=.02];new=leaves*d.TREE['scale'];new[:,2]+=d.TREE['bare_bole_m']-d.TREE['attachment_native_z']*d.TREE['scale']
 wc=world(new,d.TREE['root'],1,d.TREE['yaw']);bnew=basal*d.TREE['scale'];bnew[:,2]*=d.TREE['bare_bole_m']/(d.TREE['attachment_native_z']*d.TREE['scale']);wb=world(bnew,d.TREE['root'],1,d.TREE['yaw'])
 gap=wb[:,2]-.144;assert gap.max()<=.0005 and gap.min()>=-.007
 old=world(leaves,d.TREE['old_root'],10.5/dim[2],.4)
 tree_record={'source_original_sha256':d.TREE_SHA256,'decoded_cache_sha256':digest(assets/'decoded/plane-tree.glb'),
   'source_native_dimensions_m':dim.tolist(),'source_visible_target_606':d.TREE['source_visible_crown_606'],
   'candidate_uniform_scale':d.TREE['scale'],'candidate_bare_bole_m':d.TREE['bare_bole_m'],
   'candidate_sampled_alpha_height_m':float(wc[:,2].max()-d.TREE['root'][2]),'native_basal_gap_m':[float(gap.min()),float(gap.max())],
   'alpha_support_samples':len(leaves),'native_analytical_projections':{str(f):{'legacy_camera_old_canopy':bbox(project(old,f,cam,True)),
   'G_camera_old_canopy':bbox(project(old,f,cam)),'G_camera_candidate_canopy':bbox(project(wc,f,cam))}for f in [534,558,606,609,622]},
   'unchanged_native_crown_branches_except_rigid_translation_and_uniform_scale':True,'no_alpha_or_material_change':True}
 # Grounded hardware, source-specific signal and invariant contact coordinates.
 layout=d.world_detail_layout();signal=layout['signal_center_world'];pins={'red_signal_body':signal,'near_mast_top':(d.MAST['x'],d.MAST['y'],d.MAST['post_top']),
    'near_mast_beam':(d.MAST['x'],d.MAST['y'],d.MAST['arm_center_z']),'right_light_base':d.RIGHT_LIGHT['root'],'right_light_elbow':d.RIGHT_LIGHT['elbow'],'right_light_tip':d.RIGHT_LIGHT['tip']}
 hardware={str(f):{k:cam.project_native(p,f)for k,p in pins.items()}for f in [534,558,606,609,622]}
 assert d.MAST['x']+.58/2<1.15 and d.MAST['base_z']==0.
 assert -20.9<d.SIGNAL['opposite_post_x']-.17<d.SIGNAL['opposite_post_x']+.17<-17.1 and d.SIGNAL['post_ground_z']==.14
 assert all(math.isclose(v,cam.camera_pose(606)[key][i],abs_tol=0)for key in ['location','target']for i,v in enumerate(cam.legacy_camera_pose(606)[key]))
 # Separate closed background volumes: no tower footprint interpenetration.
 blue={'x':[2.1,2.1+14*1.25],'y':[180.,180.+16*1.25],'height':32.*1.25}
 assert d.BUILDING['low_wing']['y_bounds'][1]<d.BUILDING['tall_wing']['y_bounds'][1]<blue['y'][0]
 for spec in d.BUILDING.values():
  if isinstance(spec,dict)and'x_bounds'in spec:assert spec['x_bounds'][0]>=5.5
 out={'schema':d.REVISION,'status':'NATIVE_SOURCE_NUMERIC_CANDIDATE_NOT_IMAGE_OR_MOTION_PASS',
  'world_module_sha256':digest(d.__file__),'camera_module_sha256':digest(cam.__file__),'layout_sha256':d.LAYOUT_SHA256,
  'source_reference_sha256':cam.REFERENCE_SHA256,'palms':records,'broadleaf':tree_record,'hardware_projections_native1080':hardware,
  'grounded_hardware_checks':{'near_mast_foot_on_road_z0':True,'opposite_mast_on_sidewalk_z014':True,'right_light_burial_m':.004},
  'building_footprints':{'low':d.BUILDING['low_wing'],'tall':d.BUILDING['tall_wing'],'far_blue':blue,'separate_front_back_volumes':True},
  'support_world_unchanged':d.SUPPORTS,'camera_only_helper_unchanged':True,'source_data_not_mutated_by_numeric_script':True,
  'physical_limits':['Background depths/hidden roots are inferred. Crown alpha sampling is not a raster or shadow proof.',
   'New street/canopy shadows are expected geometry consequences; all light/world/effect states stay unchanged.',
   'The source mast has residual parallax against the dominant fixed-camera zoom; no per-frame object warp is added.',
   'Low office closed mass/parapet and hedge/contact meshes remain unchanged; only its generic windows retire.',
   'S19--23 are outside the runtime hook, and final shared-world promotion requires continuity review.'],
  'runtime_checks_pending_GitHub':['Exact object/asset identity and scoped selectors','Source mesh/UV immutability and rigid crowns','Every native basal vertex ray against the actual support mesh','Protected camera/actor/debris/light/material identities'],
  'required_canaries':[534,558,609],'required_motion':[534,622,24]}
 (QA/'V01_R12_S24_WORLD_NUMERIC.json').write_text(json.dumps(out,indent=2)+'\n')
 print(json.dumps({'world_sha':out['world_module_sha256'],'camera_sha':out['camera_module_sha256'],'palms':[{k:r[k]for k in ['id','sampled_alpha_crown_height_m','native_basal_gap_m']}for r in records],
  'tree_606':tree_record['native_analytical_projections']['606'],'hardware_606':hardware['606']},indent=2))
if __name__=='__main__':main()
