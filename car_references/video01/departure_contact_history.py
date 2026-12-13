"""S23 native rear-tire deposits with immutable absolute-time history.

The pose callback takes an absolute, zero-based reference frame and returns
``(position_xyz, yaw_radians, travel_metres)``. It is the same rigid car path
used by the car and emitter history. This helper does not change that path,
wheel spin, smoke, lighting, camera, road material, or any pre-existing object.
Only GitHub native geometry/image/motion QA can approve this candidate.
"""
from pathlib import Path
import hashlib
import json
import math

START_FRAME=500
END_FRAME=533
SAMPLES_PER_FRAME=8
SURFACE_OFFSET_M=.0025
CONTACT_PATCH_LENGTH_M=.08
E46_SHA256='8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
REFERENCE_SHA256='f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
FLOOR_NAME='Sale road continuous surface'
PREFIX='S23 R12 persistent rear deposit '
# Measured from the locked tire-low mesh, not a car bounding box. The outer
# radial tread band is within 1mm of the original .32033199m rolling radius.
# Its axial centre differs slightly from the assembly pivot in this asset.
REAR={
 'rear_left':{'pivot':(.7378740609,1.2492441237,.3203319907),
              'contact_x':.7307307720184326,'tread_width':.232835054397583},
 'rear_right':{'pivot':(-.7408816218,1.2492439747,.3203319907),
               'contact_x':-.7343448102474213,'tread_width':.23283499479293823},
}


def _world(point,position,yaw):
    x,y,z=point;c=math.cos(yaw);s=math.sin(yaw)
    return (position[0]+c*x-s*y,position[1]+s*x+c*y,position[2]+z)


def rear_contact(frame,wheel,pose_at_frame):
    position,yaw,_=pose_at_frame(float(frame));spec=REAR[wheel]
    if abs(position[2])>1.e-6:raise ValueError('S23 tire history requires unchanged road Z0')
    return _world((spec['contact_x'],spec['pivot'][1],0.),position,yaw)


def _sample(frame,wheel,pose_at_frame):
    position,yaw,_=pose_at_frame(float(frame))
    point=rear_contact(frame,wheel,pose_at_frame)
    a=max(START_FRAME,frame-.001);b=min(END_FRAME,frame+.001)
    p=rear_contact(a,wheel,pose_at_frame);q=rear_contact(b,wheel,pose_at_frame)
    velocity=tuple((q[i]-p[i])*24./(b-a)for i in range(3))
    speed=math.hypot(*velocity[:2]);axle=(math.cos(yaw),math.sin(yaw),0.)
    forward=(math.sin(yaw),-math.cos(yaw),0.)
    if speed<1.e-6:
        tangent=forward
    else:
        tangent=(velocity[0]/speed,velocity[1]/speed,0.)
    side=(-tangent[1],tangent[0],0.)
    dot=lambda a,b:sum(x*y for x,y in zip(a,b))
    # A swept physical tire footprint: at drift angle the tire-width axis
    # need not be perpendicular to its velocity. The .08m fore-aft patch is
    # a stated road-tire load inference, not a deformation of the mesh.
    width=(REAR[wheel]['tread_width']*abs(dot(axle,side))+
           CONTACT_PATCH_LENGTH_M*abs(dot(forward,side)))
    longitudinal=dot(velocity,forward);lateral=dot(velocity,axle)
    slip=math.atan2(lateral,longitudinal) if speed>1.e-6 else 0.
    return {'frame':float(frame),'contact_world_m':point,'side_world':side,
            'swept_width_m':width,'longitudinal_speed_m_per_s':longitudinal,
            'lateral_speed_m_per_s':lateral,'slip_angle_rad':slip,
            'ground_velocity_m_per_s':velocity}


def deposit_geometry(frame,pose_at_frame):
    """Pure geometry; all complete historical vertices/UVs are immutable.

    Integer output frames land exactly on the 1/8-frame lattice. Subframes
    may have one provisional endpoint; only that not-yet-deposited tail may
    be replaced. Every tangent uses the absolute path derivative, never the
    current strip's neighbour count or endpoint. UV.y is metres from F500.
    """
    frame=float(frame)
    if not START_FRAME<=frame<=END_FRAME:raise ValueError('S23 history scope is F500–533 only')
    count=int(math.floor((frame-START_FRAME)*SAMPLES_PER_FRAME+1.e-9))
    times=[START_FRAME+i/SAMPLES_PER_FRAME for i in range(count+1)]
    if frame-times[-1]>1.e-8:times.append(frame)
    result={}
    for wheel in REAR:
        rows=[_sample(t,wheel,pose_at_frame)for t in times]
        vertices=[];uvs=[];distance=0.;previous=None
        for row in rows:
            point=row['contact_world_m']
            if previous is not None:distance+=math.dist(point,previous)
            row['distance_m']=distance;previous=point
            for sign,u in ((-1,0.),(1,1.)):
                vertices.append(tuple(point[i]+sign*row['side_world'][i]*row['swept_width_m']/2+
                                      (SURFACE_OFFSET_M if i==2 else 0.)for i in range(3)))
                uvs.append((u,distance))
        faces=[(2*i,2*i+2,2*i+3,2*i+1)for i in range(len(rows)-1)]
        result[wheel]={'samples':rows,'vertices':vertices,'uvs':uvs,'faces':faces,
                       'distance_m':distance,'sample_period_frames':1/SAMPLES_PER_FRAME}
    return result


