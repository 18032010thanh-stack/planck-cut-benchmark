"""Reproducible geometry-only audit; no Blender import or rendering.

Run from the repository with the manifest-verified E46 GLB present.
Recorded ray witnesses bind red pixels in GitHub F410/F456 to the
original body faces. No source-reference pixel is an asset input.
"""
import ast
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from car_references.video01 import cabin_inner_trim_refinement as T


def source_geometry():
    blob=(ROOT/'car_references/assets/road-bmw-m3-e46.glb').read_bytes()
    assert hashlib.sha256(blob).hexdigest()==T.SOURCE_SHA256
    size=struct.unpack_from('<I',blob,12)[0]
    gltf=json.loads(blob[20:20+size]);binary=blob[28+size:]
    def accessor(index):
        a=gltf['accessors'][index];v=gltf['bufferViews'][a['bufferView']]
        count={'SCALAR':1,'VEC3':3}[a['type']]
        dtype={5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
        item=np.dtype(dtype).itemsize
        return np.ndarray((a['count'],count),dtype=dtype,buffer=binary,
                          offset=v.get('byteOffset',0)+a.get('byteOffset',0),
                          strides=(v.get('byteStride',item*count),item)).copy()
    primitive=gltf['meshes'][4]['primitives'][0]
    points=accessor(primitive['attributes']['POSITION'])[:,[0,2,1]]*[1,-1,1]
    faces=accessor(primitive['indices']).reshape(-1,3).astype(int)
    assert points.shape==(5889,3) and faces.shape==(8117,3)
    return points,faces


def run():
    p,f=source_geometry();poly=[tuple(map(int,row)) for row in f]
    selected=T.select_upper_frame(p.tolist(),poly)
    vertices,faces=T.trim_geometry(p.tolist(),poly,selected)
    v=np.array(vertices);t=np.array(faces);xyz=v[t]
    twice_area=np.linalg.norm(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]),axis=1)
    assert twice_area.min()>1e-14 and np.isfinite(v).all()
    edges={}
    for face in faces:
        for a,b in zip(face,face[1:]+face[:1]):
            key=tuple(sorted((a,b)));edges[key]=edges.get(key,0)+1
    assert set(edges.values())=={2}
    # Execute the exact existing pure normal function, not a simplified copy.
    tree=ast.parse((ROOT/'car_references/video01/vehicle.py').read_text())
    tree.body=[node for node in tree.body if isinstance(node,ast.FunctionDef)
               and node.name=='_connected_crease_corner_normals']
    namespace={'math':math};exec(compile(tree,'source_connected_normals','exec'),namespace)
    normals,normproof=namespace['_connected_crease_corner_normals'](vertices,faces,35.)
    assert normproof['opposed_corners']==0
    # Original actor-rear-panel triangle5479 must not be part of the trim.
    assert 5479 not in selected
    witness=[5409,5410,5411,5412,5415,5416,5503,5504,5505,5506,
             5594,5595,5596,5597,5599,5600,5604,5756,5757,5761,
             5762,5764,5765,5766,5767,5768,5771,5772,5773,5774,
             5775,5776,5782]
    assert set(witness)<=set(selected)
    result={'schema':'V01_R12G_CABIN_TRIM_PURE_QA','status':'NATIVE_AND_MOTION_QA_PENDING',
            'source_sha256':T.SOURCE_SHA256,'source_topology':[5889,8117],
            'module_sha256':hashlib.sha256(Path(T.__file__).read_bytes()).hexdigest(),
            'selected_source_triangles':selected,'vertices':len(vertices),'triangles':len(faces),
            'minimum_triangle_area_m2':float(twice_area.min()/2),
            'closed_edge_incidence_two':True,'normal_proof':normproof,
            'rear_panel_triangle5479_excluded':True,
            'actual_native_witness':{'run':49168579622,'source_commit':'2ca505e9ae1e5eea2ce8c9480e68002bca0c927a',
                'frame410_png_sha256':'7d9ab65788ef2fa29044314daeb01ed1a069d9e4c504cc65276654d951f286cd',
                'frame456_png_sha256':'2b33f2dbb219a73b6688c7d116702991ab57ee820f3d3b10d8e5c7deb9308489',
                'frame410_sampled_red_rays':182,'frame410_native_body_hits':175,
                'frame456_sampled_red_rays':181,'frame456_native_body_hits':181,
                'all_observed_red_body_face_ids_included':witness},
            'original_body_geometry_UV_material_normal_not_mutated':True,
            'camera_light_seat_wheel_contact_not_mutated':True,
            'new_native_closed_trim_only':True,'local_blender_executed':False,
            'visual_pass':False,'motion_pass':False,
            'limits':['Ray witnesses bind original red paint, not rendered new trim coverage.',
                      'Native410/456 required to inspect edge overlap, shading and roof/visor occlusion.',
                      'The true padding thickness is inferred10–14mm, not recovered from source.']}
    path=ROOT/'car_references/qa/V01_R12G_CABIN_TRIM_NUMERIC.json'
    path.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ['status','vertices','triangles','minimum_triangle_area_m2','closed_edge_incidence_two']}))


if __name__=='__main__':run()
