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
 coarse.inputs['Scale'].default_value=6;coarse.inputs['Detail'].default_value=3;coarse.inputs['Roughness'].default_value=.69
 l.new(tc.outputs['Object'],coarse.inputs['Vector'])
 coarse_amp=n.new('ShaderNodeMath');coarse_amp.operation='MULTIPLY';coarse_amp.inputs[1].default_value=2.35
 l.new(coarse.outputs['Fac'],coarse_amp.inputs[0])
 fine=n.new('ShaderNodeTexNoise');fine.name='Fine serrated rind boundary'
 fine.inputs['Scale'].default_value=34;fine.inputs['Detail'].default_value=2;fine.inputs['Roughness'].default_value=.67
 l.new(tc.outputs['Object'],fine.inputs['Vector'])
 fine_amp=n.new('ShaderNodeMath');fine_amp.operation='MULTIPLY';fine_amp.inputs[1].default_value=.58
 l.new(fine.outputs['Fac'],fine_amp.inputs[0])
 bend=n.new('ShaderNodeMath');bend.operation='ADD';l.new(coarse_amp.outputs[0],bend.inputs[0]);l.new(fine_amp.outputs[0],bend.inputs[1])
 add=n.new('ShaderNodeMath');add.operation='ADD';l.new(longitude.outputs[0],add.inputs[0]);l.new(bend.outputs[0],add.inputs[1])
 sine=n.new('ShaderNodeMath');sine.operation='SINE';l.new(add.outputs[0],sine.inputs[0])
 norm=n.new('ShaderNodeMath');norm.operation='MULTIPLY_ADD';norm.inputs[1].default_value=.5;norm.inputs[2].default_value=.5
 l.new(sine.outputs[0],norm.inputs[0])
 ramp=n.new('ShaderNodeValToRGB');ramp.name='Muted olive and pale green reference bands'
 ramp.color_ramp.interpolation='EASE'
 ramp.color_ramp.elements[0].position=.385;ramp.color_ramp.elements[0].color=(.045,.074,.012,1)
 ramp.color_ramp.elements[1].position=.435;ramp.color_ramp.elements[1].color=(.330,.380,.100,1)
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
 m['revision']='R03 actual-image QA: muted olive color, broad gloss, fine natural band edges'
 return m

def flesh():
 m=mat('W_Red_Wet_Flesh_White_Pith',(.65,.045,.025,1),.27);n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF');p.inputs['Subsurface Weight'].default_value=.11;p.inputs['Coat Weight'].default_value=.28
 tc=n.new('ShaderNodeTexCoord');v=n.new('ShaderNodeVectorMath');v.operation='MULTIPLY';v.inputs[1].default_value=(1/1.42,1,1);l.new(tc.outputs['Object'],v.inputs[0]);d=n.new('ShaderNodeVectorMath');d.operation='LENGTH';l.new(v.outputs[0],d.inputs[0]);r=n.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.89;r.color_ramp.elements[0].color=(.83,.035,.022,1);r.color_ramp.elements[1].position=.96;r.color_ramp.elements[1].color=(.75,.84,.38,1);r.color_ramp.elements.new(.92).color=(1,.69,.5,1);r.color_ramp.elements.new(.985).color=(.033,.13,.008,1);l.new(d.outputs['Value'],r.inputs[0]);l.new(r.outputs['Color'],p.inputs['Base Color'])
 no=n.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=48;no.inputs['Detail'].default_value=3;l.new(tc.outputs['Object'],no.inputs['Vector']);b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=.21;b.inputs['Distance'].default_value=.006;l.new(no.outputs['Fac'],b.inputs['Height']);l.new(b.outputs[0],p.inputs['Normal']);return m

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
  o.rotation_euler=(rng.random(),rng.random(),rng.random());o.data.materials.append(seedmat);objects.append(o)
 return {'root':root,'objects':objects,'body':body,'flesh_material':f,'bounds':((-1.42,-1,-1),(1.42,1,1))}
