"""New authored opening-house backgrounds for active V2.

Only numerical reference landmarks inform geometry/camera. No reference image,
reference frame texture, old character drawing or old house mesh is imported.
The trees and sky are independently licensed CC0 inputs; houses are new authored
geometry under the user's updated hybrid permission. The CLI is a diagnostic,
not a final or visual-PASS claim.
"""
import argparse,hashlib,json,math,random,sys,time
from pathlib import Path
import bpy
from mathutils import Vector,Matrix

HERE=Path(__file__).resolve().parent
V2=HERE.parent
PROJECT=V2.parent
if str(HERE) not in sys.path:sys.path.insert(0,str(HERE))
sys.path.insert(0,str(PROJECT/'shared/tools'))
from render_profile import apply_cycles_profile

_ROOT=None
_TAG='V2_EXTERIORS_V3_NEW_FOUNDATION'

def tag(o,authored=True):
    o['foundation_module']=_TAG
    if authored:o['geometry_origin']='Original V2 architecture authored after user scope override'
    if _ROOT is not None and o!=_ROOT and o.parent is None:o.parent=_ROOT
    return o

def mat(name,c,rough=.65,metal=0,noise=.0,wood=False):
    m=bpy.data.materials.new('EX3 '+name);m.use_nodes=True;m.diffuse_color=(*c,1)
    n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    if noise or wood:
        tex=n.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=34 if not wood else 5;tex.inputs['Detail'].default_value=3;tex.inputs['Roughness'].default_value=.7
        tc=n.new('ShaderNodeTexCoord');mapping=n.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY';mapping.inputs[1].default_value=(2,40,3) if wood else (1,1,1)
        l.new(tc.outputs['Object'],mapping.inputs[0]);l.new(mapping.outputs[0],tex.inputs['Vector'])
        lo,hi=(.65,1.18) if wood else (.86,1.07)
        ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(*(x*lo for x in c),1);ramp.color_ramp.elements[1].color=(*(min(1,x*hi)for x in c),1)
        l.new(tex.outputs['Fac'],ramp.inputs[0]);l.new(ramp.outputs[0],p.inputs['Base Color'])
        bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=noise or .18;bump.inputs['Distance'].default_value=.003 if wood else .002;l.new(tex.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs[0],p.inputs['Normal'])
    return m

def box(name,loc,dim,material,bevel=0):
    x,y,z=(v/2 for v in dim)
    d=bpy.data.meshes.new('EX3 '+name)
    d.from_pydata([(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)],[],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]);d.update()
    o=bpy.data.objects.new(d.name,d);bpy.context.collection.objects.link(o);o.location=loc
    if material:o.data.materials.append(material)
    if bevel:
        mod=o.modifiers.new('Small true edge radius','BEVEL');mod.width=bevel;mod.segments=2
        o.modifiers.new('Weighted architectural normals','WEIGHTED_NORMAL')
    return tag(o)

def mesh(name,verts,faces,material):
    d=bpy.data.meshes.new('EX3 '+name);d.from_pydata(verts,[],faces);d.update()
    o=bpy.data.objects.new(d.name,d);bpy.context.collection.objects.link(o)
    if material:d.materials.append(material)
    return tag(o)

def line(name,points,radius,material,cyclic=False):
    c=bpy.data.curves.new('EX3 '+name,'CURVE');c.dimensions='3D';c.resolution_u=2;c.bevel_depth=radius;c.bevel_resolution=2
    s=c.splines.new('POLY');s.points.add(len(points)-1)
    for p,v in zip(s.points,points):p.co=(*v,1)
    s.use_cyclic_u=cyclic;c.materials.append(material)
    o=bpy.data.objects.new(c.name,c);bpy.context.collection.objects.link(o);return tag(o)

def uv_sphere(name,loc,scale,material,segments=16,rings=8):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments,ring_count=rings,location=loc);o=bpy.context.object;o.name='EX3 '+name;o.scale=scale;o.data.materials.append(material)
    for p in o.data.polygons:p.use_smooth=True
    return tag(o)

def round_column(name,x,y,z,height,radius,material,fluted=False):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=radius,depth=height,location=(x,y,z+height/2));o=bpy.context.object;o.name='EX3 '+name;o.data.materials.append(material);tag(o)
    for zz,rr,hh in [(z,radius*1.35,.1),(z+.10,radius*1.16,.11),(z+height-.13,radius*1.2,.13),(z+height,radius*1.42,.12)]:
        bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=rr,depth=hh,location=(x,y,zz));o=bpy.context.object;o.name='EX3 column carved plinth/capital';o.data.materials.append(material);tag(o)
    if fluted:
        for i in range(12):
            t=i*2*math.pi/12;line('capital fluting',[(x+math.cos(t)*radius,y+math.sin(t)*radius,z+.25),(x+math.cos(t)*radius,y+math.sin(t)*radius,z+height-.2)],.009,material)

def lathe_baluster(x,y,z,h,material):
    profile=[(0,.07),(.07,.07),(.09,.035),(.20,.032),(.32,.065),(.48,.070),(.65,.035),(.86,.027),(.94,.055),(1,.055)]
    verts=[(x+math.cos(i*2*math.pi/12)*r,y+math.sin(i*2*math.pi/12)*r,z+t*h)for t,r in profile for i in range(12)]
    faces=[]
    for k in range(len(profile)-1):
        for i in range(12):j=(i+1)%12;faces.append((k*12+i,k*12+j,(k+1)*12+j,(k+1)*12+i))
    return mesh('turned stone baluster',verts,faces,material)

def balustrade(x1,x2,y,z,h,material,spacing=.25):
    box('stone rail base',((x1+x2)/2,y,z+.04),(x2-x1,.28,.08),material,.012)
    box('stone rail cap',((x1+x2)/2,y,z+h),(x2-x1,.30,.11),material,.018)
    n=max(2,round((x2-x1)/spacing))
    for i in range(n):lathe_baluster(x1+(i+.5)*(x2-x1)/n,y,z+.08,h-.10,material)

