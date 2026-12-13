"""Native watermelon: striped rind, red cut flesh, seed geometry."""
import bpy,math,random
from common import empty,mat,sphere

def skin():
 """Muted olive rind, irregular light-green bands and restrained soft gloss.

 R03 values respond to the actual GitHub R02 image: its light stripes were
 strongly yellow-green and its dark stripes nearly black.  The supplied
 reference has a quieter olive palette with visible warm red/blue components.
 Stable source coordinates are supplied by the controller during slicing.
 """
 m=mat('W_Green_Striped_Rind',(.24,.29,.075,1),.31)
 n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
 p.inputs['IOR'].default_value=1.43
 p.inputs['Coat Weight'].default_value=.22
 p.inputs['Coat Roughness'].default_value=.27
 tc=n.new('ShaderNodeTexCoord');s=n.new('ShaderNodeSeparateXYZ')
 l.new(tc.outputs['Object'],s.inputs[0])
 angle=n.new('ShaderNodeMath');angle.operation='ARCTAN2';angle.name='Longitude around fruit long axis'
 l.new(s.outputs['Y'],angle.inputs[0]);l.new(s.outputs['Z'],angle.inputs[1])
 longitude=n.new('ShaderNodeMath');longitude.operation='MULTIPLY';longitude.inputs[1].default_value=9
 l.new(angle.outputs[0],longitude.inputs[0])
 coarse=n.new('ShaderNodeTexNoise');coarse.name='Irregular natural stripe boundaries'
 coarse.inputs['Scale'].default_value=3.8;coarse.inputs['Detail'].default_value=3;coarse.inputs['Roughness'].default_value=.69
 l.new(tc.outputs['Object'],coarse.inputs['Vector'])
 coarse_amp=n.new('ShaderNodeMath');coarse_amp.operation='MULTIPLY';coarse_amp.inputs[1].default_value=3.8
 l.new(coarse.outputs['Fac'],coarse_amp.inputs[0])
 fine=n.new('ShaderNodeTexNoise');fine.name='Fine serrated rind boundary'
 fine.inputs['Scale'].default_value=25;fine.inputs['Detail'].default_value=2;fine.inputs['Roughness'].default_value=.67
 l.new(tc.outputs['Object'],fine.inputs['Vector'])
 fine_amp=n.new('ShaderNodeMath');fine_amp.operation='MULTIPLY';fine_amp.inputs[1].default_value=.40
 l.new(fine.outputs['Fac'],fine_amp.inputs[0])
 bend=n.new('ShaderNodeMath');bend.operation='ADD';l.new(coarse_amp.outputs[0],bend.inputs[0]);l.new(fine_amp.outputs[0],bend.inputs[1])
 add=n.new('ShaderNodeMath');add.operation='ADD';l.new(longitude.outputs[0],add.inputs[0]);l.new(bend.outputs[0],add.inputs[1])
 sine=n.new('ShaderNodeMath');sine.operation='SINE';l.new(add.outputs[0],sine.inputs[0])
 norm=n.new('ShaderNodeMath');norm.operation='MULTIPLY_ADD';norm.inputs[1].default_value=.5;norm.inputs[2].default_value=.5
 l.new(sine.outputs[0],norm.inputs[0])
 ramp=n.new('ShaderNodeValToRGB');ramp.name='Muted olive and pale green reference bands'
 ramp.color_ramp.interpolation='EASE'
 ramp.color_ramp.elements[0].position=.385;ramp.color_ramp.elements[0].color=(.045,.085,.0065,1)
 ramp.color_ramp.elements[1].position=.435;ramp.color_ramp.elements[1].color=(.285,.320,.090,1)
 l.new(norm.outputs[0],ramp.inputs['Fac'])
 micro=n.new('ShaderNodeTexNoise');micro.name='Natural tiny rind mottling'
 micro.inputs['Scale'].default_value=190;micro.inputs['Detail'].default_value=2;micro.inputs['Roughness'].default_value=.6
 l.new(tc.outputs['Object'],micro.inputs['Vector'])
 speckle=n.new('ShaderNodeValToRGB');speckle.name='Subtle rind flecks'
 speckle.color_ramp.elements[0].position=.2;speckle.color_ramp.elements[0].color=(.76,.79,.73,1)
 speckle.color_ramp.elements[1].position=.8;speckle.color_ramp.elements[1].color=(1,1,1,1)
 l.new(micro.outputs['Fac'],speckle.inputs['Fac'])
 mix=n.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.6
 l.new(ramp.outputs['Color'],mix.inputs[1]);l.new(speckle.outputs['Color'],mix.inputs[2]);l.new(mix.outputs['Color'],p.inputs['Base Color'])
 bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.09;bump.inputs['Distance'].default_value=.002
 l.new(micro.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs[0],p.inputs['Normal'])
 m['revision']='R04 actual W0 QA: darker pale bands, greener dark bands, broad irregular stripe margins'
 return m

