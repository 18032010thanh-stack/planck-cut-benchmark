"""Hamburger: existing CC0 mesh, physical mesh sections, native Planck-series scene.
No reference frames/audio in output, no generated-image assets, no handmade burger.
The shared renderer's watermelon calibration is an internal coordinate/timing
basis only; BurgerTimeline, ingredient materials, macro cuts and HUD are new.
"""
import argparse, collections, hashlib, json, math, os, sys, time
from pathlib import Path
import bpy,bmesh
from mathutils import Vector, Matrix
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'production'))
import render as base
from common import empty,mat,cube,look_at
from hud import HUD
from label_timing import label_state
from micro_assets import _cube
# Physical width and topology measured from the actual CC0 GLB fetched in
# GitHub run49237118418, artifact16727783673. This episode is ORIGINAL;
# the two provided fruit films are the only style references.
ASSET_SHA='fd987a15ade432d05c07dc54c5861cc0b70fdbae14b13415633b491b86a25555'
LAST_BUN_ASSET_CUT=12
WIDTH=.134
END=339
FRAMES=3224
FINAL_GEOMETRY=2859
FINAL_START=48.133333
AXES=(1,0,2)
def ease(x):
    x=max(0.,min(1.,x));return x*x*(3-2*x)
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def size_label(n):
    x=WIDTH/2**(min(END,int(n))//3)
    for limit,mul,unit in [(1e-2,100,'cm'),(1e-3,1e3,'mm'),(1e-6,1e6,'µm'),(1e-9,1e9,'nm'),(1e-12,1e12,'pm'),(1e-15,1e15,'fm')]:
        if x>=limit:
            v=x*mul;return (f'{v:.0f}' if v>=100 else f'{v:.1f}' if v>=10 else f'{v:.2f}')+' '+unit
    e=math.floor(math.log10(x));sup=str(e).translate(str.maketrans('-0123456789','⁻⁰¹²³⁴⁵⁶⁷⁸⁹'))
    return f'{x/10**e:.2f} × 10{sup} m'
# The first object is the imported whole burger. After XYZ cuts choose bread
# from the top bun. Food microscopy is an explanatory model, not microscopy data.
LABELS=[
 (0,'A HAMBURGER','fruit','#ffce79'),
 (9,'INSIDE THE BUN','tissue','#ffcc82'),
 (18,'AIR POCKETS','tissue','#ffdc9c'),
 (27,'BREAD MATRIX','cells','#f0d6aa'),
 (36,'STARCH GRANULES','cell_wall','#f4e0b1'),
 (39,'INSIDE A GRANULE','cell_wall','#e7d8ac'),
 (54,'STARCH STRUCTURE','cell_wall','#cce7d7'),
 (63,'STARCH POLYMERS','cellulose','#a5ffe4'),
 (75,'CHAINS OF GLUCOSE','chains_transition','#89eaf6'),
 (81,'GLUCOSE MOLECULES','molecules','#69c9ff'),
 (93,'ONE CARBON ATOM','atom','#83acff'),
 (108,'MOSTLY EMPTY SPACE','empty','#a8a1ff'),
 (135,'THE NUCLEUS','nucleus','#ffb957'),
 (141,'ONE PROTON','quarks','#ff8b54'),
 (144,'QUARKS AND GLUONS','quarks','#ff83cf'),
 (159,'ZOOMING INTO A QUARK','quark_zoom','#e18bf7'),
 (189,"UNKNOWN AT THIS SCALE",'unknown','#c9bcff'),
 (303,'QUANTUM FOAM?','planck','#ffdd65')]
def display_entry(count):
    return next(r for r in reversed(LABELS) if count>=r[0])
class BurgerTimeline(base.Timeline):
    def __init__(self):
        super().__init__('watermelon')
        self.steps=[x for x in self.steps if x['count']<=END]
        self.endcount=END;self.final_geometry_frame=FINAL_GEOMETRY
        self.final_start=FINAL_START
    def state(self,frame):
        # Keep all source timing keys through count339. The final three
        # watermelon-only cuts are removed, not hidden behind the counter.
        import bisect
        starts=[x['frame'] for x in self.steps]
        i=max(0,bisect.bisect_right(starts,frame)-1)
        c=self.steps[i]['count'];start=starts[i]
        end=starts[i+1] if i+1<len(starts) else FINAL_GEOMETRY
        p=max(0.,min(1.,(frame-start)/max(1,end-start)))
        entry=display_entry(c)
        # Shared reference geometry's calibrated 135->140 nucleus/proton
        # transition is still evaluated from the same original cut clock.
        if 136<=c<=140:
            entry=(entry[0],entry[1],'proton',entry[3])
        if frame>=FINAL_GEOMETRY:entry=(303,'QUANTUM FOAM?','planck','#ffdd65')
        return c,p,entry
class BurgerHUD(HUD):
    def update(self,t,count,label,size,color='#ffce79',film='watermelon',final_start=FINAL_START):
        frame=round(t*60);count=min(END,count);final=frame>=round(FINAL_START*60)
        measured=label_state('watermelon',min(FRAMES-1,frame))
        title=display_entry(count)[1];col=display_entry(count)[3]
        self.texts['size']['weight']=700
        self.texts['label']['y']=1397
        self.set('counter',str(count),visible=not final)
        self.set('cuts',col=col,visible=not final)
        self.set('label',title,visible=not final)
        self.set('size',size_label(count),col=col,visible=not final)
        self.set('size_word',visible=not final)
        self.set('question',opacity=measured['question_opacity'])
        self.set('question2',opacity=measured['question_opacity'])
        self.set('watermark',visible=False)
        texts={'final_title':'THE PLANCK LENGTH','final_scale':'1.6 × 10⁻³⁵ m',
               'final_explain':'A theoretical scale of quantum gravity',
               'final_count':str(END)+' CUTS','final_no':'An illustration, not a physical knife cut'}
        for key,alpha in measured['outro'].items():
            self.set(key,texts[key],opacity=alpha)
        self.panel.hide_render=True

def node(m,kind,name):
    n=m.node_tree.nodes.new(kind);n.name=n.label=name;return n
def connect(m,a,b):m.node_tree.links.new(a,b)
def ramp(m,signal,stops,name):
    n=node(m,'ShaderNodeValToRGB',name);r=n.color_ramp
    r.elements.remove(r.elements[1]);r.elements[0].position=stops[0][0];r.elements[0].color=(*stops[0][1],1)
    for x,c in stops[1:]:r.elements.new(x).color=(*c,1)
    r.interpolation='EASE';connect(m,signal,n.inputs[0]);return n.outputs[0]
def nmath(m,op,a,b):
    n=node(m,'ShaderNodeMath','BURGER_'+op);n.operation=op
    for i,v in enumerate((a,b)):
        if isinstance(v,(int,float)):n.inputs[i].default_value=v
        else:connect(m,v,n.inputs[i])
    return n.outputs[0]
def texture(m,kind,coord,scale,name):
    n=node(m,kind,name);n.inputs['Scale'].default_value=scale;connect(m,coord,n.inputs['Vector']);return n
def vector_node(m,op,a,b,name):
    n=node(m,'ShaderNodeVectorMath',name);n.operation=op
    for i,v in enumerate((a,b)):
        if isinstance(v,(tuple,list)):n.inputs[i].default_value=v
        elif isinstance(v,(int,float)):
            n.inputs['Scale' if op=='SCALE' and i==1 else i].default_value=v
        else:connect(m,v,n.inputs['Scale' if op=='SCALE' and i==1 else i])
    return n.outputs['Vector']
def mix_color(m,a,b,weight,name):
    n=node(m,'ShaderNodeMixRGB',name);n.blend_type='MIX'
    connect(m,weight,n.inputs[0]);connect(m,a,n.inputs[1]);connect(m,b,n.inputs[2])
    return n.outputs[0]
def crumb_hierarchy(m,kind,coord,extent,p):
    """Stable 3-D hierarchical section field.
    The actual first eight rendered PNGs showed uniform circular sponge-like
    holes and blank millimetre/micrometre cubes. Use irregular warped pore
    geometry fields, finer nested grain at increasing magnification, and an
    independent ellipsoidal starch-granule palette. This is still a native
    material illustration, not a measured micro-CT scan.
    """
    if kind=='bread':
        freqs=(19.,145.,1100.,8200.)
        stops=[(.06,(.055,.027,.012)),(.16,(.083,.043,.018)),(.23,(.18,.091,.036)),(.29,(.40,.245,.111)),(.36,(.61,.40,.20)),(.52,(.55,.35,.16)),(.90,(.62,.43,.22))]
        grain=(.72,.67,.59)
        p.inputs['Roughness'].default_value=.78
    elif kind=='matrix':
        freqs=(1100.,8200.,62000.,480000.)
        stops=[(.10,(.32,.20,.095)),(.25,(.48,.35,.18)),(.39,(.62,.49,.28)),(.60,(.34,.24,.115)),(.88,(.22,.145,.066))]
        grain=(.72,.73,.67)
        p.inputs['Roughness'].default_value=.64
    else:
        freqs=(7500.,56000.,420000.,3200000.,24000000.)
        stops=[(.05,(.52,.43,.25)),(.22,(.49,.40,.23)),(.32,(.43,.34,.19)),(.38,(.30,.23,.12)),(.43,(.16,.12,.065)),(.52,(.23,.17,.09)),(.90,(.26,.20,.105))]
        grain=(.78,.79,.72)
        p.inputs['Roughness'].default_value=.53
    p.inputs['Specular IOR Level'].default_value=.16 if kind=='starch' else .24
    if kind=='starch':p.inputs['Roughness'].default_value=.65
    # Warped anisotropic domains break the regular concentric round dots.
    # All frequencies sample one inherited rest-space point, never a
    # stretched Generated bbox of the currently retained half.
    pigment=relief=None
    for i,freq in enumerate(freqs):
        f=vector_node(m,'SCALE',coord,freq,'REST_FIELD_%d'%i)
        warp=texture(m,'ShaderNodeTexNoise',f,1.65,'IRREGULAR_DOMAIN_%d'%i)
        warp.inputs['Detail'].default_value=2.8
        warp.inputs['Roughness'].default_value=.68
        centered=vector_node(m,'SUBTRACT',warp.outputs['Color'],(.5,.5,.5),'CENTER_WARP_%d'%i)
        offset=vector_node(m,'SCALE',centered,.95 if kind=='bread' else .43,'DOMAIN_WARP_%d'%i)
        f=vector_node(m,'ADD',f,offset,'WARPED_SECTION_%d'%i)
        if kind=='starch':
            f=vector_node(m,'MULTIPLY',f,(1.5,.92,.68),'ELLIPSOID_GRANULE_%d'%i)
        vor=texture(m,'ShaderNodeTexVoronoi',f,1.,'SECTION_F1_%d'%i)
        vor.voronoi_dimensions='3D';vor.feature='F1';vor.distance='EUCLIDEAN'
        grain_noise=texture(m,'ShaderNodeTexNoise',f,5.4,'FINE_CRUMB_%d'%i)
        grain_noise.inputs['Detail'].default_value=3.2
        grain_noise.inputs['Roughness'].default_value=.7
        bias=nmath(m,'SUBTRACT',grain_noise.outputs['Fac'],.5)
        q=nmath(m,'ADD',vor.outputs['Distance'],nmath(m,'MULTIPLY',bias,.09 if kind=='bread' else .075))
        col=ramp(m,q,stops,'SECTION_COLOR_%d'%i)
        fine=ramp(m,grain_noise.outputs['Fac'],[(.12,grain),(.85,(1.,1.,1.))],'SECTION_WALL_GRAIN_%d'%i)
        blend=node(m,'ShaderNodeMixRGB','NATIVE_WALL_GRAIN_%d'%i);blend.blend_type='MULTIPLY';blend.inputs[0].default_value=.45
        connect(m,col,blend.inputs[1]);connect(m,fine,blend.inputs[2]);col=blend.outputs[0]
        # Dark pore interiors need a distinct recessed surface and crisp walls.
        # Use a bounded cavity shoulder instead of a broad distance ramp;
        # grain is weighted to the bread walls, not painted into the void.
        # This changes native shading only, not the licensed macro mesh.
        if kind=='bread':
            shoulder=nmath(m,'MINIMUM',1.,nmath(m,'MAXIMUM',0.,nmath(m,'DIVIDE',nmath(m,'SUBTRACT',q,.13),.23)))
            relief_grain=nmath(m,'MULTIPLY',shoulder,nmath(m,'MULTIPLY',grain_noise.outputs['Fac'],.22))
            height=nmath(m,'ADD',shoulder,relief_grain)
        elif kind=='starch':
            shoulder=nmath(m,'MINIMUM',1.,nmath(m,'MAXIMUM',0.,nmath(m,'DIVIDE',nmath(m,'SUBTRACT',.45,q),.16)))
            height=nmath(m,'ADD',shoulder,nmath(m,'MULTIPLY',grain_noise.outputs['Fac'],.07))
        else:
            height=nmath(m,'ADD',q,nmath(m,'MULTIPLY',grain_noise.outputs['Fac'],.12))
        if i==0:pigment=col;relief=height
        else:
            # Fade in smaller-scale structure when the preceding pore field
            # grows larger than a few cells in the visible material region.
            # Extent is baked into each retained/discarded owner, so history
            # keeps its own material state across shards.
            spans=nmath(m,'MULTIPLY',extent,freqs[i-1])
            weight=nmath(m,'SUBTRACT',1.,nmath(m,'MINIMUM',1.,nmath(m,'MAXIMUM',0.,nmath(m,'DIVIDE',nmath(m,'SUBTRACT',spans,1.4),3.8))))
            pigment=mix_color(m,pigment,col,weight,'NESTED_SECTION_COLOR_%d'%i)
            relief=nmath(m,'ADD',nmath(m,'MULTIPLY',relief,nmath(m,'SUBTRACT',1.,weight)),nmath(m,'MULTIPLY',height,weight))
    connect(m,pigment,p.inputs['Base Color'])
    bump=node(m,'ShaderNodeBump','NESTED_NATIVE_CUT_RELIEF')
    bump.inputs['Strength'].default_value=.74 if kind=='bread' else .40
    bump.inputs['Distance'].default_value=.026 if kind=='bread' else .010
    connect(m,relief,bump.inputs['Height']);connect(m,bump.outputs['Normal'],p.inputs['Normal'])
    m['burger_section_material']=kind;m['hierarchical_rest_domain']=True
    return m

def crumb_material(name,kind,absolute=False):
    # Physical cross-section material only. Do not replace the imported
    # exterior PBR textures with a procedural hamburger model.
    colors={
      'bread':((.10,.042,.012),(.38,.20,.074),(.80,.60,.32),.71),
      'matrix':((.055,.034,.017),(.37,.29,.15),(.73,.61,.36),.55),
      'starch':((.13,.11,.065),(.38,.35,.22),(.77,.71,.52),.44),
      'patty':((.029,.009,.004),(.19,.064,.022),(.36,.15,.065),.64),
      'cheese':((.44,.13,.012),(.86,.40,.035),(.96,.65,.13),.35),
      'tomato':((.22,.008,.004),(.57,.023,.012),(.92,.16,.055),.31),
      'lettuce':((.045,.10,.012),(.19,.38,.055),(.49,.62,.16),.46),
      'onion':((.18,.047,.12),(.60,.38,.47),(.84,.72,.64),.46),
      'seed':((.23,.11,.04),(.55,.35,.14),(.83,.66,.40),.6)}
    dark,mid,pale,rough=colors[kind]
    m=mat(name,(*mid,1),rough,0)
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Specular IOR Level'].default_value=.30
    if kind in ('tomato','cheese','lettuce'):
        p.inputs['Subsurface Weight'].default_value=.08
        p.inputs['Coat Weight'].default_value=.09
    # Use the same rest-space domain on the actual imported bread caps
    # and subsequent microscopic cuts. This is a 3D procedural surface
    # field, not a claim of measured microscopy or boolean air cavities.
    if absolute or kind=='bread':
        tc=node(m,'ShaderNodeAttribute','BREAD_PHYSICAL_DOMAIN')
        tc.attribute_name='burger_domain_position';coord=tc.outputs['Vector']
        ext=node(m,'ShaderNodeAttribute','BREAD_PHYSICAL_EXTENT')
        ext.attribute_name='burger_domain_extent'
        return crumb_hierarchy(m,kind,coord,ext.outputs['Fac'],p)
    else:
        tc=node(m,'ShaderNodeTexCoord','IMPORTED_CUT_COORDINATES');coord=tc.outputs['Generated']
    scale=({'bread':32.,'matrix':700.,'starch':3500.}[kind] if absolute or kind=='bread' else 11.)
    noise=texture(m,'ShaderNodeTexNoise',coord,scale*2.2,'ORGANIC_GRAIN')
    noise.inputs['Detail'].default_value=3.0;noise.inputs['Roughness'].default_value=.65
    vor=texture(m,'ShaderNodeTexVoronoi',coord,scale,'NATIVE_POROUS_STRUCTURE')
    vor.voronoi_dimensions='3D';vor.feature='F1';vor.distance='EUCLIDEAN'
    q=nmath(m,'ADD',vor.outputs['Distance'],nmath(m,'MULTIPLY',noise.outputs['Fac'],.17))
    if kind=='bread':
        stops=[(.12,dark),(.28,dark),(.40,mid),(.56,pale),(.83,mid)]
    elif kind=='matrix':
        stops=[(.12,pale),(.28,pale),(.39,mid),(.52,dark),(.83,mid)]
    elif kind=='starch':
        stops=[(.04,pale),(.23,mid),(.34,pale),(.43,dark),(.54,mid),(.8,pale)]
    else:
        stops=[(.12,dark),(.31,mid),(.55,pale),(.8,mid)]
    pigment=ramp(m,q,stops,'MATERIAL_SECTION_PALETTE')
    connect(m,pigment,p.inputs['Base Color'])
    bump=node(m,'ShaderNodeBump','POROUS_CUT_FACE_RELIEF')
    bump.inputs['Strength'].default_value=.48 if kind in ('bread','matrix','patty') else .18
    bump.inputs['Distance'].default_value=.045 if absolute else .012
    connect(m,q,bump.inputs['Height']);connect(m,bump.outputs['Normal'],p.inputs['Normal'])
    m['burger_section_material']=kind
    return m

def starch_palette(material):
    if not material or not material.use_nodes:return
    n=material.node_tree.nodes
    def put(name,slot,value):
        x=n.get(name)
        if x:x.inputs[slot].default_value=(*value,1)
    put('R11_FIBER_PALETTE',1,(.25,.20,.11))
    put('R11_FIBER_PALETTE',2,(.70,.59,.36))
    # Change the existing cylinder sections into irregular 3D granule/
    # branch-like sections, preserving the reference's macro composition,
    # shader handoff, steel reflections and cut-domain continuity.
    # This remains an explanatory starch illustration, not an atomistic model.
    for name in ('FIBER_CROSS_SECTIONS','SUBFIBRIL_PORES'):
        vor=n.get(name)
        if vor:
            vor.voronoi_dimensions='3D'
            vor.inputs['Randomness'].default_value=.70 if name=='FIBER_CROSS_SECTIONS' else .35
            scale_socket=vor.inputs['Vector']
            field=n.get('R10_FIBER_POSITION')
            if field and (not scale_socket.is_linked or scale_socket.links[0].from_node!=field):
                material.node_tree.links.new(field.outputs['Vector'],scale_socket)
    reveal=n.get('FIBER_BUNDLE_REVEAL')
    if reveal:reveal.inputs[1].default_value=(.70,.59,.36,1)
    put('R11_FIBER_FINE_PALETTE',1,(.35,.28,.16))
    put('R11_FIBER_FINE_PALETTE',2,(.78,.69,.49))
    put('R09_CHAIN_OLIVE_MATRIX',1,(.26,.21,.13))
    put('R09_CHAIN_OLIVE_MATRIX',2,(.19,.17,.12))
    if n.get('R10_FIBER_FIELD_SCALE'):material['burger_starch_field']=True
_original_field=base.field_progress
def field_progress(material,*args,**kwargs):
    result=_original_field(material,*args,**kwargs)
    if material and material.get('burger_starch_field'):starch_palette(material)
    return result
base.field_progress=field_progress

def role(name,z):
    k=name.lower().replace('_',' ')
    for words,kind in [(('sesame','seed'),'seed'),(('cheese',),'cheese'),(('lettuce','salad','leaf'),'lettuce'),(('tomato',),'tomato'),(('onion',),'onion'),(('patty','beef','meat'),'patty'),(('bun','bread','roll'),'bread')]:
        if any(w in k for w in words):return kind
    return 'bread' if z<.18 or z>.68 else 'patty' if z<.38 else 'cheese' if z<.45 else 'tomato' if z<.57 else 'lettuce'
def asset_geometry(path):
    # The inspected file is one atlas, 50 disconnected components:
    # 8 ingredient islands + 42 sesame islands. Exact triangle counts
    # disambiguate overlapped heights, not guessed colors or invented layers.
    assert digest(path)==ASSET_SHA,'Unexpected asset revision; do not remap blindly'
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    bpy.context.view_layer.update()
    imported=[o for o in bpy.data.objects if o not in before]
    meshes=[o for o in imported if o.type=='MESH' and len(o.data.polygons)>0]
    assert len(meshes)==1,'Locked burger atlas must contain one mesh'
    pts=[o.matrix_world@v.co for o in meshes for v in o.data.vertices]
    lo=Vector(tuple(min(v[i] for v in pts) for i in range(3)))
    hi=Vector(tuple(max(v[i] for v in pts) for i in range(3)))
    extent=hi-lo;center=(lo+hi)*.5
    assert .4<extent.z/max(extent.x,extent.y)<1.3
    scale=2./max(extent.x,extent.y);height=extent.z*scale
    root=empty('LICENSED_IMPORTED_HAMBURGER')
    caps={k:crumb_material('CUT_'+k,k) for k in ('bread','patty','cheese','lettuce','tomato','onion','seed')}
    objects=[];parts=[];triangles=0;island_report=[]
    src=meshes[0]
    d=src.data.copy()
    d.transform(Matrix.Scale(scale,4)@Matrix.Translation(-center)@src.matrix_world)
    bm=bmesh.new();bm.from_mesh(d)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000003)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.verts.index_update()
    groups={};sizes=collections.Counter();seen=set()
    for v in bm.verts:
        if v in seen:continue
        stack=[v];seen.add(v);vs=[]
        while stack:
            cur=stack.pop();vs.append(cur)
            for e in cur.link_edges:
                other=e.other_vert(cur)
                if other not in seen:seen.add(other);stack.append(other)
        fs={f for p in vs for f in p.link_faces}
        n=sum(len(f.verts)-2 for f in fs)
        sizes[n]+=1
        z=sum(v.co.z for v in vs)/len(vs)/height+.5
        role_name={64:'sesame',1056:'tomato',1536:'onion',3584:'bottom_bun',3840:'patty',5184:'lettuce'}.get(n)
        if n==4608:role_name='top_bun' if z>.60 else 'cheese'
        assert role_name is not None,(n,z)
        groups.setdefault(role_name,set()).update(v.index for v in vs)
        edges={e for p in vs for e in p.link_edges}
        island_report.append({'part':role_name,'triangles':n,'height_center':z,
                              'open_edges':sum(e.is_boundary for e in edges)})
    assert sizes=={64:42,1056:2,1536:1,3584:1,3840:1,4608:2,5184:1},dict(sizes)
    assert len(groups)==8,groups.keys()
    bm.to_mesh(d);bm.free();d.update()
    # Reuse actual native triangles, UV layers and the original atlas
    # material. Group the two tomato slices and all sesame pieces by role;
    # not 50 duplicated heavyweight materials. No mesh is drawn from scratch.
    for name,indices in sorted(groups.items()):
        k='bread' if name.endswith('_bun') else 'seed' if name=='sesame' else name
        part=d.copy()
        local=bmesh.new();local.from_mesh(part);local.verts.ensure_lookup_table()
        bmesh.ops.delete(local,geom=[v for v in local.verts if v.index not in indices],context='VERTS')
        # The locked source has precisely24 open boundary edges in the
        # onion component only. Keep its visible native geometry; close
        # its existing seam before any physical cut.
        open_edges=[e for e in local.edges if e.is_boundary]
        repaired=0
        if open_edges:
            assert name=='onion' and len(open_edges)==24,(name,len(open_edges))
            seam=bmesh.ops.holes_fill(local,edges=open_edges,sides=0).get('faces',[])
            repaired=sum(len(f.verts)-2 for f in seam)
            for f in seam:f.material_index=0
        bmesh.ops.recalc_face_normals(local,faces=list(local.faces));local.to_mesh(part);local.free();part.update()
        cap_ids=[]
        for material in caps.values():cap_ids.append(len(part.materials));part.materials.append(material)
        part['burger_cap_indices']=cap_ids;part['burger_role']=k
        part['burger_mixed']=False;part['burger_original_height']=height
        ob=bpy.data.objects.new('ASSET_'+name.upper(),part)
        bpy.context.collection.objects.link(ob);ob.parent=root
        ob['burger_imported']=True;ob['burger_role']=k;ob['ingredient']=name
        objects.append(ob);part.calc_loop_triangles();n=len(part.loop_triangles);triangles+=n
        parts.append({'name':name,'role':k,'triangles':n,'seam_repair_triangles':repaired,
                      'source_components':sum(x['part']==name for x in island_report)})
    bpy.data.meshes.remove(d)
    for o in imported:bpy.data.objects.remove(o,do_unlink=True)
    assert sum(x['triangles'] for x in island_report)==28160
    assert triangles==28160+sum(x['seam_repair_triangles'] for x in parts)
    assert any(im.size[0]==2048 and im.size[1]==2048 for im in bpy.data.images)
    bounds=(tuple((lo-center)*scale),tuple((hi-center)*scale))
    root['asset_sha256']=digest(path)
    return {'root':root,'objects':objects,'bounds':bounds,'framing_bounds':bounds,
            'stage':'fruit','film':'watermelon','asset_imported':True,
            'asset_report':{'asset_sha256':digest(path),'original_extent_m':list(extent),
                            'normalized_bounds':bounds,'triangle_count':triangles,
                            'original_triangles':28160,'parts':parts,'islands':island_report,
                            'images':[{'name':i.name,'size':list(i.size)} for i in bpy.data.images]}}