def arch_shape(x,y,z,width,height,material):
    r=width/2;spring=z+height-r
    v=[(x-r,y,z),(x+r,y,z)]+[(x+math.cos(t)*r,y,spring+math.sin(t)*r)for t in [i*math.pi/28 for i in range(29)]]
    return mesh('arched dark glazing',v,[tuple(range(len(v)))],material)

def arched_window(x,y,z,w,h,glass,trim,bar,ornament=False,classical=False):
    arch_shape(x,y-.005,z,w,h,glass);r=w/2;spring=z+h-r
    points=[(x-r,y,z),(x-r,y,spring)]+[(x+math.cos(t)*r,y,spring+math.sin(t)*r)for t in [math.pi-i*math.pi/32 for i in range(33)]]+[(x+r,y,z)]
    line('rounded arched stone jamb',points,.055,trim)
    box('window projecting sill',(x,y-.04,z-.06),(w+.20,.25,.11),trim,.016)
    for dx in ([-w/4,0,w/4] if classical else [-w/3,0,w/3]):
        thickness=.075 if classical and dx==0 else .029
        box('window slender vertical muntin',(x+dx,y-.005,z+(h-r)/2),(thickness,.048,h-r),bar)
    for zz in [z+.30,z+.65,z+1.0,z+1.35,spring]:
        if zz<spring+.001:box('window horizontal muntin',(x,y-.01,zz),(w,.048,.026),bar)
    if classical:
        # The mansion has a round fanlight with a heavy horizontal transom and
        # curved inner divisions, not the cottage's three triangular fan rays.
        box('classical fanlight heavy spring transom',(x,y-.025,spring),(w,.075,.115),bar)
        box('classical fanlight central upright',(x,y-.025,spring+r/2),(.075,.075,r),bar)
        fan=[(x+math.cos(t)*r*.59,y-.025,spring+.025+math.sin(t)*r*.59)
             for t in [i*math.pi/40 for i in range(41)]]
        line('classical curved inner fanlight',fan,.014,bar)
        for rr,depth,radius in [(r+.070,y-.040,.031),(r+.132,y+.005,.026)]:
            arc=[(x+math.cos(t)*rr,depth,spring+math.sin(t)*rr)
                 for t in [i*math.pi/48 for i in range(49)]]
            line('classical concentric round stone moulding',arc,radius,trim)
        for side in [-1,1]:
            box('classical arch spring impost',(x+side*(r+.045),y-.055,spring),(.24,.22,.11),trim,.012)
    else:
        for t in [math.pi/4,math.pi/2,math.pi*3/4]:
            line('window fanlight division',[(x,y,spring),(x+math.cos(t)*r,y,spring+math.sin(t)*r)],.015,bar)
    if ornament:
        for sign in [-1,1]:
            pts=[]
            for i in range(33):
                t=i/32*2.7*math.pi;rr=.12*(1-i/42)
                pts.append((x+sign*(r+.10+rr*math.cos(t)),y-.02,spring+.12+rr*math.sin(t)))
            line('hand-modelled floral arch scroll',pts,.027,trim)
        uv_sphere('arch carved keystone',(x,y-.04,z+h+.03),(.13,.11,.18),trim)
        for sign in [-1,1]:
            for i in range(4):
                t=.3+i*.25;uv_sphere('carved arch foliage',(x+sign*t,y-.025,z+h-.14*t),(.12,.065,.06),trim)

def rectangular_window(x,y,z,w,h,glass,trim,columns=2,rows=3):
    box('recessed dark window',(x,y+.045,z+h/2),(w,.065,h),glass)
    for xx in [x-w/2,x+w/2]:box('white window casing',(xx,y,z+h/2),(.085,.12,h+.16),trim,.008)
    for zz in [z,z+h]:box('white window head sill',(x,y,zz),(w+.16,.15,.085),trim,.008)
    for i in range(1,columns):box('window mullion',(x-w/2+i*w/columns,y-.02,z+h/2),(.032,.05,h),trim)
    for i in range(1,rows):box('window transom',(x,y-.02,z+i*h/rows),(w,.05,.026),trim)

def gabled_shell(name,x1,x2,yfront,yback,eave,ridge,wall,roof,trim,clapboard=False):
    mid=(x1+x2)/2
    box(name+' wall volume',((x1+x2)/2,(yfront+yback)/2,eave/2),(x2-x1,yback-yfront,eave),wall)
    for yy in [yfront,yback]:mesh(name+' gable',[(x1,yy,eave),(x2,yy,eave),(mid,yy,ridge)],[(0,1,2)],wall)
    for xa,xb,za,zb in [(x1,mid,eave,ridge),(mid,x2,ridge,eave)]:
        o=mesh(name+' roof slab',[(xa-.12 if xa==x1 else xa,yfront-.20,za),(xb+.12 if xb==x2 else xb,yfront-.20,zb),(xb+.12 if xb==x2 else xb,yback+.20,zb),(xa-.12 if xa==x1 else xa,yback+.20,za)],[(0,1,2,3)],roof)
        sol=o.modifiers.new('Actual roof thickness','SOLIDIFY');sol.thickness=.095
    for yy in [yfront-.21,yback+.21]:line(name+' white bargeboard',[(x1-.14,yy,eave),(mid,yy,ridge+.03),(x2+.14,yy,eave)],.062,trim)
    if clapboard:
        for i in range(1,int(ridge/.105)):
            z=i*.105
            half=(x2-x1)/2 if z<=eave else (x2-x1)/2*max(0,1-(z-eave)/(ridge-eave))
            if half>.04:box(name+' individual clapboard',(mid,yfront-.018,z),(half*2,.04,.096),wall,.003)
    return (x1,x2,yfront,yback,eave,ridge)

