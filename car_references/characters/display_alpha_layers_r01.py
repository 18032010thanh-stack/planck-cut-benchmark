"""Three native passes for explicit S10/S22 unrefracted thin-sheet transport.

Supported surfaces are original constant Principled opacity, constant
Transparent BSDF tint and bounded native Fresnel reflection/tint graphs.
Refraction, volumes and unresolved unsupported foreground remain rejected.
Original camera, art, palette tolerance and saved scene stay unchanged.
Actual image and motion acceptance are separate from this optical method.
"""
from pathlib import Path
import json,math,time

CONTRACT='DIRECT_PRINCIPLED_CONSTANT_ALPHA_NO_REFRACTION_R01'
COMPOSITION='DISPLAY_LINEAR_NATIVE_BLACK_BASE_PLUS_EMISSION_TRANSPORT_R02'
KINDS=('ENVIRONMENT_AGX_ACTOR_CAMERA_INVISIBLE','ENVIRONMENT_AGX_ACTOR_CAMERA_BLACK','ACTOR_STANDARD_NATIVE_UNREFRACTED_TRANSPORT')

FRAMES=frozenset((*range(204,218),*range(475,490)))
METHOD='S10_NATIVE_UNREFRACTED_THIN_SHEET_THREE_PASS_R02'
S22_METHOD='S22_NATIVE_UNREFRACTED_THIN_SHEET_THREE_PASS_R03'
FINISHING='Three native passes: original AgX environment, AgX native camera-black actors retaining original indirect materials, and Standard emission transported through exact native constant alpha or unrefracted tinted Fresnel sheets. Add native radiance in display-linear sRGB; retain original environment at zero actor coverage. No refracting glass or volume. Original palette tolerance0.75/255 and actual visual review remain mandatory.'
DENOISING_POLICY='ORIGINAL_OPAQUE_ENVIRONMENT_RETAINED_NATIVE_TRANSPARENT_CONTRIBUTIONS_UNDENOISED'


def method_for_frame(frame):
    if 204 <= frame <= 217:
        return METHOD
    if 475 <= frame <= 489:
        return S22_METHOD
    raise ValueError('No native thin-sheet method for this explicit frame')


def identity_transparent_material(material):
    """Prove only an unlinked white Transparent BSDF directly at the surface.

    This is a unit-throughput shader with no refraction or color filtering.
    Mixed, textured, tinted, glass and volume materials remain unsupported.
    The native actor pass substitutes the same white Transparent BSDF.
    """
    if material is None or not material.use_nodes:
        return None
    outputs = [n for n in material.node_tree.nodes
               if n.bl_idname == 'ShaderNodeOutputMaterial' and n.is_active_output]
    if len(outputs) != 1:
        return None
    output = outputs[0]
    if output.inputs['Volume'].is_linked or output.inputs['Displacement'].is_linked:
        return None
    surface = output.inputs['Surface']
    if len(surface.links) != 1:
        return None
    node = surface.links[0].from_node
    if node.bl_idname != 'ShaderNodeBsdfTransparent' or any(s.is_linked for s in node.inputs):
        return None
    color = list(node.inputs['Color'].default_value)
    if color != [1.0, 1.0, 1.0, 1.0]:
        return None
    if 'Weight' in node.inputs and node.inputs['Weight'].default_value != 0.0:
        return None
    return {'method': 'DIRECT_UNIT_WHITE_TRANSPARENT_BSDF',
            'material': material.name, 'surface_node': node.name,
            'color': color, 'input_links': 0, 'volume_or_displacement': False,
            'refraction_or_color_attenuation': False}

