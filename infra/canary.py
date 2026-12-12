import bpy, json, os, platform, time
from pathlib import Path
from mathutils import Vector
out=Path('canary_output');out.mkdir(exist_ok=True)
start=time.perf_counter()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
bpy.ops.mesh.primitive_cube_add(location=(0,0,1))
cube=bpy.context.object
mat=bpy.data.materials.new('canary_blue');mat.diffuse_color=(0.03,0.3,0.8,1);cube.data.materials.append(mat)
bpy.ops.mesh.primitive_plane_add(size=200)
plane=bpy.context.object
pm=bpy.data.materials.new('canary_ground');pm.diffuse_color=(0.3,0.3,0.3,1);plane.data.materials.append(pm)
bpy.ops.object.camera_add(location=(5,-8,5))
cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,1))-cam.location).to_track_quat('-Z','Y').to_euler();scene.camera=cam
bpy.ops.object.light_add(type='AREA',location=(1,-3,6));bpy.context.object.data.energy=1600;bpy.context.object.data.shape='DISK';bpy.context.object.data.size=5
scene.world=bpy.data.worlds.new('World');scene.world.color=(0.5,0.5,0.5)
scene.render.resolution_x=1080;scene.render.resolution_y=1920;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.fps=24
receipt={'blender':bpy.app.version_string,'platform':platform.platform(),'run_id':os.environ.get('GITHUB_RUN_ID'),'git_sha':os.environ.get('GITHUB_SHA'),'cpu_count':os.cpu_count(),'setup_seconds':time.perf_counter()-start,'renders':[]}
for eng in ['BLENDER_EEVEE_NEXT','CYCLES']:
 scene.render.engine=eng
 if eng=='CYCLES':
  scene.cycles.device='CPU';scene.cycles.samples=16;scene.cycles.use_denoising=True
 else:
  scene.eevee.taa_render_samples=16
 scene.render.filepath=str(out/(eng+'.png'))
 t=time.perf_counter();bpy.ops.render.render(write_still=True)
 receipt['renders'].append({'engine':eng,'seconds':time.perf_counter()-t,'resolution':[1080,1920],'samples':16,'file':scene.render.filepath})
 (out/'receipt.json').write_text(json.dumps(receipt,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(out/'canary.blend'))