def cottage():
    white=mat('cottage painted ivory trim',(.78,.79,.76),.68)
    siding=mat('cottage grey horizontal timber',(.48,.49,.46),.8,noise=.06)
    roof=mat('cottage charcoal asphalt shingles',(.13,.135,.13),.93,noise=.35)
    glass=mat('cottage shadowed glass',(.018,.028,.023),.19,.2)
    porch=mat('weathered porch timber',(.23,.21,.17),.87,noise=.2,wood=True)
    gabled_shell('cottage main',-3.65,3.8,0,7.0,3.1,6.86,siding,roof,white,True)
    gabled_shell('cottage projecting left wing',-3.65,-.68,-1.6,3.5,2.61,4.50,siding,roof,white,True)
    # Porch is recessed under a real sloping roof, with open shadowed depth.
    box('cottage front porch deck',(1.56,-.83,.20),(4.9,1.95,.25),porch,.02)
    o=mesh('cottage lean-to porch roof',[(-.76,-1.88,2.65),(4.03,-1.88,2.65),(4.03,.08,3.15),(-.76,.08,3.15)],[(0,1,2,3)],roof)
    sol=o.modifiers.new('Porch roof thickness','SOLIDIFY');sol.thickness=.095
    box('cottage porch horizontal fascia',(1.63,-1.91,2.62),(4.89,.12,.16),white,.012)
    for x in [-.70,1.55,3.81]:
        box('cottage square porch post',(x,-1.60,1.44),(.15,.15,2.48),white,.015)
        box('cottage post foot',(x,-1.60,.34),(.21,.21,.25),white,.008)
        box('cottage post capital',(x,-1.60,2.55),(.21,.21,.16),white,.008)
    for i in range(3):box('cottage porch step',(1.65,-1.91-i*.20,.16-i*.055),(4.5,.25,.14),porch,.012)
    arched_window(-2.16,-1.665,.86,1.40,1.86,glass,white,white)
    rectangular_window(.20,-.08,3.43,1.08,1.10,glass,white,2,4)
    rectangular_window(.15,-.085,.47,.68,1.81,glass,white,2,5)
    box('cottage front door painted panel',(.15,-.09,.53),(.68,.10,.20),white)
    uv_sphere('cottage door handle',(.39,-.17,1.22),(.025,.025,.025),roof)
    for x in [-3.65,-.68]:box('cottage front wing corner trim',(x,-1.67,1.34),(.08,.10,2.60),white)
    return {'height':6.86,'width':7.68,'front_y':-1.6,'authored':'cottage clapboards, two actual gable roofs, arched fanlight and open three-post porch'}

def iron_railing(x1,x2,y,z,height,material):
    for zz in [z,z+height]:line('wrought iron rail',[(x1,y,zz),(x2,y,zz)],.018,material)
    n=max(1,int((x2-x1)/.30))
    for i in range(n+1):
        x=x1+i*(x2-x1)/n;line('wrought iron vertical',[(x,y,z),(x,y,z+height)],.013,material)
        if i<n:
            cx=x+(x2-x1)/n/2
            for sign in [-1,1]:
                pts=[]
                for j in range(25):
                    t=j/24*math.pi*2.2;rr=.095*(1-j/40)
                    pts.append((cx+sign*rr*math.cos(t),y,z+height/2+.15*math.sin(t)))
                line('wrought iron small curled scroll',pts,.009,material)

