"""Frame-independent environment reconstruction of Selling Your First Car.

Every frame is reference-zero-based.  Character drawings are deliberately
absent during this environment stage; hidden interaction empties survive in
saved scenes.  Cameras and geometric staging are candidates until GitHub
image/motion QA, not claims of recovered author camera values.
"""
from pathlib import Path
import json
import math
import random

import bpy
from mathutils import Quaternion, Vector

from . import common
from .vehicle import build_vehicle
from .currency import build_banknote_material
from .currency_motion import build_money_burst
from .crash_debris import build_crash_debris
from .location_city import sample_street_motion, sampled_path_distance
from .interaction_registry import build_interaction_registry

FPS = 24
FRAME_COUNT = 623
TITLE = 'SELLING YOUR FIRST CAR:'
REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
# Dense source review: F143 remains clean S07, faint outgoing silhouettes
# persist through151, and152 is clean S08. These are visual alpha estimates.
PHONE_ROAD_BLEND_WEIGHTS = {144:.10,145:.24,146:.43,147:.64,148:.80,149:.90,150:.96,151:.99}
TITLE_OCCLUDER_PASS_INDEX = 1901
BLACK_FRAMES = {186,187,201,218,233,247,248,262,263,277,278,291,292,333,334}
DEPARTURE_POSE_KEYS = (
    (500,(0.,-.72,0.)),(504,(.2192,-1.3768,-.2729)),
    (508,(-.6306,-3.3320,-.7270)),(512,(-1.9169,-6.0627,-1.1207)),
    (515,(-3.8609,-8.9626,-1.5097)),(518,(-6.5969,-11.5806,-1.2008)),
    (522,(-9.0006,-15.3047,-.2184)),(526,(-9.3997,-20.8740,.6751)),
    (530,(-8.8689,-27.4458,1.0997)),(533,(-6.3912,-28.8732,1.1074)),
)
S03_DOLLY_KEYS=((36,(.14,)),(45,(.13,)),(52,(0.,)),(60,(-.17,)),(69,(-.32,)))
S03_OWNER_FOOT_KEYS=((36,(1.9489,-.8978,0.)),(45,(1.6988,-1.1509,0.)),
                     (52,(1.6434,-1.4044,0.)),(60,(1.3485,-1.6967,0.)),
                     (69,(1.2751,-2.3225,0.)))
S03_OWNER_HEAD_KEYS=((36,(1.9489,-.8978,1.8)),(45,(1.6988,-1.1509,1.8)),
                     (52,(1.6434,-1.4044,1.8)),(60,(1.3485,-1.6967,1.8)),
                     (69,(1.6790,-1.7487,1.8)))
SHOT_ROWS = [
    (1,0,14,'lookout','clean'), (2,15,35,'lookout','clean'),
    (3,36,69,'lookout','clean'), (4,70,94,'lookout','clean'),
    (5,95,107,'lookout','clean'), (6,108,124,'lookout',None),
    (7,125,143,'lookout','clean'), (8,144,185,'sunset_road','clean'),
    (9,188,200,'mall_lot','dirty'), (10,202,217,'mall_lot','dirty'),
    (11,219,232,'garage','dirty'), (12,234,246,'garage','bare_metal'),
    (13,249,261,'night_bridge','clean'), (14,264,276,'neon_street','clean'),
    (15,279,290,'campus','clean'), (16,293,332,'beach','clean'),
    (17,335,357,'lookout','clean'), (18,358,392,'lookout','clean'),
    (19,393,422,'city_sale','clean'), (20,423,455,'city_sale','clean'),
    (21,456,474,'city_sale','clean'), (22,475,499,'city_sale','clean'),
    (23,500,533,'city_sale','clean'), (24,534,622,'city_sale',None),
]


# These ID properties describe one built frame, not the reusable Scene ID.
# common.clear_scene removes the previous objects and compositor but retains
# that Scene ID, including its custom properties.  Keep this explicit ownership
# set in sync with the pure AST coverage audit; unrelated caller metadata is
# deliberately preserved.  The two common scene provenance flags are freshly
# assigned by common.clear_scene and therefore are not reset here.
_FRAME_OWNED_SCENE_ID_PROPERTIES = frozenset({
    'auxiliary_camera',
    'auxiliary_color_pipeline',
    'auxiliary_exclude_prefixes',
    'auxiliary_exr_sha256',
    'auxiliary_image',
    'auxiliary_origin',
    'auxiliary_preview_png_sha256',
    'auxiliary_source_frame_zero_based',
    'beach_camera_refinement_json',
    'bridge_context_refinement_json',
    'bridge_deck_refinement_json',
    'bridge_lighting_refinement_json',
    'bridge_smoke_refinement_json',
    'cabin_inner_trim_refinement_json',
    'cabin_housing_visibility_refinement_json',
    'cabin_overhead_diagnostics_json',
    'campus_appearance_diagnostics_json',
    'campus_diagnostics_json',
    'car_reference_frame_zero_based',
    'car_reference_plan_id',
    'car_reference_source_commit',
    'car_reference_stage',
    'car_reference_transition_component',
    'car_reference_transition_component_frame',
    'car_reference_transition_recipe',
    'characters_included',
    'character_method_canary_json',
    'city_distance_refinement_json',
    'city_sale_curb_x',
    'city_sale_geometry_status',
    'city_sale_sidewalk_top_z',
    'city_surface_r13_json',
    'city_ground_registration_r15_json',
    's23_joint_native_candidate_json',
    's23_physical_clock_native_json',
    's24_metric_camera_r17_json',
    'pose_diagnostic_only',
    'coastal_atmosphere_diagnostics_json',
    'coastal_finishing_json',
    'coastal_radiance_refinement_json',
    'coastal_incident_source_r17_json',
    'currency_optical_layer_json',
    'currency_optical_capture_json',
    'currency_optical_composite_json',
    'currency_display_wipe_json',
    'currency_display_wipe_native_branch_json',
    'day_light_refinement_json',
    'environment_status',
    'garage_emitter_contribution_json',
    'r15_garage_floor_return_json',
    's14_depth_layers_r15_json',
    'character_production_json',
    'golden_camera_sky_diagnostics_json',
    'interaction_manifest',
    'interaction_registry_manifest',
    'interior_camera_requires_pillar_and_roof_occlusion_qa',
    'joint_lookout_bundle_context_json',
    'lookout_sky_refinement_json',
    'joint_lookout_bundle_sky_json',
    'lookout_context_diagnostics_json',
    'lookout_material_diagnostics_json',
    'lookout_signs_native_fit_json',
    'mall_appearance_refinement_json',
    'mall_context_diagnostics_json',
    'mall_display_finishing_recipe_json',
    'mall_display_finishing_required',
    'mall_lighting_refinement_json',
    'mall_open_lot_refinement_json',
    'money_motion_diagnostics_json',
    'native_snapshot_finishing',
    'native_title_occlusion_producer',
    'opening_atmosphere_json',
    'opening_context_refinement_json',
    'opening_tracking_motion_json',
    'phone_font_license',
    'phone_font_sha256',
    'phone_font_source',
    'phone_layout_reference',
    'phone_screen_bounds_reference_px',
    'photo_phone_capture_mode',
    'photo_phone_currency_layering_json',
    'photo_phone_native_capture_required',
    'photo_phone_refinement_json',
    'photo_return_refinement_manifest',
    'photo_return_context_r13_json',
    'physical_phone_capture_frame_zero_based',
    'physical_phone_capture_required',
    'physical_phone_contact_diagnostics_json',
    'portrait_lookout_refinement_json',
    'quality_gate',
    'reference_display_fade_factor',
    'reference_display_fade_requires_finishing',
    'reference_frame',
    'reference_frame_basis',
    'reference_sha256',
    'reference_timestamp_seconds',
    'reference_transition_luminance_factor',
    's02_physical_parking_motion_json',
    's02_rear_lookout_diagnostics_json',
    's11_ground_support_guides_json',
    's24_world_details_json',
    'sharp_title_overlay_module_sha256',
    'sharp_title_overlay_png_sha256',
    'sharp_title_overlay_producer',
    'sharp_title_overlay_visible',
    'shot_id',
    'sunset_physical_sky_alignment_json',
    'sunset_sky_diagnostics_json',
    'title_occluder_objects',
    'title_occlusion_pass_index',
    'title_requires_sharp_overlay',
    'title_text',
    'transition_component_shot_override',
    's07_uv_onset_diagnostic_json',
    'sunset_early_transition_r19_json',
    'phone_road_transition_r21_json',
    'sunset_onset_environment_r21_json',
    's24_single_camera_r18_json',
    's24_atmosphere_r19',
    's24_other_debris_r19_json',
    'r19_front_bridge_native_json',
    'foreground_wheel_bridge_r19_json',
    's24_execution_mode_r22',
    's24_production_profile_r22_json',
})


def _reset_frame_owned_scene_state(scene):
    """Forget only frame outputs, after previous scene objects are removed.

    In-frame guards remain strict: this runs once at build_scene's entry, never
    inside a phone/capture or refinement builder.  A second producer in the
    same frame must still fail instead of silently replacing its predecessor.
    This also recovers state left by a previously failed partial construction.
    """
    removed = tuple(sorted(key for key in scene.keys()
                           if key in _FRAME_OWNED_SCENE_ID_PROPERTIES))
    for key in removed:
        del scene[key]
    return removed


def _clamp(value, lo=0., hi=1.):
    return min(hi, max(lo, value))


def _ease(value):
    value = _clamp(value)
    return value * value * (3 - 2 * value)


def _lerp(a, b, value):
    return a + (b-a) * value


def _add(a, b):
    return tuple(x+y for x,y in zip(a,b))


def _point_with_car(point, position, yaw):
    x,y,z = point
    return (position[0]+x*math.cos(yaw)-y*math.sin(yaw),
            position[1]+x*math.sin(yaw)+y*math.cos(yaw),position[2]+z)


def _camera(location, target, lens, roll=0., focus=None, shift_y=0.):
    obj = common.camera(location,target,lens=lens,roll=0.,focus=focus)
    # Right multiplication rotates the camera's local optical Z axis.  An
    # Euler-axis helper is ambiguous at the strongly pitched campus view;
    # the projection fit uses this exact local-axis quaternion convention.
    if roll:
        obj.rotation_euler=(obj.rotation_euler.to_quaternion() @
                            Quaternion((0.,0.,1.),roll)).to_euler()
    # An explicit portrait gate makes the millimetre estimates meaningful.
    # Common overlay helpers derive their positions from this exact gate.
    obj.data.sensor_fit = 'VERTICAL'
    obj.data.sensor_height = 36.
    obj.data.shift_x = 0.
    obj.data.shift_y = shift_y
    obj['optical_axis_roll_radians']=roll
    obj['calibration_status'] = 'INITIAL_HYPOTHESIS_PENDING_REFERENCE_QA'
    return obj


