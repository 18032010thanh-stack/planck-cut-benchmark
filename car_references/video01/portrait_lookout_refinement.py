"""Scoped S04/S06 phone rear and camera-visible sky candidate.

Actual C114 retains a useful phone silhouette but exposes a pale case/pad and
undersized cyan rear optics. Adjacent108/114/120/124 support a dark bronze pad,
three larger dark lenses, thin metal rings and a larger lower sensor. Only
complete original optical groups are uniformly enlarged about their original
front planes; the case, pose, screen, UVs and foremost optical depth are
preserved. The small added relief extends into the existing rear pad.

The sparse sky palette and small angular cloud groups are native procedural
nodes, fixed in world directions within each shot. An outer Is Camera Ray
switch preserves the entire existing world/light response for all other rays.
No reference image, image generation, new texture or local Blender render is
used. Numerical fits remain candidates until native GitHub image/motion QA.
"""
from pathlib import Path
import hashlib
import json
import math
import struct


SCHEMA = 'V01_PORTRAIT_LOOKOUT_REFINEMENT_V2'
PHONE_SOURCE_SHA = '9f9c02d87206947a692e5a66c7b8f66fe3bdbd44f345d5ac5af540b9500b75a1'
OPTICS = {
    'upper_left': ((.023, .13725-.075), 1.15, .00721),
    'lower_left': ((.023, .12005-.075), 1.15, .00721),
    'middle_right': ((.0058, .12865-.075), 1.20, .00672),
    'flash': ((.0058, .1425-.075), 1.0, .003),
    'sensor': ((.0058, .1147-.075), 1.8, .0021),
    'mic': ((.0008, .1375-.075), 1.0, .0005),
}
EXPECTED_COMPONENTS = {'upper_left':16, 'lower_left':16, 'middle_right':16,
                       'flash':3, 'sensor':4, 'mic':3, 'pad':3}
# Sparse same-patch source/native radiometric ratios, after the pinned AgX
# transform, constrain this gentle native case-value gradient. Its cause in
# the author's scene is unknown; this is an appearance approximation, not a
# claim that the real phone has a painted gradient. Existing normal/BRDF inputs
# and physical lighting remain intact.
CASE_COLORS = ((0.,(.060,.033,.017)), (.12,(.071,.041,.022)),
               (.34,(.092,.052,.026)), (.60,(.124,.069,.037)),
               (.88,(.144,.082,.041)), (1.,(.151,.086,.043)))

