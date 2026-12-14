"""Inactive widened-tread/real-road binding for the R15 physical clock.

The original stock-pivot history guard is untouched. This distinct contract
requires the exact licensed rear derivative and measures its actual tread.
"""
from pathlib import Path
import hashlib
import json
import math

from . import departure_physical_clock_r15 as CLOCK
from . import departure_physical_smoke_r15 as SMOKE
from . import departure_contact_history as OLD

VERSION='V01_R15_PHYSICAL_NATIVE_CONTACT_HISTORY_01'
OLD_SOURCE_SHA256='d03992d66a264385b0e4fcfc4ad6a96995f1f13ea855aa11395344068dfe086f'
PREFIX='S23 R15 physical-clock rear deposit '


def geometry_plan(frame):
    if hashlib.sha256(Path(OLD.__file__).read_bytes()).hexdigest()!=OLD_SOURCE_SHA256:
        raise RuntimeError('Physical deposit material/footprint recipe changed')
    history=CLOCK.deposit_history(frame);tracks={}
    for name,rows in history['tracks'].items():
        vertices=[];uvs=[];births=[];ages=[];samples=[]
        for row in rows:
            tau=row['birth_physical_seconds'];state=CLOCK.vehicle_at_time(tau)
            yaw=state['yaw'];v=row['velocity_world_m_per_s'];speed=math.hypot(*v[:2])
            forward=(math.sin(yaw),-math.cos(yaw),0.);axle=(math.cos(yaw),math.sin(yaw),0.)
            tangent=tuple(x/speed for x in v)if speed>1e-8 else forward;side=(-tangent[1],tangent[0],0.)
            dot=lambda a,b:sum(x*y for x,y in zip(a,b))
            width=row['tread_width_m']*abs(dot(axle,side))+OLD.CONTACT_PATCH_LENGTH_M*abs(dot(forward,side))
            point=row['world_m'];distance=row['persistent_path_distance_m']
            for sign,u in [(-1,0.),(1,1.)]:
                vertices.append(tuple(point[i]+sign*side[i]*width/2+(OLD.SURFACE_OFFSET_M if i==2 else 0.)for i in range(3)))
                uvs.append((u,distance));births.append(tau);ages.append(row['age_physical_seconds'])
            samples.append(dict(row,swept_width_m=width,side_world=side))
        faces=[(2*i,2*i+2,2*i+3,2*i+1)for i in range(len(rows)-1)]
        tracks[name]={'samples':samples,'vertices':vertices,'uvs':uvs,'faces':faces,
            'physical_birth_seconds':births,'physical_age_seconds':ages}
    result={'schema':VERSION,'frame_zero_based':float(frame),'clock_contract_sha256':CLOCK.CLOCK_SHA256,
        'contact_contract_sha256':CLOCK.CONTACT_SHA256,'tracks':tracks,
        'persistent_material_fade_model':'NONE; actual birth/age attributes still use physical seconds',
        'pre500_deposits_authored':False,'stock_guard_changed':False}
    result['geometry_plan_sha256']=CLOCK._digest(result)
    return result


