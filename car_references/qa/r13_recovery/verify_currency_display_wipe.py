"""Synthetic finishing/guard and pinned OCIO checks; never runs Blender."""
from pathlib import Path
import argparse,ast,copy,hashlib,json,struct,sys,tempfile,zlib
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from car_references.infra import currency_display_wipe as W
from car_references.video01 import currency_optical_layer as FX


def run(output,ocio_runtime,ocio_config):
 output=Path(output);output.mkdir(parents=True,exist_ok=True);checks={};negative=[]
 rng=np.random.default_rng(387);base=rng.integers(0,256,(24,32,3),dtype=np.uint8)
 rgba=rng.integers(0,256,(24,32,4),dtype=np.uint8);rgba[:8,:,3]=0;rgba[16:,:,3]=255
 # Cross-check CRC/filter decoding against independent Pillow and handcrafted
 # PNG files using each PNG filter, including Paeth and row-boundary cases.
 original=rgba.tobytes();h,w=rgba.shape[:2];stride=w*4
 def chunk(k,p):return struct.pack('>I',len(p))+k+p+struct.pack('>I',zlib.crc32(k+p)&0xffffffff)
 for f in range(5):
  raw=bytearray();previous=bytes(stride)
  for y in range(h):
   row=original[y*stride:(y+1)*stride];encoded=bytearray(stride)
   for x,value in enumerate(row):
    a=row[x-4] if x>=4 else 0;b=previous[x];c=previous[x-4] if x>=4 else 0
    if f==0:prediction=0
    elif f==1:prediction=a
    elif f==2:prediction=b
    elif f==3:prediction=(a+b)//2
    else:
     p=a+b-c;pa,pb,pc=abs(p-a),abs(p-b),abs(p-c);prediction=a if pa<=pb and pa<=pc else b if pb<=pc else c
    encoded[x]=(value-prediction)&255
   raw.append(f);raw.extend(encoded);previous=row
  data=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')
  path=output/('filter_%d.png'%f);path.write_bytes(data)
  checks['png_filter_'+str(f)]=W.read_png(path)[3]==original and Image.open(path).tobytes()==original
 fixture=output/'synthetic';directory=fixture/'receipts'/'currency_display_wipe';directory.mkdir(parents=True,exist_ok=True)
 W.write_png(directory/'base.png',w,h,3,base.tobytes());W.write_png(directory/'fx.png',w,h,4,original)
 W.write_png(directory/'native.png',w,h,3,base.tobytes());main=fixture/'main.png';main.write_bytes((directory/'native.png').read_bytes())
 frame=387;producer=W.producer_identity();native_hash=W.sha(main)
 view={'display_device':'sRGB','view_transform':'AgX','look':'AgX - Medium High Contrast','exposure':0.,'gamma':1.,'ocio_config_sha256':W.PINNED_OCIO_SHA256}
 declaration={'schema':W.SCHEMA,'producer':producer,'frame_zero_based':frame,'enabled':True,'alpha_display':W.ALPHAS[frame],'additional_scene_renders':0,'view':view}
 setup={'schema':W.SCHEMA,'producer':producer,'frame_zero_based':frame,'enabled':True,'declaration':declaration,
  'shot':'V01_S18','source_plan_id':'SYNTHETIC_UNIT_FIXTURE_NOT_RENDER','source_commit':'synthetic-not-native','run_id':'synthetic','run_attempt':'1','width':w,'height':h,'samples':1,'additional_scene_renders':0,'view':view,
  'base_file':'receipts/currency_display_wipe/base.png','FX_RGBA_sha256':'synthetic-exr','note_mask_sha256':'synthetic-mask','native_composite_sha256':W.canonical_hash({'synthetic':True}),'tree_sha256':'synthetic-tree'}
 native={'schema':W.SCHEMA,'producer':producer,'frame_zero_based':frame,'enabled':True,'additional_scene_renders':0,'native_main_sha256':native_hash,'setup':setup,
  'native_binding':{'schema':W.SCHEMA,'producer':producer,'frame_zero_based':frame,'enabled':True,'native_branch_verified':True,'setup_sha256':W.canonical_hash(setup),'view':view,'tree_sha256':'synthetic-tree'},
  'base_png':W._file_record(directory/'base.png',fixture),'native_main_png':W._file_record(directory/'native.png',fixture),'display_fx_png':W._file_record(directory/'fx.png',fixture),
  'FX_RGBA':{'sha256':'synthetic-exr','decoded_float32_sha256':'synthetic-decoded'},'note_mask':{'sha256':'synthetic-mask'},
  'FX_display_conversion':{'input_EXR_sha256':'synthetic-exr','view':view,'source_decoded_float32_sha256':'synthetic-decoded','input_alpha_mode':'PREMUL','output_alpha_mode':'STRAIGHT_PNG','native_scene_restored_exact':True,'source_packed_bytes_unchanged':True,'source_decoded_pixels_unchanged':True,'additional_scene_renders':0,'alpha_max_error_after_quantization':0.}}
 finish=W.finish_display(main,frame,native,fixture)
 result=np.frombuffer(W.read_png(main)[3],dtype=np.uint8).reshape(h,w,3)
 white=np.floor(base.astype(float)*(1-W.ALPHAS[frame])+255*W.ALPHAS[frame]+.5)
 alpha=rgba[:,:,3:4].astype(np.int64)
 expected=((rgba[:,:,:3].astype(np.int64)*alpha+white.astype(np.int64)*(255-alpha)+127)//255).astype(np.uint8)
 checks['display_white_then_FX_over_exact']=np.array_equal(result,expected)
 checks['opaque_FX_unwhitened']=np.array_equal(result[16:],rgba[16:,:,:3])
 checks['transparent_FX_keeps_whitened_base']=np.array_equal(result[:8],white[:8].astype(np.uint8))
 title_path=directory/'native_title.png';W.write_png(title_path,w,h,4,original)
 title_white=W.whiten_title(title_path,frame,finish,fixture)
 checks['title_alpha_byte_exact']=W.read_png(fixture/title_white['image']['file'])[3][3::4]==original[3::4]
 occlusion={'frame_zero_based':frame,'native_beauty_sha256':native_hash,'sha256':'synthetic-mask','FX_RGBA_sha256':'synthetic-exr','provenance':FX.MASK_PROVENANCE,'producer':FX.producer_identity()}
 chain=W.validate_mask_chain(finish,native,occlusion,finish['output_sha256'])
 record={'currency_display_wipe_native':native,'currency_display_wipe_finishing':finish,'native_main_beauty_sha256':native_hash,
  'builder_metadata':{'currency_display_wipe':declaration},'currency_fx':{'capture':{'RGBA':native['FX_RGBA'],'note_mask':native['note_mask']},'composite':{'synthetic':True}},
  'display_fade_finishing':{'alpha':1.,'input_sha256':finish['output_sha256'],'output_sha256':finish['output_sha256']},'title_occlusion':occlusion,
  'title_overlay':{'visible':True,'file':str(title_path.relative_to(fixture)),'sha256':W.sha(title_path),'raw_beauty_sha256':finish['output_sha256'],'display_white_overlay':title_white,'approved_currency_finish_chain':chain}}
 context={'frame':frame,'shot':'V01_S18','plan_id':'SYNTHETIC_UNIT_FIXTURE_NOT_RENDER','git_sha':'synthetic-not-native','run_id':'synthetic','run_attempt':'1','width':w,'height':h,'samples':1}
 checks['synthetic_complete_finish_chain']=W.verify_artifacts(record,fixture,**context)['exact_display_pixel_equation_verified']
 for key,value in [('native_beauty_sha256','swapped-beauty'),('sha256','swapped-mask'),('frame_zero_based',394),('FX_RGBA_sha256','swapped-exr')]:
  wrong=copy.deepcopy(occlusion);wrong[key]=value
  try:W.validate_mask_chain(finish,native,wrong,finish['output_sha256'])
  except ValueError:negative.append(key)
 checks['native_mask_frame_EXR_and_beauty_swap_rejected']=len(negative)==4
 changed=copy.deepcopy(record);changed['currency_display_wipe_native']['setup']['source_commit']='other'
 try:W.verify_artifacts(changed,fixture,**context)
 except ValueError:checks['source_commit_swap_rejected']=True
 else:checks['source_commit_swap_rejected']=False
 bad=bytearray((directory/'base.png').read_bytes());bad[-5]^=1;(directory/'bad_crc.png').write_bytes(bad)
 try:W.read_png(directory/'bad_crc.png')
 except ValueError:checks['PNG_corruption_rejected']=True
 else:checks['PNG_corruption_rejected']=False
 tree=ast.parse((ROOT/'car_references/infra/render_job.py').read_text())
 for n in tree.body:
  if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='DRIVER'for t in n.targets):compile(ast.literal_eval(n.value),'generated_driver','exec')
 checks['generated_driver_compiles']=True
 module_ast=ast.parse(Path(W.__file__).read_text())
 render_calls=[ast.unparse(n.func)for n in ast.walk(module_ast)if isinstance(n,ast.Call)and ast.unparse(n.func).endswith('ops.render.render')]
 checks['no_new_render_operator']=not render_calls
 sys.path.insert(0,str(ocio_runtime));import PyOpenColorIO as ocio
 config=Path(ocio_config);checks['pinned_OCIO_config_sha256']=W.sha(config)==W.PINNED_OCIO_SHA256
 cfg=ocio.Config.CreateFromFile(str(config));group=ocio.GroupTransform()
 group.appendTransform(ocio.LookTransform(src='Linear Rec.709',dst='Linear Rec.709',looks='AgX - Medium High Contrast'))
 group.appendTransform(ocio.DisplayViewTransform(src='Linear Rec.709',display='sRGB',view='AgX'))
 cpu=cfg.getProcessor(group).getDefaultCPUProcessor();old={387:.60,393:.55,394:.20,395:.035};color=[]
 for f in W.ALPHAS:
  for name,rgb in [('black',(0.,0.,0.)),('midgray',(.18,.18,.18)),('warm',(.35,.08,.025)),('bright',(1.5,1.,.5))]:
   source=np.array(rgb);base_display=np.array(cpu.applyRGB(source.tolist()))
   old_display=np.array(cpu.applyRGB(((1-old[f])*source+old[f]).tolist()))
   candidate=(1-W.ALPHAS[f])*base_display+W.ALPHAS[f]
   color.append({'frame':f,'fixture':name,'base_scene_linear':list(rgb),'base_display':base_display.tolist(),'old_linear_field_display':old_display.tolist(),'candidate_display':candidate.tolist()})
 checks['black_F387_old_wrong_candidate_measured']=abs(color[0]['old_linear_field_display'][0]-.7330948)<1e-5 and abs(color[0]['candidate_display'][0]-W.ALPHAS[387])<1e-6
 report={'schema':'V01_R13_DISPLAY_WHITE_PURE_NUMERIC_VERIFICATION_01','scope':'Synthetic pixel/PNG/SHA tests and pinned OCIO only; not Blender native capture or appearance proof','checks':checks,'all_checks_pass':all(checks.values()),'module_sha256':W.sha(W.__file__),'render_job_sha256':W.sha(ROOT/'car_references/infra/render_job.py'),'additional_local_Blender_renders':0,'native_visual_pass':False,'native_motion_pass':False,'OCIO_config_sha256':W.sha(config),'color_fixtures':color,'negative_cases_rejected':negative}
 destination=ROOT/'car_references/qa/r13_recovery/CURRENCY_DISPLAY_WIPE_NUMERIC_PROOF.json';destination.write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({k:v for k,v in report.items()if k!='color_fixtures'},indent=2))
 if not all(checks.values()):raise SystemExit(1)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--ocio-runtime',required=True);p.add_argument('--ocio-config',required=True);a=p.parse_args();run(a.output,a.ocio_runtime,a.ocio_config)
