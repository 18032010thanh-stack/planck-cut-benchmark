"""Read-only R06 cabin glass incidence proof from licensed source triangles.

No Blender invocation or synthetic image is produced. Native rays are traced
only to identify the material root cause already visible in actual R06 frames.
"""
import hashlib
import json
import math
from pathlib import Path
import numpy as np
from fit_v01_s24_debris_numeric import source_meshes

BASE=Path(__file__).resolve().parents[1]
PRIMARY_URL='https://raw.githubusercontent.com/blender/blender/v4.3.2/intern/cycles/kernel/svm/fresnel.h'


def ray(location,target,lens,pixel):
    loc=np.array(location,float);forward=np.array(target,float)-loc;forward/=np.linalg.norm(forward)
    right=np.cross(forward,[0,0,1]);right/=np.linalg.norm(right);up=np.cross(right,forward)
    direction=forward+(pixel[0]-540)/(1920*lens/36)*right-(pixel[1]-960)/(1920*lens/36)*up
    return loc,direction/np.linalg.norm(direction)


def trace_source(meshes,loc,direction):
    hits=[]
    for name,(vertices,faces) in meshes.items():
        p=vertices[faces];e1=p[:,1]-p[:,0];e2=p[:,2]-p[:,0]
        h=np.cross(direction,e2);a=(e1*h).sum(1);safe=np.abs(a)>1e-10
        inv=np.zeros_like(a);inv[safe]=1/a[safe]
        delta=loc-p[:,0];u=inv*(delta*h).sum(1);q=np.cross(delta,e1)
        v=inv*(direction*q).sum(1);distance=inv*(e2*q).sum(1)
        mask=safe&(u>=0)&(v>=0)&(u+v<=1)&(distance>.006)
        for i in np.flatnonzero(mask):
            position=loc+distance[i]*direction;normal=np.cross(e1[i],e2[i]);normal/=np.linalg.norm(normal)
            hits.append((float(distance[i]),name,int(i),position,float(np.dot(normal,direction))))
    return min(hits,key=lambda h:h[0])


def dielectric_reflectance(cosine,eta):
    # eta is n_transmitted/n_incident. Native Fresnel reverses it for a backface.
    c=abs(float(cosine));sin2=(1-c*c)/(eta*eta)
    if sin2>=1:return 1.
    transmitted=math.sqrt(1-sin2)
    rs=(c-eta*transmitted)/(c+eta*transmitted)
    rp=(eta*c-transmitted)/(eta*c+transmitted)
    return .5*(rs*rs+rp*rp)


def main():
    meshes,digest=source_meshes();rows=[]
    cases=[(410,[-.48,-.5,1.09],[.36,-.23,1.0],24,
            [(800,80),(900,200),(700,300),(900,500)]),
           (466,[-.35,-.2,.85],[2.1,-.2,1.48],28,[(900,150),(900,450)])]
    for frame,location,target,lens,pixels in cases:
        for pixel in pixels:
            origin,direction=ray(location,target,lens,pixel)
            distance,name,index,position,cosine=trace_source(meshes,origin,direction)
            assert name=='Object_129' and cosine>0
            # All these windscreen hits are ahead of the added front header
            # and roof lining (header begins Y=-.270; roof starts Y=-.2605).
            assert position[1]<-.270
            rows.append({'frame':frame,'native_pixel':list(pixel),'source_mesh':name,
                'source_triangle':index,'distance_m':distance,'world_hit':position.tolist(),
                'geometric_backfacing':True,'absolute_geometric_incidence_cosine':cosine,
                'uncorrected_backface_effective_ior_ratio':1/1.45,
                'uncorrected_reflectance':dielectric_reflectance(cosine,1/1.45),
                'symmetric_sheet_effective_ior_ratio':1.45,
                'symmetric_sheet_reflectance':dielectric_reflectance(cosine,1.45)})
    out={
        'status':'NUMERIC_MATERIAL_ROOT_CAUSE; NATIVE_FIX_REQUIRES_GITHUB_QA',
        'source_asset_sha256':digest,
        'actual_render_evidence':'R06 frame410/frame466 and R06_CABIN_VAN_COMPARISON.jpg',
        'primary_source':{'url':PRIMARY_URL,'version':'Blender4.3.2',
            'function':'svm_node_fresnel','behavior':'SD_BACKFACING inverts the supplied IOR before dielectric Fresnel evaluation'},
        'current_material':'vehicle._thin_glass: transparent sheet mixed with metallic reflection, Fresnel IOR1.45',
        'root_cause':'Air-in-cabin backface rays are wrongly evaluated as glass-to-air exit rays for a single thin sheet, causing total internal reflection.',
        'glass_to_air_critical_cosine':math.sqrt(1-1/(1.45*1.45)),
        'bounded_fix':'Feed frontface IOR1.45 and backface IOR1/1.45 so the kernel inversion cancels; keep all geometry, cameras, tint and roughness.',
        'geometric_vs_shading_normal_limit':'Incidences use source triangle normals; smooth normals may vary. The actual images show the same broad opaque reflection, and every tested geometric incidence is in the TIR regime.',
        'rays':rows,
        'face_on_reflectance_after_fix':dielectric_reflectance(1.,1.45),
        'grazing_cosine_0_02_reflectance_after_fix':dielectric_reflectance(.02,1.45),
        'not_a_roof_transparency_claim':True,
        'pending':['Native F410/F466 with corrected sheet material','Then reassess actual visor/mirror forms before any camera or headliner edit']}
    dest=BASE/'qa'/'V01_R06_CABIN_WINDSCREEN_FRESNEL_DIAGNOSIS.json'
    dest.write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps({'proof':str(dest),'rays':len(rows),'uncorrected':[r['uncorrected_reflectance'] for r in rows],
                      'corrected':[round(r['symmetric_sheet_reflectance'],4) for r in rows]}))

if __name__=='__main__':main()
