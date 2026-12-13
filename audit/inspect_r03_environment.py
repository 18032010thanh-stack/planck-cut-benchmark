"""Inspect real environment geometry/state; deliberately never renders images."""
import hashlib, json, sys, time
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

ROOT=Path(__file__).resolve().parents[1]
for path in [ROOT/'V2/foundation',ROOT/'V2/candidatecar_v3',ROOT/'shared/tools']:
    sys.path.insert(0,str(path))
from film_environment import build_cleanup
from cameras_v3 import install_camera
from architecture_v3 import build_shell

def mesh_points(root,local=False):
    inv=root.matrix_world.inverted()
    return [inv@o.matrix_world@v.co if local else o.matrix_world@v.co
            for o in root.children_recursive if o.type=='MESH' for v in o.data.vertices]

def bounds(points):
    return [[min(p[i]for p in points)for i in range(3)],
            [max(p[i]for p in points)for i in range(3)]]

def nearest(root,query):
    query=Vector(query);found=None
    for ob in root.children_recursive:
        if ob.type!='MESH' or ob.hide_render:continue
        hit,co,normal,index=ob.closest_point_on_mesh(ob.matrix_world.inverted()@query)
        if not hit:continue
        point=ob.matrix_world@co;distance=(point-query).length
        if found is None or distance<found['distance_from_request_m']:
            found={'mesh':ob.name,'world_m':list(point),
                   'root_local_m':list(root.matrix_world.inverted()@point),
                   'distance_from_request_m':distance}
    return found

bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.render.engine='CYCLES'
s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=100
started=time.monotonic();env=build_cleanup('S12');camera=install_camera(s,'S12')
ruin=env['ruin'];roots={'near_wreck':ruin['wrecks'][0],'rear_wreck':ruin['wrecks'][1],**ruin['cleanup_roots']}
records=[]
for frame in [281,299,300,305,306,307,308,311,312,314,318,320,321,322,324,325,326,327,335,338,341,343,366]:
    s.frame_set(frame);bpy.context.view_layer.update();row={'frame':frame,'objects':{}}
    for key,root in roots.items():
        visible=any(o.type=='MESH' and not o.hide_render for o in root.children_recursive)
        item={'root_name':root.name,'visible':visible,'location':list(root.location),'yaw':root.rotation_euler.z}
        if frame in [299,300,305,306,311,318,321,325] and visible:
            points=mesh_points(root);item['world_bounds_m']=bounds(points)
            # Exiting car geometry may legitimately extend behind camera.
            # Project only in front of the near clip plane, and report how
            # many points were clipped rather than producing giant bounds.
            projected=[world_to_camera_view(s,camera,p)for p in points]
            pp=[p for p in projected if p.z>camera.data.clip_start]
            item['vertices_behind_near_clip']=len(projected)-len(pp)
            item['projected_bounds_px']=[min(p.x for p in pp)*1080,(1-max(p.y for p in pp))*1920,
                                         max(p.x for p in pp)*1080,(1-min(p.y for p in pp))*1920]
            if key in {'near_wreck','rear_wreck','engine','cover','lathe','window_equipment'}:
                local=bounds(mesh_points(root,True));lo,hi=map(Vector,local)
                # Construction requests are projected onto the actual mesh.
                # These candidates still require visible hand-contact QA.
                zz=lo.z+(hi.z-lo.z)*(.60 if 'wreck' in key else .52)
                yy=hi.y if 'wreck' in key else lo.y
                cx=(lo.x+hi.x)/2
                item['surface_anchor_candidates']=[nearest(root,root.matrix_world@Vector((cx+dx,yy,zz)))for dx in (-.16,.16)]
        row['objects'][key]=item
    records.append(row)
checks=[]
for name,absent in ruin['cleanup_first_absent'].items():
    for frame,expected in [(absent-1,True),(absent,False)]:
        s.frame_set(frame);bpy.context.view_layer.update()
        actual=any(o.type=='MESH' and not o.hide_render for o in ruin['cleanup_groups'][name])
        checks.append({'group':name,'frame':frame,'expected':expected,'actual':actual,'passed':actual==expected})
        if actual!=expected:raise RuntimeError('Cleanup visibility mismatch: '+str(checks[-1]))
beam_rows=[]
s.frame_set(338);bpy.context.view_layer.update()
for o in s.objects:
    if o.type=='MESH' and 'structural concrete beam' in o.name and not o.hide_render:
        pts=[o.matrix_world@Vector(v)for v in o.bound_box]
        beam_rows.append({'name':o.name,'world_bounds_m':bounds(pts),'top_support_z':max(p.z for p in pts)})
# A cheap independent facade build proves a closed front exists. No second
# expensive rubble build and no render are needed for this structural check.
bpy.ops.wm.read_factory_settings(use_empty=True)
front=build_shell(exterior=True)
facade={'closed_shutter':bpy.data.objects.get('V2 opaque rolling shutter backing')is not None,
        'closed_shutter_root_z':bpy.data.objects['V2 rolling shutter control'].location.z,
        'facade_piers':sum('facade solid pier'in o.name for o in front['objects'])}
out=ROOT/'audit/evidence/r03';out.mkdir(parents=True,exist_ok=True)
data={'status':'NATIVE_GEOMETRY_AND_STATE_INSPECTED_NOT_VISUAL_PASS','rendered':False,
      'build_seconds':time.monotonic()-started,'records':records,'state_checks':checks,
      'beam_supports':beam_rows,'s11_front_facade_geometry':facade,
      'source_hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in
                       [ROOT/'V2/foundation/film_environment.py',ROOT/'V2/foundation/ruin_v3.py',ROOT/'V2/foundation/materials/materials.py']}}
(out/'ENVIRONMENT_GEOMETRY_STATE.json').write_text(json.dumps(data,indent=2)+'\n')
print(json.dumps({'output':str(out/'ENVIRONMENT_GEOMETRY_STATE.json'),'seconds':data['build_seconds'],
                  'visibility_checks':len(checks),'rendered':False,'beam_supports':beam_rows,'facade':facade}),flush=True)
