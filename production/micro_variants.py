"""Native close-up variants for concrete Planck-reference stage differences.

This module wraps micro_assets without modifying that module or the renderer.
No image textures, image cards, reference-video playback, camera changes,
world changes or rendering occur here. Every returned object is native mesh.

API:
    build_variant(asset, film='watermelon')
    set_variant_progress(handle, progress)

Every handle has root, objects and unit-cube bounds like build_micro().
The sphere variant is named 'proton' at the controller's request; reference
caption timing is documented in analysis/micro_variant_implementation.md.
"""
import math
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0,str(Path(__file__).resolve().parent))
from micro_assets import (build_micro, _material, _node, _math, _cube,
                          _principled, _nucleon_material, _sphere, _sphere_mesh)


VARIANTS=('proton','empty','quark_zoom','cell_wall_early','chains_transition')


def _chain_alpha_material(material, initial=1.0):
    """Wrap an existing native surface with independently controllable opacity."""
    ns=material.node_tree.nodes;ls=material.node_tree.links
    if ns.get('CHAIN_ALPHA'):
        ns['CHAIN_ALPHA'].outputs[0].default_value=float(initial)
        return material
    output=next(n for n in ns if n.type=='OUTPUT_MATERIAL')
    socket=output.inputs['Surface']
    source=socket.links[0].from_socket if socket.links else None
    if source is None:return material
    transparent=_node(ns,'ShaderNodeBsdfTransparent','CHAIN_TRANSPARENT')
    value=_node(ns,'ShaderNodeValue','CHAIN_ALPHA')
    value.outputs[0].default_value=float(initial)
    mix=_node(ns,'ShaderNodeMixShader','CHAIN_APPEARANCE')
    ls.new(value.outputs[0],mix.inputs[0])
    ls.new(transparent.outputs[0],mix.inputs[1])
    ls.new(source,mix.inputs[2])
    ls.new(mix.outputs[0],socket)
    material.surface_render_method='DITHERED'
    return material


def clone_chain_material(material, half):
    """Copy a transition material once per prepared half; cache in the caller.

    Both halves must have separate materials because the outgoing fiber block
    remains nearly opaque while the retained block reveals its molecular fill.
    Calling this per rendered frame is unnecessary; set_chain_opacity changes
    the existing copy in place afterwards.
    """
    copy=material.copy()
    copy.name=material.name+'_'+str(half).upper()
    copy['chain_half']=str(half)
    return copy


def set_chain_opacity(material, value):
    """Keep partial fades; bypass unused transparent shader branches at one.

    Root may hide a whole component object when all its material opacities are
    zero. This helper records the exact clamped value for that visibility test.
    """
    if material and material.use_nodes:
        ns=material.node_tree.nodes;ls=material.node_tree.links
        node=ns.get('CHAIN_ALPHA')
        if node:
            opacity=max(0.0,min(1.0,float(value)))
            node.outputs[0].default_value=opacity
            material['chain_visible_opacity']=opacity
            mix=ns.get('CHAIN_APPEARANCE')
            output=next((n for n in ns if n.type=='OUTPUT_MATERIAL'),None)
            if not mix or not output:return
            desired=mix.outputs[0]
            if opacity>=.999999 and mix.inputs[2].links:
                desired=mix.inputs[2].links[0].from_socket
                # Chain carbon has a later shell wrapper, but its glass control
                # remains exactly zero in this earlier stage. Remove that
                # redundant opaque wrapper only when its controls prove it safe.
                glass=ns.get('CARBON_GLASS_PROGRESS');visible=ns.get('CARBON_SHELL_VISIBILITY')
                shell=ns.get('OPAQUE_TO_CARBON_SHELL')
                if shell and desired.node==shell and glass and visible and glass.outputs[0].default_value==0.0 and visible.outputs[0].default_value==1.0 and shell.inputs[2].links:
                    desired=shell.inputs[2].links[0].from_socket
            current=output.inputs['Surface'].links[0].from_socket if output.inputs['Surface'].links else None
            if current!=desired:ls.new(desired,output.inputs['Surface'])