def _material(bpy):
    name='S23 R12 metric rubber deposit'
    material=bpy.data.materials.get(name)
    if material:return material
    material=bpy.data.materials.new(name);material.use_nodes=True
    n,l=material.node_tree.nodes,material.node_tree.links;n.clear()
    output=n.new('ShaderNodeOutputMaterial');rubber=n.new('ShaderNodeBsdfPrincipled')
    rubber.inputs['Base Color'].default_value=(.045,.037,.027,1)
    rubber.inputs['Roughness'].default_value=.94
    transparent=n.new('ShaderNodeBsdfTransparent');mix=n.new('ShaderNodeMixShader')
    uv=n.new('ShaderNodeTexCoord');sep=n.new('ShaderNodeSeparateXYZ');l.new(uv.outputs['UV'],sep.inputs[0])
    centre=n.new('ShaderNodeMath');centre.operation='SUBTRACT';centre.inputs[1].default_value=.5
    l.new(sep.outputs['X'],centre.inputs[0])
    absolute=n.new('ShaderNodeMath');absolute.operation='ABSOLUTE';l.new(centre.outputs[0],absolute.inputs[0])
    edge=n.new('ShaderNodeMapRange');edge.clamp=True;edge.interpolation_type='SMOOTHERSTEP'
    edge.inputs['From Min'].default_value=.22;edge.inputs['From Max'].default_value=.5
    edge.inputs['To Min'].default_value=.54;edge.inputs['To Max'].default_value=0
    l.new(absolute.outputs[0],edge.inputs['Value'])
    metric=n.new('ShaderNodeVectorMath');metric.operation='MULTIPLY'
    metric.inputs[1].default_value=(.232835,1.,1.);l.new(uv.outputs['UV'],metric.inputs[0])
    noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=23;noise.inputs['Detail'].default_value=2
    l.new(metric.outputs['Vector'],noise.inputs['Vector'])
    strength=n.new('ShaderNodeMapRange');strength.inputs['To Min'].default_value=.55;strength.inputs['To Max'].default_value=1
    l.new(noise.outputs['Fac'],strength.inputs['Value'])
    opacity=n.new('ShaderNodeMath');opacity.operation='MULTIPLY'
    l.new(edge.outputs['Result'],opacity.inputs[0]);l.new(strength.outputs['Result'],opacity.inputs[1])
    l.new(opacity.outputs[0],mix.inputs[0]);l.new(transparent.outputs[0],mix.inputs[1]);l.new(rubber.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],output.inputs['Surface'])
    material['scope']='V01_S23_ONLY';material['longitudinal_texture_coordinates']='persistent metres from F500'
    return material


