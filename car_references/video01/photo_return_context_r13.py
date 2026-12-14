"""Fixed S17/S18 lower-city and foliage correction after actual I356 review.

Reuses the ten authored low-city shells, material palette and window rows.
The established hero towers/camera/lighting are left intact. Composition
anchors are approximate observations; hidden depth/foundation are inference.
All native construction is called only by the GitHub Blender scene builder.
"""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path

SCHEMA='V01_R13_PHOTO_RETURN_FIXED_LOWER_CONTEXT_01'
DATA=Path(__file__).with_name('data')/'photo_return_context_r13.json'
DATA_SHA256='aaa8c5dac81fa7594f9c527b43677c84848c28c242e8a69daa44c6d474213b15'


def load_layout():
    raw=DATA.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=DATA_SHA256:
        raise RuntimeError('Fixed photo-return context data changed')
    data=json.loads(raw)
    if len(data['layouts'])!=10 or len(data['source_blocks'])!=10:
        raise RuntimeError('Expected the retained ten low-city templates')
    return data


def _owner(point,blocks):
    x,y=point[:2]
    owners=[i for i,(cx,cy,w,d,h) in enumerate(blocks)
            if abs(x-cx)<=w/2+.06 and abs(y-cy)<=d/2+.06]
    if len(owners)!=1:raise RuntimeError('Low-city source vertex has ambiguous ownership')
    return owners[0]


def _point(point,row):
    x,y,z=point;sx,sy,_,_,_=row['source_box'];tx,ty,_=row['target_top_center_world']
    return (tx+(x-sx)*row['xy_scale'],ty+(y-sy)*row['xy_scale'],
            row['target_base_z']+z*row['vertical_scale'])


