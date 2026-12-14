"""Native shading for the foreground paper transition, scoped to its material.

The reference is an overlaid burst with a stable light response across the
white-flash and car-interior cut. Scene daylight made R07 all pale/warm and
changed its tone at the cut. This is an authored normal-based matte studio
response, not a recovered light rig, a reference texture, or a post-painted
per-note brightness. Actual paper geometry, two-sided scans, UV, ID/depth and
the same-beauty Cryptomatte path remain authoritative.
"""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path

VERSION='V01_CURRENCY_NATIVE_STUDIO_RESPONSE_R03_DIFFUSE_FILL'
KEY_RAW=(-.25,.85,.45)
KEY=tuple(x/math.sqrt(sum(v*v for v in KEY_RAW)) for x in KEY_RAW)
# R13 actual opaque EXR samples confirm that the .018 fill, rather than alpha
# or the already corrected camera axes, crushes unlit paper to RGB 1--15/255
# under the existing AgX look. Source F393's dark paper border is about47/255
# and its engraving about37/255. A uniform diffuse fill preserves directional
# folds while keeping those surfaces readable; it is shared by every note.
# This is a radiometric candidate, not a measured reference lighting rig.
AMBIENT=.065
KEY_GAIN=1.8
DESATURATION=.25


def studio_response(normal, incoming=(0.,0.,1.)):
    """Matte equation in Blender camera-local axes: visible forward is -Z.

    Cycles shader camera coordinates reverse Z relative to the Blender camera
    object. The native graph explicitly restores that object-local convention
    before evaluating this equation. The R01 graph omitted that conversion.
    """
    length=math.sqrt(sum(v*v for v in normal))
    n=tuple(v/length for v in normal)
    sign=1. if sum(a*b for a,b in zip(n,incoming))>=0 else -1.
    return AMBIENT+KEY_GAIN*max(0.,sum(sign*a*b for a,b in zip(n,KEY)))


