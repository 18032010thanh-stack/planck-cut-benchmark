"""Pure scalar R03/R12 dirty-material audit; never a renderer or image fit.

The noise implementation is inherited from the project's R02 audit_masks.py.
That audit follows pinned Blender 4.3.2 Cycles noise.h/fractal_noise.h/hash.h
(Blender Foundation/Sony Pictures Imageworks, BSD-3-Clause and Apache-2.0).
NumPy float64 approximates native float32: these are area-weighted diagnostic
statistics, not a native-image equality proof or visual acceptance score.
"""
from pathlib import Path
import ast
import hashlib
import importlib.util
import json
import math
import struct
from functools import lru_cache
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
ASSET = ROOT/'car_references/assets/road-bmw-m3-e46.glb'
ASSET_SHA = '8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'


def _rot(x, k):
    return (x << np.uint32(k)) | (x >> np.uint32(32-k))


def _hash3(x, y, z):
    a = np.uint32(0xdeadbeef+25)+x.astype(np.uint32)
    b = np.uint32(0xdeadbeef+25)+y.astype(np.uint32)
    c = np.uint32(0xdeadbeef+25)+z.astype(np.uint32)
    c ^= b; c -= _rot(b,14); a ^= c; a -= _rot(c,11)
    b ^= a; b -= _rot(a,25); c ^= b; c -= _rot(b,16)
    a ^= c; a -= _rot(c,4); b ^= a; b -= _rot(a,14)
    c ^= b; c -= _rot(b,24)
    return c


def snoise3(points):
    points = np.fmod(np.asarray(points, float), 100000.)
    integer = np.floor(points).astype(np.int64)
    fraction = points-integer
    f = fraction**3*(fraction*(fraction*6-15)+10)
    result = np.zeros(len(points))
    for z in (0,1):
        for y in (0,1):
            for x in (0,1):
                h = _hash3(integer[:,0]+x,integer[:,1]+y,integer[:,2]+z)&15
                q = fraction-[x,y,z]
                u = np.where(h<8,q[:,0],q[:,1])
                v = np.where(h<4,q[:,1],np.where((h==12)|(h==14),q[:,0],q[:,2]))
                gradient = np.where(h&1,-u,u)+np.where(h&2,-v,v)
                weight = np.prod(np.where(np.array([x,y,z]),f,1-f),axis=1)
                result += gradient*weight
    return result*.9820


def noise(points, frequencies, detail=2., roughness=.68):
    points = np.asarray(points)*frequencies
    amplitude, normalizer, scale = 1.,0.,1.
    total = np.zeros(len(points))
    for _ in range(int(detail)+1):
        total += snoise3(points*scale)*amplitude
        normalizer += amplitude
        amplitude *= roughness
        scale *= 2
    base = .5*total/normalizer+.5
    if detail%1:
        extended = .5*(total+snoise3(points*scale)*amplitude)/(normalizer+amplitude)+.5
        base += (extended-base)*(detail%1)
    return base


def remap(value, low, high, start=0., end=1.):
    t = np.clip((value-low)/(high-low),0,1)
    return start+(end-start)*t*t*(3-2*t)


def read_glb():
    data=ASSET.read_bytes()
    if hashlib.sha256(data).hexdigest()!=ASSET_SHA:
        raise ValueError('Changed licensed E46 source')
    size=struct.unpack_from('<I',data,12)[0]
    gltf=json.loads(data[20:20+size]); binary=data[28+size:]
    def accessor(index):
        a=gltf['accessors'][index]; v=gltf['bufferViews'][a['bufferView']]
        dtype=np.dtype({5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']])
        width={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        q=np.ndarray((a['count'],width),dtype=dtype,buffer=binary,
            offset=v.get('byteOffset',0)+a.get('byteOffset',0),
            strides=(v.get('byteStride',width*dtype.itemsize),dtype.itemsize)).astype(float)
        if a.get('normalized'):
            q=np.maximum(q/np.iinfo(dtype).max,-1) if dtype.kind=='i' else q/np.iinfo(dtype).max
        return q
    def load(index):
        primitive=gltf['meshes'][index]['primitives'][0]
        points=accessor(primitive['attributes']['POSITION'])[:,[0,2,1]]*[1,-1,1]
        normals=accessor(primitive['attributes']['NORMAL'])[:,[0,2,1]]*[1,-1,1]
        faces=accessor(primitive['indices']).astype(int).reshape(-1,3)
        return points,normals,faces
    return gltf,load


def components(points, faces):
    parent=np.arange(len(points))
    def find(a):
        while parent[a]!=a:
            parent[a]=parent[parent[a]];a=parent[a]
        return a
    for face in faces:
        for v in face[1:]: parent[find(int(v))]=find(int(face[0]))
    groups={}
    for i in range(len(points)):groups.setdefault(find(i),[]).append(i)
    result=[]
    for ids in groups.values():
        selected=np.where(np.isin(faces[:,0],ids))[0]
        result.append({'indices':ids,'faces':selected.tolist(),
                       'lo':points[ids].min(0),'hi':points[ids].max(0)})
    return result


def dirty_function():
    source=ROOT/'car_references/video01/vehicle.py'
    tree=ast.parse(source.read_text())
    node=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='_dirty_panel_position')
    scope={'math':math}
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(source),'exec'),scope)
    return scope['_dirty_panel_position']


