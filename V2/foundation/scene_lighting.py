"""Reference-oriented daylight and practical illumination for V2 scenes."""
import bpy,math
from pathlib import Path
from mathutils import Vector
from architecture_v3 import area,box

def setup_lighting(state='clean',frame=358):
    from exteriors_v3 import environment
    s=bpy.context.scene
    world=environment(rotation=2.2,lighting_strength=.70 if state=='ruin' else .85,camera_haze_mix=.65,add_sun=False)
    if state=='exterior':
        area('V2 broad sky fill',(-2,-8,7),(0,0,2.5),260,8)
    else:
        power=2100 if state=='ruin' else 5800
        area('V2 window daylight',(6.5,7,3.5),(0,10,1),power,4)
        area('V2 doorway daylight',(1,-2,3.2),(0,12,2),1400 if state=='ruin' else 3200,5)
        if state=='clean':
            # Rectangular window-light proxies are inside the apertures so
            # closed glass/steel does not incorrectly occlude the broad sky fill.
            for yy in [3,7,11]:area('V2 broad window aperture fill',(3.85,yy,3.0),(-2,yy+1,1.4),120,3,color=(1,.985,.96))
            area('V2 front indirect daylight fill',(0,.5,3.7),(0,12,1.7),180,5,color=(1,.99,.975))
            for yy,xx in [(10.35,-2.2),(17.3,-1.9),(17.3,1.9)]:area('V2 pendant illumination',(xx,yy,4.02),(xx,yy,0),35,2)
    sun=bpy.data.lights.new('V2 directional afternoon sunlight','SUN');sun.energy=1.5 if state=='ruin' else 1.7 if state=='exterior' else 1.2;sun.angle=.06;o=bpy.data.objects.new(sun.name,sun);s.collection.objects.link(o);o.rotation_euler=Vector((-9,7,-10)).to_track_quat('-Z','Y').to_euler()
    if state=='ruin':
        m=bpy.data.materials.new('V2 airborne dust volume');m.use_nodes=True;nd=m.node_tree.nodes;nd.clear();out=nd.new('ShaderNodeOutputMaterial');v=nd.new('ShaderNodeVolumePrincipled');v.inputs['Density'].default_value=.020;v.inputs['Color'].default_value=(.7,.66,.56,1);v.inputs['Anisotropy'].default_value=.25;m.node_tree.links.new(v.outputs['Volume'],out.inputs['Volume']);box('V2 restrained physical warehouse dust',(0,9,2.4),(7.9,17.8,4.7),m)
    return world