def _departure_pose(progress):
    """One analytic path shared by the car, wheel traces and smoke births."""
    from .departure_trajectory_r13 import pose_at_phase
    return pose_at_phase(progress)


def _departure_rear_emitter(progress):
    position,yaw,_=_departure_pose(progress)
    return _point_with_car((0,1.35,.07),position,yaw)


def _departure_camera(progress):
    # The static teal facade corner moves (513,634)->(640,713) in native
    # F500->F533, while the foreground seller grows.  Keep the reviewed F515
    # camera fixed and advance/pan/tilt continuously on either side of it.
    delta=progress-15/33
    location=(2.65,3.45-1.1*delta,2.30)
    horizontal=math.hypot(6.85,17.45)
    heading=math.atan2(-17.45,-6.85)+.0646*delta
    pitch=math.atan2(-1.2,horizontal)+.0475*delta
    target=_add(location,(horizontal*math.cos(heading),horizontal*math.sin(heading),
                          horizontal*math.tan(pitch)))
    return location,target


def _departure_steering(progress,yaw):
    before,_,_=_departure_pose(progress-.001)
    after,_,_=_departure_pose(progress+.001)
    heading=math.atan2(after[0]-before[0],-(after[1]-before[1]))
    countersteer=(heading-yaw+math.pi)%math.tau-math.pi
    return _clamp(countersteer,-.48,.48)


def _bridge_vehicle_state(progress):
    from .bridge_motion_refinement import vehicle_state
    return vehicle_state(progress)


def _bridge_rear_emitter(progress):
    position,yaw,_,_=_bridge_vehicle_state(progress)
    return _point_with_car((0,1.5,.1),position,yaw)


def _bridge_rear_tire_emitters(progress):
    from .bridge_motion_refinement import rear_tire_emitters
    return rear_tire_emitters(progress)


def _sunset_road_state(frame):
    """S08 continuous native trajectory, including crossfade overrides."""
    if frame < 142.825:
        from .sunset_onset_motion_r21 import sunset_road_state
        return sunset_road_state(frame,camera_drift=True)
    from .sunset_joint_camera_r14 import sunset_road_state
    return sunset_road_state(frame,camera_drift=True)


def _s08_native_motion_blur(scene,cam,vehicle,frame):
    """Three local shutter samples, rebuilt independently for every job.

    Blender4.3 RenderSettings owns use_motion_blur, motion_blur_position,
    and motion_blur_shutter.  The shutter is in frames, not seconds.
    """
    shutter=.35
    scene.render.use_motion_blur=True
    scene.render.motion_blur_position='CENTER'
    scene.render.motion_blur_shutter=shutter
    centre=_sunset_road_state(frame)
    floor_offset=vehicle['root'].location.z-centre[0][2]
    animated=[vehicle['root'],cam]
    animated.extend(part for assembly in vehicle['wheels'].values()
                    for part in (assembly['spin'],assembly['steer']))
    cam.rotation_mode='QUATERNION'
    for sample in (frame-shutter/2,frame,frame+shutter/2):
        position,yaw,spin,steer,location,target,roll=_sunset_road_state(sample)
        root=vehicle['root'];root.location=(position[0],position[1],position[2]+floor_offset)
        root.rotation_euler.z=yaw
        root.keyframe_insert(data_path='location',frame=sample)
        root.keyframe_insert(data_path='rotation_euler',index=2,frame=sample)
        cam.location=location
        cam.rotation_quaternion=((Vector(target)-Vector(location)).to_track_quat('-Z','Y') @
                                 Quaternion((0,0,1),roll))
        cam.keyframe_insert(data_path='location',frame=sample)
        cam.keyframe_insert(data_path='rotation_quaternion',frame=sample)
        for name,assembly in vehicle['wheels'].items():
            assembly['spin'].rotation_euler.x=spin
            assembly['spin'].keyframe_insert(data_path='rotation_euler',index=0,frame=sample)
            assembly['steer'].rotation_euler.z=steer if name.startswith('front') else 0.
            assembly['steer'].keyframe_insert(data_path='rotation_euler',index=2,frame=sample)
    for obj in animated:
        if obj.animation_data and obj.animation_data.action:
            for curve in obj.animation_data.action.fcurves:
                for point in curve.keyframe_points:
                    point.interpolation='LINEAR'
    scene.frame_set(frame,subframe=0.)
    bpy.context.view_layer.update()
    return {
        'enabled':True,'engine':'CYCLES','shot':'V01_S08',
        'shutter_frames':shutter,'shutter_seconds':shutter/FPS,
        'position':'CENTER','sample_frames':[frame-shutter/2,frame,frame+shutter/2],
        'sample_source':'same analytic S08 car/camera/wheels, including native crossfade continuation',
        'central_pose_preserved':True,'prior_frame_state_required':False,
        'cross_shot_geometry_sampled':False,
        'reference_basis':'F166 tracked car readable while near road has travel streaks',
        'parameter_status':'CANDIDATE_NOT_RECOVERED_AUTHOR_SHUTTER',
        'official_api':'https://docs.blender.org/api/4.3/bpy.types.RenderSettings.html',
        'official_manual':'https://docs.blender.org/manual/en/4.3/render/cycles/render_settings/motion_blur.html',
    }


def _shot(frame):
    for row in SHOT_ROWS:
        if row[1] <= frame <= row[2]:
            return row
    if frame in BLACK_FRAMES:
        previous = [r for r in SHOT_ROWS if r[2] < frame]
        return previous[-1] if previous else SHOT_ROWS[0]
    raise ValueError(f'Unassigned reference frame {frame}')


def _fade_for(frame, row):
    from .transition_fades import reference_display_fade
    return reference_display_fade(frame)


def _interaction(name, location, shot, start, end, parent=None, role=None):
    ob = common.locator('V01_INTERACTION_'+name,location,parent=parent)
    ob['interaction_id'] = name
    ob['shot_id'] = shot
    ob['reference_start'] = int(start)
    ob['reference_end_inclusive'] = int(end)
    ob['coordinate_system'] = 'vehicle_local' if parent else 'world'
    ob['role'] = role or name
    ob['calibration_status'] = 'PROPOSED_PENDING_RENDERED_CONTACT_QA'
    return ob


def _export_interactions(vehicle, extras, shot_id, start, end):
    bpy.context.view_layer.update()
    items = []
    anchors = dict(vehicle.get('anchors',{})) if vehicle else {}
    anchors.update(extras)
    for name,obj in sorted(anchors.items()):
        if not hasattr(obj,'matrix_world'):
            continue
        items.append({
            'interaction_id':name,'shot_id':shot_id,
            'frame_start':int(obj.get('reference_frame_start',start)),
            'frame_end_inclusive':int(obj.get('reference_frame_end',end)),
            'object_id':obj.name,'parent_object_id':obj.parent.name if obj.parent else None,
            'coordinate_system':obj.get('coordinate_space',
                ('vehicle_local' if vehicle and obj.parent==vehicle['root'] else
                 'parent_local' if obj.parent else 'world')),
            'matrix_world':[list(row) for row in obj.matrix_world],
            'matrix_local':[list(row) for row in obj.matrix_local],
            'world_position':list(obj.matrix_world.translation),
            'status':'PROPOSED_PENDING_RENDERED_CONTACT_QA',
        })
    return items


def _title_independent_fade(cam, fade):
    """Retain title through dark dips; final sharp overlay is separately flagged.

    The common compositor's exposure applies to the whole beauty layer.  An
    inverse emission correction preserves the yellow plate during its fades.
    Text is black and remains black.  The exact SDR yellow still requires QA.
    """
    title = common.add_title(cam,TITLE)
    material = bpy.data.materials.get('Reference title yellow')
    if material and material.use_nodes and fade < 1:
        node=material.node_tree.nodes.get('Principled BSDF')
        if node:
            node.inputs['Emission Strength'].default_value=1./max(.001,fade)
    return title


def _phone(cam, progress, sold=False, rise=1.):
    info=common.add_phone(cam,progress=progress,sold=sold)
    if 335<=int(bpy.context.scene.get('reference_frame',-1))<=392:
        from .photo_return_refinement import CAPTURE_LENS_MM
        info['camera'].data.lens=CAPTURE_LENS_MM
        info['camera']['optical_role']='S17/S18 phone photograph has its own field of view; background camera stays41mm'
    if rise < 1:
        _,height=common._view_dimensions(cam,.55)
        for ob in bpy.data.objects:
            if ob.parent == cam and ob.name.startswith('Phone'):
                ob.location.y -= (1-_ease(rise))*height
    return info


def _camera_plane(cam,name,distance,color,emission=1,opacity=1):
    """One camera-only emissive quad, not a two-sided translucent box.

    A single face is necessary: two box surfaces would apply opacity twice.
    The transition field must neither light the car nor appear in its glass.
    """
    material=bpy.data.materials.new(name+' material');material.use_nodes=True
    nodes,links=material.node_tree.nodes,material.node_tree.links;nodes.clear()
    output=nodes.new('ShaderNodeOutputMaterial')
    transparent=nodes.new('ShaderNodeBsdfTransparent')
    surface=nodes.new('ShaderNodeEmission')
    surface.inputs['Color'].default_value=(*color[:3],1)
    surface.inputs['Strength'].default_value=emission
    mix=nodes.new('ShaderNodeMixShader');mix.inputs[0].default_value=_clamp(opacity)
    links.new(transparent.outputs[0],mix.inputs[1])
    links.new(surface.outputs[0],mix.inputs[2])
    links.new(mix.outputs[0],output.inputs['Surface'])
    width,height=common._view_dimensions(cam,distance)
    half_w,half_h=width*.525,height*.525
    mesh=bpy.data.meshes.new(name+' quad')
    mesh.from_pydata([(-half_w,-half_h,0),(half_w,-half_h,0),
                      (half_w,half_h,0),(-half_w,half_h,0)],[],[(0,1,2,3)])
    mesh.update();mesh.materials.append(material)
    ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob)
    ob.parent=cam;ob.location=(0,0,-distance)
    ob.visible_shadow=False;ob.visible_diffuse=False;ob.visible_glossy=False
    ob.visible_transmission=False;ob.visible_volume_scatter=False
    ob['transition_opacity']=_clamp(opacity)
    ob['reference_composite_role']='behind_currency_camera_only_field'
    return ob


