"""World-space handheld props observed in Video 1, without character drawings.

Phone: Tevy CC0 smartphone, original geometry/optics with bronze rear finish and
whole-component lens rearrangement for the three-lens rear seen in F63-F124.
Cash: older small-portrait USD100 bundle, PD-USGov-money scans; exact series is
unreadable in the film, so the 1990 design is a compatible candidate only.

Neither prop is parented to a camera. Numerical world poses were fitted against
adjacent native reference frames and retain explicit hand/depth uncertainty.
Final grip articulation, actor occlusion and hand-driven motion are deferred to
the character stage. No reference frame pixels are used by any material.
"""
from pathlib import Path
import hashlib
import json
import math

import bpy
from mathutils import Matrix, Vector

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
PHONE_SOURCE_SHA = '9f9c02d87206947a692e5a66c7b8f66fe3bdbd44f345d5ac5af540b9500b75a1'
PHONE_SOURCE_URL = 'https://tevy.dev/models/smartphone'
PHONE_CENTRE = Vector((0,0,.075))
PHONE_UNIFORM_SCALE = 1.6
PHONE_SOURCE_BOUNDS = ((-.0362949,-.00389542,0.),(.0362949,.00639542,.150000006))
CASH_LENGTH, CASH_WIDTH, CASH_THICKNESS = .155956, .066294, .0062
CASH_UNIFORM_SCALE = 1.6
CASH_LOCKS = {
    'currency_usd100_obverse_1990.jpg': '8358d9a51ddfe8faa4401fc50a0769739e11226e5474ef3d0e6b9daef312012b',
    'currency_usd100_reverse_1990.jpg': '401f878677744fc77bae6650eb323dba1ff57196001a1a29dc9029f6e21fd7e9',
}

# Replaced below by numeric world-pose records. Matrices are proper rotations;
# local phone rear is +Y, screen is -Y, long axis +Z. These are not billboards.
from .lookout_portrait import S06_PHONE_POSES
PHONE_POSE_KEYS = {3: [(63,
      [1.8330032864473742, -1.6137364664647098, 0.9254554134594045],
      [[-0.17377277920409598, -0.8367503234317264, -0.5192801916543573],
       [0.5702729233024558, 0.34439112626735874, -0.7457771417094865],
       [0.8028647545855754, -0.4257271994895343, 0.4173302498729783]]),
     (66,
      [1.8396157842133232, -1.6838295335099458, 0.9164601584442177],
      [[-0.17034532120095475, -0.8362117622704596, -0.5212795413072304],
       [0.5710568456561981, 0.3473444173130954, -0.7438050381589385],
       [0.8030420602771298, -0.42438395870008955, 0.4183559549282215]]),
     (69,
      [1.3948120850350387, -1.8375227799105118, 0.9913977687955233],
      [[-0.7783660349791162, -0.609230117230323, 0.15160798082692226],
       [0.5019128776835432, -0.7489238562855892, -0.43266213227153],
       [0.377133635209476, -0.26067551044516873, 0.8887173338288372]])],
 4: [(72,
      [1.636167009354843, -3.4549049425454426, 0.595683832360913],
      [[0.7635985839566491, -0.5676598045960638, -0.3077004205804072],
       [0.5726604853143634, 0.8155382317002037, -0.08341079783111564],
       [0.29829041409156704, -0.11251550507047546, 0.9478201780822235]]),
     (82,
      [1.5367986281549977, -3.424885038299681, 0.48359206811207933],
      [[0.6048830450186722, -0.753651629606002, 0.25714922329487466],
       [0.7909826738765936, 0.531337581591953, -0.3033591666903269],
       [0.09199408391833583, 0.386897396709041, 0.917522475443405]]),
     (92,
      [1.2796983399219732, -3.06811547406767, 0.7188141849425261],
      [[0.9633374991938792, -0.26804918637545044, -0.01142349904108473],
       [0.26067843216630854, 0.9452212079042609, -0.19647804745397238],
       [0.06346351432278174, 0.1862968110609228, 0.9804416762553155]])],
 6: S06_PHONE_POSES}
