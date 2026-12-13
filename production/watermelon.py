"""Native watermelon: striped rind, red cut flesh, seed geometry."""
import bpy,math,random
from common import empty,mat,sphere

def skin():
 m=mat('W_Green_Striped_Rind',(.18,.35,.025,1),.24);n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF');p.inputs['Coat Weight'].default_value=.4;p.inputs['Coat Roughness'].default_value=.15
 tc=n.new('ShaderNodeTexCoord');s=n.new('ShaderNodeSeparateXYZ');l.new(tc.outputs['Object'],s.inputs[0]);a=n.new('ShaderNodeMath');a.operation='ARCTAN2';l.new(s.outputs['Y'],a.inputs[0]);l.new(s.outputs['Z'],a.inputs[1]);mul=n.new('ShaderNodeMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=9;l.new(a.outputs[0],mul.inputs[0])
 no=n.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=6;no.inputs['Detail'].default_value=4;l.new(tc.outputs['Object'],no.inputs[0]);nm=n.new('ShaderNodeMath');nm.operation='MULTIPLY';nm.inputs[1].default_value=2.4;l.new(no.outputs['Fac'],nm.inputs[0]);add=n.new('ShaderNodeMath');add.operation='ADD';l.new(mul.outputs[0],add.inputs[0]);l.new(nm.outputs[0],add.inputs[1]);sin=n.new('ShaderNodeMath');sin.operation='SINE';l.new(add.outputs[0],sin.inputs[0]);r=n.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.04;r.color_ramp.elements[0].color=(.023,.073,.006,1);r.color_ramp.elements[1].position=.2;r.color_ramp.elements[1].color=(.4,.54,.057,1);l.new(sin.outputs[0],r.inputs[0]);l.new(r.outputs[0],p.inputs['Base Color'])
 micro=n.new('ShaderNodeTexNoise');micro.inputs['Scale'].default_value=190;micro.inputs['Detail'].default_value=3;l.new(tc.outputs['Object'],micro.inputs[0]);b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=.13;b.inputs['Distance'].default_value=.0035;l.new(micro.outputs['Fac'],b.inputs['Height']);l.new(b.outputs[0],p.inputs['Normal']);return m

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
