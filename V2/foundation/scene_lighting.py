"""Reference-oriented daylight and practical illumination for V2 scenes."""
import bpy,math
from pathlib import Path
from mathutils import Vector
from architecture_v3 import area,box

def setup_lighting(state='clean',frame=358):
    from exteriors_v3 import environment
    s=bpy.context.scene
    if state not in {'clean','ruin','exterior','reveal'}:raise ValueError('Unknown V2 lighting state: '+state)
    world=environment(rotation=2.2,lighting_strength=.62 if state=='ruin' else .78 if state=='exterior' else .70,
                      camera_haze_mix=.58,add_sun=False,visible_glossy_sky=state in {'clean','reveal'})
    if state=='exterior':
        area('V2 broad sky fill',(-2,-8,7),(0,0,2.5),260,8)
    else:
        power=1800 if state=='ruin' else 1400
        area('V2 window daylight',(6.5,7,3.5),(0,10,1),power,4 if state=='ruin' else 5.5,color=(1,.985,.96))
        # A bright doorway portal in front of a closed shutter illuminates
        # its outside face instead of the room. R01 F461 exposed that error.
        if state!='reveal':area('V2 doorway daylight',(1,-2,3.2),(0,12,2),1050 if state=='ruin' else 950,5.5)
        if state in {'clean','reveal'}:
            # Rectangular window-light proxies are inside the apertures so
            # closed glass/steel does not incorrectly occlude the broad sky fill.
            for yy in [3,7,11]:area('V2 broad window aperture fill',(3.85,yy,3.0),(-2,yy+1,1.4),115,3.5,color=(1,.985,.96))
            area('V2 front indirect daylight fill',(0,.5,3.7),(0,12,1.7),140,5.5,color=(1,.99,.975))
            # Every physical pendant has an illumination counterpart. Broad
            # reflected fills reveal dark gym/cloth without blowing the floor.
            for yy,xx in [(3.5,-1.9),(3.5,1.9),(10.35,-2.2),(17.3,-1.9),(17.3,1.9)]:
                lamp=area('V2 pendant illumination',(xx,yy,4.02),(xx,yy,0),70,2,color=(1,.985,.96))
                lamp.data.shape='RECTANGLE';lamp.data.size=2.1;lamp.data.size_y=.22
            area('V4 rear soft reflected daylight',(0,13.1,3.75),(0,17.0,1.1),180,6.0,color=(1,.985,.96))
            # The R01 upward bounce and separate car reflection card produced
            # a white ceiling, chrome-looking paint and a round rear-wall spot.
            # Physical pendants and window fills now carry those reflections.
            if state=='reveal':area('V4 reveal distant sky fill',(-2,-8,7),(0,0,2.5),260,8)
    sun=bpy.data.lights.new('V2 directional afternoon sunlight','SUN');sun.energy=1.6 if state=='ruin' else 1.9 if state=='exterior' else .65;sun.angle=.045;o=bpy.data.objects.new(sun.name,sun);s.collection.objects.link(o);o.rotation_euler=Vector((-9,7,-10)).to_track_quat('-Z','Y').to_euler()
    if state=='ruin':
        m=bpy.data.materials.new('V2 airborne dust volume');m.use_nodes=True;nd=m.node_tree.nodes;nd.clear();out=nd.new('ShaderNodeOutputMaterial');v=nd.new('ShaderNodeVolumePrincipled');v.inputs['Density'].default_value=.014;v.inputs['Color'].default_value=(.7,.66,.56,1);v.inputs['Anisotropy'].default_value=.42;m.node_tree.links.new(v.outputs['Volume'],out.inputs['Volume']);box('V2 restrained physical warehouse dust',(0,9,2.4),(7.9,17.8,4.7),m)
        # Physical light through the authored opening creates the source's
        # dusty shaft without a bright overlay or fake image plane.
        area('R03 light through damaged roof aperture',(-.9,7.8,5.25),(-.5,9.3,.4),360,1.05,color=(1,.96,.87))
    # These area lights represent broad illumination entering an aperture,
    # not visible luminous disks outside a real window. ActualF574 showed
    # their bright shapes through glazing/reflection. Keep all diffuse energy
    # and physical pendant lamps, but exclude these proxies from those rays.
    for ob in s.objects:
        if ob.type=='LIGHT' and ob.data.type=='AREA' and 'pendant illumination' not in ob.name:
            ob.visible_camera=False;ob.visible_glossy=False;ob.visible_transmission=False
            ob['r03_daylight_proxy_visibility']='Diffuse illumination retained; camera/glossy/transmission rays excluded.'
    return world

def setup_park_fill():
    """Broad open-sky reflection on camera-facing leaf undersides, not emission."""
    area('V4 park broad reflected sky',(0,-6,9),(0,10,6.5),1400,12,color=(1,.97,.91))
    area('V4 park lateral canopy fill',(7,7,12),(-2,12,5),800,10,color=(1,.98,.94))
