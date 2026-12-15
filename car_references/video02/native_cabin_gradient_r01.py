"""Continuous native driver hair gradients carried through the declared art transforms."""
import json
import math


def apply(scene,drawing,actor):
    import bpy
    from car_references.video02.art.v02_driver_phone_cup_r01 import DISPLAY_GRADIENTS,SOURCE_SHA256
    if actor['source_sha256']!=SOURCE_SHA256 or actor['role']!='driver_anime':raise ValueError('Cabin gradient actor identity differs')
    if scene.view_settings.view_transform!='Standard':raise ValueError('Authored cabin display colours require Standard view')
    rows={r['name']:r for r in actor['rows']};materials={};used=[]
    def linear(hex):
        values=[int(hex[i:i+2],16)/255 for i in(0,2,4)]
        return [x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in values]
    for obj in drawing.layers:
        row=rows.get(obj.get('shape_label'))
        if not row or obj.get('shape_role')!='flat authored fill' or 'native_gradient_source_y' not in row:continue
        a,b,c=map(float,row['native_gradient_source_y']);group=obj.parent;role=row['color'];stops=DISPLAY_GRADIENTS[role]['stops']
        if not all(math.isfinite(x) for x in(a,b,c)):raise ValueError('Nonfinite gradient transform')
        key=(role,a,b,c,group.name)
        if key not in materials:
            m=bpy.data.materials.new(drawing.name+' coherent '+role);m.use_nodes=True;n=m.node_tree.nodes;n.clear();links=m.node_tree.links
            coord=n.new('ShaderNodeTexCoord');coord.object=group
            split=n.new('ShaderNodeSeparateXYZ');links.new(coord.outputs['Object'],split.inputs[0])
            mx=n.new('ShaderNodeMath');mx.operation='MULTIPLY';mx.inputs[1].default_value=a/drawing.unit;links.new(split.outputs['X'],mx.inputs[0])
            my=n.new('ShaderNodeMath');my.operation='MULTIPLY';my.inputs[1].default_value=-b/drawing.unit;links.new(split.outputs['Y'],my.inputs[0])
            total=n.new('ShaderNodeMath');total.operation='ADD';links.new(mx.outputs[0],total.inputs[0]);links.new(my.outputs[0],total.inputs[1])
            offset=n.new('ShaderNodeMath');offset.operation='ADD';offset.inputs[1].default_value=c+a*group['drawing_pivot'][0]+b*group['drawing_pivot'][1]-stops[0][0];links.new(total.outputs[0],offset.inputs[0])
            normalize=n.new('ShaderNodeMath');normalize.operation='DIVIDE';normalize.inputs[1].default_value=stops[-1][0]-stops[0][0];links.new(offset.outputs[0],normalize.inputs[0])
            ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.interpolation='LINEAR';links.new(normalize.outputs[0],ramp.inputs['Fac'])
            for i,(position,color) in enumerate(stops):
                t=(position-stops[0][0])/(stops[-1][0]-stops[0][0]);el=ramp.color_ramp.elements[0] if i==0 else ramp.color_ramp.elements[-1] if i==len(stops)-1 else ramp.color_ramp.elements.new(t)
                el.position=t;el.color=(*linear(color),1)
            emission=n.new('ShaderNodeEmission');emission.inputs['Strength'].default_value=1;links.new(ramp.outputs['Color'],emission.inputs['Color'])
            output=n.new('ShaderNodeOutputMaterial');links.new(emission.outputs[0],output.inputs['Surface'])
            m['native_gradient_source_y_json']=json.dumps([a,b,c]);m['source_images_used']=False;materials[key]=m
        obj.data.materials.clear();obj.data.materials.append(materials[key]);used.append(obj.name)
    return {'schema':'V02_CABIN_NATIVE_HAIR_GRADIENT_R01','actual_gradient_fills':used,'material_count':len(materials),'source_images_used':False,'native_visual_pass':False}