# Filled from the durable sparse OCIO/directional fit, not an image sampler.
SKY_SPEC = {4: {'frame': 82,
     'palette': [(0.0, (0.48, 0.54, 0.5)),
                 (0.1634603749883525, [0.2725225860814195, 0.42105245436120387, 0.5123444693203755]),
                 (0.19849124040313443, [0.23451823575924727, 0.399036539809072, 0.4985223179427397]),
                 (0.2864352423855154, [0.1772051855545525, 0.3130982668181689, 0.4552808635876924]),
                 (0.32924084341366977, [0.16158078413303295, 0.28252002642364354, 0.41353475157102715]),
                 (0.363876472431395, [0.14119121947877775, 0.26438515038337623, 0.3894051866172855]),
                 (1.0, (0.035, 0.11, 0.24))],
     'clouds': [{'name': 'left_warm_wisp',
                 'direction': [0.8597622103753035, -0.43076443115874163, 0.27431905959859604],
                 'axis_x': [-0.46418749730991793, -0.8831167113312504, 0.06807967030349227],
                 'axis_y': [-0.2531801492921093, 0.10697117811303807, 0.9614868584944538],
                 'angular_radius': [0.034019393739650135, 0.008257607924717518],
                 'opacity': 0.82,
                 'lobes': [[0, 0, 1, 1], [-0.45, 0.0, 0.55, 0.8], [0.55, 0.15, 0.55, 0.7]],
                 'observed_linear': [0.9173140368680536, 0.5188573251779487, 0.26922419330610925]},
                {'name': 'upper_soft_cumulus',
                 'direction': [0.6673460321023965, -0.6805287360389133, 0.30253910964116054],
                 'axis_x': [-0.7088138222856096, -0.7050399685010186, -0.02239661030037247],
                 'axis_y': [-0.2078511240974871, 0.21989969365575135, 0.9531222560309447],
                 'angular_radius': [0.02016084838208713, 0.02494484673958768],
                 'opacity': 0.58,
                 'lobes': [[0, 0, 0.85, 1], [-0.38, 0.38, 0.7, 0.57], [0.35, -0.28, 0.7, 0.62]],
                 'observed_linear': [0.2699796882555317, 0.32901899942546275, 0.4073297868344393]},
                {'name': 'left_faint_wisp',
                 'direction': [0.8586163807176205, -0.46541156477119855, 0.21487202270327915],
                 'axis_x': [-0.4850943303826944, -0.8731937300537803, 0.04707653794971863],
                 'axis_y': [-0.19614870884948166, 0.08897961839519838, 0.976528704917027],
                 'angular_radius': [0.02409771429291672, 0.005469746017458232],
                 'opacity': 0.46,
                 'lobes': [[0, 0, 1, 1]],
                 'observed_linear': [0.3493620188174261, 0.41043678002871137, 0.4945519517195102]},
                {'name': 'right_small_cloud',
                 'direction': [0.5692992781816631, -0.7577619817185846, 0.3188967088631692],
                 'axis_x': [-0.7847698715396685, -0.6164838989787739, -0.06390501563681156],
                 'axis_y': [-0.1795505308208321, 0.26392849196661383, 0.9476831527521139],
                 'angular_radius': [0.00673613321877633, 0.011437452081907384],
                 'opacity': 0.42,
                 'lobes': [[0, 0, 1, 1]],
                 'observed_linear': [0.23365266703638177, 0.3066847102382222, 0.4049166536581984]}]},
 6: {'frame': 114,
     'palette': [(0.0, (0.38, 0.47, 0.5)),
                 (0.24925967830072845, [0.15532489499041371, 0.2934415172251976, 0.42134085891917794]),
                 (0.2825030218286009, [0.1383865181329714, 0.27395003622469905, 0.4039599562990703]),
                 (0.3515608743760687, [0.11239482194570526, 0.2289926463487348, 0.3558955364461147]),
                 (0.3914229465242017, [0.1021858259064568, 0.20782450479412282, 0.3318933375418474]),
                 (0.42169326285570097, [0.09221900517799254, 0.19474133165254057, 0.3204043329433881]),
                 (1.0, (0.035, 0.1, 0.22))],
     'clouds': [{'name': 'warm_upper_cluster',
                 'direction': [0.7031225305114758, -0.6137620103109418, 0.359047213867773],
                 'axis_x': [-0.6572662935541824, -0.7536574826141607, -0.001190906055676892],
                 'axis_y': [-0.270619260515425, 0.23596634723702786, 0.9333193980678314],
                 'angular_radius': [0.0219685958618462, 0.016161299400868377],
                 'opacity': 0.92,
                 'lobes': [[0, 0, 0.82, 1],
                           [-0.38, -0.12, 0.75, 0.6],
                           [0.38, -0.12, 0.7, 0.56],
                           [0.03, 0.46, 0.5, 0.63]],
                 'observed_linear': [0.363003796428292, 0.2959613824984143, 0.2976226188086668]},
                {'name': 'small_warm_satellite',
                 'direction': [0.7296453320088896, -0.5803318424339592, 0.3617079514398924],
                 'axis_x': [-0.6267279729344645, -0.7791081405945217, 0.014232118633719277],
                 'axis_y': [-0.2816387516496869, 0.22697337625980984, 0.932288957372353],
                 'angular_radius': [0.009924440642047653, 0.006683206706697402],
                 'opacity': 0.72,
                 'lobes': [[0, 0, 1, 1]],
                 'observed_linear': [0.3165069387509931, 0.2916004240771817, 0.35301444105451907]},
                {'name': 'faint_high_right',
                 'direction': [0.6665629122909161, -0.6924715003391522, 0.27600200212370885],
                 'axis_x': [-0.7154452638524338, -0.6982553804299794, -0.024031190809155636],
                 'axis_y': [-0.1948980384681418, 0.19548286824657357, 0.9611457760523966],
                 'angular_radius': [0.006322837451708321, 0.009480787062364247],
                 'opacity': 0.24,
                 'lobes': [[0, 0, 1, 1]],
                 'observed_linear': [0.13672425079683612, 0.26933439104594276, 0.39639662591031377]}]}}


def _sha(value):
    return hashlib.sha256(value).hexdigest()


