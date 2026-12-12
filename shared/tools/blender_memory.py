"""Quality-preserving deduplication for independently built Blender scenes.

Only images with identical packed bytes AND matching interpretation are merged.
No resolution, pixels, sampling, geometry, materials-in-use or actions are changed.
"""
from __future__ import annotations
import hashlib,json,time
from pathlib import Path
import bpy

def _rss_kib():
 try:
  for line in Path('/proc/self/status').read_text().splitlines():
   if line.startswith('VmRSS:'):return int(line.split()[1])
 except OSError:pass
 return None

def _snapshot():
 images=[im for im in bpy.data.images if im.type not in {'RENDER_RESULT','COMPOSITING'}]
 return {'images':len(images),'materials':len(bpy.data.materials),'meshes':len(bpy.data.meshes),'actions_preserved':len(bpy.data.actions),'image_byte_buffer_estimate_bytes':sum(int(im.size[0])*int(im.size[1])*max(1,int(im.channels))*(4 if im.is_float else 1) for im in images),'image_float_rgba_upper_estimate_bytes':sum(int(im.size[0])*int(im.size[1])*4*4 for im in images),'process_current_rss_kib':_rss_kib()}

def _key(im):
 # Generated/dirty/movie/sequence/tiled/linked images may contain information
 # not represented by a single packed source file and are deliberately skipped.
 if im.library or im.source!='FILE' or im.type!='IMAGE' or im.is_dirty:return None
 if not im.packed_file:return None
 if hasattr(im,'packed_files') and len(im.packed_files)!=1:return None
 return (hashlib.sha256(im.packed_file.data).hexdigest(),im.colorspace_settings.name,im.alpha_mode,tuple(im.size),int(im.channels),bool(im.is_float),int(im.depth),bool(im.use_view_as_render))

def optimize_scene_images(report_path=None,purge_unused=True):
 started=time.monotonic();before=_snapshot();canonical={};remapped=[];skipped=[]
 for im in list(bpy.data.images):
  key=_key(im)
  if key is None:skipped.append(im.name);continue
  if key not in canonical:canonical[key]=im;continue
  keep=canonical[key]
  oldname=im.name;users=im.users
  if im.use_fake_user:keep.use_fake_user=True
  im.user_remap(keep)
  remapped.append({'removed':oldname,'canonical':keep.name,'packed_sha256':key[0],'colorspace':key[1],'alpha_mode':key[2],'size':list(key[3]),'users_remapped':users})
  bpy.data.images.remove(im)
 purged={'materials':[],'images':[]}
 if purge_unused:
  # Removing unused materials first releases their image references. Preserve
  # fake users and ALL animation/armature/mesh data for future reuse.
  for mat in list(bpy.data.materials):
   if mat.users==0 and not mat.use_fake_user and not mat.library:
    purged['materials'].append(mat.name);bpy.data.materials.remove(mat)
  for im in list(bpy.data.images):
   if im.users==0 and not im.use_fake_user and not im.library and im.type=='IMAGE':
    key=_key(im);purged['images'].append({'name':im.name,'packed_sha256':key[0] if key else None});bpy.data.images.remove(im)
 after=_snapshot();assert before['actions_preserved']==after['actions_preserved'],'Animation data must remain intact.'
 report={'operation':'deduplicate_identical_packed_images','before':before,'after':after,'duplicates_merged':len(remapped),'remapped':remapped,'purged':purged,'skipped_for_semantic_safety':skipped,'seconds':time.monotonic()-started,'quality_changes':{'image_resolution':False,'pixels':False,'geometry':False,'samples':False,'actions':False},'estimate_note':'Image buffer sums estimate texture storage only. Float RGBA is an upper representation estimate, not measured peak RAM; actual current process RSS is recorded separately.'}
 if report_path:
  p=Path(report_path);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(report,indent=2))
 print('IMAGE_MEMORY_OPTIMIZATION',json.dumps({'before':before,'after':after,'duplicates_merged':len(remapped),'unused_materials_removed':len(purged['materials']),'unused_images_removed':len(purged['images']),'seconds':report['seconds']}),flush=True)
 return report

if __name__=='__main__':
 import sys
 report=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else None
 optimize_scene_images(report)
