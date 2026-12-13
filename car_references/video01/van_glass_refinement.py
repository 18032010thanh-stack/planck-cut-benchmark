"""Bounded aperture/glass correction for the verified CC0 background van.

Source F475/F479/F483 shows see-through side windows and existing cabin forms.
The supplied van already has seats, dashboard and cabin geometry. Its broad
inner side/rear lining triangles, however, cover the glazing apertures. Exact
F483 rays hit these opaque walls 2.8--4.9 cm after the near glass. This module
subtracts only original window outlines from those lining faces and replaces
only the source glass material with a symmetric thin-sheet shader.

No outside body, window-frame, seat, transform, animation or anchor is changed.
No new interior geometry, image, asset or Blender execution is needed locally.
Call refine_scene_vans(frame) after city geometry creation; it returns receipts.
"""
from __future__ import annotations

import hashlib
import json
import math
import struct


SOURCE_ASSET_ID = 'kei-van'
SOURCE_SHA256 = '543d6fbabe256106fbb85f0775cf27217b20f44dda4814866d8c7f9bc339b6dc'
REVISION = 'V01_VAN_APERTURE_THIN_GLASS_R01'
STATUS = 'CANDIDATE_PENDING_GITHUB_F479_F483_WINDOW_QA'
GLASS_IOR = 1.45
GLASS_TINT = (.95, .96, .965, 1.)
EPSILON = 1e-9


