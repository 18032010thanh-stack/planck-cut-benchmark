"""Measured display-white edit behind native currency; zero additional renders.

The original packed linear FX/AlphaOver/mask proof remains untouched. An
additive same-render base branch and a color-managed export of that exact FX
supply an explicitly verified display finish. Original native proof hashes
are never reassigned to the finished image.
"""
from __future__ import annotations
from array import array
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import struct
import sys
import zlib

from ..video01 import currency_optical_layer as fx

SCHEMA='V01_R13_CURRENCY_DISPLAY_WHITE_01'
DECLARATION='currency_display_wipe_json'
NATIVE_PROPERTY='currency_display_wipe_native_branch_json'
NODE_PREFIX='V01 display white'
ALPHAS={387:.49456521470344994,393:.6602170248140942,394:.33081422930315757,395:0.}
SOURCE_SHA256='f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
PINNED_OCIO_SHA256='6a072a5e34fb520a35ee858b3b46271504ddd325fc112d2a78a8be75ea333f56'
WHITE_RGB=(255,255,255)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def producer_identity():
    return {'module':'car_references.infra.currency_display_wipe','module_sha256':sha(__file__),
            'method':'SAME_RENDER_BASE_AND_COLOR_MANAGED_NATIVE_FX_DISPLAY_WHITE',
            'additional_scene_renders':0}


def declare(scene,frame):
    if frame not in ALPHAS:return None
    if type(frame) is not int:raise ValueError('White edit requires an absolute integer source frame')
    record={'schema':SCHEMA,'frame_zero_based':frame,'enabled':ALPHAS[frame]>0.,
            'alpha_display':ALPHAS[frame],'white_rgb8':list(WHITE_RGB),'producer':producer_identity(),
            'reference_sha256':SOURCE_SHA256,'additional_scene_renders':0,'view':_view(scene),
            'source_measurement':'F386/387 stable phone pixels; F397/398-stable cabin pixels for F393/394/395',
            'weight_status':'SOURCE_MEASURED_DISPLAY_CANDIDATE_NOT_NATIVE_VISUAL_PASS',
            'native_white_field_required_absent':True,'phone_linear_white_mix_required_zero':True,
            'title_rule':'white-blend title RGB; preserve native title alpha; then original note-only mask',
            'quality_pass':False,'motion_pass':False}
    scene[DECLARATION]=json.dumps(record,sort_keys=True)
    return record


def _declaration(scene,frame):
    record=json.loads(scene.get(DECLARATION,'{}'))
    if (frame not in ALPHAS or record.get('schema')!=SCHEMA or record.get('frame_zero_based')!=frame
            or record.get('producer')!=producer_identity() or record.get('alpha_display')!=ALPHAS[frame]
            or record.get('enabled')!=(ALPHAS[frame]>0.) or record.get('white_rgb8')!=list(WHITE_RGB)):
        raise RuntimeError('Missing, stale or unsupported display-white declaration')
    for ob in scene.objects:
        if ob.name.startswith('Money transition white field') and not ob.hide_render:
            raise RuntimeError('Display-white edit would duplicate an existing native white field')
    phone=json.loads(scene.get('photo_phone_refinement_json','{}'))
    if frame==387 and (phone.get('state',{}).get('white_mix')!=0. or phone.get('white_mix_is_opaque_linear_surface_mixture') is not False or phone.get('phone_white_mix_objects')):
        raise RuntimeError('Phone still has a linear white surface mixture')
    return record


def _safe_file(output,relative):
    output=Path(output).resolve();path=(output/relative).resolve()
    if not path.is_relative_to(output/'receipts'/'currency_display_wipe'):
        raise ValueError('White-finish artifact leaves its own evidence directory')
    return path