def mansion():
    # The source-asset candidate is selected explicitly for an actual F45
    # comparison. The current clean reused facade remains a separate option.
    if bpy.context.scene.get('v2_mansion_variant','clean_reuse')=='licensed':
        return imported_mansion()
    white=mat('mansion warm white limestone',(.70,.69,.66),.78,noise=.035)
    shadow=mat('mansion recessed stone joints',(.48,.48,.45),.9)
    plinth=mat('mansion pale stone foundation',(.47,.47,.43),.86,noise=.20)
    roof=mat('mansion grey slate mansard',(.18,.19,.185),.90,noise=.26)
    slate_joint=mat('mansion muted grey slate course edges',(.19,.20,.19),.93,noise=.08)
    black=mat('mansion black iron',(.018,.022,.022),.45,.55)
    glass=mat('mansion blue black glazing',(.055,.082,.096),.17,.2)
    # Side wings sit behind the central three-bay projecting classical portico.
    box('mansion central wall',(0,3.2,4.75),(6.1,7.1,7.4),white)
    for x in [-5,5]:box('mansion side wing',(x,4.0,4.75),(4.0,7.4,7.4),white)
    box('mansion raised stone plinth',(0,3.2,.72),(14.6,8.0,1.44),plinth,.03)
    # Remove the rejected dark-jointed ashlar overlay. The continuous source
    # plinth is retained, with no fabricated staircase added to chase a detail.
    for z in [1.5,4.65,4.84,8.2,8.43]:box('mansion layered classical cornice',(0,-.55,z),(14.5,.60,.15 if z!=4.84 else .09),white,.02)
    for side in [-1,1]:
        for z in [2.1,2.6,3.1,3.6,4.1,5.3,5.85,6.40,6.95,7.5]:
            box('mansion coursed side facade',(side*5,.245,z),(4.0,.035,.018),shadow)
    for x in [-2,0,2]:
        arched_window(x,-.39,1.55,1.48,2.75,glass,white,black,classical=True)
        arched_window(x,-.39,5.05,1.48,2.65,glass,white,black,True,True)
    for x in [-5.15,5.15]:
        rectangular_window(x,.23,1.6,1.15,2.60,glass,white,2,5)
        rectangular_window(x,.23,5.05,1.15,2.30,glass,white,2,4)
        box('mansion wing window head',(x,.12,7.52),(1.65,.28,.18),white,.025)
    for x in [-3.10,-1.0,1.0,3.10]:
        box('mansion ground-floor pilaster',(x,-.55,2.92),(.30,.32,2.83),white,.015)
        for z in [1.60,4.40]:box('mansion pilaster capital',(x,-.60,z),(.48,.42,.18),white,.025)
        round_column('mansion upper column',x,-.55,5.0,2.82,.14,white,True)
    for x in [-7.0,-3.1,3.1,7.0]:
        for z in [1.6,4.85,8.08]:box('mansion side pilaster capital',(x,-.0,z),(.48,.50,.20),white,.02)
        box('mansion outer pilaster',(x,.12,4.8),(.32,.28,6.4),white,.01)
    # Continuous visible stone railing at the ground porch; black ornament above.
    for a,b in [(-6.9,-3.3),(-3,-.25),(.25,3.05)]:balustrade(a,b,-1.03,1.55,.68,white,.25)
    iron_railing(-3.2,3.2,-1.10,4.95,.72,black)
    for x in [-3.3,-1.65,1.65,3.3]:
        box('mansion balcony stone pier',(x,-1.10,5.28),(.35,.35,.88),white,.018)
        box('mansion balcony pier cap',(x,-1.10,5.72),(.43,.44,.12),white,.02)
    for a,b in [(-7,-3.4),(3.4,7)]:balustrade(a,b,-.35,8.40,.64,white,.23)
    # Curved pediment and relief scrollwork over the central upper arches.
    top=[(-3.35,-.57,8.38)]+[(x,-.57,8.38+1.05*(1-(x/3.35)**2))for x in [-3.35+i*6.7/40 for i in range(41)]]+[(3.35,-.57,8.38)]
    mesh('mansion filled curved pediment',top,[tuple(range(len(top)))],white)
    line('mansion curved pediment carved border',top[1:-1],.075,white)
    line('mansion curved pediment inset',[(x,-.65,z-.16)for x,_,z in top[2:-2]],.025,shadow)
    for sign in [-1,1]:
        for j in range(3):
            pts=[]
            for i in range(40):
                t=i/39*math.pi*2.3;r=.25*(1-i/55)
                pts.append((sign*(.48+j*.6+r*math.cos(t)),-.70,8.70-.11*j+r*math.sin(t)))
            line('mansion pediment relief foliage',pts,.045,white)
    uv_sphere('mansion pediment central carved shield',(0,-.71,8.95),(.26,.12,.30),white)
    # Actual hipped mansard roof with front/side slope, small dormer and crest.
    outer=[(-7.25,.0,8.65),(7.25,.0,8.65),(7.25,8.0,8.65),(-7.25,8.0,8.65)]
    inner=[(-6.25,1.6,10.55),(6.25,1.6,10.55),(6.25,6.4,10.55),(-6.25,6.4,10.55)]
    for i in range(4):j=(i+1)%4;mesh('mansion mansard roof face',[outer[i],outer[j],inner[j],inner[i]],[(0,1,2,3)],roof)
    mesh('mansion roof flat top',inner,[(0,1,2,3)],roof)
    # Slate courses are individually modelled thin boundaries over the slope.
    for k in range(12):
        t=k/12;line('mansion slate horizontal course',[(-7.25+t,1.6*t,8.65+1.9*t),(7.25-t,1.6*t,8.65+1.9*t)],.010,slate_joint)
        for i in range(26):
            x=-6.9+(i+.5*(k%2))*.54
            line('mansion slate tile joint',[(x,1.6*t-.008,8.65+1.9*t),(x,1.6*(t+1/12)-.008,8.65+1.9*(t+1/12))],.005,slate_joint)
    iron_railing(-6.28,6.28,1.58,10.56,.40,black)
    for x in [-6.3,-4.5,4.5,6.3]:
        box('mansion ridge ornament base',(x,1.58,10.57),(.26,.28,.22),white,.01)
        uv_sphere('mansion ridge urn',(x,1.58,10.85),(.11,.11,.18),black)
        line('mansion ridge slender spire',[(x,1.58,10.87),(x,1.58,11.24)],.015,black)
    # Distinct left oval dormer, not a repeated modern rectangle.
    box('mansion oval dormer white body',(-5.25,.72,9.22),(1.28,.38,1.35),white,.12)
    oval=[(-5.25+math.cos(t)*.36,.48,9.30+math.sin(t)*.49)for t in [i*2*math.pi/48 for i in range(48)]]
    mesh('mansion oval dormer glazing',oval,[tuple(range(len(oval)))],glass);line('mansion oval dormer moulding',oval,.055,white,True)
    line('mansion dormer arched crown',[(-6.0,.40,9.89),(-5.85,.40,10.10),(-5.25,.40,10.26),(-4.65,.40,10.10),(-4.5,.40,9.89)],.09,white)
    for x in [-5.25]:line('mansion dormer cross',[(x,.42,8.85),(x,.42,9.75)],.018,black)
    return {'height':11.24,'width':14.5,'front_y':-.55,'authored':'Reused classical facade cleaned per F45 user decision: no added white stair or ashlar grid','variant':'clean_reuse'}