def refine_photo_return_context(frame,context_receipt):
    import bpy
    from mathutils import Matrix
    if not 335<=frame<=392:raise ValueError('Fixed return context is scoped to S17/S18')
    data=load_layout();rows=data['layouts'];blocks=data['source_blocks']
    scene=bpy.context.scene
    if scene.get('photo_return_context_r13_json'):
        raise RuntimeError('Photo return context must be refined exactly once')
    wall=bpy.data.objects.get('Distant lower city walls and roofs')
    windows=bpy.data.objects.get('Distant lower city window fields')
    if wall is None or windows is None:raise RuntimeError('Retained lower-city meshes missing')
    if json.loads(wall['building_dimensions'])!=blocks:
        raise RuntimeError('Low-city source template dimensions changed')
    expected=Matrix.Translation((0.,0.,-45.))
    for ob in (wall,windows):
        if max(abs(ob.matrix_world[i][j]-expected[i][j]) for i in range(4) for j in range(4))>1e-5:
            raise RuntimeError('Low-city context transform differs from reviewed I layout')
        if ob.data.uv_layers or ob.data.has_custom_normals:
            raise RuntimeError('Unexpected UV/custom-normal ownership on authored lower city')
    protected={ob.name:tuple(v for row in ob.matrix_world for v in row)
               for ob in scene.objects if 'v01_skyline_building_id' in ob}
    camera=scene.camera
    camera_matrix=tuple(v for row in camera.matrix_world for v in row)
    camera_lens=float(camera.data.lens)
    old_wall=wall.data
    vertices=[_point(tuple(v.co),rows[_owner(tuple(v.co),blocks)]) for v in old_wall.vertices]
    faces=[tuple(p.vertices) for p in old_wall.polygons]
    mesh=bpy.data.meshes.new('S17 R13 reused low-city wall shells')
    mesh.from_pydata(vertices,[],faces)
    for material in old_wall.materials:mesh.materials.append(material)
    for old,new in zip(old_wall.polygons,mesh.polygons):new.material_index=old.material_index;new.use_smooth=False
    mesh.update();wall.data=mesh;wall.matrix_world=Matrix.Identity(4)
    # Reuse the source facade cells at their physical 3.5 m storey pitch.
    # Copying a stretched old facade would make its floor heights implausible.
    source=windows.data;cells={i:{} for i in range(10)}
    for polygon in source.polygons:
        points=[tuple(source.vertices[i].co) for i in polygon.vertices]
        owners={_owner(p,blocks) for p in points}
        if len(owners)!=1 or len(points)!=4:
            raise RuntimeError('Low-city window template is not a unique source rectangle')
        owner=next(iter(owners));low=min(p[2] for p in points);high=max(p[2] for p in points)
        row_index=math.floor((low+high)/2/3.5)
        cells[owner].setdefault(row_index,[]).append((points,polygon.material_index))
    outv=[];outf=[];outm=[];counts=[]
    for i,row in enumerate(rows):
        target_height=row['height_m'];templates=cells[i];keys=sorted(templates)
        if not keys:raise RuntimeError('Low-city source facade lacks template rows')
        count=0
        for level in range(math.ceil(target_height/3.5)):
            low=max(.28,level*3.5+.45);high=min(target_height-.35,(level+1)*3.5-.30)
            if high-low<1.1:continue
            for points,mat_index in templates[keys[level%len(keys)]]:
                z0=min(p[2] for p in points);z1=max(p[2] for p in points)
                if z1-z0<.5:raise RuntimeError('Degenerate retained window row')
                offset=len(outv)
                for p in points:
                    x,y,_=_point(p,row)
                    z=row['target_base_z']+low+(high-low)*(p[2]-z0)/(z1-z0)
                    outv.append((x,y,z))
                outf.append(tuple(range(offset,offset+4)));outm.append(mat_index);count+=1
        counts.append(count)
    window_mesh=bpy.data.meshes.new('S17 R13 repeated existing low-city window cells')
    window_mesh.from_pydata(outv,[],outf)
    for material in source.materials:window_mesh.materials.append(material)
    for polygon,index in zip(window_mesh.polygons,outm):polygon.material_index=index;polygon.use_smooth=False
    window_mesh.update();windows.data=window_mesh;windows.matrix_world=Matrix.Identity(4)
    foliage=[ob for ob in scene.objects if ob.get('asset_id')=='plane-tree' and ob.name.startswith('S17 return observed foliage')]
    if len(foliage)!=2:raise RuntimeError('Expected exactly the two retained return foliage roots')
    from .photo_return_refinement import horizontal_depth
    foliage.sort(key=lambda ob:horizontal_depth(ob.location))
    changes=[]
    for root,factor,expected_location in zip(foliage,[.52,1.20],context_receipt['context_ground_contacts']['foliage_roots_world_m']):
        if max(abs(a-b) for a,b in zip(root.location,expected_location))>1e-5:
            raise RuntimeError('Return foliage grounding changed before refinement')
        before=tuple(root.scale);root.scale.z*=factor
        changes.append({'object':root.name,'root_world':list(root.location),
                        'old_scale':before,'new_scale':list(root.scale),'vertical_factor':factor,
                        'source_meshes_uv_materials_preserved':True})
    bpy.context.view_layer.update()
    if any(tuple(v for row in bpy.data.objects[n].matrix_world for v in row)!=m for n,m in protected.items()):
        raise RuntimeError('Return context changed an established hero tower')
    if camera_matrix!=tuple(v for row in camera.matrix_world for v in row) or camera_lens!=float(camera.data.lens):
        raise RuntimeError('Return context changed the camera')
    result={'schema':SCHEMA,'frame':int(frame),'data_sha256':DATA_SHA256,
      'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
      'fixed_world_range':[335,392],'anchor_frame':356,'source_blocks_reused':10,
      'source_wall_faces':len(old_wall.polygons),'new_wall_faces':len(mesh.polygons),
      'window_cells_per_building':counts,'floor_pitch_m':3.5,
      'layout':rows,'foliage':changes,'hero_tower_object_count_preserved':len(protected),
      'camera_lighting_materials_preserved':True,'reference_pixels_used':False,
      'visual_pass':False,'motion_pass':False,
      'status':'NATIVE_CONSTRUCTION_CANDIDATE_REQUIRES_EXACT_SOURCE_F343_F356_AND_MOTION'}
    scene['photo_return_context_r13_json']=json.dumps(result,sort_keys=True)
    return result