def read_png(path):
    """Strict CRC-checked RGB/RGBA8 decoder, including all five PNG filters."""
    data=Path(path).read_bytes()
    if data[:8]!=b'\x89PNG\r\n\x1a\n':raise ValueError('Invalid white-finish PNG signature')
    at=8;header=None;blocks=[];ended=False
    while at<len(data):
        if at+12>len(data):raise ValueError('Truncated PNG chunk')
        size=struct.unpack_from('>I',data,at)[0];kind=data[at+4:at+8];end=at+8+size
        if end+4>len(data):raise ValueError('Truncated PNG payload')
        payload=data[at+8:end]
        if zlib.crc32(kind+payload)&0xffffffff!=struct.unpack_from('>I',data,end)[0]:
            raise ValueError('White-finish PNG CRC mismatch')
        if kind==b'IHDR':
            if header is not None:raise ValueError('Duplicate PNG header')
            header=struct.unpack('>IIBBBBB',payload)
        elif kind==b'IDAT':blocks.append(payload)
        elif kind==b'IEND':ended=True;at=end+4;break
        at=end+4
    if not ended or at!=len(data) or header is None:raise ValueError('Incomplete PNG')
    width,height,bits,color,compression,filtering,interlace=header
    if width<=0 or height<=0 or (bits,compression,filtering,interlace)!=(8,0,0,0) or color not in (2,6):
        raise ValueError('White finish requires noninterlaced RGB/RGBA UINT8 PNG')
    channels=3 if color==2 else 4;stride=width*channels
    raw=zlib.decompress(b''.join(blocks))
    if len(raw)!=(stride+1)*height:raise ValueError('PNG pixel payload has wrong length')
    pixels=bytearray(stride*height);previous=bytearray(stride)
    for y in range(height):
        offset=y*(stride+1);f=raw[offset];row=bytearray(raw[offset+1:offset+1+stride])
        if f>4:raise ValueError('Unknown PNG filter')
        if f:
            for x in range(stride):
                a=row[x-channels] if x>=channels else 0;b=previous[x];c=previous[x-channels] if x>=channels else 0
                if f==1:prediction=a
                elif f==2:prediction=b
                elif f==3:prediction=(a+b)//2
                else:
                    p=a+b-c;pa,pb,pc=abs(p-a),abs(p-b),abs(p-c)
                    prediction=a if pa<=pb and pa<=pc else b if pb<=pc else c
                row[x]=(row[x]+prediction)&255
        pixels[y*stride:(y+1)*stride]=row;previous=row
    return width,height,channels,bytes(pixels)


def write_png(path,width,height,channels,pixels):
    if channels not in (3,4) or len(pixels)!=width*height*channels:raise ValueError('Bad PNG pixel shape')
    def chunk(kind,payload):return struct.pack('>I',len(payload))+kind+payload+struct.pack('>I',zlib.crc32(kind+payload)&0xffffffff)
    stride=width*channels
    raw=b''.join(b'\0'+pixels[y*stride:(y+1)*stride]for y in range(height))
    data=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2 if channels==3 else 6,0,0,0))+chunk(b'IDAT',zlib.compress(raw,6))+chunk(b'IEND',b'')
    Path(path).write_bytes(data)


def whiten_rgb(pixels,channels,alpha):
    if channels not in (3,4) or not math.isfinite(alpha) or not 0<=alpha<=1:raise ValueError('Invalid display-white RGB arguments')
    lut=bytes(max(0,min(255,int(math.floor(v*(1-alpha)+255*alpha+.5))))for v in range(256))
    if channels==3:return pixels.translate(lut)
    out=bytearray(pixels)
    for offset in range(0,len(out),4):
        for c in range(3):out[offset+c]=lut[out[offset+c]]
    return bytes(out)


