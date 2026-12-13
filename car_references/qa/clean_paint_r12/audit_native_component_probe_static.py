"""Pure source/API/schema checks for the native same-render probe.

Does not import Blender, render, or construct an image. EXR fixtures contain
headers only and are explicitly not native render evidence. The authoritative
pass-name contract is extracted from the pinned upstream engine.py AST.
"""
from pathlib import Path
import argparse
import ast
import hashlib
import importlib.util
import json
import struct
import tempfile


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--blender-source-dir',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    helper=Path(__file__).with_name('native_component_probe.py')
    spec=importlib.util.spec_from_file_location('clean_paint_probe_static_only',helper)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    engine=args.blender_source_dir/'engine.py';source=engine.read_text()
    digest=hashlib.sha256(engine.read_bytes()).hexdigest()
    if digest!='4da94017b332fceee8cd5d9d439dee9a37148e9c9345e6b196e26a53c49cf49a':
        raise RuntimeError('Expected exact Blender4.3.2 Cycles pass-registration source')
    tree=ast.parse(source)
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='list_render_passes')
    registered={}
    for node in ast.walk(fn):
        if not isinstance(node,ast.Yield) or not isinstance(node.value,ast.Tuple):continue
        parts=node.value.elts
        if len(parts)==3 and all(isinstance(p,ast.Constant) for p in parts):
            registered[parts[0].value]={'channels':parts[1].value,'type':parts[2].value}
    if '"Combined_%s" % lightgroup.name' not in ast.get_source_segment(source,fn):
        raise RuntimeError('Native light-group naming contract changed')
    for name in m.GROUPS:registered['Combined_'+name]={'channels':'RGB','type':'COLOR'}
    kinds={'COLOR':'RGBA','VECTOR':'VECTOR','VALUE':'VALUE'}
    verified=[]
    for stem,socket,kind in m.PASS_SPECS:
        render_name='Combined' if socket=='Image' else socket
        if render_name not in registered or kinds[registered[render_name]['type']]!=kind:
            raise RuntimeError('Unsupported 4.3.2 socket '+socket)
        verified.append({'stem':stem,'socket':socket,'type':kind,'upstream':registered[render_name]})
    code=helper.read_text();htree=ast.parse(code)
    calls=[ast.unparse(n.func) for n in ast.walk(htree) if isinstance(n,ast.Call)]
    ops=sorted(set(c for c in calls if c.startswith('bpy.ops.')))
    if ops!=['bpy.ops.scene.view_layer_remove_lightgroup']:
        raise RuntimeError('Probe acquired an unreviewed Blender operator: '+repr(ops))
    new_nodes=[]
    for n in ast.walk(htree):
        if isinstance(n,ast.Call) and ast.unparse(n.func)=='nodes.new':
            if not n.args or not isinstance(n.args[0],ast.Constant):raise RuntimeError('Dynamic unreviewed node type')
            new_nodes.append(n.args[0].value)
    if set(new_nodes)!={'CompositorNodeMixRGB','CompositorNodeRLayers','CompositorNodeCryptomatteV2','CompositorNodeOutputFile'}:
        raise RuntimeError('Probe acquired a shader/world/geometry node mutation')
    noops=[m.prepare_clean_paint_component_probe(f,None) for f in (0,143,180,182,289,291,622)]
    if any(r['applied'] or r['scene_mutated'] for r in noops):raise RuntimeError('Out-of-scope probe mutated scene')
    invalid=[]
    for f in (True,181.,'181',None):
        try:m.prepare_clean_paint_component_probe(f,None)
        except ValueError:invalid.append(repr(f))
        else:raise RuntimeError('Invalid frame accepted')
    stems=[r[0] for r in m.PASS_SPECS]+['glare_input','glare_output','paint_coverage']
    paths=[m._expected_file(Path('/job/receipts/paint_components/F000290'),s,290) for s in stems]
    if len(set(paths))!=26 or any(p.suffix!='.exr' or p.parent.name!='F000290' for p in paths):
        raise RuntimeError('Diagnostic file schema collided')
    # Header-only fixtures exercise parser and precision/domain rejection.
    def fixture(pixel_type=2,compression=3,version=2,window=(0,0,719,1279),channels=('R','G','B','A')):
        def attr(name,kind,value):return name.encode()+b'\0'+kind.encode()+b'\0'+struct.pack('<I',len(value))+value
        ch=b''.join(n.encode()+b'\0'+struct.pack('<iB3xii',pixel_type,0,1,1) for n in channels)+b'\0'
        return (struct.pack('<II',20000630,version)+attr('channels','chlist',ch)+
                attr('compression','compression',bytes([compression]))+
                attr('dataWindow','box2i',struct.pack('<4i',*window))+
                attr('displayWindow','box2i',struct.pack('<4i',*window))+b'\0')
    cases=[]
    with tempfile.TemporaryDirectory(prefix='paint_probe_exr_header_schema_') as tmp:
        path=Path(tmp)/'HEADER_ONLY_NOT_RENDER.exr'
        for name,kwargs,accepted in [('float32_zip',{},True),('float32_long_names',{'version':1026},True),
                ('reject_half',{'pixel_type':1},False),('reject_lossy_codec',{'compression':8},False),
                ('reject_cropped',{'window':(20,20,500,900)},False),
                ('reject_XYZ_channels',{'channels':('X','Y','Z')},False),
                ('reject_multipart',{'version':4098},False)]:
            path.write_bytes(fixture(**kwargs))
            try:
                header=m.read_exr_header(path);m.validate_capture_exr_header(header,[720,1280]);ok=True
            except ValueError:ok=False
            if ok!=accepted:raise RuntimeError('EXR header gate disagrees with intended schema: '+name)
            cases.append({'case':name,'accepted':ok})
        path.write_bytes(fixture()[:40])
        try:m.read_exr_header(path)
        except ValueError:cases.append({'case':'reject_truncated_header','accepted':False})
        else:raise RuntimeError('Truncated header accepted')
    result={'schema':'V01_R12_NATIVE_PAINT_PROBE_STATIC_API_SCHEMA_AUDIT_R01',
        'helper_sha256':hashlib.sha256(helper.read_bytes()).hexdigest(),
        'pinned_upstream_engine_sha256':digest,'verified_pass_sockets':verified,
        'new_compositor_node_types':sorted(set(new_nodes)),'Blender_operators':ops,
        'render_operator_calls':0,'source_frame_or_AI_resources_used':False,
        'outside_scope_noops_before_bpy_import':noops,'invalid_frames_rejected':invalid,
        'capture_filenames_F290':[str(p) for p in paths],
        'header_only_fixture_results':cases,'actual_Blender_execution':False,
        'actual_EXR_images_created':False,'status':'STATIC_API_AND_SCHEMA_PASS_NATIVE_BUILD_AND_RENDER_PENDING',
        'pending':['Native node/property availability and exact output headers','RGBA packing preserves actual data values',
                   'Production-scene fingerprint before/after prepare, render and cleanup',
                   'Actual EXR full pixel decode and component analysis']}
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'helper_sha256':result['helper_sha256'],'verified_sockets':len(verified),
        'capture_files':len(paths),'header_cases':cases,'status':result['status']},indent=2))


if __name__=='__main__':main()
