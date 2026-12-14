"""GitHub-only radiometric chart at the future S24 actor depth.

Four matched renders (smoke on/off, chart colors A/B) measure each exact ray's
contrast transmission. No actor, source pixels, production pose/material edits
or final scene snapshots. Common random samples, no denoising/compositor.
"""
from __future__ import annotations
from array import array
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
SCHEMA='V01_REACTION_HAZE_MATCHED_RAY_DEPTH_PROBE_01'
FRAME_SET=(534,546,558)
HEIGHTS=(.75,1.15,1.60,1.87)
CHART_X=(2.03,2.065,2.1,2.135,2.17)
CHART_Y=-.3
CHART_HEIGHT=.06
LEVELS=(.02,.8)
VISIBILITY=('visible_shadow','visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter')


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def production_fingerprint(scene,original_objects,original_materials):
    from car_references.qa.clean_paint_r12.native_component_probe import _tree_payload
    objects=[]
    for ob in sorted(original_objects,key=lambda o:o.name):
        row={'name':ob.name,'type':ob.type,'world':list(v for r in ob.matrix_world for v in r),
             'hide_render':ob.hide_render,'data':ob.data.name if ob.data else None,
             'visibility':{k:getattr(ob,k) for k in ('visible_camera',)+VISIBILITY}}
        if ob.type=='MESH':
            coords=array('f',[0.])*(3*len(ob.data.vertices));ob.data.vertices.foreach_get('co',coords)
            row['vertices_sha256']=hashlib.sha256(coords.tobytes()).hexdigest()
            row['faces']=[list(p.vertices) for p in ob.data.polygons]
            row['materials']=[m.name if m else None for m in ob.data.materials]
        elif ob.type=='LIGHT':
            row['light']={'type':ob.data.type,'energy':ob.data.energy,'color':list(ob.data.color)}
        objects.append(row)
    cam=scene.camera
    return digest({'objects':objects,'materials':[{ 'name':m.name,'nodes':_tree_payload(m.node_tree) if m.use_nodes else None,
                        'diffuse':list(m.diffuse_color)} for m in sorted(original_materials,key=lambda m:m.name)],
        'world':_tree_payload(scene.world.node_tree),'compositor':_tree_payload(scene.node_tree),
        'camera':{'name':cam.name,'lens':cam.data.lens,'sensor_height':cam.data.sensor_height,
                  'sensor_fit':cam.data.sensor_fit,'shift':[cam.data.shift_x,cam.data.shift_y],
                  'clip':[cam.data.clip_start,cam.data.clip_end],'dof':cam.data.dof.use_dof},
        'view':[scene.view_settings.view_transform,scene.view_settings.look,scene.view_settings.exposure,scene.view_settings.gamma]})


def make_chart(scene):
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    materials=[];emissions=[];objects=[];meshes=[];records=[]
    for index,level in enumerate(LEVELS):
        mat=bpy.data.materials.new('QA ONLY reaction chart '+str(index));mat.use_nodes=True
        mat.node_tree.nodes.clear();em=mat.node_tree.nodes.new('ShaderNodeEmission');em.inputs['Color'].default_value=(level,level,level,1)
        em.inputs['Strength'].default_value=1
        out=mat.node_tree.nodes.new('ShaderNodeOutputMaterial');mat.node_tree.links.new(em.outputs[0],out.inputs['Surface'])
        mat.cycles.emission_sampling='NONE'
        if mat.cycles.emission_sampling!='NONE':raise RuntimeError('QA chart must not be sampled as scene lighting')
        materials.append(mat);emissions.append(em)
    for band,z in enumerate(HEIGHTS):
        for cell,(left,right) in enumerate(zip(CHART_X,CHART_X[1:])):
            points=[(left,CHART_Y,z-CHART_HEIGHT/2),(right,CHART_Y,z-CHART_HEIGHT/2),
                    (right,CHART_Y,z+CHART_HEIGHT/2),(left,CHART_Y,z+CHART_HEIGHT/2)]
            mesh=bpy.data.meshes.new(f'QA ONLY depth chart mesh {band}_{cell}');mesh.from_pydata(points,[],[(0,1,2,3)]);mesh.update()
            mesh.materials.append(materials[cell%2]);ob=bpy.data.objects.new(f'QA ONLY depth chart {band}_{cell}',mesh);scene.collection.objects.link(ob)
            ob.visible_camera=True
            for key in VISIBILITY:setattr(ob,key,False)
            if not ob.visible_camera or any(getattr(ob,key) for key in VISIBILITY):raise RuntimeError('QA chart ray visibility failed')
            projected=[]
            for point in points:
                p=world_to_camera_view(scene,scene.camera,Vector(point))
                if p.z<=0 or not (.42<p.x<.58 and .13<p.y<.72):raise RuntimeError('QA chart falls outside bounded native render region')
                projected.append([p.x*scene.render.resolution_x,(1-p.y)*scene.render.resolution_y])
            records.append({'band':band,'cell':cell,'world_height':z,'world_corners':points,'pixel_corners_top_left':projected,
                            'material_group':cell%2,'camera_only':True,'light_sampling':'NONE'})
            objects.append(ob);meshes.append(mesh)
    return {'objects':objects,'meshes':meshes,'materials':materials,'emissions':emissions,'records':records}