def apply_currency_studio(material):
    import bpy
    nodes,links=material.node_tree.nodes,material.node_tree.links
    if nodes.get('Currency studio native matte emission'):
        raise RuntimeError('Currency studio response must be applied once before opacity wrapping')
    sides=nodes.get('Actual front and back engraving')
    mono=nodes.get('Reference monochrome currency treatment')
    geom=next((n for n in nodes if n.type=='NEW_GEOMETRY'),None)
    output=next((n for n in nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None)
    if not all((sides,mono,geom,output)) or material.get('front_face_image')!='reverse':
        raise RuntimeError('Expected the reviewed two-sided verified USD1 material')
    sources={n.image.name:n.image.get('source_sha256') for n in nodes if n.type=='TEX_IMAGE' and n.image}
    if len(sources)!=2 or not all(sources.values()):
        raise RuntimeError('Missing original currency scan provenance')
    def math_node(name,operation,a,b=None):
        n=nodes.new('ShaderNodeMath');n.name=name;n.operation=operation
        if hasattr(a,'node'):links.new(a,n.inputs[0])
        else:n.inputs[0].default_value=a
        if b is not None:
            if hasattr(b,'node'):links.new(b,n.inputs[1])
            else:n.inputs[1].default_value=b
        return n.outputs[0]
    # Face-forward by the actual incoming ray, avoiding an assumption about
    # whether a renderer has already flipped its shading normal on the back.
    dot=nodes.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT'
    dot.name='Currency visible side from real incoming ray'
    links.new(geom.outputs['Normal'],dot.inputs[0]);links.new(geom.outputs['Incoming'],dot.inputs[1])
    positive=math_node('Currency visible-side sign test','GREATER_THAN',dot.outputs['Value'],0.)
    sign=math_node('Currency visible-side sign','SUBTRACT',math_node('Currency sign twice','MULTIPLY',positive,2.),1.)
    face=nodes.new('ShaderNodeVectorMath');face.operation='SCALE';face.name='Currency face-forward normal'
    links.new(geom.outputs['Normal'],face.inputs[0]);links.new(sign,face.inputs['Scale'])
    space=nodes.new('ShaderNodeVectorTransform');space.name='Currency normal in transition-camera space'
    space.vector_type='NORMAL';space.convert_from='WORLD';space.convert_to='CAMERA'
    links.new(face.outputs['Vector'],space.inputs['Vector'])
    # Blender4.3.2 intern/cycles/blender/camera.cpp blender_camera_matrix()
    # applies tfm * scale(1,1,-1). The vector-transform SVM node uses that
    # Cycles camera matrix, whereas the authored notes and KEY use the native
    # Blender camera object frame. Restore its Z once, for every note alike.
    axes=nodes.new('ShaderNodeVectorMath');axes.operation='MULTIPLY'
    axes.name='Currency Cycles camera to Blender camera-local axes'
    axes.inputs[1].default_value=(1.,1.,-1.)
    links.new(space.outputs['Vector'],axes.inputs[0])
    unit=nodes.new('ShaderNodeVectorMath');unit.operation='NORMALIZE'
    links.new(axes.outputs['Vector'],unit.inputs[0])
    key=nodes.new('ShaderNodeVectorMath');key.operation='DOT_PRODUCT';key.name='Currency single fixed studio key'
    key.inputs[1].default_value=KEY;links.new(unit.outputs['Vector'],key.inputs[0])
    cosine=math_node('Currency clamped Lambert response','MAXIMUM',key.outputs['Value'],0.)
    illumination=math_node('Currency key plus restrained fill','ADD',math_node('Currency key intensity','MULTIPLY',cosine,KEY_GAIN),AMBIENT)
    color=nodes.new('ShaderNodeMixRGB');color.name='Currency retain verified muted green engraving'
    color.blend_type='MIX';color.inputs[0].default_value=DESATURATION
    links.new(sides.outputs['Color'],color.inputs[1]);links.new(mono.outputs['Val'],color.inputs[2])
    reflectance=nodes.new('ShaderNodeVectorMath');reflectance.operation='SCALE';reflectance.name='Currency studio paper reflectance'
    reflectance.inputs['Scale'].default_value=.86;links.new(color.outputs['Color'],reflectance.inputs[0])
    ink=nodes.new('ShaderNodeVectorMath');ink.operation='ADD';ink.inputs[1].default_value=(.012,)*3
    links.new(reflectance.outputs['Vector'],ink.inputs[0])
    shade=nodes.new('ShaderNodeVectorMath');shade.operation='SCALE';shade.name='Currency native geometry shading'
    links.new(ink.outputs['Vector'],shade.inputs[0]);links.new(illumination,shade.inputs['Scale'])
    shader=nodes.new('ShaderNodeEmission');shader.name='Currency studio native matte emission'
    shader.inputs['Strength'].default_value=1.;links.new(shade.outputs['Vector'],shader.inputs['Color'])
    for link in list(output.inputs['Surface'].links):links.remove(link)
    links.new(shader.outputs[0],output.inputs['Surface'])
    receipt={'schema':VERSION,'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'key_camera_space':KEY,'key_gain':KEY_GAIN,'ambient':AMBIENT,'desaturation':DESATURATION,
        'diffuse_fill_refinement':{
            'previous_ambient':.018,'candidate_ambient':AMBIENT,
            'evidence_run_id':49221066081,'evidence_frames':[387,393],
            'diagnosis':'Opaque alpha1 native EXR surfaces already have the low radiance; not an AlphaOver edge or missing camera-axis conversion.',
            'source_F393_dark_border_RGB_luma_median':46.702,
            'source_F393_dark_engraving_RGB_luma_median':36.8464,
            'response':'Uniform diffuse ambient irradiance plus unchanged clamped directional key; no per-note colour or opacity edit.',
            'native_visual_pass':False,'native_motion_pass':False},
        'native_normal_and_incoming_ray':True,'source_scan_hashes':sources,
        'cycles_camera_to_blender_camera_normal_scale':[1.,1.,-1.],
        'camera_axis_correction_basis':'Blender4.3.2 Cycles blender_camera_matrix() flips camera Z; svm vector_transform uses that matrix. R09 native390 exposed the missing conversion.',
        'camera_axis_primary_sources':[
            'https://github.com/blender/blender/blob/v4.3.2/intern/cycles/blender/camera.cpp',
            'https://github.com/blender/blender/blob/v4.3.2/intern/cycles/kernel/svm/vector_transform.h'],
        'two_sides_and_uv_unchanged':True,'per_note_darkening':False,
        'scene_lights_world_and_exposure_changed':False,
        'scope':'Only native currency foreground material before the existing opacity wrapper',
        'status':'AUTHORED_STUDIO_LIGHT_RESPONSE_PENDING_NATIVE_IMAGE_AND_MOTION_QA',
        'limits':['An inferred graphic-transition light response, not measured physical reference lighting.',
                  'Does not add inter-paper cast shadows; crease geometry and real depth remain native.',
                  'Actual same-frame folds, colour, dark/bright balance and cut continuity must be reviewed.']}
    material['currency_studio_json']=json.dumps(receipt,sort_keys=True)
    material['quality_status']=receipt['status']
    return receipt