def camera_beam_halfspace_separation(scene, world_vertices, actor_bounds):
    """Continuous side-plane proof even when a triangle crosses camera depth zero.

    Homogeneous image coordinates are affine in camera-space position.
    Every point in the visible actor beam satisfies all four side-plane
    inequalities. A triangle wholly outside any one expanded halfspace
    cannot occlude the actor, without dividing by zero or projecting a
    negative-depth triangle as if it were in front of the camera.
    """
    camera = scene.camera
    frame = list(camera.data.view_frame(scene=scene))[:3]
    perspective = camera.data.type == 'PERSP'
    if perspective:
        frame = [-(v / v.z) for v in frame]
    left, right = frame[2].x, frame[1].x
    bottom, top = frame[1].y, frame[0].y
    if right <= left or top <= bottom:
        raise RuntimeError('Invalid camera view-frame for continuous halfspace proof')
    inverse = camera.matrix_world.normalized().inverted()
    coordinates = []
    for point in world_vertices:
        local = inverse @ point
        weight = -local.z if perspective else 1.0
        coordinates.append(((local.x - left * weight) / (right - left),
                            (local.y - bottom * weight) / (top - bottom), weight))
    if not coordinates or any(not math.isfinite(v) for p in coordinates for v in p):
        raise RuntimeError('Non-finite camera halfspace geometry')
    margin = .01
    tests = (
        lambda u, v, w: (actor_bounds['left'] - margin) * w - u,
        lambda u, v, w: u - (actor_bounds['right'] + margin) * w,
        lambda u, v, w: (actor_bounds['bottom'] - margin) * w - v,
        lambda u, v, w: v - (actor_bounds['top'] + margin) * w,
    )
    return any(all(test(*point) > 1e-5 for point in coordinates) for test in tests)

def unsupported_triangle_proof(scene, obj, material_indices, actor_bounds, core, actor_rows=None):
    """Every unsupported material triangle must be behind or outside the actor.

    Positive camera depth makes perspective projection of a triangle a
    convex triangle; its screen and depth extrema occur at vertices. No
    finite ray sampling, object-name exception, or transparency assumption
    is used. An unresolved envelope intersection remains a rejection.
    """
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    core._projection_geometry_guard(obj)
    if obj.type != 'MESH':
        raise RuntimeError('No transmission contract for unsupported non-mesh material: ' + obj.name)
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        mesh.calc_loop_triangles()
        world = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
        points = [tuple(world_to_camera_view(scene, scene.camera, point)) for point in world]
        counts = {'STRICTLY_BEFORE_CAMERA_NEAR_CLIP': 0,
                  'OUTSIDE_ACTOR_CAMERA_BEAM_HALFSPACE': 0,
                  'STRICTLY_BEHIND_ACTOR_ENVELOPE': 0, 'OUTSIDE_ACTOR_SCREEN_ENVELOPE': 0,
                  'SEPARATED_FROM_EVERY_ACTOR_CONTROL_ENVELOPE': 0}
        refined_pairs = {}
        selected, witnesses = [], []
        for triangle in mesh.loop_triangles:
            if triangle.material_index not in material_indices:
                continue
            vertices = [points[index] for index in triangle.vertices]
            bounds = core._projection_bounds(vertices)
            selected.append([triangle.index, triangle.material_index, vertices])
            # Camera-space depth is affine over a triangle even behind the
            # camera. If every vertex is strictly before the near clip, no
            # part can contribute a primary-camera fragment. This does not
            # classify the material as opaque, nor admit crossing triangles.
            separation = ('STRICTLY_BEFORE_CAMERA_NEAR_CLIP'
                          if bounds['far'] < scene.camera.data.clip_start - 1e-5
                          else None)
            if separation is None and bounds['near'] > scene.camera.data.clip_start + 1e-5:
                separation = core.triangle_separation(bounds, actor_bounds)
            if (separation is None and bounds['near'] <= scene.camera.data.clip_start + 1e-5
                    and camera_beam_halfspace_separation(scene,
                        [world[index] for index in triangle.vertices], actor_bounds)):
                separation = 'OUTSIDE_ACTOR_CAMERA_BEAM_HALFSPACE'
            if separation is None and bounds['near'] > scene.camera.data.clip_start + 1e-5:
                reasons = core.per_actor_separation(bounds, [world[index] for index in triangle.vertices], actor_rows)
                if reasons is not None:
                    separation = 'SEPARATED_FROM_EVERY_ACTOR_CONTROL_ENVELOPE'
                    for reason in reasons:
                        key = reason['separation']
                        refined_pairs[key] = refined_pairs.get(key, 0) + 1
            if separation is None:
                witnesses.append({'triangle_index': triangle.index, 'material_index': triangle.material_index,
                                  'projected_vertices': vertices, 'bounds': bounds})
            else:
                counts[separation] += 1
        return {'method': 'ALL_UNSUPPORTED_RENDER_TRIANGLES_VS_CONSERVATIVE_ACTOR_ENVELOPE',
                'selected_triangles': len(selected), 'selected_projected_geometry_sha256': core.canonical(selected),
                'screen_margin': .01, 'depth_margin': 1e-5, 'separation_counts': counts,
                'refined_actor_count': len(actor_rows or []), 'refined_pair_separation_counts': refined_pairs,
                'unresolved_triangles': len(witnesses), 'first_unresolved_triangles': witnesses[:8],
                'proven_no_foreground_overlap': not witnesses}
    finally:
        evaluated.to_mesh_clear()