def flesh():
 """Measured W150 inner flesh core; preserve the original outer ellipsoid."""
 m=mat('W_Red_Wet_Flesh_White_Pith',(.89,.087,.031,1),.27)
 n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
 p.inputs['Subsurface Weight'].default_value=.11;p.inputs['Coat Weight'].default_value=.28
 tc=n.new('ShaderNodeTexCoord')
 normalized=n.new('ShaderNodeVectorMath');normalized.operation='MULTIPLY'
 normalized.name='Original ellipsoid coordinates';normalized.inputs[1].default_value=(1/1.42,1,1)
 l.new(tc.outputs['Object'],normalized.inputs[0])
 outer=n.new('ShaderNodeVectorMath');outer.operation='LENGTH';l.new(normalized.outputs[0],outer.inputs[0])
 offset=n.new('ShaderNodeVectorMath');offset.operation='SUBTRACT'
 offset.name='Measured asymmetric inner flesh core'
 offset.inputs[1].default_value=(.03279279,.01078865,-.34093749)
 l.new(normalized.outputs[0],offset.inputs[0])
 core=n.new('ShaderNodeVectorMath');core.operation='LENGTH';l.new(offset.outputs[0],core.inputs[0])
 palette=n.new('ShaderNodeValToRGB');palette.name='Coral flesh to warm ivory pith'
 palette.color_ramp.interpolation='LINEAR'
 palette.color_ramp.elements[0].position=.628;palette.color_ramp.elements[0].color=(.89,.087,.031,1)
 palette.color_ramp.elements[1].position=.662;palette.color_ramp.elements[1].color=(.73,.68,.57,1)
 l.new(core.outputs['Value'],palette.inputs['Fac'])
 rim=n.new('ShaderNodeValToRGB');rim.name='Thin original-radius green inner rind'
 rim.color_ramp.interpolation='EASE'
 rim.color_ramp.elements[0].position=.965;rim.color_ramp.elements[0].color=(0,0,0,1)
 rim.color_ramp.elements[1].position=.995;rim.color_ramp.elements[1].color=(1,1,1,1)
 l.new(outer.outputs['Value'],rim.inputs['Fac'])
 mix=n.new('ShaderNodeMixRGB');mix.name='Pith into outer green edge'
 l.new(rim.outputs['Color'],mix.inputs[0]);l.new(palette.outputs['Color'],mix.inputs[1])
 mix.inputs[2].default_value=(.045,.13,.008,1);l.new(mix.outputs['Color'],p.inputs['Base Color'])
 no=n.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=48;no.inputs['Detail'].default_value=3
 l.new(tc.outputs['Object'],no.inputs['Vector'])
 bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.10;bump.inputs['Distance'].default_value=.003
 l.new(no.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs[0],p.inputs['Normal'])
 m['revision']='R04 W150 measured coral flesh, offset inner core, broad ivory pith'
 m['core_center_normalized_original_object']=(.03279279,.01078865,-.34093749)
 m['core_transition_radii']=(.628,.662)
 m['source_flesh_rgb']=(235,90,59);m['source_pith_rgb']=(217,202,185)
 from watermelon_cut_optics import configure_watermelon_cut_optics
 configure_watermelon_cut_optics(m)
 return m

def build_watermelon():
 root=empty('W_Watermelon_Root');s=skin();f=flesh();body=sphere('W_Watermelon_Body',(0,0,0),1,s,root,112,64)
 for v in body.data.vertices:v.co.x*=1.42
 body.data.materials.append(f)
 seedmat=mat('W_Watermelon_Seeds',(.013,.004,.001,1),.22)
 rng=random.Random(106);objects=[body]
 for i in range(45):
  theta=rng.uniform(0,math.tau);r=rng.uniform(.48,.82);x=rng.uniform(-.95,.95);y=r*math.sin(theta);z=r*math.cos(theta)
  if (x/1.42)**2+y*y+z*z>.85:continue
  o=sphere('W_Internal_Seed_%02d'%i,(x,y,z),.045,seedmat,root,12,8)
  for v in o.data.vertices:v.co.y*=.53;v.co.z*=1.6
  o.rotation_euler=(rng.random(),rng.random(),rng.random());o.data.materials.append(seedmat)
  # Root cutter offsets only newly filled seed caps along their outward normal.
  o['cap_depth_bias']=.00015;o.data['cap_depth_bias']=.00015
  objects.append(o)
 return {'root':root,'objects':objects,'body':body,'flesh_material':f,'bounds':((-1.42,-1,-1),(1.42,1,1))}
