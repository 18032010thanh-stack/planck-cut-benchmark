"""Targeted licensed geometry substitutions for V02 native canaries.

The licensed GLBs remain immutable. These native scene edits are explicit,
recorded, and preserve unrelated canary camera/light/road configuration.
"""
import math


def remove_replaced_stock_hub_surfaces(center):
    """Remove only disconnected old rear-left hub/dust-disc surfaces.

    The selected original components were identified by actual native camera
    rays, not a source-image mask. Original GLB bytes and all other body,
    chassis, exhaust and window components remain intact.
    """
    import bpy, bmesh
    from canary_geometry import _components
    rows=[]
    for name, expected in [('Object_3', 121), ('Object_11', 25)]:
        obj=bpy.data.objects.get(name)
        if obj is None or obj.get('v02_asset_id')!='mark_ii_jzx100':
            raise ValueError('Pinned native Mark II hub component unavailable')
        selected=set();bounds=[]
        for indices in _components(obj):
            pts=[obj.matrix_world@obj.data.vertices[i].co for i in indices]
            low=[min(v[k] for v in pts) for k in range(3)]
            high=[max(v[k] for v in pts) for k in range(3)]
            # Three complete old black hub-disc surfaces, plus the silver cap.
            # The inner axle cylinder extends to x=-.513 and is retained.
            if (low[0] > -.87 and high[0] < -.76 and low[1] > -1.38
                    and high[1] < -1.11 and low[2] > .19 and high[2] < .46):
                selected.update(indices);bounds.append([low,high])
        if len(selected)!=expected:
            raise ValueError(f'Unexpected inspected stock hub geometry: {name} {len(selected)}')
        before=len(obj.data.vertices)
        bm=bmesh.new();bm.from_mesh(obj.data);bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm,geom=[bm.verts[i] for i in selected],context='VERTS')
        bm.to_mesh(obj.data);bm.free();obj.data.update()
        rows.append({'object':name,'vertices_before':before,'removed_vertices':len(selected),
                     'complete_disconnected_component_bounds':bounds,'reason':'Replaced stock hub/dust disc occludes licensed concave spokes'})
    return rows


def licensed_rims(config):
    import bpy
    from mathutils import Matrix, Vector
    records = []
    for item in config:
        anchor = bpy.data.objects.get(item['instance'])
        if anchor is None:
            raise ValueError('Missing explicitly placed licensed rim instance')
        meshes = [o for o in anchor.children_recursive if o.type == 'MESH']
        if not meshes or any(o.get('v02_asset_id') != 'work_emotion_rim' for o in meshes):
            raise ValueError('Rim replacement is not the pinned licensed asset')
        label = item['wheel_label']
        stock_hubs = remove_replaced_stock_hub_surfaces(item['center'])
        old_names = [label + suffix for suffix in (' outer rim', ' inner rim', ' hub')]
        old_names += [label + f' sculpted spoke {i}' for i in range(10)]
        old_names += [label + f' lug {i}' for i in range(5)]
        for name in old_names:
            if name not in bpy.data.objects:
                raise ValueError('Expected original candidate rim component missing: ' + name)
        for name in old_names:
            bpy.data.objects[name].hide_render = True
        # The licensed concave spokes recede toward the hub. Place the
        # retained brake behind their actual hub, not in front of the spokes.
        rotor = bpy.data.objects[label + ' brake rotor']
        caliper = bpy.data.objects[label + ' caliper']
        rotor.location.x = item['brake_rotor_x_m']
        caliper.location.x = item['brake_caliper_x_m']
        for i in range(20):
            bpy.data.objects[label + f' rotor bore {i}'].location.x = item['brake_rotor_x_m'] - .008
        center = Vector(item['center'])
        rotation = Matrix.Rotation(math.radians(item['spin_degrees']), 4, 'X')
        anchor.matrix_world = Matrix.Translation(center) @ rotation @ Matrix.Translation(-center) @ anchor.matrix_world
        axial_scale = item.get('axial_scale', 1.0)
        if not .6 <= axial_scale <= 1.0:
            raise ValueError('Rim axial adaptation exceeds the explicit fit range')
        anchor.matrix_world = Matrix.Translation(center) @ Matrix.Diagonal((axial_scale, 1., 1., 1.)) @ Matrix.Translation(-center) @ anchor.matrix_world
        bpy.context.view_layer.update()
        points = [obj.matrix_world @ Vector(v) for obj in meshes for v in obj.bound_box]
        front = min(p.x for p in points)
        anchor.location.x += item['outer_lip_x_m'] - front
        bpy.context.view_layer.update()
        records.append({'instance': anchor.name, 'licensed_asset_id': 'work_emotion_rim',
                        'licensed_asset_sha256': meshes[0]['v02_asset_sha256'],
                        'replaced_candidate_objects': old_names, 'tire_camera_light_unchanged': True, 'brake_depth_registered_behind_licensed_hub': True,
                        'native_meshes': len(meshes), 'axial_scale': axial_scale, 'replaced_stock_hub_surfaces': stock_hubs,
                        'outer_lip_x_m': item['outer_lip_x_m'], 'source_fit_accepted': False})
    return records