CASH_POSES = {19: {'position': [1.8032917370219266, -0.09973051846647614, 1.1025438101714653],
      'rotation': [[-0.15289139607595897, -0.9578013362578821, 0.24339437394598756],
                   [0.9828719932057294, -0.12173352635460005, 0.1383603755887865],
                   [-0.10289249718876692, 0.2603796244407171, 0.9600081172565003]]},
 20: {'position': [1.4558876568638057, 0.166978003645827, 0.8072343598984174],
      'rotation': [[0.24418522317963073, -0.665556108567868, -0.7052720348409616],
                   [0.9468232701881261, 0.32077296027634744, 0.025107827182212647],
                   [0.20952153066207052, -0.6738989347843973, 0.7084920281029828]]},
 21: {'position': [1.5040210326062005, -0.18362918450444501, 1.057128649274104],
      'rotation': [[-0.09315483539600226, -0.972187606862062, 0.21488004492311588],
                   [0.9549099436433255, -0.026131928372145286, 0.2957433377958898],
                   [-0.28190277787465035, 0.2327410135394483, 0.9307859283654785]]}}


def _verify(path, expected):
    if not path.is_file():
        raise FileNotFoundError('Missing locked handheld-prop asset: ' + str(path))
    if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
        raise ValueError('Altered handheld-prop source: ' + str(path))


def _empty(name, location=(0,0,0), parent=None):
    ob=bpy.data.objects.new(name,None)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent=parent;ob.location=location
    ob.empty_display_type='PLAIN_AXES';ob.empty_display_size=.015
    ob.hide_render=True
    return ob


def _anchor(name, position, parent, interval, role):
    ob=_empty('V01_HAND_PROP_'+name,position,parent)
    ob['object_id']=name;ob['reference_frame_start']=interval[0];ob['reference_frame_end']=interval[1]
    ob['coordinate_system']=parent.name;ob['role']=role
    ob['status']='STRUCTURAL_CANDIDATE_PENDING_CHARACTER_CONTACT_QA'
    return ob


def _pose(keys,frame):
    if frame<=keys[0][0]:return Vector(keys[0][1]),Matrix(keys[0][2]).to_quaternion()
    if frame>=keys[-1][0]:return Vector(keys[-1][1]),Matrix(keys[-1][2]).to_quaternion()
    for a,b in zip(keys,keys[1:]):
        if a[0]<=frame<=b[0]:
            t=(frame-a[0])/(b[0]-a[0])
            return Vector(a[1]).lerp(Vector(b[1]),t),Matrix(a[2]).to_quaternion().slerp(Matrix(b[2]).to_quaternion(),t)
    raise RuntimeError('Missing observed prop pose interval')


def _material(name,color,roughness=.5,metallic=0):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    p=mat.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Metallic'].default_value=metallic;p.inputs['Roughness'].default_value=roughness
    return mat


def _components(mesh):
    adjacent=[[] for _ in mesh.vertices]
    for edge in mesh.edges:
        a,b=edge.vertices;adjacent[a].append(b);adjacent[b].append(a)
    seen=set();result=[]
    for v in mesh.vertices:
        if v.index in seen:continue
        stack=[v.index];seen.add(v.index);component=[]
        while stack:
            k=stack.pop();component.append(k)
            for n in adjacent[k]:
                if n not in seen:seen.add(n);stack.append(n)
        result.append(component)
    return result