def body_samples(count=24000):
    gltf,load=read_glb(); points,normals,faces=load(4)
    move=dirty_function(); regions={}; selections={}
    for row in components(points,faces):
        ids,lo,hi=row['indices'],row['lo'],row['hi']
        hood=len(ids)>300 and lo[0]<-.6 and hi[0]>.6 and lo[1]<-2.1 and -1<hi[1]<-.7 and lo[2]>.49 and .85<hi[2]<1.02
        bumper=len(ids)>300 and lo[1]<-2.15 and hi[1]<-1.7 and hi[2]<.56
        door=len(ids) in (161,182) and .74<abs((lo[0]+hi[0])/2)<.9 and hi[1]>.4 and lo[1]<-.8
        roof=lo[2]>1.27 and hi[2]>1.35 and lo[0]<-.48 and hi[0]>.48
        if hood or bumper:
            panel='hood' if hood else 'bumper'
            points[ids]=np.array([move(p,panel) for p in points[ids]])
            selections[panel]={'vertices':len(ids),'faces':len(row['faces']),
                'vertex_indices_sha256':hashlib.sha256(np.array(ids,dtype='<i4').tobytes()).hexdigest(),
                'face_indices_sha256':hashlib.sha256(np.array(row['faces'],dtype='<i4').tobytes()).hexdigest(),
                'source_bounds_m':[lo.tolist(),hi.tolist()]}
        if hood or bumper or door or roof:
            name='hood' if hood else 'bumper' if bumper else ('plus_x_door' if lo[0]>0 else 'minus_x_door') if door else 'roof'
            regions[name]=row['faces']
    rng=np.random.default_rng(20261214); samples={}
    for name,ids in regions.items():
        tri=points[faces[ids]]
        area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)/2
        index=rng.choice(len(tri),count,p=area/area.sum())
        a=np.sqrt(rng.random(count));b=rng.random(count)
        samples[name]=(1-a)[:,None]*tri[index,0]+(a*(1-b))[:,None]*tri[index,1]+(a*b)[:,None]*tri[index,2]
    return samples,selections