def _cross2(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def convex_outline(points):
    """CCW convex boundary of a source pane projected onto its inner wall."""
    values=sorted(set((round(float(p[0]),9),round(float(p[1]),9)) for p in points))
    if len(values)<3:raise ValueError('A van window needs at least three source points')
    def half(sequence):
        result=[]
        for point in sequence:
            while len(result)>=2 and _cross2(result[-2],result[-1],point)<=EPSILON:
                result.pop()
            result.append(point)
        return result
    return half(values)[:-1]+half(values[::-1])[:-1]


def _clip_half_plane(poly, edge_a, edge_b, axes, keep_inside):
    """Clip a convex 3D polygon while retaining the source face plane."""
    if not poly:return []
    sign=1. if keep_inside else -1.
    def distance(point):
        return sign*_cross2(edge_a,edge_b,(point[axes[0]],point[axes[1]]))
    result=[];previous=poly[-1];dp=distance(previous);pin=dp>=-EPSILON
    for current in poly:
        dc=distance(current);cin=dc>=-EPSILON
        if cin!=pin:
            fraction=dp/(dp-dc)
            result.append(tuple(a+(b-a)*fraction for a,b in zip(previous,current)))
        if cin:result.append(tuple(current))
        previous=current;dp=dc;pin=cin
    compact=[]
    for point in result:
        if not compact or math.dist(point,compact[-1])>1e-8:compact.append(point)
    if len(compact)>1 and math.dist(compact[0],compact[-1])<1e-8:compact.pop()
    return compact if len(compact)>=3 else []


def subtract_aperture(poly, aperture, axes=(1,2)):
    """Return convex pieces outside one convex window; no filled hole caps."""
    inside=list(poly);pieces=[]
    for a,b in zip(aperture,aperture[1:]+aperture[:1]):
        outside=_clip_half_plane(inside,a,b,axes,False)
        if outside:pieces.append(outside)
        inside=_clip_half_plane(inside,a,b,axes,True)
        if not inside:break
    return pieces


def polygon_area(poly):
    if len(poly)<3:return 0.
    origin=poly[0];total=0.
    for a,b in zip(poly[1:-1],poly[2:]):
        x=tuple(v-o for v,o in zip(a,origin));y=tuple(v-o for v,o in zip(b,origin))
        cross=(x[1]*y[2]-x[2]*y[1],x[2]*y[0]-x[0]*y[2],x[0]*y[1]-x[1]*y[0])
        total+=.5*math.sqrt(sum(v*v for v in cross))
    return total


def _material_name(material):
    return material.name.split('.')[0] if material else ''


def _geometry_hash(obj):
    digest=hashlib.sha256()
    for vertex in obj.data.vertices:
        digest.update(struct.pack('<3d',*vertex.co))
    for face in obj.data.polygons:
        digest.update(struct.pack('<I',len(face.vertices)))
        digest.update(struct.pack('<'+'I'*len(face.vertices),*face.vertices))
    return digest.hexdigest()


def _source_panes(root, objects):
    """Use only original glass faces, excluding their black rubber borders."""
    from mathutils import Vector
    inverse=root.matrix_world.inverted();panes=[]
    for obj in objects:
        if obj.type!='MESH' or not obj.name.split('.')[0].startswith('glass_'):continue
        slots={i for i,m in enumerate(obj.data.materials) if _material_name(m)=='glass'}
        if not slots:continue
        indices={int(i) for face in obj.data.polygons if face.material_index in slots for i in face.vertices}
        transform=inverse@obj.matrix_world
        points=[tuple(transform@Vector(obj.data.vertices[i].co)) for i in indices]
        name=obj.name.split('.')[0]
        if name in {'glass_door_L','glass_slide_L','glass_quarter_L'}:
            side='left';axes=(1,2)
        elif name in {'glass_door_R','glass_slide_R','glass_quarter_R'}:
            side='right';axes=(1,2)
        elif name=='glass_rear':
            side='rear';axes=(0,2)
        else:
            # No opaque source lining covers the windshield above its sill.
            continue
        panes.append({'object':obj.name,'side':side,'axes':axes,
                      'outline':convex_outline([(p[axes[0]],p[axes[1]]) for p in points]),
                      'source_glass_vertices':len(indices)})
    if len(panes)!=7:
        raise RuntimeError('Verified van should supply six side panes and one rear pane, got '+str(len(panes)))
    return panes


def _open_existing_lining(root, interior, panes):
    import bpy
    from mathutils import Vector
    original=interior.data
    before_hash=_geometry_hash(interior)
    original_materials=list(original.materials)
    matrix=root.matrix_world.inverted()@interior.matrix_world
    inverse=matrix.inverted()
    root_vertices=[tuple(matrix@vertex.co) for vertex in original.vertices]
    vertices=[tuple(vertex.co) for vertex in original.vertices]
    faces=[];indices=[];smooth=[];changed=[];removed_area=0.
    for face in original.polygons:
        source=[root_vertices[i] for i in face.vertices]
        side=None
        if _material_name(original_materials[face.material_index])=='interior':
            xs=[v[0] for v in source];ys=[v[1] for v in source];zs=[v[2] for v in source]
            if max(zs)>1.05 and max(xs)-min(xs)<.0003:
                if .665<sum(xs)/len(xs)<.695:side='left'
                elif -.695<sum(xs)/len(xs)<-.665:side='right'
            elif max(zs)>1.05 and max(ys)-min(ys)<.0003 and 1.61<sum(ys)/len(ys)<1.64:
                side='rear'
        pieces=[source]
        if side:
            for pane in panes:
                if pane['side']==side:
                    pieces=[piece for candidate in pieces
                            for piece in subtract_aperture(candidate,pane['outline'],pane['axes'])]
        area_before=polygon_area(source);area_after=sum(polygon_area(piece) for piece in pieces)
        if area_after>area_before+1e-7:
            raise RuntimeError('Van aperture subtraction unexpectedly added lining area')
        if area_before-area_after<1e-8:
            faces.append(tuple(face.vertices));indices.append(face.material_index);smooth.append(face.use_smooth)
            continue
        removed_area+=area_before-area_after
        changed.append({'source_polygon':face.index,'wall':side,
                        'source_area_m2':area_before,'remaining_area_m2':area_after,
                        'remaining_convex_pieces':len(pieces)})
        for piece in pieces:
            if polygon_area(piece)<1e-10:continue
            begin=len(vertices);vertices.extend(tuple(inverse@Vector(p)) for p in piece)
            faces.append(tuple(range(begin,len(vertices))))
            indices.append(face.material_index);smooth.append(False)
    if len(changed)!=6:
        raise RuntimeError('Expected four source side-lining triangles and two rear triangles; changed '+str(len(changed)))
    mesh=bpy.data.meshes.new(original.name+' visible window apertures')
    mesh.from_pydata(vertices,[],faces);mesh.update()
    for material in original_materials:mesh.materials.append(material)
    for face,material_index,use_smooth in zip(mesh.polygons,indices,smooth):
        face.material_index=material_index;face.use_smooth=use_smooth
    interior.data=mesh
    interior['van_window_aperture_revision']=REVISION
    return {'object':interior.name,'source_geometry_sha256':before_hash,
            'adapted_geometry_sha256':_geometry_hash(interior),'source_face_count':len(original.polygons),
            'adapted_face_count':len(mesh.polygons),'changed_source_faces':changed,
            'removed_window_lining_area_m2':removed_area,
            'original_other_faces_preserved':True,'new_interior_parts':0}


def _thin_glass_material():
    import bpy
    material=bpy.data.materials.new('V01 van clear symmetric thin-sheet glass')
    material.use_nodes=True;nodes=material.node_tree.nodes;links=material.node_tree.links;nodes.clear()
    output=nodes.new('ShaderNodeOutputMaterial')
    transparent=nodes.new('ShaderNodeBsdfTransparent');transparent.inputs['Color'].default_value=GLASS_TINT
    reflection=nodes.new('ShaderNodeBsdfPrincipled')
    reflection.inputs['Base Color'].default_value=(.95,.965,.975,1)
    reflection.inputs['Metallic'].default_value=1.
    reflection.inputs['Roughness'].default_value=.035
    geometry=nodes.new('ShaderNodeNewGeometry')
    delta=nodes.new('ShaderNodeMath');delta.operation='MULTIPLY'
    delta.inputs[1].default_value=1./GLASS_IOR-GLASS_IOR
    eta=nodes.new('ShaderNodeMath');eta.operation='ADD';eta.inputs[1].default_value=GLASS_IOR
    links.new(geometry.outputs['Backfacing'],delta.inputs[0]);links.new(delta.outputs[0],eta.inputs[0])
    fresnel=nodes.new('ShaderNodeFresnel');links.new(eta.outputs[0],fresnel.inputs['IOR'])
    blend=nodes.new('ShaderNodeMixShader');links.new(fresnel.outputs['Fac'],blend.inputs[0])
    links.new(transparent.outputs[0],blend.inputs[1]);links.new(reflection.outputs[0],blend.inputs[2])
    links.new(blend.outputs[0],output.inputs['Surface'])
    material['source_glass_kind']='Open curved native pane, not a closed refracting volume'
    material['symmetric_thin_sheet_fresnel']=True
    material['physical_ior']=GLASS_IOR
    material['status']=STATUS
    return material


def refine_van_glazing(root, objects=None, frame=None):
    """Refine only one verified van; root transform and other meshes are fixed."""
    import bpy
    if root.get('asset_id')!=SOURCE_ASSET_ID:
        raise ValueError('Van refinement accepts only the verified kei-van source')
    if root.get('van_glass_refinement')==REVISION:
        return json.loads(root['van_glass_refinement_receipt'])
    bpy.context.view_layer.update()
    objects=list(objects) if objects is not None else list(root.children_recursive)
    meshes=[obj for obj in objects if obj.type=='MESH']
    if any(obj.get('asset_sha256')!=SOURCE_SHA256 for obj in meshes):
        raise RuntimeError('Van mesh provenance differs from the verified CC0 source')
    interior=next((obj for obj in meshes if obj.name.split('.')[0]=='interior'),None)
    if interior is None:raise RuntimeError('Verified van source interior mesh is missing')
    protected={obj.name:_geometry_hash(obj) for obj in meshes if obj!=interior}
    root_matrix=[float(value) for row in root.matrix_world for value in row]
    transforms={obj.name:[float(value) for row in obj.matrix_world for value in row] for obj in objects}
    panes=_source_panes(root,objects)
    lining=_open_existing_lining(root,interior,panes)
    glass=_thin_glass_material();replaced=[]
    for obj in meshes:
        if not obj.name.split('.')[0].startswith('glass_'):continue
        for slot in obj.material_slots:
            if _material_name(slot.material)=='glass':
                previous=slot.material.name;slot.link='OBJECT';slot.material=glass
                replaced.append({'object':obj.name,'source_material':previous,'material':glass.name})
    if len(replaced)!=8:raise RuntimeError('Expected eight original glass material slots, got '+str(len(replaced)))
    if any(_geometry_hash(obj)!=protected[obj.name] for obj in meshes if obj!=interior):
        raise RuntimeError('Van refinement changed protected exterior/window/seat-independent geometry')
    if root_matrix!=[float(value) for row in root.matrix_world for value in row]:
        raise RuntimeError('Van refinement changed its trajectory transform')
    if any(transforms[obj.name]!=[float(value) for row in obj.matrix_world for value in row] for obj in objects):
        raise RuntimeError('Van refinement changed a source part transform')
    receipt={'status':STATUS,'revision':REVISION,'frame_zero_based':frame,
             'root':root.name,'asset_id':SOURCE_ASSET_ID,'source_sha256':SOURCE_SHA256,
             'reference_evidence_frames':[475,479,483,487],
             'root_matrix_world_unchanged':root_matrix,'all_part_transforms_unchanged':True,
             'protected_geometry_hashes':protected,'lining':lining,'source_window_apertures':panes,
             'glass_slots':replaced,'glass':{'ior':GLASS_IOR,'tint':list(GLASS_TINT),
                'reflection_roughness':.035,'backface_eta_compensated':True,
                'normal_incidence_reflectance':((GLASS_IOR-1)/(GLASS_IOR+1))**2},
             'existing_seats_dashboard_cargo_geometry_retained':True,
             'new_assets':0,'new_interior_parts':0,'geometry_or_color_pass':False,
             'pending':['Native F479/F483 transparency and actual cabin read-through',
                        'Original seat/trim colors after opaque lining removal',
                        'Native moving van continuity through S22/S23']}
    root['van_glass_refinement']=REVISION
    root['van_glass_refinement_receipt']=json.dumps(receipt,sort_keys=True)
    return receipt


def refine_scene_vans(frame=None):
    """Convenience hook after common.build_location, including copied instances."""
    import bpy
    roots=[obj for obj in bpy.context.scene.objects
           if obj.type=='EMPTY' and obj.get('asset_id')==SOURCE_ASSET_ID
           and obj.get('native_dimensions') is not None]
    return {'status':STATUS if roots else 'NOT_APPLICABLE_NO_VAN_IN_SCENE',
            'applied':bool(roots),'vans':[refine_van_glazing(root,frame=frame) for root in roots]}