def _adapt_phone_body(ob):
    """Translate complete original camera islands; do not deform lenses."""
    mesh=ob.data
    original=[v.co.copy() for v in mesh.vertices]
    # Source rear camera islands all begin beyond y=.00475. The surrounding
    # pad crosses y=.00385 and is deliberately excluded as a whole component.
    groups={
        'upper_left':((.0058,.13725),(.0230,.13725)),
        'lower_left':((.0058,.12005),(.0230,.12005)),
        'middle_right':((.0230,.13725),(.0058,.12865)),
        'flash':((.021802,.121052),(.0058,.1425)),
        'sensor':((.026201,.116649),(.0058,.1147)),
        'mic':((.027002,.124252),(.0008,.1375)),
    }
    counts={k:{'components':0,'vertices':0} for k in groups}
    optic_ids=set();vertex_group={}
    for ids in _components(mesh):
        lo=Vector(tuple(min(original[i][k] for i in ids) for k in range(3)))
        hi=Vector(tuple(max(original[i][k] for i in ids) for k in range(3)))
        if lo.y<=.00475:continue
        centre=(lo+hi)*.5
        name=min(groups,key=lambda key:(centre.x-groups[key][0][0])**2+(centre.z-groups[key][0][1])**2)
        source,target=groups[name]
        if math.hypot(centre.x-source[0],centre.z-source[1])>.003:
            raise RuntimeError('Unknown smartphone rear component, refusing partial lens deformation')
        offset=Vector((target[0]-source[0],0,target[1]-source[1]))
        for i in ids:
            mesh.vertices[i].co=original[i]+offset;optic_ids.add(i);vertex_group[i]=name
        counts[name]['components']+=1;counts[name]['vertices']+=len(ids)
    if any(counts[key]['vertices']==0 for key in groups):
        raise RuntimeError('Smartphone source optics differ from audited original')
    max_triangle_delta=0.
    for p in mesh.polygons:
        vs=list(p.vertices)
        if len({vertex_group.get(i,'case') for i in vs})>1:
            raise RuntimeError('Phone optical component crosses a face boundary')
        origin=vs[0]
        for i in vs[1:]:
            delta=(mesh.vertices[i].co-mesh.vertices[origin].co)-(original[i]-original[origin])
            max_triangle_delta=max(max_triangle_delta,delta.length)
    if max_triangle_delta>1e-6:
        raise RuntimeError('Phone lens adaptation changed triangle geometry')

    # Keep original textured optical material. A separate material copy changes
    # only the rear case/pad polygons from blue to the observed bronze finish.
    source_mat=mesh.materials[0]
    bronze=source_mat.copy();bronze.name='V01 handheld phone bronze rear, CC0 derivative'
    p=next(n for n in bronze.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    for socket,value in [('Base Color',(.285,.183,.085,1)),('Metallic',.48),('Roughness',.34)]:
        for link in list(p.inputs[socket].links):bronze.node_tree.links.remove(link)
        p.inputs[socket].default_value=value
    if 'Coat Weight' in p.inputs:p.inputs['Coat Weight'].default_value=.16
    bronze['source']='Tevy smartphone, CC0';bronze['adaptation']='Rear bronze finish; source optics retained'
    slot=len(mesh.materials);mesh.materials.append(bronze);rear_faces=0
    for poly in mesh.polygons:
        if not any(i in optic_ids for i in poly.vertices) and min(original[i].y for i in poly.vertices)>.0028:
            poly.material_index=slot;rear_faces+=1
    mesh.update()
    return {'original_vertices':len(mesh.vertices),'original_triangles':sum(len(p.vertices)-2 for p in mesh.polygons),
            'translated_whole_component_groups':counts,'bronze_rear_faces':rear_faces,
            'maximum_triangle_edge_change_m':max_triangle_delta,
            'topology_and_uv_preserved':True,'original_lens_geometry_and_materials_preserved':True,
            'source_axis_convention':'glTF +Y-up -> Blender +Z-up; rear +Y, screen -Y'}


def _phone_identity(parent):
    """Small native rear mark, observed in F108-F124; no image texture."""
    mat=_material('V01 phone dark rear identity',(.075,.043,.021),.31,.2)
    # A restrained bitten-fruit silhouette and separate leaf in the rear plane.
    # Coordinates are original curves, never a traced or pasted reference frame.
    outline=[(-.12,.42),(-.33,.50),(-.52,.39),(-.60,.12),(-.52,-.20),(-.34,-.49),
             (-.16,-.54),(0,-.48),(.16,-.54),(.33,-.48),(.51,-.17),(.36,-.04),
             (.32,.11),(.39,.24),(.55,.34),(.41,.48),(.19,.50),(0,.42)]
    leaf=[(.00,.53),(.09,.76),(.31,.83),(.29,.63),(.12,.52)]
    objects=[]
    for label,points in [('fruit',outline),('leaf',leaf)]:
        curve=bpy.data.curves.new('V01 rear identity '+label,'CURVE');curve.dimensions='2D';curve.fill_mode='BOTH';curve.resolution_u=10
        sp=curve.splines.new('BEZIER');sp.bezier_points.add(len(points)-1);sp.use_cyclic_u=True
        for bp,(x,z) in zip(sp.bezier_points,points):
            bp.co=(x*.0145,-z*.0145,0);bp.handle_left_type='AUTO';bp.handle_right_type='AUTO'
        ob=bpy.data.objects.new('V01 PHONE REAR '+label,curve);bpy.context.scene.collection.objects.link(ob)
        ob.parent=parent;ob.location=(0,.00398,-.003);ob.rotation_euler=(-math.pi/2,0,0)
        curve.materials.append(mat);objects.append(ob)
    return objects


def _anchor_records(anchors):
    bpy.context.view_layer.update()
    return {name:{'position_world':list(ob.matrix_world.translation),'parent_object_id':ob.parent.name,
                  'matrix_world':[list(row) for row in ob.matrix_world],'role':ob['role']}
            for name,ob in anchors.items()}


def build_handheld_phone(frame,shot=None):
    """Build S03/S04/S06 rear-facing handheld phone in fixed world coordinates.

    Returns root=None before the first visible phone pose F63. Its earlier
    pocket/hood-hidden position is unknown, so no invented visible prop is made.
    """
    if shot is None:
        shot=3 if 36<=frame<=69 else 4 if 70<=frame<=94 else 6 if 108<=frame<=124 else None
    if shot not in (3,4,6):raise ValueError('Handheld phone is specified only for S03/S04/S06')
    if shot==3 and frame<63:
        return {'root':None,'objects':[],'anchors':{},'diagnostics':{'status':'NOT_VISIBLE_BEFORE_NATIVE_F63','visibility_basis':'Adjacent F60/F62/F63, early position unresolved'}}
    keys=PHONE_POSE_KEYS[shot];position,rotation=_pose(keys,frame)
    _verify(ASSETS/'smartphone.glb',PHONE_SOURCE_SHA)
    decoded=ASSETS/'decoded'/'smartphone.glb'
    if not decoded.is_file():raise FileNotFoundError('Decode the locked Tevy smartphone before prop construction')
    before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(decoded))
    imported=list(set(bpy.data.objects)-before);meshes=[ob for ob in imported if ob.type=='MESH']
    if len(meshes)!=2:raise RuntimeError('Unexpected original smartphone mesh structure')
    bpy.context.view_layer.update()
    for ob in meshes:ob.data.transform(ob.matrix_world)
    body=max(meshes,key=lambda ob:len(ob.data.vertices))
    bounds=[[min(v.co[k] for v in body.data.vertices) for k in range(3)],
            [max(v.co[k] for v in body.data.vertices) for k in range(3)]]
    if max(abs(bounds[i][k]-PHONE_SOURCE_BOUNDS[i][k]) for i in range(2) for k in range(3))>.0001:
        raise RuntimeError('Smartphone import orientation or dimensions changed')
    diagnostic=_adapt_phone_body(body)
    root=_empty('V01_S%02d_HANDHELD_PHONE_ROOT'%shot,position);root.rotation_mode='QUATERNION';root.rotation_quaternion=rotation
    root.scale=(PHONE_UNIFORM_SCALE,)*3
    root['object_id']='handheld_phone';root['asset_license']='CC0-1.0';root['asset_source']=PHONE_SOURCE_URL
    for ob in meshes:
        ob.data.transform(Matrix.Translation(-PHONE_CENTRE));ob.parent=root
        ob.matrix_parent_inverse.identity();ob.matrix_basis.identity()
        ob.name='V01 HANDHELD PHONE '+('body' if ob==body else 'screen')
        ob['asset_status']='CANDIDATE_PENDING_ACTUAL_GITHUB_CAMERA_QA'
    for ob in imported:
        if ob.type!='MESH':bpy.data.objects.remove(ob,do_unlink=True)
    objects=meshes+_phone_identity(root)
    interval={3:(63,69),4:(70,94),6:(108,124)}[shot]
    anchors={name:_anchor(name,point,root,interval,role) for name,point,role in (
        ('handheld_phone_top',(0,0,.075),'physical top edge'),
        ('handheld_phone_grip_left',(.034,.0005,-.022),'near observed finger edge; hand pose pending'),
        ('handheld_phone_grip_right',(-.034,.0005,-.018),'opposite physical edge'),
        ('handheld_phone_screen_center',(0,-.00390,0),'front screen plane'),
        ('handheld_phone_rear_center',(0,.00390,0),'rear bronze plane'),
        ('handheld_phone_lens_center',(.023,.006395,.13725-.075),'upper rear lens optical centre'),
    )}
    diagnostic.update({'source':PHONE_SOURCE_URL,'license':'CC0-1.0','source_sha256':PHONE_SOURCE_SHA,
                       'source_import_bounds':bounds,'uniform_scene_scale':PHONE_UNIFORM_SCALE,
                       'reference_frames':[k[0] for k in keys],'source_rear_toward_viewer_observed':True,
                       'world_pose':list(position),'rear_normal_world':list(rotation@Vector((0,1,0))),
                       'camera_parenting':False,'anchors':_anchor_records(anchors),
                       'motion':'Sparse measured pose interpolation; final hand-driven motion deferred',
                       'uncertainties':['Stylized uniform scene scale is inferred','S03 early lower corners hidden by hood/hand','S04 hand depth remains unapproved'],
                       'status':'NOT_ASSET_READY_PENDING_ACTUAL_GITHUB_PROP_AND_CONTACT_QA'})
    root['handheld_phone_diagnostics_json']=json.dumps(diagnostic,sort_keys=True)
    return {'root':root,'objects':objects,'anchors':anchors,'diagnostics':diagnostic}


