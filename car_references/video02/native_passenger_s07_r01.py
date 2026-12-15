"""Observed strap acting, independent editable curves and real native webbing."""
import hashlib
import json


def build_passenger(scene, context):
    import bpy
    from mathutils import Matrix, Vector
    from car_references.video02.art.v02_passenger_strap_r01 import get_pose_spec
    import native_curve_geometry_r01 as native
    spec = get_pose_spec(context['shot']['id'], context['frame'])
    if spec is None:
        raise ValueError('Native passenger strap requires an observed S07 exposure')
    camera = scene.camera
    bpy.context.view_layer.update()
    corners = camera.data.view_frame(scene=scene)
    xmin, xmax = min(v.x/-v.z for v in corners), max(v.x/-v.z for v in corners)
    ymin, ymax = min(v.y/-v.z for v in corners), max(v.y/-v.z for v in corners)
    origin = camera.matrix_world.translation

    def local(canvas, depth):
        return Vector(((xmin+(xmax-xmin)*canvas[0]/540)*depth,
                       (ymax-(ymax-ymin)*canvas[1]/960)*depth, -depth))

    def hits(canvas, objects):
        direction = (camera.matrix_world.to_3x3() @ local(canvas, 1)).normalized()
        found = []
        for obj in objects:
            if obj.hide_render:
                continue
            ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            inverse = ev.matrix_world.inverted()
            valid, point, normal, face = ev.ray_cast(inverse@origin, (inverse.to_3x3()@direction).normalized())
            if valid:
                world = ev.matrix_world@point
                found.append({'object':obj.name,'polygon':int(face),'canvas':list(canvas),
                              'point_world_m':list(world),
                              'camera_depth_m':-(camera.matrix_world.inverted()@world).z,
                              'ray_distance_m':(world-origin).length})
        return sorted(found, key=lambda row:row['ray_distance_m'])

    seat = bpy.data.objects.get('V02 passenger Recaro seat')
    if seat is None:
        raise ValueError('Native passenger bucket seat is missing')
    meshes = [o for o in seat.children_recursive if o.type=='MESH' and not o.hide_render]
    supports = []
    for p in [(180,500),(270,650),(300,800),(340,870),(420,890)]:
        ray = hits(p, meshes)
        if ray:
            supports.append(ray[0])
    if not supports:
        raise ValueError('Observed passenger body has no actual native seat support')
    # A source illustration occupies an explicit plane in front of the seat.
    # Full native seat vertices prevent the cushion from crossing the legs.
    depths = [-(camera.matrix_world.inverted()@(o.matrix_world@v.co)).z
              for o in meshes for v in o.data.vertices]
    depth = min([h['camera_depth_m'] for h in supports]+[z for z in depths if z>.07])-.02
    if depth < .07:
        raise ValueError('Passenger seat intersects the actual camera')
    native.PALETTE = dict(spec['palette'])
    drawing = native.Drawing(scene, 'V02 observed passenger strap', depth, context['frame'])
    drawing.unit = (ymax-ymin)*depth/960
    drawing.root.matrix_world = camera.matrix_world@Matrix.Translation(
        Vector(((xmin+xmax)*depth/2,(ymin+ymax)*depth/2,-depth)))
    rows = spec['factory']()
    for row in rows:
        pivot = spec['head_pivot'] if row['group'] in ('head','face') else spec['body_pivot']
        start = len(drawing.layers)
        drawing.shape(row['name'],row['path'],row['color'],row['layer'],row['group'],pivot,
                      outline=row['outline_width'],stroke=row['stroke'])
        for obj in drawing.layers[start:]:
            obj.location.z = row['layer']*.00001+(.000002 if obj['shape_role']=='ink stroke' else 0)
            obj['v02_actor_part'] = row['group']
            if hasattr(obj,'visible_transmission'):
                obj.visible_transmission = True

    strap_spec = spec['native_prop_registration']['strap']
    strap_depth = depth-.008
    strap = None
    contacts = []
    if strap_spec['visible_grip']:
        top = strap_spec['observed_visible_band_polygon_canvas']
        centers = strap_spec['hidden_under_grip_centreline_canvas']
        lower = strap_spec['lower_visible_continuation_canvas']
        # Preserve the measured visible upper quad. Width behind fingers is
        # inferred, as declared by the source master, and returns to36px below.
        rings = [[top[0],top[1]],[top[3],top[2]]]
        for center in centers:
            y=max(center[1],max(p[1] for p in rings[-1])+1)
            rings.append([[center[0]-24,y],[center[0]+24,y]])
        for center in lower:
            rings.append([[center[0]-18,center[1]],[center[0]+18,center[1]]])
        # Continue the real ribbon toward the hip instead of leaving a cut-off
        # rectangular end in the visible door region. The last segment lies
        # behind the observed native trouser silhouette; its hidden route is
        # an explicit construction inference, not recovered source anatomy.
        last_observed_y=max(p[1] for p in rings[-1])
        if last_observed_y < 790:
            rings.append([[448,790],[484,790]])
        rings.append([[452,825],[488,825]])
        vertices=[]
        for ring in rings:
            for p in ring:
                t=max(0.,min(1.,(p[1]-last_observed_y)/(825-last_observed_y)))
                actual_depth=strap_depth+(depth+.004-strap_depth)*t
                vertices.append(camera.matrix_world@local(p,actual_depth))
        faces = [(i*2,i*2+1,i*2+3,i*2+2) for i in range(len(rings)-1)]
        mesh = bpy.data.meshes.new('V02 actual passenger webbing mesh')
        mesh.from_pydata(vertices,[],faces);mesh.update()
        strap = bpy.data.objects.new('V02 passenger native webbing',mesh)
        scene.collection.objects.link(strap)
        material = bpy.data.materials.new('V02 charcoal woven seatbelt');material.use_nodes=True
        # The source webbing reads nearblack. The first native Principled
        # material produced a broad gray specular lobe under the close cabin
        # fill. Use a diffuse cloth surface on the same real solidified mesh;
        # no actor, light, contact or geometry mask is changed.
        nodes,links=material.node_tree.nodes,material.node_tree.links
        nodes.remove(nodes['Principled BSDF'])
        shader=nodes.new('ShaderNodeBsdfDiffuse')
        shader.inputs['Color'].default_value=(.0008,.0008,.0008,1)
        shader.inputs['Roughness'].default_value=.9
        links.new(shader.outputs['BSDF'],nodes['Material Output'].inputs['Surface'])
        mesh.materials.append(material)
        solid = strap.modifiers.new('Native webbing thickness','SOLIDIFY');solid.thickness=.001;solid.offset=0
        strap['source_visible_upper_band_preserved'] = True
        strap['width_behind_grip_is_inferred'] = True
        strap['hidden_hip_continuation_is_inferred'] = True
        strap['terminal_source_canvas'] = [470,825]
        bpy.context.view_layer.update()
        for name, p in spec['contact_landmarks_canvas'].items():
            if name=='near_wrist':
                continue
            actual = hits(p,[strap])
            if not actual:
                raise ValueError('Source hand pressure candidate misses actual webbing: '+name)
            contacts.append({'landmark':name,**actual[0]})

    cabin = [o for o in scene.objects if o.type=='MESH' and o.get('v02_asset_id')=='mark_ii_jzx100' and not o.hide_render]
    head_support = []
    for p in [(280,220),(205,300),(360,310),(200,390),(350,430)]:
        found = hits(p,cabin)
        if found:
            head_support.append(found[0])
    head_depth = min([depth-.012]+[h['camera_depth_m']-.005 for h in head_support])
    if head_depth<.07:
        raise ValueError('Cabin camera crosses the observed passenger head')
    placements = {'head':head_depth,'face':head_depth}
    if strap:
        placements.update(near_arm=strap_depth-.002,strap_hand=min(h['camera_depth_m'] for h in contacts)-.0015)
    for name, target in placements.items():
        group = drawing.groups.get(name)
        if group is None:
            continue
        ratio = target/depth
        group.location.x*=ratio;group.location.y*=ratio;group.location.z=depth-target
        group.scale=(ratio,ratio,ratio)
    bpy.context.view_layer.update()
    receipt = {'schema':'V02_S07_ACTUAL_NATIVE_PASSENGER_WEBBING_R01','frame':context['frame'],
        'drawing_id':spec['drawing_id'],'source_sha256':spec['source_sha256'],
        'artwork_sha256':hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest(),
        'native_curve_objects':len(drawing.layers),'native_body_depth_m':depth,
        'native_seat_supports':supports,'native_head_depth_m':head_depth,'actual_cabin_witnesses':head_support,
        'source_exposure':spec['source_exposure_hold'],'native_webbing_source_registration':strap_spec,
        'native_surface_contacts':contacts,'source_art_or_seat_geometry_changed':False,
        'source_projection_preserved':True,'physical_support_is_layered_inference':True,
        'full_hidden_anatomy_claimed':False,'native_visual_pass':False,'native_motion_pass':False,
        'whole_hand_collision_pass':False,'final_pass':False,'source_images_in_scene':False}
    scene['v02_native_actor_receipt_json']=json.dumps(receipt,sort_keys=True)
    return receipt