def native_thin_sheet_material(material):
    """Prove a bounded native unrefracted tint/Fresnel graph, independent of names."""
    if material is None or not material.use_nodes:return None
    outputs=[n for n in material.node_tree.nodes if n.bl_idname=='ShaderNodeOutputMaterial'and n.is_active_output]
    if len(outputs)!=1:return None
    out=outputs[0]
    if out.inputs['Volume'].is_linked or out.inputs['Displacement'].is_linked or len(out.inputs['Surface'].links)!=1:return None
    root=out.inputs['Surface'].links[0].from_node
    def transparent(node):
        if node.bl_idname!='ShaderNodeBsdfTransparent'or any(x.is_linked for x in node.inputs):return None
        rgba=[float(x)for x in node.inputs['Color'].default_value]
        return rgba if all(math.isfinite(x)and 0<=x<=1 for x in rgba)and rgba[3]==1. else None
    tint=transparent(root)
    if tint is not None:
        return {'contract':'NATIVE_CONSTANT_UNREFRACTED_TRANSPARENT_TINT_R02','transparent_node':root.name,'tint_rgba':tint,
                'opaque_branch':None,'refraction':False,'volume':False,'displacement':False,'factor_graph':[]}
    if root.bl_idname!='ShaderNodeMixShader'or len(root.inputs[1].links)!=1 or len(root.inputs[2].links)!=1:return None
    branches=[root.inputs[i].links[0].from_node for i in(1,2)];tints=[transparent(n)for n in branches]
    if sum(t is not None for t in tints)!=1:return None
    index=0 if tints[0]is not None else 1;opaque=branches[1-index]
    if opaque.bl_idname!='ShaderNodeBsdfPrincipled':return None
    if (opaque.inputs['Alpha'].is_linked or opaque.inputs['Alpha'].default_value!=1.
            or opaque.inputs['Transmission Weight'].is_linked or opaque.inputs['Transmission Weight'].default_value!=0.):return None
    graph=[];seen=set()
    def factor(socket):
        if not socket.is_linked:
            value=float(socket.default_value)
            if not math.isfinite(value):raise ValueError('Nonfinite native Fresnel factor')
            return {'constant':value}
        if len(socket.links)!=1:raise ValueError('Ambiguous native Fresnel factor')
        link=socket.links[0];node=link.from_node;key=(node.as_pointer(),link.from_socket.name)
        if key in seen:raise ValueError('Cyclic native Fresnel graph')
        seen.add(key)
        if node.bl_idname=='ShaderNodeNewGeometry'and link.from_socket.name=='Backfacing':
            row={'node':node.name,'type':node.bl_idname,'output':'Backfacing'}
        elif node.bl_idname=='ShaderNodeMath'and node.operation in{'ADD','MULTIPLY'}:
            row={'node':node.name,'type':node.bl_idname,'operation':node.operation,'use_clamp':bool(node.use_clamp),
                 'inputs':[factor(node.inputs[i])for i in(0,1)]}
        elif node.bl_idname=='ShaderNodeFresnel'and link.from_socket.name=='Fac'and not node.inputs['Normal'].is_linked:
            row={'node':node.name,'type':node.bl_idname,'ior':factor(node.inputs['IOR']),
                 'normal_default':[float(x)for x in node.inputs['Normal'].default_value]}
        else:raise ValueError('Unproved native thin-sheet factor graph')
        graph.append(row);seen.remove(key);return{'node':node.name,'socket':link.from_socket.name}
    try:binding=factor(root.inputs[0])
    except(ValueError,TypeError):return None
    if not root.inputs[0].is_linked and not 0<=root.inputs[0].default_value<=1:return None
    return {'contract':'NATIVE_UNREFRACTED_TINT_PLUS_ORIGINAL_OPAQUE_FRESNEL_R02','mix_node':root.name,
            'transparent_node':branches[index].name,'tint_rgba':tints[index],'opaque_branch':2-index,
            'opaque_node':opaque.name,'factor_binding':binding,'factor_graph':graph,
            'refraction':False,'volume':False,'displacement':False,
            'original_factor_geometry_and_backface_graph_copied_exactly':True}

