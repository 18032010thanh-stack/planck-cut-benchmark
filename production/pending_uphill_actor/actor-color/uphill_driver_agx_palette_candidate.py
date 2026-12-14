"""One explicit driver/U02 palette correction under the frozen AgX look.

Candidate only. No color processor/runtime dependency or shared material edit.
Five skin fills recover authored display RGB numerically. Three red fills are
nonnegative approximations; AgX cannot reproduce their saturated target exactly.
Call only on the explicitly tagged standalone driver/hand cels after drawing.
"""
LINEAR = {'dca286': (1.828663998, 0.47876392, 0.154716233), 'dfb19a': (2.274366538, 0.718251562, 0.269055887), 'c78e77': (0.97893613, 0.298723164, 0.15179088), 'd10000': (0.61311164, 1e-08, 1e-08), 'dd2b12': (0.788762228, 1e-08, 1e-08), 'a90000': (0.375714505, 1e-08, 0.005719258), 'e8b1a2': (3.019294884, 0.633218099, 0.327053624), 'd9998b': (1.630164127, 0.339870707, 0.218326622)}
FUNCTIONS = frozenset(('driver_head','driver_outfit','open_27','spread_35',
                       'fork_43','curl_51','open_56'))
PREFIX = 'Uphill.DriverAgX.v01.'


def apply(obj, scene):
    """Replace eight known fill slots on one named candidate; preserve originals."""
    import bpy
    if (scene.display_settings.display_device != 'sRGB'
            or scene.view_settings.view_transform != 'AgX'
            or scene.view_settings.look != 'AgX - Medium Low Contrast'
            or abs(scene.view_settings.exposure) > 1e-8
            or abs(scene.view_settings.gamma-1.) > 1e-8
            or scene.view_settings.use_curve_mapping):
        raise ValueError('Palette constants require the bound Uphill AgX display settings')
    if obj.type != 'MESH' or obj.get('drawing_function') not in FUNCTIONS:
        raise ValueError('Only explicitly tagged driver/U02 native drawing objects')
    if obj.data.users != 1:
        raise ValueError('A separate editable Cel mesh is required')
    replaced=[]
    for index, source in enumerate(obj.data.materials):
        if source is None or not source.name.startswith('Astra.Carbon.'):
            continue
        token=source.name.removeprefix('Astra.Carbon.')
        if token not in LINEAR:
            continue
        name=PREFIX+token
        mat=bpy.data.materials.get(name)
        if mat is None:
            emission=[node for node in source.node_tree.nodes if node.type=='EMISSION']
            if len(emission)!=1 or len(source.node_tree.nodes)!=2:
                raise ValueError('Expected the existing simple emission material')
            mat=source.copy();mat.name=name
            node=next(node for node in mat.node_tree.nodes if node.type=='EMISSION')
            node.inputs['Color'].default_value=(*LINEAR[token],1.)
            node.inputs['Strength'].default_value=1.
            mat['candidate_color_correction']='driver-u02-agx-v01'
            mat['original_palette_token']=token
            mat['red_target_is_approximate']=token in ('d10000','dd2b12','a90000')
        obj.data.materials[index]=mat
        replaced.append(token)
    if replaced:
        obj['candidate_color_correction']='driver-u02-agx-v01'
    return replaced