class BurgerSteelController(base.SteelKnifeController):
    def apply(self,ob,frame,count,film,stage,progress):
        # Apply the original series' generic Y/X/Z sweep curves to the
        # actual burger planes, rather than watermelon-only owner keys.
        original=self.film
        if film.fruit_geometry_active:self.film='hamburger'
        try:return super().apply(ob,frame,count,film,stage,progress)
        finally:self.film=original

class BurgerFilm(base.Film):
    def __init__(self,args,asset):
        # The original shared controller expects one of the reference
        # calibration keys. Never write the old film name into delivered media.
        args.film='watermelon'
        self.asset_path=asset
        super().__init__(args)
        self.timeline=BurgerTimeline()
        self.cut_frames={r['count']:r['frame'] for r in self.timeline.steps}
        self.steel_knife_controller=BurgerSteelController('watermelon',self.cut_frames)
        self.late_beam_controller=base.LateBeamController('watermelon',self.cut_frames)
        self.hud.__class__=BurgerHUD
        # EP03 optical guard: preserve the inherited camera, diffuse key and
        # geometry. Only reduce hard specular/ambient blade highlights.
        steel=self.knife.data.materials[0].node_tree.nodes
        p=steel.get('Principled BSDF')
        p.inputs['Base Color'].default_value=(.43,.45,.47,1)
        p.inputs['Roughness'].default_value=.46
        self.front.data.size=1.25
        self.opening_config['fruit_cut_plane_overrides']={}
        # Keep the measured series camera/framing. Adjust lenses BEFORE
        # cutter, bokeh, table optics, and native typography are evaluated.
        # Actual preflight frame0: burger spans about 45% of the portrait
        # versus about 64% for the two reference fruits. At count6 the old
        # framing already crowds the opening text; taper the enlargement.
        for row in self.opening_keys:
            f=row['frame'];factor=1.30-.38*ease(f/145.)
            row['camera']['focal_length_mm']*=factor
        original_geometry=base.uses_fruit_geometry
        base.uses_fruit_geometry=lambda film,stage,count: (stage=='tissue' and int(count)<=LAST_BUN_ASSET_CUT) or original_geometry(film,stage,count)
        original_pose=base.apply_fragment_pose
        base.apply_fragment_pose=lambda parent,film,count,frame: False if count<=LAST_BUN_ASSET_CUT else original_pose(parent,film,count,frame)
        self.init_fruit_planes()
        # Count9..12 are labeled tissue but still physically cut the licensed
        # bun. Film.update also updates the hidden tissue material handle,
        # including previous-fragment history on independent random seeks.
        # Allocate this handle without changing the visible asset geometry.
        self.source('tissue')
    def source(self,stage):
        if stage in self.sources:return self.sources[stage]
        if stage=='fruit':
            h=asset_geometry(self.asset_path)
        elif stage in ('tissue','cells','cell_wall'):
            root=empty('BURGER_MICRO_'+stage)
            kind={'tissue':'bread','cells':'matrix','cell_wall':'starch'}[stage]
            m=crumb_material('BURGER_'+kind+'_3D_DOMAIN',kind,True)
            ob=_cube('BURGER_'+kind+'_SLICE_DOMAIN',m,root)
            ob['burger_micro']=True
            h={'root':root,'objects':[ob],'bounds':((-1,-1,-1),(1,1,1)),
               'stage':stage,'film':'watermelon','native_procedural':True}
        else:
            h=super().source(stage)
            if stage=='quark_zoom':
                # F2422: avoid the uniformly pale volume while preserving
                # the localized colored proton field and the terminal foam.
                vm=h.get('volume_material')
                if vm and not vm.get('ep03_local_glare_guard'):
                    ns=vm.node_tree.nodes
                    ns['QUARK_ZOOM_COLOR_PROGRESS'].inputs[1].default_value=(.74,.55,.39,1)
                    volume=ns['VARIANT_VOLUME']
                    target=volume.inputs['Emission Strength']
                    old=target.links[0].from_socket
                    noise=ns['VARIANT_CLOUD_STRUCTURE'].outputs['Fac']
                    weight=nmath(vm,'ADD',.65,nmath(vm,'MULTIPLY',noise,.35))
                    connect(vm,nmath(vm,'MULTIPLY',old,weight),target)
                    vm['ep03_local_glare_guard']=True
            # Match the actual EP01/02 late-stage contrast without raising
            # overall exposure: keep white wireframes and final text unchanged.
            if stage in ('quarks','planck'):
                seen=set()
                for ob in h['objects']:
                    if ob.type!='MESH':continue
                    for vm in ob.data.materials:
                        if not vm or vm in seen or not vm.use_nodes:continue
                        seen.add(vm);ns=vm.node_tree.nodes
                        if vm.get('ep03_field_contrast'):continue
                        if stage=='quarks' and vm.get('r20_quark_field'):
                            # F2185: boost native interior lobes only, taper
                            # to the existing dense quark field as it grows.
                            vol=next((n for n in ns if n.type=='PRINCIPLED_VOLUME'),None)
                            progress=ns.get('R20_QUARK_CLOUD_BLEND')
                            if vol and progress and vol.inputs['Emission Strength'].is_linked:
                                target=vol.inputs['Emission Strength'];old=target.links[0].from_socket
                                gain=nmath(vm,'ADD',1.,nmath(vm,'MULTIPLY',.8,nmath(vm,'SUBTRACT',1.,progress.outputs[0])))
                                connect(vm,nmath(vm,'MULTIPLY',old,gain),target)
                                vm['ep03_field_contrast']=True
                        elif stage=='planck' and ns.get('FOAM_FILAMENT_WIDTH'):
                            # F2859: fine filament contrast, not uniform haze.
                            # Remains a native evolving volume, not raster.
                            vol=next((n for n in ns if n.type=='PRINCIPLED_VOLUME'),None)
                            if vol and vol.inputs['Emission Strength'].is_linked:
                                target=vol.inputs['Emission Strength'];old=target.links[0].from_socket
                                connect(vm,nmath(vm,'MULTIPLY',old,1.55),target)
                                vm['ep03_field_contrast']=True
            if stage in ('cellulose','chains_transition'):
                for o in h['objects']:
                    if o.type=='MESH':
                        for m in o.data.materials:
                            if m and (m.get('R10_NATIVE_FIBER_FIELD') or m.get('chain_component')=='fiber'):
                                starch_palette(m)
            return h
        self.stabilize_surface_coordinates(h)
        bpy.context.view_layer.update()
        for ob in h['objects']:ob.hide_render=True
        h['root'].hide_render=True;self.sources[stage]=h
        return h
    def init_fruit_planes(self):
        h=self.source('fruit')
        meshes=[self.baked_mesh(ob,'fruit') for ob in h['objects']]
        pts=[v.co.copy() for m in meshes for v in m.vertices]
        lo=Vector(tuple(min(v[i] for v in pts) for i in range(3)))
        hi=Vector(tuple(max(v[i] for v in pts) for i in range(3)))
        # Pick one interior point in the upper bun and retain its octant.
        # Keep its location fixed; every successive plane bisects the last
        # retained volume. No new burger mesh or painted layer is invented.
        target=Vector((lo.x+.44*(hi.x-lo.x),lo.y+.56*(hi.y-lo.y),lo.z+.80*(hi.z-lo.z)))
        bread=[]
        for ob,m in zip(h['objects'],meshes):
            if ob.get('burger_role')=='bread' and not m.get('burger_mixed'):
                vs=[v.co for v in m.vertices]
                if vs and sum(v.z for v in vs)/len(vs)>target.z-.25*(hi.z-lo.z):bread.extend(vs)
        if bread:
            z0=min(v.z for v in bread);z1=max(v.z for v in bread)
            if z1-z0>.06:target.z=z0+.44*(z1-z0)
        # Explicitly prove the selected upper-bun point is inside its
        # actual closed imported geometry, not a seed or a gap.
        from mathutils.bvhtree import BVHTree
        top=next(m for ob,m in zip(h['objects'],meshes) if ob.get('ingredient')=='top_bun')
        tree=BVHTree.FromPolygons([v.co for v in top.vertices],[tuple(p.vertices) for p in top.polygons])
        nearest=tree.find_nearest(target)
        assert nearest[0] is not None and (target-nearest[0]).dot(nearest[1])<0.,('Bun focus outside source',tuple(target))
        self.fruit_planes=[];signs=[]
        initial=(lo.copy(),hi.copy())
        for k in range(LAST_BUN_ASSET_CUT):
            axis=AXES[k%3];p=(lo[axis]+hi[axis])*.5;neg=target[axis]<=p
            self.fruit_planes.append(p);signs.append(neg)
            if neg:hi[axis]=p
            else:lo[axis]=p
        self.burger_bun_domain=(lo.copy(),hi.copy())
        # Incoming knife owner13 still enters while cut12 retains original
        # bread geometry. Reserve its real Y plane without clipping the
        # macro source again or changing the microscopic retained domain.
        axis=AXES[LAST_BUN_ASSET_CUT%3];p=(lo[axis]+hi[axis])*.5
        self.fruit_planes.append(p);signs.append(target[axis]<=p)
        self.fruit_display_planes=self.fruit_planes
        self.burger_cut_report={'target':list(target),'planes':self.fruit_planes,'keep_negative':signs,
             'actual_asset_through_cut':LAST_BUN_ASSET_CUT,'inside_top_bun':True,
             'initial_bounds':[list(x) for x in initial],'retained_bun_bounds':[list(lo),list(hi)]}
        original=base.fruit_keep_negative
        base.fruit_keep_negative=lambda film,index,axis: signs[index] if film=='watermelon' and 0<=index<len(signs) else original(film,index,axis)
        for m in meshes:bpy.data.meshes.remove(m)
    def prepare(self,stage,count,final=False,force_cut=False,profile_frame=None):
        self._burger_owner=int(count)
        return super().prepare(stage,count,final,force_cut,profile_frame)
    def baked_mesh(self,ob,stage):
        m=super().baked_mesh(ob,stage)
        # Native rest-space values sampled by both bread cap and micro
        # surface shaders. Start each complete XYZ cycle from the exact
        # preceding retained region, independent of render order/chunks.
        if stage=='fruit' and ob.get('burger_role')=='bread':
            a=m.attributes.get('burger_domain_position') or m.attributes.new('burger_domain_position','FLOAT_VECTOR','POINT')
            a.data.foreach_set('vector',[x for v in m.vertices for x in v.co])
            a=m.attributes.get('burger_domain_extent') or m.attributes.new('burger_domain_extent','FLOAT','POINT')
            owner=max(0,getattr(self,'_burger_owner',0))
            # Continuous nominal detail scale; avoid a sudden 2x octave
            # switch when the imported bun hands off to the micro domain.
            # Physical position remains the actual baked rest coordinates.
            span=2.*2.**(-owner/3.)
            a.data.foreach_set('value',[span]*len(m.vertices))
        elif ob.get('burger_micro') and m.attributes.get('source_generated'):
            lo,hi=(p.copy() for p in self.burger_bun_domain)
            last_complete=((max(LAST_BUN_ASSET_CUT,self._burger_owner-1))//3)*3
            for k in range(LAST_BUN_ASSET_CUT,last_complete):
                axis=AXES[k%3];p=(lo[axis]+hi[axis])*.5
                if base.micro_keep_negative('watermelon','cells',k+1,axis):hi[axis]=p
                else:lo[axis]=p
            extent=hi-lo
            a=m.attributes.get('burger_domain_position') or m.attributes.new('burger_domain_position','FLOAT_VECTOR','POINT')
            a.data.foreach_set('vector',[x for p in m.attributes['source_generated'].data for x in (lo+Vector(tuple(extent[i]*p.vector[i] for i in range(3))))])
            a=m.attributes.get('burger_domain_extent') or m.attributes.new('burger_domain_extent','FLOAT','POINT')
            owner=max(0,getattr(self,'_burger_owner',0))
            span=2.*2.**(-owner/3.)
            a.data.foreach_set('value',[span]*len(m.vertices))
        return m
    def clip(self,m,axis,pos,keep_negative=True):
        if 'burger_cap_indices' not in m:return super().clip(m,axis,pos,keep_negative)
        bm=bmesh.new();bm.from_mesh(m)
        if not bm.verts:bm.free();return
        co=Vector((0,0,0));co[axis]=pos;normal=Vector((0,0,0));normal[axis]=1
        bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
             dist=.00001,plane_co=co,plane_no=normal,clear_outer=keep_negative,clear_inner=not keep_negative)
        edges=[e for e in bm.edges if e.is_boundary and all(abs(v.co[axis]-pos)<.0001 for v in e.verts)]
        if edges:
            faces=bmesh.ops.holes_fill(bm,edges=edges,sides=0).get('faces',[])
            cap_names=('bread','patty','cheese','lettuce','tomato','onion','seed')
            for f in faces:
                k=m['burger_role']
                if m.get('burger_mixed'):
                    z=sum(v.co.z for v in f.verts)/max(1,len(f.verts))/m['burger_original_height']+.5
                    k=role('',z)
                f.material_index=m['burger_cap_indices'][cap_names.index(k)]
                f.smooth=False
            if faces:bmesh.ops.triangulate(bm,faces=faces,quad_method='BEAUTY',ngon_method='BEAUTY')
        if bm.faces:bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(m);bm.free();m.update()
    def update(self,frame):
        state=super().update(frame)
        # F800 bright neutral region was 13.373% of the fixed central ROI.
        # Apply a smooth cut-count envelope, not a global exposure reduction.
        clock=state['count']+state['phase']
        starch=ease((clock-32.)/4.)*(1.-ease((clock-60.)/3.))
        self.front.data.energy*=.45*(1.-.65*starch)
        self.rim.data.energy*=1.-.48*starch
        steel=self.knife.data.materials[0].node_tree.nodes
        ambient=steel['BRUSHED_AMBIENT_STRENGTH'].outputs[0]
        # Controller normally sets ambient from blade orientation each frame.
        # Clamp rather than multiply to keep repeated arbitrary seeks stable.
        ambient.default_value=min(ambient.default_value,.58)
        # Do not modify camera AFTER blade projection or HUD placement.
        # The shared controller has already evaluated the final camera.
        if state['count']==END:self.late_beam.hide_render=True
        state['label']=display_entry(state['count'])[1]
        state['displayed_size']=size_label(state['count'])
        state['food_path']='imported_burger_to_top_bun_starch_to_glucose'
        state['native_burger_asset_parts']=sum(o.get('burger_imported',False) for o in self.sources['fruit']['objects'])
        state['burger_source_geometry_active']=bool(self.fruit_geometry_active)
        if self.fruit_geometry_active:
            kept=[o for o in self.slices if o.parent==self.retain and o.type=='MESH']
            assert kept and sum(len(o.data.polygons) for o in kept)>0,('Empty burger cut',frame)
        return state