def set_chain_gloss(material, progress):
    """Apply to each cloned atom material alongside its per-half opacity.

    The early fiber reveal stays soft. By S73.2/W82.2, the unobstructed
    molecular view recovers the original pure-stage highlight properties.
    """
    if not material or not material.use_nodes or not material.get('chain_surface_controls'):return
    p=max(0.0,min(1.0,float(progress)))
    for n in material.node_tree.nodes:
        if n.type!='BSDF_PRINCIPLED':continue
        for socket,key,soft in [('Roughness','chain_pure_roughness',.32),
                                ('Specular IOR Level','chain_pure_specular',.22),
                                ('Coat Weight','chain_pure_coat',.08),
                                ('Coat Roughness','chain_pure_coat_roughness',.32)]:
            target=float(material[key]);n.inputs[socket].default_value=soft+(target-soft)*p


def chain_transition_state(film, count, phase=0.0):
    """Observed common transition, strawberry offset by nine cuts.

    q=0: W75 / S66, opaque fiber.  q~1.7: faint spheres show through the
    lower/front retained region. q=3: W78 / S69, the key upper fiber discard
    and lower molecular retained block. q=4..6: molecular blocks retain faint
    fiber faces. q>=7.2: clear molecular view. Opacities are visual estimates
    awaiting native image comparison, not measured physical transparencies.
    """
    start=66 if film=='strawberry' else 75
    q=float(count)-start+max(0,min(1,float(phase)))
    def ease(v):
        v=max(0.0,min(1.0,v));return v*v*(3-2*v)
    reveal=ease((q-1.55)/1.45)
    if q<3:
        retained={'fiber':1.0-.68*reveal,'atoms':.90*reveal}
        discarded={'fiber':1.0-.08*reveal,'atoms':.08*reveal}
    elif q<4:
        u=ease(q-3)
        retained={'fiber':.32-.10*u,'atoms':.90+.10*u}
        discarded={'fiber':1.0-.10*u,'atoms':.06+.10*u}
    else:
        fade=1.0-ease((q-4)/3.2)
        retained={'fiber':.22*fade,'atoms':1.0}
        discarded={'fiber':.26*fade,'atoms':1.0}
    return {'relative_cut':q,'retained':retained,'discarded':discarded,
            'fiber_detail':max(1.2,2.25*2**(-max(0,q)/6)),
            'fit_atoms_to_retained':q<4,
            'terminal_fiber_cut':int(count)==start+3,
            # First visible cyan: W1493 / 24.883333s (77 + 7/14),
            # S1416 / 23.600000s (68 + 6/15); preceding sampled frames
            # still show departing steel or an offscreen cutter.
            'use_beam':q+1e-8>=(2.4 if film=='strawberry' else 2.5),
            'retain_outgoing_fiber_for_next_cut':3<=q<4,
            'visible_particle_radius_scale':.50+.50*ease((q-3)/3),
            'particle_gloss_progress':ease((q-4.0)/2.0)}


