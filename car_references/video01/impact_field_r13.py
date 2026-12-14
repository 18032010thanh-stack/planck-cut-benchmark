"""Bounded S24 impact-field correction from actual I560/I576 evidence.

The short camera flash keeps its original brightness/timing. Its existing
vignette becomes a narrower, slightly rightward procedural field during that
same flash. The later dust remains a world-space volume behind the actor;
its upper extent is revised, without a second screen veil or source raster.
"""
import copy
import hashlib
import math
from pathlib import Path

VERSION='V01_R13_IMPACT_VIGNETTE_AND_UPPER_WORLD_DUST_CANDIDATE'
# Generated coordinates on the retained 1.05-overscan quad. These six scalar
# values come from a bounded broad-field fit, not a source texture or mask.
PEAK_VIGNETTE=(.5807110783889725,.47603251439086797,
               .776856902522644,.39839024941671947,
               .0000015314015738313035,.9422919396384511)
# Additional full-density / clear heights, metres, relative to retained state.
# The initial high plume and its dissipation are explicitly physical inference.
HEIGHT_KEYS=((560.,2.80,3.40),(568.,2.60,3.20),(576.,2.10,2.80),
             (588.,1.00,1.60),(598.,.20,.40),(606.,0.,0.))


def _smooth(t):
    t=max(0.,min(1.,float(t)))
    return t*t*(3.-2.*t)


def upper_dust_state(state):
    """Pure state amendment; no density/light gain or camera dependence."""
    frame=float(state['frame'])
    if not math.isfinite(frame):raise ValueError('Impact frame must be finite')
    if not 560.<=frame<606.:return state
    if state.get('upper_dust_r13'):raise RuntimeError('Upper dust may be authored once')
    for a,b in zip(HEIGHT_KEYS,HEIGHT_KEYS[1:]):
        if a[0]<=frame<=b[0]:
            u=_smooth((frame-a[0])/(b[0]-a[0]))
            full=a[1]+(b[1]-a[1])*u;clear=a[2]+(b[2]-a[2])*u;break
    else:raise RuntimeError('No bounded upper-dust interval')
    new=copy.deepcopy(state)
    previous={k:copy.deepcopy(state[k])for k in ['bounds_world_m','center_world_m','dimensions_m','height_full_m','height_clear_m']}
    new['height_full_m']+=full;new['height_clear_m']+=clear
    new['bounds_world_m'][1][2]=max(state['bounds_world_m'][1][2],new['height_clear_m']+.30)
    low,high=new['bounds_world_m'];new['center_world_m']=[(a+b)*.5 for a,b in zip(low,high)]
    new['dimensions_m']=[b-a for a,b in zip(low,high)]
    new['upper_dust_r13']={'schema':VERSION,'source':'Actual I576 leaves upper sky blue while source remains a warm dusty field.',
        'retained_state':previous,'delta_height_full_clear_m':[full,clear],
        'density_coefficient_noise_colour_scatter_power_XY_near_boundary_unchanged':True,
        'construction_inference':'Higher initial world dust envelope, clearing continuously back to retained F606 state.',
        'camera_coordinates_used':False,'reference_raster_used':False,'visual_pass':False}
    return new


def vignette_profile(frame,flash_opacity,legacy_opacity):
    if not all(math.isfinite(float(v))for v in [frame,flash_opacity,legacy_opacity]):raise ValueError('Finite impact profile required')
    weight=max(0.,min(1.,float(flash_opacity)/.91)) if 560<=float(frame)<570 else 0.
    old=(.5,.5,.64/.95,.64/1.20,.20/.64,float(legacy_opacity))
    return {'weight':weight,'parameters':[a+(b-a)*weight for a,b in zip(old,PEAK_VIGNETTE)],
            'parameter_order':['center_x','center_y','radius_x','radius_y','inner_fraction','maximum_opacity']}


def refine_impact_vignette(camera,frame,legacy_diagnostics):
    """Edit the existing camera-only vignette, never a new overlay."""
    flash=float(legacy_diagnostics.get('brief_impact_scattering_opacity',0.))
    maximum=float(legacy_diagnostics['vignette_max_opacity_candidate'])
    profile=vignette_profile(frame,flash,maximum)
    if profile['weight']<=0:return {'schema':VERSION,'applied':False,'reason':'Outside retained short impact flash','scene_mutated':False}
    import bpy
    ob=bpy.data.objects.get('Crash procedural dark vignette')
    if ob is None or ob.parent!=camera or len(ob.material_slots)!=1 or ob.get('impact_vignette_r13'):
        raise RuntimeError('Expected one untouched native camera vignette')
    if any(getattr(ob,k)for k in ['visible_shadow','visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter']):
        raise RuntimeError('Vignette must remain isolated to camera rays')
    nodes=ob.material_slots[0].material.node_tree.nodes
    subtract=[n for n in nodes if n.bl_idname=='ShaderNodeVectorMath' and n.operation=='SUBTRACT']
    scale=[n for n in nodes if n.bl_idname=='ShaderNodeVectorMath' and n.operation=='MULTIPLY']
    ranges=[n for n in nodes if n.bl_idname=='ShaderNodeMapRange']
    if len(subtract)!=1 or len(scale)!=1 or len(ranges)!=1:raise RuntimeError('Native vignette graph changed')
    center,scaled,radial=subtract[0],scale[0],ranges[0]
    near=lambda a,b:max(abs(float(x)-float(y))for x,y in zip(a,b))<1e-6
    if (not near(center.inputs[1].default_value,(.5,.5,0.)) or not near(scaled.inputs[1].default_value,(.95,1.20,0.))
        or radial.interpolation_type!='SMOOTHERSTEP'
        or not near([radial.inputs['From Min'].default_value,radial.inputs['From Max'].default_value,
                     radial.inputs['To Min'].default_value,radial.inputs['To Max'].default_value],[.20,.64,0.,maximum])):
        raise RuntimeError('Vignette does not match the actual I560 baseline')
    cx,cy,rx,ry,inner,opacity=profile['parameters']
    center.inputs[1].default_value=(cx,cy,0.)
    scaled.inputs[1].default_value=(1./rx,1./ry,0.)
    radial.inputs['From Min'].default_value=inner;radial.inputs['From Max'].default_value=1.
    radial.inputs['To Max'].default_value=opacity
    ob['impact_vignette_r13']=VERSION
    return {'schema':VERSION,'applied':True,'frame':float(frame),'profile':profile,
        'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'existing_object_material_camera_mesh_layer_emission_and_flash_preserved':True,
        'changed':'Six scalar radial-field parameters only, weighted by existing short flash opacity.',
        'original_scene_not_replaced':True,'source_pixels_or_AI_used':False,
        'status':'CANDIDATE_REQUIRES_NATIVE_F560_F562_AND_COMPLETE_MOTION','visual_pass':False,'motion_pass':False}
