"""Exact licensed late-front fragment and metric mass inference, without Blender.

The decoder deliberately repeats the native island/central-kidney selections.
It does not alter the asset or infer a fragment from a source-video silhouette.
"""
from pathlib import Path
import hashlib
import json
import struct
import numpy as np
from scipy.spatial.transform import Rotation

ASSET_SHA256 = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
COMPONENT_MASSES_KG = {'Object_12': 10.5, 'Object_22': .9, 'Object_53': .6}


def read_geometry(path):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != ASSET_SHA256:
        raise ValueError('Exact attributed E46 asset required')
    n = struct.unpack_from('<I', raw, 12)[0]
    doc = json.loads(raw[20:20+n]); blob = raw[28+n:]

    def acc(index):
        a = doc['accessors'][index]; v = doc['bufferViews'][a['bufferView']]
        dt = {5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
        cols = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        size = np.dtype(dt).itemsize
        return np.ndarray((a['count'],cols), dtype=dt, buffer=blob,
            offset=v.get('byteOffset',0)+a.get('byteOffset',0),
            strides=(v.get('byteStride',cols*size),size)).copy()

    parts = {}; all_points = []
    def visit(index, parent):
        node = doc['nodes'][index]; transform = np.eye(4)
        if 'matrix' in node:
            transform = np.array(node['matrix']).reshape(4,4).T
        else:
            if 'rotation' in node:
                transform[:3,:3] = Rotation.from_quat(node['rotation']).as_matrix()
            transform[:3,:3] @= np.diag(node.get('scale',[1,1,1]))
            transform[:3,3] = node.get('translation',[0,0,0])
        world = parent @ transform
        if 'mesh' in node:
            pp = []
            for primitive in doc['meshes'][node['mesh']]['primitives']:
                p = acc(primitive['attributes']['POSITION']) @ world[:3,:3].T+world[:3,3]
                p = p[:,[0,2,1]]*[1,-1,1]
                pp.append((p, acc(primitive['indices']).reshape(-1,3).astype(int)))
                all_points.append(p)
            parts[node['name']] = pp
        for child in node.get('children',[]): visit(child,world)
    for index in doc['scenes'][doc.get('scene',0)]['nodes']: visit(index,np.eye(4))
    floor = -np.concatenate(all_points)[:,2].min()
    selected = {}; groups = {}; triangles = []
    for name in COMPONENT_MASSES_KG:
        assert len(parts[name]) == 1
        p, f = parts[name][0]; p[:,2] += floor
        if name == 'Object_12':
            parent = np.arange(len(p))
            def find(i):
                while parent[i] != i:
                    parent[i] = parent[parent[i]]; i = parent[i]
                return i
            for face in f:
                for i in face[1:]: parent[find(int(i))] = find(int(face[0]))
            components = {}
            for i in range(len(p)): components.setdefault(find(i),[]).append(i)
            chosen = set()
            for ids in components.values():
                lo = p[ids].min(0); hi = p[ids].max(0)
                if (len(ids)>300 and lo[0]<-.6 and hi[0]>.6 and lo[1]<-2.1
                        and -1<hi[1]<-.7 and lo[2]>.49 and .85<hi[2]<1.03):
                    chosen.update(ids)
            f = f[np.all(np.isin(f, list(chosen)), axis=1)]
        else:
            c = p[f].mean(1)
            f = f[(np.abs(c[:,0])<.32)&(c[:,1]<-2.04)&(c[:,2]>.5)&(c[:,2]<.75)]
        ids = np.unique(f); lookup = np.full(len(p),-1,int); lookup[ids] = np.arange(len(ids))
        groups[name] = {'points':p[ids], 'faces':lookup[f], 'source_indices':ids}
        selected[name] = p[f]; triangles.append(p[f])
    assert sum(len(v['points']) for v in groups.values()) == 3331
    assert sum(len(v['faces']) for v in groups.values()) == 6105
    tris = np.concatenate(triangles)

    # Each component has one fixed areal mass; these are explicit authored
    # inferences, not measured OEM masses and not optimized parameters.
    pieces = []; total_mass = sum(COMPONENT_MASSES_KG.values())
    for name, t in selected.items():
        area = .5*np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)
        mass = area/area.sum()*COMPONENT_MASSES_KG[name]
        pieces.append((t,mass))
    com = sum((t.mean(1)*mass[:,None]).sum(0) for t,mass in pieces)/total_mass
    inertia = np.zeros((3,3))
    for t,mass in pieces:
        q = t-com; summ = q.sum(1)
        moment2 = (np.einsum('nij,nik->njk',q,q)+np.einsum('ni,nj->nij',summ,summ))/12.
        inertia += np.sum(mass[:,None,None]*(np.trace(moment2,axis1=1,axis2=2)[:,None,None]
                                *np.eye(3)-moment2),axis=0)
    vertices = np.concatenate([v['points'] for v in groups.values()])
    body = groups['Object_12']
    # Exact-position welding is diagnostic adjacency only. UV/normal seam
    # duplicates are not silhouette edges; original native vertices stay intact.
    welded, inverse = np.unique(body['points'],axis=0,return_inverse=True)
    face = inverse[body['faces']]
    # Actual topological boundary includes the rear recess and vent opening;
    # no convex hull fills either opening for the fit or later occupancy QA.
    edges, counts = np.unique(np.sort(np.concatenate((face[:,[0,1]],face[:,[1,2]],face[:,[2,0]])),axis=1),
                             axis=0,return_counts=True)
    boundary = welded[edges[counts==1]]
    pins = {}
    for name,index in [('rear_left',1267),('rear_right',1309),('front_left',1243),('front_right',1109)]:
        pins[name] = body['points'][np.where(body['source_indices']==index)[0][0]]
    pins['vent_positive_cap'] = np.array([.258,-1.184,.923])
    for name,sign in [('kidney_negative',-1),('kidney_positive',1)]:
        p = groups['Object_53']['points']; p = p[p[:,0]*sign>0]
        pins[name] = p.mean(0)
    area = .5*np.linalg.norm(np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]),axis=1)
    targets = (np.arange(24)+.5)*area.sum()/24
    quadrature = tris.mean(1)[np.searchsorted(np.cumsum(area),targets)]-com
    return {'groups':groups, 'triangles':tris, 'vertices':vertices, 'body_boundary':boundary,
        'pins':pins, 'com':com, 'mass_kg':total_mass, 'inertia':inertia,
        'area_m2':float(area.sum()), 'aero_quadrature':quadrature,
        'radius_m':float(np.max(np.linalg.norm(vertices-com,axis=1))),
        'floor_translation_m':float(floor), 'component_masses_kg':COMPONENT_MASSES_KG}