def _banknote_material():
    return build_banknote_material()


def _crash_atmosphere(cam, frame, reaction):
    """Native depth-dependent dust and the observed persistent edge darkening.

    The source distinguishes white tire smoke crossing the foreground before
    impact from warm crash dust behind the seller afterward.  A bounded world
    volume provides the latter; the separate procedural camera vignette does
    not substitute for any architecture or reference-image texture.
    """
    dust_keys=((534,(0.,)),(558,(0.,)),(560,(.30,)),(564,(.26,)),
               (570,(.18,)),(582,(.08,)),(598,(.025,)),(622,(.005,)))
    # Impact begins at F560; pre-impact white haze has its own world medium.
    # Keep all post-impact samples exactly; suppress interpolated warm dust at F559.x.
    density=sample_street_motion(dust_keys,frame)[0] if frame>=560 else 0.
    flash_opacity=sample_street_motion(((534,(0.,)),(559,(0.,)),(560,(.91,)),
        (562,(.72,)),(566,(.20,)),(570,(0.,)),(622,(0.,))),frame)[0]
    if flash_opacity>0:
        # The actual impact briefly veils the seller too. The later world
        # dust remains behind him; a camera scattering field is only the
        # measured short impact flash, below the independent vignette/title.
        _camera_plane(cam,'Crash brief pale impact scattering',.50,
                      (.80,.65,.50),1.6,flash_opacity)
    volume_obj=None
    if density>0:
        material=bpy.data.materials.new('Observed warm crash atmosphere');material.use_nodes=True
        nodes,links=material.node_tree.nodes,material.node_tree.links;nodes.clear()
        output=nodes.new('ShaderNodeOutputMaterial')
        volume=nodes.new('ShaderNodeVolumePrincipled')
        volume.inputs['Color'].default_value=(.46,.34,.23,1)
        volume.inputs['Anisotropy'].default_value=.15
        if volume.inputs.get('Emission Strength'):
            volume.inputs['Emission Strength'].default_value=.012*(density/.30)
            volume.inputs['Emission Color'].default_value=(.23,.16,.095,1)
        coords=nodes.new('ShaderNodeTexCoord')
        noise=nodes.new('ShaderNodeTexNoise');noise.noise_dimensions='4D'
        noise.inputs['Scale'].default_value=3.1;noise.inputs['Detail'].default_value=2.2
        noise.inputs['W'].default_value=(frame-560)*.018
        links.new(coords.outputs['Generated'],noise.inputs['Vector'])
        varying=nodes.new('ShaderNodeMapRange')
        varying.inputs['From Min'].default_value=.15;varying.inputs['From Max'].default_value=.85
        varying.inputs['To Min'].default_value=density*.48
        varying.inputs['To Max'].default_value=density
        links.new(noise.outputs['Fac'],varying.inputs['Value'])
        links.new(varying.outputs['Result'],volume.inputs['Density'])
        links.new(volume.outputs['Volume'],output.inputs['Volume'])
        # The front boundary is at the seller's world depth, keeping his
        # silhouette crisp while increasingly obscuring more distant objects.
        volume_obj=common.box('Crash brown dust volume',_add(reaction,(0,9,2.65)),
                              (24,18,6),material)
        volume_obj['reference_role']='depth_dependent_post_impact_brown_dust'
        volume_obj['density_candidate']=density

    # The dark top/bottom/side edges are already visible at F534 and persist
    # after the volume clears.  They are not a late exposure-flash artifact.
    vignette_keys=((534,(.84,)),(558,(.84,)),(560,(.92,)),(570,(.90,)),(622,(.84,)))
    opacity=sample_street_motion(vignette_keys,frame)[0]
    edge=_camera_plane(cam,'Crash procedural dark vignette',.46,(.001,.0008,.0005),1,1)
    nodes,links=edge.data.materials[0].node_tree.nodes,edge.data.materials[0].node_tree.links
    mix=next(node for node in nodes if node.bl_idname=='ShaderNodeMixShader')
    coords=nodes.new('ShaderNodeTexCoord')
    centered=nodes.new('ShaderNodeVectorMath');centered.operation='SUBTRACT'
    centered.inputs[1].default_value=(.5,.5,0)
    links.new(coords.outputs['Generated'],centered.inputs[0])
    scaled=nodes.new('ShaderNodeVectorMath');scaled.operation='MULTIPLY'
    scaled.inputs[1].default_value=(.95,1.20,0)
    links.new(centered.outputs['Vector'],scaled.inputs[0])
    distance=nodes.new('ShaderNodeVectorMath');distance.operation='LENGTH'
    links.new(scaled.outputs['Vector'],distance.inputs[0])
    radial=nodes.new('ShaderNodeMapRange');radial.interpolation_type='SMOOTHERSTEP'
    radial.inputs['From Min'].default_value=.20;radial.inputs['From Max'].default_value=.64
    radial.inputs['To Min'].default_value=0;radial.inputs['To Max'].default_value=opacity
    links.new(distance.outputs['Value'],radial.inputs['Value'])
    links.new(radial.outputs['Result'],mix.inputs[0])
    edge['reference_composite_role']='observed_camera_edge_darkening_in_front_of_scene_below_title'
    from .impact_field_r13 import refine_impact_vignette
    impact_vignette=refine_impact_vignette(cam,frame,{'brief_impact_scattering_opacity':flash_opacity,
        'vignette_max_opacity_candidate':opacity})
    return {'impact_vignette_r13':impact_vignette,'reference_frames':[534,549,558,560,570,586,598,622],
            'world_volume_object':volume_obj.name if volume_obj else None,
            'brief_impact_scattering_opacity':flash_opacity,
            'density_candidate':density,'vignette_max_opacity_candidate':opacity,
            'native_methods':['bounded_procedural_world_volume','procedural_camera_only_vignette'],
            'foreground_smoke':'separate_existing_finite_native_tire_smoke',
            'reference_pixels_used':False,
            'status':'CANDIDATE_PENDING_SAME_FRAME_AND_MOTION_QA'}


def _money_burst(cam, frame):
    return build_money_burst(cam,frame,material=_banknote_material(),
                            pass_index=TITLE_OCCLUDER_PASS_INDEX)


def _fallback_vehicle_anchor(vehicle,name,local,shot_id,start,end,extras):
    if not vehicle:return
    anchors=vehicle.get('anchors',{})
    aliases={'driver_seat':'seat_driver','passenger_seat':'seat_passenger',
             'steering_wheel':'steering_center','driver_window':'door_window_driver'}
    canonical=aliases.get(name,name)
    if canonical in anchors:
        extras[name]=anchors[canonical]
    elif name not in anchors:
        extras[name]=_interaction(name,local,shot_id,start,end,vehicle['root'])


