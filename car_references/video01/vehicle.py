"""Reference-specific E46 preparation, evaluated only by Blender on GitHub.

Asset: BMW M3 E46 by Márcio Meireles / MMC Works, CC BY 4.0.
The source GLB and its pinned download are recorded in the project manifest.
No viewer extraction, reference-image textures, or substitute vehicle is used.

Convention: metres, +Z up, nose -Y, driver's physical left side +X.
glTF +Z front/+Y up converts to this convention on Blender glTF import.
The upstream wheel node names call +X "right"; aliases below use physical sides.
All anchors are model-local and must pass the scene interaction canaries.
"""
from pathlib import Path
import hashlib
import json
import math
import re
import struct

import bpy
import bmesh
from mathutils import Matrix, Vector


ASSET_PATH = Path(__file__).resolve().parents[1] / "assets" / "road-bmw-m3-e46.glb"
ASSET_SHA256 = "8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e"
SOURCE_URL = "https://sketchfab.com/3d-models/bmw-m3-e46-f1b00ff37d504629b10031da32bc7497"
AUTHOR = "Márcio Meireles / MMC Works"


def _empty(name, parent=None, location=(0, 0, 0), size=0.08):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.empty_display_type = 'PLAIN_AXES'
    obj.empty_display_size = size
    obj.parent = parent
    obj.location = location
    obj.hide_render = True
    return obj