def imported_mansion():
    """Full existing CC0 house, optional warm-white wall colour correction."""
    from street_v3 import source_house
    root,objects=source_house('mansion',(0,5.56,0),11.24,background=False)
    tag(root,False)
    mats=set()
    for ob in objects:
        tag(ob,False)
        if ob.type=='MESH':mats.update(m for m in ob.data.materials if m)
    # The original body texture contains both yellow plaster and slate. A
    # yellow-only shader mask neutralizes plaster without repainting the roof.
    for m in mats:
        if not m.use_nodes or 'body_pbr' not in m.name:continue
        n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
        if not p or not p.inputs['Base Color'].is_linked:continue
        source=p.inputs['Base Color'].links[0].from_socket
        rgb=n.new('ShaderNodeSeparateColor');rgb.mode='RGB';l.new(source,rgb.inputs['Color'])
        difference=n.new('ShaderNodeMath');difference.operation='SUBTRACT';l.new(rgb.outputs['Red'],difference.inputs[0]);l.new(rgb.outputs['Blue'],difference.inputs[1])
        mask=n.new('ShaderNodeMapRange');mask.inputs['From Min'].default_value=.055;mask.inputs['From Max'].default_value=.16;mask.clamp=True;l.new(difference.outputs[0],mask.inputs['Value'])
        neutral=n.new('ShaderNodeHueSaturation');neutral.inputs['Saturation'].default_value=.04;neutral.inputs['Value'].default_value=1.20;l.new(source,neutral.inputs['Color'])
        mix=n.new('ShaderNodeMixRGB');l.new(mask.outputs['Result'],mix.inputs[0]);l.new(source,mix.inputs[1]);l.new(neutral.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],p.inputs['Base Color'])
        m['derivation']='Original source texture retained; yellow plaster-only saturation/value correction. Full original model geometry, staircase and roof preserved.'
    root['mansion_candidate']='Imported source house; must compare F45 before selecting over clean reused facade.'
    return {'height':11.24,'width':12.77,'front_y':-.55,'authored':False,'variant':'licensed','source_asset':'mansion','source_url':'https://grab3d.com/models/buildings/mansion/'}

def modern():
    white=mat('modern warm white render',(.38,.39,.38),.82,noise=.025)
    glass=mat('modern reflective grey glass',(.13,.16,.17),.13,.25)
    glass.node_tree.nodes.get('Principled BSDF').inputs['Transmission Weight'].default_value=.55
    black=mat('modern slender black frames',(.012,.015,.016),.42,.6)
    wood=mat('modern red cedar cladding',(.25,.105,.055),.73,noise=.15,wood=True)
    curtain=mat('modern neutral linen curtains',(.23,.25,.25),.94)
    recess=mat('modern interior deep shade',(.028,.031,.031),.92)
    left,right=-8.25,2.50;top=7.4;split=3.35;depth=5.0
    # Upper left frame/cantilever is mostly solid on the left and open at right.
    # Forward 2.5cm prevents the overlapping beam/panel faces from coplanar
    # shadow artefacts; it is a continuous white face in the source shot.
    box('modern upper left broad solid panel',(-6.075,.115,5.375),(4.35,.28,4.05),white,.018)
    mesh('modern slanted white inner reveal',[(-3.90,0,3.35),(-2.75,.70,3.35),(-2.75,.70,7.12),(-3.90,0,7.12)],[(0,1,2,3)],white)
    box('modern continuous roof',( (left+right)/2,depth/2,top-.31),(right-left,depth,.62),white,.018)
    box('modern upper horizontal balcony slab',((left+right)/2,depth/2,split),(right-left,depth,.60),white,.015)
    box('modern far wall',((left+right)/2,depth,5.2),(right-left,.24,4.4),white)
    box('modern upper right return',(right-.10,depth/2,5.35),(.20,depth,4.0),white)
    # The observed lower side belongs to a continuous enclosed house. The
    # previous candidate omitted this entire return, exposing sky through the
    # ground floor between the front cantilever and receding right wing.
    box('modern ground floor right structural return',(right-.10,3.0,1.67),(.20,4.0,3.34),white,.012)
    box('modern ground floor rear connecting wall',((left+right)/2,depth,1.67),(right-left,.24,3.34),white)
    box('modern recessed upper interior',(-.20,1.8,5.10),(4.25,.12,3.8),recess)
    for x in [-2.65,1.45]:
        box('modern upper glazing panel',(x/2-.35,.70,5.18),(2.05,.035,3.36),glass)
    for x in [-2.75,-.70,1.36]:box('modern upper curtain mullion',(x,.64,5.15),(.055,.07,3.38),black)
    for x in [-2.66+i*.12 for i in range(35)]:box('modern curtain fine folds',(x,1.10,5.05),(.020,.045,3.35),curtain)
    for x in [-2.75,-.95,.85,2.3]:box('modern balcony glass joint',(x,-.035,4.02),(.015,.04,1.15),black)
    box('modern balcony lightly tinted glass',(-.23,-.02,4.03),(5.10,.025,1.15),glass)
    # Lower timber panel is recessed under the strong upper cantilever.
    box('modern lower cedar panel',(-5.00,1.05,1.68),(3.00,.22,3.20),wood,.01)
    for z in [.22+i*.18 for i in range(17)]:box('modern cedar horizontal board joint',(-5.00,.927,z),(3.00,.01,.012),black)
    box('modern ground floor dark interior',(-.50,2.0,1.75),(5.05,.12,3.15),recess)
    for a,b in [(-3.5,-1.6),(-1.6,.4),(.4,2.3)]:
        box('modern lower large glass',((a+b)/2,1.03,1.75),(b-a,.035,3.1),glass)
    for x in [-3.5,-1.6,.4,2.3]:box('modern ground mullion',(x,.98,1.74),(.045,.075,3.16),black)
    for x in [-3.45+i*.095 for i in range(60)]:
        if not -.6<x<.3:box('modern ground curtain vertical fold',(x,1.25,1.74),(.016,.045,3.12),curtain)
    box('modern lower floor edge',(-1.95,2.95,.10),(9.1,4.0,.20),white,.012)
    # Receding side has tall, thin windows in the concrete returns.
    for yy in [1.3,3.2,4.45]:
        box('modern tall side glass',(right+.009,yy,5.30),(.025,.85,3.40),glass)
        for y in [yy-.45,yy+.45]:box('modern tall side black jamb',(right+.035,y,5.30),(.045,.035,3.45),black)
        box('modern lower side glazing',(right+.009,yy,1.72),(.025,.85,2.98),glass)
        for y in [yy-.45,yy+.45]:box('modern lower side black jamb',(right+.035,y,1.72),(.045,.035,3.04),black)
    # Right narrower wing has full-height cedar at the outside edge.
    wx1,wx2,fy=2.5,6.8,4.8
    box('modern right wing roof',((wx1+wx2)/2,fy+1.75,6.45),(wx2-wx1,3.5,.28),white,.015)
    box('modern right wing floor division',((wx1+wx2)/2,fy+1.75,3.08),(wx2-wx1,3.5,.28),white,.015)
    box('modern right wing rear enclosure',((wx1+wx2)/2,fy+3.5,3.08),(wx2-wx1,.20,6.16),white)
    box('modern right wing outside return',(wx2-.08,fy+1.75,3.08),(.16,3.5,6.16),white)
    box('modern right edge cedar',(6.08,fy+.03,3.08),(1.44,.16,6.0),wood,.012)
    for z in [.2+i*.19 for i in range(31)]:box('modern right wood board seam',(6.08,fy-.06,z),(1.44,.018,.011),black)
    for z,h in [(1.55,2.85),(4.55,2.85)]:
        box('modern right wing glazing',(3.98,fy-.03,z),(2.70,.035,h),glass)
        for x in [2.62,3.98,5.33]:box('modern right wing frame',(x,fy-.07,z),(.045,.065,h),black)
    return {'height':7.4,'width':15.05,'front_y':0,'authored':'two original cantilevered white volumes, true recessed balcony, cedar panels, dark glass, curtain folds and narrow side lights'}