def scalar_alpha_material(material):
    """A scalar-opacity surface, never a glass/transmission/name whitelist."""
    if material is None or not material.use_nodes:return None
    outputs=[n for n in material.node_tree.nodes if n.bl_idname=='ShaderNodeOutputMaterial' and n.is_active_output]
    if len(outputs)!=1:return None
    output=outputs[0]
    if output.inputs['Volume'].is_linked or output.inputs['Displacement'].is_linked:return None
    surface=output.inputs['Surface']
    if len(surface.links)!=1:return None
    node=surface.links[0].from_node
    if node.bl_idname!='ShaderNodeBsdfPrincipled':return None
    a,t=node.inputs['Alpha'],node.inputs['Transmission Weight']
    if a.is_linked or t.is_linked or t.default_value!=0:return None
    if 'Weight'in node.inputs and (node.inputs['Weight'].is_linked or node.inputs['Weight'].default_value!=0):return None
    alpha=float(a.default_value)
    if not math.isfinite(alpha)or not 0<=alpha<=1:return None
    return {'contract':CONTRACT,'material':material.name,'surface_node':node.name,'alpha':alpha,
            'alpha_linked':False,'transmission_weight':0.,'volume':False,'displacement':False,
            'refractive_or_colored_transmission':False}


def preflight(scene,actors,environment,core,path=None):
    report={'schema':'CAR_NATIVE_UNREFRACTED_TRANSPORT_PREFLIGHT_R02','frame':scene.frame_current,
            'module_sha256':core.sha(__file__),'core_module_sha256':core.sha(core.__file__),
            'refraction_supported':False,'unrefracted_tinted_thin_sheet_supported':True,'status':'IN_PROGRESS',
            'unsupported_materials':[],'native_material_classifications':[]}
    classes={}
    try:
        if scene.render.film_transparent:
            raise ValueError('The original full environment must be opaque')
        if scene.world and scene.world.use_nodes:
            outputs=[n for n in scene.world.node_tree.nodes if n.bl_idname=='ShaderNodeOutputWorld' and n.is_active_output]
            if len(outputs)!=1 or outputs[0].inputs['Volume'].is_linked:
                raise ValueError('No native alpha contract for ambiguous or volumetric world')
        if len([layer for layer in scene.view_layers if layer.use])!=1:
            raise ValueError('Native transport layers require one enabled original view layer')
        report['original_world_volume_absent']=True
        actor_materials=[]
        for obj in actors:
            if not obj.material_slots:
                raise ValueError('Native alpha actors require explicit opaque emission materials')
            for slot in obj.material_slots:
                material=slot.material
                if material is None or not material.use_nodes:
                    raise ValueError('Native alpha actor material is not a source emission')
                outputs=[n for n in material.node_tree.nodes if n.bl_idname=='ShaderNodeOutputMaterial'and n.is_active_output]
                if len(outputs)!=1 or outputs[0].inputs['Volume'].is_linked or outputs[0].inputs['Displacement'].is_linked:
                    raise ValueError('Native alpha actor material has unsupported volume/displacement')
                surface=outputs[0].inputs['Surface']
                if len(surface.links)!=1 or surface.links[0].from_node.bl_idname!='ShaderNodeEmission':
                    raise ValueError('Native alpha actor must retain its opaque calibrated emission')
                actor_materials.append({'object':obj.name,'material':material.name,'surface':'DIRECT_OPAQUE_EMISSION'})
        report['actor_original_emission_materials']=actor_materials
        bounds,actor_rows=core.actor_projection_envelope(scene,actors)
        report.update(actor_bounds=bounds,actor_envelopes=actor_rows,
                      static_projection={'camera_type':scene.camera.data.type,'dof':False,'motion_blur':False})
        for obj in environment:
            modes=[];bad=set()
            for index,slot in enumerate(obj.material_slots):
                material=slot.material
                if material and material.use_nodes and any(n.bl_idname=='ShaderNodeOutputMaterial'and n.is_active_output and n.inputs['Displacement'].is_linked for n in material.node_tree.nodes):
                    raise ValueError('Native transport holdouts cannot replace displaced material geometry: '+obj.name)
                if core.opaque_material(slot.material):mode={'mode':'OPAQUE'}
                elif identity_transparent_material(slot.material):
                    mode={'mode':'UNIT_TRANSPARENT','proof':identity_transparent_material(slot.material)}
                else:
                    alpha=scalar_alpha_material(slot.material)
                    if alpha is not None:mode={'mode':'SCALAR_ALPHA','proof':alpha}
                    else:
                        thin=native_thin_sheet_material(slot.material)
                        if thin is not None:mode={'mode':'NATIVE_UNREFRACTED_THIN_SHEET','proof':thin}
                        else:mode={'mode':'UNSUPPORTED'};bad.add(index)
                modes.append(mode)
            if obj.type in {'VOLUME','CURVES','POINTCLOUD'}:bad=set(range(max(1,len(modes))))
            classes[obj.name]=modes
            report['native_material_classifications'].append({'object':obj.name,'slots':modes})
            if bad:
                row={'object':obj.name,'material_indices':sorted(bad),
                     'materials':[s.material.name if s.material else None for s in obj.material_slots]}
                report['unsupported_materials'].append(row)
                proof=unsupported_triangle_proof(scene,obj,bad,bounds,core,actor_rows)
                row.update(proof=proof,could_occlude_actor=not proof['proven_no_foreground_overlap'])
                if row['could_occlude_actor']:raise RuntimeError('Unsupported foreground optical material: '+obj.name)
        report['status']='NATIVE_UNREFRACTED_TRANSPORT_SUPPORTED_ALL_OTHER_SURFACES_SEPARATED'
        return classes,report
    except Exception as exc:
        report.update(status='REJECTED_BEFORE_NATIVE_BEAUTY',error=str(exc));raise
    finally:
        if path is not None:Path(path).write_text(json.dumps(report,indent=2)+'\n')