def validate_native_history(scene,vehicle,frame,smoke_history,geometry):
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from . import widebody_rear_derivative_r13 as WIDE
    from .departure_joint_native_r15 import _mesh_digest,_matrix
    SMOKE.validate_history(smoke_history)
    if geometry!=geometry_plan(frame):raise RuntimeError('Physical deposit plan changed')
    root=vehicle['root'];state=CLOCK.vehicle_state(frame);bpy.context.view_layer.update()
    if vehicle.get('source_sha256')!=WIDE.SOURCE_SHA256 or not root.get('rear_track_derivative_r13'):
        raise RuntimeError('Physical history requires the actual guarded rear derivative')
    if (root.matrix_world.translation-Vector(state['location'])).length>1e-5:
        raise RuntimeError('Physical history does not match current native root position')
    forward=Vector((math.sin(state['yaw']),-math.cos(state['yaw']),0.))
    if ((root.matrix_world.to_3x3()@Vector((0,-1,0))).normalized()-forward).length>1e-5:
        raise RuntimeError('Physical history does not match current native root yaw')
    inverse=root.matrix_world.inverted();wheels={};pivots=WIDE.candidate_pivots()
    for name,spec in CLOCK.CONTACT_RECIPE.items():
        assembly=vehicle['wheels'][name];spin,steer=assembly['spin'],assembly['steer']
        pivot=inverse@steer.matrix_world.translation;radius=float(assembly['radius'])
        if (pivot-Vector(pivots[name])).length>1e-4 or abs(radius-.3203319907)>2e-5:
            raise RuntimeError('Physical rear derivative pivot/radius mismatch')
        if abs(steer.rotation_euler.z)>1e-6:raise RuntimeError('Rear physical history cannot conceal rear steering')
        slots={i for i,m in enumerate(spin.data.materials)if m and m.get('v01_source_material',m.name)=='tire-low'}
        ids={v for poly in spin.data.polygons if poly.material_index in slots for v in poly.vertices}
        if not ids:raise RuntimeError('Actual native tire-low surface missing')
        transform=inverse@spin.matrix_world;points=[transform@spin.data.vertices[i].co for i in ids]
        band=[p for p in points if math.hypot(p.y-pivot.y,p.z-pivot.z)>=radius-.001]
        if not band:raise RuntimeError('Actual radial tread band missing')
        left,right=min(p.x for p in band),max(p.x for p in band)
        expected_x=spec['source_contact_x_m']+spec['outset_m']
        if abs(right-left-spec['tread_width_m'])>.003 or abs((right+left)/2-expected_x)>.002:
            raise RuntimeError('Widened native tread does not match physical emitter contacts')
        minz=min((root.matrix_world@p).z for p in points)
        if not -.003<=minz<=.003:raise RuntimeError('Actual rear tire is not grounded on the real road')
        wheels[name]={'spin_object':spin.name,'steer_object':steer.name,'pivot_car_m':list(pivot),
            'measured_tread_x_bounds_m':[left,right],'measured_tread_width_m':right-left,
            'expected_contact_x_m':expected_x,'actual_minimum_tread_world_z_m':minz,'radius_m':radius,
            'native_tire_mesh_sha256':_mesh_digest(spin),'spin_radians':float(spin.rotation_euler.x)}
    road=scene.objects.get(OLD.FLOOR_NAME)
    if road is None or road.type!='MESH':raise RuntimeError('Actual unchanged road mesh is required')
    bvh=BVHTree.FromPolygons([road.matrix_world@v.co for v in road.data.vertices],
        [tuple(p.vertices)for p in road.data.polygons],all_triangles=False)
    queries=[]
    for event in smoke_history['events']:
        queries.append(('smoke_birth',event['id'],event['birth_physical_seconds'],event['birth_world_m']))
        for tau in event['velocity_sample_physical_seconds']:
            p=CLOCK.rear_contact_at_time(tau,event['wheel'])['world_m'];queries.append(('causal_velocity',event['id'],tau,p))
    for name,row in geometry['tracks'].items():
        queries.extend(('deposit',name,s['birth_physical_seconds'],s['world_m'])for s in row['samples'])
        for i,point in enumerate(row['vertices']):
            ground=(point[0],point[1],point[2]-OLD.SURFACE_OFFSET_M)
            queries.append(('deposit_edge',name,row['physical_birth_seconds'][i],ground))
    maximum=0.;polygons=set();records=[]
    for kind,name,tau,point in queries:
        point=Vector(point);hit,normal,index,_=bvh.ray_cast(point+Vector((0,0,.2)),Vector((0,0,-1)),.4)
        if hit is None or (hit-point).length>2e-5 or normal.z<.9999:
            raise RuntimeError('Physical history contact misses actual road: '+repr((kind,name,tau,tuple(point))))
        gap=(hit-point).length;maximum=max(maximum,gap);polygons.add(int(index))
        records.append({'kind':kind,'id':name,'physical_time_seconds':tau,'world_m':list(point),
            'native_polygon':int(index),'gap_m':gap,'normal_world':list(normal)})
    return {'schema':VERSION,'frame_zero_based':int(frame),'clock_contract_sha256':CLOCK.CLOCK_SHA256,
        'contact_contract_sha256':CLOCK.CONTACT_SHA256,'history_sha256':smoke_history['history_sha256'],
        'geometry_plan_sha256':geometry['geometry_plan_sha256'],'wheel_records':wheels,
        'road_object':road.name,'road_mesh_sha256':_mesh_digest(road),'road_matrix_world':_matrix(road),
        'historical_contact_count':len(records),'historical_contacts':records,
        'support_polygon_indices':sorted(polygons),'maximum_contact_gap_m':maximum,
        'native_ego_tread_and_history_support_pass':True,'traffic_historical_world_support_pass':False,
        'inferred_latent_history_is_not_S22_continuity':True,'no_new_support_geometry':True,
        'stock_native_guard_unchanged':True,'quality_pass':False,'motion_pass':False}