def _build_chains_transition(film):
    """Fiber surfaces plus a genuine native molecular interior and wire cage.

    Integration contract: inspect chain_component on the source object before
    baking. Preserve that tag on sliced copies. At the terminal fiber cut,
    map the complete particle lattice into the retained box before clipping;
    simple pre-clipping would leave only one eighth of the atoms. Clone materials
    separately for retained/discarded halves and use chain_transition_state.
    All objects still obey the common unit-cube source bounds.
    """
    handle=build_micro('cellulose',film)
    atom_handle=build_micro('molecules',film)
    fiber_objects=[];atom_objects=[];wire_objects=[]
    for ob in handle['objects']:
        component='wireframe' if ob.get('micro_role')=='wireframe' else 'fiber'
        ob['chain_component']=component
        if component=='fiber':
            fiber_objects.append(ob)
            for material in ob.data.materials:
                _chain_alpha_material(material,1.0)
                material['chain_component']='fiber'
                from hybrid_fiber_optics import configure_chain_fiber_optics
                configure_chain_fiber_optics(material)
                scale=material.node_tree.nodes.get('MICRO_SCALE')
                if scale:scale.outputs[0].default_value=2.25
                pores=material.node_tree.nodes.get('FIBER_PORE_VISIBILITY')
                if pores:pores.outputs[0].default_value=.70
        else:wire_objects.append(ob)
    # Keep one cage. Atom surfaces share only three native materials/meshes.
    for ob in list(atom_handle['objects']):
        if ob.get('micro_role')=='wireframe' or ob.get('late_carbon_cloud'):
            data=ob.data;bpy.data.objects.remove(ob,do_unlink=True)
            if data.users==0:bpy.data.meshes.remove(data)
            continue
        ob.parent=handle['root'];ob['chain_component']='atoms'
        ob['chain_fit_retained']=True
        atom_objects.append(ob)
        for material in ob.data.materials:
            _chain_alpha_material(material,0.0)
            material['chain_component']='atoms'
            # Source W1500 has thin blue rims and small, restrained glints.
            # These materials belong only to this transition's private build;
            # pure-stage molecular source materials are separate datablocks.
            for node in material.node_tree.nodes:
                if node.type=='BSDF_PRINCIPLED':
                    if not material.get('chain_surface_controls'):
                        material['chain_pure_roughness']=float(node.inputs['Roughness'].default_value)
                        material['chain_pure_specular']=float(node.inputs['Specular IOR Level'].default_value)
                        material['chain_pure_coat']=float(node.inputs['Coat Weight'].default_value)
                        material['chain_pure_coat_roughness']=float(node.inputs['Coat Roughness'].default_value)
                        material['chain_surface_controls']=True
                    node.inputs['Roughness'].default_value=.32
                    node.inputs['Specular IOR Level'].default_value=.22
                    node.inputs['Coat Weight'].default_value=.08
                    node.inputs['Coat Roughness'].default_value=.32
            material['revision']='R04 W1500 chain-only softer specular glints'
    bpy.data.objects.remove(atom_handle['root'],do_unlink=True)
    handle['objects'].extend(atom_objects)
    handle['fiber_objects']=fiber_objects;handle['atom_objects']=atom_objects
    handle['wire_objects']=wire_objects
    handle['transition_start_count']=66 if film=='strawberry' else 75
    handle['terminal_fiber_cut_count']=69 if film=='strawberry' else 78
    handle['transition_end_count']=75 if film=='strawberry' else 84
    handle['requires_half_material_copies']=True
    handle['requires_retained_particle_remap']=True
    handle['observed_transition']='Upper fiber discard / lower molecular retained block; residual translucent fiber faces fade through next cycle.'
    return _tag(handle,'chains_transition')


def _tag(handle, asset):
    handle['variant']=asset
    handle['stage']=asset
    handle['root']['micro_stage']=asset
    handle['root']['native_procedural']=True
    handle['native_procedural']=True
    handle['bounds']=((-1,-1,-1),(1,1,1))
    return handle


def _remove(handle, predicate):
    keep=[]
    for ob in handle['objects']:
        if predicate(ob):
            data=ob.data
            bpy.data.objects.remove(ob,do_unlink=True)
            if data and data.users==0 and isinstance(data,bpy.types.Mesh):
                bpy.data.meshes.remove(data)
        else:
            keep.append(ob)
    handle['objects']=keep


def _replace_material(ob,material):
    ob.data.materials.clear()
    ob.data.materials.append(material)
    # A cut cap is optically the same medium as this native volume/wall.
    ob.data.materials.append(material)