def main():
    argv=sys.argv[sys.argv.index('--')+1:]
    p=argparse.ArgumentParser()
    p.add_argument('--asset',required=True,type=Path);p.add_argument('--lock',required=True,type=Path)
    p.add_argument('--output',required=True,type=Path);p.add_argument('--start',type=int,default=0)
    p.add_argument('--end',type=int,default=0);p.add_argument('--frames',default='')
    p.add_argument('--validate-only',action='store_true');p.add_argument('--save-blend',action='store_true')
    p.add_argument('--all-cut-states',action='store_true',help='Preflight every cut boundary plus selected samples without rendering')
    a=p.parse_args(argv);a.engine='cycles';a.samples=16;a.resolution_percentage=100;a.film='watermelon'
    lock=json.loads(a.lock.read_text());assert digest(a.asset)==lock['sha256']
    frames=[int(x) for x in a.frames.split(',')] if a.frames else list(range(a.start,a.end+1))
    if a.all_cut_states:
        assert a.validate_only,'Full cut-state check must not start a redundant render'
        steps=BurgerTimeline().steps
        edges={x['frame'] for x in steps}
        # Exercise incoming/outgoing ownership before and after every cut.
        # Boundary-minus-one deduplicates the fast one-frame late cuts.
        frames=sorted(set(frames)|edges|{f-1 for f in edges if f>0}|{FINAL_GEOMETRY-1,FINAL_GEOMETRY,FRAMES-1})
    assert frames and min(frames)>=0 and max(frames)<FRAMES
    a.output.mkdir(parents=True,exist_ok=True)
    film=BurgerFilm(a,a.asset);scene=bpy.context.scene
    receipt={'film':'hamburger','engine':'cycles','samples':16,'blender':bpy.app.version_string,
             'native_geometry':True,'reference_raster_playback':False,'asset':film.sources['fruit']['asset_report'],
             'cut_plan':film.burger_cut_report,'frames':[]}
    start=time.monotonic()
    receipt['validation_only']=a.validate_only
    receipt['expected_frame_count']=len(frames)
    receipt['status']='STARTED'
    receipt_path=a.output/'native_render_receipt.json'
    # Preserve completed state evidence even when a subsequent state fails.
    try:
        with (a.output/'state_receipts.jsonl').open('w',buffering=1) as evidence:
            for i,f in enumerate(frames):
                ts=time.monotonic();state=film.update(f)
                expected_count=film.timeline.state(f)[0]
                assert state['count']==expected_count,(f,state['count'],expected_count)
                assert state['burger_source_geometry_active']==(expected_count<=LAST_BUN_ASSET_CUT),(f,state['burger_source_geometry_active'])
                assert state['native_burger_asset_parts']==8
                assert state['objects']>0 and all(math.isfinite(v) for v in scene.camera.location),('Invalid native frame',f)
                if not a.validate_only:
                    scene.render.filepath=str((a.output/f'frame_{f:06d}.png').resolve());bpy.ops.render.render(write_still=True)
                state['seconds']=round(time.monotonic()-ts,3);state['vertices']=sum(len(o.data.vertices) for o in film.slices if o.type=='MESH')
                receipt['frames'].append(state)
                line=json.dumps(state);evidence.write(line+'\n')
                print('FRAME_RECEIPT '+line,flush=True)
                if a.save_blend and i==0:
                    bpy.ops.file.pack_all()
                    bpy.ops.wm.save_as_mainfile(filepath=str((a.output/'hamburger_imported_native.blend').resolve()))
        receipt['status']='TECHNICAL_PASS'
    except Exception as exc:
        receipt['status']='FAILED'
        receipt['error']=str(exc)
        receipt['failed_frame']=frames[len(receipt['frames'])] if len(receipt['frames'])<len(frames) else None
        raise
    finally:
        receipt['total_seconds']=round(time.monotonic()-start,3)
        receipt_path.write_text(json.dumps(receipt,indent=2))
    print('RENDER_COMPLETE '+json.dumps({'frames':len(frames),'validation_only':a.validate_only}),flush=True)
if __name__=='__main__':main()