def _principled(mat):
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    node = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if node is None:
        node = nodes.new('ShaderNodeBsdfPrincipled')
        out = next((n for n in nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if out is None:
            out = nodes.new('ShaderNodeOutputMaterial')
        mat.node_tree.links.new(node.outputs['BSDF'], out.inputs['Surface'])
    return node


def _set(mat, socket, value, unlink=True):
    shader = _principled(mat)
    target = shader.inputs.get(socket)
    if target is not None:
        if unlink:
            for link in list(target.links):
                mat.node_tree.links.remove(link)
        target.default_value = value


def _source_material_name(mat):
    return mat.get('v01_source_material', mat.name)


def _tag_source_materials(materials, glb_bytes):
    """Keep provenance independent of Blender suffixes and later rim copies."""
    size = struct.unpack_from('<I', glb_bytes, 12)[0]
    gltf = json.loads(glb_bytes[20:20 + size])
    names = sorted((m['name'] for m in gltf['materials']), key=len, reverse=True)
    for mat in materials:
        if mat.get('v01_source_material'):
            continue
        for name in names:
            if mat.name == name or re.fullmatch(re.escape(name) + r'\.\d+', mat.name):
                mat['v01_source_material'] = name
                break
        else:
            raise RuntimeError('Unmapped E46 material: ' + mat.name)


def _position_hash(mesh):
    return hashlib.sha256(b''.join(struct.pack('<3f', *v.co)
                                  for v in mesh.vertices)).hexdigest()


def _repair_wheel_winding(obj):
    """Correct mirrored source faces that contradict their supplied normals.

    Raw GLB audit: native front-left rim 99.57%, disc/hub 100% reversed;
    native front-right rim is aligned. This is not a color/lighting repair.
    Keep source positions, source corner normals and source material regions.
    """
    mesh = obj.data
    mesh.update()
    normals = [Vector(n.vector) for n in mesh.corner_normals]
    original_faces = [tuple(p.vertices) for p in mesh.polygons]
    normal_by_corner = {(p.index, mesh.loops[li].vertex_index): normals[li].copy()
                        for p in mesh.polygons for li in p.loop_indices}
    flip = []
    for poly in mesh.polygons:
        avg = sum((normals[li] for li in poly.loop_indices), Vector())
        if avg.length > 1e-8 and avg.normalized().dot(poly.normal) < -0.25:
            flip.append(poly.index)
    before = _position_hash(mesh)
    if flip:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.faces.ensure_lookup_table()
        bmesh.ops.reverse_faces(bm, faces=[bm.faces[i] for i in flip])
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        if len(mesh.polygons) != len(original_faces):
            raise RuntimeError('Wheel winding repair changed polygon count')
        restored = [None] * len(mesh.loops)
        for poly in mesh.polygons:
            if set(poly.vertices) != set(original_faces[poly.index]):
                raise RuntimeError('Wheel winding repair reordered source faces')
            for li in poly.loop_indices:
                restored[li] = normal_by_corner[(poly.index, mesh.loops[li].vertex_index)]
        mesh.normals_split_custom_set(restored)
        mesh.update()
    if before != _position_hash(mesh):
        raise RuntimeError('Wheel winding repair moved source vertices')
    after_normals = [Vector(n.vector) for n in mesh.corner_normals]
    bad_after = 0
    normal_error = 0.0
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            expected = normal_by_corner[(poly.index, mesh.loops[li].vertex_index)]
            normal_error = max(normal_error, (after_normals[li] - expected).length)
        avg = sum((after_normals[li] for li in poly.loop_indices), Vector())
        if avg.length > 1e-8 and avg.normalized().dot(poly.normal) < -0.25:
            bad_after += 1
    return {'mesh': obj.name, 'faces': len(mesh.polygons), 'flipped_faces': len(flip),
            'opposed_faces_after': bad_after, 'source_positions_unchanged': True,
            'position_sha256': before, 'has_custom_normals': mesh.has_custom_normals,
            'source_corner_normal_max_vector_error': normal_error}


def _source_spoke_pair(obj):
    """Clip a complete source sector, retaining its connected inner web.

    R04 discarded every triangle crossing the sector boundary and started
    at radius .078m. That cut away the broad spoke roots and left thin ribs.
    Interpolate source vertices/normals at the two radial sector planes.
    """
    mesh = obj.data
    normals = [Vector(n.vector) for n in mesh.corner_normals]
    rim_slots = {i for i,m in enumerate(mesh.materials)
                 if m and _source_material_name(m)=='Alu_ext'}
    faces = []
    for poly in mesh.polygons:
        if poly.material_index not in rim_slots:
            continue
        points = [mesh.vertices[vi].co.copy() for vi in poly.vertices]
        center = sum(points,Vector())/len(points)
        radius = math.hypot(center.y,center.z)
        if not (.052<radius<.243 and center.x>.085):
            continue
        clipped = list(zip(points,[normals[li].copy() for li in poly.loop_indices]))
        slope = math.tan(math.pi/8)
        for plane in [(0,1,0),(0,slope,-1),(0,slope,1)]:
            result = []
            for a,b in zip(clipped,clipped[1:]+clipped[:1]):
                da,db = Vector(plane).dot(a[0]),Vector(plane).dot(b[0])
                if da>=-1e-9:
                    result.append(a)
                if (da>=0)!=(db>=0):
                    fraction = da/(da-db)
                    result.append((a[0].lerp(b[0],fraction),
                                   a[1].lerp(b[1],fraction).normalized()))
            clipped = result
            if len(clipped)<3:
                break
        cleaned = []
        for pair in clipped:
            if not cleaned or (pair[0]-cleaned[-1][0]).length>1e-10:
                cleaned.append(pair)
        if len(cleaned)>1 and (cleaned[0][0]-cleaned[-1][0]).length<1e-10:
            cleaned.pop()
        if len(cleaned)>=3:
            area = sum(((cleaned[i][0]-cleaned[0][0]).cross(cleaned[i+1][0]-cleaned[0][0])
                        for i in range(1,len(cleaned)-1)),Vector()).length*.5
            if area>1e-12:
                faces.append(([pair[0] for pair in cleaned],[pair[1] for pair in cleaned]))
    if len(faces)<40:
        raise RuntimeError('Cannot isolate the actual E46 45-degree spoke pair')
    signature = hashlib.sha256(b''.join(struct.pack('<3f',*p)
                                        for points,_ in faces for p in points)).hexdigest()
    return {'faces':faces,'source_mesh':obj.name,'source_sector_degrees':45,
            'selection':'Source triangle clipping retains connected web below radius .078m',
            'source_geometry_sha256':signature}


def _face_geometry_hash(mesh, indices):
    records = []
    for index in indices:
        points = sorted(tuple(mesh.vertices[vi].co) for vi in mesh.polygons[index].vertices)
        records.append(b''.join(struct.pack('<3f',*point) for point in points))
    return hashlib.sha256(b''.join(sorted(records))).hexdigest()


def _face_bounds(mesh, indices):
    ids = {vi for index in indices for vi in mesh.polygons[index].vertices}
    return [[min(mesh.vertices[vi].co[k] for vi in ids) for k in range(3)],
            [max(mesh.vertices[vi].co[k] for vi in ids) for k in range(3)]]


def _adapt_reference_rim(obj, physical, state, template):
    """Twenty-spoke derived face; original tire, brakes and rear barrel kept.

    R04's smoothed annular faces appeared inflated and creamy, and its sector
    filter removed the connected inner spoke webs. Retain the actual source
    web, use explicit machined-profile normals, a flat center, distinct lip
    and channel finishes, and native BBS lettering observed at F242.
    """
    old = obj.data
    if old.uv_layers:
        raise RuntimeError('Rim adaptation expects the locked UV-free E46 wheel mesh')
    sign = 1 if physical.endswith('left') else -1
    original_bounds = _face_bounds(old,range(len(old.polygons)))
    original_normals = [Vector(n.vector) for n in old.corner_normals]
    rim_slots = {i for i,m in enumerate(old.materials)
                 if m and _source_material_name(m)=='Alu_ext'}
    if len(rim_slots)!=1:
        raise RuntimeError('Expected exactly one original aluminium rim slot')
    rim_slot = next(iter(rim_slots))
    tire_faces = [p.index for p in old.polygons
                  if _source_material_name(old.materials[p.material_index])=='tire-low']
    tire_before = _face_geometry_hash(old,tire_faces)
    tire_bounds = _face_bounds(old,tire_faces)
    # Retain complete radial barrel islands, not fragments of old spoke tips.
    adjacency = {}
    for poly in old.polygons:
        if poly.material_index not in rim_slots:
            continue
        ids = list(poly.vertices)
        for a,b in zip(ids,ids[1:]+ids[:1]):
            adjacency.setdefault(a,set()).add(b)
            adjacency.setdefault(b,set()).add(a)
    barrel_vertices,seen = set(),set()
    for start in adjacency:
        if start in seen:
            continue
        stack,component = [start],[]
        seen.add(start)
        while stack:
            vi = stack.pop()
            component.append(vi)
            for other in adjacency[vi]:
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        points = [old.vertices[vi].co for vi in component]
        if (min(math.hypot(p.y,p.z) for p in points)>.2345
                and max(sign*p.x for p in points)<.126):
            barrel_vertices.update(component)
    barrel_faces = [p.index for p in old.polygons if p.material_index in rim_slots
                    and all(vi in barrel_vertices for vi in p.vertices)]
    if len(barrel_faces)<300:
        raise RuntimeError('Original rim barrel could not be retained safely')
    barrel_face_set = set(barrel_faces)
    kept = [p.index for p in old.polygons if p.material_index not in rim_slots
            or p.index in barrel_face_set]
    retained_before = _face_geometry_hash(old,kept)
    barrel_before = _face_geometry_hash(old,barrel_faces)
    vertices,faces,slots,smooth,custom = [],[],[],[],[]
    old_map = {}
    for index in kept:
        poly = old.polygons[index]
        face = []
        for vi in poly.vertices:
            if vi not in old_map:
                old_map[vi] = len(vertices)
                vertices.append(tuple(old.vertices[vi].co))
            face.append(old_map[vi])
        faces.append(face)
        slots.append(poly.material_index)
        smooth.append(poly.use_smooth)
        custom.append([original_normals[li].copy() for li in poly.loop_indices])
    retained_count = len(faces)
    materials = list(old.materials)
    dark = bpy.data.materials.new('V01_'+physical+'_rim_black_cap_fasteners')
    _set(dark,'Base Color',(.008,.009,.010,1))
    _set(dark,'Metallic',.08)
    _set(dark,'Roughness',.51)
    dark['vehicle_component'] = 'rim'
    dark['v01_source_material'] = 'AUTHORED_RIM_CAP_AND_FASTENERS'
    dark_slot = len(materials)
    materials.append(dark)
    lug = bpy.data.materials.new('V01_'+physical+'_five_lug_heads')
    _set(lug,'Base Color',(.43,.44,.42,1))
    _set(lug,'Metallic',.72)
    _set(lug,'Roughness',.30)
    lug['vehicle_component'] = 'rim'
    lug['v01_source_material'] = 'AUTHORED_FIVE_LUG_HEADS'
    lug_slot = len(materials)
    materials.append(lug)
    channel = bpy.data.materials.new('V01_'+physical+'_rim_machined_channel')
    _set(channel,'Base Color',(.34,.36,.35,1) if state in {'dirty','repair'} else (.024,.028,.031,1))
    _set(channel,'Metallic',.90)
    _set(channel,'Roughness',.30)
    channel['vehicle_component'] = 'rim'
    channel['v01_source_material'] = 'AUTHORED_MACHINED_RIM_CHANNEL'
    channel_slot = len(materials)
    materials.append(channel)
    lip = bpy.data.materials.new('V01_'+physical+'_rim_narrow_polished_lip')
    _set(lip,'Base Color',(.66,.69,.67,1) if state in {'dirty','repair'} else (.045,.049,.052,1))
    _set(lip,'Metallic',.96)
    _set(lip,'Roughness',.21)
    lip['vehicle_component'] = 'rim'
    lip['v01_source_material'] = 'AUTHORED_NARROW_POLISHED_RIM_LIP'
    lip_slot = len(materials)
    materials.append(lip)

    def add_face(ids,slot=rim_slot,is_smooth=True,normals=None):
        if sign<0:
            ids = list(reversed(ids))
            if normals is not None:
                normals = list(reversed(normals))
        faces.append(ids)
        slots.append(slot)
        smooth.append(is_smooth)
        custom.append(normals)

    def add_vertex(point):
        vertices.append((sign*point[0],point[1],point[2]))
        return len(vertices)-1

    radial_scale = (.194-.064)/(.243-.062)
    for sector in range(10):
        angle_offset = sector*math.tau/10
        mapping = {}
        for points,normals in template['faces']:
            ids,transformed_normals = [],[]
            for p,normal in zip(points,normals):
                radius = math.hypot(p.y,p.z)
                theta = math.atan2(p.z,p.y)
                new_radius = .064+(radius-.062)*radial_scale
                angle = theta*.8+angle_offset
                position = (.102+(p.x-.13468)*.85,
                            new_radius*math.cos(angle),new_radius*math.sin(angle))
                key = tuple(round(v,8) for v in position)
                if key not in mapping:
                    mapping[key] = add_vertex(position)
                ids.append(mapping[key])
                # Inverse-transpose of the cylindrical remap, preserving the
                # source's smooth curved spoke normals instead of flattening it.
                nr = normal.y*math.cos(theta)+normal.z*math.sin(theta)
                nt = -normal.y*math.sin(theta)+normal.z*math.cos(theta)
                tangential_scale = .8*new_radius/max(radius,1e-8)
                nx,nr,nt = normal.x/.85,nr/radial_scale,nt/tangential_scale
                direction = Vector((sign*nx,nr*math.cos(angle)-nt*math.sin(angle),
                                     nr*math.sin(angle)+nt*math.cos(angle))).normalized()
                transformed_normals.append(direction)
            if len(set(ids))>=3:
                add_face(ids,normals=transformed_normals)
    spoke_faces = len(faces)-retained_count

    def revolved(profile,segments=128,slot=rim_slot,segment_slots=None):
        rings = []
        for x,radius in profile:
            rings.append([add_vertex((x,radius*math.cos(k*math.tau/segments),
                                       radius*math.sin(k*math.tau/segments)))
                          for k in range(segments)])
        for a in range(len(rings)):
            b = (a+1)%len(rings)
            dx = profile[b][0]-profile[a][0]
            dr = profile[b][1]-profile[a][1]
            for k in range(segments):
                j = (k+1)%segments
                # Smooth around the wheel, split across profile creases.
                # R04 averaged front/side/back normals and inflated the flat
                # center into a torus; these are exact surface normals.
                values = []
                for index in [k,k,j,j]:
                    theta = index*math.tau/segments
                    values.append(Vector((sign*dr,-dx*math.cos(theta),
                                          -dx*math.sin(theta))).normalized())
                selected_slot = segment_slots[a] if segment_slots else slot
                add_face([rings[a][k],rings[b][k],rings[b][j],rings[a][j]],
                         selected_slot,normals=values)

    # Separate the bolted mounting ring, recessed machined channel and narrow
    # rolled lip. The outer lip stays inside the original rim's .13474m depth.
    revolved([(.096,.188),(.096,.207),(.094,.210),(.104,.216),
              (.127,.235),(.129,.247),(.127,.250),(.132,.254),
              (.132,.262),(.127,.267),(.108,.267),(.083,.207),(.083,.188)],
             segment_slots=[rim_slot,channel_slot,channel_slot,channel_slot,
                            channel_slot,channel_slot,lip_slot,lip_slot,
                            lip_slot,channel_slot,channel_slot,channel_slot,rim_slot])
    # Flat, smaller five-lug mounting face; black cap remains at the measured
    # 35.5mm radius. R04's perceived small cap came from the swollen hub ring.
    revolved([(.101,.034),(.101,.073),(.091,.073),(.091,.034)],segments=80)

    def cylinder(x0,x1,radius,center_y=0,center_z=0,segments=16,slot=dark_slot):
        rings = [[add_vertex((x,center_y+radius*math.cos(k*math.tau/segments),
                               center_z+radius*math.sin(k*math.tau/segments)))
                  for k in range(segments)] for x in (x0,x1)]
        add_face(list(reversed(rings[0])),slot,False)
        add_face(rings[1],slot,False)
        for k in range(segments):
            j = (k+1)%segments
            add_face([rings[0][k],rings[0][j],rings[1][j],rings[1][k]],slot,False)
    cylinder(.1005,.1025,.0355,segments=64)
    for k in range(20):
        angle = math.pi/2+k*math.tau/20
        cylinder(.0955,.0970,.0045,.198*math.cos(angle),.198*math.sin(angle),segments=12)
    for k in range(5):
        angle = math.pi/2+k*math.tau/5
        y,z = .058*math.cos(angle),.058*math.sin(angle)
        cylinder(.1005,.1012,.0112,y,z,segments=32)
        cylinder(.101,.109,.0088,y,z,segments=6,slot=lug_slot)

    # Native glyph geometry merges into the wheel mesh, so the detached-wheel
    # extraction and wheel-spin hierarchy keep the actual cap lettering.
    lettering = bpy.data.materials.new('V01_'+physical+'_BBS_cap_lettering')
    _set(lettering,'Base Color',(.43,.37,.20,1))
    _set(lettering,'Metallic',.55)
    _set(lettering,'Roughness',.42)
    lettering['vehicle_component'] = 'rim'
    lettering['v01_source_material'] = 'AUTHORED_NATIVE_BBS_CAP_LETTERING'
    lettering_slot = len(materials)
    materials.append(lettering)
    font_data = bpy.data.curves.new('Observed BBS center-cap native lettering','FONT')
    font_data.body = 'BBS'
    font_data.align_x = 'CENTER'
    font_data.align_y = 'CENTER'
    font_data.size = .020
    font_data.shear = .16
    font_data.extrude = .00006
    font_path = Path(__file__).resolve().parents[2]/'shared/fonts/Montserrat_700Bold.ttf'
    if font_path.is_file():
        font_data.font = bpy.data.fonts.load(str(font_path),check_existing=True)
    lettering_obj = bpy.data.objects.new(font_data.name,font_data)
    bpy.context.scene.collection.objects.link(lettering_obj)
    bpy.context.view_layer.update()
    glyph = bpy.data.meshes.new_from_object(lettering_obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    glyph.update()
    glyph_map = []
    logo_angle = .10
    for vertex in glyph.vertices:
        x,y,z = vertex.co
        horizontal = x*math.cos(logo_angle)-y*math.sin(logo_angle)
        vertical = x*math.sin(logo_angle)+y*math.cos(logo_angle)
        glyph_map.append(add_vertex((.1027+z,sign*horizontal,vertical)))
    glyph_normals = [Vector(n.vector) for n in glyph.corner_normals]
    for poly in glyph.polygons:
        values = []
        for li in poly.loop_indices:
            n = glyph_normals[li]
            horizontal = n.x*math.cos(logo_angle)-n.y*math.sin(logo_angle)
            vertical = n.x*math.sin(logo_angle)+n.y*math.cos(logo_angle)
            values.append(Vector((sign*n.z,sign*horizontal,vertical)).normalized())
        add_face([glyph_map[i] for i in poly.vertices],lettering_slot,
                 is_smooth=False,normals=values)
    bpy.data.objects.remove(lettering_obj,do_unlink=True)
    bpy.data.meshes.remove(glyph)
    if font_data.users==0:
        bpy.data.curves.remove(font_data)

    result = bpy.data.meshes.new(obj.name+'_reference_twenty_spoke_mesh')
    result.from_pydata(vertices,[],faces)
    for material in materials:
        result.materials.append(material)
    for index,poly in enumerate(result.polygons):
        poly.material_index = slots[index]
        poly.use_smooth = smooth[index]
    result.update()
    corner_normals = [Vector(n.vector) for n in result.corner_normals]
    for index,values in enumerate(custom):
        if values is not None:
            for li,normal in zip(result.polygons[index].loop_indices,values):
                corner_normals[li] = normal
    result.normals_split_custom_set(corner_normals)
    result.update()
    obj.data = result
    kept_after_hash = _face_geometry_hash(result,range(retained_count))
    tire_after_faces = [p.index for p in result.polygons
                        if _source_material_name(result.materials[p.material_index])=='tire-low']
    tire_after_hash = _face_geometry_hash(result,tire_after_faces)
    if retained_before!=kept_after_hash or tire_before!=tire_after_hash:
        raise RuntimeError('Reference rim adaptation changed retained tire/brake/barrel geometry')
    winding = _repair_wheel_winding(obj)
    if winding['opposed_faces_after']:
        raise RuntimeError('Adapted rim contains opposed corner normals')
    record = {'source_sector_mesh':template['source_mesh'],
        'source_sector_geometry_sha256':template['source_geometry_sha256'],
        'source_pair_faces':len(template['faces']),'derived_spoke_faces':spoke_faces,
        'source_spokes':16,'reference_spokes':20,'pairs':10,'sector_degrees':36,
        'outer_fasteners':20,'fastener_radius_m':.198,'lug_count':5,'lug_radius_m':.058,
        'black_cap_radius_m':.0355,'spoke_tip_radius_target_m':.194,
        'center_face_outer_radius_m':.073,'center_face_flat_axial_m':.101,
        'outer_lip_axial_m':.132,'native_cap_lettering':'BBS',
        'source_sector_selection':template['selection'],
        'profile_normals':'Exact annular-face normals with split machined creases',
        'axial_recess_candidate_m':.036,'before_bounds':original_bounds,
        'after_bounds':_face_bounds(result,range(len(result.polygons))),
        'tire_bounds_before':tire_bounds,'tire_bounds_after':_face_bounds(result,tire_after_faces),
        'tire_geometry_unchanged':True,'tire_geometry_sha256':tire_before,
        'retained_barrel_faces':len(barrel_faces),'source_barrel_geometry_sha256':barrel_before,
        'all_retained_geometry_unchanged':True,'retained_geometry_sha256':retained_before,
        'normal_check':winding,'source_license':'CC-BY-4.0','source_author':AUTHOR,
        'status':'DERIVED_REFERENCE_FACE_PENDING_R05_F242_F101_QA'}
    obj['rim_derivation'] = json.dumps(record,sort_keys=True)
    if old.users==0:
        bpy.data.meshes.remove(old)
    return record


def _repair_visible_panel_normals(obj):
    """Crease-limited normal correction on the actual hood/front-fender islands.

    Adapted from the verified V2 corner-normal method. The E46 normals are not
    flat: its reduced hood has a 46-degree 90th-percentile face/normal mismatch,
    with reflected triangular patches visible in F101. Limit the correction
    to those three observed panels, with no geometry, UV or silhouette changes.
    """
    import numpy as np
    mesh = obj.data
    mesh.update()
    normals = np.array([n.vector[:] for n in mesh.corner_normals], dtype=float)
    normal_hash_before = hashlib.sha256(normals.astype(np.float32).tobytes()).hexdigest()
    uv_hash_before = hashlib.sha256(b''.join(
        np.array([value.uv[:] for value in layer.data], dtype=np.float32).tobytes()
        for layer in mesh.uv_layers)).hexdigest()
    positions = np.array([v.co[:] for v in mesh.vertices], dtype=float)
    adjacency = [set() for _ in mesh.vertices]
    for edge in mesh.edges:
        a, b = edge.vertices
        adjacency[a].add(b)
        adjacency[b].add(a)
    selected, seen, panels = {}, set(), []
    for start in range(len(mesh.vertices)):
        if start in seen:
            continue
        stack, component = [start], []
        seen.add(start)
        while stack:
            vi = stack.pop()
            component.append(vi)
            for other in adjacency[vi]:
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        if len(component) < 200:
            continue
        world = [obj.matrix_world @ mesh.vertices[vi].co for vi in component]
        lo = [min(p[k] for p in world) for k in range(3)]
        hi = [max(p[k] for p in world) for k in range(3)]
        hood = (lo[0] < -0.6 and hi[0] > 0.6 and lo[1] < -2.1
                and -1.0 < hi[1] < -0.7 and lo[2] > 0.49 and hi[2] < 1.03)
        fender = ((lo[0] > 0.65 or hi[0] < -0.65) and lo[1] < -1.85
                  and -0.85 < hi[1] < -0.65 and 0.20 < lo[2] < 0.35
                  and 0.80 < hi[2] < 0.95)
        if hood or fender:
            panel_id = len(panels)
            for vi in component:
                selected[vi] = panel_id
            panels.append({'kind': 'hood' if hood else 'front_fender',
                           'vertices': len(component), 'bounds': [lo, hi]})
    before = _position_hash(mesh)
    topology_before = hashlib.sha256(b''.join(struct.pack('<I', loop.vertex_index)
                                              for loop in mesh.loops)).hexdigest()
    groups, corner_faces, corner_weights = {}, {}, {}
    cosine = math.cos(math.radians(35))
    modified_faces = 0
    for poly in mesh.polygons:
        ids = list(poly.loop_indices)
        vertices = [mesh.loops[li].vertex_index for li in ids]
        if not vertices or vertices[0] not in selected:
            continue
        panel_id = selected[vertices[0]]
        modified_faces += 1
        poly.use_smooth = True
        for k, li in enumerate(ids):
            vi = vertices[k]
            point = positions[vi]
            a = positions[vertices[k - 1]] - point
            b = positions[vertices[(k + 1) % len(vertices)]] - point
            denom = np.linalg.norm(a) * np.linalg.norm(b)
            weight = math.acos(float(np.clip(np.dot(a, b) / denom, -1, 1))) if denom > 1e-16 else 0
            groups.setdefault((panel_id, *np.round(point, 6)), []).append(li)
            corner_faces[li] = np.array(poly.normal[:], dtype=float)
            corner_weights[li] = weight
    for ids in groups.values():
        face_normals = np.array([corner_faces[li] for li in ids])
        weights = np.array([corner_weights[li] for li in ids])
        for li in ids:
            allowed = face_normals @ corner_faces[li] >= cosine
            direction = np.sum(face_normals[allowed] * weights[allowed, None], axis=0)
            length = np.linalg.norm(direction)
            normals[li] = direction / length if length > 1e-12 else corner_faces[li]
    if modified_faces:
        mesh.normals_split_custom_set(normals.tolist())
        mesh.update()
    topology_after = hashlib.sha256(b''.join(struct.pack('<I', loop.vertex_index)
                                             for loop in mesh.loops)).hexdigest()
    uv_hash_after = hashlib.sha256(b''.join(
        np.array([value.uv[:] for value in layer.data], dtype=np.float32).tobytes()
        for layer in mesh.uv_layers)).hexdigest()
    if (before != _position_hash(mesh) or topology_before != topology_after
            or uv_hash_before != uv_hash_after):
        raise RuntimeError('Panel normal correction changed geometry/topology/UV')
    normal_hash_after = hashlib.sha256(np.array(
        [n.vector[:] for n in mesh.corner_normals], dtype=np.float32).tobytes()).hexdigest()
    return {'mesh': obj.name, 'panels': panels, 'modified_faces': modified_faces,
            'crease_degrees': 35, 'geometry_topology_uv_unchanged': True,
            'position_sha256': before, 'topology_sha256': topology_before,
            'uv_sha256': uv_hash_before, 'normal_sha256_before': normal_hash_before,
            'normal_sha256_after': normal_hash_after}


def _reference_black_mirror_housings(obj):
    """Assign only the two original painted shells seen black in F0/F438.

    Source Object_12 stores the shells as separate connected islands. Reflective
    faces/glass use other source geometry and materials; neither is replaced.
    Called for clean cars only: the dirty/stripped states remain unchanged.
    """
    mesh = obj.data
    adjacency = [set() for _ in mesh.vertices]
    for edge in mesh.edges:
        a, b = edge.vertices
        adjacency[a].add(b)
        adjacency[b].add(a)
    selected, seen, shells = set(), set(), []
    for start in range(len(mesh.vertices)):
        if start in seen:
            continue
        seen.add(start)
        stack, component = [start], []
        while stack:
            vi = stack.pop()
            component.append(vi)
            for other in adjacency[vi]:
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        points = [obj.matrix_world @ mesh.vertices[vi].co for vi in component]
        lo = [min(p[k] for p in points) for k in range(3)]
        hi = [max(p[k] for p in points) for k in range(3)]
        if (50 < len(component) < 220 and (lo[0] > .75 or hi[0] < -.75)
                and lo[1] > -.65 and hi[1] < -.43
                and lo[2] > .89 and hi[2] < 1.04
                and .15 < hi[0]-lo[0] < .21):
            selected.update(component)
            shells.append({'side': 'driver' if lo[0] > 0 else 'passenger',
                           'vertices': len(component), 'bounds_car_local': [lo,hi]})
    paint_slots = {i for i,mat in enumerate(mesh.materials)
                   if mat and _source_material_name(mat)=='Car_Paint_-_All_Colors'}
    faces = [p for p in mesh.polygons if p.material_index in paint_slots
             and all(vi in selected for vi in p.vertices)]
    if len(shells) != 2 or len(faces) != 334:
        raise RuntimeError('Could not isolate the two original painted E46 mirror shells')
    positions_before = _position_hash(mesh)
    topology_before = [tuple(p.vertices) for p in mesh.polygons]
    normals_before = [tuple(n.vector) for n in mesh.corner_normals]
    uv_before = [tuple(loop.uv) for layer in mesh.uv_layers for loop in layer.data]
    slots_before = [p.material_index for p in mesh.polygons]
    mat = bpy.data.materials.new('V01_REFERENCE_BLACK_MIRROR_HOUSING')
    _set(mat, 'Base Color', (.008,.009,.011,1))
    _set(mat, 'Metallic', 0)
    _set(mat, 'Roughness', .28)
    _set(mat, 'Coat Weight', .15)
    _set(mat, 'Coat Roughness', .22)
    mat['vehicle_component'] = 'mirror_housing'
    mat['v01_source_material'] = 'Car_Paint_-_All_Colors'
    mat['derivation'] = 'Observed black clean mirror shells F0/F438; original geometry retained'
    slot = len(mesh.materials)
    mesh.materials.append(mat)
    for poly in faces:
        poly.material_index = slot
    selected_faces = {p.index for p in faces}
    fixed_faces_unchanged = all(p.material_index==slots_before[p.index]
                                for p in mesh.polygons if p.index not in selected_faces)
    if (positions_before != _position_hash(mesh)
            or topology_before != [tuple(p.vertices) for p in mesh.polygons]
            or normals_before != [tuple(n.vector) for n in mesh.corner_normals]
            or uv_before != [tuple(loop.uv) for layer in mesh.uv_layers for loop in layer.data]
            or not fixed_faces_unchanged):
        raise RuntimeError('Mirror material assignment altered geometry or another face')
    return {'mesh':obj.name, 'shells':shells, 'reassigned_faces':len(faces),
            'source_position_sha256':positions_before,
            'positions_topology_normals_uv_unchanged':True,
            'all_other_material_assignments_unchanged':True,
            'glass_and_reflective_materials_untouched':True,
            'material':mat.name, 'evidence_frames':[0,438],
            'status':'REFERENCE_MATERIAL_PENDING_ACTUAL_CANARY'}


def _thin_glass(mat, tint=(0.88, 0.92, 0.95, 1)):
    """Symmetric air/thin-sheet/air approximation without false backface TIR."""
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputMaterial')
    transparent = nodes.new('ShaderNodeBsdfTransparent')
    transparent.inputs['Color'].default_value = tint
    reflection = nodes.new('ShaderNodeBsdfPrincipled')
    reflection.inputs['Base Color'].default_value = (0.96, 0.98, 1.0, 1)
    reflection.inputs['Metallic'].default_value = 1.0
    reflection.inputs['Roughness'].default_value = 0.055
    fresnel = nodes.new('ShaderNodeFresnel')
    fresnel.inputs['IOR'].default_value = 1.45
    # Cycles 4.3.2 reciprocates Fresnel-node IOR on a backface. That rule is
    # appropriate inside solid glass, but both sides of this transparent
    # thin sheet are air. Compensate the input only on the backface; Cycles
    # then evaluates the same exact dielectric Fresnel on either side.
    # Exterior reflectance, tint and real grazing reflection are unchanged.
    geometry = nodes.new('ShaderNodeNewGeometry')
    offset = nodes.new('ShaderNodeMath');offset.operation='MULTIPLY'
    offset.inputs[1].default_value=1/1.45-1.45
    ior = nodes.new('ShaderNodeMath');ior.operation='ADD'
    ior.inputs[1].default_value=1.45
    links.new(geometry.outputs['Backfacing'],offset.inputs[0])
    links.new(offset.outputs[0],ior.inputs[0])
    links.new(ior.outputs[0],fresnel.inputs['IOR'])
    mix = nodes.new('ShaderNodeMixShader')
    links.new(fresnel.outputs['Fac'], mix.inputs[0])
    links.new(transparent.outputs[0], mix.inputs[1])
    links.new(reflection.outputs['BSDF'], mix.inputs[2])
    links.new(mix.outputs[0], out.inputs['Surface'])
    mat['optical_model'] = 'Symmetric exact dielectric Fresnel plus unrefracted transmission through source thin sheet'
    mat['thin_sheet_front_ior']=1.45
    mat['thin_sheet_back_ior']=1/1.45
    mat['fresnel_backface_compensation']='Cycles 4.3.2 kernel reciprocation cancelled for air on both sides'


def _separate_headlamp_lens(obj):
    source = next((m for m in obj.data.materials if m and
                   _source_material_name(m) == 'Glass_ext-tinted'), None)
    if source is None:
        return 0
    lens = source.copy()
    lens.name = 'V01_CLEAR_HEADLAMP_SHEET'
    lens['vehicle_component'] = 'headlamp_cover'
    _thin_glass(lens, (0.985, 0.99, 1.0, 1))
    index = len(obj.data.materials)
    obj.data.materials.append(lens)
    count = 0
    for poly in obj.data.polygons:
        center = obj.matrix_world @ poly.center
        if center.z < 0.80 and center.y < -1.75:
            poly.material_index = index
            count += 1
    return count


def _clean_rear_lamp_lenses(imported, root):
    """Give only the existing rear covers real thin-sheet transmission.

    The source clear/red covers use glTF alpha=.75 with very dark surface
    RGB and no transmission extension. That leaves a mostly opaque diffuse
    veil over the native reflector/lens geometry. Keep every original rear
    triangle and its internal detail; separate the shared front indicators.
    Tint is an optical prior awaiting the F32/F309/F329 native canaries.
    """
    if root.get('vehicle_state') != 'clean':
        raise RuntimeError('Rear lens refinement is restricted to the clean car')
    specs = (
        ('Object_48/side-indicator-light_22/GLTF_SceneRootNode/root/Sketchfab_model',
         'Glass_-_Clear_-_Bumps', (592, 992), 402, 'clear', (.965, .98, .995, 1.)),
        ('Object_256/tail-light-cover_127/GLTF_SceneRootNode/root/Sketchfab_model',
         'Glass_ext-red', (219, 364), 364, 'red', (.85, .07, .03, 1.)),
    )
    def shape_hashes(mesh):
        return {
            'positions': _position_hash(mesh),
            'topology': hashlib.sha256(b''.join(
                struct.pack('<I', len(poly.vertices)) +
                b''.join(struct.pack('<I', vi) for vi in poly.vertices)
                for poly in mesh.polygons)).hexdigest(),
            'corner_normals': hashlib.sha256(b''.join(
                struct.pack('<3f', *normal.vector) for normal in mesh.corner_normals)).hexdigest(),
            'uv': hashlib.sha256(b''.join(
                layer.name.encode('utf-8') + b'\0' + b''.join(
                    struct.pack('<2f', *row.uv) for row in layer.data)
                for layer in mesh.uv_layers)).hexdigest(),
        }
    records = []
    inverse = root.matrix_world.inverted()
    for source_part, source_material, counts, expected_faces, role, tint in specs:
        matches = [obj for obj in imported if obj.type == 'MESH'
                   and obj.get('sourcePart') == source_part]
        if len(matches) != 1:
            raise RuntimeError('Rear lens source owner is missing or ambiguous: ' + source_part)
        obj = matches[0]; mesh = obj.data
        if (len(mesh.vertices), len(mesh.polygons)) != counts:
            raise RuntimeError('Rear lens source topology changed: ' + obj.name)
        matrix = inverse @ obj.matrix_world
        points = [matrix @ vertex.co for vertex in mesh.vertices]
        source_slots = {i for i, mat in enumerate(mesh.materials)
                        if mat and _source_material_name(mat) == source_material}
        if len(source_slots) != 1:
            raise RuntimeError('Rear lens source material is not unique: ' + obj.name)
        faces = [poly for poly in mesh.polygons if poly.material_index in source_slots
                 and all(points[vi].y > 1.5 for vi in poly.vertices)]
        if len(faces) != expected_faces:
            raise RuntimeError('Rear lens face partition differs from the locked source: ' + obj.name)
        chosen = [points[vi] for poly in faces for vi in poly.vertices]
        bounds = [[min(p[k] for p in chosen) for k in range(3)],
                  [max(p[k] for p in chosen) for k in range(3)]]
        if not (bounds[0][1] > 1.8 and bounds[0][2] > .68 and bounds[1][2] < .90):
            raise RuntimeError('Rear lens selection contains unrelated car geometry')
        before = shape_hashes(mesh)
        slots_before = [poly.material_index for poly in mesh.polygons]
        original = mesh.materials[next(iter(source_slots))]
        lens = original.copy(); lens.name = 'V01 clean rear ' + role + ' dielectric lens'
        if lens.node_tree is original.node_tree:
            raise RuntimeError('Rear lens material copy unexpectedly shares its source node graph')
        _thin_glass(lens, tint)
        lens['vehicle_component'] = 'rear_' + role + '_lamp_cover'
        lens['derivation'] = 'Original rear cover triangles; thin dielectric transmission replaces opaque alpha veil; no emission'
        lens['source_license'] = 'CC-BY-4.0'; lens['source_author'] = AUTHOR
        slot = len(mesh.materials); mesh.materials.append(lens)
        selected = {poly.index for poly in faces}
        for poly in faces:
            poly.material_index = slot
        after = shape_hashes(mesh)
        unchanged_slots = all(poly.material_index == slots_before[poly.index]
                              for poly in mesh.polygons if poly.index not in selected)
        if before != after or not unchanged_slots:
            raise RuntimeError('Rear lens assignment altered geometry, UV, normals or another material face')
        records.append({'role': role, 'object': obj.name, 'source_part': source_part,
            'source_material': source_material, 'source_topology': list(counts),
            'selected_face_count': len(faces), 'selected_face_ids': sorted(selected),
            'selected_bounds_car_m': bounds, 'before': before, 'after': after,
            'all_other_faces_material_unchanged': unchanged_slots,
            'new_material': lens.name, 'transmission_tint': list(tint),
            'fresnel_ior': 1.45, 'cover_emission_strength': 0.,
            'original_source_material_retained': original.name})
    return {'schema': 'V01_CLEAN_REAR_LAMP_THIN_COVERS_R13',
        'source_sha256': ASSET_SHA256, 'roles': records,
        'only_original_clean_rear_lens_material_faces_changed': True,
        'geometry_camera_world_cabin_glass_front_lights_unchanged': True,
        'canary_frames': [32, 309, 329], 'front_holdout_frames': [343],
        'status': 'CANDIDATE_PENDING_GITHUB_REAR_LAMP_VISUAL_AND_MOTION_QA',
        'visual_pass': False, 'motion_pass': False}


def _add_source_roof_lining(source, root):
    """Opaque cabin lining derived only from the original curved roof island.

    R02 F410's exterior viewpoint exposed the windscreen; it did not prove a
    transparent body. GLB audit separately confirms no broad interior lining.
    This derived surface stays below/inside the existing roof, with one small
    front header visible in the reference. Exterior source geometry is intact.
    """
    mesh = source.data
    source_hash_before = _position_hash(mesh)
    adjacency = [set() for _ in mesh.vertices]
    for edge in mesh.edges:
        a, b = edge.vertices
        adjacency[a].add(b)
        adjacency[b].add(a)
    roof, seen = set(), set()
    for start in range(len(mesh.vertices)):
        if start in seen:
            continue
        stack, component = [start], []
        seen.add(start)
        while stack:
            vi = stack.pop()
            component.append(vi)
            for other in adjacency[vi]:
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        points = [source.matrix_world @ mesh.vertices[vi].co for vi in component]
        lo = [min(p[k] for p in points) for k in range(3)]
        hi = [max(p[k] for p in points) for k in range(3)]
        if (len(component)>100 and lo[0]<-.45 and hi[0]>.45
                and lo[1]<-.20 and hi[1]>.90 and lo[2]>1.24 and hi[2]<1.40):
            roof.update(component)
    if not roof:
        raise RuntimeError('Cannot identify original E46 roof for interior lining')
    lining = source.copy()
    lining.data = mesh.copy()
    lining.name = 'V01_E46_DERIVED_ROOF_LINING'
    bpy.context.scene.collection.objects.link(lining)
    bm = bmesh.new()
    bm.from_mesh(lining.data)
    remove = [vert for vert in bm.verts if vert.index not in roof]
    bmesh.ops.delete(bm,geom=remove,context='VERTS')
    bm.to_mesh(lining.data)
    bm.free()
    lining.data.transform(source.matrix_world)
    for vertex in lining.data.vertices:
        vertex.co.x *= .96
        vertex.co.z -= .032
    lining.data.update()
    lining.parent = root
    lining.matrix_parent_inverse.identity()
    lining.matrix_basis.identity()
    mat = bpy.data.materials.new('V01_OPAQUE_CHARCOAL_HEADLINER')
    _set(mat,'Base Color',(.055,.052,.048,1))
    _set(mat,'Metallic',0)
    _set(mat,'Roughness',.92)
    _set(mat,'Specular IOR Level',.14)
    _set(mat,'Coat Weight',0)
    _set(mat,'Transmission Weight',0)
    _set(mat,'Alpha',1)
    mat.use_backface_culling = False
    lining.data.materials.clear()
    lining.data.materials.append(mat)
    for poly in lining.data.polygons:
        poly.material_index = 0
    lining['asset_source'] = SOURCE_URL
    lining['asset_author'] = AUTHOR
    lining['asset_license'] = 'CC-BY-4.0'
    lining['derivation'] = 'Original roof island inset 32mm, width reduced 4%, opaque matte cabin material; outer body unchanged'

    # Small rounded front header beneath the source roof's leading edge.
    sx, sy, sz = .49,.075,.028
    header_mesh = bpy.data.meshes.new('V01_INTERIOR_FRONT_HEADER_MESH')
    header_mesh.from_pydata([(-sx,-sy,-sz),(sx,-sy,-sz),(sx,sy,-sz),(-sx,sy,-sz),
                             (-sx,-sy,sz),(sx,-sy,sz),(sx,sy,sz),(-sx,sy,sz)],[],
                            [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),
                             (2,3,7,6),(3,0,4,7)])
    header_mesh.materials.append(mat)
    header_mesh.update()
    header = bpy.data.objects.new('V01_INTERIOR_FRONT_HEADER',header_mesh)
    bpy.context.scene.collection.objects.link(header)
    header.parent = root
    header.location = (0,-.195,1.252)
    bevel = header.modifiers.new('Padded header edge','BEVEL')
    bevel.width = .019
    bevel.segments = 3
    header['derivation'] = 'Authored visible padded header inside original roof envelope; no exterior replacement'
    points = [v.co for v in lining.data.vertices]
    if source_hash_before != _position_hash(source.data):
        raise RuntimeError('Derived roof lining changed original exterior geometry')
    record = {'source_roof_vertices':len(roof),'lining_vertices':len(lining.data.vertices),
              'lining_faces':len(lining.data.polygons),'lining_position_sha256':_position_hash(lining.data),
              'lining_car_local_bounds':[[min(p[k] for p in points) for k in range(3)],
                                         [max(p[k] for p in points) for k in range(3)]],
              'source_roof_position_sha256_unchanged':source_hash_before,
              'header_car_local_center':list(header.location),
              'opacity':1.0,'transmission':0.0,
              'status':'DERIVED_INTERIOR_PENDING_CORRECTED_CAMERA_QA'}
    return [lining,header],record


def _paint(mat, state, coordinate_object=None):
    _set(mat, 'Base Color', (0.62, 0.006, 0.008, 1), unlink=True)
    _set(mat, 'Metallic', 0.36)
    _set(mat, 'Roughness', 0.18)
    _set(mat, 'Coat Weight', 0.48)
    _set(mat, 'Coat Roughness', 0.12)
    if state == 'clean':
        return
    if state == 'repair':
        # S12 is bare silver bodywork, not the red damaged state in S11.
        _set(mat, 'Base Color', (0.46, 0.45, 0.40, 1), unlink=True)
        _set(mat, 'Metallic', 0.82)
        _set(mat, 'Roughness', 0.39)
        _set(mat, 'Coat Weight', 0.05)
        return
    # F195/F225: broad surviving red paint, dusty hood haze, vertical door
    # streaks and much heavier lower-body wear. R03's 57% Noise125 color input
    # plus a .42-.55 ramp instead made every panel pale and finely stippled.
    # Author continuous three-dimensional masks in car-local metres; no image
    # projection, reference texture, camera-space mask or added geometry.
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = _principled(mat)
    tex = nodes.new('ShaderNodeTexCoord')
    tex.name = 'Dirty paint coordinates in car-local metres'
    tex.object = coordinate_object
    coordinates = tex.outputs['Object']

    def scalar(operation, a, b, name):
        node = nodes.new('ShaderNodeMath')
        node.operation, node.name = operation, name
        for index, value in enumerate((a, b)):
            if isinstance(value, (int, float)):
                node.inputs[index].default_value = value
            else:
                links.new(value, node.inputs[index])
        return node.outputs[0]

    def remap(value, low, high, start, end, name):
        node = nodes.new('ShaderNodeMapRange')
        node.name, node.clamp = name, True
        node.interpolation_type = 'SMOOTHSTEP'
        for socket, number in [('From Min', low), ('From Max', high),
                               ('To Min', start), ('To Max', end)]:
            node.inputs[socket].default_value = number
        links.new(value, node.inputs['Value'])
        return node.outputs['Result']

    def noise(name, scale, detail=2.0, stretch=None):
        vector = coordinates
        if stretch is not None:
            transform = nodes.new('ShaderNodeVectorMath')
            transform.operation, transform.name = 'MULTIPLY', name + ' directions'
            transform.inputs[1].default_value = stretch
            links.new(vector, transform.inputs[0])
            vector = transform.outputs['Vector']
        node = nodes.new('ShaderNodeTexNoise')
        node.name = name
        node.inputs['Scale'].default_value = scale
        node.inputs['Detail'].default_value = detail
        node.inputs['Roughness'].default_value = .65
        links.new(vector, node.inputs['Vector'])
        return node.outputs['Fac']

    def mix_color(factor, a, b, name):
        node = nodes.new('ShaderNodeMixRGB')
        node.name, node.blend_type = name, 'MIX'
        if isinstance(factor, (int, float)):
            node.inputs[0].default_value = factor
        else:
            links.new(factor, node.inputs[0])
        for index, value in enumerate((a, b), 1):
            if isinstance(value, tuple):
                node.inputs[index].default_value = value
            else:
                links.new(value, node.inputs[index])
        return node.outputs['Color']

    xyz = nodes.new('ShaderNodeSeparateXYZ')
    links.new(coordinates, xyz.inputs[0])
    lower = remap(xyz.outputs['Z'], .26, .86, 1.0, 0.0,
                  'Grime accumulates below door belt and on lower bumper')
    broad = noise('Broad aged paint patches, approximately 0.3m', 2.7, 3.0)
    red = nodes.new('ShaderNodeValToRGB')
    red.name = 'Surviving faded red paint, not beige grain'
    red.color_ramp.elements[0].position = .20
    red.color_ramp.elements[0].color = (.27, .009, .006, 1)
    red.color_ramp.elements[1].position = .80
    red.color_ramp.elements[1].color = (.58, .026, .012, 1)
    links.new(broad, red.inputs['Fac'])

    # Tall irregular streaks remain sparse on upper doors. The low-frequency
    # field controls coverage; fine noise can only roughen an existing edge.
    streak = remap(noise('Sparse vertical door weathering', 1.0, 2.0,
                        (13.0, 18.0, 1.4)), .64, .77, 0, 1,
                   'Sparse runoff selection')
    wear_field = scalar('ADD', broad, scalar('MULTIPLY', lower, .21,
                                             'Lower-body wear bias'),
                        'Broad wear plus lower-body accumulation')
    wear_field = scalar('ADD', wear_field,
                        scalar('MULTIPLY', streak, .14, 'Vertical streak influence'),
                        'Broad wear with sparse runoff')
    edge = scalar('SUBTRACT', noise('Chipped boundaries only', 22, 2), .5,
                  'Centered edge breakup')
    wear_field = scalar('ADD', wear_field,
                        scalar('MULTIPLY', edge, .05, 'Small boundary breakup'),
                        'Large worn patches with irregular edges')
    wear = remap(wear_field, .57, .72, 0, .94,
                 'Broad beige wear coverage, retaining red upper panels')

    # Soft haze on the actual hood region. Ellipsoid dimensions come from the
    # licensed hood bounds; this is a static material field attached to the car.
    offset = nodes.new('ShaderNodeVectorMath')
    offset.operation, offset.name = 'SUBTRACT', 'Hood haze center'
    offset.inputs[1].default_value = (0, -1.45, .89)
    links.new(coordinates, offset.inputs[0])
    stretch = nodes.new('ShaderNodeVectorMath')
    stretch.operation, stretch.name = 'MULTIPLY', 'Hood haze extent'
    stretch.inputs[1].default_value = (1.3, .8, 3.0)
    links.new(offset.outputs['Vector'], stretch.inputs[0])
    distance = nodes.new('ShaderNodeVectorMath')
    distance.operation = 'LENGTH'
    links.new(stretch.outputs['Vector'], distance.inputs[0])
    haze = remap(distance.outputs['Value'], .15, 1.10, .25, .035,
                 'Dusty hood glaze without white paint replacement')
    faded = mix_color(haze, red.outputs['Color'], (.42, .34, .24, 1),
                      'Red paint beneath broad dust haze')
    worn = mix_color(wear, faded, (.40, .30, .18, 1),
                     'Aged paint and broad tan surface wear')

    scuff = remap(noise('Sparse lengthwise scuffs', 1.0, 2.0,
                       (28.0, 2.2, 85.0)), .70, .81, 0, 1,
                  'Thin discontinuous scuffs, not all-over grain')
    scuff = scalar('MULTIPLY', scuff,
                   scalar('ADD', .16, scalar('MULTIPLY', lower, .29,
                                             'Lower scuff strength'),
                          'Localized scuff opacity'), 'Sparse scuff coverage')
    color = mix_color(scuff, worn, (.62, .51, .34, 1),
                      'Sparse exposed pale scuffs over broad aged paint')
    links.new(color, shader.inputs['Base Color'])
    _set(mat, 'Metallic', .10)
    _set(mat, 'Coat Weight', .07)
    roughness = remap(wear, 0, .94, .48, .85, 'Rougher exposed grime')
    links.new(roughness, shader.inputs['Roughness'])
    fine = noise('Microscopic surface roughness only, no color connection', 125, 2)
    bump = nodes.new('ShaderNodeBump')
    bump.name = 'Shallow paint wear, not 3mm plaster'
    bump.inputs['Strength'].default_value = .12
    bump.inputs['Distance'].default_value = .00012
    links.new(fine, bump.inputs['Height'])
    links.new(bump.outputs['Normal'], shader.inputs['Normal'])
    mat['dirty_paint_design_json'] = json.dumps({
        'revision': 'DIRTY_PAINT_R04_BROAD_WEAR',
        'observed_reference_frames': [195, 225],
        'coordinate_space': 'vehicle-root metres, +Z up, nose -Y',
        'broad_noise_scale_per_m': 2.7,
        'lower_grime_z_m': [.26, .86],
        'fine_noise_color_influence': 0,
        'bump_distance_m': .00012,
        'cause': 'R03 mixed 57 percent Noise125 into a narrow bright beige color ramp',
        'intent': 'Large red panels, hood haze, sparse vertical streaks, lower tan wear',
        'status': 'PENDING_GITHUB_F195_F225_VISUAL_QA',
    }, sort_keys=True)


def _open_driver_window(obj):
    """Remove the original front-side glass island; retain windscreen/quarter.

    Component bounds come from the GLB triangle topology, not a screen-space
    cutout. Full windshield spans both signs of X and is therefore excluded.
    """
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    seen, remove = set(), []
    for start in bm.verts:
        if start in seen:
            continue
        stack, component = [start], []
        seen.add(start)
        while stack:
            vert = stack.pop()
            component.append(vert)
            for edge in vert.link_edges:
                other = edge.other_vert(vert)
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        points = [obj.matrix_world @ v.co for v in component]
        lo = [min(p[k] for p in points) for k in range(3)]
        hi = [max(p[k] for p in points) for k in range(3)]
        if (lo[0] > 0.45 and hi[0] < 0.82 and lo[1] > -0.87
                and hi[1] < 0.65 and lo[2] > 0.84):
            remove.extend(component)
    if remove:
        bmesh.ops.delete(bm, geom=remove, context='VERTS')
        bm.to_mesh(obj.data)
        obj.data.update()
    bm.free()
    obj['driver_window_removed_vertices'] = len(remove)
    if not remove:
        raise RuntimeError('Could not identify the original driver-side glass island')


def _dirty_panel_position(point, panel):
    """The existing bounded dirty-body field, shared by attached source trim."""
    x, y, z = point
    result = [x, y, z]
    passenger_weight = max(0, min(1, (0.25-x)/1.0))
    front_weight = max(0, min(1, (-y-0.9)/1.15))
    if panel == 'hood':
        result[2] += .085*passenger_weight*front_weight
        result[1] += .018*passenger_weight*front_weight
    elif panel == 'bumper':
        result[2] -= .095*passenger_weight
        result[1] -= .075*passenger_weight
        result[0] -= .035*passenger_weight
        if z > .43:
            result[2] -= (.018*math.sin(x*37)+.011*math.sin(x*67))*passenger_weight
    else:
        raise ValueError('Unknown damaged panel attachment')
    return tuple(result)


def _damage_painted_body(obj):
    """Move actual panel islands: raised hood seam and hanging front bumper.

    S10 shows intact headlamp glass and a black separation beneath it. These
    edits use the existing hood/bumper geometry; they do not replace the lamp
    with a texture or deform the entire body. The camera canary must validate
    the amount of panel displacement against F211.
    """
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    inv = obj.matrix_world.inverted()
    affected, seen, panel_samples = 0, set(), []
    for start in bm.verts:
        if start in seen:
            continue
        stack, component = [start], []
        seen.add(start)
        while stack:
            vert = stack.pop()
            component.append(vert)
            for edge in vert.link_edges:
                other = edge.other_vert(vert)
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        points = [obj.matrix_world @ v.co for v in component]
        lo = [min(p[k] for p in points) for k in range(3)]
        hi = [max(p[k] for p in points) for k in range(3)]
        is_hood = (len(component) > 300 and lo[0] < -0.6 and hi[0] > 0.6
                   and lo[1] < -2.1 and -1.0 < hi[1] < -0.7
                   and lo[2] > 0.49 and 0.85 < hi[2] < 1.02)
        is_bumper = (len(component) > 300 and lo[1] < -2.15
                     and hi[1] < -1.7 and hi[2] < 0.56)
        if not (is_hood or is_bumper):
            continue
        panel = 'hood' if is_hood else 'bumper'
        source_points, deformed_points = [], []
        for vert in component:
            world = obj.matrix_world @ vert.co
            source_points.append(tuple(world))
            world = Vector(_dirty_panel_position(world, panel))
            deformed_points.append(tuple(world))
            vert.co = inv @ world
            affected += 1
        panel_samples.append({'panel': panel, 'source': source_points,
                              'deformed': deformed_points})
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    obj['dirty_state_displaced_panel_vertices'] = affected
    if not affected:
        raise RuntimeError('Could not identify the original hood/bumper islands')
    return panel_samples


def _dirty_attachment_role(source, low, high):
    """SourcePart is a merged-material label, not proof of one rigid part."""
    kidney = (low[0] > -.32 and high[0] < .32 and high[1] < -2.04
              and low[2] > .50 and high[2] < .75)
    if '/front-grill.001_' in source:
        return 'kidney_grille' if kidney else None
    if '/front-bumper-grill_' in source:
        if high[1] < -1.95 and high[2] < .44:
            return 'bumper_grille'
        if kidney:
            return 'kidney_grille'
        if (low[0] > -.28 and high[0] < .28 and low[1] > -1.30
                and high[1] < -1.10 and low[2] > .89 and high[2] < .95):
            return 'hood_vent'
    # The misleadingly named hood-plastic-trim mesh contains window frames
    # and fixed cowl pieces. None belongs to the moving hood or bumper.
    return None


def _dirty_attachment_position(point, attachment):
    """Coherent affine trim map tied to the actual source attachment bounds.

    A literal vertexwise clamped paint field folds one long thin grille
    triangle where x crosses .25. The grille attaches at its two side edges:
    fit those to the existing field and keep its unsupported lattice affine.
    The hood vent additionally follows the local fore/aft hood slope.
    """
    specs = {'kidney_grille': ('hood', -.2785, .2785, -2.14, .62),
             'bumper_grille': ('bumper', -.346, .346, -2.10, .32),
             'hood_vent': ('hood', -.260, .260, -1.20, .925)}
    panel, left, right, y, z = specs[attachment]
    a, b = (left, y, z), (right, y, z)
    da = tuple(m-v for m, v in zip(_dirty_panel_position(a, panel), a))
    db = tuple(m-v for m, v in zip(_dirty_panel_position(b, panel), b))
    t = (point[0]-left)/(right-left)
    delta = [u+(v-u)*t for u, v in zip(da, db)]
    if attachment == 'hood_vent':
        a, b = (0, y-.05, z), (0, y+.05, z)
        da = tuple(m-v for m, v in zip(_dirty_panel_position(a, panel), a))
        db = tuple(m-v for m, v in zip(_dirty_panel_position(b, panel), b))
        for k in range(3):
            delta[k] += (db[k]-da[k])*(point[1]-y)/.10
    return tuple(p+d for p, d in zip(point, delta))


def _deform_dirty_attachments(objects, panel_samples):
    """Move only native grille/hood trim that belongs to the displaced panels.

    R04 moved paint but left kidney chrome/bars, hood-vent lattice and lower
    bumper grille pristine. The glTF merged these with fixed fender vents,
    so select actual connected islands before sharing the displacement.
    Source Object_59 is window/cowl trim and is deliberately excluded.
    """
    from mathutils import Matrix
    import numpy as np
    selectors = ['/front-grill.001_', '/front-bumper-grill_']
    records = []
    for obj in objects:
        source = obj.get('sourcePart', '')
        if obj.type != 'MESH' or not any(key in source for key in selectors):
            continue
        mesh, matrix = obj.data, obj.matrix_world.copy()
        inverse = matrix.inverted()
        original = [matrix @ vertex.co for vertex in mesh.vertices]
        original_normals = [Vector(n.vector) for n in mesh.corner_normals]
        topology = [tuple(face.vertices) for face in mesh.polygons]
        before_hash = _position_hash(mesh)
        before_bounds = [[min(p[k] for p in original) for k in range(3)],
                         [max(p[k] for p in original) for k in range(3)]]
        alignment_before = [sum((original_normals[li] for li in face.loop_indices),
                                Vector()).normalized().dot(face.normal)
                            for face in mesh.polygons]
        opposed_before = sum(value < -.25 for value in alignment_before)
        adjacency = [set() for _ in mesh.vertices]
        for edge in mesh.edges:
            a, b = edge.vertices
            adjacency[a].add(b)
            adjacency[b].add(a)
        attachment_names = ['kidney_grille', 'hood_vent', 'bumper_grille']
        roles, seen = [None]*len(mesh.vertices), set()
        island_counts = {kind: 0 for kind in attachment_names}
        for start in range(len(mesh.vertices)):
            if start in seen:
                continue
            stack, component = [start], []
            seen.add(start)
            while stack:
                index = stack.pop()
                component.append(index)
                for other in adjacency[index]:
                    if other not in seen:
                        seen.add(other)
                        stack.append(other)
            low = [min(original[i][k] for i in component) for k in range(3)]
            high = [max(original[i][k] for i in component) for k in range(3)]
            role = _dirty_attachment_role(source, low, high)
            if role:
                island_counts[role] += 1
                for index in component:
                    roles[index] = role
        untouched = [i for i, role in enumerate(roles) if role is None]
        untouched_hash = hashlib.sha256(b''.join(struct.pack('<3f', *mesh.vertices[i].co)
                                                for i in untouched)).hexdigest()
        normal_to_world = matrix.to_3x3().inverted().transposed()
        normal_to_local = matrix.to_3x3().transposed()
        normal_maps, deformed = [], []
        field_deviations = []
        for vertex, point, attachment in zip(mesh.vertices, original, roles):
            if attachment is None:
                deformed.append(point.copy())
                normal_maps.append(None)
                continue
            moved = Vector(_dirty_attachment_position(point, attachment))
            panel = 'bumper' if attachment == 'bumper_grille' else 'hood'
            field_deviations.append((moved-Vector(_dirty_panel_position(point, panel))).length)
            vertex.co = inverse @ moved
            deformed.append(moved)
            columns, epsilon = [], .0001
            for axis in range(3):
                positive, negative = list(point), list(point)
                positive[axis] += epsilon
                negative[axis] -= epsilon
                a = _dirty_attachment_position(positive, attachment)
                b = _dirty_attachment_position(negative, attachment)
                columns.append(tuple((x-y)/(2*epsilon) for x, y in zip(a, b)))
            jacobian = Matrix([[columns[column][row] for column in range(3)]
                               for row in range(3)])
            if jacobian.determinant() <= 0:
                raise RuntimeError('Dirty attachment deformation inverted a source surface')
            normal_maps.append(normal_to_local @ jacobian.inverted().transposed()
                               @ normal_to_world)
        restored = [(normal_maps[loop.vertex_index] @ original_normals[loop.index]).normalized()
                    if normal_maps[loop.vertex_index] is not None else original_normals[loop.index]
                    for loop in mesh.loops]
        mesh.update()
        mesh.normals_split_custom_set(restored)
        mesh.update()
        if topology != [tuple(face.vertices) for face in mesh.polygons]:
            raise RuntimeError('Dirty attachment changed source topology')
        actual_normals = [Vector(n.vector) for n in mesh.corner_normals]
        alignment_after = [sum((actual_normals[li] for li in face.loop_indices),
                               Vector()).normalized().dot(face.normal)
                           for face in mesh.polygons]
        opposed_after = sum(value < -.25 for value in alignment_after)
        newly_opposed = sum(a >= .25 and b < -.25 for a, b in zip(alignment_before, alignment_after))
        minimum_normal_dot = min(a.dot(b) for a, b in zip(original_normals, actual_normals))
        if minimum_normal_dot < .85 or newly_opposed:
            raise RuntimeError('Dirty attachment introduced opposed source normals')
        if untouched_hash != hashlib.sha256(b''.join(struct.pack('<3f', *mesh.vertices[i].co)
                                                     for i in untouched)).hexdigest():
            raise RuntimeError('Dirty attachment changed a fixed fender/cowl/window island')
        max_displacement = max((a-b).length for a, b in zip(original, deformed))
        if max_displacement > .155:
            raise RuntimeError('Dirty attachment exceeded the existing bounded body displacement')

        # Record actual near-contact source-vertex pairs before/after motion.
        # These diagnose retained attachment gaps without claiming welded
        # topology between the licensed model's originally separate meshes.
        anchors = []
        for attachment in attachment_names:
            panel = 'bumper' if attachment == 'bumper_grille' else 'hood'
            selected = [i for i, role in enumerate(roles) if role == attachment]
            if not selected:
                continue
            panel_data = next(row for row in panel_samples if row['panel'] == panel)
            panel_points = np.asarray(panel_data['source'], dtype=np.float64)
            nearest = []
            for start in range(0, len(selected), 256):
                chunk = selected[start:start+256]
                points = np.asarray([original[index][:] for index in chunk])
                squared = ((points[:, None, :]-panel_points[None, :, :])**2).sum(axis=2)
                others = squared.argmin(axis=1)
                nearest.extend((math.sqrt(float(squared[i, other])), index, int(other))
                               for i, (index, other) in enumerate(zip(chunk, others)))
            nearest.sort()
            chosen = []
            for gap, index, other in nearest:
                if chosen and any((original[index]-Vector(row['part_source_point'])).length < .12
                                  for row in chosen):
                    continue
                after_panel = Vector(panel_data['deformed'][other])
                chosen.append({'panel': panel, 'attachment': attachment,
                               'part_source_point': list(original[index]),
                               'panel_source_point': list(panel_points[other]),
                               'part_deformed_point': list(deformed[index]),
                               'panel_deformed_point': list(after_panel),
                               'gap_before_m': gap,
                               'gap_after_m': (deformed[index]-after_panel).length})
                if len(chosen) == 3:
                    break
            anchors.extend(chosen)
        record = {'source_part': source, 'object': obj.name,
                  'selected_islands_by_attachment': island_counts,
                  'selected_vertices_by_attachment': {kind: roles.count(kind) for kind in attachment_names},
                  'fixed_vertices_unchanged': len(untouched), 'fixed_position_sha256': untouched_hash,
                  'vertices': len(mesh.vertices), 'topology_unchanged': True,
                  'source_position_sha256': before_hash,
                  'deformed_position_sha256': _position_hash(mesh),
                  'bounds_before': before_bounds,
                  'bounds_after': [[min(p[k] for p in deformed) for k in range(3)],
                                   [max(p[k] for p in deformed) for k in range(3)]],
                  'max_displacement_m': max_displacement,
                  'maximum_interior_deviation_from_paint_field_m': max(field_deviations),
                  'attachment_map': 'Affine from source side anchors; hood vent includes fore/aft slope; avoids clamp-induced lattice triangle folding',
                  'opposed_faces_before': opposed_before, 'opposed_faces_after': opposed_after,
                  'newly_opposed_previously_aligned_faces': newly_opposed,
                  'minimum_old_new_normal_dot': minimum_normal_dot,
                  'near_contact_anchors': anchors,
                  'status': 'PENDING_GITHUB_F195_F210_F225'}
        obj['dirty_attachment_json'] = json.dumps(record, sort_keys=True)
        records.append(record)
    if len(records) != len(selectors):
        raise RuntimeError('Missing a licensed native dirty-panel attachment')
    return records


def _windshield_surface_sample(triangles, x, z):
    """Intersect the source pane at X/Z by exact triangle barycentrics.

    The original curved screen is single-valued along Y.  If overlapping
    sheets ever occur, the smallest Y is the front-facing outer surface.
    """
    candidates = []
    for index, row in enumerate(triangles):
        a, b, c = row['points']
        determinant = (b[2]-c[2])*(a[0]-c[0])+(c[0]-b[0])*(a[2]-c[2])
        if abs(determinant) < 1e-12:
            continue
        u = ((b[2]-c[2])*(x-c[0])+(c[0]-b[0])*(z-c[2]))/determinant
        v = ((c[2]-a[2])*(x-c[0])+(a[0]-c[0])*(z-c[2]))/determinant
        w = 1-u-v
        if min(u, v, w) < -1e-7:
            continue
        y = u*a[1]+v*b[1]+w*c[1]
        candidates.append({'point': (x, y, z), 'normal': row['normal'],
                           'barycentric': (u, v, w), 'triangle': index})
    return min(candidates, key=lambda row: row['point'][1]) if candidates else None


def _windshield_fracture_paths():
    """Authored sparse branching topology, in approximate pane-distance metres.

    F195 and F225 show concentrated upper-driver and passenger-side fractures
    with long branching runs. Exact branch topology is an inference; source
    triangles, not an arbitrary flat plane, determine every emitted 3D point.
    """
    import random
    rng = random.Random(195225)
    paths = []
    # q is distance up the slanted pane, z=.90+q*.5. Actual Y is recovered
    # from source triangles, so this design coordinate is not an image UV.
    centers = [(.29, .65, 16, .95, 0), (-.31, .48, 12, .70, 1),
               (-.47, .67, 8, .42, 1)]
    for cx, cq, count, reach, kind in centers:
        phase = rng.uniform(0, math.tau)
        for i in range(count):
            angle = phase+math.tau*i/count+rng.uniform(-.13, .13)
            length = reach*rng.uniform(.55, 1.20)
            points = [(cx, .90+cq*.5)]
            x, q, travelled = cx, cq, 0.
            while travelled < length:
                step = min(length-travelled, rng.uniform(.035, .095))
                angle += rng.uniform(-.17, .17)
                x += math.cos(angle)*step
                q += math.sin(angle)*step
                points.append((x, .90+q*.5))
                travelled += step
                if travelled > .13 and rng.random() < .20:
                    branch_angle = angle+rng.choice([-1, 1])*rng.uniform(.35, .78)
                    branch = [(x, .90+q*.5)]
                    bx, bq = x, q
                    for _ in range(rng.randint(2, 5)):
                        amount = rng.uniform(.025, .060)
                        branch_angle += rng.uniform(-.12, .12)
                        bx += math.cos(branch_angle)*amount
                        bq += math.sin(branch_angle)*amount
                        branch.append((bx, .90+bq*.5))
                    paths.append((1, branch))
            paths.append((kind, points))
        # Incomplete uneven linking arcs, avoiding an artificial regular web.
        for radius in ([.035, .10, .21, .34] if kind == 0 else [.06, .16, .27]):
            for section in range(6):
                if rng.random() < .42:
                    continue
                start = section*math.tau/6+rng.uniform(-.12, .12)
                end = start+rng.uniform(.38, .85)
                points = []
                for j in range(8):
                    angle = start+(end-start)*j/7
                    r = radius*rng.uniform(.87, 1.12)
                    points.append((cx+math.cos(angle)*r, .90+(cq+math.sin(angle)*r)*.5))
                paths.append((1, points))
    return paths


def _add_dirty_windshield_fractures(obj, root):
    """Thin native curves, clipped and attached to the actual curved glass."""
    mesh = obj.data
    source_hash = _position_hash(mesh)
    matrix = root.matrix_world.inverted() @ obj.matrix_world
    adjacency = [set() for _ in mesh.vertices]
    for edge in mesh.edges:
        a, b = edge.vertices
        adjacency[a].add(b)
        adjacency[b].add(a)
    seen, windshield = set(), set()
    for start in range(len(mesh.vertices)):
        if start in seen:
            continue
        stack, component = [start], []
        seen.add(start)
        while stack:
            vertex = stack.pop()
            component.append(vertex)
            for other in adjacency[vertex]:
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        points = [matrix @ mesh.vertices[index].co for index in component]
        lo = [min(point[k] for point in points) for k in range(3)]
        hi = [max(point[k] for point in points) for k in range(3)]
        if (lo[0] < -.6 and hi[0] > .6 and lo[1] < -1.0 and hi[1] < .1
                and lo[2] > .85 and hi[2] > 1.28):
            windshield.update(component)
    if len(windshield) != 51:
        raise RuntimeError('Original E46 curved windshield component changed')
    mesh.calc_loop_triangles()
    triangles = []
    reference_normal = Vector((0, -.46, .89)).normalized()
    for triangle in mesh.loop_triangles:
        if not set(triangle.vertices) <= windshield:
            continue
        points = [matrix @ mesh.vertices[index].co for index in triangle.vertices]
        normal = (points[1]-points[0]).cross(points[2]-points[0]).normalized()
        if normal.dot(reference_normal) < 0:
            normal.negate()
        triangles.append({'points': [tuple(point) for point in points],
                          'normal': tuple(normal)})
    if not triangles or min(Vector(row['normal']).dot(reference_normal) for row in triangles) < .70:
        raise RuntimeError('Windshield triangle normals do not point outside the car')

    groups = [[], []]
    min_barycentric, maximum_offset = 1., 0.
    clipped, sample_count, all_points = 0, 0, []
    for kind, path in _windshield_fracture_paths():
        dense = []
        for a, b in zip(path, path[1:]):
            steps = max(1, int(math.hypot(b[0]-a[0], 2*(b[1]-a[1]))/.014)+1)
            dense.extend((a[0]+(b[0]-a[0])*i/steps,
                          a[1]+(b[1]-a[1])*i/steps) for i in range(steps))
        dense.append(path[-1])
        segment = []
        for x, z in dense:
            sample = _windshield_surface_sample(triangles, x, z)
            if sample is None:
                clipped += 1
                if len(segment) > 1:
                    groups[kind].append(segment)
                segment = []
                continue
            offset = .00090 if kind == 0 else .00065
            position = tuple(v+n*offset for v, n in zip(sample['point'], sample['normal']))
            segment.append(position)
            all_points.append(position)
            sample_count += 1
            min_barycentric = min(min_barycentric, *sample['barycentric'])
            maximum_offset = max(maximum_offset, math.dist(position, sample['point']))
        if len(segment) > 1:
            groups[kind].append(segment)
    if sample_count < 150 or min_barycentric < -1e-6 or maximum_offset > .000901:
        raise RuntimeError('Dirty glass fracture attachment failed its numerical surface gate')
    objects = []
    for kind, splines in enumerate(groups):
        mat = bpy.data.materials.new('V01_DIRTY_GLASS_FRACTURE_'+str(kind))
        _set(mat, 'Base Color', (.62, .68, .65, 1) if kind == 0 else (.34, .40, .38, 1))
        _set(mat, 'Roughness', .56)
        _set(mat, 'Metallic', 0)
        _set(mat, 'Coat Weight', 0)
        _set(mat, 'Emission Strength', 0)
        _set(mat, 'Specular IOR Level', .28)
        curve = bpy.data.curves.new('V01_SURFACE_ATTACHED_GLASS_FRACTURES_'+str(kind), 'CURVE')
        curve.dimensions = '3D'
        curve.resolution_u = 1
        curve.bevel_depth = .00065 if kind == 0 else .00032
        curve.bevel_resolution = 0
        curve.use_fill_caps = True
        curve.materials.append(mat)
        for points in splines:
            spline = curve.splines.new('POLY')
            spline.points.add(len(points)-1)
            for point, co in zip(spline.points, points):
                point.co = (*co, 1)
        added = bpy.data.objects.new(curve.name, curve)
        bpy.context.scene.collection.objects.link(added)
        added.parent = root
        added.matrix_parent_inverse.identity()
        added['derivation'] = 'Authored native fracture curves attached by barycentric interpolation to licensed original E46 windshield; no image texture'
        added['reference_frames'] = [195, 210, 225]
        added['status'] = 'PENDING_GITHUB_F195_F210_F225'
        objects.append(added)
    if _position_hash(mesh) != source_hash:
        raise RuntimeError('Windshield fracture addition changed the original glass vertices')
    record = {'source_mesh': obj.name, 'source_component_vertices': len(windshield),
              'source_component_triangles': len(triangles),
              'source_positions_unchanged': True, 'source_position_sha256': source_hash,
              'curve_objects': [item.name for item in objects],
              'splines_by_weight': [len(group) for group in groups],
              'surface_samples': sample_count, 'out_of_pane_samples_clipped': clipped,
              'minimum_barycentric_weight': min_barycentric,
              'maximum_surface_offset_m': maximum_offset,
              'minimum_outward_normal_dot': min(Vector(row['normal']).dot(reference_normal)
                                                 for row in triangles),
              'car_local_bounds': [[min(p[k] for p in all_points) for k in range(3)],
                                   [max(p[k] for p in all_points) for k in range(3)]],
              'fracture_graph_status': 'Authored inference from observed concentrations and branching; not pixel-exact',
              'status': 'PENDING_GITHUB_F195_F210_F225'}
    return objects, record


def _keep_material_faces(obj, indices):
    """Retain requested source material faces and discard orphan vertices."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    remove = [face for face in bm.faces if face.material_index not in indices]
    if remove:
        bmesh.ops.delete(bm, geom=remove, context='FACES')
    loose = [vert for vert in bm.verts if not vert.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def _repair_open_doorway(objects, side):
    """Expose the visible S12 aperture using the original removable panels.

    Evidence: F237/F245 show the near-side open doorway and exposed sill.
    Inference: the door is removed in the stripped-body repair state; its leaf
    is outside the reference crop, so an off-camera opening angle is unknown.
    The unmodified licensed GLB remains pristine.
    """
    removed = 0
    sign = -1 if side == 'right' else 1
    for obj in objects:
        if obj.type != 'MESH':
            continue
        source = obj.get('sourcePart', '')
        is_panels = '/door_' in source or '/glass-side-front_' in source
        is_interior = '/door-interior_' in source
        if not (is_panels or is_interior):
            continue
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        if is_panels:
            seen, remove = set(), []
            for start in bm.verts:
                if start in seen:
                    continue
                stack, component = [start], []
                seen.add(start)
                while stack:
                    vert = stack.pop()
                    component.append(vert)
                    for edge in vert.link_edges:
                        other = edge.other_vert(vert)
                        if other not in seen:
                            seen.add(other)
                            stack.append(other)
                points = [obj.matrix_world @ v.co for v in component]
                lo = [min(p[k] for p in points) for k in range(3)]
                hi = [max(p[k] for p in points) for k in range(3)]
                side_min = min(sign * p.x for p in points)
                if (side_min > 0.50 and lo[1] > -0.87 and hi[1] < 0.65
                        and lo[2] > 0.25 and hi[2] < 1.33):
                    remove.extend(component)
            if remove:
                removed += len(remove)
                bmesh.ops.delete(bm, geom=remove, context='VERTS')
        else:
            # The rough source interior joins front/rear side trim. Remove
            # only the front-door faces, preserving the seat and rear trim.
            remove = []
            for face in bm.faces:
                points = [obj.matrix_world @ v.co for v in face.verts]
                center = sum(points, Vector()) / len(points)
                if (min(sign * p.x for p in points) > 0.60
                        and -0.86 < center.y < 0.52 and center.z < 0.95):
                    remove.append(face)
            if remove:
                bmesh.ops.delete(bm, geom=remove, context='FACES')
                loose = [vert for vert in bm.verts if not vert.link_faces]
                if loose:
                    bmesh.ops.delete(bm, geom=loose, context='VERTS')
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
    if not removed:
        raise RuntimeError('Could not identify the near-side door panel islands')
    return removed


def _remove_repair_wheel(wheel, root, side):
    """Detach only the tire/rim; keep the source rotor/hub fitted to the car."""
    rolling = {i for i, slot in enumerate(wheel.material_slots)
               if slot.material and (slot.material.name.startswith('tire-low')
                                      or slot.material.get('vehicle_component') == 'rim')}
    fixed = set(range(len(wheel.material_slots))) - rolling
    if not rolling or not fixed:
        raise RuntimeError('E46 wheel needs distinct tire/rim and rotor materials')
    detached = wheel.copy()
    detached.data = wheel.data.copy()
    detached.name = 'V01_REPAIR_DETACHED_WHEEL'
    bpy.context.scene.collection.objects.link(detached)
    detached.parent = root
    detached.matrix_parent_inverse.identity()
    detached.location = (-1.10 if side == 'right' else 1.10, -1.12, 0.320332)
    detached.rotation_euler = (0, 0, 0)
    detached['asset_license'] = 'CC-BY-4.0'
    detached['asset_author'] = AUTHOR
    detached['rolling_axis'] = 'local X; wheel stays upright on ground'
    _keep_material_faces(detached, rolling)
    _keep_material_faces(wheel, fixed)
    wheel['repair_tire_and_rim_removed'] = True
    wheel['retained_components'] = 'source brake disc and hub'
    return detached


def _repair_support(root, side):
    """Small visible support under the near sill in S12, not a shop invention."""
    mesh = bpy.data.meshes.new('V01_SILL_SUPPORT_MESH')
    sx, sy, sz = 0.075, 0.12, 0.075
    mesh.from_pydata([(-sx,-sy,-sz),(sx,-sy,-sz),(sx,sy,-sz),(-sx,sy,-sz),
                      (-sx,-sy,sz),(sx,-sy,sz),(sx,sy,sz),(-sx,sy,sz)], [],
                     [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),
                      (2,3,7,6),(3,0,4,7)])
    mesh.update()
    obj = bpy.data.objects.new('V01_SILL_SUPPORT', mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = root
    obj.location = (-0.70 if side == 'right' else 0.70, -0.65, sz)
    mat = bpy.data.materials.new('V01_SUPPORT_CONCRETE')
    _set(mat, 'Base Color', (0.25, 0.24, 0.20, 1))
    _set(mat, 'Roughness', 0.86)
    mesh.materials.append(mat)
    return obj


CLEAN_HALO_SOURCE_FITS = [{'center': [0.5871567111874195, -1.9078349434335353, 0.632133445411818],
  'normal': [0.18864688413442143, -0.9820443687209189, 0.0011004407780272874]},
 {'center': [-0.5874484922340882, -1.9073313285014322, 0.6322356414876611],
  'normal': [-0.17744116173581173, -0.9841245717319778, 0.003668982855827591]},
 {'center': [0.43555617784335476, -1.9866225237202775, 0.636582491291962],
  'normal': [0.17685830715117937, -0.9842232124246433, 0.005080090169835739]},
 {'center': [-0.4352783259488779, -1.9863164303392502, 0.6368903818924677],
  'normal': [-0.17943194125307288, -0.9837689206203392, 0.001699788118106332]}]


def _clean_intake_position(point):
    """Preserve the original source mouth while recovering a clean baseline.

    Actual R06B revealed folded long/slender source triangles and discontinuous
    transported corner normals. A positive continuous-map Jacobian did not
    prove that its coarse secant triangles remained sound. The broad nonlinear
    map is withdrawn. Reference-specific mouth shape remains explicitly
    pending a localized refinement after native shaded baseline verification.
    """
    return tuple(point)


def _connected_crease_corner_normals(points,triangles,crease_degrees=35.):
    """Angle-weighted normals on connected smooth fans of the actual mesh.

    Every corner in a smooth fan receives the identical direction. This avoids
    the previous per-triangle affine transport, which produced up to sixty
    degrees of shading discontinuity along geometrically smooth shared edges.
    Coincident source positions are welded only for this normal calculation;
    no geometry, topology, UV, material, silhouette or hard edge is changed.
    """
    import numpy as np
    positions=np.asarray(points,dtype=float);faces=np.asarray(triangles,dtype=int)
    p=positions[faces]
    cross=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    lengths=np.linalg.norm(cross,axis=1)
    if np.any(lengths<1e-14):raise RuntimeError('Bumper source contains a degenerate face')
    face_normals=cross/lengths[:,None]
    weights=np.zeros((len(faces),3))
    for corner in range(3):
        a=p[:,(corner-1)%3]-p[:,corner];b=p[:,(corner+1)%3]-p[:,corner]
        denominator=np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1)
        weights[:,corner]=np.arccos(np.clip(np.einsum('ij,ij->i',a,b)/denominator,-1,1))
    weld={};welded=[]
    for point in positions:
        key=tuple(np.round(point,6));weld.setdefault(key,len(weld));welded.append(weld[key])
    parents=list(range(len(faces)*3))
    def find(i):
        while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
        return i
    def union(a,b):
        aa,bb=find(a),find(b)
        if aa!=bb:parents[max(aa,bb)]=min(aa,bb)
    edges={}
    for fi,face in enumerate(faces):
        for corner in range(3):
            nxt=(corner+1)%3;a,b=welded[face[corner]],welded[face[nxt]]
            edges.setdefault(tuple(sorted((a,b))),[]).append((fi,{a:fi*3+corner,b:fi*3+nxt}))
    cosine=math.cos(math.radians(crease_degrees));smooth=[];sharp=0;nonmanifold=0
    for edge,rows in edges.items():
        if len(rows)>2:nonmanifold+=1;continue
        if len(rows)!=2:continue
        (fa,ca),(fb,cb)=rows
        if float(face_normals[fa]@face_normals[fb])>=cosine:
            for vertex in edge:union(ca[vertex],cb[vertex]);smooth.append((ca[vertex],cb[vertex]))
        else:sharp+=1
    sums={}
    for fi in range(len(faces)):
        for corner in range(3):
            fan=find(fi*3+corner)
            sums.setdefault(fan,np.zeros(3))
            sums[fan]+=face_normals[fi]*weights[fi,corner]
    directions={fan:normal/np.linalg.norm(normal) for fan,normal in sums.items()}
    result=np.array([directions[find(i)] for i in range(len(faces)*3)]).reshape((-1,3,3))
    dots=np.einsum('ijk,ik->ij',result,face_normals)
    if np.any(dots<-.01):raise RuntimeError('Connected bumper normal fan opposes a source face')
    flattened=result.reshape((-1,3))
    max_gap=max((float(np.linalg.norm(flattened[a]-flattened[b])) for a,b in smooth),default=0.)
    return result.tolist(),{
        'method':'Connected crease-fan angle-weighted normals from actual source geometry',
        'crease_degrees':crease_degrees,'faces':len(faces),'smooth_fan_count':len(sums),
        'smooth_edge_endpoint_pairs':len(smooth),'hard_edges_retained':sharp,
        'nonmanifold_edges_not_smoothed':nonmanifold,
        'max_smooth_edge_normal_vector_gap':max_gap,
        'reported_normal_space':'Calculated target corner directions before native Blender encoding',
        'opposed_corners':int(np.sum(dots<0)),
        'corner_face_angle_p95_degrees':float(np.percentile(np.degrees(np.arccos(np.clip(dots,-1,1))),95)),
        'geometry_topology_unchanged':True}


def _clean_intake_jacobian(point):
    h=1e-5;columns=[]
    for axis in range(3):
        a=list(point);b=list(point);a[axis]+=h;b[axis]-=h
        pa,pb=_clean_intake_position(a),_clean_intake_position(b)
        columns.append([(u-v)/(2*h) for u,v in zip(pa,pb)])
    return Matrix(columns).transposed()


def _adapt_clean_front_intake(obj):
    """Restore the source bumper and correct only its connected corner normals."""
    mesh=obj.data;mesh.update()
    original=[v.co.copy() for v in mesh.vertices]
    normals=[Vector(n.vector) for n in mesh.corner_normals]
    topology=hashlib.sha256(b''.join(struct.pack('<I',loop.vertex_index) for loop in mesh.loops)).hexdigest()
    adjacent=[set() for _ in mesh.vertices]
    for edge in mesh.edges:
        a,b=edge.vertices;adjacent[a].add(b);adjacent[b].add(a)
    chosen=set();seen=set()
    for start in range(len(mesh.vertices)):
        if start in seen:continue
        stack=[start];seen.add(start);ids=[]
        while stack:
            i=stack.pop();ids.append(i)
            for other in adjacent[i]:
                if other not in seen:seen.add(other);stack.append(other)
        if len(ids)<300:continue
        points=[obj.matrix_world@original[i] for i in ids]
        lo=[min(p[k] for p in points) for k in range(3)]
        hi=[max(p[k] for p in points) for k in range(3)]
        if lo[1]<-2.15 and hi[1]<-1.7 and hi[2]<.56:chosen.update(ids)
    if len(chosen)!=553:raise RuntimeError('Clean front bumper source island differs from audited original')
    opposed_before=0
    for poly in mesh.polygons:
        if not any(i in chosen for i in poly.vertices):continue
        avg=sum((normals[li] for li in poly.loop_indices),Vector())
        if avg.length>1e-8 and avg.normalized().dot(poly.normal)<-.25:opposed_before+=1
    before=[obj.matrix_world@original[i] for i in sorted(chosen)]
    inverse=obj.matrix_world.inverted()
    changed=set();determinants=[]
    for i in chosen:
        point=obj.matrix_world@original[i];target=Vector(_clean_intake_position(point))
        if (target-point).length<=1e-10:continue
        jacobian=_clean_intake_jacobian(point);determinants.append(jacobian.determinant())
        if jacobian.determinant()<=.1:raise RuntimeError('Clean intake map folded the source surface')
        mesh.vertices[i].co=inverse@target;changed.add(i)
    bumper_faces=[poly for poly in mesh.polygons if set(poly.vertices)<=chosen]
    if len(bumper_faces)!=771:raise RuntimeError('Source bumper face count changed')
    new_normals,normal_record=_connected_crease_corner_normals(
        [tuple(v.co) for v in mesh.vertices],[tuple(poly.vertices) for poly in bumper_faces])
    for poly,values in zip(bumper_faces,new_normals):
        poly.use_smooth=True
        for li,value in zip(poly.loop_indices,values):normals[li]=Vector(value)
    mesh.update();mesh.normals_split_custom_set(normals);mesh.update()
    actual_normals=[Vector(n.vector) for n in mesh.corner_normals]
    normal_record['native_encoding_max_vector_error']=max(
        (actual_normals[li]-normals[li]).length for poly in bumper_faces for li in poly.loop_indices)
    opposed_after=0;unaffected_normal_error=0.
    for poly in mesh.polygons:
        if any(i in chosen for i in poly.vertices):
            avg=sum((actual_normals[li] for li in poly.loop_indices),Vector())
            if avg.length>1e-8 and avg.normalized().dot(poly.normal)<-.25:opposed_after+=1
        else:
            for li in poly.loop_indices:unaffected_normal_error=max(unaffected_normal_error,(actual_normals[li]-normals[li]).length)
    if opposed_after>opposed_before:raise RuntimeError('Clean intake introduced an opposed surface normal')
    unmodified=[i for i in range(len(original)) if i not in changed]
    before_rest=hashlib.sha256(b''.join(struct.pack('<3f',*original[i]) for i in unmodified)).hexdigest()
    after_rest=hashlib.sha256(b''.join(struct.pack('<3f',*mesh.vertices[i].co) for i in unmodified)).hexdigest()
    after_topology=hashlib.sha256(b''.join(struct.pack('<I',loop.vertex_index) for loop in mesh.loops)).hexdigest()
    if before_rest!=after_rest or topology!=after_topology:raise RuntimeError('Clean intake map changed unrelated geometry or topology')
    after=[obj.matrix_world@mesh.vertices[i].co for i in sorted(chosen)]
    bounds=lambda points:[[min(p[k] for p in points) for k in range(3)],[max(p[k] for p in points) for k in range(3)]]
    # The stays attach to the actual reshaped upper intake surface, not a
    # convenient floating point beside the fog-light recess.
    stay_anchors={}
    for side,label in [(-1,'right'),(1,'left')]:
        target=Vector((side*.336,-2.213,.407))
        i=min(chosen,key=lambda i:((obj.matrix_world@original[i])-target).length_squared)
        stay_anchors[label]=list(obj.matrix_world@mesh.vertices[i].co)
    # Actual lower edge, from both source sides, for a snug physical splitter.
    # R06's arbitrary plan extended ~.28m at the corners. These samples remain
    # on the modified source surface and are recorded with their vertex IDs.
    lower_profile=[]
    # The recovered source and old deformed B bumper have different lower
    # vertex719 positions (16.9mm apart). Native recovery's first canary
    # correctly rejected the stale deformed target before rendering. Pin the
    # actual locked GLB vertices now; do not widen the attachment guard.
    # Independent left/right samples retain the source's asymmetric topology.
    source_edge_samples=[
        (853,(-.7708795666694641,-1.8418209552764893,.16029740869998932)),
        (658,(-.7288648486137390,-1.9809248447418213,.1686648279428482)),
        (687,(-.6344569921493530,-2.0753333568573000,.17721490561962128)),
        (719,(-.4550035297870636,-2.1483561992645264,.18826815485954285)),
        (708,(-.1957375407218933,-2.1804695129394530,.18587404489517212)),
        (388,(.000000053833751678666886,-2.1898777484893800,.18590256571769714)),
        (407,(.35324761271476746,-2.1598751544952393,.18071913719177246)),
        (404,(.5536373853683472,-2.1082406044006348,.17919760942459106)),
        (381,(.6301190853118896,-2.0495936870574950,.16472215950489044)),
        (356,(.7257160544395447,-1.9736864566802979,.16309884190559387)),
        (357,(.7756897211074829,-1.8423058986663818,.16359326243400574)),
    ]
    for source_id,value in source_edge_samples:
        target=Vector(value)
        i=min(chosen,key=lambda i:((obj.matrix_world@mesh.vertices[i].co)-target).length_squared)
        point=obj.matrix_world@mesh.vertices[i].co
        error=(point-target).length
        if error>.000025:raise RuntimeError('Locked source lower-bumper attachment differs by more than25micrometres')
        lower_profile.append({'source_vertex':i,'glb_source_vertex':source_id,
                              'source_anchor_error_m':error,'position':list(point)})
    record={'source_island_vertices':len(chosen),'modified_vertices':len(changed),
            'source_bounds':bounds(before),'adapted_bounds':bounds(after),
            'source_component_sha256':hashlib.sha256(b''.join(struct.pack('<3f',*p) for p in before)).hexdigest(),
            'adapted_component_sha256':hashlib.sha256(b''.join(struct.pack('<3f',*p) for p in after)).hexdigest(),
            'unchanged_other_geometry_sha256':before_rest,'topology_sha256':topology,
            'minimum_map_jacobian_determinant':min(determinants,default=1.),'stay_top_anchors':stay_anchors,
            'bumper_lower_edge_profile':lower_profile,
            'opposed_faces_before':opposed_before,'opposed_faces_after':opposed_after,
            'unaffected_panel_normal_max_vector_error':unaffected_normal_error,
            'normal_method':normal_record['method'],'connected_normal_repair':normal_record,
            'reference_mouth_adaptation':'PENDING localized refinement; broad nonlinear warp withdrawn after actual R06B folds',
            'source_bumper_geometry_restored':True,'other_B_components_preserved':True,
            'source_author':AUTHOR,'source_license':'CC-BY-4.0',
            'status':'SOURCE_SHAPE_BASELINE_PENDING_NATIVE_F69_F101_F270_SHADED_QA'}
    obj['clean_intake_derivation']=json.dumps(record,sort_keys=True)
    return record


def _align_clean_intake_grille(imported):
    """Retain the original grille with the restored, unwarped source mouth."""
    obj=next((ob for ob in imported if ob.type=='MESH' and
              '/front-bumper-grill_' in ob.get('sourcePart','')),None)
    if obj is None:raise RuntimeError('Missing source lower intake grille')
    mesh=obj.data;mesh.update();matrix=obj.matrix_world
    chosen={i for i,v in enumerate(mesh.vertices)
            if abs((q:=matrix@v.co).x)<.39 and -2.16<q.y<-2.06 and .21<q.z<.44}
    faces=[poly for poly in mesh.polygons if any(i in chosen for i in poly.vertices)]
    if len(chosen)!=9752 or len(faces)!=5644 or any(not set(p.vertices)<=chosen for p in faces):
        raise RuntimeError('Source lower grille isolation differs from audited locked asset')
    points=[matrix@mesh.vertices[i].co for i in sorted(chosen)]
    bounds=[[min(p[k] for p in points) for k in range(3)],
            [max(p[k] for p in points) for k in range(3)]]
    digest=hashlib.sha256(b''.join(struct.pack('<3f',*p) for p in points)).hexdigest()
    record={'source_vertices':len(chosen),'source_faces':len(faces),
            'source_bounds':bounds,'adapted_bounds':bounds,
            'source_component_sha256':digest,'adapted_component_sha256':digest,
            'source_topology_materials_normals_and_other_geometry_unchanged':True,
            'attachment':'Original source geometry and native normals; no nonlinear map applied',
            'source_license':'CC-BY-4.0','source_author':AUTHOR,
            'status':'SOURCE_SHAPE_BASELINE_PENDING_NATIVE_FRONT_QA'}
    obj['clean_intake_grille_derivation']=json.dumps(record,sort_keys=True)
    return record


def _clean_front_optics(imported,root):
    """Use the actual source reflector/cover surfaces; retain lamp housings."""
    def make(name,color,metal,rough):
        mat=bpy.data.materials.new(name);_set(mat,'Base Color',(*color,1));_set(mat,'Metallic',metal);_set(mat,'Roughness',rough)
        mat['source_license']='CC-BY-4.0';mat['source_author']=AUTHOR;return mat
    bowl=make('V01 clean dark headlamp bowls',(.018,.015,.011),.24,.32)
    frame=make('V01 clean black chrome lamp frame',(.025,.024,.020),.62,.27)
    kidney=make('V01 clean black chrome kidney surrounds',(.010,.011,.012),.65,.24)
    halo=make('V01 thin warm halo tube',(.28,.16,.025),0,.40)
    _set(halo,'Emission Color',(1,.68,.14,1));_set(halo,'Emission Strength',1.8)
    fog=make('V01 opaque warm fog lamp disk',(.45,.32,.08),0,.38)
    _set(fog,'Emission Color',(1,.80,.24,1));_set(fog,'Emission Strength',2.5)
    _set(fog,'Transmission Weight',0);_set(fog,'Alpha',1)
    counts={};geometry_hashes={};hidden_halo=None
    for obj in imported:
        if obj.type!='MESH':continue
        source=obj.get('sourcePart','');mesh=obj.data
        if '/angel-eyes-01_' in source:
            hidden_halo=obj;obj.hide_render=True;obj['replacement']='Source-centred thin annuli, clean state only';continue
        candidates=[]
        if '/headlight-bg_' in source:candidates=[(bowl,lambda p:p.z>.53 and p.y<-1.70)]
        elif '/headlight-frame-inside_' in source:candidates=[(frame,lambda p:p.z>.53 and p.y<-1.70)]
        elif '/fog-light-bg_' in source:candidates=[(bowl,lambda p:p.z>.53 and p.y<-1.70)]
        elif '/fog-light-frame_' in source:candidates=[(frame,lambda p:p.z>.53 and p.y<-1.70)]
        elif '/front-grill.001_' in source:candidates=[(kidney,lambda p:abs(p.x)<.32 and p.y<-2.04 and .50<p.z<.75)]
        elif '/fog-light-cover_' in source:candidates=[(fog,lambda p:p.z<.43 and p.y<-1.90)]
        if not candidates:continue
        before=_position_hash(mesh)
        for mat,predicate in candidates:
            slot=len(mesh.materials);mesh.materials.append(mat);number=0
            for poly in mesh.polygons:
                if predicate(obj.matrix_world@poly.center):poly.material_index=slot;number+=1
            counts[obj.name+':'+mat.name]=number
        if _position_hash(mesh)!=before:raise RuntimeError('Front optics material change moved source geometry')
        geometry_hashes[obj.name]=before
    if hidden_halo is None:raise RuntimeError('Missing actual source angel-eye geometry')
    # Centres/planes are fitted to the four original source annuli. The source
    # 9-11mm radial bands read as white blocks in R05; thin 3mm warm bands retain
    # the original outer radii. The two outboard projectors show a second ring
    # in reference F101/F258/F270, added in that same physical source plane.
    from mathutils.bvhtree import BVHTree
    source_surface=next((ob for ob in imported if ob.type=='MESH' and
                         '/fog-light-frame_' in ob.get('sourcePart','')),None)
    if source_surface is None:raise RuntimeError('Missing actual source projector surface')
    source_surface.data.calc_loop_triangles()
    surface_vertices=[source_surface.matrix_world@v.co for v in source_surface.data.vertices]
    surface_triangles=[tuple(t.vertices) for t in source_surface.data.loop_triangles
                       if all(surface_vertices[i].z>.53 and surface_vertices[i].y<-1.70 for i in t.vertices)]
    surface_bvh=BVHTree.FromPolygons(surface_vertices,surface_triangles,all_triangles=True)
    source_rings=CLEAN_HALO_SOURCE_FITS
    vertices=[];faces=[];ring_records=[]
    for source in source_rings:
        center=Vector(source['center']);normal=Vector(source['normal']).normalized()
        a=normal.cross(Vector((0,0,1))).normalized();b=normal.cross(a).normalized()
        outer=abs(center.x)>.52
        radii=[(.0505 if outer else .0485,.0015)]
        if outer:radii.append((.0330,.00115))
        for radius,half_width in radii:
            start=len(vertices);count=96;surface_offsets=[];surface_faces=[]
            for radial in (radius-half_width,radius+half_width):
                for i in range(count):
                    flat=center+radial*(math.cos(i*math.tau/count)*a+math.sin(i*math.tau/count)*b)
                    if outer and radius<.04:
                        # The R06 inner ring sat 17--33mm behind this opaque
                        # source optic. Bind each vertex to its visible native
                        # surface; do not float the complete ring toward camera.
                        hit,hit_normal,face_index,distance=surface_bvh.ray_cast(flat+normal*.08,-normal,.08)
                        if hit is None:raise RuntimeError('Inner halo missed its original projector surface')
                        if hit_normal.dot(normal)<0:hit_normal=-hit_normal
                        point=hit+hit_normal*.00035
                        surface_offsets.append((hit-flat).dot(normal));surface_faces.append(face_index)
                    else:point=flat+normal*.0003
                    vertices.append(tuple(point))
            for i in range(count):
                k=(i+1)%count;faces.append((start+i,start+count+i,start+count+k,start+k))
            ring_records.append({'source_center':list(center),'source_plane_normal':list(normal),
                                 'radius':radius,'band_width':2*half_width,'outer_projector':outer,
                                 'surface_bound_vertices':len(surface_offsets),
                                 'source_surface_offset_range_m':[min(surface_offsets),max(surface_offsets)] if surface_offsets else None,
                                 'surface_clearance_m':.00035 if surface_offsets else None,
                                 'source_surface_triangle_ids':sorted(set(surface_faces))})
    mesh=bpy.data.meshes.new('V01 source-aligned thin halo mesh');mesh.from_pydata(vertices,[],faces);mesh.materials.append(halo);mesh.update()
    ob=bpy.data.objects.new('V01 CLEAN SOURCE-ALIGNED WARM HALOS',mesh);bpy.context.scene.collection.objects.link(ob);ob.parent=root
    ob['derivation']='Original E46 outer annuli; observed inner projector rings bound to actual visible source optic triangles'
    ob['asset_license']='CC-BY-4.0';ob['asset_author']=AUTHOR
    for poly in mesh.polygons:poly.use_smooth=False
    return [ob],{'source_surface_material_faces':counts,'unchanged_source_geometry_hashes':geometry_hashes,
                 'source_halo_geometry_sha256':_position_hash(hidden_halo.data),'source_halo_hidden_clean_only':True,
                 'thin_source_aligned_annuli':ring_records,'added_annulus_faces':len(faces),
                 'inner_ring_source_surface_sha256':_position_hash(source_surface.data),
                 'inner_ring_source_surface_triangles':len(surface_triangles),
                 'housing_positions_unchanged':True,'fog_disk_alpha':1.,
                 'status':'CANDIDATE_PENDING_ACTUAL_F101_F258_F270_GITHUB_QA'}


def _clean_splitter(root, intake_record=None):
    """Thin lip following the actual lower bumper, with surface-bound stays."""
    carbon = bpy.data.materials.new('V01_AUTHORED_SPLITTER_GRAPHITE')
    _set(carbon, 'Base Color', (0.012, 0.014, 0.017, 1))
    _set(carbon, 'Metallic', 0.24)
    _set(carbon, 'Roughness', 0.34)
    steel = bpy.data.materials.new('V01_AUTHORED_SPLITTER_STAYS')
    _set(steel, 'Base Color', (0.22, 0.24, 0.27, 1))
    _set(steel, 'Metallic', 0.85)
    _set(steel, 'Roughness', 0.22)
    if not intake_record:raise RuntimeError('Splitter needs actual lower bumper anchors')
    profile=[Vector(row['position']) for row in intake_record['bumper_lower_edge_profile']]
    n=len(profile);inside=[];outside=[]
    for i,p in enumerate(profile):
        tangent=profile[min(i+1,n-1)]-profile[max(0,i-1)]
        outward=Vector((tangent.y,-tangent.x,0)).normalized()
        # 25mm overlap attaches the inner strip to the bumper underside;
        # 35mm outward overhang replaces R06's ~280mm corner projection.
        inner=p-outward*.025;outer=p+outward*.035
        inner.z=outer.z=p.z-.001
        inside.append(inner);outside.append(outer)
    vertices=[tuple(p) for row in (inside,outside) for p in row]
    vertices += [tuple(p-Vector((0,0,.012))) for row in (inside,outside) for p in row]
    faces=[]
    for i in range(n-1):
        faces.extend([(i,n+i,n+i+1,i+1),
                      (2*n+i,2*n+i+1,3*n+i+1,3*n+i),
                      (n+i,3*n+i,3*n+i+1,n+i+1),
                      (i,i+1,2*n+i+1,2*n+i)])
    faces.extend([(0,2*n,3*n,n),(n-1,2*n-1,4*n-1,3*n-1)])
    mesh = bpy.data.meshes.new('V01_AUTHORED_SPLITTER_MESH')
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    lip = bpy.data.objects.new('V01_AUTHORED_FRONT_SPLITTER', mesh)
    bpy.context.scene.collection.objects.link(lip)
    lip.parent = root
    mesh.materials.append(carbon)
    bevel = lip.modifiers.new('Small lip edge radius', 'BEVEL')
    bevel.width = .003
    bevel.segments = 2
    objects = [lip]
    for side in (-1,1):
        label='left' if side>0 else 'right'
        if not intake_record:raise RuntimeError('Splitter stays require actual clean intake surface anchors')
        a=Vector(intake_record['stay_top_anchors'][label])
        b=None
        for left,right in zip(outside,outside[1:]):
            if left.x<=a.x<=right.x:
                u=(a.x-left.x)/(right.x-left.x)
                b=left.lerp(right,u);b.z+=.001
                break
        if b is None:raise RuntimeError('Splitter stay lies outside actual lip span')
        axis = (b-a).normalized()
        tangent = axis.cross(Vector((0,0,1))).normalized()
        bitangent = axis.cross(tangent).normalized()
        vertices = [tuple(center + .005 * (math.cos(k*math.tau/12)*tangent
                                          + math.sin(k*math.tau/12)*bitangent))
                    for center in (a,b) for k in range(12)]
        faces = [tuple(reversed(range(12))), tuple(range(12,24))]
        faces += [(k,(k+1)%12,(k+1)%12+12,k+12) for k in range(12)]
        mesh = bpy.data.meshes.new('V01_AUTHORED_SPLITTER_STAY_MESH')
        mesh.from_pydata(vertices, [], faces)
        mesh.update()
        rod = bpy.data.objects.new('V01_AUTHORED_SPLITTER_STAY_' + str(side), mesh)
        bpy.context.scene.collection.objects.link(rod)
        rod.parent = root
        mesh.materials.append(steel)
        rod['upper_source_surface_anchor']=list(a)
        rod['lower_splitter_contact_anchor']=list(b)
        for poly in mesh.polygons:
            poly.use_smooth = len(poly.vertices) == 4
        objects.append(rod)
    for obj in objects:
        obj['derivation'] = 'F52/F69/F101/F270 snug lip; actual source lower-edge profile with 35mm overhang and attached stays'
    lip['outline_bounds_before_m']=[[-.88,-2.285,.128],[.88,-1.98,.142]]
    lip['outline_bounds_after_m']=[[min(v.co[k] for v in lip.data.vertices) for k in range(3)],
                                   [max(v.co[k] for v in lip.data.vertices) for k in range(3)]]
    lip['source_lower_edge_vertices']=[row['source_vertex'] for row in intake_record['bumper_lower_edge_profile']]
    lip['overhang_m']=.035;lip['under_body_overlap_m']=.025;lip['thickness_m']=.012
    lip['status']='CANDIDATE_PENDING_F52_F69_F101_F258_F270_GITHUB_QA'
    return objects


def _clean_rear_trunk_retention_straps(imported, root):
    """Two small observed retainers, attached to native trunk triangles.

    F32/F509 resolve two thin strands terminating in rectangular mounts;
    F309 shows the nearer one on the trunk face below the rear glass. They
    are not a raised rear wing. Dimensions are a physical prior, pending
    the same-time rear-view canaries. No body or cabin surface is altered.
    """
    from mathutils.bvhtree import BVHTree
    if root.get('vehicle_state') != 'clean':
        raise RuntimeError('Rear trunk retainers are restricted to the clean car')
    source_part = 'Object_12/door_4/GLTF_SceneRootNode/root/Sketchfab_model'
    owners = [obj for obj in imported if obj.type == 'MESH'
              and obj.get('sourcePart') == source_part
              and (len(obj.data.vertices), len(obj.data.polygons)) == (5889, 8117)]
    if len(owners) != 1:
        raise RuntimeError('Rear trunk retainers need the unique native body source')
    body = owners[0]; source = body.data
    before = _position_hash(source)
    matrix = root.matrix_world.inverted() @ body.matrix_world
    points = [matrix @ v.co for v in source.vertices]
    source.calc_loop_triangles()
    triangles = [tuple(t.vertices) for t in source.loop_triangles
                 if min(points[i].y for i in t.vertices) > 1.5
                 and min(points[i].z for i in t.vertices) < 1.06
                 and max(points[i].z for i in t.vertices) > .84]
    if not triangles:
        raise RuntimeError('Native rear trunk triangle surface was not found')
    surface = BVHTree.FromPolygons(points, triangles, all_triangles=True)
    steel = bpy.data.materials.new('V01 rear trunk retention steel')
    _set(steel, 'Base Color', (.24, .255, .265, 1))
    _set(steel, 'Metallic', .85); _set(steel, 'Roughness', .29)
    _set(steel, 'Emission Strength', 0)
    objects, records = [], []
    for side in (-1, 1):
        vertices, faces, samples = [], [], []
        def contact(x, z, clearance):
            hit, normal, index, distance = surface.ray_cast(
                Vector((x, 2.5, z)), Vector((0, -1, 0)), 1.)
            if hit is None or normal.y < .1 or not 1.8 < hit.y < 2.2:
                raise RuntimeError('Rear retention anchor missed the native trunk')
            point = hit + normal * clearance
            samples.append({'position': list(point), 'source_contact': list(hit),
                            'source_triangle': list(triangles[index]),
                            'normal': list(normal), 'clearance_m': clearance})
            return point
        # Every ribbon vertex follows the actual curved trunk; 1.2 mm outer
        # clearance and 1.4 mm thickness prevent coplanar flicker or floating
        # rods. The bottom mount overlaps the strand by 8 mm.
        centers = [(side * (.285 + .003 * math.sin(math.pi * i / 12)),
                    1.002 - .125 * i / 12) for i in range(13)]
        for clearance in (.0012, .0026):
            for x, z in centers:
                vertices.extend(tuple(contact(x + dx, z, clearance))
                                for dx in (-.0023, .0023))
        count = 2 * len(centers)
        for i in range(len(centers) - 1):
            a = 2 * i; b = a + 2
            faces.extend([(a, b, b+1, a+1),
                          (count+a, count+a+1, count+b+1, count+b),
                          (a, count+a, count+b, b),
                          (a+1, b+1, count+b+1, count+a+1)])
        faces.extend([(0, 1, count+1, count),
                      (count-2, 2*count-2, 2*count-1, count-1)])
        for z, half_width, half_height in ((.877, .020, .008), (1.002, .006, .005)):
            start = len(vertices)
            for clearance in (.0006, .0028):
                vertices.extend(tuple(contact(side*.285 + dx, z+dz, clearance))
                                for dx, dz in ((-half_width,-half_height),
                                               (half_width,-half_height),
                                               (half_width,half_height),
                                               (-half_width,half_height)))
            faces.extend(tuple(start+k for k in f) for f in
                         ((0,1,2,3),(4,7,6,5),(0,4,5,1),
                          (1,5,6,2),(2,6,7,3),(3,7,4,0)))
        mesh = bpy.data.meshes.new('V01 surface-bound rear trunk retainer mesh')
        mesh.from_pydata(vertices, [], faces); mesh.materials.append(steel); mesh.update()
        obj = bpy.data.objects.new('V01 rear trunk retainer ' + str(side), mesh)
        bpy.context.scene.collection.objects.link(obj); obj.parent = root
        obj['derivation'] = 'F32/F309/F509 observed thin trunk retainer, bound to licensed native body triangles'
        obj['asset_license'] = 'CC-BY-4.0'; obj['asset_author'] = AUTHOR
        objects.append(obj)
        records.append({'object': obj.name, 'side': side,
                        'source_contacts': samples, 'mesh_sha256': _position_hash(mesh),
                        'strand_width_m': .0046, 'strand_thickness_m': .0014,
                        'bottom_mount_size_xz_m': [.040, .016]})
    after = _position_hash(source)
    if before != after:
        raise RuntimeError('Adding rear trunk retainers altered the native body')
    return objects, {'schema': 'V01_CLEAN_REAR_TRUNK_RETAINERS_R13',
        'source_part': source_part, 'source_sha256': ASSET_SHA256,
        'source_body_positions_before': before, 'source_body_positions_after': after,
        'reference_frames': [32, 309, 509], 'retainers': records,
        'rear_wing_added': False, 'cabin_glass_roofliner_unchanged': True,
        'canary_frames': [32, 309, 509], 'front_holdout_frames': [343],
        'status': 'CANDIDATE_PENDING_GITHUB_S02_S16_S23_VISUAL_AND_MOTION_QA',
        'visual_pass': False, 'motion_pass': False}


def _rear_registration_plate(root):
    """Observed rear plate, fitted inside the actual source trunk recess.

    Native F504/F508 resolves LUGAN 3D, with PARAGUAY in the blue top band.
    The licensed E46 has no plate geometry. Its central rear recess spans
    approximately X±.26, Y2.13..2.17, Z.690.. .822m. No front plate is added.
    """
    from . import common as C
    holder = C.mat('V01 rear registration black holder',(.012,.014,.014),.63)
    white = C.mat('V01 rear registration white plate',(.73,.72,.67),.46,.08)
    blue = C.mat('V01 rear registration blue top band',(.018,.075,.23),.50)
    black = C.mat('V01 rear registration black embossed letters',(.008,.009,.010),.54)
    silver = C.mat('V01 rear registration fixing screws',(.38,.40,.40),.31,.75)
    objects = [C.box('V01 rear plate recessed holder',(0,2.149,.754),(.540,.010,.126),holder,.005),
               C.box('V01 observed rear registration plate',(0,2.157,.754),(.520,.004,.110),white,.003),
               C.box('V01 observed blue PARAGUAY band',(0,2.160,.793),(.513,.0008,.019),blue)]
    font = Path(__file__).resolve().parents[2]/'shared/fonts/Montserrat_700Bold.ttf'
    for name,body,z,size,material in [
            ('V01 rear registration LUGAN 3D','LUGAN 3D',.741,.065,black),
            ('V01 rear registration country','PARAGUAY',.793,.013,white)]:
        data = bpy.data.curves.new(name,'FONT')
        data.body, data.align_x, data.align_y = body,'CENTER','CENTER'
        data.size, data.extrude = size,.00008
        if font.is_file():
            data.font = bpy.data.fonts.load(str(font),check_existing=True)
        data.materials.append(material)
        text = bpy.data.objects.new(name,data)
        bpy.context.scene.collection.objects.link(text)
        text.location = (0,2.1612,z)
        # Viewed from +Y at the rear, screen-right is world -X.
        text.rotation_euler = (math.pi/2,0,math.pi)
        objects.append(text)
    for x in [-.226,.226]:
        screw = C.cylinder('V01 rear registration screw',(x,2.162,.787),.0032,.002,silver,12)
        screw.rotation_euler.x = math.pi/2
        objects.append(screw)
    for obj in objects:
        obj.parent = root
        obj.matrix_parent_inverse.identity()
        obj['derivation'] = 'Native observed rear registration geometry; source rear recess unchanged'
        obj['reference_frames'] = [504,508,515]
        obj['status'] = 'PENDING_REAR_CAMERA_QA'
    return objects, {'registration':'LUGAN 3D','country_band':'PARAGUAY',
                     'center_car_local':[0,2.157,.754], 'size_m':[.520,.004,.110],
                     'source_recess_bounds_approx':[[-.26,2.13,.690],[.26,2.17,.822]],
                     'geometry':'Native plate, text, holder and fixing screws; no texture',
                     'front_plate_added':False,'status':'PENDING_REAR_CAMERA_QA'}


def _material_diagnostic(mat):
    node = _principled(mat)
    values = {}
    for name in ('Base Color','Metallic','Roughness','Coat Weight','Emission Strength'):
        socket = node.inputs.get(name)
        if socket is not None:
            value = socket.default_value
            values[name] = {'value': float(value) if isinstance(value, (float,int)) else list(value),
                            'linked': bool(socket.is_linked)}
    return {'name': mat.name, 'source_material': _source_material_name(mat),
            'component': mat.get('vehicle_component'), 'principled': values}


def _mesh_diagnostic(obj, root):
    inverse = root.matrix_world.inverted()
    matrix = inverse @ obj.matrix_world
    points = [matrix @ Vector(p) for p in obj.bound_box]
    counts = [0] * len(obj.material_slots)
    for poly in obj.data.polygons:
        counts[poly.material_index] += 1
    material_records = []
    for index, slot in enumerate(obj.material_slots):
        if slot.material:
            row = _material_diagnostic(slot.material)
            row['slot'] = index
            row['faces'] = counts[index]
            material_records.append(row)
    return {'name': obj.name, 'vertices': len(obj.data.vertices),
            'faces': len(obj.data.polygons), 'has_custom_normals': obj.data.has_custom_normals,
            'local_matrix': [list(row) for row in matrix],
            'local_bounds': [[min(p[k] for p in points) for k in range(3)],
                             [max(p[k] for p in points) for k in range(3)]],
            'materials': material_records}


def refresh_vehicle_diagnostics(vehicle):
    """JSON-safe actual imported data for the GitHub receipt, after animation."""
    bpy.context.view_layer.update()
    root = vehicle['root']
    inverse = root.matrix_world.inverted()
    diagnostics = vehicle['diagnostics']
    diagnostics['wheels'] = {}
    for name, assembly in vehicle['wheels'].items():
        spin, steer = assembly['spin'], assembly['steer']
        row = _mesh_diagnostic(spin, root)
        row['native_spin_name'] = spin.name
        row['native_steer_name'] = steer.name
        row['spin_axis_car_local'] = list(((inverse @ spin.matrix_world).to_3x3()
                                          @ Vector((1,0,0))).normalized())
        row['steer_axis_car_local'] = list(((inverse @ steer.matrix_world).to_3x3()
                                           @ Vector((0,0,1))).normalized())
        row['steer_pivot_car_local'] = list(inverse @ steer.matrix_world.translation)
        diagnostics['wheels'][name] = row
    detached = vehicle.get('detached_wheel')
    diagnostics['detached_wheel'] = _mesh_diagnostic(detached, root) if detached else None
    root['vehicle_diagnostics_json'] = json.dumps(diagnostics, sort_keys=True)
    return diagnostics


def _world_bounds(objects):
    points = [obj.matrix_world @ Vector(corner)
              for obj in objects if obj.type == 'MESH'
              for corner in obj.bound_box]
    return ([min(v[k] for v in points) for k in range(3)],
            [max(v[k] for v in points) for k in range(3)])


def build_vehicle(location=(0, 0, 0), yaw=0, state='clean',
                  wheel_spin=0, steer=0, repair_side='right'):
    """Import/adapt the licensed model and return root, wheels and anchors.

    yaw, wheel_spin and steer are radians. The actual render and acceptance of
    all three states belong to GitHub canaries; construction is not ASSET_READY.
    """
    if state == 'bare_metal':
        state = 'repair'
    if state not in {'clean', 'dirty', 'repair'}:
        raise ValueError('Vehicle state must be clean, dirty, repair, or bare_metal')
    if repair_side not in {'left', 'right'}:
        raise ValueError('Repair side must be physical left or right')
    if not ASSET_PATH.is_file():
        raise FileNotFoundError(f'Prepare the pinned E46 asset: {ASSET_PATH}')
    source_bytes = ASSET_PATH.read_bytes()
    digest = hashlib.sha256(source_bytes).hexdigest()
    if digest != ASSET_SHA256:
        raise ValueError('E46 source checksum mismatch; refusing substituted asset')
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ASSET_PATH))
    imported = list(set(bpy.data.objects) - before)
    if not imported:
        raise RuntimeError('E46 glTF import returned no objects')
    root = _empty('V01_E46_ROOT')
    root['asset_title'] = 'BMW M3 E46'
    root['asset_author'] = AUTHOR
    root['asset_license'] = 'CC-BY-4.0'
    root['asset_source'] = SOURCE_URL
    root['asset_source_sha256'] = digest
    root['asset_status'] = 'IMPORTED_PENDING_CAMERA_QA'
    root['vehicle_state'] = state
    root['axes'] = 'metres; nose=-Y; up=+Z; driver=+X'
    for obj in imported:
        if obj.parent not in imported:
            matrix = obj.matrix_world.copy()
            obj.parent = root
            obj.matrix_world = matrix
        obj['asset_license'] = 'CC-BY-4.0'
        obj['asset_author'] = AUTHOR
    bpy.context.view_layer.update()
    lo, hi = _world_bounds(imported)
    length = hi[1] - lo[1]
    if not 4.40 < length < 4.58 or not 1.30 < hi[2] - lo[2] < 1.45:
        raise RuntimeError(f'Unexpected E46 import bounds: {lo}, {hi}')
    root['measured_dimensions_m'] = [hi[k] - lo[k] for k in range(3)]
    # Maintain original scale/silhouette, including 1.901m mirror width.
    floor_correction = -lo[2]
    nodes_by_source_name = {}
    for obj in imported:
        stem = obj.name.split('.')[0]
        if '-steer' in obj.name or '-spin' in obj.name:
            stem = obj.name.split('.')[0]
        nodes_by_source_name[stem] = obj
    materials = {mat for obj in imported if obj.type == 'MESH'
                 for mat in obj.data.materials if mat}
    _tag_source_materials(materials, source_bytes)
    diagnostics = {'schema': 'E46_CANARY_R05', 'state': state,
                   'source_sha256': digest, 'wheel_winding': [],
                   'rim_adaptations': [],
                   'panel_normals': [], 'headlamp_cover_faces': 0,
                   'interior_lining': [], 'mirror_housings': [], 'clean_front_intake': None, 'clean_front_optics': None,
                   'motion_status': 'AXES_REPORTED_PENDING_ACTUAL_MOTION_QA'}
    for mat in materials:
        name = _source_material_name(mat)
        if name.startswith('Car_Paint_-_All_Colors') and 'Calipers' not in name:
            _paint(mat, state, coordinate_object=root)
        elif 'Calipers' in name:
            _set(mat, 'Base Color', (0.63, 0.34, 0.008, 1), unlink=True)
            _set(mat, 'Metallic', 0.45)
            _set(mat, 'Roughness', 0.30)
        elif name == 'Glass_ext-tinted':
            _thin_glass(mat)
        elif name.startswith('Leather_BK') or name.startswith('Momo_leather'):
            _set(mat, 'Base Color', (0.018, 0.021, 0.024, 1), unlink=True)
            _set(mat, 'Metallic', 0)
            _set(mat, 'Roughness', 0.65)
        elif name.startswith('tire-low'):
            _set(mat, 'Base Color', (0.014, 0.016, 0.018, 1))
            _set(mat, 'Roughness', 0.78)
        elif name == 'Glass_-_Clear':
            _set(mat, 'Base Color', (0.35, 0.30, 0.15, 1))
            _set(mat, 'Emission Color', (1.0, 0.73, 0.22, 1))
            _set(mat, 'Emission Strength', 3.5 if state == 'clean' else 0)
            _set(mat, 'Transmission Weight', 0)
        elif name == 'Headlamp_bulb':
            _set(mat, 'Base Color', (0.12, 0.13, 0.14, 1))
            _set(mat, 'Roughness', 0.20)
            _set(mat, 'Emission Strength', 0)
        elif name == 'Glass-clear':
            _set(mat, 'Emission Color', (1.0, 0.76, 0.32, 1))
            _set(mat, 'Emission Strength', 3.0 if state == 'clean' else 0)
    interior_additions = []
    dirty_additions, dirty_panel_samples = [], []
    if state == 'dirty':
        diagnostics['dirty_damage'] = {'windshield_fractures': [], 'attached_trim': []}
    for obj in imported:
        if obj.type != 'MESH':
            continue
        source = obj.get('sourcePart', '')
        if '/glass-side-front_' in source:
            _open_driver_window(obj)
            diagnostics['headlamp_cover_faces'] += _separate_headlamp_lens(obj)
            if state == 'dirty':
                additions, fracture_record = _add_dirty_windshield_fractures(obj, root)
                dirty_additions.extend(additions)
                diagnostics['dirty_damage']['windshield_fractures'].append(fracture_record)
        if any(m and _source_material_name(m) == 'Car_Paint_-_All_Colors'
               for m in obj.data.materials):
            diagnostics['panel_normals'].append(_repair_visible_panel_normals(obj))
            if state == 'dirty':
                dirty_panel_samples.extend(_damage_painted_body(obj))
            additions,lining_record = _add_source_roof_lining(obj,root)
            interior_additions.extend(additions)
            diagnostics['interior_lining'].append(lining_record)
            if state == 'clean':
                diagnostics['mirror_housings'].append(_reference_black_mirror_housings(obj))
                diagnostics['clean_front_intake'] = _adapt_clean_front_intake(obj)
    if state == 'dirty':
        diagnostics['dirty_damage']['attached_trim'] = _deform_dirty_attachments(imported, dirty_panel_samples)
    if state == 'clean':
        diagnostics['clean_intake_grille']=_align_clean_intake_grille(imported)
        optic_additions,diagnostics['clean_front_optics']=_clean_front_optics(imported,root)
        imported.extend(optic_additions)
        diagnostics['clean_rear_lamp_lenses'] = _clean_rear_lamp_lenses(imported, root)
    imported.extend(interior_additions)
    imported.extend(dirty_additions)
    diagnostics['thin_sheet_fresnel']=[{
        'material':m.name,'optical_model':m.get('optical_model'),
        'front_ior':m.get('thin_sheet_front_ior'),'back_ior':m.get('thin_sheet_back_ior'),
        'backface_compensation':m.get('fresnel_backface_compensation'),
        'positions_cameras_tint_roughness_preserved':True}
        for m in bpy.data.materials if m.get('fresnel_backface_compensation')]
    wheels = {}
    spoke_template = None
    for physical, native in [('front_left', 'front-right'),
                             ('front_right', 'front-left'),
                             ('rear_left', 'rear-right'),
                             ('rear_right', 'rear-left')]:
        spin_obj = nodes_by_source_name.get(native + '-spin')
        steer_obj = nodes_by_source_name.get(native + '-steer')
        if spin_obj is None or steer_obj is None:
            raise RuntimeError(f'Missing native E46 wheel assembly: {native}')
        diagnostics['wheel_winding'].append(_repair_wheel_winding(spin_obj))
        if spoke_template is None:
            spoke_template = _source_spoke_pair(spin_obj)
        diagnostics['rim_adaptations'].append(
            _adapt_reference_rim(spin_obj,physical,state,spoke_template))
        wheels[physical] = {'spin': spin_obj, 'steer': steer_obj,
                            'radius': float(spin_obj.get('radiusMeters', 0.320332))}
        spin_obj.rotation_mode = 'XYZ'
        steer_obj.rotation_mode = 'XYZ'
        spin_obj.rotation_euler.x = float(wheel_spin)
        steer_obj.rotation_euler.z = float(steer) if physical.startswith('front') else 0
        # Recolour rim slots only; retain the original brake/tire materials.
        for slot in spin_obj.material_slots:
            if slot.material and _source_material_name(slot.material) == 'Alu_ext':
                rim = slot.material.copy()
                rim.name = f'V01_{physical}_{state}_rim'
                rim['vehicle_component'] = 'rim'
                rim_color = ((0.47, 0.49, 0.48, 1) if state in {'dirty', 'repair'}
                             else (0.035, 0.039, 0.045, 1))
                _set(rim, 'Base Color', rim_color, unlink=True)
                _set(rim, 'Metallic', 0.88 if state in {'dirty','repair'} else 0.72)
                _set(rim, 'Roughness', 0.31 if state in {'dirty','repair'} else 0.34)
                _set(rim, 'Coat Weight', 0.10)
                _set(rim, 'Coat Roughness', 0.22)
                slot.material = rim
    bpy.context.view_layer.update()
    anchor_positions = {
        'seat_driver': (0.345, 0.10, 0.48),
        'seat_passenger': (-0.345, 0.10, 0.48),
        'driver_eye': (0.345, -0.015, 1.075),
        'steering_center': (0.345, -0.4425, 0.882),
        'hand_left': (0.505, -0.452, 0.945),
        'hand_right': (0.185, -0.452, 0.945),
        'door_window_driver': (0.748, -0.05, 0.94),
        'hood': (0.0, -1.53, 0.84),
    }
    for physical, assembly in wheels.items():
        point = root.matrix_world.inverted() @ assembly['steer'].matrix_world.translation
        anchor_positions[physical.replace('front_', 'front_wheel_').replace('rear_', 'rear_wheel_')] = tuple(point)
    anchors = {}
    for name, pos in anchor_positions.items():
        anchors[name] = _empty('V01_ANCHOR_' + name, root, pos)
        anchors[name]['object_id'] = name
        anchors[name]['coordinate_space'] = 'V01_E46_ROOT'
        anchors[name]['status'] = 'MODEL_LOCAL_PENDING_INTERACTION_QA'
    detached = None
    support = None
    if state == 'clean':
        splitter_objects=_clean_splitter(root,diagnostics['clean_front_intake'])
        imported.extend(splitter_objects)
        diagnostics['clean_front_splitter']={
            'old_bounds':[list(row) for row in splitter_objects[0]['outline_bounds_before_m']],
            'new_bounds':[list(row) for row in splitter_objects[0]['outline_bounds_after_m']],
            'mesh_sha256':_position_hash(splitter_objects[0].data),
            'stay_top_anchors':diagnostics['clean_front_intake']['stay_top_anchors'],
            'stay_bottom_anchors':{ob.name:list(ob['lower_splitter_contact_anchor'])
                                   for ob in splitter_objects[1:]},
            'lower_source_edge_profile':diagnostics['clean_front_intake']['bumper_lower_edge_profile'],
            'outward_overhang_m':.035,'under_body_overlap_m':.025,'thickness_m':.012,
            'status':'CANDIDATE_PENDING_F52_F69_F101_F258_F270_GITHUB_QA'}
        plate_objects, plate_record = _rear_registration_plate(root)
        imported.extend(plate_objects)
        diagnostics['rear_plate'] = plate_record
        retainer_objects, retainer_record = _clean_rear_trunk_retention_straps(imported, root)
        imported.extend(retainer_objects)
        diagnostics['rear_trunk_retainers'] = retainer_record
    # S11 (dirty) retains all wheels. S12 (bare metal) shows the passenger-front
    # wheel removed, then rolled upright toward the empty arch by the owner.
    if state == 'repair':
        root['repair_doorway_removed_vertices'] = _repair_open_doorway(imported, repair_side)
        root['repair_doorway_evidence'] = 'Open aperture observed F237/F245; removed door inferred'
        wheel = wheels['front_' + repair_side]['spin']
        detached = _remove_repair_wheel(wheel, root, repair_side)
        support = _repair_support(root, repair_side)
        imported.extend([detached, support])
        anchors['detached_wheel_top'] = _empty('V01_ANCHOR_detached_wheel_top', root,
            (detached.location.x, detached.location.y, detached.location.z + 0.320332))
        anchors['detached_wheel_top']['coordinate_space'] = 'V01_E46_ROOT'
        anchors['detached_wheel_top']['note'] = 'Update with set_detached_wheel_motion; remains above rolling wheel'
    root.location = (location[0], location[1], location[2] + floor_correction)
    root.rotation_euler.z = yaw
    bpy.context.view_layer.update()
    vehicle = {'root': root, 'wheels': wheels, 'anchors': anchors,
               'objects': imported, 'source_sha256': digest,
               'detached_wheel': detached, 'sill_support': support,
               'diagnostics': diagnostics}
    refresh_vehicle_diagnostics(vehicle)
    return vehicle


def set_vehicle_motion(vehicle, wheel_spin=0, steer=0):
    """Deterministically set rigid wheel animation for a source frame."""
    for physical, assembly in vehicle['wheels'].items():
        assembly['spin'].rotation_euler.x = float(wheel_spin)
        assembly['steer'].rotation_euler.z = float(steer) if physical.startswith('front') else 0
    refresh_vehicle_diagnostics(vehicle)


def set_detached_wheel_motion(vehicle, location=None, wheel_spin=0, yaw=0):
    """Roll the S12 wheel while keeping the hand-contact locator at its top."""
    wheel = vehicle.get('detached_wheel')
    if wheel is None:
        raise ValueError('Detached wheel animation requires the repair state')
    if location is not None:
        wheel.location = location
    wheel.rotation_euler = (float(wheel_spin), 0, float(yaw))
    top = vehicle['anchors']['detached_wheel_top']
    top.location = (wheel.location.x, wheel.location.y, wheel.location.z + 0.320332)
    refresh_vehicle_diagnostics(vehicle)
