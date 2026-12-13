"""Flat native rubber contact strips, replacing raised razor-black tubes."""
import bpy
from mathutils import Vector


def build_tire_trace(name,points,width=.18):
    if len(points)<2:return None
    material=bpy.data.materials.get('V01 soft rubber road deposit')
    if material is None:
        material=bpy.data.materials.new('V01 soft rubber road deposit');material.use_nodes=True
        n,l=material.node_tree.nodes,material.node_tree.links;n.clear()
        output=n.new('ShaderNodeOutputMaterial');rubber=n.new('ShaderNodeBsdfPrincipled')
        rubber.inputs['Base Color'].default_value=(.045,.037,.027,1)
        rubber.inputs['Roughness'].default_value=.94
        transparent=n.new('ShaderNodeBsdfTransparent');mix=n.new('ShaderNodeMixShader')
        uv=n.new('ShaderNodeTexCoord');sep=n.new('ShaderNodeSeparateXYZ');l.new(uv.outputs['UV'],sep.inputs[0])
        centre=n.new('ShaderNodeMath');centre.operation='SUBTRACT';centre.inputs[1].default_value=.5
        l.new(sep.outputs['X'],centre.inputs[0])
        absolute=n.new('ShaderNodeMath');absolute.operation='ABSOLUTE';l.new(centre.outputs[0],absolute.inputs[0])
        edge=n.new('ShaderNodeMapRange');edge.clamp=True;edge.interpolation_type='SMOOTHERSTEP'
        edge.inputs['From Min'].default_value=.22;edge.inputs['From Max'].default_value=.5
        edge.inputs['To Min'].default_value=.54;edge.inputs['To Max'].default_value=0
        l.new(absolute.outputs[0],edge.inputs['Value'])
        noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=23;noise.inputs['Detail'].default_value=2
        l.new(uv.outputs['UV'],noise.inputs['Vector'])
        strength=n.new('ShaderNodeMapRange');strength.inputs['To Min'].default_value=.55;strength.inputs['To Max'].default_value=1
        l.new(noise.outputs['Fac'],strength.inputs['Value'])
        opacity=n.new('ShaderNodeMath');opacity.operation='MULTIPLY'
        l.new(edge.outputs['Result'],opacity.inputs[0]);l.new(strength.outputs['Result'],opacity.inputs[1])
        l.new(opacity.outputs[0],mix.inputs[0]);l.new(transparent.outputs[0],mix.inputs[1]);l.new(rubber.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],output.inputs['Surface'])
    points=[Vector(p) for p in points];verts=[];faces=[];uvs=[]
    distance=[0.]
    for a,b in zip(points,points[1:]):distance.append(distance[-1]+(b-a).length)
    for i,point in enumerate(points):
        tangent=points[min(i+1,len(points)-1)]-points[max(0,i-1)]
        tangent.z=0
        if tangent.length<1e-8:tangent=Vector((0,1,0))
        tangent.normalize();side=Vector((-tangent.y,tangent.x,0))*width/2
        for sign,uvx in [(-1,0.),(1,1.)]:
            verts.append(tuple(point+side*sign));uvs.append((uvx,distance[i]/max(.001,distance[-1])))
    for i in range(len(points)-1):faces.append((2*i,2*i+1,2*i+3,2*i+2))
    mesh=bpy.data.meshes.new(name+' ground strip');mesh.from_pydata(verts,[],faces);mesh.materials.append(material);mesh.update()
    layer=mesh.uv_layers.new(name='Tire width and path length')
    for loop in mesh.loops:layer.data[loop.index].uv=uvs[loop.vertex_index]
    obj=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(obj)
    obj['surface_role']='Native flat tire rubber deposit at physical wheel-contact trajectory'
    obj['width_m']=width;obj['status']='CANDIDATE_PENDING_SAME_FRAME_AND_MOTION_QA'
    return obj