def main():
    if os.environ.get('GITHUB_ACTIONS')!='true':raise RuntimeError('This Blender diagnostic runs only on GitHub Actions')
    import bpy
    if bpy.app.version[:3]!=(4,3,2):raise RuntimeError('Use pinned Blender4.3.2')
    sys.path.insert(0,str(ROOT))
    from car_references.video01.environment import build_scene
    from car_references.qa.clean_paint_r12.native_component_probe import read_exr_header,validate_capture_exr_header
    plan=json.loads((ROOT/'car_render_plan.json').read_text());request=plan['request']
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    if commit!=plan['git_sha'] or commit!=os.environ['GITHUB_SHA']:raise RuntimeError('Immutable plan/source mismatch')
    if (request.get('qa_only_mode')!=SCHEMA or request['frames']!=list(FRAME_SET) or request['save_blend'] or
        (request['width'],request['height'],request['samples'])!=(360,640,64)):
        raise RuntimeError('Explicit bounded chart-only request required')
    identity=dict(plan);expected_id=identity.pop('plan_id')
    if digest(identity)!=expected_id:raise RuntimeError('Immutable plan digest mismatch')
    for name,sha in plan['source_hashes'].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha:raise RuntimeError('Source changed after planning: '+name)
    jobs=[j for j in plan['jobs'] if j['id']==os.environ.get('CAR_JOB_ID')]
    if len(jobs)!=1 or len(jobs[0]['frames'])!=1:raise RuntimeError('One explicit frame per chart job required')
    frame=jobs[0]['frames'][0]
    if frame not in FRAME_SET:raise RuntimeError('Out-of-scope chart frame')
    out=ROOT/'car_reaction_depth'/f'F{frame:06d}';out.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    builder=build_scene(frame,360,640,64);scene=bpy.context.scene
    if builder.get('characters_included') or builder['frame']!=frame:raise RuntimeError('Only the existing environment is eligible')
    haze=builder.get('crash_preimpact_smoke',{})
    medium=scene.objects.get(haze.get('medium_object',''))
    if not haze.get('applied') or medium is None or medium.hide_render:raise RuntimeError('Expected the active preimpact world haze')
    if scene.camera.data.dof.use_dof or scene.render.use_motion_blur:raise RuntimeError('Static sharp chart needs the existing non-DOF/non-blurred reaction camera')
    originals=list(scene.objects);original_mats=list(bpy.data.materials);names=set(o.name for o in originals)
    before=production_fingerprint(scene,originals,original_mats)
    r=scene.render;cycles=scene.cycles;image=r.image_settings
    saved_render={k:getattr(r,k) for k in ['filepath','use_compositing','use_border','use_crop_to_border','border_min_x','border_max_x','border_min_y','border_max_y']}
    saved_cycles={k:getattr(cycles,k) for k in ['samples','seed','use_animated_seed','use_adaptive_sampling','use_denoising']}
    saved_image={k:getattr(image,k) for k in ['file_format','color_mode','color_depth','exr_codec','color_management']}
    saved_space=image.linear_colorspace_settings.name;saved_nodes=scene.use_nodes;saved_hide=medium.hide_render
    layer=scene.view_layers[0];saved_layer_denoise=layer.cycles.use_denoising
    chart=None
    report={'schema':SCHEMA,'git_sha':commit,'run_id':os.environ['GITHUB_RUN_ID'],'run_attempt':os.environ['GITHUB_RUN_ATTEMPT'],
        'plan_id':expected_id,'job_id':jobs[0]['id'],'frame_zero_based':frame,'blender_version':bpy.app.version_string,
        'diagnostic_only':True,'production_frame':False,'characters_included':False,'source_pixels_used':False,
        'actor_plane_world_y':CHART_Y,'probe_heights_world_z':list(HEIGHTS),'levels_scene_linear':list(LEVELS),
        'same_ray_swapped_colors':True,'original_scene_fingerprint':before,'builder_metadata':builder,
        'linear_domain':'Linear Rec.709; pre-AgX/pre-compositor; original camera vignette remains and cancels in matched contrast ratio',
        'profile':{'dimensions':[360,640],'samples':64,'seed':19000+frame,'adaptive_sampling':False,'denoising':False,
                   'full_frame':True,'chart_expected_normalized_region':[.42,.58,.13,.72],'crop_to_border':False},
        'renders':[],'production_restored':False,'visual_pass':False,'motion_pass':False,'status':'IN_PROGRESS_QA_CHART_ONLY'}
    save(out/'probe_receipt.json',report)
    try:
        chart=make_chart(scene);report['chart']=chart['records']
        cycles.samples=64;cycles.seed=19000+frame;cycles.use_animated_seed=False;cycles.use_adaptive_sampling=False;cycles.use_denoising=False;layer.cycles.use_denoising=False
        scene.use_nodes=False;r.use_compositing=False;r.use_border=False;r.use_crop_to_border=False
        for smoke_on in (False,True):
            medium.hide_render=not smoke_on
            for swapped in (False,True):
                for index,em in enumerate(chart['emissions']):
                    value=LEVELS[1-index if swapped else index];em.inputs['Color'].default_value=(value,value,value,1.)
                bpy.context.view_layer.update()
                tag=('smoke_on' if smoke_on else 'smoke_off')+('_B' if swapped else '_A')
                path=out/(tag+'_linear.exr');image.file_format='OPEN_EXR';image.color_mode='RGBA';image.color_depth='32';image.exr_codec='ZIP';image.color_management='OVERRIDE';image.linear_colorspace_settings.name='Linear Rec.709';r.filepath=str(path)
                started=time.monotonic();bpy.ops.render.render(write_still=True);elapsed=time.monotonic()-started
                header=read_exr_header(path);validate_capture_exr_header(header,(360,640))
                image.file_format='PNG';image.color_mode='RGB';image.color_depth='8';image.color_management='FOLLOW_SCENE'
                png=out/(tag+'_display.png');bpy.data.images['Render Result'].save_render(str(png),scene=scene)
                report['renders'].append({'tag':tag,'smoke_on':smoke_on,'swapped':swapped,'render_seconds':elapsed,
                    'linear_file':path.name,'linear_bytes':path.stat().st_size,'linear_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                    'linear_exr_header':header,'display_file':png.name,'display_sha256':hashlib.sha256(png.read_bytes()).hexdigest()})
                save(out/'probe_receipt.json',report)
    finally:
        medium.hide_render=saved_hide
        for key,value in saved_render.items():setattr(r,key,value)
        for key,value in saved_cycles.items():setattr(cycles,key,value)
        for key,value in saved_image.items():setattr(image,key,value)
        image.linear_colorspace_settings.name=saved_space;scene.use_nodes=saved_nodes;layer.cycles.use_denoising=saved_layer_denoise
        if chart:
            for ob in chart['objects']:bpy.data.objects.remove(ob,do_unlink=True)
            for mesh in chart['meshes']:
                if mesh.users:raise RuntimeError('QA chart mesh leaked into production object')
                bpy.data.meshes.remove(mesh)
            for mat in chart['materials']:
                if mat.users:raise RuntimeError('QA chart material leaked into production geometry')
                bpy.data.materials.remove(mat)
        bpy.context.view_layer.update()
        after=production_fingerprint(scene,originals,original_mats)
        restored_settings={
            'render':{key:getattr(r,key) for key in saved_render},
            'cycles':{key:getattr(cycles,key) for key in saved_cycles},
            'image':{key:getattr(image,key) for key in saved_image},
            'linear_colorspace':image.linear_colorspace_settings.name,
            'use_nodes':scene.use_nodes,'layer_denoising':layer.cycles.use_denoising,
        }
        expected_settings={'render':saved_render,'cycles':saved_cycles,'image':saved_image,
            'linear_colorspace':saved_space,'use_nodes':saved_nodes,'layer_denoising':saved_layer_denoise}
        report['temporary_settings_readback_preserved']=(restored_settings==expected_settings)
        report['expected_restored_settings']=expected_settings
        report['actual_restored_settings']=restored_settings
        report['production_restored']=(after==before and set(o.name for o in scene.objects)==names
                                       and report['temporary_settings_readback_preserved'])
        report['restored_scene_fingerprint']=after
        report['status']='FOUR_MATCHED_NATIVE_CHART_RENDERS_PENDING_LINEAR_ANALYSIS' if len(report['renders'])==4 and report['production_restored'] else 'INCOMPLETE_OR_RESTORE_FAILED'
        save(out/'probe_receipt.json',report)
        if not report['production_restored']:raise RuntimeError('QA chart changed the retained production scene')
    if len(report['renders'])!=4:raise RuntimeError('Missing matched chart captures')
    print(json.dumps({'frame':frame,'renders':4,'production_restored':True,'status':report['status']}),flush=True)


if __name__=='__main__':main()
