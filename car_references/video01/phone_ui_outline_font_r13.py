"""Keep the existing UI typeface/spacing, but remove overlapping outlines.

The licensed derivative has the original glyph advances, cmap and kerning.
This changes native font data only; it does not move UI layers or replace
text with an image. Blender 4.3.2 remains the pinned renderer.
"""
from pathlib import Path
import hashlib

VERSION='CAR_R13_UI_OVERLAP_FREE_FONT_CANDIDATE'
FONT_SHA256='143385ffb6b84e09b39bc0c20ea9232d9ce10b105c8b802e0f30f4fb11e18747'


def apply_phone_ui_outline_font(phone,frame):
    import bpy
    from .physical_phone import _store
    root=phone['root']
    if root.get('ui_outline_font_r13'):
        raise RuntimeError('Apply the native UI outline correction exactly once')
    if not (125<=frame<=151 or 354<=frame<=387):
        raise ValueError('UI outline candidate only owns the retained visible listing/photo phone')
    objects=[ob for ob in phone['objects'] if ob.type=='FONT']
    labels={'6:39','47','A','SellRaze','Capture item','UPLOAD','ROTATE','Photo','Video'}
    if len(objects)!=len(labels) or {ob.data.body for ob in objects}!=labels:
        raise RuntimeError('Unexpected native phone text object ownership')
    path=Path(__file__).resolve().parents[1]/'assets/derived_ui/CarReferenceUI-Bold.ttf'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=FONT_SHA256:
        raise RuntimeError('Derived native UI font bytes changed')
    fonts={ob.data.font for ob in objects}
    if len(fonts)!=1 or Path(next(iter(fonts)).filepath).name!='Montserrat_700Bold.ttf':
        raise RuntimeError('Only the retained Montserrat phone font can be replaced')
    for ob in objects:
        if ob.parent!=root or abs(ob.data.extrude)>1e-12 or abs(ob.data.bevel_depth)>1e-12:
            raise RuntimeError('Phone text is not the fixed, flat native UI')
    before={ob.name:{'matrix':tuple(v for row in ob.matrix_basis for v in row),
                    'body':ob.data.body,'size':ob.data.size,'align':(ob.data.align_x,ob.data.align_y),
                    'spacing':(ob.data.space_character,ob.data.space_word,ob.data.space_line)} for ob in objects}
    font=bpy.data.fonts.load(str(path),check_existing=True)
    for ob in objects:ob.data.font=font
    for ob in objects:
        state={'matrix':tuple(v for row in ob.matrix_basis for v in row),
               'body':ob.data.body,'size':ob.data.size,'align':(ob.data.align_x,ob.data.align_y),
               'spacing':(ob.data.space_character,ob.data.space_word,ob.data.space_line)}
        if state!=before[ob.name]:raise RuntimeError('Font outline repair changed UI layout')
    result={'schema':VERSION,'frame':int(frame),'font_sha256':FONT_SHA256,
            'font_path':'car_references/assets/derived_ui/CarReferenceUI-Bold.ttf',
            'source_family':'Montserrat Bold','modified_family':'Car Reference UI Bold',
            'license':'SIL Open Font License 1.1','font_operations':'Nonzero contour union; consistent hint removal; family renamed.',
            'font_advance_cmap_GPOS_GSUB_preserved':True,'objects':sorted(ob.name for ob in objects),
            'layout_transform_shape_size_spacing_layer_depth_preserved':True,
            'raster_or_AI_used':False,'Blender_version_changed':False,
            'status':'CANDIDATE_NATIVE_GLYPH_FILL_REQUIRED','visual_pass':False}
    root['ui_outline_font_r13']=VERSION
    phone['diagnostics']['ui_outline_font_r13']=result
    _store(phone)
    return result
