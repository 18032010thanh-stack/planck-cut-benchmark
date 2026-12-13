"""Decode and project the locked Tevy phone numerically; never invoke Blender."""
from pathlib import Path
import ast
import hashlib
import numpy as np
from scipy.spatial import ConvexHull
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from native_s24_asset_projection import GLB

DECODED_SHA256 = '54a0c37ebd4d6a80d125425afdaa3baf26a4d0c7d8843507ca6b1e241a67f8fe'


def native_geometry(path):
    path = Path(path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != DECODED_SHA256:
        raise ValueError('Unexpected decoded Tevy geometry hash')
    asset = GLB(path); result = {}
    for node in asset.g['nodes']:
        if 'mesh' not in node:
            if any(key in node for key in ('matrix', 'translation', 'rotation', 'scale')):
                raise ValueError('Unexpected transformed Tevy root')
            continue
        if any(key in node for key in ('matrix', 'rotation', 'children')):
            raise ValueError('Unexpected native Tevy hierarchy')
        primitives = asset.g['meshes'][node['mesh']]['primitives']
        if len(primitives) != 1: raise ValueError('Unexpected split native phone primitive')
        primitive = primitives[0]
        v = asset.acc(primitive['attributes']['POSITION']).astype(float)
        v = v*np.array(node.get('scale', (1.,)*3))+node.get('translation', (0.,)*3)
        v = v[:, [0, 2, 1]]*np.array((1., -1., 1.))
        tri = asset.acc(primitive['indices']).reshape(-1, 3)
        result[node['name']] = {'vertices': v, 'triangles': tri}
    body = result['body']; vertices = body['vertices']; tri = body['triangles']
    source_file = Path(__file__).resolve().parents[1]/'video01/remaining_hand_props.py'
    tree = ast.parse(source_file.read_text())
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == '_adapt_phone_body')
    groups = ast.literal_eval(next(n.value for n in fn.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'groups' for t in n.targets)))
    edges = np.concatenate((tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]))
    graph = coo_matrix((np.ones(len(edges)), (edges[:, 0], edges[:, 1])), shape=(len(vertices),)*2)
    _, labels = connected_components(graph, directed=False)
    before = vertices.copy(); optical_counts = {name: 0 for name in groups}
    for label in np.unique(labels):
        ids = np.flatnonzero(labels == label); points = before[ids]
        low, high = points.min(0), points.max(0)
        if low[1] <= .00475: continue
        centre = (low+high)/2
        name = min(groups, key=lambda key: (centre[0]-groups[key][0][0])**2+(centre[2]-groups[key][0][1])**2)
        old, new = groups[name]
        if np.linalg.norm(centre[[0, 2]]-old) > .003:
            raise ValueError('Native rear optical island did not match the shared builder')
        vertices[ids] += np.array((new[0]-old[0], 0., new[1]-old[1]))
        optical_counts[name] += len(ids)
    if not all(optical_counts.values()): raise ValueError('Native optical island missing')
    edge_error = max(float(np.max(np.abs((vertices[tri[:, a]]-vertices[tri[:, 0]])-(before[tri[:, a]]-before[tri[:, 0]])))) for a in (1, 2))
    if edge_error > 1e-10: raise ValueError('Shared phone adaptation changed triangle edges')
    for row in result.values():
        row['vertices'] = (row['vertices']-np.array((0., 0., .075)))*(4/3)
    result['adaptation'] = {'whole_optical_vertices': optical_counts, 'max_triangle_edge_change_m': edge_error,
                            'metric_applied_once': 4/3, 'source_builder_sha256': hashlib.sha256(source_file.read_bytes()).hexdigest()}
    return result


def project_world(points, frame, candidate):
    from video01.photo_return_refinement import basis, LENS_MM
    state = candidate.phone_pose(frame)
    p = np.asarray(points)@np.array(state['rotation']).T+state['position']
    origin, right, up, forward = map(np.array, basis(frame))
    delta = p-origin; depth = delta@forward; q = 1920*LENS_MM/36
    pixels = np.c_[540+q*(delta@right)/depth, 960-q*(delta@up)/depth]
    return p, pixels, depth


def contour_residual(projected, observations):
    hull = projected[ConvexHull(projected).vertices]
    a, b = hull, np.roll(hull, -1, axis=0); edge = b-a
    diff = np.asarray(observations)[:, None, :]-a[None, :, :]
    t = np.clip(np.sum(diff*edge[None, :, :], axis=2)/np.sum(edge*edge, axis=1)[None, :], 0., 1.)
    delta = diff-t[:, :, None]*edge[None, :, :]
    index = np.linalg.norm(delta, axis=2).argmin(1)
    return delta[np.arange(len(delta)), index], hull