@lru_cache(maxsize=1)
def parameters():
    path=ROOT/'car_references/video01/dirty_paint_refinement.py'
    spec=importlib.util.spec_from_file_location('dirty_r03_constants',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.PARAMETERS


@lru_cache(maxsize=1)
def candidate_parameters():
    path=ROOT/'car_references/video01/dirty_state_material_refinement.py'
    spec=importlib.util.spec_from_file_location('dirty_r12_constants',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.PARAMETERS


def fields(points, candidate=False, incidence=1.):
    p=points; cfg=candidate_parameters()
    lower=remap(p[:,2],.24,.89,1,0); side=remap(abs(p[:,0]),.66,.78)
    population=remap(noise(p,(5.5,)*3,2.5),*(cfg['population_remap'] if candidate else (.42,.66)))
    broad=noise(p,(2.4,1.4,2.4));red_t=remap(broad,.22,.78)
    red=(1-red_t)[:,None]*[.28,.0045,.004]+red_t[:,None]*[.49,.014,.008]
    hood=remap(np.linalg.norm((p-[0,-1.43,.93])*[1.35,1.35,5],axis=1),.20,1.12,1,0)
    dust=(.018+.04*hood+.055*lower)*remap(noise(p,(64,)*3),.25,.75,.72,1)
    cluster=noise(p,(28,)*3,2.5);fine=noise(p,(135,)*3)
    fragments=remap(.38*cluster+.62*fine+.055*lower,*(cfg['fragments_thresholds'] if candidate else (.565,.615)),0,.96)*population*(cfg['fragments_multiplier'] if candidate else .72)
    scuff_a=remap(noise(p,(115,14,155)),*(cfg['lengthwise_scuff_thresholds'] if candidate else (.59,.65)),0,.78)
    angle=math.radians(32);rot=p.copy()
    rot[:,0]=p[:,0]*math.cos(angle)-p[:,1]*math.sin(angle);rot[:,1]=p[:,0]*math.sin(angle)+p[:,1]*math.cos(angle)
    scuff_b=remap(noise(rot,(185,34,155)),*(cfg['cross_scuff_thresholds'] if candidate else (.61,.67)),0,.60)
    wear=np.maximum(fragments,np.maximum(scuff_a,scuff_b)*population)
    runoff=remap(noise(p,(65,42,2.6)),.59,.65,0,.90)*side*(.85+.15*lower)
    grime=lower*remap(population,0,1,.22,.60)
    def region(key,edge_scale=1.):
        contour=parameters()['regional_boundaries_xy_m'][key]
        signed=np.full(len(p),np.inf)
        for a,b in zip(contour,contour[1:]+contour[:1]):
            ex,ey=b[0]-a[0],b[1]-a[1]; length=math.hypot(ex,ey)
            signed=np.minimum(signed,(p[:,1]-a[1])*ex/length-(p[:,0]-a[0])*ey/length)
        jitter=(noise(p,(32,21,12))-.5)*.032*edge_scale
        return remap(signed+jitter,-.006,.009)
    core=region('pale_core')*remap(p[:,2],.78,.86)
    core*=1-region('red_break_at_core_front',.70)*.94
    long_grain=noise(p,(62,9,125),2.5)
    core*=.90*(1-remap(long_grain,.565,.655,0,.55))
    core*=1 if candidate else incidence
    gray_streak=remap(long_grain,.47,.64,0,cfg['core_gray_mix_maximum'] if candidate else .78)
    primer=np.array(cfg['gray_primer_colour_linear'][:3] if candidate else [.16,.16,.145])
    core_colour=(1-gray_streak)[:,None]*[.48,.43,.35]+gray_streak[:,None]*primer
    gray=region('gray_scraped_near_band')*remap(p[:,2],.72,.80)*remap(long_grain,.37,.65,.18,.92)
    def mix(f,a,b):return (1-f)[:,None]*a+f[:,None]*np.asarray(b)
    colour=mix(dust,red,[.39,.335,.255])
    pre_grime=colour.copy()
    if candidate:colour=mix(grime,colour,[.13,.105,.07])
    post_grime=colour.copy()
    colour=mix(runoff,colour,[.46,.39,.28])
    colour=mix(wear,colour,cfg['wear_colour_linear'][:3] if candidate else [.38,.34,.27])
    if not candidate:
        pre_grime=colour.copy()
        colour=mix(grime,colour,[.13,.105,.07])
        post_grime=colour.copy()
    colour=mix(core,colour,core_colour)
    colour=mix(gray,colour,primer)
    return {'dust':dust,'wear':wear,'runoff':runoff,'grime':grime,'hood_core':core,
            'gray_band':gray,'population':population,'linear_luminance':colour@[.2126,.7152,.0722],
            'pre_grime_linear_luminance':pre_grime@[.2126,.7152,.0722],
            'post_grime_linear_luminance':post_grime@[.2126,.7152,.0722],
            'core_material_linear_luminance':core_colour@[.2126,.7152,.0722],
            'neutral_chroma_ratio':(colour.max(1)-colour.min(1))/np.maximum(colour.max(1),1e-9)}


def stats(values):
    return {name:{'mean':float(v.mean()),'p10_p50_p90':np.percentile(v,[10,50,90]).tolist(),
        'fraction_above_0p2':float((v>.2).mean()),'fraction_above_0p5':float((v>.5).mean())}
        for name,v in values.items()}


def main():
    samples,selections=body_samples()
    result={'schema':'V01_R12_DIRTY_MATERIAL_SCALAR_AUDIT','status':'NUMERIC_CANDIDATE_ONLY_NATIVE_VISUAL_PENDING',
        'asset_sha256':ASSET_SHA,'source_module_sha256':hashlib.sha256((ROOT/'car_references/video01/dirty_paint_refinement.py').read_bytes()).hexdigest(),
        'candidate_module_sha256':hashlib.sha256((ROOT/'car_references/video01/dirty_state_material_refinement.py').read_bytes()).hexdigest(),
        'candidate_parameters':candidate_parameters(),
        'area_samples_per_panel':24000,'seed':20261214,'selected_native_panels':selections,
        'limits':['No lighting, BSDF or rendering computed. Linear luminance is material Base Color only.',
                  'Current hood incidence set to1 is its maximum; actual low-angle R03 masks can be up to78% weaker.',
                  'Native Blender float32 field values remain subject to canary validation.'],
        'rows':{name:{'r03':stats(fields(p)), 'r12_candidate':stats(fields(p,True))} for name,p in samples.items()}}
    target=Path(__file__).with_name('DIRTY_MATERIAL_FIELD_STATISTICS.json')
    target.write_text(json.dumps(result,indent=2)+'\n')
    for name,row in result['rows'].items():
        print(name,{rev:{k:round(row[rev][k]['mean'],5) for k in ('wear','grime','linear_luminance')} for rev in row})


if __name__=='__main__':main()
