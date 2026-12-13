"""Independent pure numeric native-tread/history audit; no Blender execution."""
from pathlib import Path
import argparse
import ast
import hashlib
import importlib.util
import json
import math
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
MODULE=ROOT/'car_references/video01/departure_contact_history.py'


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module);return module


def legacy_callback():
    namespace={'math':math}
    for path,names,constants in (
        (ROOT/'car_references/video01/location_city.py',{'sample_street_motion','sampled_path_distance'},set()),
        (ROOT/'car_references/video01/environment.py',{'_clamp','_departure_pose'},{'DEPARTURE_POSE_KEYS'})):
        tree=ast.parse(path.read_text());nodes=[]
        for node in tree.body:
            if isinstance(node,ast.FunctionDef)and node.name in names:nodes.append(node)
            elif isinstance(node,ast.Assign)and any(isinstance(t,ast.Name)and t.id in constants for t in node.targets):nodes.append(node)
        # Only these selected pure functions/literal keys are compiled. No
        # fake bpy module or local environment/Blender import is involved.
        exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),namespace)
    return lambda frame:namespace['_departure_pose']((frame-500)/33.)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args()
    M=load('contact_history',MODULE);native=load('e46_native_source',ROOT/'car_references/qa/audit_v01_s02_physical_numeric.py')
    pose=legacy_callback();parts,radii=native.native_parts();tread={}
    for wheel,spec in M.REAR.items():
        points=np.concatenate([r['vertices']for r in parts if r['wheel']==wheel and r['material']=='tire-low'])
        pivot=np.array(spec['pivot']);radial=np.linalg.norm((points-pivot)[:,1:],axis=1)
        band=points[radial>=radii[wheel]-.001]
        xmin,xmax=float(band[:,0].min()),float(band[:,0].max())
        tread[wheel]={'native_axial_band_m':[xmin,xmax],'native_width_m':xmax-xmin,
                      'native_axial_midpoint_m':(xmin+xmax)/2,'native_radius_m':radii[wheel],
                      'configured_contact_x_error_m':abs((xmin+xmax)/2-spec['contact_x']),
                      'configured_width_error_m':abs(xmax-xmin-spec['tread_width'])}
        assert tread[wheel]['configured_contact_x_error_m']<1.e-6
        assert tread[wheel]['configured_width_error_m']<1.e-6
    previous=None;prefix={'vertex_max_error_m':0.,'uv_max_error':0.,'face_prefix_changes':0};rows=[]
    triangle_z=[];normals=[]
    for frame in range(500,534):
        geometry=M.deposit_geometry(frame,pose);record={'frame':frame,'wheels':{}}
        for wheel,row in geometry.items():
            vertices=np.array(row['vertices']);uvs=np.array(row['uvs']);faces=np.array(row['faces'],dtype=int)
            if previous:
                old=previous[wheel];count=len(old['vertices'])
                prefix['vertex_max_error_m']=max(prefix['vertex_max_error_m'],float(np.max(abs(vertices[:count]-old['vertices']))))
                prefix['uv_max_error']=max(prefix['uv_max_error'],float(np.max(abs(uvs[:count]-old['uvs']))))
                prefix['face_prefix_changes']+=int(row['faces'][:len(old['faces'])]!=old['faces'])
            if len(faces):
                cross=np.cross(vertices[faces[:,1]]-vertices[faces[:,0]],vertices[faces[:,2]]-vertices[faces[:,0]])
                triangle_z.extend(cross[:,2].tolist());normals.extend((cross[:,2]/np.maximum(np.linalg.norm(cross,axis=1),1.e-12)).tolist())
            record['wheels'][wheel]={'distance_m':row['distance_m'],'sample_count':len(row['samples']),
                'slip_degrees_at_frame':math.degrees(row['samples'][-1]['slip_angle_rad']),
                'longitudinal_speed_m_per_s':row['samples'][-1]['longitudinal_speed_m_per_s'],
                'lateral_speed_m_per_s':row['samples'][-1]['lateral_speed_m_per_s'],
                'width_m_range':[min(s['swept_width_m']for s in row['samples']),max(s['swept_width_m']for s in row['samples'])]}
        rows.append(record);previous=geometry
    assert all(v==0 for v in prefix.values());assert min(triangle_z)>0
    # Independent fine-step integral bounds the 1/8-frame chord-length error.
    arc_errors={}
    for wheel in M.REAR:
        fine=np.array([M.rear_contact(f,wheel,pose)for f in np.linspace(500,533,33*64+1)])
        distance=float(np.linalg.norm(np.diff(fine,axis=0),axis=1).sum())
        arc_errors[wheel]={'fine_step_frames':1/64,'fine_distance_m':distance,
                           'fixed_lattice_distance_error_m':abs(distance-previous[wheel]['distance_m'])}
    # Same already-deposited world-time witnesses in the old 18-point,
    # current-span-normalized construction. Report path interpolation drift
    # separately from texture-coordinate drift; mesh indices are not treated
    # as physical material particles.
    legacy_rows=[]
    def old_samples(frame,x):
        times=np.linspace(500,frame,18);points=[]
        for t in times:
            position,yaw,_=pose(t);c,s=math.cos(yaw),math.sin(yaw)
            points.append((position[0]+c*x-s*1.25,position[1]+s*x+c*1.25,.008))
        points=np.array(points);arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
        return times,points,arc/max(arc[-1],1.e-9)
    for wheel,x in (('rear_left',.74),('rear_right',-.74)):
        for witness in (504.,508.,512.):
            values=[]
            for frame in (515,522,530,533):
                times,points,uv=old_samples(frame,x)
                index=min(np.searchsorted(times,witness,side='right')-1,16)
                u=(witness-times[index])/(times[index+1]-times[index])
                values.append({'current_frame':frame,'world_m':((1-u)*points[index]+u*points[index+1]).tolist(),
                               'normalized_v':float((1-u)*uv[index]+u*uv[index+1])})
            positions=np.array([v['world_m']for v in values]);uvs=[v['normalized_v']for v in values]
            legacy_rows.append({'wheel':wheel,'witness_birth_frame':witness,'samples':values,
                                'maximum_world_reapproximation_drift_m':float(max(np.linalg.norm(a-b)for a in positions for b in positions)),
                                'normalized_uv_change':max(uvs)-min(uvs)})
    report={'schema':'V01_R12_S23_CONTACT_HISTORY_PURE_NUMERIC','status':'CANDIDATE_ONLY_NO_NATIVE_OR_VISUAL_PASS',
            'module_sha256':hashlib.sha256(MODULE.read_bytes()).hexdigest(),'source_asset_sha256':M.E46_SHA256,
            'reference_sha256':M.REFERENCE_SHA256,'callback':'Inherited S23 path, unchanged by this candidate',
            'native_tread_measurements':tread,'complete_history_prefix_invariance':prefix,
            'minimum_triangle_normal_z':min(normals),'arc_length_check':arc_errors,
            'legacy_reapproximation_and_texture_drift':legacy_rows,'frame_rows':rows,
            'preserved':['Car path and dimensions','Intentional tyre slip','Wheel spin','Camera','Smoke','Daylight','Curb and asphalt material','S19–22'],
            'requires_GitHub':['Original tire-low native mesh guard','Rear pivot/radius and root callback equivalence','Native road BVH contact for every history sample',
                               'No existing object changed','Actual F508/F515/F522/F530 images','Full F500–533 24FPS motion comparison'],
            'limitations':['The80mm loaded tyre footprint length is a physical inference, not a recovered author value.',
                           'The unchanged legacy motion has large intentional drift plus possible pose errors; this audit does not approve its kinematics.',
                           'Alpha, road darkness and overlapping drift tracks need native image QA; numeric persistence is not a visual similarity score.',
                           'No local Blender execution/render was used.']}
    Path(args.output).write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'output':args.output,'native_tread_measurements':tread,'prefix_invariance':prefix,
                     'minimum_triangle_normal_z':min(normals),'arc_length_check':arc_errors,
                     'legacy_max_world_drift_m':max(r['maximum_world_reapproximation_drift_m']for r in legacy_rows),
                     'legacy_max_normalized_uv_change':max(r['normalized_uv_change']for r in legacy_rows)},indent=2))


if __name__=='__main__':main()