def _cash_face_material(side,path):
    mat=bpy.data.materials.new('V01 older USD100 '+side+' original public-domain engraving');mat.use_nodes=True
    p=mat.node_tree.nodes.get('Principled BSDF');p.inputs['Roughness'].default_value=.78
    p.inputs['Metallic'].default_value=0
    tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(path),check_existing=True)
    tex.image.colorspace_settings.name='sRGB';tex.extension='EXTEND'
    hue=mat.node_tree.nodes.new('ShaderNodeHueSaturation');hue.inputs['Saturation'].default_value=.72
    mat.node_tree.links.new(tex.outputs['Color'],hue.inputs['Color'])
    mat.node_tree.links.new(hue.outputs['Color'],p.inputs['Base Color'])
    mat['copyright_status']='Public domain: PD-USGov-money / PD-Art, not CC0'
    mat['source']='US Government banknote design / Wikimedia Commons original scan'
    mat['series_confidence']='1990 compatible old-design candidate; exact film series unreadable'
    return mat


def _mesh(name,vertices,faces,material,parent):
    mesh=bpy.data.meshes.new(name+' mesh');mesh.from_pydata(vertices,[],faces);mesh.materials.append(material);mesh.update()
    ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob);ob.parent=parent
    return ob


def _cuboid(name,half,material,parent):
    x,y,z=half
    vertices=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    return _mesh(name,vertices,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],material,parent)