def open_f82(config):
    import bpy
    from mathutils import Matrix, Vector
    bpy.context.view_layer.update()
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.get('v02_asset_id') == 'bmw_m4_f82']
    hood = [o for o in meshes if o.name.startswith('ARm4_hood_')]
    main = [o for o in hood if o.name == 'ARm4_hood_ARm4_main_0']
    engine = [o for o in meshes if o.name.startswith('ARm4_enginebay_')]
    if len(hood) != 4 or len(main) != 1 or len(engine) != 6:
        raise ValueError('The imported licensed F82 hood/engine components differ from native inspection')
    points = [main[0].matrix_world @ v.co for v in main[0].data.vertices]
    rear_y = min(p.y for p in points)
    rear_edge = [p for p in points if p.y < rear_y + .025]
    hinge = Vector((0, rear_y, sum(p.z for p in rear_edge) / len(rear_edge)))
    transform = Matrix.Translation(hinge) @ Matrix.Rotation(math.radians(config['hood_open_degrees']), 4, 'X') @ Matrix.Translation(-hinge)
    for obj in hood:
        obj.matrix_world = transform @ obj.matrix_world
    insulation = None
    if config.get('native_inner_insulation'):
        from canary_geometry import mesh, material
        front_y=max(p.y for p in points)
        width=max(abs(p.x) for p in points)*.74
        y0=rear_y+(front_y-rear_y)*.47;y1=rear_y+(front_y-rear_y)*.88
        outline=[(-width*.8,y0),(width*.8,y0),(width,y0+.09),(width,y1-.09),
                 (width*.8,y1),(-width*.8,y1),(-width,y1-.09),(-width,y0+.09)]
        vertices=[]
        for x,y in outline:
            near=sorted(points,key=lambda p:abs(p.y-y))[:max(8,len(points)//40)]
            zs=sorted(p.z for p in near)
            z=zs[max(0,int(len(zs)*.15)-1)]-.008
            vertices.append(transform@Vector((x,y,z)))
        felt=material('V02 F82 hood insulation felt',(.008,.008,.009),roughness=.94)
        insulation=mesh('V02 native inferred F82 hood insulation',vertices,[tuple(range(8))],felt)
        solid=insulation.modifiers.new('Thin actual felt liner','SOLIDIFY');solid.thickness=.004
        bevel=insulation.modifiers.new('Rounded liner perimeter','BEVEL');bevel.width=.008;bevel.segments=3
        insulation['construction']='Native inferred underhood liner; licensed outer hood unchanged'
    paint = {slot.material for obj in meshes for slot in obj.material_slots
             if slot.material and slot.material.name == 'ARm4_main'}
    if len(paint) != 1:
        raise ValueError('Expected one genuine F82 body paint material')
    node = next(iter(paint)).node_tree.nodes.get('Principled BSDF')
    if node is None or node.inputs['Base Color'].is_linked:
        raise ValueError('Body paint adaptation would obscure a linked source texture')
    node.inputs['Base Color'].default_value = (.78, .78, .76, 1)
    node.inputs['Metallic'].default_value = .22
    node.inputs['Roughness'].default_value = .27
    runninglight = bpy.data.materials.get('ARm4_runninglight')
    if config.get('headlights_off') and runninglight:
        shader=runninglight.node_tree.nodes.get('Principled BSDF')
        if shader:
            shader.inputs['Emission Strength'].default_value=0
            shader.inputs['Base Color'].default_value=(.006,.008,.009,1)
    hidden = []
    # The public derivative contains two wheel options at the same hubs.
    # Keep the larger dark wheel assembly; remove only the redundant option.
    for obj in meshes:
        if obj.name.startswith('ARm4_vt_wheel'):
            obj.hide_render = True
            hidden.append(obj.name)
    return {'adaptation': 'LICENSED_F82_HOOD_AND_BODY_PAINT_R04',
            'asset_sha256': meshes[0]['v02_asset_sha256'],
            'hood_meshes': [o.name for o in hood], 'native_engine_meshes_preserved': [o.name for o in engine],
            'hinge_world_m': list(hinge), 'hood_open_degrees': config['hood_open_degrees'],
            'duplicate_wheel_option_hidden': hidden,
            'native_inner_insulation': insulation.name if insulation else None,
            'asset_body_geometry_unchanged': True, 'source_visual_fit_accepted': False}