def build_native_deposits(scene,frame,geometry,support):
    import bpy
    from .departure_joint_native_r15 import _capture
    if support.get('geometry_plan_sha256')!=geometry['geometry_plan_sha256']:
        raise RuntimeError('Physical deposit support was not measured for this geometry')
    if any(o.name.startswith(('Departure tire trace ',OLD.PREFIX,PREFIX))for o in scene.objects):
        raise RuntimeError('Legacy or duplicate native tire deposit exists')
    before=_capture(list(scene.objects));objects=[];proof={}
    for name,row in geometry['tracks'].items():
        if not row['faces']:continue
        mesh=bpy.data.meshes.new(PREFIX+name+' mesh');mesh.from_pydata(row['vertices'],[],row['faces']);mesh.update()
        mesh.materials.append(OLD._material(bpy));uv=mesh.uv_layers.new(name='Tread width and persistent path metres')
        for loop in mesh.loops:uv.data[loop.index].uv=row['uvs'][loop.vertex_index]
        for label in ('physical_birth_seconds','physical_age_seconds'):
            attr=mesh.attributes.new(name=label,type='FLOAT',domain='POINT')
            for item,value in zip(attr.data,row[label]):item.value=float(value)
        obj=bpy.data.objects.new(PREFIX+name,mesh);scene.collection.objects.link(obj)
        obj['clock_contract_sha256']=CLOCK.CLOCK_SHA256;obj['history_start_frame']=500
        obj['physical_time_seconds']=CLOCK.physical_time(frame)
        obj['reference_role']='Actual widened rear-tread contact path; persistent rubber with physical birth/age attributes'
        objects.append(obj);proof[name]={'object':obj.name,'vertices':len(row['vertices']),'faces':len(row['faces']),
            'physical_birth_range_seconds':[min(row['physical_birth_seconds']),max(row['physical_birth_seconds'])],
            'physical_age_range_seconds':[min(row['physical_age_seconds']),max(row['physical_age_seconds'])],
            'mesh_plan_sha256':CLOCK._digest({k:row[k]for k in ('vertices','faces','uvs','physical_birth_seconds','physical_age_seconds')})}
    after=_capture([scene.objects[name]for name in before])
    if before!=after:raise RuntimeError('Physical deposits changed a pre-existing object')
    return {'objects':objects,'diagnostics':{'schema':VERSION,'frame_zero_based':int(frame),
        'clock_contract_sha256':CLOCK.CLOCK_SHA256,'geometry_plan_sha256':geometry['geometry_plan_sha256'],
        'deposits':proof,'native_support_proof_sha256':CLOCK._digest(support),
        'material_age_fade_model':'NONE; persistent original material; native time attributes are physical seconds',
        'existing_objects_preserved':True,'quality_pass':False,'motion_pass':False}}