def build_scene(frame, width=1080, height=1920, samples=64, shot_override=None,
                s23_static_diagnostic=False, s23_joint_diagnostic=False,
                s23_physical_clock_diagnostic=False, s07_uv_onset_diagnostic=False):
    frame=int(frame)
    if not 0 <= frame < FRAME_COUNT:
        raise ValueError(f'Video 1 requires reference frame 0..622, got {frame}')
    if type(s07_uv_onset_diagnostic) is not bool:
        raise ValueError('s07_uv_onset_diagnostic must be boolean')
    if s07_uv_onset_diagnostic:
        from car_references.infra.s07_uv_onset_diagnostic_r18 import CANARY_FRAMES
        if (frame not in CANARY_FRAMES or s23_static_diagnostic
                or s23_joint_diagnostic or s23_physical_clock_diagnostic):
            raise ValueError('R18 UV onset builder requires its isolated explicit six canaries')
    from car_references.infra.phone_road_transition_r21 import applies as production_uv_applies
    production_onset = production_uv_applies(frame) and not s07_uv_onset_diagnostic
    if shot_override is not None:
        if type(shot_override) is not int or shot_override not in {7,8}:
            raise ValueError('Only shot_override=7 or 8 is supported for the phone/road transition')
        if s07_uv_onset_diagnostic and frame == 141 and shot_override == 8:
            raise ValueError('The exact-zero F141 diagnostic has no incoming native component')
        if frame not in PHONE_ROAD_BLEND_WEIGHTS and not s07_uv_onset_diagnostic and not production_onset:
            raise ValueError('Shot override is only defined at absolute reference frames144..151')
        row=next(row for row in SHOT_ROWS if row[0]==shot_override)
    else:
        row=_shot(frame)
    shot,start,end,environment,state=row
    early_s08_production = production_onset and frame in (142,143) and shot == 8
    early_s08_static = early_s08_production or (s07_uv_onset_diagnostic and frame == 143 and shot == 8)
    if type(s23_static_diagnostic) is not bool:
        raise ValueError('s23_static_diagnostic must be boolean')
    if s23_static_diagnostic and (shot != 23 or shot_override is not None
            or frame not in (500,508,515,522,530)):
        raise ValueError('Static S23 builder mode is limited to explicit optics canaries')
    if type(s23_joint_diagnostic) is not bool:
        raise ValueError('s23_joint_diagnostic must be boolean')
    if s23_joint_diagnostic and (shot != 23 or shot_override is not None
            or s23_static_diagnostic or frame not in (500,512,515,525)):
        raise ValueError('R15 joint builder mode is limited to its explicit static canaries')
    if type(s23_physical_clock_diagnostic) is not bool:
        raise ValueError('s23_physical_clock_diagnostic must be boolean')
    if s23_physical_clock_diagnostic and (shot != 23 or shot_override is not None
            or s23_static_diagnostic or s23_joint_diagnostic or frame != 515):
        raise ValueError('Physical-clock native bridge is a distinct F515 diagnostic only')
    exclude_s23_motion_history = (s23_static_diagnostic or s23_joint_diagnostic
                                  or s23_physical_clock_diagnostic)
    shot_id=f'V01_S{shot:02d}'
    raw_progress=(frame-start)/max(1,end-start)
    # Alternate transition components continue their native motion at the
    # requested absolute frame.  In particular, outgoing S07 is not F143 held
    # still, and incoming S08 can be evaluated one frame before its cut.
    u=raw_progress if shot_override is not None else _clamp(raw_progress)
    scene=common.clear_scene(width,height,samples)
    _reset_frame_owned_scene_state(scene)
    scene.render.use_motion_blur=False
    scene.frame_set(frame)
    scene['reference_sha256']=REFERENCE_SHA256
    scene['reference_frame']=frame
    scene['reference_frame_basis']='zero_based'
    scene['shot_id']=shot_id
    scene['reference_timestamp_seconds']=frame/FPS
    scene['characters_included']=False
    scene['environment_status']='CANDIDATE_PENDING_QA'
    receipt={'video_id':'VIDEO_01','frame':frame,'timestamp_seconds':frame/FPS,
             'shot_id':shot_id,'shot_frame_range':[start,end],'environment':environment,
             'car_state':state,'reference_sha256':REFERENCE_SHA256,
             'status':'ENVIRONMENT_CANDIDATE','quality_pass':False,
             'characters_included':False,'frame_independent':True,
             'pending_quality_items':['camera_and_asset_reference_comparison',
                                      'interaction_contact_qa','complete_environment_motion_qa']}
    if s23_static_diagnostic:
        receipt['s23_static_diagnostic_build']={
            'schema':'V01_S23_STATIC_DIAGNOSTIC_PREBUILD_EXCLUSION_01',
            'enabled':True,'frame_zero_based':frame,
            'excluded_builders':['legacy_s23_puff_streams','refine_departure_smoke',
                                 'build_departure_tire_deposits'],
            'production_history_guard_unchanged':True,
            'production_motion_callback_supplied':False,
        }
    if s23_joint_diagnostic:
        receipt['s23_joint_diagnostic_build']={
            'schema':'V01_S23_R15_JOINT_DIAGNOSTIC_PREBUILD_EXCLUSION_01',
            'enabled':True,'frame_zero_based':frame,
            'excluded_builders':['legacy_s23_puff_streams','refine_departure_smoke',
                                 'build_departure_tire_deposits'],
            'production_history_guard_unchanged':True,
            'production_motion_callback_supplied':False,
            'native_static_candidate_only':True,
        }
    if s23_physical_clock_diagnostic:
        from .departure_physical_native_r15 import BUILD_KEY, prebuild_contract
        receipt[BUILD_KEY] = prebuild_contract(frame)
    if shot_override is not None:
        receipt['transition_component']={
            'shot_override':shot_override,'absolute_reference_frame':frame,
            'evaluation_progress':raw_progress,'native_shot_range':[start,end],
            'transition_evaluation_range':([142,151] if production_onset else
                                          [139,152] if s07_uv_onset_diagnostic else [144,151]),
            'motion_basis':'CONTINUOUS_ABSOLUTE_FRAME_EVALUATION_NOT_HELD_STILL',
        }
        scene['transition_component_shot_override']=shot_override
    elif frame in PHONE_ROAD_BLEND_WEIGHTS:
        receipt['transition_recipe']={
            'type':'crossfade','range':[144,151],
            'from_shot':'V01_S07','to_shot':'V01_S08',
            'from_shot_override':7,'to_shot_override':8,
            'alpha':PHONE_ROAD_BLEND_WEIGHTS[frame],
            'weights_by_frame':{str(k):v for k,v in PHONE_ROAD_BLEND_WEIGHTS.items()},
            'weight_status':'CANDIDATE_VISUAL_ESTIMATE_NOT_RECOVERED_AUTHOR_ALPHA',
            'weight_basis':'Dense source143..152: visible phone/UI remnants and doubled skyline; native motion QA pending',
            'requires_final_composite':True,
        }
        receipt['pending_quality_items'].append('S07_S08_crossfade_same_frame_composite_qa')
    if s07_uv_onset_diagnostic:
        from car_references.infra.s07_uv_onset_diagnostic_r18 import SCHEMA, recipe
        declaration = {'schema':SCHEMA,'frame_zero_based':frame,
                       'diagnostic_only':True,'ordinary_activation':False,
                       'same_native_components_before_after':True,
                       'physical_scene_changes':False,'visual_pass':False,'motion_pass':False}
        receipt['s07_uv_onset_diagnostic'] = declaration
        receipt['pose_diagnostic_only'] = True
        scene['pose_diagnostic_only'] = True
        scene['s07_uv_onset_diagnostic_json'] = json.dumps(declaration,sort_keys=True)
        if shot_override is None:
            receipt['transition_recipe'] = recipe(frame)
    if production_onset:
        from car_references.infra.phone_road_transition_r21 import SCHEMA, recipe
        declaration={'schema':SCHEMA,'frame_zero_based':frame,
                     'ordinary_activation':True,'diagnostic_only':False,
                     'source_pixels_used':False,'visual_pass':False,'motion_pass':False}
        receipt['phone_road_transition_r21']=declaration
        scene['phone_road_transition_r21_json']=json.dumps(declaration,sort_keys=True)
        if shot_override is None:
            receipt['transition_recipe']=recipe(frame)
    if frame in BLACK_FRAMES:
        common.setup_lighting('night')
        for node in scene.world.node_tree.nodes:
            if node.type=='BACKGROUND':
                node.inputs['Color'].default_value=(0,0,0,1)
                node.inputs['Strength'].default_value=0
        cam=_camera((0,-2,1),(0,0,1),40)
        common.set_fade(1)
        common.add_title(cam,TITLE)
        receipt.update({'intentional_black_transition':True,'interactions':[],
                        'environment':'black_transition_title_retained','car_state':None})
        receipt['interaction_registry']=build_interaction_registry(receipt,scene)
        scene['interaction_registry_manifest']=json.dumps(receipt['interaction_registry'])
        return receipt

    if environment=='sunset_road':
        from .location_sunset_context import build_sunset_context
        from . import sunset_camera_r13
        location_data=build_sunset_context(calibration=sunset_camera_r13)
        receipt['sunset_world_context']=location_data['s08_context_diagnostics']
    elif shot==14:
        from .neon_registered_context_r14 import build_registered_context
        location_data=build_registered_context(common)
    else:
        location_data=common.build_location(environment) or {}
    if environment=='garage':
        from .garage_refinement import build_garage_refinement
        location_data.update(build_garage_refinement())
        receipt['garage_refinement']=location_data['garage_refinement_diagnostics']
        receipt['garage_reference_locators']=[{'object_id':ob.get('object_id',name),'role':ob.get('role'),'world_metres':list(ob.location),'frame_range':[start,end]} for name,ob in location_data['garage_reference_locators'].items()]
    if environment=='city_sale':
        receipt['city_surface_r13']=location_data['city_surface_r13']
        from .van_glass_refinement import refine_scene_vans
        receipt['van_glazing']=refine_scene_vans(frame)
        from .city_distance_refinement import build_city_distance_refinement
        receipt['city_distance_refinement']=build_city_distance_refinement(frame)
    if 'lookout_material' in location_data:
        receipt['lookout_material']=location_data['lookout_material']
    if 'native_neon_architecture' in location_data:
        receipt['native_neon_architecture']=location_data['native_neon_architecture']
    if shot==24 and 'reaction_tower_diagnostics' in location_data:
        receipt['reaction_tower_diagnostics']=location_data['reaction_tower_diagnostics']
    if shot==13:
        from .bridge_refinement import refine_bridge_deck
        receipt['bridge_deck_refinement']=refine_bridge_deck()
    mode={'garage':'garage','night_bridge':'night_bridge','neon_street':'neon',
          'mall_lot':'overcast','sunset_road':'sunset','beach':'beach',
          'campus':'day','city_sale':'day'}.get(environment,'golden')
    common.setup_lighting(mode,progress=u if environment=='beach' else 0)
    if shot==16:
        from .coastal_radiance_refinement import refine_coastal_camera_radiance
        receipt['coastal_radiance_refinement']=refine_coastal_camera_radiance(frame,scene.world)
    if scene.get('coastal_atmosphere_diagnostics_json'):
        receipt['coastal_atmosphere']=json.loads(scene['coastal_atmosphere_diagnostics_json'])
    if scene.get('golden_camera_sky_diagnostics_json'):
        receipt['golden_camera_sky']=json.loads(scene['golden_camera_sky_diagnostics_json'])
    position=(0.,0.,0.);yaw=0.;spin=0.;steer=0.
    camera_location=(0,-7,1.0);target=(0,0,1.3);lens=40.;roll=0.;focus=None;shift_y=0.
    extras={}
    smoke=[]
    if shot==1:
        from .opening_tracking_motion import opening_motion_state
        opening_state=opening_motion_state(frame)
        position=opening_state['position'];yaw=opening_state['yaw']
        spin=opening_state['wheel_spin'];steer=opening_state['steer']
        camera_location=opening_state['camera_location'];target=opening_state['target']
        lens=opening_state['lens'];roll=opening_state['roll'];shift_y=opening_state['shift_y']
        receipt['opening_coupled_camera_vehicle_state']=opening_state
    elif shot==2:
        from .location_rear_lookout import camera_pose,vehicle_pose
        rear_camera=camera_pose(frame);rear_vehicle=vehicle_pose(frame)
        position=rear_vehicle['location'];yaw=rear_vehicle['yaw']
        spin=rear_vehicle['wheel_spin'];steer=rear_vehicle['steer']
        camera_location=rear_camera['location'];target=rear_camera['target']
        lens=rear_camera['lens'];roll=rear_camera['roll'];shift_y=rear_camera['shift_y']
        focus=rear_camera['focus']
        receipt['rear_lookout_camera']=rear_camera;receipt['rear_lookout_vehicle']=rear_vehicle
    elif shot==3:
        # Fit the actual near-wheel centre/top/ground, lamp and nose; the old
        # azimuth put that wheel +226px and the nose +331px too far right.
        # Native shift keeps the source pole close to vertical and the ground
        # horizon above the observed final foot contact, instead of forcing
        # a false pole lean to accommodate a car-only upward camera fit.
        dolly=sample_street_motion(S03_DOLLY_KEYS,frame)[0]
        camera_location=(-3.611125,-2.812084+dolly,.634680)
        target=(.243061,-1.790778+dolly,.954339);lens=35;shift_y=.05
        receipt['S03_camera_motion_fit']={
            'reference_frames':[36,45,52,60,69],
            'world_y_dolly_keys':[[f,v[0]] for f,v in S03_DOLLY_KEYS],
            'native_F52_near_wheel_pixels':[191,1396],
            'native_F52_horizon_y':1206,
            'vertical_structure_kept_vertical':True,
            'status':'CANDIDATE_PENDING_GITHUB_CAMERA_AND_MOTION_QA'}
    elif shot in {4,6}:
        from .lookout_phone_bundle import camera_pose
        joint_phone_camera=camera_pose(frame,shot)
        camera_location=joint_phone_camera['location'];target=joint_phone_camera['target']
        lens=joint_phone_camera['lens_mm'];shift_y=joint_phone_camera['shift_y']
        focus=joint_phone_camera['focus_distance_m']
        receipt['joint_lookout_phone_camera']=joint_phone_camera
    elif shot in {5,7}:
        # R01 F101: the negative-X camera mirrored the observed front/side
        # ordering and put the car ~250 reference pixels too low.  Projecting
        # the source GLB vertices through the actual portrait gate gives
        # (263,822)..(948,1178) at 1080x1920 for this correction; reference
        # silhouette is approximately (240,838)..(956,1170).  The phone shots
        # photograph this same view and therefore share the corrected camera.
        camera_location=(3.25,-8.75,.72);target=(-.55,0,.77);lens=41
        if shot==7:
            camera_location=_add(camera_location,(.025*math.sin(u*math.pi*2),0,.015*math.sin(u*math.pi)))
            roll=.006*math.sin(u*math.pi*2)
            lens=52
    elif shot in {17,18}:
        from .photo_return_refinement import camera_pose as photo_return_camera_pose
        photo_return_camera=photo_return_camera_pose(frame)
        camera_location=photo_return_camera['location'];target=photo_return_camera['target']
        lens=photo_return_camera['lens'];roll=photo_return_camera['roll']
        shift_y=photo_return_camera['shift_y'];steer=photo_return_camera['steer']
        receipt['photo_return_camera']=photo_return_camera
    elif shot==8:
        position,yaw,spin,steer,camera_location,target,roll=_sunset_road_state(frame)
        from .sunset_joint_camera_r14 import LENS_MM,calibration_receipt
        lens=LENS_MM
        receipt['sunset_camera_candidate']=calibration_receipt()
        if frame == 142:
            from .sunset_onset_motion_r21 import calibration_receipt as onset_calibration
            receipt['sunset_camera_candidate']=onset_calibration(frame)
    elif shot==9:
        camera_location=(3.992,-6.973,1.463);target=(.205,-1.122,.508);lens=38
    elif shot==10:
        from .location_mall_context import camera_pose as mall_camera_pose
        mall_pose=mall_camera_pose(frame)
        camera_location=mall_pose['location'];target=mall_pose['target']
        lens=mall_pose['lens'];roll=mall_pose['roll'];shift_y=mall_pose['shift_y']
        receipt['mall_joint_camera_fit']=mall_pose
    elif shot==11:
        from .garage_camera_motion import camera_pose as garage_camera_pose
        garage_camera=garage_camera_pose(frame)
        camera_location=garage_camera['location'];target=garage_camera['target']
        lens=garage_camera['lens'];roll=garage_camera['roll'];shift_y=garage_camera['shift_y']
        receipt['garage_camera_motion']=garage_camera
    elif shot==12:
        from .repair_contacts import (S12_CAMERA_LOCATION,S12_CAMERA_TARGET,
                                      S12_LENS_MM,S12_SHIFT_Y)
        # Joint rigid-wheel/frustum fit preserves the source tire dimensions
        # and ground contact without moving it through the body panel.
        camera_location=S12_CAMERA_LOCATION;target=S12_CAMERA_TARGET
        lens=S12_LENS_MM;shift_y=S12_SHIFT_Y
    elif shot==13:
        from .bridge_motion_refinement import motion_receipt
        position,yaw,spin,steer=_bridge_vehicle_state(u)
        camera_location=(10.2,1.0,.22);target=(.2,0,.83);lens=35
        smoke.append((_bridge_rear_emitter(u),u,3.*max(.05,u),_bridge_rear_emitter))
        receipt['bridge_motion_fit']=motion_receipt(frame)
    elif shot==14:
        position=(0,-.18*u,0);spin=.18*u/.3208
        from .neon_registered_context_r14 import camera_pose as neon_camera_pose
        neon_camera=neon_camera_pose(frame)
        camera_location=neon_camera['location'];target=neon_camera['target']
        lens=neon_camera['lens'];roll=neon_camera['roll']
        focus=neon_camera['focus'];shift_y=neon_camera['shift_y']
        receipt['neon_registered_camera_r14']=neon_camera['diagnostics']
    elif shot==15:
        from .campus_relative_motion import camera_pose as campus_camera_pose
        campus_camera=campus_camera_pose(frame)
        camera_location=campus_camera['location'];target=campus_camera['target']
        lens=campus_camera['lens'];roll=campus_camera['roll']
        shift_y=campus_camera['shift_y'];focus=campus_camera['focus']
        receipt['campus_relative_camera_motion']=campus_camera['diagnostics']
    elif shot==16:
        position=(-.90,0,0)
        from .beach_camera_refinement import camera_pose as beach_camera_pose
        beach_camera=beach_camera_pose(frame)
        camera_location=beach_camera['location'];target=beach_camera['target']
        lens=beach_camera['lens'];roll=beach_camera['roll']
        shift_y=beach_camera['shift_y'];focus=beach_camera['focus']
    elif shot==19:
        from .cabin_camera_r13 import camera_pose as cabin_camera_pose
        cabin_camera=cabin_camera_pose(frame)
        camera_location=cabin_camera['location'];target=cabin_camera['target']
        lens=cabin_camera['lens'];roll=cabin_camera['roll']
        shift_y=cabin_camera['shift_y'];focus=cabin_camera['focus']
        receipt['cabin_camera_candidate']=cabin_camera
    elif shot==20:
        # Joint car + standing-owner fit.  The preceding car-only camera
        # required an implausibly short owner to place the observed head.
        camera_location=(3.20043,-2.02993,2.27669)
        target=(.97918,-.01349,1.13828);lens=49.3356
        receipt['standing_owner_scale_hypothesis']={
            'ground_world_z':.14,'body_height_m':1.76,
            'inferred_body_height_range_m':[1.70,1.85],
            'head_top_world_z':1.90,
            'reference_head_top_centre_pixels':[1070,485],
            'reference_hanging_hand_pixels':[850,1630],
            'head_top_projected_pixels':[1094,481],
            'hanging_hand_projected_pixels':[801,1624],
            'source_units':'metre scale inferred from verified E46; not recovered author units',
            'status':'NUMERIC_MANNEQUIN_CANDIDATE_PENDING_RENDERED_CONTACT_QA',
        }
    elif shot==21:
        from .cabin_close_registration_r14 import camera_pose as close_cabin_camera
        close_cabin=close_cabin_camera(frame)
        camera_location=close_cabin['location'];target=close_cabin['target']
        lens=close_cabin['lens'];roll=close_cabin['roll'];shift_y=close_cabin['shift_y']
        focus=close_cabin['focus'];receipt['s21_close_cabin_registration_r14']=close_cabin
    elif shot==22:
        from .departure_trajectory_r13 import launch_state
        launch=launch_state(frame);launch_camera=launch['camera']
        position=launch['location'];yaw=launch['yaw'];spin=launch['wheel_spin'];steer=launch['steer']
        # Joint door/ground/van fit. The previous 44mm car-only view placed
        # the source van's road contact almost on its horizon and ~160px low.
        # A wider, closer native view retains the primary near-door pins
        # without elevating the van or changing its scale between cuts.
        camera_location=launch_camera['location'];target=launch_camera['target']
        lens=launch_camera['lens'];shift_y=launch_camera['shift_y']
        receipt['departure_launch']=launch
        receipt['S22_grounded_camera_van_fit']={
            'reference_frames':[475,479,483,487,500,508,515,530,533],
            'van_road_z':0,'van_lane_x':-8.3,
            'van_scale_unchanged':True,'cross_cut_path_continuous':True,
            'low_confidence_A_roof_pin_residual_px':55,
            'remaining_S23_late_silhouette_residual':True,
            'status':'CANDIDATE_PENDING_NATIVE_SAME_FRAME_AND_MOTION_QA'}
    elif shot==23:
        # Observed departure is a broad slide out into the road, not a
        # straight forward move.  Directly authored yaw intentionally leads
        # the path during the tire-smoke moment; no physical sim is assumed.
        from .departure_trajectory_r13 import vehicle_state as departure_state, camera_pose as departure_camera
        departure=departure_state(frame);optics=departure_camera(frame)
        position=departure['location'];yaw=departure['yaw'];travel=departure['distance_m']
        spin=departure['wheel_spin'];steer=departure['steer']
        camera_location=optics['location'];target=optics['target'];lens=optics['lens']
        roll=optics['roll'];shift_y=optics['shift_y'];focus=optics['focus']
        if not exclude_s23_motion_history:
            smoke.append((_departure_rear_emitter(u),u,.72*6.,_departure_rear_emitter))
            smoke.append(((.5,-1.2,.07),u,.30*4.*(1-.40*u)))
        receipt['departure_motion_fit']={'vehicle':departure,'camera':optics,
            'reference_frames':[500,504,508,515,522,526,530,533],
            'status':'CANDIDATE_PENDING_NATIVE_CONTACTS_VISUAL_AND_ACTUAL_SPEED_QA',
            'native_history_and_road_support_guards_unchanged':True,
            'ordinary_road_physics_pass':False,'visual_pass':False,'motion_pass':False}
    elif shot==24:
        reaction=tuple(location_data.get('seller_reaction_stand',(2.1,-.3,.14)))
        from .reaction_context_refinement import camera_pose, camera_contract
        reaction_camera=camera_pose(frame)
        camera_location=reaction_camera['location'];target=reaction_camera['target']
        lens=reaction_camera['lens'];roll=reaction_camera['roll'];shift_y=reaction_camera['shift_y']
        receipt['reaction_camera_refinement']=camera_contract(frame)
        # Departure haze builds before the actual crash flash at F560.
        # Afterward dust and licensed detached mesh parts remain in the shot.
        if frame<=553:
            strength=_lerp(.20,1.12,_clamp((frame-534)/19))
        else:
            strength=_lerp(1.12,.14,_clamp((frame-553)/47))
        if strength:
            smoke.append(((reaction[0]-1.4,reaction[1]-.9,.1),u,strength))
        if frame>=568:
            smoke.append((_add(tuple(location_data.get('crash_origin',(2.1,3.2,.14))),
                               (0,.5,.08)),_clamp((frame-568)/54),.55))
        # Measured source luma jumps at560, then decays; no flash at570.
        scene.view_settings.exposure=.30*math.exp(-(frame-560)/3.5) if frame>=560 else 0.
        receipt['crash_impact_reference_frame']=560
        receipt['impact_exposure_status']='MODEST_CANDIDATE_ACCENT_PENDING_MOTION_QA'

    vehicle=build_vehicle(position,yaw,state,spin,steer) if state else None
    if vehicle:
        vehicle['root']['shot_id']=shot_id
        receipt['vehicle_diagnostics']=vehicle.get('diagnostics',{})
        if state=='clean':
            from .body_normal_refinement import refine_clean_door_normals
            receipt['clean_door_normal_refinement']=refine_clean_door_normals(vehicle)
            from .clean_front_fascia import refine_clean_front_fascia
            receipt['clean_front_fascia_refinement']=refine_clean_front_fascia(vehicle)
            from .caliper_normal_refinement import refine_clean_caliper_normals
            receipt['clean_caliper_winding']=refine_clean_caliper_normals(vehicle)
            from .clean_front_optical_refinement import refine_clean_front_optics
            receipt['clean_front_optical_refinement']=refine_clean_front_optics(vehicle)
            from .fog_diffuser_r13 import build_fog_inner_diffuser
            receipt['fog_inner_diffuser_r13']=build_fog_inner_diffuser(vehicle)
            from .rear_glass_tint_r13 import refine_rear_glass
            bpy.context.view_layer.update()
            receipt['rear_glass_tint_r13']=refine_rear_glass(vehicle)
            from .gear_material_r13 import refine_gear_knob_material
            receipt['gear_material_r13']=refine_gear_knob_material(vehicle)
            from .rear_lamp_surface_r13 import refine_rear_lamp_surfaces
            receipt['rear_lamp_surface_r13']=refine_rear_lamp_surfaces(vehicle)
            from .rear_lamp_diffusers_r13 import build_rear_chamber_diffusers
            receipt['rear_chamber_diffusers_r13']=build_rear_chamber_diffusers(vehicle)
            from .rear_chamber_material_r14 import refine_rear_chamber_material
            receipt['rear_chamber_material_r14']=refine_rear_chamber_material(vehicle)
        if state=='dirty':
            from .dirty_paint_refinement import refine_dirty_paint
            receipt['dirty_paint_refinement']=refine_dirty_paint(vehicle)
            from .dirty_state_material_refinement import refine_dirty_state_materials
            receipt['dirty_state_material_refinement']=refine_dirty_state_materials(vehicle)
            from .dirty_kidney_winding_refinement import refine_dirty_kidney_winding
            receipt['dirty_kidney_winding_refinement']=refine_dirty_kidney_winding(vehicle)
            from .maintenance_surface_readability_r15 import refine_dirty_mineral_pigments
            receipt['dirty_mineral_pigments_r15']=refine_dirty_mineral_pigments(vehicle)
    if shot==1 and vehicle:
        from .opening_tracking_motion import apply_opening_wheel_motion
        receipt['opening_tracking_motion']=apply_opening_wheel_motion(vehicle,frame)
        receipt['vehicle_diagnostics']=vehicle.get('diagnostics',{})
    if shot==2 and vehicle:
        from .location_rear_lookout import apply_s02_wheel_motion
        receipt['rear_lookout_wheel_motion']=apply_s02_wheel_motion(vehicle,frame)
        receipt['vehicle_diagnostics']=vehicle.get('diagnostics',{})
    if shot==13 and vehicle:
        from .bridge_motion_refinement import apply_wheel_motion
        receipt['bridge_wheel_motion']=apply_wheel_motion(vehicle,frame)
        receipt['vehicle_diagnostics']=vehicle.get('diagnostics',{})
    if shot==11 and vehicle:
        from .hand_props import build_s11_drill
        from .repair_contacts import attach_s11_drill_contact
        drill=build_s11_drill(frame,parent=vehicle['root'])
        receipt['repair_drill']=drill['diagnostics']
        extras.update(drill.get('anchors',{}))
        drill_contact=attach_s11_drill_contact(drill,vehicle)
        extras.update(drill_contact['anchors'])
        receipt['repair_drill_contact']=drill_contact['diagnostics']
        receipt['pending_quality_items'].append('drill_high_wheel_arch_contact_and_grip_qa')
    if shot==12 and vehicle:
        from .repair_contacts import apply_s12_repair_motion
        wheel_contact=apply_s12_repair_motion(frame,vehicle)
        extras.update(wheel_contact['anchors'])
        receipt['repair_wheel_motion']=wheel_contact['diagnostics']
        from .repair_state_refinement import refine_repair_state
        repair_state=refine_repair_state(vehicle)
        extras.update(repair_state['anchors'])
        receipt['repair_state_refinement']=repair_state['diagnostics']
        receipt['vehicle_diagnostics']=vehicle.get('diagnostics',{})
    if shot in (22,23) and vehicle:
        from .departure_wheel_motion_r13 import apply_wheel_motion
        receipt['departure_individual_wheel_motion']=apply_wheel_motion(vehicle,frame)
        receipt['vehicle_diagnostics']=vehicle.get('diagnostics',{})
    cam=_camera(camera_location,target,lens,roll,focus,shift_y)
    if shot==16:
        # This helper verifies the real camera; lighting/world creation
        # earlier in this builder deliberately precedes camera construction.
        bpy.context.view_layer.update()
        from .coastal_incident_source_r17 import refine_incident_cloud_source
        receipt['coastal_incident_source_r17']=refine_incident_cloud_source(frame,scene.world)
    if shot==24:
        from .reaction_world_details import refine_reaction_world
        receipt['reaction_world_details']=refine_reaction_world(frame,cam)
    if shot==16:
        from .beach_camera_refinement import refine_beach_context
        receipt['beach_camera_refinement']=refine_beach_context(frame,cam)
        from .coastal_finishing import refine_coastal_finishing
        receipt['coastal_finishing']=refine_coastal_finishing(frame,scene)
    if shot==15 or shot in {19,20,21,22,23,24}:
        from .day_light_refinement import refine_day_light
        receipt['day_light_refinement']=refine_day_light(shot,frame)
    if shot==15:
        from .location_campus import refine_campus_appearance
        receipt['campus_appearance']=refine_campus_appearance(frame)
    if shot in {9,10}:
        from .mall_lighting_refinement import refine_mall_lighting
        receipt['mall_lighting_refinement']=refine_mall_lighting(shot)
    if shot in {11,12}:
        from .garage_emitter_reconciliation import reconcile_garage_emitters
        receipt['garage_emitter_contribution']=reconcile_garage_emitters(frame,shot)
        from .maintenance_surface_readability_r15 import redistribute_garage_floor_return
        receipt['garage_floor_return_r15']=redistribute_garage_floor_return(frame,shot)
    if shot==13:
        from .bridge_lighting_refinement import refine_bridge_lighting
        receipt['bridge_lighting_refinement']=refine_bridge_lighting(vehicle,frame,shot)
        from .bridge_context_refinement import refine_bridge_context
        receipt['bridge_context_refinement']=refine_bridge_context(frame)
    if early_s08_static:
        if early_s08_production:
            from .sunset_onset_environment_r21 import apply_static_environment
            receipt['sunset_onset_environment_r21']=apply_static_environment(scene,cam,location_data,vehicle,frame)
        else:
            from .sunset_early_transition_r19 import apply_static_environment
            receipt['sunset_early_transition_r19']=apply_static_environment(scene,cam,location_data,vehicle,frame)
    if shot==8 and not early_s08_static:
        from .sunset_sky import refine_sunset_sky
        receipt['sunset_sky_refinement']=refine_sunset_sky(cam)
        from .sunset_physical_sky_alignment import refine_sunset_physical_sky
        receipt['sunset_physical_sky_alignment']=refine_sunset_physical_sky(frame)
    # Actual component shot owns this hook.  F144--151 also build an outgoing
    # S07 component; numeric frame range alone must not apply S08 weather there.
    if shot in {8,15} and not early_s08_static:
        from .clean_reflection_environment_refinement import refine_clean_reflection_environment
        receipt['clean_reflection_environment']=refine_clean_reflection_environment(frame)
    if shot==8 and not early_s08_static:
        from .sunset_joint_field_r14 import refine_sunset_joint_field
        receipt['sunset_joint_field_r14']=refine_sunset_joint_field(frame)
        from .sunset_road_albedo_r13 import refine_sunset_road_albedo
        receipt['sunset_road_albedo_r13']=refine_sunset_road_albedo(frame)
        from .sunset_road_warm_material_r14 import apply_warm_road_material
        receipt['sunset_road_warm_material_r14']=apply_warm_road_material(frame)
        from .sunset_left_bank_r13 import refine_sunset_left_bank
        receipt['sunset_left_bank_r13']=refine_sunset_left_bank(location_data,frame)
        from .sunset_reflected_fill_r15 import apply_sunset_reflected_fill
        receipt['sunset_reflected_fill_r15']=apply_sunset_reflected_fill(frame)
    if shot==15:
        from .campus_outward_field_r14 import refine_campus_outward_field
        receipt['campus_outward_field_r14']=refine_campus_outward_field(frame)
    if shot in {4,6}:
        from .lookout_phone_bundle import actor_guides
        if shot==6:
            cam.data.dof.aperture_fstop=joint_phone_camera['aperture_fstop']
        guide_aliases={'owner_s06_eyes_mid':'owner_s06_eye_midpoint',
                       'owner_s06_shoulder_left':'owner_s06_left_shoulder',
                       'owner_s06_shoulder_right':'owner_s06_right_shoulder'}
        for name,guide in actor_guides(frame,shot).items():
            name=guide_aliases.get(name,name)
            extras[name]=_interaction(name,guide['world_m'],shot_id,start,end,
                                      role=guide['role'])
            extras[name]['contact_inference']='Joint20cm phone/camera structural candidate; final anatomy and contact unapproved'
    if shot==14:
        from .neon_registered_context_r14 import configure_depth_of_field
        receipt['neon_native_depth_of_field']=configure_depth_of_field(cam)
        from .neon_depth_layers_r15 import refine_neon_depth_layers
        receipt['neon_depth_layers_r15']=refine_neon_depth_layers(frame,shot)
    if shot in {1,2,3,4,6}:
        if shot in {4,6}:
            from .lookout_phone_bundle import build_shared_context
            receipt['lookout_shot_context']=build_shared_context(frame,shot,cam)
        elif shot==2:
            from .location_rear_lookout import build_s02_background
            receipt['lookout_shot_context']=build_s02_background(frame,cam)
        else:
            from .location_lookout_context import build_lookout_context
            receipt['lookout_shot_context']=build_lookout_context(shot,cam)
        if scene.get('lookout_signs_native_fit_json'):
            receipt['lookout_sign_native_fit']=json.loads(scene['lookout_signs_native_fit_json'])
        if shot in {1,3}:
            from .lookout_surface_details import build_lookout_surface_details
            receipt['lookout_near_surface_details']=build_lookout_surface_details(shot)
        if shot==1:
            from .opening_atmosphere import refine_opening_atmosphere
            receipt['opening_atmosphere']=refine_opening_atmosphere(cam)
        if shot in {1,2}:
            from .opening_context_refinement import build_opening_context_refinement
            receipt['opening_context_refinement']=build_opening_context_refinement(frame,shot,cam)
    if shot in {17,18}:
        from .photo_return_refinement import build_photo_return_context
        receipt['photo_return_refinement']=build_photo_return_context(frame,cam)
        from .photo_return_context_r13 import refine_photo_return_context
        receipt['photo_return_context_r13']=refine_photo_return_context(frame,receipt['photo_return_refinement'])
    if shot==9:
        from .mall_open_lot_refinement import refine_mall_open_lot
        receipt['mall_open_lot_refinement']=refine_mall_open_lot(cam,frame,shot=9)
        from .mall_camera_motion_refinement import apply_camera_motion
        receipt['mall_camera_motion']=apply_camera_motion(cam,frame)
    if shot==10:
        from .location_mall_context import build_mall_context
        mall_context=build_mall_context(shot,cam,frame)
        receipt['mall_native_context']=mall_context
        for anchor in mall_context['interaction_locators']:
            obj=bpy.data.objects[anchor['object_id']]
            obj['reference_frame_start']=anchor['range'][0]
            obj['reference_frame_end']=anchor['range'][1]
            obj['coordinate_space']='world'
            extras['owner_s10_'+anchor['role']]=obj
        receipt['pending_quality_items'].append('S10_photographic_poster_asset_and_joint_camera_pose_qa')
    if shot in {9,10}:
        from .mall_appearance_refinement import refine_mall_appearance
        receipt['mall_appearance_refinement']=refine_mall_appearance(cam,frame,shot)
    if shot==8 and vehicle:
        receipt['native_motion_blur']=_s08_native_motion_blur(scene,cam,vehicle,frame)
        from .s08_source_header_r15 import build_s08_source_header
        receipt['s08_source_header_r15']=build_s08_source_header(frame,vehicle)
        from .s08_roof_lining_r16 import build_s08_roof_lining
        receipt['s08_roof_lining_r16']=build_s08_roof_lining(frame,vehicle)
    if shot in {19,21}:
        cam.data.clip_start=.006
        receipt['cabin_lighting']=common.cabin_bounce_fill()
        from .cabin_overhead_refinement import build_cabin_overhead
        receipt['cabin_overhead']=build_cabin_overhead(frame,vehicle)
        from .cabin_inner_trim_refinement import refine_cabin_inner_trim
        receipt['cabin_inner_trim']=refine_cabin_inner_trim(frame,vehicle)
        from .cabin_housing_visibility_refinement import refine_cabin_housing_visibility
        receipt['cabin_housing_visibility']=refine_cabin_housing_visibility(frame,vehicle)
        scene['interior_camera_requires_pillar_and_roof_occlusion_qa']=True
    for emission in smoke:
        origin,age,strength=emission[:3]
        before_smoke=set(bpy.data.objects) if shot in {13,23} else None
        if len(emission)==4:
            common.add_smoke(origin,age,strength,origin_at_phase=emission[3])
        else:
            common.add_smoke(origin,age,strength)
        if shot==23:
            new_puffs=[obj for obj in bpy.data.objects
                       if obj not in before_smoke and 'birth_phase' in obj]
            for obj in new_puffs:
                obj.scale=tuple(v*2.2 for v in obj.scale)
                obj['reference_smoke_radius_scale']=2.2
            receipt.setdefault('departure_smoke_native_streams',[]).append({
                'origin_world':list(origin),'radius_scale':2.2,'strength':strength,
                'emitter_history':len(emission)==4,'native_puff_count':len(new_puffs),
                'basis':'Actual R05 F515/F522/F530 foreground plume was optically too thin',
                'status':'CANDIDATE_PENDING_CONTINUOUS_DEPARTURE_QA'})
        if shot==13:
            # R05 F258's visible puffs were small/low and optically thin;
            # most older large puffs were already outside the right edge.
            # Scale only this newly created stream. Birth positions, ages,
            # camera, car and every other shot retain their existing values.
            puff_records=[]
            for obj in bpy.data.objects:
                if obj in before_smoke or 'birth_phase' not in obj:
                    continue
                obj.scale=tuple(v*2. for v in obj.scale)
                obj['reference_smoke_radius_scale']=2.
                obj['reference_smoke_strength_multiplier']=3.
                record={'object_id':obj.name,'birth_phase':obj['birth_phase'],
                        'age_phase':obj['age_phase'],'world_location':list(obj.location),
                        'volume_scale':list(obj.scale)}
                if obj.data.materials and obj.data.materials[0].use_nodes:
                    shader=next((n for n in obj.data.materials[0].node_tree.nodes
                                 if n.bl_idname=='ShaderNodeVolumePrincipled'),None)
                    if shader and shader.inputs['Density'].links:
                        multiplier=shader.inputs['Density'].links[0].from_node
                        record['density_multiplier_before_noise']=multiplier.inputs[1].default_value
                puff_records.append(record)
            receipt['bridge_smoke_native_parameters']={
                'radius_scale':2.,'strength_multiplier':3.,'current_strength':strength,
                'emission_age':age,'historical_birth_positions_preserved':True,
                'source_run_frame':'R05 / F258; camera unchanged',
                'puffs':puff_records,
                'status':'CANDIDATE_REQUIRES_F258_AND_249_261_MOTION_QA'}
            from .bridge_refinement import refine_bridge_smoke
            from .bridge_motion_refinement import front_tire_emitter
            new_puffs=[obj for obj in bpy.data.objects
                       if obj not in before_smoke and 'birth_phase' in obj]
            receipt['bridge_smoke_native_parameters']['legacy_before_refinement']=True
            receipt['bridge_smoke_refinement']=refine_bridge_smoke(
                new_puffs,u,_bridge_rear_emitter,camera=cam,
                tire_emitters_at_phase=_bridge_rear_tire_emitters,
                front_emitter_at_phase=front_tire_emitter)
    if shot==23:
        from .approach_yaris_refinement import refine_approaching_car
        from .city_facade_refinement import refine_city_facade
        if not exclude_s23_motion_history:
            from .departure_smoke_vdb import refine_departure_smoke
            receipt['departure_smoke_refinement']=refine_departure_smoke(
                cam,frame,_departure_pose,
                legacy_diagnostics=receipt.get('departure_smoke_native_streams'))
        receipt['approaching_compact_car']=refine_approaching_car(cam,frame)
        receipt['city_facade_refinement']=refine_city_facade(cam,frame)
        if not exclude_s23_motion_history:
            from .departure_contact_history import build_departure_tire_deposits
            deposits=build_departure_tire_deposits(
                frame,vehicle,
                lambda absolute_frame:_departure_pose((absolute_frame-500)/33.))
            receipt['departure_contact_history']=deposits['diagnostics']
            from .departure_support_observer_r15 import observe_departure_support
            receipt['departure_highest_surface_observation']=observe_departure_support(scene,vehicle,frame)
    if shot==24:
        debris=build_crash_debris(frame,origin=tuple(location_data.get('crash_origin',(2.1,3.2,.14))))
        receipt['crash_debris']=debris['diagnostics']
        from .crash_atmosphere_refinement import refine_crash_atmosphere
        legacy_crash_atmosphere=_crash_atmosphere(cam,frame,reaction)
        receipt['crash_atmosphere']=refine_crash_atmosphere(
            cam,frame,reaction,legacy_diagnostics=legacy_crash_atmosphere)
        from .crash_preimpact_smoke import refine_preimpact_smoke
        receipt['crash_preimpact_smoke']=refine_preimpact_smoke(cam,frame,reaction)
        extras.update({'crash_'+name:obj for name,obj in debris.get('anchors',{}).items()})
        receipt['pending_quality_items'].append('crash_flash_piece_trajectory_and_settling_qa')

    # Structural placement only: none of these empties render.
    for name,position_extra in [
        ('front_bumper_owner_path',sample_street_motion(S03_OWNER_FOOT_KEYS,frame)
                                    if shot==3 else (-.1,-3.15,0)),
        ('photo_crouch',(-.10,-3.20,0) if shot==6 else (-2.25,-3.9,0)),
        ('repair_kneel',(-1.45,-1.35,0)),
        ('repair_front_contact',(-.81,-1.47,.43)),
        ('graduation_stand',tuple(location_data.get('graduation_stand',(2.4,-2,0)))),
        ('beach_sit',tuple(location_data.get('beach_sit',(1.6,2,0)))),
        ('rear_panel_touch',(.15,1.65,.75)),
        ('seller_stand',(1.97916,-.34048,.14) if shot==20 else tuple(location_data.get('seller_stand',(2.1,-.3,0)))),
        ('seller_cash',(1.82,-.40,1.19) if shot==20 else tuple(location_data.get('seller_cash',(1.72,-.05,1.24)))),
        ('seller_reaction_stand',tuple(location_data.get('seller_reaction_stand',(2.1,-.3,.14)))),
    ]:
        applies={
            'front_bumper_owner_path':{3,4},'photo_crouch':{5,6,7,17,18},
            'repair_kneel':{11},'repair_front_contact':{11},'graduation_stand':{15},
            'beach_sit':{16},'rear_panel_touch':{16},'seller_stand':{19,20,21,22,23},
            'seller_cash':{19,20,21},'seller_reaction_stand':{24},
        }[name]
        if shot in applies and name not in extras:
            if name=='photo_crouch' and shot==6:
                from .lookout_portrait import S06_CROUCH_FLOOR
                position_extra=S06_CROUCH_FLOOR
            extras[name]=_interaction(name,position_extra,shot_id,start,end)
    if shot==3:
        extras['owner_s03_head_guide']=_interaction(
            'owner_s03_head_guide',sample_street_motion(S03_OWNER_HEAD_KEYS,frame),
            shot_id,start,end,role='observed_screen_head_track_at_inferred_height_1.8m')
        extras['front_bumper_owner_path']['contact_inference']=(
            'F69 visible foot (720,1450) backprojected to ground; earlier shoe toes '
            'can be visible while heel/sole support is partly hidden by splitter; '
            'legacy earlier depth is inferred from1.8m head guide, pending pose integration')
    if shot==20:
        extras['seller_head_top']=_interaction('seller_head_top',(1.97916,-.34048,1.90),shot_id,start,end,
                                               role='inferred_1.76m_actor_head_top')
        extras['seller_hanging_hand']=_interaction('seller_hanging_hand',(1.85916,-.49048,.86),shot_id,start,end)
        extras['buyer_s20_forearm_contact']=_interaction('buyer_s20_forearm_contact',(.83,.05,.86),shot_id,start,end,
                                                        parent=vehicle['root'],role='observed_driver_window_sill_contact')
    for name,local in [('driver_seat',(.37,.05,.50)),('passenger_seat',(-.37,.05,.50)),
                       ('steering_wheel',(.36,-.62,.88)),('driver_window',(.80,-.10,1.01)),
                       ('buyer_elbow_sill',(.83,-.10,.84))]:
        _fallback_vehicle_anchor(vehicle,name,local,shot_id,start,end,extras)

    if shot==16:
        from .beach_contacts import refine_s16_contacts
        receipt['beach_contact_refinement']=refine_s16_contacts(frame,vehicle,extras)
    if shot==11:
        from .garage_support_guides import build_s11_ground_support_guides
        supports=build_s11_ground_support_guides(frame)
        extras.update(supports['anchors'])
        receipt['garage_support_guides']=supports['diagnostics']

    if shot in {3,4,5,6}:
        if shot in {3,5}:
            from .physical_phone import build_s03_s05_phone
            from .physical_phone_contacts import bind_physical_phone_contacts
            held_phone=build_s03_s05_phone(frame,shot=shot)
            receipt['physical_phone_contacts']=bind_physical_phone_contacts(frame,shot,held_phone,extras)
        else:
            from .lookout_phone_bundle import build_phone
            held_phone=build_phone(frame,shot)
        extras.update(held_phone['anchors'])
        receipt['handheld_phone']=held_phone['diagnostics']
        if shot in {4,6}:
            from .portrait_lookout_refinement import refine_portrait_lookout
            from .lookout_phone_bundle import preserve_camera_sky
            receipt['portrait_lookout_refinement']=refine_portrait_lookout(frame,shot,held_phone)
            receipt['joint_lookout_camera_sky']=preserve_camera_sky(shot)
        receipt['pending_quality_items'].append('handheld_phone_geometry_pose_and_future_grip_qa')
    if shot in {19,20,21}:
        from .remaining_hand_props import build_seller_cash
        held_cash=build_seller_cash(frame,shot=shot)
        extras.update(held_cash['anchors'])
        # Keep one physical anchor, rather than an obsolete approximate point.
        obsolete=extras.get('seller_cash')
        if obsolete is not None:bpy.data.objects.remove(obsolete,do_unlink=True)
        extras['seller_cash']=held_cash['anchors']['seller_cash_grip_left']
        receipt['seller_cash_bundle']=held_cash['diagnostics']
        receipt['pending_quality_items'].append('seller_cash_bundle_pose_and_future_grip_qa')
    elif shot==24:
        from .reaction_cash_r15 import build_reaction_cash
        held_cash=build_reaction_cash(frame,scene)
        extras.update(held_cash['anchors'])
        extras['seller_cash']=held_cash['anchors']['seller_cash_grip_left']
        receipt['seller_cash_bundle']=held_cash['diagnostics']
        receipt['pending_quality_items'].append('s24_retained_cash_shared_actor_scale_and_finger_contact_qa')

    phone_info=None
    if shot==7:
        from .listing_phone_motion_refinement import build_listing_phone
        phone_info=build_listing_phone(frame,cam)
        extras.update(phone_info['anchors'])
        receipt['handheld_phone']=phone_info['diagnostics']
        receipt['pending_quality_items'].append('rigid_listing_phone_ui_capture_native_contacts_and_continuous_transition_qa')
    elif shot in (17,18):
        from .photo_return_camera_motion import apply_camera_motion
        from .photo_phone_refinement import build_photo_phone
        receipt['photo_return_optical_camera']=apply_camera_motion(cam,frame)
        roll=receipt['photo_return_optical_camera']['pose']['roll']
        phone_info=build_photo_phone(frame,cam,optical_retarget=True)
        receipt['photo_phone_state']=json.loads(scene['photo_phone_refinement_json'])
        if phone_info:
            extras.update(phone_info['anchors'])
            receipt['handheld_phone']=phone_info['diagnostics']
            receipt['pending_quality_items'].append('rigid_photo_phone_entry_ui_retained_capture_and_anatomical_grip_qa')
    if phone_info:
        from .phone_ui_outline_font_r13 import apply_phone_ui_outline_font
        receipt['phone_ui_outline_font_r13']=apply_phone_ui_outline_font(phone_info,frame)
        extras['phone_camera']=phone_info['camera']
        receipt['phone_screen_render']='REQUIRES_SAME_FRAME_BLENDER_AUXILIARY_PASS'

    if shot in {1,2,3,4,5,6,7,17,18}:
        from .lookout_sky_refinement import refine_lookout_camera_sky
        receipt['lookout_camera_sky']=refine_lookout_camera_sky(frame,shot,cam,common.ASSETS)

    if 383 <= frame <=402:
        from .currency_optical_layer import make_currency_camera, declare_currency_layer
        fx_camera=make_currency_camera(frame,cam)
        bills=_money_burst(fx_camera,frame)
        receipt['currency_optical_layer']=declare_currency_layer(frame,fx_camera,bills)
        if scene.get('money_motion_diagnostics_json'):
            receipt['money_motion']=json.loads(scene['money_motion_diagnostics_json'])
        receipt['pending_quality_items'].append('licensed_banknote_burst_reference_motion_qa')
        if bills:
            # Finishing must subtract a native note mask from title alpha.
            # This declares the layer order; it does not claim the driver has
            # consumed that mask until its finishing receipt proves it.
            scene['title_occlusion_pass_index']=TITLE_OCCLUDER_PASS_INDEX
            scene['title_occluder_objects']=json.dumps([ob.name for ob in bills])
            receipt['title_foreground_occlusion']={
                'object_index':TITLE_OCCLUDER_PASS_INDEX,
                'object_names':[ob.name for ob in bills],
                'required_order':'beauty_then_title_with_alpha_times_one_minus_note_mask',
                'status':'REQUIRES_NATIVE_INDEX_MASK_CONSUMPTION',
            }
            receipt['pending_quality_items'].append('currency_occludes_title_mask_qa')
        from ..infra.currency_display_wipe import declare as declare_display_white
        white_edit = declare_display_white(scene,frame)
        if white_edit is not None:
            # The source edit mixes displayed RGB. A translucent linear
            # plane changes colour through AgX and cannot reproduce it.
            # The GitHub driver preserves the native FX proof and finishes
            # this measured edit from same-render native image branches.
            receipt['currency_display_wipe']=white_edit
            receipt['pending_quality_items'].append('measured_display_white_and_currency_boundary_motion_qa')
        elif 388 <= frame <= 392:
            # Emission1 becomes mid-gray under AgX; source uncovered pixels
            # are near253.  Raise only the opaque flash field, never the
            # following transparent cabin field or any scene light.
            _camera_plane(cam,'Money transition white field',.51,(1,1,1),16)
            for node in scene.node_tree.nodes:
                if node.type=='GLARE':node.mute=True
            receipt['white_field_glare_bypassed']=True
            receipt['opaque_white_native_field']={
                'range':[388,392],'emission_strength_candidate':16,
                'reference_uncovered_median_rgb':[253,253,253],
                'camera_rays_only':True,'currency_in_front':True,
                'status':'CANDIDATE_PENDING_DISPLAY_TRANSFORM_QA'}
        if scene.get('auxiliary_exclude_prefixes'):
            prefixes=json.loads(scene['auxiliary_exclude_prefixes'])
            scene['auxiliary_exclude_prefixes']=json.dumps(prefixes+['Money'])
    fade=_fade_for(frame,row)
    # These source fades are edit opacity in display RGB, not exposure.
    # The GitHub driver applies the scalar before the independent title.
    common.set_fade(1.)
    scene['reference_display_fade_factor']=fade
    scene['reference_display_fade_requires_finishing']=fade<1.
    receipt['display_fade_factor']=fade
    if not 388<=frame<=392:
        _title_independent_fade(cam,1.)
    receipt['title_sharp_overlay_required']=bool(scene.get('title_requires_sharp_overlay',False))
    if vehicle and state=='clean':
        from .front_intake_geometry import refine_front_intake_geometry
        receipt['front_intake_geometry']=refine_front_intake_geometry(vehicle)
        from .front_widebody_r13 import apply_front_widebody_candidate
        receipt['front_widebody_r13']=apply_front_widebody_candidate(vehicle)
        # Apply after the physical intake derivative has inherited the source
        # paint, so every effective body/intake slot gets the same candidate.
        from .clean_coat_refinement import refine_clean_coat
        receipt['clean_coat_refinement']=refine_clean_coat(vehicle)
        if shot==8:
            # The shot-specific derivative requires the inherited R13C
            # material, including the late-created intake paint slots.
            if early_s08_static:
                if early_s08_production:
                    from .sunset_onset_environment_r21 import apply_paint_layer, DECLARATION
                else:
                    from .sunset_early_transition_r19 import apply_paint_layer, DECLARATION
                receipt['sunset_paint_layer_r15']=apply_paint_layer(scene,vehicle,frame)
                receipt['sunset_onset_environment_r21' if early_s08_production
                        else 'sunset_early_transition_r19']=json.loads(scene[DECLARATION])
            else:
                from .sunset_paint_layer_r15 import refine_sunset_paint_layer
                receipt['sunset_paint_layer_r15']=refine_sunset_paint_layer(vehicle,frame)
        receipt['vehicle_diagnostics']=vehicle.get('diagnostics',{})
    receipt['interactions']=_export_interactions(vehicle,extras,shot_id,start,end)
    receipt['vehicle_transform']={'location':list(position),'yaw_radians':yaw,
        'wheel_spin_radians':spin,'steer_radians':steer,'axes':'front=-Y,left=+X,up=+Z'} if vehicle else None
    receipt['camera']={'location':list(cam.location),'rotation_euler':list(cam.rotation_euler),
        'rotation_mode':cam.rotation_mode,
        'rotation_quaternion':list(cam.rotation_quaternion) if cam.rotation_mode=='QUATERNION' else None,
        'lens_mm':cam.data.lens,'sensor_fit':cam.data.sensor_fit,
        'sensor_height_mm':cam.data.sensor_height,
        'shift_x':cam.data.shift_x,'shift_y':cam.data.shift_y,
        'local_optical_axis_roll_radians':roll,'calibration':'CANDIDATE'}
    receipt['fade_factor']=fade
    receipt['palm_geometry']=[json.loads(obj['pwa_geometry_diagnostics_json'])
        for obj in scene.objects if obj.get('pwa_geometry_diagnostics_json')]
    scene['interaction_manifest']=json.dumps(receipt['interactions'])
    receipt['interaction_registry']=build_interaction_registry(receipt,scene)
    scene['interaction_registry_manifest']=json.dumps(receipt['interaction_registry'])
    return receipt