def _serial(value):
    if isinstance(value,(str,int,float,bool)) or value is None:
        return value
    try:
        return [_serial(v) for v in value]
    except TypeError:
        return str(value)


def _graph_record(tree, original_nodes=None, ignored_input=None):
    nodes=list(tree.nodes) if original_nodes is None else list(original_nodes)
    allowed={node.as_pointer() for node in nodes}
    rows=[]
    for node in nodes:
        row={'name':node.name,'type':node.bl_idname,
             'inputs':[(s.name,_serial(s.default_value)) for s in node.inputs
                       if hasattr(s,'default_value')]}
        for attr in ('operation','blend_type','interpolation_type','noise_dimensions'):
            if hasattr(node,attr):row[attr]=getattr(node,attr)
        if hasattr(node,'image') and node.image:
            row['image']=(node.image.name,node.image.filepath)
        rows.append(row)
    links=sorted((x.from_node.name,x.from_socket.identifier,
                  x.to_node.name,x.to_socket.identifier) for x in tree.links
                 if x.from_node.as_pointer() in allowed
                 and x.to_node.as_pointer() in allowed
                 and x.to_socket!=ignored_input)
    return _sha(json.dumps({'nodes':rows,'links':links},sort_keys=True).encode())


def classify_phone_components(points, polygons):
    """Pure numeric whole-island selection, usable without importing bpy."""
    adjacent=[set() for _ in points]
    for face in polygons:
        for a,b in zip(face,face[1:]+face[:1]):
            adjacent[a].add(b);adjacent[b].add(a)
    seen=set();selected=[];counts={name:0 for name in EXPECTED_COMPONENTS}
    for start in range(len(points)):
        if start in seen:continue
        todo=[start];seen.add(start);ids=[]
        while todo:
            index=todo.pop();ids.append(index)
            for other in adjacent[index]:
                if other not in seen:seen.add(other);todo.append(other)
        lo=tuple(min(points[i][a] for i in ids) for a in range(3))
        hi=tuple(max(points[i][a] for i in ids) for a in range(3))
        centre=tuple((a+b)*.5 for a,b in zip(lo,hi))
        if lo[1]>.00475:
            group=min(OPTICS,key=lambda k:math.hypot(centre[0]-OPTICS[k][0][0],
                                                   centre[2]-OPTICS[k][0][1]))
            point,scale,radius=OPTICS[group]
            if math.hypot(centre[0]-point[0],centre[2]-point[1])>.0031:
                raise RuntimeError('Unknown rear optical island; refuse partial selection')
            radii=sorted(math.hypot(points[i][0]-point[0],points[i][2]-point[1]) for i in ids)
            material=('ring' if radii[len(radii)//2]>.86*radius else 'glass') \
                if group in ('upper_left','lower_left','middle_right') else group
        elif (lo[1]>.0035 and hi[1]<.0051 and lo[2]>.035 and hi[2]<.073
              and hi[0]-lo[0]<.04):
            group,scale,material='pad',1.,'pad'
        else:
            continue
        counts[group]+=1
        selected.append({'group':group,'ids':ids,'scale':scale,'material':material,
                         'bounds_before':[lo,hi]})
    if counts!=EXPECTED_COMPONENTS:
        raise RuntimeError('Rear phone topology differs from locked source: '+repr(counts))
    return selected,counts


def _mesh_hashes(mesh):
    return {
        'topology':_sha(b''.join(struct.pack('<I',len(p.vertices))+
                               struct.pack('<%dI'%len(p.vertices),*p.vertices)
                               for p in mesh.polygons)),
        'uv':_sha(b''.join(struct.pack('<2f',*x.uv) for layer in mesh.uv_layers for x in layer.data)),
        'positions':_sha(b''.join(struct.pack('<3f',*v.co) for v in mesh.vertices)),
    }


def optical_similarity_targets(points, rows):
    """Enlarge complete optical groups without changing their normal frames.

    A positive uniform scale preserves face angles, crease fans and custom
    normal directions. Keeping each group's original maximum Y as its pivot
    retains its foremost optical surface. No custom-normal setter is needed:
    Blender's setter re-encodes every corner and can alter untouched fans.
    """
    targets={};transforms={}
    for group,(centre,scale,_radius) in OPTICS.items():
        if scale==1:continue
        ids=[i for row in rows if row['group']==group for i in row['ids']]
        if not ids:raise RuntimeError('Missing complete optical group '+group)
        front_y=max(points[i][1] for i in ids)
        pivot=(centre[0],front_y,centre[1])
        for i in ids:
            targets[i]=tuple(pivot[a]+(points[i][a]-pivot[a])*scale for a in range(3))
        transforms[group]={'scale_xyz':scale,'pivot':list(pivot),
                           'vertices':len(ids),'front_y_preserved':front_y,
                           'maximum_backing_inset_m':(front_y-min(points[i][1] for i in ids))*(scale-1)}
    return targets,transforms


def _copy_surface(source,name,color=None,metallic=None,roughness=None,specular=None):
    mat=source.copy();mat.name=name
    p=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    for label,value in [('Base Color',None if color is None else (*color,1)),
                        ('Metallic',metallic),('Roughness',roughness),
                        ('Specular IOR Level',specular)]:
        if value is None:continue
        for link in list(p.inputs[label].links):mat.node_tree.links.remove(link)
        p.inputs[label].default_value=value
    mat['source']='Tevy smartphone, CC0-1.0; original normal texture retained'
    mat['status']='CANDIDATE_PENDING_NATIVE_PORTRAIT_QA'
    return mat,p


def _refine_phone(phone):
    import bpy
    root=phone['root']
    if phone.get('diagnostics',{}).get('source_sha256')!=PHONE_SOURCE_SHA:
        raise RuntimeError('Portrait refinement requires the locked Tevy phone')
    body=next(o for o in phone['objects'] if o.type=='MESH' and o.name=='V01 HANDHELD PHONE body')
    screen=next(o for o in phone['objects'] if o.type=='MESH' and o.name=='V01 HANDHELD PHONE screen')
    mesh=body.data;mesh.update()
    bpy.context.view_layer.update()
    old_points=[tuple(v.co) for v in mesh.vertices]
    old_normals=[tuple(n.vector) for n in mesh.corner_normals]
    old_custom_normals=mesh.has_custom_normals
    old_sharp_edges=[edge.use_edge_sharp for edge in mesh.edges]
    old_matrices={o.name:[list(row) for row in o.matrix_world] for o in [root]+phone['objects']+list(phone['anchors'].values())}
    before=_mesh_hashes(mesh);screen_before=_mesh_hashes(screen.data)
    source_mat=mesh.materials[0];source_mat_before=_graph_record(source_mat.node_tree)
    rows,counts=classify_phone_components(old_points,[list(p.vertices) for p in mesh.polygons])
    by_vertex={i:row for row in rows for i in row['ids']}
    bounds_before=[[min(p[a] for p in old_points) for a in range(3)],
                   [max(p[a] for p in old_points) for a in range(3)]]

    bronze_slot=next(i for i,m in enumerate(mesh.materials)
                     if m and m.name.startswith('V01 handheld phone bronze rear'))
    case,p=_copy_surface(mesh.materials[bronze_slot],'V01 portrait observed bronze case')
    n,l=case.node_tree.nodes,case.node_tree.links
    for link in list(p.inputs['Base Color'].links):l.remove(link)
    coords=n.new('ShaderNodeTexCoord');split=n.new('ShaderNodeSeparateXYZ')
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.interpolation='LINEAR'
    for element in list(ramp.color_ramp.elements)[1:]:ramp.color_ramp.elements.remove(element)
    for i,(height,color) in enumerate(CASE_COLORS):
        element=ramp.color_ramp.elements[0] if i==0 else ramp.color_ramp.elements.new(height)
        element.position=height;element.color=(*color,1)
    l.new(coords.outputs['Generated'],split.inputs[0]);l.new(split.outputs['Z'],ramp.inputs[0])
    l.new(ramp.outputs['Color'],p.inputs['Base Color']);mesh.materials[bronze_slot]=case
    recipes={'pad':((.028,.015,.006),.68,.21,.35),
             'ring':((.16,.115,.065),.88,.19,.5),
             'glass':((.0018,.0022,.0028),0.,.16,.20),
             'sensor':((.0025,.0022,.0018),0.,.25,.20),
             'mic':((.002,.002,.002),0.,.40,.20)}
    slots={}
    for name,(color,metal,rough,spec) in recipes.items():
        material,shader=_copy_surface(source_mat,'V01 portrait rear '+name,color,metal,rough,spec)
        if 'Coat Weight' in shader.inputs:shader.inputs['Coat Weight'].default_value=.04 if name=='glass' else .10
        slots[name]=len(mesh.materials);mesh.materials.append(material)
    targets,similarities=optical_similarity_targets(old_points,rows)
    for i,point in targets.items():mesh.vertices[i].co=point
    assigned={key:0 for key in slots}
    for poly in mesh.polygons:
        selected=[by_vertex.get(i) for i in poly.vertices]
        if not any(selected):continue
        if any(row is not selected[0] for row in selected):
            raise RuntimeError('Rear component crossed a polygon; refusing partial material edit')
        kind=selected[0]['material']
        if kind in slots:poly.material_index=slots[kind];assigned[kind]+=1
    # Do not call normals_split_custom_set: Blender 4.3.2 reconstructs and
    # quantizes the entire mesh's normal fans, including untouched geometry.
    # Positive similarities leave each selected group's local normal-space
    # directions invariant, so the original encoded custom normals stay valid.
    mesh.update()
    protected_loops=[loop.index for loop in mesh.loops if loop.vertex_index not in targets]
    errors=[(math.dist(tuple(mesh.corner_normals[i].vector),old_normals[i]),i)
            for i in protected_loops]
    normal_error,worst_loop=max(errors,default=(0.,-1))
    if normal_error>.001:
        raise RuntimeError('Unselected phone normal drift exceeds unchanged .001 bound: '
                           f'error={normal_error:.9g}, loop={worst_loop}, '
                           f'vertex={mesh.loops[worst_loop].vertex_index}; no normal setter was used')
    if old_custom_normals!=mesh.has_custom_normals or old_sharp_edges!=[edge.use_edge_sharp for edge in mesh.edges]:
        raise RuntimeError('Phone encoded-normal presence or crease flags changed')
    for obj in phone['objects']:
        if not obj.name.startswith('V01 PHONE REAR '):continue
        material,_=_copy_surface(obj.data.materials[0],'V01 portrait subdued rear identity',(.022,.012,.0055))
        obj.data.materials[0]=material
    bpy.context.view_layer.update()
    after=_mesh_hashes(mesh)
    for key in ('topology','uv'):
        if before[key]!=after[key]:raise RuntimeError('Phone topology or UV changed')
    if screen_before!=_mesh_hashes(screen.data) or source_mat_before!=_graph_record(source_mat.node_tree):
        raise RuntimeError('Front phone screen/source material was changed')
    if any(tuple(v.co)!=old_points[i] for i,v in enumerate(mesh.vertices)
           if i not in by_vertex or by_vertex[i]['scale']==1):
        raise RuntimeError('Non-optical phone vertices changed')
    bounds_after=[[min(v.co[a] for v in mesh.vertices) for a in range(3)],
                  [max(v.co[a] for v in mesh.vertices) for a in range(3)]]
    if bounds_before!=bounds_after:raise RuntimeError('Outer phone bounds changed')
    if old_matrices!={o.name:[list(row) for row in o.matrix_world] for o in [root]+phone['objects']+list(phone['anchors'].values())}:
        raise RuntimeError('Phone pose, identity, screen or contact anchor moved')
    return {'source_sha256':PHONE_SOURCE_SHA,'component_counts':counts,
            'radial_scale_by_group':{k:v[1] for k,v in OPTICS.items()},
            'material_face_counts':assigned,'bounds_before':bounds_before,'bounds_after':bounds_after,
            'mesh_before':before,'mesh_after':after,'front_screen_and_source_material_unchanged':True,
            'case_vertices_pose_and_contact_anchors_unchanged':True,
            'unselected_normal_encoding_max_error':normal_error,
            'unselected_normal_checked_corners':len(protected_loops),
            'unselected_normal_bound':.001,'normal_setter_called':False,
            'custom_normal_presence_and_crease_flags_unchanged':True,
            'optical_similarity_transforms':similarities,
            'normal_method':'Original encoded custom normals retained; positive group-wide uniform scale about original foremost optical planes, no normal rewriting',
            'case_gradient_basis':'Four unobscured same-frame C114/reference color patches; appearance candidate, underlying source lighting cause unknown',
            'status':'CANDIDATE_PENDING_GITHUB_S04_S06_PHONE_QA'}


def _math(nodes,links,operation,a,b=None):
    node=nodes.new('ShaderNodeMath');node.operation=operation
    for i,value in enumerate((a,b)):
        if value is None:continue
        if isinstance(value,(int,float)):node.inputs[i].default_value=value
        else:links.new(value,node.inputs[i])
    return node.outputs[0]


def _vector(nodes,links,operation,a,b):
    node=nodes.new('ShaderNodeVectorMath');node.operation=operation
    for i,value in enumerate((a,b)):
        if isinstance(value,(tuple,list)):node.inputs[i].default_value=value
        else:links.new(value,node.inputs[i])
    return node.outputs['Value'] if operation=='DOT_PRODUCT' else node.outputs['Vector']


def _palette_at(rows,height):
    if height<=rows[0][0]:return rows[0][1]
    if height>=rows[-1][0]:return rows[-1][1]
    for (a,ca),(b,cb) in zip(rows,rows[1:]):
        if a<=height<=b:
            t=(height-a)/(b-a);return tuple(x+(y-x)*t for x,y in zip(ca,cb))


def _refine_sky(scene,shot):
    world=scene.world
    if world is None or not world.use_nodes:raise RuntimeError('Expected native lookout world')
    n,l=world.node_tree.nodes,world.node_tree.links
    output=next(node for node in n if node.type=='OUTPUT_WORLD' and node.is_active_output)
    if len(output.inputs['Surface'].links)!=1:raise RuntimeError('Expected a single original world surface')
    old_surface=output.inputs['Surface'].links[0].from_socket;old_nodes=list(n)
    graph_before=_graph_record(world.node_tree,old_nodes,output.inputs['Surface'])
    spec=SKY_SPEC[shot];coords=n.new('ShaderNodeTexCoord');coords.name='Portrait fixed world sky directions'
    split=n.new('ShaderNodeSeparateXYZ');l.new(coords.outputs['Generated'],split.inputs[0])
    base=n.new('ShaderNodeValToRGB');base.name='Portrait sparse measured blue altitude field'
    base.color_ramp.interpolation='LINEAR'
    for element in list(base.color_ramp.elements)[1:]:base.color_ramp.elements.remove(element)
    for i,(height,color) in enumerate(spec['palette']):
        element=base.color_ramp.elements[0] if i==0 else base.color_ramp.elements.new(height)
        element.position=height;element.color=(*color,1)
    l.new(split.outputs['Z'],base.inputs[0]);current=base.outputs['Color']
    noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=190.
    noise.inputs['Detail'].default_value=2.3;noise.inputs['Roughness'].default_value=.64
    l.new(coords.outputs['Generated'],noise.inputs['Vector'])
    texture=n.new('ShaderNodeMapRange');texture.clamp=True
    for key,val in [('From Min',.2),('From Max',.8),('To Min',.70),('To Max',1.)]:texture.inputs[key].default_value=val
    l.new(noise.outputs['Fac'],texture.inputs['Value'])
    for cloud in spec['clouds']:
        delta=_vector(n,l,'SUBTRACT',coords.outputs['Generated'],cloud['direction'])
        x=_math(n,l,'DIVIDE',_vector(n,l,'DOT_PRODUCT',delta,cloud['axis_x']),cloud['angular_radius'][0])
        y=_math(n,l,'DIVIDE',_vector(n,l,'DOT_PRODUCT',delta,cloud['axis_y']),cloud['angular_radius'][1])
        mask=None
        for dx,dy,rx,ry in cloud['lobes']:
            px=_math(n,l,'DIVIDE',_math(n,l,'SUBTRACT',x,dx),rx)
            py=_math(n,l,'DIVIDE',_math(n,l,'SUBTRACT',y,-dy),ry)
            radius=_math(n,l,'ADD',_math(n,l,'MULTIPLY',px,px),_math(n,l,'MULTIPLY',py,py))
            fade=n.new('ShaderNodeMapRange');fade.clamp=True;fade.interpolation_type='SMOOTHERSTEP'
            for key,val in [('From Min',0.),('From Max',1.),('To Min',1.),('To Max',0.)]:fade.inputs[key].default_value=val
            l.new(radius,fade.inputs['Value'])
            mask=fade.outputs['Result'] if mask is None else _math(n,l,'MAXIMUM',mask,fade.outputs['Result'])
        mask=_math(n,l,'MULTIPLY',_math(n,l,'MULTIPLY',mask,texture.outputs['Result']),cloud['opacity'])
        background=_palette_at(spec['palette'],cloud['direction'][2])
        expected_alpha=max(.2,.85*cloud['opacity'])
        tint=tuple(max(0.,(c-(1-expected_alpha)*b)/expected_alpha) for c,b in zip(cloud['observed_linear'],background))
        mix=n.new('ShaderNodeMixRGB');mix.name='Portrait small cloud '+cloud['name']
        mix.inputs[2].default_value=(*tint,1);l.new(mask,mix.inputs[0]);l.new(current,mix.inputs[1]);current=mix.outputs[0]
    visible=n.new('ShaderNodeBackground');visible.name='Portrait camera-only blue and small clouds'
    visible.inputs['Strength'].default_value=1.;l.new(current,visible.inputs['Color'])
    path=n.new('ShaderNodeLightPath');choose=n.new('ShaderNodeMixShader')
    choose.name='Portrait camera-only override, original physical world preserved'
    l.new(path.outputs['Is Camera Ray'],choose.inputs[0]);l.new(old_surface,choose.inputs[1])
    l.new(visible.outputs[0],choose.inputs[2]);l.new(choose.outputs[0],output.inputs['Surface'])
    if graph_before!=_graph_record(world.node_tree,old_nodes,output.inputs['Surface']):
        raise RuntimeError('Original physical world nodes or connections changed')
    return {'camera_ray_only':True,'original_world_graph_preserved_sha256':graph_before,
            'original_physical_surface':old_surface.node.name,
            'world_fixed_cloud_groups':[c['name'] for c in spec['clouds']],
            'palette_scene_linear':spec['palette'],'source_anchor_frame':spec['frame'],
            'camera_following':False,'physical_world_reflections_and_lights_unchanged':True,
            'source_images_or_new_texture_files_used':False,
            'status':'CANDIDATE_PENDING_NATIVE_SKY_AND_CUT_CONTINUITY_QA'}


def refine_portrait_lookout(frame,shot,phone):
    """Call after the native world/camera and build_handheld_phone; S04/S06 only."""
    if shot not in (4,6):return {'schema':SCHEMA,'applied':False,'reason':'OUTSIDE_S04_S06'}
    import bpy
    scene=bpy.context.scene
    if int(scene.frame_current)!=int(frame):raise RuntimeError('Portrait helper requires the same absolute scene frame')
    if not phone or phone.get('root') is None:raise RuntimeError('Missing observed handheld phone')
    module_sha=_sha(Path(__file__).read_bytes())
    if scene.get('portrait_lookout_refinement_json'):
        old=json.loads(scene['portrait_lookout_refinement_json'])
        if old.get('module_sha256')!=module_sha or old.get('frame')!=frame:
            raise RuntimeError('Rebuild scene before applying a different portrait revision')
        return old
    bpy.context.view_layer.update()
    def lights():
        return [(o.name,[list(row) for row in o.matrix_world],o.data.type,o.data.energy,
                 list(o.data.color)) for o in scene.objects if o.type=='LIGHT']
    lighting_before=lights();exposure_before=(scene.view_settings.exposure,scene.view_settings.gamma,
                                              scene.view_settings.view_transform,scene.view_settings.look)
    result={'schema':SCHEMA,'applied':True,'frame':frame,'shot':shot,'module_sha256':module_sha,
            'phone':_refine_phone(phone),'sky':_refine_sky(scene,shot),
            'reference_frames':[72,82,92,108,114,120,124],
            'reference_pixels_used_as_texture':False,'status':'CANDIDATE_NOT_VISUAL_OR_MOTION_PASS'}
    if lights()!=lighting_before or exposure_before!=(scene.view_settings.exposure,scene.view_settings.gamma,
                                                       scene.view_settings.view_transform,scene.view_settings.look):
        raise RuntimeError('Physical lights or display exposure were changed')
    result['physical_light_and_display_state_preserved']=True
    phone['diagnostics']['portrait_lookout_refinement']=result['phone']
    phone['root']['handheld_phone_diagnostics_json']=json.dumps(phone['diagnostics'],sort_keys=True)
    scene['portrait_lookout_refinement_json']=json.dumps(result,sort_keys=True)
    return result
