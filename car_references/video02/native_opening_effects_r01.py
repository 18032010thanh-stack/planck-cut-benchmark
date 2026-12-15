"""Editable native road details and the observed expanding pink arrival ring.

The effect is emissive three-dimensional curve geometry with native compositor
glare. It contains no source raster, pre-rendered glow or composited car image.
"""
from __future__ import annotations
import json
import math
from native_vehicle_action_r01 import sample_scalar


def build_opening_effects(scene,context):
    import bpy
    from mathutils import Vector
    from canary_geometry import material,line
    from native_mesh_construction_r01 import cube
    frame=context['frame'];shot=context['shot']['id']
    if shot not in ['V02_S02','V02_S03']:raise ValueError('Opening effect family outside its observed shots')
    white=material('V02 opening lane marking',(.8,.79,.73),roughness=.82)
    yellow=material('V02 opening double yellow',(.8,.57,.08),roughness=.78)
    # Geometry markings follow the same native street used by the cars.
    for x in [1.70,1.83]:cube('V02 opening native yellow line',(x,-29,.002),(.052,90,.003),yellow)
    for j in range(14):cube(f'V02 opening actual lane dash {j}',(5.35,-4-5.0*j,.003),(.10,2.2,.004),white)
    if shot=='V02_S02':cube('V02 opening actual stop line',(3.,-2.2,.003),(10.,.12,.004),white)
    ring=None
    if shot=='V02_S02' and frame>=49:
        camera=scene.camera;corners=camera.data.view_frame(scene=scene)
        xmin,xmax=min(p.x/-p.z for p in corners),max(p.x/-p.z for p in corners)
        ymin,ymax=min(p.y/-p.z for p in corners),max(p.y/-p.z for p in corners)
        keys=[(49,25,9,470,8),(51,105,36,465,12),(54,440,140,460,14),
              (57,800,240,520,9),(60,1400,330,570,5),(63,2400,480,700,2),
              (66,4000,760,950,.5),(67,4600,930,1100,.15)]
        rx,ry,cy,power=[sample_scalar([(r[0],r[i]) for r in keys],frame) for i in range(1,5)]
        depth=6.
        pts=[]
        for i in range(257):
            angle=2*math.pi*i/256
            x,y=255+rx*math.cos(angle),cy+ry*math.sin(angle)
            local=Vector(((xmin+(xmax-xmin)*x/540)*depth,(ymax-(ymax-ymin)*y/960)*depth,
                          -depth+.035*math.sin(angle*3)))
            pts.append(camera.matrix_world@local)
        mat=bpy.data.materials.new('V02 observed arrival pink energy');mat.use_nodes=True
        nodes=mat.node_tree.nodes;nodes.clear();emission=nodes.new('ShaderNodeEmission')
        emission.inputs['Color'].default_value=(1.,.08,.75,1);emission.inputs['Strength'].default_value=power
        output=nodes.new('ShaderNodeOutputMaterial');mat.node_tree.links.new(emission.outputs[0],output.inputs['Surface'])
        thickness=(ymax-ymin)*depth/960*sample_scalar([(49,1.8),(54,5.0),(60,3.0),(67,.6)],frame)
        obj=line('V02 native expanding arrival energy ring',pts,thickness,mat)
        # canary_geometry.line intentionally returns no handle: retrieve the
        # actual newly named curve, whose native points and material are saved.
        obj=bpy.data.objects['V02 native expanding arrival energy ring']
        obj['v02_source_observed_energy_effect']=True
        scene.use_nodes=True;nodes=scene.node_tree.nodes;nodes.clear()
        render=nodes.new('CompositorNodeRLayers');glow=nodes.new('CompositorNodeGlare')
        glow.glare_type='FOG_GLOW';glow.quality='HIGH';glow.threshold=2.;glow.size=7
        output=nodes.new('CompositorNodeComposite');scene.node_tree.links.new(render.outputs['Image'],glow.inputs['Image']);scene.node_tree.links.new(glow.outputs['Image'],output.inputs['Image'])
        ring={'native_curve':obj.name,'curve_points':len(pts),'source_observed_keyframes':[49,54,57,60,63,66,67],
              'authored_canvas_center':[255,cy],'authored_canvas_radii':[rx,ry],'native_camera_oriented_effect':True,
              'camera_depth_m':depth,'native_emission_strength':power,'native_glare_threshold':2.,
              'world_physics_recovery_claimed':False}
    receipt={'schema':'V02_NATIVE_OPENING_EFFECTS_R01','frame':frame,'shot_id':shot,
             'native_arrival_ring':ring,'source_images_in_scene':False,'native_visual_pass':False,'native_motion_pass':False}
    action=json.loads(scene.get('v02_native_action_receipt_json','{}'));action['opening_effects']=receipt
    scene['v02_native_action_receipt_json']=json.dumps(action,sort_keys=True)
    return receipt