def _volume_material(name,color,density,emission,noise_scale=2.5,edge_fill=0.0):
    m,ns,ls=_material(name)
    tc=_node(ns,'ShaderNodeTexCoord')
    sub=_node(ns,'ShaderNodeVectorMath','CENTER_VOLUME')
    sub.operation='SUBTRACT';sub.inputs[1].default_value=(.5,.5,.5)
    from micro_assets import slice_volume_coordinates
    volume_coord=slice_volume_coordinates(ns,ls,tc)
    ls.new(volume_coord,sub.inputs[0])
    radius=_node(ns,'ShaderNodeVectorMath','RADIUS')
    radius.operation='LENGTH';ls.new(sub.outputs[0],radius.inputs[0])
    falloff=_math(ns,ls,'SUBTRACT',.90,radius.outputs['Value'])
    falloff=_math(ns,ls,'MULTIPLY',falloff,1.30)
    falloff=_math(ns,ls,'MAXIMUM',falloff,0)
    if edge_fill:
        falloff=_math(ns,ls,'ADD',edge_fill,_math(ns,ls,'MULTIPLY',falloff,.68))
    noise=_node(ns,'ShaderNodeTexNoise','VARIANT_CLOUD_STRUCTURE')
    noise.inputs['Scale'].default_value=noise_scale
    noise.inputs['Detail'].default_value=2
    noise.inputs['Roughness'].default_value=.61
    ls.new(volume_coord,noise.inputs['Vector'])
    mottling=_math(ns,ls,'MULTIPLY',noise.outputs['Fac'],.65)
    mottling=_math(ns,ls,'ADD',mottling,.28)
    field=_math(ns,ls,'MULTIPLY',mottling,falloff)
    dn=_node(ns,'ShaderNodeValue','VARIANT_DENSITY')
    dn.outputs[0].default_value=density
    en=_node(ns,'ShaderNodeValue','VARIANT_EMISSION')
    en.outputs[0].default_value=emission
    d=_math(ns,ls,'MULTIPLY',field,dn.outputs[0])
    e=_math(ns,ls,'MULTIPLY',field,en.outputs[0])
    volume=_node(ns,'ShaderNodeVolumePrincipled','VARIANT_VOLUME')
    volume.inputs['Color'].default_value=(*color,1)
    volume.inputs['Emission Color'].default_value=(*color,1)
    volume.inputs['Anisotropy'].default_value=.05
    ls.new(d,volume.inputs['Density'])
    ls.new(e,volume.inputs['Emission Strength'])
    out=_node(ns,'ShaderNodeOutputMaterial')
    ls.new(volume.outputs['Volume'],out.inputs['Volume'])
    m.diffuse_color=(*color,1)
    return m