def build_departure_tire_deposits(frame,vehicle,pose_at_frame):
    """Replace only the legacy S23 18-point trail loop, after car construction.

    Native road BVH / original wheel pivots / tread dimensions are mandatory
    GitHub runtime checks. The callback must match this frame's actual car.
    No existing object is hidden or modified. Do not call alongside old strips.
    """
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    if not START_FRAME<=frame<=END_FRAME:raise ValueError('Do not call S23 deposits in another shot')
    if any(o.name.startswith('Departure tire trace ')or o.name.startswith(PREFIX)for o in bpy.data.objects):
        raise RuntimeError('Replace the legacy S23 trace loop; do not layer duplicate deposits')
    if vehicle.get('source_sha256')!=E46_SHA256:raise RuntimeError('S23 contact history requires the locked E46')
    bpy.context.view_layer.update();root=vehicle['root'];inverse=root.matrix_world.inverted()
    position,yaw,_=pose_at_frame(float(frame))
    if (root.matrix_world.translation-Vector(position)).length>1.e-5:
        raise RuntimeError('S23 deposit callback does not match the native car position')
    expected=Vector((math.sin(yaw),-math.cos(yaw),0.))
    if ((root.matrix_world.to_3x3()@Vector((0,-1,0))).normalized()-expected).length>1.e-5:
        raise RuntimeError('S23 deposit callback does not match the native car yaw')
    before={o.name:(tuple(v for r in o.matrix_world for v in r),o.hide_render,o.data.as_pointer()if o.data else None)
            for o in bpy.data.objects}
    wheel_records={}
    for name,spec in REAR.items():
        assembly=vehicle['wheels'][name];spin,steer=assembly['spin'],assembly['steer']
        pivot=inverse@steer.matrix_world.translation;radius=float(assembly['radius'])
        if (pivot-Vector(spec['pivot'])).length>1.e-4 or abs(radius-.3203319907)>2.e-5:
            raise RuntimeError('Native S23 rear wheel pivot/radius changed')
        if abs(steer.rotation_euler.z)>1.e-6:raise RuntimeError('Unexpected rear-wheel steering in S23')
        slots={i for i,m in enumerate(spin.data.materials)
               if m and m.get('v01_source_material',m.name)=='tire-low'}
        ids={v for poly in spin.data.polygons if poly.material_index in slots for v in poly.vertices}
        if not ids:raise RuntimeError('Native rear tire-low surface missing')
        matrix=inverse@spin.matrix_world
        points=[matrix@spin.data.vertices[i].co for i in ids]
        band=[p for p in points if math.hypot(p.y-pivot.y,p.z-pivot.z)>=radius-.001]
        left,right=min(p.x for p in band),max(p.x for p in band)
        if abs((right-left)-spec['tread_width'])>.003 or abs((left+right)/2-spec['contact_x'])>.002:
            raise RuntimeError('Native tread band changed; remeasure physical deposit contact')
        minz=min((root.matrix_world@p).z for p in points)
        if not -.003<=minz<=.003:raise RuntimeError('Native rear tyre is not grounded on road Z0')
        wheel_records[name]={'spin_object':spin.name,'steer_object':steer.name,'native_pivot_car_m':list(pivot),
                            'radius_m':radius,'native_tread_band_x_m':[left,right],'actual_native_min_z_m':minz,
                            'spin_rad':float(spin.rotation_euler.x),'spin_was_not_changed':True}
    floor=bpy.data.objects.get(FLOOR_NAME)
    if floor is None or floor.type!='MESH':raise RuntimeError('Native sale-road support mesh missing')
    floor_vertices=[floor.matrix_world@v.co for v in floor.data.vertices]
    bvh=BVHTree.FromPolygons(floor_vertices,[tuple(p.vertices)for p in floor.data.polygons],all_triangles=False)
    geometry=deposit_geometry(frame,pose_at_frame);objects=[];records={};max_gap=0.;polygons=set()
    for name,row in geometry.items():
        for sample in row['samples']:
            point=Vector(sample['contact_world_m']);hit,normal,index,distance=bvh.ray_cast(point+Vector((0,0,.2)),Vector((0,0,-1)),.4)
            if hit is None or (hit-point).length>2.e-5 or normal.z<.9999:
                raise RuntimeError('Historical tire contact does not meet native road polygon')
            max_gap=max(max_gap,(hit-point).length);polygons.add(int(index))
        if row['faces']:
            mesh=bpy.data.meshes.new(PREFIX+name+' mesh');mesh.from_pydata(row['vertices'],[],row['faces']);mesh.update()
            mesh.materials.append(_material(bpy));layer=mesh.uv_layers.new(name='Tread width and persistent path metres')
            for loop in mesh.loops:layer.data[loop.index].uv=row['uvs'][loop.vertex_index]
            obj=bpy.data.objects.new(PREFIX+name,mesh);bpy.context.scene.collection.objects.link(obj)
            obj['scope']='V01_S23_ONLY';obj['surface_role']='Rubber deposited by actual native rear-tire contact history'
            obj['history_start_frame']=START_FRAME;obj['sample_period_frames']=1/SAMPLES_PER_FRAME
            obj['height_above_native_road_m']=SURFACE_OFFSET_M;obj['texture_distance_unit']='metre';objects.append(obj)
        records[name]={'sample_count':len(row['samples']),'distance_m':row['distance_m'],
                       'native_tread_width_m':REAR[name]['tread_width'],
                       'slip_angle_degrees_range':[math.degrees(min(s['slip_angle_rad']for s in row['samples'])),
                                                  math.degrees(max(s['slip_angle_rad']for s in row['samples']))],
                       'swept_width_m_range':[min(s['swept_width_m']for s in row['samples']),max(s['swept_width_m']for s in row['samples'])],
                       'current_contact_world_m':row['samples'][-1]['contact_world_m'],
                       'geometry_and_uv_sha256':hashlib.sha256(json.dumps({k:row[k]for k in ('vertices','uvs','faces')},sort_keys=True).encode()).hexdigest()}
    for name,snapshot in before.items():
        o=bpy.data.objects[name]
        if snapshot!=(tuple(v for r in o.matrix_world for v in r),o.hide_render,o.data.as_pointer()if o.data else None):
            raise RuntimeError('S23 deposit builder altered an existing object')
    proof={'schema':'V01_R12_S23_PERSISTENT_NATIVE_REAR_CONTACT_DEPOSITS','frame_zero_based':frame,
           'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'reference_sha256':REFERENCE_SHA256,
           'source_asset_sha256':E46_SHA256,'ground_object':floor.name,'native_support_polygon_indices':sorted(polygons),
           'native_maximum_contact_gap_m':max_gap,'surface_normal_world':[0,0,1],
           'physical_contact_patch_length_inference_m':CONTACT_PATCH_LENGTH_M,'wheel_records':wheel_records,
           'deposits':records,'created_objects':[o.name for o in objects],'existing_objects_preserved':True,
           'quality_pass':False,'status':'CANDIDATE_PENDING_GITHUB_NATIVE_CONTACT_AND_MOTION_QA'}
    return {'objects':objects,'diagnostics':proof}