def build_seller_cash(frame,shot=None,asset_directory=None):
    """Build the S19/S20/S21 prop using that shot's actual world pose."""
    return _build_cash_bundle(frame,shot,asset_directory,geometry_only=False)


def build_reaction_cash_template(frame,asset_directory=None):
    """Reuse only the verified note geometry for the independently posed S24.

    S24 supplies its own camera, source track and contact proof after this
    construction step. It never evaluates or claims the S19 pose/probe.
    """
    if isinstance(frame,bool) or not math.isfinite(float(frame)) or not 534<=float(frame)<=622:
        raise ValueError('Reaction cash geometry template is scoped to S24 frames534–622')
    return _build_cash_bundle(frame,19,asset_directory,geometry_only=True)


def _build_cash_bundle(frame,shot=None,asset_directory=None,*,geometry_only=False):
    """Build the actual strapped USD100 bundle, with front/back engravings.

    asset_directory is an optional explicit path for staging the two verified
    images before manifest integration. Production defaults to assets/maps/currency.
    S20 exposes the reverse automatically from the exterior world camera.
    """
    if shot is None:shot=19 if 393<=frame<=422 else 20 if 423<=frame<=455 else 21 if 456<=frame<=474 else None
    if shot not in (19,20,21):raise ValueError('Seller cash is specified only for S19/S20/S21')
    directory=Path(asset_directory) if asset_directory else ASSETS/'maps'/'currency'
    for filename,expected in CASH_LOCKS.items():_verify(directory/filename,expected)
    record=CASH_POSES[shot]
    if shot == 19 and not geometry_only:
        from .seller_cash_pose_r20 import pose_at
        record=pose_at(frame)
    if shot == 21 and not geometry_only:
        from .cabin_close_registration_r14 import cash_pose
        record=cash_pose(frame)
    root=_empty('V01_S%02d_SELLER_CASH_ROOT'%shot,record['position'])
    root.rotation_mode='QUATERNION';root.rotation_quaternion=Matrix(record['rotation']).to_quaternion()
    root.scale=(CASH_UNIFORM_SCALE,)*3;root['object_id']='seller_cash_bundle'
    root['reference_role']='Older small-portrait USD100 paper bundle with central pale strap'
    paper=_material('V01 USD100 paper stack edges',(.62,.60,.51),.86)
    # Physical paper edge layering: fine shallow colour variation along stack
    # depth, never a replacement for the real face engraving.
    nodes=paper.node_tree.nodes;links=paper.node_tree.links
    tex=nodes.new('ShaderNodeTexCoord');sep=nodes.new('ShaderNodeSeparateXYZ')
    wave=nodes.new('ShaderNodeMath');wave.operation='MULTIPLY';wave.inputs[1].default_value=math.tau*35
    sine=nodes.new('ShaderNodeMath');sine.operation='SINE';unit=nodes.new('ShaderNodeMath');unit.operation='MULTIPLY_ADD';unit.inputs[1].default_value=.5;unit.inputs[2].default_value=.5
    mix=nodes.new('ShaderNodeMixRGB');mix.blend_type='MIX'
    mix.inputs[1].default_value=(.45,.44,.38,1);mix.inputs[2].default_value=(.70,.68,.59,1)
    links.new(tex.outputs['Generated'],sep.inputs[0]);links.new(sep.outputs['Y'],wave.inputs[0]);links.new(wave.outputs[0],sine.inputs[0]);links.new(sine.outputs[0],unit.inputs[0]);links.new(unit.outputs[0],mix.inputs[0]);links.new(mix.outputs[0],nodes.get('Principled BSDF').inputs['Base Color'])
    stack=_cuboid('V01 USD100 paper stack',(CASH_WIDTH/2,CASH_THICKNESS/2,CASH_LENGTH/2),paper,root)
    objects=[stack]
    for side,sign in [('obverse',1),('reverse',-1)]:
        mat=_cash_face_material(side,directory/('currency_usd100_'+side+'_1990.jpg'))
        x,z=CASH_WIDTH/2,CASH_LENGTH/2;y=sign*(CASH_THICKNESS/2+.000025)
        vertices=[(-x,y,-z),(x,y,-z),(x,y,z),(-x,y,z)]
        face=(3,2,1,0) if sign>0 else (0,1,2,3)
        ob=_mesh('V01 USD100 '+side,vertices,[face],mat,root);objects.append(ob)
        uv=ob.data.uv_layers.new(name='Original note full-frame UV')
        for loop in ob.data.loops:
            p=ob.data.vertices[loop.vertex_index].co
            uv.data[loop.index].uv=(p.z/CASH_LENGTH+.5,sign*p.x/CASH_WIDTH+.5)
    strapmat=_material('V01 cash pale paper strap',(.63,.60,.50),.88)
    # Four outward-facing belt surfaces wrap the actual volume; there is no
    # opaque card or camera-facing patch across the scene.
    x,y,z=CASH_WIDTH/2+.00015,CASH_THICKNESS/2+.00016,.0205/2
    vertices=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    strap=_mesh('V01 USD100 central paper strap',vertices,[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],strapmat,root);objects.append(strap)
    interval={19:(393,422),20:(423,455),21:(456,474)}[shot]
    anchors={name:_anchor(name,position,root,interval,role) for name,position,role in (
        ('seller_cash_top',(0,0,CASH_LENGTH/2),'physical upper short edge'),
        ('seller_cash_band',(0,CASH_THICKNESS/2+.00017,0),'front pale strap surface'),
        ('seller_cash_grip_left',(CASH_WIDTH/2+.0002,0,-.016),'seller finger contact edge candidate'),
        ('seller_cash_grip_right',(-CASH_WIDTH/2-.0002,0,-.012),'opposite paper edge candidate'),
        ('seller_cash_front',(0,CASH_THICKNESS/2,0),'obverse paper plane'),
        ('seller_cash_back',(0,-CASH_THICKNESS/2,0),'reverse paper plane'),
    )}
    diagnostics={'source_hashes':CASH_LOCKS,'copyright_status':'PD-USGov-money / PD-Art, not CC0',
                 'denomination_confidence':'USD100 high confidence from three-digit corner cartouches in S21',
                 'design_confidence':'Older small-portrait design high confidence; exact series unreadable',
                 'bound_bundle_evidence':'Central pale strap and light stacked side edge in F404/F410/F420',
                 'physical_note_dimensions_m':[CASH_LENGTH,CASH_WIDTH],
                 'inferred_stack_thickness_m':CASH_THICKNESS,'uniform_scene_scale':CASH_UNIFORM_SCALE,
                 'world_pose':record['position'],'obverse_normal_world':list(root.rotation_quaternion@Vector((0,1,0))),
                 'camera_parenting':False,'anchors':_anchor_records(anchors),
                 'motion':'Held pose per observed shot; final grip and hand-driven movement deferred',
                 'uncertainties':['Source series/date unreadable','S20 lower note corners hidden by owner; pose depth inferred','S21 lower half hidden by hand','Thickness and uniform scene scale inferred'],
                 'status':'NOT_ASSET_READY_PENDING_GITHUB_PROP_AND_CHARACTER_OCCLUSION_QA'}
    if geometry_only:
        diagnostics['geometry_template_for_shot']='V01_S24'
        diagnostics['s19_pose_or_contact_evaluated']=False
        diagnostics['motion']='Geometry construction only; caller must supply S24 placement and contact'
    if shot == 19 and not geometry_only:
        from .seller_cash_pose_r20 import probe_native
        bpy.context.view_layer.update()
        obverse=next(ob for ob in objects if ob.name=='V01 USD100 obverse')
        diagnostics['s19_rigid_cash_r20']={
            'calibration':{key:value for key,value in record.items() if key not in ('position','rotation')},
            'native_probe':probe_native(bpy.context.scene,root,obverse,frame),
        }
        diagnostics['motion']='Rigid source-held world track under unchanged R13 camera; actual finger grip still pending'
    if shot == 21 and not geometry_only:
        from .cabin_close_registration_r14 import verify_native_camera
        bpy.context.view_layer.update()
        diagnostics['s21_camera_cash_r14']={
            'calibration':{key:value for key,value in record.items() if key not in ('position','rotation')},
            'actual_native_camera':verify_native_camera(bpy.context.scene,frame)}
        diagnostics['motion']='Rigid S21 held bundle under source-guided cabin camera; original source alignment preserved, hand occlusion pending actual review'
    root['seller_cash_diagnostics_json']=json.dumps(diagnostics,sort_keys=True)
    return {'root':root,'objects':objects,'anchors':anchors,'diagnostics':diagnostics}
