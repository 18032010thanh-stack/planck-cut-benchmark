"""Native emission colour gradients for the explicit S05 R02 source-held driver.

Only material nodes/slots of matching authored hair fills are changed. Nodes
use the drawing's existing head control as their coordinate object. There are
no texture images, source masks, new planes, camera or environment changes.
The actual native render still requires visual acceptance.
"""
from __future__ import annotations
import hashlib
import json
import math


def _linear(hex_colour):
    values=[int(hex_colour[i:i+2],16)/255. for i in (0,2,4)]
    return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in values)


def apply(scene,drawing,spec):
    import bpy
    if (spec.get('role')!='driver_anime' or spec.get('reference_frame') not in (102,126)
            or type(spec.get('source_frame')) is not int or not 102 <= spec['source_frame'] <= 125
            or not str(spec.get('drawing_id','')).startswith('v02_driver_s05_r02_')
            or spec.get('source_sha256')!='e2dae0b453dad537dc5bcff0ef87b1f383dec882cb08cb80776433eaa86528f6'):
        raise ValueError('R02 gradients require the explicitly scoped independent S05 drawing')
    similarity=spec['native_gradient_canvas_similarity']
    scale=float(similarity['scale']);angle=math.radians(float(similarity['rotation_degrees']))
    px,py=map(float,similarity['pivot_canvas']);tx,ty=map(float,similarity['translation_canvas'])
    if not all(math.isfinite(x) for x in (scale,angle,px,py,tx,ty)) or scale<=0:
        raise ValueError('Native source-held gradient similarity must be finite and positive')
    # Invert only the declared source-head similarity. Source canvas gradients
    # follow the authored head rotation; no image coordinate or texture is used.
    alpha=-math.sin(angle)/scale;beta=math.cos(angle)/scale
    offset=py-alpha*(px+tx)-beta*(py+ty)
    if (scene.view_settings.view_transform,scene.view_settings.look,
            float(scene.view_settings.exposure),float(scene.view_settings.gamma),
            bool(scene.view_settings.use_curve_mapping),scene.display_settings.display_device
            )!=('Standard','None',0.,1.,False,'sRGB'):
        raise ValueError('Driver authored display gradients require their explicit Standard native view')
    unit=float(drawing.unit)
    if not math.isfinite(unit) or unit<=0:
        raise ValueError('Driver gradient needs actual native canvas units')
    rows={row['name']:row for row in spec['factory']()}
    gradient=spec['native_display_gradients'];materials={};receipts=[]
    fills=[obj for obj in drawing.layers if obj.get('shape_role')=='flat authored fill'
           and rows.get(obj.get('shape_label'),{}).get('color') in gradient]
    if not fills:
        raise ValueError('No native driver hair fills match the declared gradients')
    for obj in fills:
        row=rows[obj['shape_label']];role=row['color'];definition=gradient[role]
        if obj.get('source_path')!=row['path'] or definition['source_canvas_axis']!='y':
            raise ValueError('Native driver gradient fill does not match its authored path')
        group=drawing.groups[definition['coordinate_group']]
        if obj.parent!=group:
            raise ValueError('Driver gradient must use its actual head control')
        stops=definition['stops'];positions=[float(value[0]) for value in stops]
        if len(stops)<2 or positions!=sorted(set(positions)):
            raise ValueError('Native gradient stops must increase in source canvas Y')
        if role not in materials:
            material=bpy.data.materials.new(drawing.name+' native display gradient '+role)
            material.use_nodes=True;nodes=material.node_tree.nodes;nodes.clear();links=material.node_tree.links
            coordinates=nodes.new('ShaderNodeTexCoord');coordinates.object=group
            coordinates.label='Existing editable head control; no image coordinates'
            separate=nodes.new('ShaderNodeSeparateXYZ');links.new(coordinates.outputs['Object'],separate.inputs[0])
            multiply_x=nodes.new('ShaderNodeMath');multiply_x.operation='MULTIPLY';multiply_x.inputs[1].default_value=alpha/unit
            links.new(separate.outputs['X'],multiply_x.inputs[0])
            multiply_y=nodes.new('ShaderNodeMath');multiply_y.operation='MULTIPLY';multiply_y.inputs[1].default_value=-beta/unit
            links.new(separate.outputs['Y'],multiply_y.inputs[0])
            combine=nodes.new('ShaderNodeMath');combine.operation='ADD'
            links.new(multiply_x.outputs[0],combine.inputs[0]);links.new(multiply_y.outputs[0],combine.inputs[1])
            add=nodes.new('ShaderNodeMath');add.operation='ADD'
            add.inputs[1].default_value=alpha*float(group['drawing_pivot'][0])+beta*float(group['drawing_pivot'][1])+offset
            links.new(combine.outputs[0],add.inputs[0])
            subtract=nodes.new('ShaderNodeMath');subtract.operation='SUBTRACT';subtract.inputs[1].default_value=positions[0]
            links.new(add.outputs[0],subtract.inputs[0])
            divide=nodes.new('ShaderNodeMath');divide.operation='DIVIDE';divide.inputs[1].default_value=positions[-1]-positions[0]
            links.new(subtract.outputs[0],divide.inputs[0])
            ramp=nodes.new('ShaderNodeValToRGB');ramp.color_ramp.interpolation='LINEAR'
            ramp.label='Authored display targets decoded to native linear emission'
            elements=ramp.color_ramp.elements
            for index,(position,colour) in enumerate(stops):
                t=(float(position)-positions[0])/(positions[-1]-positions[0])
                element=elements[0] if index==0 else elements[-1] if index==len(stops)-1 else elements.new(t)
                element.position=t;element.color=(*_linear(colour),1.)
            links.new(divide.outputs[0],ramp.inputs['Fac'])
            emission=nodes.new('ShaderNodeEmission');emission.inputs['Strength'].default_value=1.
            links.new(ramp.outputs['Color'],emission.inputs['Color'])
            output=nodes.new('ShaderNodeOutputMaterial');links.new(emission.outputs[0],output.inputs['Surface'])
            material['palette_role']=role;material['source_frame']=spec['reference_frame']
            material['authored_colour_stops_json']=json.dumps(stops)
            material['gradient_uses_source_image']=False
            materials[role]=material
        obj.data.materials.clear();obj.data.materials.append(materials[role])
        receipts.append({'object':obj.name,'shape_label':row['name'],'palette_role':role,
                         'coordinate_object':group.name,'source_canvas_y_stops':stops})
    result={'schema':'CAR_V02_DRIVER_NATIVE_DISPLAY_GRADIENT_R02','frame':drawing.frame,
        'reference_frame':spec['reference_frame'],'source_sha256':spec['source_sha256'],
        'source_head_similarity':similarity,'gradient_coordinate_rule':'inverse declared uniform source-head similarity',
        'declaration_sha256':hashlib.sha256(json.dumps(gradient,sort_keys=True).encode()).hexdigest(),
        'authored_gradient_fills':receipts,'material_count':len(materials),
        'native_texture_image_count_added':0,'planes_or_source_raster_added':False,
        'camera_geometry_or_environment_changed':False,
        'colour_interpolation':'linear emission between source-derived display targets decoded from sRGB',
        'native_visual_pass':False,'native_motion_pass':False,
        'status':'NATIVE_SHADER_NODES_BUILT_ACTUAL_APPEARANCE_REVIEW_PENDING'}
    drawing.root['v02_driver_gradient_receipt_json']=json.dumps(result,sort_keys=True)
    return result
