import bpy,json,time,sys
from pathlib import Path
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene;s.render.engine='BLENDER_EEVEE_NEXT';s.eevee.taa_render_samples=16;s.eevee.use_raytracing=False
s.render.resolution_x=360;s.render.resolution_y=640;s.render.resolution_percentage=100;s.render.threads_mode='FIXED';s.render.threads=4
s.render.use_persistent_data=True
log=[]
for i,f in enumerate([489,588,589,590,591]):
 s.frame_set(f);s.render.filepath=str(out/f'frame_{f:04d}.png');t=time.time();bpy.ops.render.render(write_still=True);log.append({'frame':f,'seconds':round(time.time()-t,3),'compile_cold_frame':i==0});(out/'render_metrics.json').write_text(json.dumps({'blender':bpy.app.version_string,'engine':s.render.engine,'samples':16,'dimensions':[360,640],'raytracing':False,'geometry_materials_unmodified':True,'frames':log},indent=2))