def tree(path,location,height,name):
    before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(path));new=[o for o in bpy.data.objects if o not in before]
    root=bpy.data.objects.new('EX3 licensed '+name,None);bpy.context.collection.objects.link(root);tag(root,False)
    meshes=[o for o in new if o.type=='MESH'];points=[o.matrix_world@Vector(c)for o in meshes for c in o.bound_box]
    lo=min(p.z for p in points);hi=max(p.z for p in points);factor=height/(hi-lo)
    for o in new:
        o['source_asset']=name;o['asset_license']='CC0-1.0';o['source_file']=str(path.relative_to(PROJECT));o['foundation_module']=_TAG
        if o.parent not in new:o.parent=root
    root.scale=(factor,)*3;root.location=(location[0],location[1],location[2]-lo*factor)
    return root

def context(frame):
    from materials.materials import photographic_material,macro_surface_variation
    sidewalk=photographic_material('concrete_floor_02','EX3 measured foreground concrete',3.0,.92,.005,
                                   gray_range=(.13,.27),gray_input=(.04,.60))
    macro_surface_variation(sidewalk,.34,.82,(.77,.96))
    asphalt=photographic_material('concrete_floor_02','EX3 photographed road aggregate',.9,.94,.004,
                                  gray_range=(.018,.070))
    grass=mat('small trimmed grey green lawns',(.27,.32,.23),.97,noise=.17)
    curb=mat('street red edge paint',(.27,.12,.115),.94)
    yellow=mat('road faded double yellow',(.54,.44,.14),.90)
    # Context is diagnostic only; root owns the shared final street module.
    box('diagnostic house ground plot',(0,5,-.06),(35,20,.12),grass)
    far,paint_near=(-6.5,-14.5) if frame==7 else ((-6.5,-15.5) if frame==45 else (-8.0,-21.0))
    # Near road/pavement edges were measured at native x800 as y1497/1571/1568
    # for frames7/45/80. Intersecting those rays with pavementZ.065 gives the
    # following Y positions under the existing house camera hypotheses.
    # This keeps the observed near pavement, unlike the overextended repair5.
    near={7:-15.62029019,45:-17.07720622,80:-19.64108283}[frame]
    box('diagnostic far sidewalk',(0,(far-2)/2,-.015),(70,abs(far+2),.14),sidewalk,.012)
    box('diagnostic street roadway',(0,(far+near)/2,-.11),(70,far-near,.14),asphalt)
    box('diagnostic near sidewalk',(0,near-11,-.02),(70,22,.17),sidewalk,.012)
    for x in range(-30,31,3):box('diagnostic concrete expansion joint',(x,near-11,.068),(.008,22,.003),asphalt)
    for i in range(1,12):box('diagnostic transverse pavement joint',(0,near-2.0*i,.068),(70,.006,.003),asphalt)
    center=far+(paint_near-far)*.54
    for y in [center-.085,center+.085]:box('diagnostic road double yellow',(0,y,-.033),(70,.055,.006),yellow)
    box('diagnostic far red curb',(0,far,.035),(70,.12,.17),curb,.01)
    for yy in [far-.17,far-.27]:box('diagnostic gutter seam',(0,yy,-.02),(70,.028,.02),sidewalk)
    # Front paths and low property fence vary per house, matching observed style.
    if frame in {7,45}:
        for x in [1.7,5.1]:box('cottage walkway',(x,-2.25,.055),(1.9,1.5,.025),sidewalk)
        fence=mat('cottage weathered timber fence',(.43,.44,.39),.97,noise=.22,wood=True)
        if frame==7:
            for x in list(range(-12,-4))+list(range(5,13)):
                for dx in [i*.12 for i in range(8)]:box('cottage side fence plank',(x+dx,2,1.0),(.10,.06,2),fence)
        else:
            # S03 retains one physical street while cottage becomes mansion.
            # Its first frames previously had no cottage context at all: a
            # lawn plane reached the sky to the right of the smaller house.
            # The drive is covered naturally by the landed mansion footprint;
            # the rear fence stays behind both houses, without keyed scenery.
            box('shared old side driveway',(5.1,2.8,.054),(1.9,9.3,.026),sidewalk,.012)
            for i in range(240):
                x=-14.5+i*.122
                box('shared rear property fence plank',(x,7.8,.86),(.112,.065,1.72),fence,.004)
            for x in range(-14,15,2):
                box('shared rear property fence post',(x,7.84,.91),(.105,.13,1.82),fence,.008)
    elif frame==80:
        fence=mat('modern low old timber fence',(.44,.42,.39),.96,noise=.22,wood=True)
        for i in range(45):box('modern right paling fence',(2.7+i*.12,-1.5,.65),(.095,.055,1.30),fence,.008)
        for x in [-4.4,-1.5,1.4]:box('modern broad garden paver',(x,-1.45,.06),(2.2,1.4,.025),sidewalk)
    from street_v3 import source_house,tune_foliage
    # The nearest tree occupies the far sidewalk's planted edge, not an
    # isolated grass plane beyond the frame. Its trunk and shadow tie the
    # road to the house plots; the two deeper layers provide real parallax.
    soil=mat('street tree planting soil',(.045,.040,.023),.99,noise=.25)
    box('right street tree planting cutout',(8.0,-3.2,.07),(1.35,1.55,.045),soil,.035)
    near_shadow_tree=(8.0,-21.5,10.2,'silver-birch') if frame in {7,45} else (-16,19,10.2,'silver-birch')
    middle_right=(7.8,9.6,10.0,'silver-birch') if frame in {7,45} else (11,9,10.0,'silver-birch')
    if frame in {7,45}:
        box('near pavement tree planting cutout',(8.0,-21.5,.07),(1.45,1.55,.045),soil,.035)
    for x,y,h,slug in [(8.0,-3.2,10.5,'silver-birch'),(-10,4,9,'plane-tree'),middle_right,(-7,16,10,'silver-birch'),near_shadow_tree,(17,19,9.4,'plane-tree')]:
        p=V2/'assets/decoded'/f'{slug}.glb'
        if p.exists():
            root=tree(p,(x,y,0),h,slug);root.rotation_euler.z=.31*x;tune_foliage(list(root.children_recursive))
    # Existing licensed houses replace arbitrary distant box facades. They
    # share a grounded plot, remain behind the main facade and are not rebuilt.
    backdrop=mat('distant desaturated city blocks',(.40,.44,.43),.9)
    box('continuous far house plots',(0,27,-.10),(100,65,.12),grass)
    right_house=(10.5,13.5,0) if frame in {7,45} else (16,12,0)
    right_height=6.0 if frame in {7,45} else 6.6
    for slug,loc,height,angle in [('red-cottage',(-13,9,0),5.5,.03),('modern-house',right_house,right_height,-.12),('red-cottage',(-24,28,0),6.2,.14)]:
        root,objects=source_house(slug,loc,height,angle);tag(root,False)
        for ob in objects:tag(ob,False)
    if frame==7:
        box('distant church tower',(-3,9,3.5),(.52,.6,7),backdrop)
        bpy.ops.mesh.primitive_cone_add(vertices=8,radius1=.38,radius2=.01,depth=2.5,location=(-3,9,7.75));o=bpy.context.object;o.name='EX3 distant church pointed spire';o.data.materials.append(backdrop);tag(o)
    if frame==45:
        pole=mat('foreground grey black lamp post',(.035,.039,.04),.48,.65)
        box('mansion foreground lamp post',(6.2,-17.6,2.5),(.075,.075,5.0),pole,.012)
        box('mansion foreground lamp plinth',(6.2,-17.6,.18),(.21,.21,.36),pole,.01)
        box('mansion foreground silver lamp head',(6.2,-17.6,4.96),(.12,.13,.42),sidewalk,.035)