def compose(core,environment,black_base,actor):
    import numpy as np
    if any(a.shape!=environment.shape or a.shape[-1]!=4 or not np.isfinite(a).all()for a in(environment,black_base,actor)):
        raise ValueError('Native transport dimensions or finite channels differ')
    if any((a[...,3]<.99999).any()for a in(environment,black_base)):
        raise ValueError('Original environment and native camera-black base must be opaque')
    alpha=actor[...,3:4]
    if ((alpha<0)|(alpha>1)).any():raise ValueError('Invalid native transported alpha')
    def linear(x):return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
    summed=linear(black_base[...,:3])+linear(actor[...,:3])*alpha
    rgb=np.where(summed<=.0031308,summed*12.92,1.055*np.power(np.maximum(summed,0),1/2.4)-.055)
    rgb=np.where(alpha==0,environment[...,:3],rgb)
    return np.concatenate((np.clip(rgb,0,1),np.ones_like(alpha)),axis=2),{
        'maximum_native_actor_alpha':float(alpha.max()),'minimum_native_actor_alpha':float(alpha.min()),
        'actor_visible_pixels':int(np.count_nonzero(alpha>0)),
        'actor_partial_pixels':int(np.count_nonzero((alpha>0)&(alpha<1))),
        'maximum_native_additive_linear_radiance':float(summed.max()),
        'zero_actor_coverage_environment_channels_preserved':bool(np.array_equal(rgb[alpha[...,0]==0],environment[...,:3][alpha[...,0]==0])),
        'native_rendered_channels_only':True,'colored_background_complement_approximated':False,
        'native_original_background_and_reflections_in_black_base':True}




