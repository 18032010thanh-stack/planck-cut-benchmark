"""S23 tire wake from the two original rear-contact histories.

One low native volume replaces the overlapping legacy puff objects. Its XY
field is computed from world-space tire paths, then stored as a packed float
data image for bounded shader cost. R/G/B contain density/height/width, never
footage, a beauty render or a camera projection. One shared 3D noise field
breaks the wake into billows. Contributions use maximum density, not additive
overlapping media. GitHub F515/F522/F530 and a real clip must validate it.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
from pathlib import Path
import tempfile
import time


VERSION = 'V01_S23_TWO_CONTACT_WAKE_R03_CONTINUOUS_LAUNCH_HISTORY'
FIRST_FRAME, LAST_FRAME = 500, 533
FPS = 24.
REAR_TIRE_CONTACTS = ((.737874031, 1.249244094, .012),
                      (-.740881622, 1.249243975, .012))
PREROLL_FRAME = 500.-.16*33.
# History complexity is paid once in the numeric bake, never per shader step.
# Keep the sharp observed drift within3cm, including the quick late yaw change.
MAX_SEGMENTS_PER_TRACK = 40
MAX_FIELD_PIXELS = 768
MIN_FIELD_PIXELS = 128
FIELD_TEXEL_TARGET_M = .045
PEAK_DENSITY = .62
GEOMETRY_BOTTOM_Z = .006
WARP_MAX_M = .09
SMOKE_COLOR = (.94, .95, .96, 1.)
# A two-dimensional packed atlas is not a voxel grid to Cycles. Its mesh
# fallback is 0.1 * average(world bounds), which grows to1.47m in D/F530.
# Sample the same density field at a bounded world spacing instead; do not
# compensate missed samples by increasing density or changing the render seed.
WORLD_VOLUME_STEP_M = .040


def _smooth(value):
    value = max(0., min(1., float(value)))
    return value*value*(3.-2.*value)


def _pose_point(local, pose):
    position, yaw = pose[:2]
    x, y, z = local
    cosine, sine = math.cos(yaw), math.sin(yaw)
    return (position[0]+x*cosine-y*sine,
            position[1]+x*sine+y*cosine, position[2]+z)


def _history_parameters(age):
    age = max(0., float(age))
    radius = .14+.32*math.sqrt(age)
    centre_z = .115+.115*age
    sigma_z = .105+.105*age
    fade_in = _smooth(age/.075)
    fade_out = _smooth((1.95-age)/.55)
    density = PEAK_DENSITY*fade_in*fade_out*(.86-.19*min(age/1.65, 1.))
    return radius, centre_z, sigma_z, density


def departure_smoke_state(frame, pose_at_progress):
    """Pure deterministic field parameters; callback is _departure_pose(u).

    Outside S23 the callback is not called. The existing F494.72 pre-roll
    follows the same inferred C2 launch as the native vehicle. Integer poses
    before F500 are history samples, not additional smoke-release events.
    """
    frame = int(frame)
    if not FIRST_FRAME <= frame <= LAST_FRAME:
        return None
    import numpy as np
    births = [PREROLL_FRAME]+list(range(math.ceil(PREROLL_FRAME), frame+1))
    positions = [pose_at_progress((birth-FIRST_FRAME)/33.) for birth in births]
    tracks = [[_pose_point(contact, pose) for pose in positions]
              for contact in REAR_TIRE_CONTACTS]
    # The R12 volume releases birth-indexed eddies. Retain the original
    # integer-frame samples so an older release never moves when adaptive
    # simplification selects different knots in a later independent frame.
    emission_births = [float(value) for value in births]
    emission_tracks = [[list(point) for point in track] for track in tracks]

    # Retain the largest spatial path deviations, plus the initial pre-roll.
    # This adapts to the observed drift without twenty-four animated lobes.
    selected = {0, 1, len(births)-1}
    while len(selected)-1 < MAX_SEGMENTS_PER_TRACK:
        best_error, best_index = 0., None
        ordered = sorted(selected)
        for left, right in zip(ordered, ordered[1:]):
            if right-left < 2:
                continue
            for index in range(left+1, right):
                fraction = (births[index]-births[left])/(births[right]-births[left])
                error = max(float(np.linalg.norm(
                    np.asarray(track[index])[:2] -
                    ((1.-fraction)*np.asarray(track[left])[:2]+
                     fraction*np.asarray(track[right])[:2]))) for track in tracks)
                if error > best_error:
                    best_error, best_index = error, index
        if best_index is None or best_error < .030:
            break
        selected.add(best_index)
    selected = sorted(selected)
    birth_keys = [float(births[i]) for i in selected]
    tracks = [[list(track[i]) for i in selected] for track in tracks]
    oldest = (frame-PREROLL_FRAME)/FPS
    radius, centre_z, sigma_z, _ = _history_parameters(oldest)
    all_xy = np.asarray(tracks)[:, :, :2].reshape(-1, 2)
    margin = radius+WARP_MAX_M+.12
    low_xy = all_xy.min(axis=0)-margin
    high_xy = all_xy.max(axis=0)+margin
    span = high_xy-low_xy
    pixel_size = max(FIELD_TEXEL_TARGET_M, float(span.max())/MAX_FIELD_PIXELS)
    pixels = [min(MAX_FIELD_PIXELS, max(MIN_FIELD_PIXELS,
               int(math.ceil(float(length)/pixel_size/16.))*16)) for length in span]
    top_z = centre_z+3.2*sigma_z+.025
    return {
        'frame': frame, 'reference_range': [FIRST_FRAME,LAST_FRAME],
        'birth_frames': birth_keys, 'tire_tracks_world_m': tracks,
        'emission_birth_frames': emission_births,
        'emission_tire_tracks_world_m': emission_tracks,
        'rear_contact_car_local_m': [list(p) for p in REAR_TIRE_CONTACTS],
        'oldest_age_seconds': oldest,
        'xy_bounds_world_m': [low_xy.tolist(), high_xy.tolist()],
        'world_z_bounds_m': [GEOMETRY_BOTTOM_Z, top_z],
        'field_resolution': pixels,
        'field_texel_size_m': [float(span[i])/pixels[i] for i in range(2)],
        'segments_per_track': len(selected)-1,
        'density_combination': 'MAXIMUM; no added density at history overlaps',
        'no_fixed_origin_drift_stream': True,
        'preroll_inference': 'F494.72--500 rear-contact history follows the same inferred C2 S22 launch as the native vehicle; source first visible motion is F495; release schedule is unchanged',
        'status': 'CANDIDATE_PENDING_GITHUB_IMAGE_AND_MOTION_QA',
    }


def _evaluate_xy(x, y, state):
    """Evaluate analytic density/height/sigma arrays without Blender."""
    import numpy as np
    x, y = np.broadcast_arrays(np.asarray(x, dtype=float), np.asarray(y, dtype=float))
    density = np.zeros_like(x)
    centre_z = np.zeros_like(x)
    sigma_z = np.full_like(x, .105)
    births = state['birth_frames']
    for track in state['tire_tracks_world_m']:
        for index, (a, b) in enumerate(zip(track,track[1:])):
            dx, dy = b[0]-a[0], b[1]-a[1]
            squared_length = dx*dx+dy*dy
            if squared_length > 1e-12:
                fraction = np.clip(((x-a[0])*dx+(y-a[1])*dy)/squared_length,0.,1.)
            else:
                # One pre-roll at the launch contact, not a second emitter.
                fraction = np.zeros_like(x)
            distance_squared = (x-(a[0]+fraction*dx))**2+(y-(a[1]+fraction*dy))**2
            birth = births[index]+fraction*(births[index+1]-births[index])
            age = np.maximum(0.,(state['frame']-birth)/FPS)
            radius = .14+.32*np.sqrt(age)
            radial = np.clip(1.-distance_squared/(radius*radius),0.,1.)**1.5
            rise = np.clip(age/.075,0.,1.);rise *= rise*(3.-2.*rise)
            fall = np.clip((1.95-age)/.55,0.,1.);fall *= fall*(3.-2.*fall)
            candidate = PEAK_DENSITY*rise*fall*(.86-.19*np.minimum(age/1.65,1.))*radial
            chosen = candidate > density
            density = np.where(chosen,candidate,density)
            centre_z = np.where(chosen,.115+.115*age,centre_z)
            sigma_z = np.where(chosen,.105+.105*age,sigma_z)
    return density, centre_z, sigma_z


def bake_departure_field(state):
    """Return a small float data atlas and reproducible numerical proof."""
    import numpy as np
    width, height = state['field_resolution']
    lo, hi = np.asarray(state['xy_bounds_world_m'])
    xs = lo[0]+(np.arange(width)+.5)*(hi[0]-lo[0])/width
    ys = lo[1]+(np.arange(height)+.5)*(hi[1]-lo[1])/height
    x, y = np.meshgrid(xs,ys)
    density, centre, sigma = _evaluate_xy(x,y,state)
    field = np.empty((height,width,4),dtype='<f4')
    field[:,:,0] = density
    field[:,:,1] = centre
    field[:,:,2] = sigma
    field[:,:,3] = 1.
    if not np.isfinite(field).all():
        raise RuntimeError('Non-finite departure smoke field')
    if density.max() > PEAK_DENSITY+1e-7:
        raise RuntimeError('Departure wake contributions became additive')
    active = density > .001
    return field, {
        'float_rgba_sha256': hashlib.sha256(field.tobytes()).hexdigest(),
        'width': width, 'height': height, 'bytes_float_rgba': int(field.nbytes),
        'channels': ['peak_density_per_m','centre_height_world_m','vertical_sigma_m','constant_one'],
        'max_density_coefficient': float(density.max()),
        'active_pixel_fraction': float(active.mean()),
        'construction': 'Analytic rear-tire paths; maximum of finite history envelopes',
        'source_images_used': False,
    }


def density_at_points(points, state, noise_factor=1.):
    """Pure unwarped field probe; does not claim a rendered transmittance."""
    import numpy as np
    values = np.asarray(points,dtype=float)
    if state is None:
        return np.zeros(values.shape[:-1])
    density, centre, sigma = _evaluate_xy(values[...,0],values[...,1],state)
    dz = (values[...,2]-centre)/np.maximum(sigma,.07)
    ground = np.clip((values[...,2]-.006)/.054,0.,1.)
    ground *= ground*(3.-2.*ground)
    lo, hi = np.asarray(state['xy_bounds_world_m'])
    inside = ((values[...,0]>=lo[0])&(values[...,0]<=hi[0])&
              (values[...,1]>=lo[1])&(values[...,1]<=hi[1])&
              (values[...,2]>=state['world_z_bounds_m'][0])&
              (values[...,2]<=state['world_z_bounds_m'][1]))
    return density*np.exp(-.5*dz*dz)*ground*float(noise_factor)*inside


def volume_sampling_plan(state, global_step_rate=1., max_steps=1024):
    """Pinned Cycles4.3.2 mesh-volume step calculation, without Blender.

    intern/cycles/scene/object.cpp::Object::compute_volume_step_size uses
    0.1*average(bounds.size()) when no3D voxel attributes define a step.
    A float Image Texture cannot supply those voxel dimensions. The material
    factor below cancels that dependency while retaining the scene profile.
    """
    lo,hi=state['xy_bounds_world_m'];zlo,zhi=state['world_z_bounds_m']
    dimensions=(hi[0]-lo[0],hi[1]-lo[1],zhi-zlo)
    if (any(not math.isfinite(v) or v<=0 for v in dimensions)
            or not math.isfinite(global_step_rate) or global_step_rate<=0):
        raise ValueError('Invalid departure volume dimensions or scene step rate')
    fallback_step=.1*sum(dimensions)/3.
    material_rate=WORLD_VOLUME_STEP_M/(fallback_step*global_step_rate)
    if not .001<=material_rate<=1000.:
        raise RuntimeError('Required departure material step rate leaves Blender limits')
    diagonal=math.sqrt(sum(v*v for v in dimensions))
    full_diagonal_steps=int(math.ceil(diagonal/WORLD_VOLUME_STEP_M))
    if full_diagonal_steps>=int(max_steps):
        raise RuntimeError('Departure domain can exceed the unchanged volume step limit')
    return {'method':'BOUNDED_WORLD_STEP_FOR_MESH_VOLUME_WITH_2D_DATA_ATLAS',
            'world_bounds_dimensions_m':list(dimensions),
            'cycles_procedural_fallback_step_m':fallback_step,
            'legacy_effective_step_m':fallback_step*global_step_rate,
            'global_step_rate_unchanged':global_step_rate,
            'material_step_rate':material_rate,
            'effective_world_step_m':WORLD_VOLUME_STEP_M,
            'world_diagonal_m':diagonal,'full_diagonal_steps':full_diagonal_steps,
            'scene_max_steps_unchanged':int(max_steps),
            'homogeneous_volume':False,'density_coefficients_changed':False,
            'appearance_and_runtime_status':'PENDING_ACTUAL_GITHUB_F515_PROOF'}


def _math(nodes, links, operation, a, b=None, name=None):
    node=nodes.new('ShaderNodeMath');node.operation=operation
    if name:node.name=name
    for index,value in enumerate((a,) if b is None else (a,b)):
        if isinstance(value,(int,float)):node.inputs[index].default_value=value
        else:links.new(value,node.inputs[index])
    return node.outputs[0]


def _range(nodes, links, value, lo, hi):
    node=nodes.new('ShaderNodeMapRange');node.clamp=True
    node.interpolation_type='SMOOTHSTEP'
    links.new(value,node.inputs['Value'])
    node.inputs['From Min'].default_value=lo;node.inputs['From Max'].default_value=hi
    node.inputs['To Min'].default_value=0.;node.inputs['To Max'].default_value=1.
    return node.outputs['Result']


def _pack_field(field, state):
    import bpy
    import numpy as np
    width,height=state['field_resolution']
    name=f'S23 native tire-wake scalar field F{state["frame"]:04d}'
    image=bpy.data.images.new(name,width=width,height=height,alpha=True,float_buffer=True)
    image.colorspace_settings.name='Non-Color'
    image.alpha_mode='CHANNEL_PACKED'
    image.pixels.foreach_set(field.ravel());image.update()
    image.file_format='OPEN_EXR'
    with tempfile.TemporaryDirectory(prefix='s23-density-') as directory:
        path=Path(directory)/'tire_wake_field.exr'
        image.filepath_raw=str(path)
        # Save data, not a render: no display transform or Blender render call.
        image.save()
        raw=path.read_bytes()
        if raw[:4]!=b'\x76\x2f\x31\x01':
            raise RuntimeError('Departure field did not save as native float EXR data')
        # Load the exact data file before packing, so packed bytes have a
        # definite file identity and native float round-trip evidence.
        generated=image
        image=bpy.data.images.load(str(path),check_existing=False)
        image.name=name+' packed'
        image.colorspace_settings.name='Non-Color'
        image.alpha_mode='CHANNEL_PACKED'
        if tuple(image.size)!=(width,height):
            raise RuntimeError('Departure field changed dimensions on EXR reopen')
        pixels=np.empty(field.size,dtype=np.float32)
        image.pixels.foreach_get(pixels)
        roundtrip_error=float(np.max(np.abs(pixels-field.ravel())))
        if not np.isfinite(pixels).all() or roundtrip_error>.002:
            raise RuntimeError('Departure field EXR round-trip changed scalar data')
        image.pack()
        if not image.packed_file:
            raise RuntimeError('Departure smoke scalar field is not portable')
        packed=bytes(image.packed_file.data)
        if hashlib.sha256(raw).digest()!=hashlib.sha256(packed).digest():
            raise RuntimeError('Packed departure field differs from saved EXR data')
        bpy.data.images.remove(generated)
    image.filepath='//packed_fields/'+f'S23_wake_F{state["frame"]:04d}.exr'
    image['departure_smoke_field']=VERSION
    image['reference_images_used']=False
    image['field_float_rgba_sha256']=hashlib.sha256(field.tobytes()).hexdigest()
    return image,{'packed_exr_sha256':hashlib.sha256(packed).hexdigest(),
                  'packed_bytes':len(packed),'format_magic':'OPEN_EXR',
                  'colorspace':image.colorspace_settings.name,'image_name':image.name,
                  'float_buffer':bool(image.is_float),'packed':True,
                  'native_exr_roundtrip_max_scalar_error':roundtrip_error,
                  'native_reloaded_rgba_sha256':hashlib.sha256(pixels.astype('<f4').tobytes()).hexdigest()}


def _make_medium(state, image):
    import bpy
    from . import common
    material=bpy.data.materials.new('S23 thin white two-tire wake');material.use_nodes=True
    scene=bpy.context.scene
    sampling=volume_sampling_plan(state,scene.cycles.volume_step_rate,
                                  scene.cycles.volume_max_steps)
    material.cycles.homogeneous_volume=False
    material.cycles.volume_step_rate=sampling['material_step_rate']
    nodes,links=material.node_tree.nodes,material.node_tree.links;nodes.clear()
    output=nodes.new('ShaderNodeOutputMaterial')
    volume=nodes.new('ShaderNodeVolumePrincipled')
    volume.inputs['Color'].default_value=SMOKE_COLOR
    volume.inputs['Anisotropy'].default_value=.10
    volume.inputs['Emission Strength'].default_value=0.
    geometry=nodes.new('ShaderNodeNewGeometry')
    xyz=nodes.new('ShaderNodeSeparateXYZ');links.new(geometry.outputs['Position'],xyz.inputs[0])

    coarse=nodes.new('ShaderNodeTexNoise');coarse.noise_dimensions='4D'
    coarse.inputs['Scale'].default_value=1.25;coarse.inputs['Detail'].default_value=2.
    coarse.inputs['Roughness'].default_value=.60
    coarse.inputs['W'].default_value=(state['frame']-500)/FPS*.24
    links.new(geometry.outputs['Position'],coarse.inputs['Vector'])
    offset=nodes.new('ShaderNodeVectorMath');offset.operation='SUBTRACT'
    links.new(coarse.outputs['Color'],offset.inputs[0]);offset.inputs[1].default_value=(.5,.5,.5)
    warp=nodes.new('ShaderNodeVectorMath');warp.operation='MULTIPLY'
    links.new(offset.outputs['Vector'],warp.inputs[0]);warp.inputs[1].default_value=(2*WARP_MAX_M,2*WARP_MAX_M,0.)
    position=nodes.new('ShaderNodeVectorMath');position.operation='ADD'
    links.new(geometry.outputs['Position'],position.inputs[0]);links.new(warp.outputs['Vector'],position.inputs[1])
    lo,hi=state['xy_bounds_world_m']
    origin=nodes.new('ShaderNodeVectorMath');origin.operation='SUBTRACT'
    links.new(position.outputs['Vector'],origin.inputs[0]);origin.inputs[1].default_value=(lo[0],lo[1],0.)
    mapping=nodes.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY'
    links.new(origin.outputs['Vector'],mapping.inputs[0]);mapping.inputs[1].default_value=(1/(hi[0]-lo[0]),1/(hi[1]-lo[1]),0.)
    texture=nodes.new('ShaderNodeTexImage');texture.image=image
    texture.extension='CLIP';texture.interpolation='Linear';texture.projection='FLAT'
    links.new(mapping.outputs['Vector'],texture.inputs['Vector'])
    channels=nodes.new('ShaderNodeSeparateColor');channels.mode='RGB'
    links.new(texture.outputs['Color'],channels.inputs['Color'])
    dz=_math(nodes,links,'SUBTRACT',xyz.outputs['Z'],channels.outputs['Green'])
    sigma=_math(nodes,links,'MAXIMUM',channels.outputs['Blue'],.07)
    normalized=_math(nodes,links,'DIVIDE',dz,sigma)
    squared=_math(nodes,links,'MULTIPLY',normalized,normalized)
    negative=_math(nodes,links,'MULTIPLY',squared,-.5)
    vertical=_math(nodes,links,'EXPONENT',negative)
    ground=_range(nodes,links,xyz.outputs['Z'],.006,.060)

    fine=nodes.new('ShaderNodeTexNoise');fine.noise_dimensions='4D'
    fine.inputs['Scale'].default_value=5.5;fine.inputs['Detail'].default_value=2.
    fine.inputs['Roughness'].default_value=.65
    fine.inputs['W'].default_value=(state['frame']-500)/FPS*.38
    links.new(geometry.outputs['Position'],fine.inputs['Vector'])
    breakup=_math(nodes,links,'ADD',
        _math(nodes,links,'MULTIPLY',coarse.outputs['Fac'],.44),
        _math(nodes,links,'MULTIPLY',fine.outputs['Fac'],.56))
    holes=_range(nodes,links,breakup,.36,.67)
    density=channels.outputs['Red']
    for factor in (vertical,ground,holes):
        density=_math(nodes,links,'MULTIPLY',density,factor)
    links.new(density,volume.inputs['Density'])
    links.new(volume.outputs['Volume'],output.inputs['Volume'])
    zlo,zhi=state['world_z_bounds_m']
    centre=((lo[0]+hi[0])*.5,(lo[1]+hi[1])*.5,(zlo+zhi)*.5)
    size=(hi[0]-lo[0],hi[1]-lo[1],zhi-zlo)
    medium=common.box('S23 single bounded tire-wake volume',centre,size,material)
    medium['departure_smoke_refinement']=VERSION
    medium['reference_role']='world_depth_white_tire_wake_from_two_contact_histories'
    medium['field_image']=image.name
    medium['volume_sampling_proof_json']=json.dumps(sampling,sort_keys=True)
    return medium,len(nodes),sampling


def _settings(scene,camera):
    return {'camera_matrix':[float(v) for row in camera.matrix_world for v in row],
            'camera_lens_shift':[camera.data.lens,camera.data.shift_x,camera.data.shift_y],
            'engine':scene.render.engine,'device':scene.cycles.device,'samples':scene.cycles.samples,
            'resolution':[scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage],
            'color':[scene.view_settings.view_transform,scene.view_settings.look,
                     scene.view_settings.exposure,scene.view_settings.gamma],
            'volume_bounces':scene.cycles.volume_bounces,
            'volume_step_rate':getattr(scene.cycles,'volume_step_rate',None)}


def refine_departure_smoke(camera, frame, pose_at_progress, legacy_diagnostics=None):
    """Call once after all legacy S23 smoke streams, before final scene save.

    environment integration::
        refine_departure_smoke(cam, frame, _departure_pose,
            legacy_diagnostics=receipt.get('departure_smoke_native_streams'))

    No scene operation or callback invocation occurs outside F500-F533.
    """
    state=departure_smoke_state(frame,pose_at_progress)
    if state is None:
        return {'status':'SKIPPED_OUTSIDE_S23','frame':int(frame),
                'scene_mutated':False,'legacy_diagnostics':copy.deepcopy(legacy_diagnostics)}
    import bpy
    started=time.perf_counter();scene=bpy.context.scene
    if any(obj.get('departure_smoke_refinement')==VERSION for obj in scene.objects):
        raise RuntimeError('S23 smoke refinement already applied')
    retired=[obj for obj in scene.objects if obj.type=='MESH'
        and obj.name.startswith('Deterministic rear tire smoke')
        and 'birth_phase' in obj and 'age_phase' in obj
        and abs(float(obj.get('reference_smoke_radius_scale',0.))-2.2)<1e-6
        and any(mat and mat.use_nodes and any(n.bl_idname=='ShaderNodeVolumePrincipled'
                for n in mat.node_tree.nodes) for mat in obj.data.materials)]
    if not retired:
        raise RuntimeError('S23 expects the identified legacy radius2.2 tire streams')
    bpy.context.view_layer.update();settings_before=_settings(scene,camera)
    retired_set=set(retired)
    preserved=[(obj,tuple(v for row in obj.matrix_world for v in row))
               for obj in scene.objects if obj not in retired_set]
    retired_names=[obj.name for obj in retired]
    field,field_proof=bake_departure_field(state)
    image,packed_proof=_pack_field(field,state)
    medium,node_count,sampling=_make_medium(state,image)
    for obj in retired:
        mesh=obj.data;materials=list(mesh.materials)
        bpy.data.objects.remove(obj,do_unlink=True)
        if mesh.users==0:bpy.data.meshes.remove(mesh)
        for material in materials:
            if material and material.users==0:bpy.data.materials.remove(material)
    bpy.context.view_layer.update()
    if settings_before!=_settings(scene,camera):
        raise RuntimeError('Departure wake changed camera/render/color settings')
    for obj,matrix in preserved:
        if tuple(v for row in obj.matrix_world for v in row)!=matrix:
            raise RuntimeError('Departure wake changed an existing object pose')
    camera_world=list(camera.matrix_world.translation)
    camera_density=float(density_at_points([camera_world],state)[0])
    if camera_density!=0.:
        raise RuntimeError('S23 wake unexpectedly encloses the camera')
    receipt={'schema':VERSION,'status':'CANDIDATE_PENDING_NATIVE_F515_F522_F530_AND_MOTION_QA',
        'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'state':state,'field':{**field_proof,**packed_proof},
        'native_volume_object':medium.name,'native_volume_objects_after':1,
        'volume_sampling':sampling,
        'native_shader_nodes':node_count,'retired_puff_count':len(retired),
        'retired_object_ids':retired_names,
        'legacy_diagnostics_superseded':copy.deepcopy(legacy_diagnostics),
        'preserved_object_pose_count':len(preserved),
        'camera_render_settings_unchanged':settings_before,
        'camera_world_m':camera_world,'camera_density':camera_density,
        'smoke_color_linear':list(SMOKE_COLOR),'emission_strength':0.,
        'field_build_and_pack_seconds':round(time.perf_counter()-started,4),
        'reference_pixels_used':False,'simulation_state_required':False,
        'speedup_claimed':False,
        'limits':['Fixed source-scale rear contacts; intermediate smoke advection is inferred.',
                  'Float field packing and appearance require actual GitHub save/reopen/render proof.',
                  'No visual, motion or performance pass follows from one-volume construction.']}
    medium['departure_smoke_diagnostics_json']=json.dumps(receipt,sort_keys=True)
    return receipt