def sky_inputs():
    base=HERE/'exterior_assets/sky'
    return {'hdr':base/'kloofendal_48d_partly_cloudy_puresky_2k.hdr',
            'camera_jpg':base/'kloofendal_48d_partly_cloudy_puresky_camera_4k.jpg',
            'manifest':base/'SKY_SOURCE_MANIFEST.json'}

def environment(rotation=2.2,lighting_strength=.85,camera_haze_mix=.65,add_sun=True,visible_glossy_sky=False):
    scene=bpy.context.scene;w=bpy.data.worlds.new('EX3 licensed cloudy daylight');w.use_nodes=True;scene.world=w
    sky=sky_inputs()['camera_jpg']
    if sky.exists():
        n=w.node_tree.nodes;l=w.node_tree.links;tex=n.new('ShaderNodeTexEnvironment');tex.image=bpy.data.images.load(str(sky),check_existing=True)
        tex['source_url']='https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky';tex['license']='CC0-1.0'
        tc=n.new('ShaderNodeTexCoord');mp=n.new('ShaderNodeMapping');mp.inputs['Rotation'].default_value[2]=rotation;l.new(tc.outputs['Generated'],mp.inputs['Vector']);l.new(mp.outputs[0],tex.inputs['Vector'])
        # Both branches are the same licensed original HDRI: camera uses its
        # supplied tonemapped asset; physical lighting uses original HDR values.
        haze=n.new('ShaderNodeMixRGB');haze.blend_type='MIX';haze.inputs[0].default_value=camera_haze_mix;haze.inputs[2].default_value=(.60,.71,.83,1);l.new(tex.outputs['Color'],haze.inputs[1]);l.new(haze.outputs[0],n['Background'].inputs['Color']);n['Background'].inputs['Strength'].default_value=1.0
        hdr=n.new('ShaderNodeTexEnvironment');hdr.image=bpy.data.images.load(str(sky.with_name('kloofendal_48d_partly_cloudy_puresky_2k.hdr')),check_existing=True);l.new(mp.outputs[0],hdr.inputs['Vector'])
        light=n.new('ShaderNodeBackground');light.inputs['Strength'].default_value=lighting_strength;l.new(hdr.outputs['Color'],light.inputs['Color'])
        path=n.new('ShaderNodeLightPath');mix=n.new('ShaderNodeMixShader')
        visible=path.outputs['Is Camera Ray']
        if visible_glossy_sky:
            # Direct glass and metal views previously saw the lighting HDR
            # while the camera saw its toned source JPG. Under Standard this
            # clipped finished windows/paint. Diffuse illumination still uses
            # original HDR; a diffuse translucent leaf is not included here.
            visible_node=n.new('ShaderNodeMath');visible_node.operation='MAXIMUM'
            l.new(path.outputs['Is Camera Ray'],visible_node.inputs[0]);l.new(path.outputs['Is Glossy Ray'],visible_node.inputs[1])
            visible=visible_node.outputs[0]
            w['visible_glossy_source']='Same licensed source sky tonemapped JPG; diffuse lighting retains original HDR.'
        l.new(visible,mix.inputs[0]);l.new(light.outputs[0],mix.inputs[1]);l.new(n['Background'].outputs[0],mix.inputs[2]);l.new(mix.outputs[0],n['World Output'].inputs[0])
    else:raise FileNotFoundError('New licensed bright sky must be prepared; no rejected old-sky fallback')
    if add_sun:
        d=bpy.data.lights.new('EX3 afternoon sun','SUN');d.energy=1.3;d.angle=.07;o=bpy.data.objects.new(d.name,d);scene.collection.objects.link(o);o.rotation_euler=Vector((4,5,-10)).to_track_quat('-Z','Y').to_euler();o['foundation_module']=_TAG
    return w