def render_layers(scene,actors,directory,core):
    """Generic native fixture primitive; production must retain its outer gate."""
    import bpy
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    def state():
        value=core.native_state(scene)
        value['native_alpha_render_controls']={'cycles_denoising':bool(scene.cycles.use_denoising),
            'view_layer_denoising':{layer.name:bool(layer.cycles.use_denoising)for layer in scene.view_layers}}
        return value
    before=state();original_world=scene.world
    environment=[o for o in scene.objects if o not in actors and o.type in core.RENDERABLE and not o.hide_render]
    classes,preflight_report=preflight(scene,actors,environment,core,directory/'preflight.json')
    if state()!=before:raise RuntimeError('Alpha preflight mutated the native scene')
    (directory/'state.before.json').write_text(json.dumps(before,indent=2)+'\n')
    originals={};data_originals={};temporary=[];timings=[];passes=[]
    byname={r['name']:r for r in before['objects']}
    def remember(obj):
        if obj.name not in originals:originals[obj.name]=[(s.link,s.material)for s in obj.material_slots]
        if obj.data.as_pointer()not in data_originals:data_originals[obj.data.as_pointer()]=(obj.data,list(obj.data.materials))
    def restore_slots(names=None):
        for name,slots in originals.items():
            if names is not None and name not in names:continue
            for slot,(link,material)in zip(scene.objects[name].material_slots,slots):slot.link=link;slot.material=material
    def basic(name,kind):
        m=bpy.data.materials.new(name);m.use_nodes=True;m.node_tree.nodes.clear();temporary.append(m)
        n=m.node_tree.nodes.new(kind);out=m.node_tree.nodes.new('ShaderNodeOutputMaterial');m.node_tree.links.new(n.outputs[0],out.inputs['Surface']);return m
    def alpha_holdout(alpha):
        m=basic('CAR native scalar-opacity holdout','ShaderNodeHoldout');nt=m.node_tree;hold=next(n for n in nt.nodes if n.bl_idname=='ShaderNodeHoldout');out=next(n for n in nt.nodes if n.bl_idname=='ShaderNodeOutputMaterial')
        transparent=nt.nodes.new('ShaderNodeBsdfTransparent');mix=nt.nodes.new('ShaderNodeMixShader');mix.inputs[0].default_value=alpha
        nt.links.new(transparent.outputs[0],mix.inputs[1]);nt.links.new(hold.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],out.inputs['Surface']);return m
    def camera_black(material):
        if material is None or not material.use_nodes:raise ValueError('Native actor requires its original node material')
        m=material.copy();m.name='CAR camera-only black '+material.name;temporary.append(m);nt=m.node_tree
        outs=[n for n in nt.nodes if n.bl_idname=='ShaderNodeOutputMaterial'and n.is_active_output]
        if len(outs)!=1 or len(outs[0].inputs['Surface'].links)!=1:raise ValueError('Ambiguous native actor surface')
        out=outs[0];original=out.inputs['Surface'].links[0].from_socket
        hold=nt.nodes.new('ShaderNodeEmission');hold.inputs['Color'].default_value=(0,0,0,1);hold.inputs['Strength'].default_value=0.;path=nt.nodes.new('ShaderNodeLightPath');mix=nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(path.outputs['Is Camera Ray'],mix.inputs[0]);nt.links.new(original,mix.inputs[1]);nt.links.new(hold.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],out.inputs['Surface']);return m
    def render(kind,name):
        for obj in actors:
            row=byname[obj.name]
            if any(bool(getattr(obj,key))!=row['ray_flags'][key]for key in core.RAY_FLAGS if key!='visible_camera'):
                raise RuntimeError('Native alpha pass altered original actor shadow/reflection ray flags')
        path=directory/name;scene.render.filepath=str(path);started=time.monotonic();bpy.ops.render.render(write_still=True);elapsed=time.monotonic()-started
        timings.append(elapsed);passes.append({'kind':kind,'file':path.name,'sha256':core.sha(path),'bytes':path.stat().st_size,'render_seconds':round(elapsed,6),
            'cycles_denoising':bool(scene.cycles.use_denoising),'actor_non_camera_flags_preserved':True})
    try:
        scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA';scene.render.image_settings.color_depth='16';scene.render.image_settings.color_management='FOLLOW_SCENE'
        scene.render.use_compositing=False;scene.render.use_sequencer=False;scene.render.film_transparent=False
        for obj in actors:obj.visible_camera=False
        render(KINDS[0],'environment_original.png')
        # Independent denoising of a transparent RGB contribution changes its
        # edge radiance without changing native alpha. A direct native fixture
        # measured24/255 spill. Keep original opaque rendering unchanged and
        # retain raw native samples for both additive contributions.
        scene.cycles.use_denoising=False
        for row in before['objects']:
            obj=scene.objects[row['name']];obj.visible_camera=row['ray_flags']['visible_camera']
        material_cache={}
        for obj in actors:
            remember(obj)
            for slot in obj.material_slots:
                material=slot.material;key=material.as_pointer()if material else None
                if key not in material_cache:material_cache[key]=camera_black(material)
                slot.link='OBJECT';slot.material=material_cache[key]
        scene.render.film_transparent=False
        render(KINDS[1],'environment_actor_black.png')
        restore_slots({o.name for o in actors})
        core.set_view(scene,core.STANDARD)
        scene.render.film_transparent=True
        hold=basic('CAR native opaque holdout','ShaderNodeHoldout');transparent=basic('CAR native unit transparency','ShaderNodeBsdfTransparent');alpha_cache={}
        for obj in environment:
            if not hasattr(obj.data,'materials'):raise ValueError('Unproved environment renderable:'+obj.name)
            remember(obj)
        for obj in environment:
            modes=classes[obj.name]
            if not modes:
                if not obj.material_slots:obj.data.materials.append(hold)
                continue
            for index,mode in enumerate(modes):
                if mode['mode']=='OPAQUE':replacement=hold
                elif mode['mode']=='SCALAR_ALPHA':
                    alpha=mode['proof']['alpha']
                    if alpha not in alpha_cache:alpha_cache[alpha]=alpha_holdout(alpha)
                    replacement=alpha_cache[alpha]
                elif mode['mode']=='NATIVE_UNREFRACTED_THIN_SHEET':
                    replacement=obj.material_slots[index].material.copy();temporary.append(replacement)
                    proof=mode['proof']
                    if proof['opaque_branch']is not None:
                        nt=replacement.node_tree;mix=nt.nodes[proof['mix_node']]
                        native_holdout=nt.nodes.new('ShaderNodeHoldout')
                        nt.links.new(native_holdout.outputs[0],mix.inputs[proof['opaque_branch']])
                else:replacement=transparent
                obj.material_slots[index].link='OBJECT';obj.material_slots[index].material=replacement
        render(KINDS[2],'actor_standard_transport.png')
    finally:
        for data,materials in data_originals.values():
            if not materials:data.materials.clear()
            elif list(data.materials)!=materials:raise RuntimeError('Native shared data-material slots changed')
        restore_slots()
        for row in before['objects']:
            obj=scene.objects[row['name']];obj.is_holdout=row['is_holdout']
            for key,value in row['ray_flags'].items():setattr(obj,key,value)
        for material in temporary:bpy.data.materials.remove(material)
        core.set_view(scene,before['view']);r=before['render']
        scene.cycles.use_denoising=before['native_alpha_render_controls']['cycles_denoising']
        for key in('filepath','film_transparent','use_compositing','use_sequencer'):setattr(scene.render,key,r[key])
        for key,recordkey in(('file_format','format'),('color_mode','mode'),('color_depth','depth'),('color_management','color_management')):setattr(scene.render.image_settings,key,r[recordkey])
        after=state();(directory/'state.after.json').write_text(json.dumps(after,indent=2)+'\n')
        if before!=after or scene.world!=original_world:raise RuntimeError('Three native transport passes did not restore exact original state')
    composite_started=time.monotonic()
    images=[core.read_native_png(directory/row['file'])for row in passes]
    composite,metrics=compose(core,*images)
    path=directory/'composite.png';core.write_display_png(path,composite)
    result={'schema':'CAR_NATIVE_UNREFRACTED_TRANSPORT_THREE_PASS_FIXTURE_R02','native_scene_renders':3,'passes':passes,
            'render_seconds':round(sum(p['render_seconds']for p in passes),6),'native_state_restored_exactly':True,
            'state_before_sha256':core.canonical(before),'state_after_sha256':core.canonical(after),
            'alpha_metrics':metrics,'composition_space':COMPOSITION,'composite_sha256':core.sha(path),
            'denoising_policy':DENOISING_POLICY,'original_environment_denoising_preserved':True,
            'actor_non_camera_ray_flags_preserved_in_every_pass':True,
            'composite_seconds':round(time.monotonic()-composite_started,6),
            'refraction_supported':False,'unrefracted_tinted_thin_sheet_supported':True,'visual_pass':False}
    (directory/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');return result


def render_production(scene,frame,png,output,snapshot,activation,declaration,core):
    """The caller has already checked its original gate and reopened scene."""
    import os
    if (os.environ.get('GITHUB_ACTIONS')!='true' or frame not in FRAMES
            or declaration.get('scope')!=core.PRODUCTION_SCOPE
            or declaration.get('shot_id')!=('V01_S10' if 204<=frame<=217 else 'V01_S22')
            or declaration.get('native_optical_method')!=method_for_frame(frame)
            or declaration.get('native_alpha_layer_helper_sha256')!=core.sha(__file__)
            or declaration.get('consumed_environment_activation')!=core.production_activation(activation)):
        raise ValueError('Native alpha layers require exact source-bound S10/S22 production admission')
    output=Path(output);png=Path(png);saved=output/'scenes'/snapshot['file']
    if core.sha(saved)!=snapshot['sha256']:
        raise ValueError('Original saved scene changed before three native transport passes')
    actors=[scene.objects[name]for name in declaration['actor_objects']]
    directory=output/'receipts/display_split'/('F%06d'%frame)
    layer=render_layers(scene,actors,directory,core)
    if core.sha(saved)!=snapshot['sha256']:
        raise RuntimeError('Three native transport passes changed the original saved scene bytes')
    before=json.loads((directory/'state.before.json').read_text())
    if before['render']['depth']!='8' or before['render']['mode']!='RGB':
        raise ValueError('Native final PNG profile must remain original8-bitRGB')
    png.write_bytes((directory/'composite.png').read_bytes())
    retained=directory/'composite_before_finishing.png';retained.write_bytes(png.read_bytes())
    preflight_path=directory/'preflight.json';preflight=json.loads(preflight_path.read_text())
    if layer['alpha_metrics']['actor_visible_pixels']==0 or not layer['alpha_metrics']['zero_actor_coverage_environment_channels_preserved']:
        raise RuntimeError('Native transport composite lacks the required actor/environment coverage')
    passes=[dict(row,file=str((directory/row['file']).relative_to(output)))for row in layer['passes']]
    result={'schema':core.SCHEMA,'frame':frame,'scope':core.PRODUCTION_SCOPE,
        'native_optical_method':method_for_frame(frame),'native_alpha_layer_helper_sha256':core.sha(__file__),
        'production_actors':True,'pose_diagnostic_only':False,'consumed_environment_activation':activation,
        'original_saved_scene':snapshot['file'],'original_saved_scene_sha256':snapshot['sha256'],
        'original_saved_scene_preserved':True,'state_before_sha256':layer['state_before_sha256'],
        'state_after_sha256':layer['state_after_sha256'],'runtime_state_restored_exactly':True,
        'state_before_file':str((directory/'state.before.json').relative_to(output)),
        'state_after_file':str((directory/'state.after.json').relative_to(output)),
        'native_scene_renders':3,'render_seconds':layer['render_seconds'],'passes':passes,
        'actor_non_camera_ray_flags_preserved':True,'camera_geometry_dof_motion_unchanged':True,
        'unsupported_background_materials':preflight['unsupported_materials'],'transmission_supported':True,
        'constant_scalar_alpha_supported':True,'refraction_supported':False,'unrefracted_tinted_thin_sheet_supported':True,
        'occlusion_preflight_file':str(preflight_path.relative_to(output)),'occlusion_preflight_sha256':core.sha(preflight_path),
        'foreground_unsupported_materials_rejected':True,'alpha_representation':'PNG_UNASSOCIATED_STRAIGHT_CHANNELS',
        'composition_space':COMPOSITION,'alpha_metrics':layer['alpha_metrics'],
        'denoising_policy':DENOISING_POLICY,'original_environment_denoising_preserved':True,
        'composite_seconds':layer['composite_seconds'],'composite_file':str(png.relative_to(output)),
        'composite_sha256':core.sha(png),'retained_composite_file':str(retained.relative_to(output)),
        'retained_composite_sha256':core.sha(retained),'retained_composite_bytes':retained.stat().st_size,
        'reference_pixels_or_ai_generated_images_used':False,'execution_environment':'GITHUB_ACTIONS_BLENDER',
        'visual_pass':False,'motion_pass':False,'contact_pass':False,'environment_gate_pass':False,'final_video_pass':False}
    (directory/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    return result
