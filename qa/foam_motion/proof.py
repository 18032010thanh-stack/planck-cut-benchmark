"""Native held-card foam A/B, isolated from production.
Existing native Strawberry frames3198..3200 are baseline A.
Only the native volume material is modified; no raster input or overlay.
"""
import argparse,hashlib,json,os,sys,time
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'production'))
import render as base
BASELINE='003ea5744de0635921ed29e1ecbd499c11f69f13'
FRAMES=(3198,3199,3200)
VARIANTS={
    'advect':{'warp_time':12.,'warp_amplitude':.32,'voronoi_time':None},
    'evolve4d':{'warp_time':6.,'warp_amplitude':.17,'voronoi_time':8.}
}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def math_node(ns,ls,op,a,b,name):
    n=ns.new('ShaderNodeMath');n.name=n.label=name;n.operation=op
    for i,x in enumerate((a,b)):
        if isinstance(x,(int,float)):n.inputs[i].default_value=x
        else:ls.new(x,n.inputs[i])
    return n.outputs[0]
def patch(material,variant):
    if material.get('QA_FOAM_VARIANT'):
        assert material['QA_FOAM_VARIANT']==variant
        return
    ns=material.node_tree.nodes;ls=material.node_tree.links
    v=VARIANTS[variant];clock=ns['VOLUME_TIME'].outputs[0]
    warp=ns['FOAM_WARP'];vor=ns['QUANTUM_FOAM_WEB']
    old_add=vor.inputs['Vector'].links[0].from_node
    warp_scale=old_add.inputs[1].links[0].from_node
    assert old_add.operation=='ADD' and warp_scale.operation=='SCALE'
    warp_scale.inputs['Scale'].default_value=v['warp_amplitude']
    ls.new(math_node(ns,ls,'MULTIPLY',clock,v['warp_time'],'QA_WARP_TEMPORAL_RATE'),warp.inputs['W'])
    if v['voronoi_time'] is not None:
        vor.voronoi_dimensions='4D'
        ls.new(old_add.outputs['Vector'],vor.inputs['Vector'])
        ls.new(math_node(ns,ls,'MULTIPLY',clock,v['voronoi_time'],'QA_VORONOI_TEMPORAL_RATE'),vor.inputs['W'])
    # Raise dark interior, avoid clipping narrow emission peaks.
    edge=ns['FOAM_FILAMENT_WIDTH'];r=edge.color_ramp
    r.elements[1].position=.022;r.elements[1].color=(.54,.54,.54,1.)
    r.elements[2].position=.060
    vol=next(n for n in ns if n.type=='PRINCIPLED_VOLUME')
    old_density=vol.inputs['Density'].links[0].from_socket
    new_d=math_node(ns,ls,'MULTIPLY',old_density,.88,'QA_REDUCE_OPAQUE_PEAK')
    core=math_node(ns,ls,'MULTIPLY',edge.outputs[0],.61,'QA_EDGE_EMISSION')
    body=math_node(ns,ls,'MULTIPLY',ns['MICRO_CLOUDS'].outputs['Fac'],.18,'QA_BODY_EMISSION')
    e=math_node(ns,ls,'ADD',core,math_node(ns,ls,'ADD',body,.09,'QA_BODY_FLOOR'),'QA_SOFT_VOLUME_EMISSION')
    ls.new(new_d,vol.inputs['Density']);ls.new(e,vol.inputs['Emission Strength'])
    source=vol.inputs['Emission Color'].links[0].from_socket
    tint=ns.new('ShaderNodeVectorMath');tint.name='QA_NATIVE_PALETTE_GAIN'
    tint.operation='MULTIPLY';tint.inputs[1].default_value=(1.22,1.04,1.0)
    ls.new(source,tint.inputs[0]);ls.new(tint.outputs['Vector'],vol.inputs['Emission Color'])
    material['QA_FOAM_VARIANT']=variant
def materials(film):
    found={}
    for ob in film.sources['planck']['objects']+film.slices:
        if ob.type!='MESH':continue
        for m in ob.data.materials:
            if m and m.use_nodes and m.node_tree.nodes.get('QUANTUM_FOAM_WEB'):found[m.name]=m
    assert found
    return list(found.values())
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--variant',choices=tuple(VARIANTS),required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.film='strawberry';a.engine='cycles';a.samples=16;a.resolution_percentage=100
    a.output.mkdir(parents=True,exist_ok=True)
    film=base.Film(a);film.init_fruit_planes();scene=bpy.context.scene
    receipt={'baseline_commit':BASELINE,'baseline_artifact':16734892866,
        'commit':os.environ.get('GITHUB_SHA'),'film':a.film,'variant':a.variant,
        'parameters':VARIANTS[a.variant],'native_geometry':True,'reference_raster_playback':False,
        'blender':bpy.app.version_string,'samples':16,'engine':'cycles','status':'STARTED','frames':[]}
    try:
        for frame in FRAMES:
            state=film.update(frame);assert state['stage']=='planck'
            for m in materials(film):patch(m,a.variant)
            path=a.output/f'frame_{frame:06d}.png';scene.render.filepath=str(path.resolve())
            ts=time.monotonic();bpy.ops.render.render(write_still=True)
            state.update({'sha256':sha(path),'seconds':round(time.monotonic()-ts,3),
                'camera_location':tuple(scene.camera.location),
                'camera_rotation':tuple(scene.camera.rotation_euler),
                'camera_lens':scene.camera.data.lens,
                'material_clock':materials(film)[0].node_tree.nodes['VOLUME_TIME'].outputs[0].default_value})
            receipt['frames'].append(state)
            print('FRAME_RECEIPT '+json.dumps(state),flush=True)
        receipt['status']='TECHNICAL_PASS'
    except Exception as exc:
        receipt['status']='FAILED';receipt['error']=str(exc);raise
    finally:(a.output/'receipt.json').write_text(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