def representative_frame(frame):
    if 1<=frame<=11:return 7
    if 36<=frame<=53:return 45
    if 69<=frame<=85:return 80
    raise ValueError('Opening exterior module only owns S01/S03/S05')

def camera_parameters(frame):
    frame=representative_frame(frame)
    data=json.loads((HERE/'exteriors_evidence/OPENING_HOUSE_CAMERA_MEASUREMENTS.json').read_text())
    key={7:'S01_F007',45:'S03_F045',80:'S05_F080'}[frame]
    return dict(data['shots'][key]['manual_camera_revision'])

def camera(frame):
    key={7:'S01_F007',45:'S03_F045',80:'S05_F080'}[representative_frame(frame)];c=camera_parameters(frame)
    d=bpy.data.cameras.new('EX3 measured hypothesis camera '+key);o=bpy.data.objects.new(d.name,d);bpy.context.collection.objects.link(o);bpy.context.scene.camera=o
    o.location=c['position_m'];o.rotation_euler=(Vector(c['target_m'])-o.location).to_track_quat('-Z','Y').to_euler()
    d.sensor_fit='VERTICAL';d.sensor_height=36;d.lens=c['lens_mm'];d.clip_start=.05;d.clip_end=300;o['foundation_module']=_TAG
    return c

def build_opening_house(frame,include_context=True):
    global _ROOT
    _ROOT=bpy.data.objects.new('V2 opening house '+str(frame),None);bpy.context.collection.objects.link(_ROOT);_ROOT['foundation_module']=_TAG
    representative=representative_frame(frame);before=set(bpy.context.scene.objects)
    info={7:cottage,45:mansion,80:modern}[representative]()
    house_objects=[o for o in bpy.context.scene.objects if o not in before]
    for o in house_objects:o['exterior_role']='main_house'
    if include_context:context(representative)
    return {'root':_ROOT,'house':info,'frame':frame,'representative_frame':representative,
            'house_objects':house_objects,'camera_parameters':camera_parameters(frame),
            'shared_final_street_pending':True,'camera_motion_bake_pending':True}

def main():
    p=argparse.ArgumentParser();p.add_argument('--frames',default='7,45,80');p.add_argument('--output',required=True);p.add_argument('--width',type=int,default=540);p.add_argument('--samples',type=int,default=16);p.add_argument('--no-context',action='store_true')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
    frozen_source=Path(__file__).read_bytes();frozen_sha=hashlib.sha256(frozen_source).hexdigest()
    (out/'exteriors_v3.py').write_bytes(frozen_source)
    (out/'OPENING_HOUSE_CAMERA_MEASUREMENTS.json').write_bytes((HERE/'exteriors_evidence/OPENING_HOUSE_CAMERA_MEASUREMENTS.json').read_bytes())
    records=[]
    for f in map(int,a.frames.split(',')):
        bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.engine='CYCLES';profile=apply_cycles_profile(s,a.samples,True,threads=4)
        s.render.resolution_x=a.width;s.render.resolution_y=round(a.width*16/9);s.render.resolution_percentage=100;s.render.fps=24;s.frame_start=1;s.frame_end=599;s.frame_set(f)
        s.view_settings.view_transform='Standard';s.view_settings.look='Medium High Contrast';s.view_settings.exposure=0
        started=time.time();info=build_opening_house(f,not a.no_context);cam=camera(f);environment()
        s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.filepath=str(out/f'frame_{f:04d}.png')
        tx=bpy.data.texts.new('exteriors_v3.py');tx.write(frozen_source.decode());bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/f'OPENING_HOUSE_{f:04d}.blend'),compress=True)
        renderstart=time.time();bpy.ops.render.render(write_still=True)
        records.append({'frame':f,'image':s.render.filepath,'sha256':hashlib.sha256(Path(s.render.filepath).read_bytes()).hexdigest(),'build_seconds':renderstart-started,'render_seconds':time.time()-renderstart,'camera':cam,'house':info['house'],'objects':len(s.objects),'width':s.render.resolution_x,'height':s.render.resolution_y,'profile':profile})
        (out/'EXTERIOR_PROBE_RECEIPT.json').write_text(json.dumps({'status':'ACTUAL_BLENDER_DIAGNOSTICS_NOT_VISUAL_PASS','new_variant':'V2','source_sha256':frozen_sha,'reference_pixels_used_as_texture':False,'character_absent_by_scope':True,'shared_street_finalization_pending':True,'records':records},indent=2)+'\n')
        print('EXTERIOR_PROBE',json.dumps(records[-1]),flush=True)
if __name__=='__main__':main()