def _build_proton(film):
    h=build_micro('nucleus',film)
    _remove(h,lambda o:o.get('micro_role')!='wireframe')
    material=_nucleon_material('VAR_%s_SINGLE_PEACH_NUCLEON'%film,True)
    p=next(n for n in material.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    p.inputs['Coat Weight'].default_value=0.0
    p.inputs['Subsurface Weight'].default_value=0.0
    # Preserve the early pastel surface. The last nucleus cut reveals a
    # native spherical volume with the same field as the following Z cut.
    from proton_field import configure_terminal_sphere
    configure_terminal_sphere(material)
    mesh=_sphere_mesh('VAR_%s_SINGLE_PROTON'%film,material,segments=64,rings=40)
    ob=_sphere('VAR_%s_SINGLE_PEACH_SPHERE'%film,mesh,h['root'],
               (-.6430873,-.7094593,.1292948),.3982261,'single_nucleon')
    ob.data.materials.append(material)
    h['objects'].append(ob)
    h['single_sphere']=ob
    h['reference_note']='Whole native sphere: pastel early, translucent inner volume at final nucleus cut. Preserve caption clock.'
    return _tag(h,'proton')


def _build_empty(film):
    h=build_micro('atom',film)
    _remove(h,lambda ob:bool(ob.get('atom_entry_shell')))
    material=_volume_material('VAR_%s_ALMOST_EMPTY_SPACE'%film,
                              (.75,.77,.82),1.50,.66,noise_scale=2.7,edge_fill=.60)
    for ob in h['objects']:
        if ob.get('micro_role')=='volume':_replace_material(ob,material)
    warm=_principled('VAR_%s_TINY_NUCLEUS_PEACH'%film,(.94,.66,.43),
                      roughness=.52,emission=.27)
    cool=_principled('VAR_%s_TINY_NUCLEUS_BLUE'%film,(.62,.76,.91),
                      roughness=.52,emission=.27)
    meshes=[_sphere_mesh('VAR_%s_TINY_P'%film,warm),
            _sphere_mesh('VAR_%s_TINY_N'%film,cool)]
    particles=[]
    # Small central cluster, far smaller than full nucleus-stage geometry.
    center=Vector((-.13,-.13,-.25))
    for i,(x,y,z) in enumerate([(-1,-1,-1),(1,-1,-1),(-1,1,-1),(1,1,-1),
                               (-1,-1,1),(1,-1,1),(-1,1,1),(1,1,1)]):
        pos=center+Vector((x*.144,y*.144,z*.144))
        ob=_sphere('VAR_%s_EMERGING_NUCLEON_%02d'%(film,i),meshes[i%2],
                   h['root'],tuple(pos),.180,'emerging_nucleon')
        ob['variant_max_radius']=.180
        ob['variant_cluster_center']=tuple(center)
        ob['variant_rest_offset']=tuple(pos-center)
        particles.append(ob)
    h['objects'].extend(particles)
    h['nucleus_objects']=particles
    h['volume_material']=material
    _tag(h,'empty')
    set_variant_progress(h,.78)
    return h


def _build_quark_zoom(film):
    h=build_micro('quarks',film)
    _remove(h,lambda o:o.get('micro_role')=='quark' or bool(o.get('r20_early_proton_volume')))
    material=_volume_material('VAR_%s_WARM_QUARK_ZOOM'%film,
                              (.86,.66,.50),2.35,.72,noise_scale=1.65,edge_fill=.22)
    # Source S2400 is still a warm, dense close-up. By S2550 the same field
    # has faded into thin blue/brown mottling; retaining the entry material
    # throughout was the conspicuous beige block in actual R04 motion.
    ns=material.node_tree.nodes;ls=material.node_tree.links
    noise=ns['VARIANT_CLOUD_STRUCTURE']
    palette=_node(ns,'ShaderNodeValToRGB','QUARK_LATE_CLOUD_PALETTE')
    palette.color_ramp.elements[0].position=.30;palette.color_ramp.elements[0].color=(.42,.22,.10,1)
    palette.color_ramp.elements[1].position=.65;palette.color_ramp.elements[1].color=(.13,.17,.30,1)
    warm_mid=palette.color_ramp.elements.new(.48);warm_mid.color=(.54,.34,.20,1)
    ls.new(noise.outputs['Fac'],palette.inputs[0])
    color=_node(ns,'ShaderNodeMixRGB','QUARK_ZOOM_COLOR_PROGRESS')
    color.inputs[0].default_value=0; color.inputs[1].default_value=(.86,.66,.50,1)
    ls.new(palette.outputs[0],color.inputs[2])
    ls.new(color.outputs[0],ns['VARIANT_VOLUME'].inputs['Color'])
    ls.new(color.outputs[0],ns['VARIANT_VOLUME'].inputs['Emission Color'])
    for ob in h['objects']:
        if ob.get('micro_role')=='volume':_replace_material(ob,material)
    h['volume_material']=material
    return _tag(h,'quark_zoom')


def set_quark_zoom_progress(handle,count,phase=0.0):
    """Absolute displayed time also updates any still-visible old fragment."""
    if handle.get('variant')!='quark_zoom':return
    start=150 if handle.get('film')=='strawberry' else 159
    q=(float(count)+max(0,min(1,float(phase)))-start-6)/24
    q=max(0,min(1,q));q=q*q*(3-2*q)
    ns=handle['volume_material'].node_tree.nodes
    ns['QUARK_ZOOM_COLOR_PROGRESS'].inputs[0].default_value=q
    ns['VARIANT_DENSITY'].outputs[0].default_value=2.35*(1-q)+.8*q
    ns['VARIANT_EMISSION'].outputs[0].default_value=.72*(1-q)+.24*q
    ns['VARIANT_CLOUD_STRUCTURE'].inputs['Scale'].default_value=1.65*(1-q)+5.5*q


def _early_red_material(film):
    m,ns,ls=_material('VAR_%s_RED_CELL_INTERIOR'%film)
    tc=_node(ns,'ShaderNodeTexCoord')
    noise=_node(ns,'ShaderNodeTexNoise','BROAD_RED_CELL_TONE')
    noise.inputs['Scale'].default_value=1.55
    noise.inputs['Detail'].default_value=2
    noise.inputs['Roughness'].default_value=.56
    ls.new(tc.outputs['Generated'],noise.inputs['Vector'])
    ramp=_node(ns,'ShaderNodeValToRGB','TRANSLUCENT_CORAL_RED')
    ramp.color_ramp.elements[0].position=.12
    ramp.color_ramp.elements[0].color=(.34,.038,.027,1)
    ramp.color_ramp.elements[1].position=.88
    ramp.color_ramp.elements[1].color=(.69,.16,.12,1)
    if film=='strawberry':
        # Actual R08 S900 red ROI is141/63/57 versus source160/83/78.
        # Standard-view linear RGB ratios lift the tinted interface without
        # reducing its0.60 transmission or changing the pale wall materials.
        gain=(1.32,1.74,1.86)
        for element in ramp.color_ramp.elements:
            element.color=tuple(min(1.,element.color[i]*gain[i])for i in range(3))+(1.,)
    ls.new(noise.outputs['Fac'],ramp.inputs[0])
    p=_node(ns,'ShaderNodeBsdfPrincipled')
    ls.new(ramp.outputs['Color'],p.inputs['Base Color'])
    # The source steel pass remains visible through the red cell interior.
    # Two mostly opaque interfaces previously removed it entirely. A mildly
    # refracting, tinted fluid transmits the native geometry behind the face;
    # broad color variation and all cream/tan wall geometry stay unchanged.
    # S820's mesh already spans the broad observed blade interval; only
    # its passage through this red interface disappears. Reduce scattering
    # and refraction there, while retaining the R08 transmission amount.
    p.inputs['Roughness'].default_value=.11 if film=='strawberry' else .22
    p.inputs['IOR'].default_value=1.04 if film=='strawberry' else 1.12
    p.inputs['Transmission Weight'].default_value=.60
    p.inputs['Subsurface Weight'].default_value=.03
    p.inputs['Subsurface Radius'].default_value=(.35,.15,.10)
    p.inputs['Coat Weight'].default_value=.45
    p.inputs['Coat Roughness'].default_value=.16
    out=_node(ns,'ShaderNodeOutputMaterial')
    ls.new(p.outputs[0],out.inputs['Surface'])
    m.diffuse_color=(.61,.11,.085,1)
    return m


def _clipped_slab(name,parent,material,normal,offset,thickness,existing=None):
    """Build actual cream wall volume clipped to the common unit cube.

    The outer shell has a 0.0015 allowance. Newly created interior cut caps
    also need a depth bias: otherwise the cream and red caps share the exact
    same plane, producing the checker stripe seen in actual R04 S900.
    """
    n=Vector(normal).normalized()
    rotation=Vector((0,0,1)).rotation_difference(n)
    bm=bmesh.new()
    bmesh.ops.create_cube(bm,size=2)
    for v in bm.verts:
        p=Vector((v.co.x*4,v.co.y*4,v.co.z*thickness*.5))
        v.co=rotation@p+n*offset
    for axis in range(3):
        for sign in (-1,1):
            co=Vector((0,0,0));co[axis]=sign*1.0015
            no=Vector((0,0,0));no[axis]=sign
            bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                                  dist=.000001,plane_co=co,plane_no=no,
                                  clear_outer=True,clear_inner=False)
            edges=[e for e in bm.edges if e.is_boundary and
                   all(abs(v.co[axis]-co[axis])<.00001 for v in e.verts)]
            if edges:bmesh.ops.holes_fill(bm,edges=edges,sides=0)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    mesh=bpy.data.meshes.new(name+'_MESH');bm.to_mesh(mesh);bm.free()
    field=mesh.attributes.new('early_wall_reference_position','FLOAT_VECTOR','POINT')
    field.data.foreach_set('vector',[c for v in mesh.vertices for c in v.co])
    mesh.materials.append(material);mesh.materials.append(material)
    if existing is None:
        ob=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(ob)
        ob.parent=parent
    else:
        ob=existing;old=ob.data;ob.data=mesh
        if old.users==0:bpy.data.meshes.remove(old)
    ob['micro_role']='broad_cell_wall'
    ob['cap_depth_bias']=.002
    return ob