def display_over(base_rgb,fx_rgba):
    if len(base_rgb)//3!=len(fx_rgba)//4:raise ValueError('Display-over image shapes differ')
    result=bytearray(len(base_rgb))
    for i in range(len(fx_rgba)//4):
        f=4*i;b=3*i;a=fx_rgba[f+3]
        for c in range(3):result[b+c]=(fx_rgba[f+c]*a+base_rgb[b+c]*(255-a)+127)//255
    return bytes(result)


def _file_record(path,output):
    w,h,c,p=read_png(path)
    return {'file':str(Path(path).relative_to(output)),'sha256':sha(path),'bytes':Path(path).stat().st_size,
            'width':w,'height':h,'channels':c,'pixels_sha256':hashlib.sha256(p).hexdigest(),
            'alpha_sha256':hashlib.sha256(p[3::4]).hexdigest() if c==4 else None}


def _links(tree):
    return sorted([l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier]for l in tree.links)


def _view(scene):
    import bpy
    # Blender resolves resource subdirectories, not individual file paths.
    directory=bpy.utils.system_resource('DATAFILES',path='colormanagement')
    if not directory:
        raise RuntimeError('Native white edit cannot locate Blender colormanagement directory')
    config=Path(directory)/'config.ocio'
    if not config.is_file() or sha(config)!=PINNED_OCIO_SHA256:
        raise RuntimeError('Native white edit does not use the exact audited Blender OCIO config')
    view={'display_device':scene.display_settings.display_device,'view_transform':scene.view_settings.view_transform,
          'look':scene.view_settings.look,'exposure':float(scene.view_settings.exposure),'gamma':float(scene.view_settings.gamma),
          'ocio_config_sha256':PINNED_OCIO_SHA256}
    if (view['display_device']!='sRGB' or view['view_transform']!='AgX' or view['look']!='AgX - Medium High Contrast'
            or view['exposure']!=0. or view['gamma']!=1.):
        raise RuntimeError('White display edit requires its exact audited AgX view/look/exposure/gamma')
    return view


def _branch_node(tree,kind,suffix):
    name=NODE_PREFIX+suffix
    if len(name.encode())>63 or tree.nodes.get(name):raise RuntimeError('Unsafe or duplicate white branch node')
    node=tree.nodes.new(kind);node.name=name
    if node.name!=name:raise RuntimeError('Blender changed a white branch node identity')
    node.select=False
    return node


def prepare_native_branch(scene,frame,currency_record,output,*,shot,plan_id,git_sha):
    """Add a same-main-render base output after the original FX installation."""
    declaration=_declaration(scene,frame)
    if not currency_record or not currency_record['capture'].get('enabled'):
        raise RuntimeError('White edit needs the matching original active native FX capture')
    capture=currency_record['capture']
    if (capture['frame_zero_based']!=frame or capture['source_plan_id']!=plan_id
            or capture['source_commit']!=git_sha or capture['shot']!=shot):
        raise RuntimeError('White base branch and native currency source differ')
    if scene.get(NATIVE_PROPERTY):raise RuntimeError('Display-white branch already exists')
    setup={'schema':SCHEMA,'frame_zero_based':frame,'enabled':declaration['enabled'],
           'declaration':declaration,'producer':producer_identity(),'shot':shot,
           'source_plan_id':plan_id,'source_commit':git_sha,
           'run_id':os.environ['GITHUB_RUN_ID'],'run_attempt':os.environ['GITHUB_RUN_ATTEMPT'],
           'width':int(scene.render.resolution_x),'height':int(scene.render.resolution_y),
           'samples':int(scene.cycles.samples),'additional_scene_renders':0,
           'view':_view(scene),'FX_RGBA_sha256':capture['RGBA']['sha256'],
           'note_mask_sha256':capture['note_mask']['sha256'],
           'native_composite_sha256':canonical_hash(currency_record['composite'])}
    if not setup['enabled']:
        scene[NATIVE_PROPERTY]=json.dumps(setup,sort_keys=True)
        return setup
    if (scene.frame_current!=frame or scene.render.resolution_percentage!=100
            or scene.render.image_settings.file_format!='PNG'
            or scene.render.image_settings.color_mode!='RGB'
            or scene.render.image_settings.color_depth!='8'
            or scene.render.film_transparent or not scene.render.use_compositing):
        raise RuntimeError('White branch requires the exact opaque RGB8 native main profile')
    scene['native_snapshot_finishing']='Retain native FX proof; use infra/currency_display_wipe.py same-render base and color-managed native FX export for measured display-white, then RGB-whitened title with original note-only mask. All stages require exact SHA receipts.'
    tree=scene.node_tree;fade=tree.nodes.get('Reference fade')
    if fade is None or fade.type!='EXPOSURE' or len(fade.inputs['Image'].links)!=1:
        raise RuntimeError('White branch cannot identify the original Reference fade')
    over=fade.inputs['Image'].links[0].from_node
    if over.name!=fx.NODE_PREFIX+' premultiplied over main Combined' or len(over.inputs[1].links)!=1:
        raise RuntimeError('White branch must start at the reviewed native FX base input')
    source=over.inputs[1].links[0].from_socket
    if source.node.type!='R_LAYERS' or source.name!='Image':raise RuntimeError('White base source is not native Combined')
    if fade.inputs['Exposure'].is_linked or fade.inputs['Exposure'].default_value!=0.:
        raise RuntimeError('White FX display conversion requires the current neutral Reference fade')
    outgoing=[l for l in tree.links if l.from_node==fade and l.from_socket.name=='Image']
    if len(outgoing)!=1 or outgoing[0].to_node.type!='GLARE':raise RuntimeError('White base requires the existing fade/glare chain')
    glare=outgoing[0].to_node
    outlinks=[l for l in tree.links if l.from_node==glare and l.from_socket.name=='Image']
    if len(outlinks)!=1 or outlinks[0].to_node.type!='COMPOSITE':raise RuntimeError('Unexpected original glare output chain')
    original_links=_links(tree);original_active=tree.nodes.active
    original_selection={node.name:bool(node.select)for node in tree.nodes}
    base_fade=_branch_node(tree,'CompositorNodeExposure',' base fade')
    base_fade.inputs['Exposure'].default_value=fade.inputs['Exposure'].default_value;base_fade.mute=fade.mute
    base_glare=_branch_node(tree,'CompositorNodeGlare',' base glare')
    glare_settings={key:getattr(glare,key)for key in ('glare_type','quality','threshold','size','mix','mute','streaks','angle_offset','fade','color_modulation','iterations')if hasattr(glare,key)}
    for key,value in glare_settings.items():setattr(base_glare,key,value)
    sink=_branch_node(tree,'CompositorNodeOutputFile',' base PNG')
    directory=Path(output)/'receipts'/'currency_display_wipe';directory.mkdir(parents=True,exist_ok=True)
    sink.base_path=str(directory);sink.format.file_format='PNG';sink.format.color_mode='RGB';sink.format.color_depth='8'
    sink.format.color_management='FOLLOW_SCENE';sink.save_as_render=True
    slot=sink.file_slots[0];slot.use_node_format=True;slot.save_as_render=True
    slot.path='base_F%06d_%s_'%(frame,shot)
    target=directory/(slot.path+'%04d.png'%frame)
    if target.exists():raise RuntimeError('Refusing an existing white-base artifact')
    tree.links.new(source,base_fade.inputs['Image']);tree.links.new(base_fade.outputs['Image'],base_glare.inputs['Image']);tree.links.new(base_glare.outputs['Image'],sink.inputs[0])
    for name,selected in original_selection.items():tree.nodes[name].select=selected
    tree.nodes.active=original_active
    new_links=[l for l in _links(tree)if l not in original_links]
    if len(new_links)!=3 or any(l not in _links(tree)for l in original_links):
        raise RuntimeError('White side branch changed an original native compositor link')
    setup.update({'base_file':str(target.relative_to(output)),'source_node':source.node.name,'source_socket':source.identifier,
                  'nodes':[base_fade.name,base_glare.name,sink.name],
                  'original_links':original_links,'added_links':new_links,'all_links':_links(tree),
                  'fade_copy':{'Exposure':float(fade.inputs['Exposure'].default_value),'mute':bool(fade.mute)},
                  'glare_copy':glare_settings,'tree_sha256':canonical_hash(fx._tree_state(tree)),
                  'native_composite_preserved':True,'base_same_native_main_render':True})
    scene[NATIVE_PROPERTY]=json.dumps(setup,sort_keys=True)
    return setup


def verify_native_branch(scene,frame,setup):
    """Actual readback after .blend reopen, in addition to the old FX guards."""
    declaration=_declaration(scene,frame)
    if (json.loads(scene.get(NATIVE_PROPERTY,'{}'))!=setup or setup.get('declaration')!=declaration
            or setup.get('producer')!=producer_identity() or setup.get('frame_zero_based')!=frame
            or _view(scene)!=setup.get('view')):
        raise RuntimeError('Native white branch declaration/source/view changed')
    if setup['enabled']:
        tree=scene.node_tree
        if (_links(tree)!=setup['all_links'] or canonical_hash(fx._tree_state(tree))!=setup['tree_sha256']
                or any(l not in setup['all_links']for l in setup['original_links'])):
            raise RuntimeError('Native white output or original compositor changed after installation/reopen')
        sink=tree.nodes.get(setup['nodes'][2])
        if (sink is None or sink.type!='OUTPUT_FILE' or sink.mute
                or sink.format.file_format!='PNG' or sink.format.color_mode!='RGB'
                or sink.format.color_depth!='8' or sink.format.color_management!='FOLLOW_SCENE'
                or not sink.file_slots[0].save_as_render or not sink.file_slots[0].use_node_format):
            raise RuntimeError('Native white base lost its matching display PNG format')
    return {'schema':SCHEMA,'frame_zero_based':frame,'enabled':setup['enabled'],
            'native_branch_verified':True,'setup_sha256':canonical_hash(setup),
            'tree_sha256':setup.get('tree_sha256'),'view':_view(scene),'producer':producer_identity()}


def _export_fx_display(scene,capture,path):
    """Color-manage the same packed EXR with Image.save_render, no render call."""
    import bpy
    image=bpy.data.images.get(capture['RGBA']['name']);identity=capture['RGBA']
    if (image is None or not image.packed_file or hashlib.sha256(image.packed_file.data).hexdigest()!=identity['sha256']
            or image.alpha_mode!='PREMUL' or image.colorspace_settings.name!='Linear Rec.709' or not image.is_float):
        raise RuntimeError('White finish FX export is not its original packed premultiplied EXR')
    before=fx.state_fingerprint(scene);settings=scene.render.image_settings
    saved=fx._image_format_state(settings)
    pixels=array('f',[0.])*len(image.pixels);image.pixels.foreach_get(pixels)
    hash_pixels=array('f',pixels)
    if sys.byteorder!='little':hash_pixels.byteswap()
    if hashlib.sha256(hash_pixels.tobytes()).hexdigest()!=identity['decoded_float32_sha256']:
        raise RuntimeError('Packed FX decoded pixels changed before display export')
    try:
        settings.file_format='PNG';settings.color_mode='RGBA';settings.color_depth='8';settings.color_management='FOLLOW_SCENE'
        image.save_render(filepath=str(path),scene=scene)
    finally:
        for key in ('file_format','color_mode','color_depth','exr_codec','color_management'):setattr(settings,key,saved[key])
        settings.linear_colorspace_settings.name=saved['linear_colorspace']
    after=fx.state_fingerprint(scene)
    after_pixels=array('f',[0.])*len(image.pixels);image.pixels.foreach_get(after_pixels)
    if (before!=after or pixels!=after_pixels or image.alpha_mode!='PREMUL'
            or image.colorspace_settings.name!='Linear Rec.709'
            or hashlib.sha256(image.packed_file.data).hexdigest()!=identity['sha256']):
        raise RuntimeError('FX display export mutated the native scene or packed source')
    w,h,c,raw=read_png(path)
    if (w,h,c)!=(identity['width'],identity['height'],4):raise RuntimeError('FX display PNG lost native RGBA dimensions')
    maximum=0.
    for y in range(h):
        for x in range(w):
            source=pixels[4*((h-1-y)*w+x)+3];encoded=raw[4*(y*w+x)+3]/255.
            maximum=max(maximum,abs(source-encoded))
    if maximum>1/255.+1e-6:raise RuntimeError('Color-managed FX export changed source coverage beyond UINT8 quantization')
    return {'converter':'bpy.types.Image.save_render(scene=original_native_scene)','additional_scene_renders':0,
            'input_EXR_sha256':identity['sha256'],'input_alpha_mode':'PREMUL',
            'output_alpha_mode':'STRAIGHT_PNG','view':_view(scene),
            'alpha_max_error_after_quantization':maximum,'native_scene_restored_exact':True,
            'source_packed_bytes_unchanged':True,'source_decoded_pixels_unchanged':True,
            'source_decoded_float32_sha256':identity['decoded_float32_sha256']}


def finish_native_sources(scene,frame,setup,binding,currency_record,png,output):
    verify_native_branch(scene,frame,setup)
    record={'schema':SCHEMA,'frame_zero_based':frame,'enabled':setup['enabled'],
            'setup':setup,'native_binding':binding,'producer':producer_identity(),
            'additional_scene_renders':0,'native_main_sha256':sha(png)}
    if not setup['enabled']:return record
    output=Path(output);directory=output/'receipts'/'currency_display_wipe'
    base=_safe_file(output,setup['base_file']);native=directory/('native_main_F%06d.png'%frame)
    display_fx=directory/('display_fx_F%06d.png'%frame)
    if native.exists() or display_fx.exists():raise RuntimeError('White finishing source artifact already exists')
    shutil.copyfile(png,native)
    conversion=_export_fx_display(scene,currency_record['capture'],display_fx)
    record.update({'base_png':_file_record(base,output),'native_main_png':_file_record(native,output),
                   'display_fx_png':_file_record(display_fx,output),'FX_display_conversion':conversion,
                   'FX_RGBA':currency_record['capture']['RGBA'],'note_mask':currency_record['capture']['note_mask']})
    for key in ('base_png','native_main_png','display_fx_png'):
        if (record[key]['width'],record[key]['height'])!=(setup['width'],setup['height']):raise RuntimeError('White finish source image dimensions differ')
    if record['base_png']['channels']!=3 or record['native_main_png']['channels']!=3:raise RuntimeError('White finish requires opaque native bases')
    if record['native_main_png']['sha256']!=record['native_main_sha256']:raise RuntimeError('Preserved native main PNG differs')
    return record


def finish_display(png,frame,native_sources,output):
    if (native_sources.get('schema')!=SCHEMA or native_sources.get('frame_zero_based')!=frame
            or native_sources.get('producer')!=producer_identity() or frame not in ALPHAS
            or native_sources.get('enabled')!=(ALPHAS[frame]>0.)
            or native_sources['native_main_sha256']!=sha(png)):
        raise RuntimeError('White finish requires its fresh matching native beauty')
    proof={'schema':SCHEMA,'frame_zero_based':frame,'applied':native_sources['enabled'],
           'producer':producer_identity(),'alpha_display':ALPHAS[frame],'additional_scene_renders':0,
           'native_sources_sha256':canonical_hash(native_sources),'input_sha256':sha(png),
           'output_sha256':sha(png),'reference_pixels_used':False,'quality_pass':False,'motion_pass':False}
    if not proof['applied']:return proof
    output=Path(output)
    base_path=_safe_file(output,native_sources['base_png']['file']);fx_path=_safe_file(output,native_sources['display_fx_png']['file'])
    for name,path in (('base_png',base_path),('display_fx_png',fx_path)):
        if sha(path)!=native_sources[name]['sha256']:raise RuntimeError('White finish input bytes changed: '+name)
    w,h,c,base=read_png(base_path);fw,fh,fc,fx_pixels=read_png(fx_path)
    if (fw,fh,fc)!=(w,h,4) or c!=3:raise RuntimeError('White finish input shapes differ')
    result=display_over(whiten_rgb(base,3,ALPHAS[frame]),fx_pixels)
    finished=output/'receipts'/'currency_display_wipe'/('finished_before_title_F%06d.png'%frame)
    if finished.exists():raise RuntimeError('White display result already exists')
    write_png(finished,w,h,3,result);shutil.copyfile(finished,png)
    proof.update({'finished_png':_file_record(finished,output),'output_sha256':sha(png),
                  'native_main_sha256':native_sources['native_main_sha256'],
                  'base_png_sha256':native_sources['base_png']['sha256'],
                  'native_FX_EXR_sha256':native_sources['FX_RGBA']['sha256'],
                  'display_FX_png_sha256':native_sources['display_fx_png']['sha256'],
                  'note_mask_sha256':native_sources['note_mask']['sha256'],
                  'operation':'round(A_FX*FX_display_RGB + (1-A_FX)*round((1-white_alpha)*base_display_RGB + 255*white_alpha))',
                  'FX_alpha':'UINT8 native coverage, straight PNG exported from exact packed premultiplied linear FX',
                  'native_FX_AlphaOver_receipt_unchanged':True,
                  'status':'EXPLICIT_DISPLAY_WHITE_CHAIN_PENDING_NATIVE_VISUAL_QA'})
    return proof


def validate_mask_chain(finish,native_sources,occlusion,raw_hash):
    """Narrow approved extension; never re-label the old native mask proof."""
    if (not finish or finish.get('frame_zero_based') not in ALPHAS or ALPHAS[finish.get('frame_zero_based')]<=0.
            or finish.get('alpha_display')!=ALPHAS[finish.get('frame_zero_based')]
            or finish.get('schema')!=SCHEMA or finish.get('applied') is not True
            or finish.get('producer')!=producer_identity() or native_sources.get('producer')!=producer_identity()
            or finish.get('native_sources_sha256')!=canonical_hash(native_sources)
            or finish.get('frame_zero_based')!=occlusion.get('frame_zero_based')
            or native_sources.get('frame_zero_based')!=occlusion.get('frame_zero_based')
            or finish.get('output_sha256')!=raw_hash
            or finish.get('input_sha256')!=occlusion.get('native_beauty_sha256')
            or native_sources.get('native_main_sha256')!=occlusion.get('native_beauty_sha256')
            or finish.get('note_mask_sha256')!=occlusion.get('sha256')
            or native_sources.get('note_mask',{}).get('sha256')!=occlusion.get('sha256')
            or finish.get('native_FX_EXR_sha256')!=occlusion.get('FX_RGBA_sha256')
            or occlusion.get('provenance')!=fx.MASK_PROVENANCE
            or occlusion.get('producer')!=fx.producer_identity()
            or finish.get('additional_scene_renders')!=0):
        raise ValueError('Title mask is not linked through the exact approved display-white SHA chain')
    return {'schema':SCHEMA,'native_beauty_sha256':occlusion['native_beauty_sha256'],
            'display_finished_beauty_sha256':raw_hash,'finish_sha256':canonical_hash(finish),
            'native_sources_sha256':canonical_hash(native_sources),
            'native_mask_sha256':occlusion['sha256'],'native_mask_record_unchanged':True}


def whiten_title(title_path,frame,finish,output):
    if finish.get('frame_zero_based')!=frame or finish.get('producer')!=producer_identity():
        raise ValueError('Title white edit lacks the matching approved finish')
    if not finish.get('applied'):return None
    w,h,c,pixels=read_png(title_path)
    if c!=4:raise ValueError('Whitened title must retain its native RGBA alpha')
    changed=whiten_rgb(pixels,4,ALPHAS[frame])
    if pixels[3::4]!=changed[3::4]:raise RuntimeError('Title white edit changed native alpha')
    path=Path(output)/'receipts'/'currency_display_wipe'/('white_title_F%06d.png'%frame)
    if path.exists():raise RuntimeError('White title artifact already exists')
    write_png(path,w,h,4,changed)
    return {'schema':SCHEMA,'frame_zero_based':frame,'producer':producer_identity(),
            'alpha_display':ALPHAS[frame],'source_title_sha256':sha(title_path),
            'source_alpha_sha256':hashlib.sha256(pixels[3::4]).hexdigest(),
            'output_alpha_sha256':hashlib.sha256(changed[3::4]).hexdigest(),
            'image':_file_record(path,Path(output)),'finish_sha256':canonical_hash(finish),
            'rule':'whiten RGB only; then original alpha times one minus original native note mask',
            'additional_scene_renders':0}


def verify_artifacts(record,output,*,frame,shot,plan_id,git_sha,run_id,run_attempt,width,height,samples):
    """Verify exact retained native inputs, pixel equations and title extension."""
    native=record.get('currency_display_wipe_native');finish=record.get('currency_display_wipe_finishing')
    if frame not in ALPHAS:
        if native or finish:raise ValueError('Display-white edit escaped its approved frame set')
        return None
    if not native or not finish:raise ValueError('White edit frame lacks its explicit native/finishing chain')
    setup=native.get('setup',{});binding=native.get('native_binding',{});declaration=setup.get('declaration',{})
    source={'frame_zero_based':frame,'shot':shot,'source_plan_id':plan_id,'source_commit':git_sha,
            'run_id':str(run_id),'run_attempt':str(run_attempt),'width':width,'height':height,'samples':samples}
    if any(setup.get(k)!=v for k,v in source.items()):raise ValueError('White finish native source/quality differs')
    if (record.get('builder_metadata',{}).get('currency_display_wipe')!=declaration
            or declaration.get('view')!=setup.get('view')
            or setup.get('view',{}).get('ocio_config_sha256')!=PINNED_OCIO_SHA256):
        raise ValueError('White finish builder declaration or pinned display config changed')
    enabled=ALPHAS[frame]>0.
    if (any(item.get('schema')!=SCHEMA or item.get('producer')!=producer_identity()for item in (native,setup,binding,declaration,finish))
            or any(item.get('frame_zero_based')!=frame for item in (native,setup,binding,declaration,finish))
            or native.get('enabled')!=enabled or setup.get('enabled')!=enabled or finish.get('applied')!=enabled
            or declaration.get('alpha_display')!=ALPHAS[frame] or finish.get('alpha_display')!=ALPHAS[frame]
            or binding.get('native_branch_verified') is not True or binding.get('setup_sha256')!=canonical_hash(setup)
            or binding.get('view')!=setup.get('view') or binding.get('tree_sha256')!=setup.get('tree_sha256')
            or finish.get('native_sources_sha256')!=canonical_hash(native)
            or finish.get('input_sha256')!=native.get('native_main_sha256')
            or native.get('native_main_sha256')!=record.get('native_main_beauty_sha256')
            or any(item.get('additional_scene_renders')!=0 for item in (native,setup,declaration,finish))):
        raise ValueError('White finish declaration, native readback or SHA chain changed')
    title=record.get('title_overlay') or {};fade=record.get('display_fade_finishing') or {}
    if (fade.get('alpha')!=1. or fade.get('input_sha256')!=finish.get('output_sha256')
            or fade.get('output_sha256')!=title.get('raw_beauty_sha256')):
        raise ValueError('White finish/fade/title chain changed or includes an undeclared extra fade')
    if not enabled:
        if finish['input_sha256']!=finish['output_sha256'] or title.get('display_white_overlay'):
            raise ValueError('Measured clear frame was modified by white finishing')
        return {'frame_zero_based':frame,'enabled':False,'additional_scene_renders':0}
    capture=(record.get('currency_fx') or {}).get('capture',{})
    if (native.get('FX_RGBA')!=capture.get('RGBA') or native.get('note_mask')!=capture.get('note_mask')
            or setup.get('FX_RGBA_sha256')!=capture.get('RGBA',{}).get('sha256')
            or setup.get('note_mask_sha256')!=capture.get('note_mask',{}).get('sha256')
            or setup.get('native_composite_sha256')!=canonical_hash(record['currency_fx']['composite'])):
        raise ValueError('White finish source differs from the unchanged native FX proof')
    conversion=native.get('FX_display_conversion',{})
    if (conversion.get('input_EXR_sha256')!=capture['RGBA']['sha256'] or conversion.get('view')!=setup['view']
            or conversion.get('source_decoded_float32_sha256')!=capture['RGBA']['decoded_float32_sha256']
            or conversion.get('input_alpha_mode')!='PREMUL' or conversion.get('output_alpha_mode')!='STRAIGHT_PNG'
            or conversion.get('native_scene_restored_exact') is not True or conversion.get('source_packed_bytes_unchanged') is not True
            or conversion.get('source_decoded_pixels_unchanged') is not True
            or conversion.get('additional_scene_renders')!=0
            or not 0<=conversion.get('alpha_max_error_after_quantization',2)<=1/255.+1e-6):
        raise ValueError('White FX display conversion lost exact source/view/alpha restoration')
    pixels={};files=[]
    for role,identity in [('base_png',native['base_png']),('native_main_png',native['native_main_png']),
                          ('display_fx_png',native['display_fx_png']),('finished_png',finish['finished_png'])]:
        path=_safe_file(output,identity['file']);actual=_file_record(path,Path(output))
        if actual!=identity or (actual['width'],actual['height'])!=(width,height):raise ValueError('White artifact bytes/dimensions changed: '+role)
        pixels[role]=read_png(path);files.append({'role':role,**actual})
    if (native['native_main_png']['sha256']!=native['native_main_sha256']
            or finish['finished_png']['sha256']!=finish['output_sha256']
            or native['base_png']['file']!=setup['base_file']
            or finish['base_png_sha256']!=native['base_png']['sha256']
            or finish['display_FX_png_sha256']!=native['display_fx_png']['sha256']):raise ValueError('White finish retained-image hash chain changed')
    expected=display_over(whiten_rgb(pixels['base_png'][3],3,ALPHAS[frame]),pixels['display_fx_png'][3])
    if expected!=pixels['finished_png'][3]:raise ValueError('Finished white image violates the exact display blend/FX-over equation')
    if title.get('visible'):
        occlusion=record.get('title_occlusion') or {}
        expected_binding=validate_mask_chain(finish,native,occlusion,title['raw_beauty_sha256'])
        if title.get('approved_currency_finish_chain')!=expected_binding:raise ValueError('Title lacks approved white/mask-chain binding')
        changed=title.get('display_white_overlay') or {};identity=changed.get('image',{})
        native_title_path=(Path(output)/title['file']).resolve()
        if not native_title_path.is_relative_to(Path(output).resolve()):raise ValueError('Native title leaves this output')
        tw,th,tc,tp=read_png(native_title_path);newpath=_safe_file(output,identity['file']);actual=_file_record(newpath,Path(output))
        nw,nh,nc,np=read_png(newpath)
        if (actual!=identity or changed.get('producer')!=producer_identity() or changed.get('schema')!=SCHEMA
                or changed.get('frame_zero_based')!=frame or changed.get('alpha_display')!=ALPHAS[frame]
                or changed.get('source_title_sha256')!=sha(native_title_path)
                or changed.get('source_title_sha256')!=title.get('sha256')
                or changed.get('finish_sha256')!=canonical_hash(finish)
                or (tw,th,tc)!=(width,height,4) or (nw,nh,nc)!=(tw,th,tc)
                or np!=whiten_rgb(tp,4,ALPHAS[frame]) or tp[3::4]!=np[3::4]
                or changed.get('source_alpha_sha256')!=hashlib.sha256(tp[3::4]).hexdigest()
                or changed.get('output_alpha_sha256')!=changed.get('source_alpha_sha256')):
            raise ValueError('Title white RGB/unchanged-alpha proof changed')
        files.append({'role':'display_white_title',**actual})
    return {'frame_zero_based':frame,'enabled':True,'additional_scene_renders':0,'files':files,
            'native_main_sha256':native['native_main_sha256'],'finished_before_title_sha256':finish['output_sha256'],
            'exact_display_pixel_equation_verified':True,'native_FX_and_note_mask_records_unchanged':True,
            'quality_pass':False,'motion_pass':False}