def _build_cell_wall_early(film):
    h=build_micro('cells',film)
    red=_early_red_material(film)
    for ob in h['objects']:_replace_material(ob,red)
    cream=_principled('VAR_%s_BROAD_IVORY_CELL_WALL'%film,
                      (.52,.53,.47),roughness=.30,emission=.004)
    bs=next(n for n in cream.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    # Actual S820/900/1014 show a milky wall, not a clipped-white solid.
    # Keep every sheet coordinate and depth bias; change only its optics.
    bs.inputs['IOR'].default_value=1.34
    bs.inputs['Subsurface Weight'].default_value=.10
    bs.inputs['Transmission Weight'].default_value=.30
    bs.inputs['Coat Weight'].default_value=.16
    from micro_assets import add_early_wall_pores
    add_early_wall_pores(cream,film)
    tan=_principled('VAR_%s_TAN_MIDDLE_LAMELLA'%film,
                    (.44,.37,.25),roughness=.33,emission=.004)
    tan_bs=next(n for n in tan.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    tan_bs.inputs['IOR'].default_value=1.36
    tan_bs.inputs['Transmission Weight'].default_value=.22
    tan_bs.inputs['Coat Weight'].default_value=.16
    # The reference37 fit was measured on the opposite Y half. Source motion
    # proves Y37 retains negative Y; translating the field by -Y preserves
    # its fully recentered frame900 projection exactly.
    normal=(0.0,.5455911611462112,.8380514810434553)
    low=.8409816772249643-normal[1]
    middle=1.0508503334667652-normal[1]
    high=1.55-normal[1]
    spans=[(low,middle-.030,cream),(middle-.030,middle+.030,tan),
           (middle+.030,high,cream)]
    walls=[]
    for i,(a,b,material) in enumerate(spans):
        walls.append(_clipped_slab('VAR_%s_EARLY_WALL_%d'%(film,i),
                                   h['root'],material,normal,(a+b)*.5,b-a))
    h['objects'].extend(walls)
    h['wall_objects']=walls
    h['early_wall_reference_normal']=normal
    h['early_wall_reference_spans']=[(a,b)for a,b,_ in spans]
    h['early_wall_domain_cycle']=12
    h['early_wall_domain']={'cycle':12,'span':1.0,'origin':(0.0,0.0,0.0),
                            'sheet_spans':[(a,b)for a,b,_ in spans]}
    h['early_wall_reference_count']=37 if film=='strawberry' else 46
    return _tag(h,'cell_wall_early')


def prepare_early_wall_source(handle,count):
    """Set the global sheet domain before copying any current/old cut mesh.

    This is independent of frame order. Call inside Film.prepare, immediately
    after obtaining the source handle, for retained and historical fragments.
    Source S34/37/40 retain Y-, S43 Y+; S36/39/42 retain Z+, S33 Z-.
    The matching watermelon cuts are nine higher. Complete three-axis cuts
    renormalize the kept octant; transforming the sheet's domain keeps the
    same wall and scales its thickness continuously across each reset.
    """
    if handle.get('variant')!='cell_wall_early':return None
    film=handle.get('film','watermelon')
    canonical=int(count)-(9 if film=='watermelon' else 0)
    cycle=(canonical-1)//3
    if cycle==handle.get('early_wall_domain_cycle'):
        return handle.get('early_wall_domain')
    def reset_translation(c):
        # p_next=2*p_current+translation for the actually retained octant.
        y_negative=(3*c+1 in (34,37,40))
        z_positive=(3*c+3 in (36,39,42))
        return Vector((1.0,1.0 if y_negative else -1.0,
                       -1.0 if z_positive else 1.0))
    if cycle<=12:
        span=1.0;origin=Vector((0,0,0))
        for c in range(cycle,12):
            span*=2.0;origin=2.0*origin+reset_translation(c)
    else:
        factor=1.0;translation=Vector((0,0,0))
        for c in range(12,cycle):
            factor*=2.0;translation=2.0*translation+reset_translation(c)
        span=1.0/factor;origin=-translation*span
    normal=Vector(handle['early_wall_reference_normal'])
    shift=normal.dot(origin);new_spans=[]
    for ob,(a,b) in zip(handle['wall_objects'],handle['early_wall_reference_spans']):
        lo=(a-shift)/span;hi=(b-shift)/span
        material=ob.data.materials[0]
        _clipped_slab(ob.name,handle['root'],material,normal,(lo+hi)*.5,hi-lo,
                      existing=ob)
        field=ob.data.attributes['early_wall_reference_position']
        field.data.foreach_set('vector',[c for v in ob.data.vertices
                                        for c in (v.co*span+origin)])
        new_spans.append((lo,hi))
    handle['early_wall_domain_cycle']=cycle
    handle['early_wall_domain']={'canonical_count':canonical,'cycle':cycle,
        'span':span,'origin':tuple(origin),'sheet_spans':new_spans}
    return handle['early_wall_domain']


def set_variant_progress(handle,progress):
    """Optional source-stage evolution, normalized 0..1.

    For 'empty', begin with bright blue-white atom haze and an invisible-scale
    nucleus, then clear the haze and let a very small nucleus emerge. Call before
    copying/baking meshes when changing geometry; material values remain live.
    Other variants are static close-up assets and safely ignore this helper.
    """
    p=max(0,min(1,float(progress)))
    handle['variant_progress']=p
    if handle.get('variant')!='empty':return
    m=handle['volume_material'];ns=m.node_tree.nodes
    # Exact source1845/1880/1915/1950 stays brightly filled. Clearing occurs
    # near1980..2015, with a growing nucleus, not a stage-long linear fade.
    fade=max(0,min(1,(p-.64)/.30));fade=fade*fade*(3-2*fade)
    # R18 W1950 source223/229/239; native255/255/255 in a fixed
    # interior ROI. Lower optical depth and emission, preserve clear endpoint.
    ns['VARIANT_DENSITY'].outputs[0].default_value=1.50*(1-fade)+.008*fade
    ns['VARIANT_EMISSION'].outputs[0].default_value=.66*(1-fade)+.002*fade
    reveal=max(0,min(1,(p-.55)/.40))**2
    for ob in handle['nucleus_objects']:
        r=ob['variant_max_radius']*max(.001,reveal)
        ob.scale=(r,r,r)
        ob.location=Vector(ob['variant_cluster_center'])+Vector(ob['variant_rest_offset'])*max(.001,reveal)


def build_variant(asset,film='watermelon'):
    """Native unit-cube closeup variant; ordinary stages delegate unchanged."""
    if asset=='proton':return _build_proton(film)
    if asset=='empty':return _build_empty(film)
    if asset=='quark_zoom':return _build_quark_zoom(film)
    if asset=='cell_wall_early':return _build_cell_wall_early(film)
    if asset=='chains_transition':return _build_chains_transition(film)
    return build_micro(asset,film)


if __name__=='__main__':
    for film in ('strawberry','watermelon'):
        for asset in VARIANTS:
            h=build_variant(asset,film)
            assert h['bounds']==((-1,-1,-1),(1,1,1))
            assert all(o.parent==h['root'] for o in h['objects'])
            assert all(o.type=='MESH' for o in h['objects'])
            if asset=='proton':
                assert sum(o.get('micro_role')=='single_nucleon' for o in h['objects'])==1
            if asset=='quark_zoom':
                assert not any(o.get('micro_role')=='quark' for o in h['objects'])
            if asset=='cell_wall_early':
                assert len(h['wall_objects'])==3
                assert all(len(o.data.polygons)>=4 for o in h['wall_objects'])
            if asset=='chains_transition':
                assert len(h['fiber_objects'])==1
                assert len(h['atom_objects'])==729
                assert len(h['wire_objects'])==1
                assert all(o.get('chain_component') for o in h['objects'])
            print('VARIANT_NATIVE_READY',film,asset,len(h['objects']),
                  sum(len(o.data.vertices) for o in h['objects']))
