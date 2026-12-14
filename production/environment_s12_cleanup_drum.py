"""Native, floor-supported metal drum for the observed cleanup layout.

The source shows a horizontal open metal drum during the294--311 layout, removed
at312. The inherited rectangular tub is the wrong object class. This bounded
replacement is constructed in scene metres from the measured silhouette and
end-cap view. It uses no reference pixels, generated images, or actor geometry.
Early263--293 layout and the original removal cut are preserved.
"""
import math

VERSION = 's12-horizontal-cleanup-drum-02-candidate'
ROOT_NAME = 'EnvironmentMaster.CleanupDrum'
BODY_NAME = ROOT_NAME + '.Shell'
CENTER_XY = (1.427331627850322, 8.049342089669816)
RADIUS = .28080182116287156
LENGTH = .7235230779234277
YAW = .19357137045401054
HOOP_RELIEF = .008
VISIBLE_RANGE = (294, 311)


def _visibility(obj, visible_range):
    first, last = visible_range
    for frame, hidden in ((263, True), (first-1, True), (first, False),
                          (last, False), (last+1, True), (335, True)):
        obj.hide_render = hidden
        obj.hide_viewport = hidden
        obj.keyframe_insert('hide_render', frame=frame)
        obj.keyframe_insert('hide_viewport', frame=frame)
    for curve in obj.animation_data.action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = 'CONSTANT'


def _material(name, base, lighter, metallic, roughness):
    import bpy
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    bsdf = nodes.get('Principled BSDF')
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 8
    noise.inputs['Detail'].default_value = 4
    noise.inputs['Roughness'].default_value = .72
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = .22
    ramp.color_ramp.elements[0].color = (*base, 1)
    ramp.color_ramp.elements[1].position = .78
    ramp.color_ramp.elements[1].color = (*lighter, 1)
    links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    fine = nodes.new('ShaderNodeTexNoise')
    fine.inputs['Scale'].default_value = 85
    fine.inputs['Detail'].default_value = 2
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .22
    bump.inputs['Distance'].default_value = .0014
    links.new(fine.outputs['Fac'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return material


def _lathe(scene, root, name, profile, material, caps=False, count=64, inward=False, smooth=True):
    """A rigid surface of revolution along the horizontal drum axis."""
    import bpy
    vertices = [(x, r*math.cos(k*math.tau/count), r*math.sin(k*math.tau/count))
                for x, r in profile for k in range(count)]
    faces = []
    for row in range(len(profile)-1):
        for k in range(count):
            nxt = (k+1) % count
            faces.append((row*count+k, row*count+nxt,
                          (row+1)*count+nxt, (row+1)*count+k))
    if caps:
        faces.append(tuple(reversed(range(count))))
        faces.append(tuple((len(profile)-1)*count+k for k in range(count)))
    if inward:
        faces = [tuple(reversed(face)) for face in faces]
    mesh = bpy.data.meshes.new(name + '.Mesh')
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.parent = root
    for polygon in mesh.polygons:
        polygon.use_smooth = smooth and len(polygon.vertices) == 4
    _visibility(obj, VISIBLE_RANGE)
    return obj


def prepare_s12_cleanup_drum(scene, scene_id):
    if scene_id != 'S12':
        return None
    import bpy
    if scene.get('master_s12_cleanup_drum_revision') == VERSION:
        return {'version': VERSION, 'already_prepared': True}
    if ROOT_NAME in scene.objects:
        raise ValueError('Unexpected existing cleanup drum; do not replace an unverified asset')
    old = [ob for ob in scene.objects if ob.name.startswith('V4 cleanup tub ')]
    if len(old) != 13 or any(ob.type != 'MESH' for ob in old):
        raise ValueError(('Unexpected inherited tub hierarchy', [ob.name for ob in old]))
    frame, subframe = scene.frame_current, scene.frame_subframe
    # The source's294 layout cut already changes apparatus/car placement. Do
    # not invent a shape morph within a continuous exposure or change early art.
    original = {}
    for value in (263, 293, 294, 311, 312, 335):
        scene.frame_set(value)
        original[value] = {ob.name: (ob.hide_render, ob.hide_viewport) for ob in old}
    for ob in old:
        for value in (263, 293, 294, 311, 312, 335):
            hidden = (True, True) if value in (294, 311) else original[value][ob.name]
            ob.hide_render, ob.hide_viewport = hidden
            ob.keyframe_insert('hide_render', frame=value)
            ob.keyframe_insert('hide_viewport', frame=value)
        for curve in ob.animation_data.action.fcurves:
            if curve.data_path in ('hide_render', 'hide_viewport'):
                for point in curve.keyframe_points:
                    point.interpolation = 'CONSTANT'
    # Actual source294/298/303/308/310 shows clear floor beneath the drum.
    # This inherited discarded cover incorrectly appeared as a rusty tray.
    # Preserve its early layout and original removal312, remove only294--311.
    cover = scene.objects['V2 discarded near cast iron cover']
    original_cover = {}
    for value in (263, 293, 294, 311, 312, 335):
        scene.frame_set(value)
        original_cover[value] = (cover.hide_render, cover.hide_viewport)
    for value in (263, 293, 294, 311, 312, 335):
        hidden = (True, True) if value in (294, 311) else original_cover[value]
        cover.hide_render, cover.hide_viewport = hidden
        cover.keyframe_insert('hide_render', frame=value)
        cover.keyframe_insert('hide_viewport', frame=value)
    for curve in cover.animation_data.action.fcurves:
        if curve.data_path in ('hide_render', 'hide_viewport'):
            for point in curve.keyframe_points:
                point.interpolation = 'CONSTANT'
    root = bpy.data.objects.new(ROOT_NAME, None)
    scene.collection.objects.link(root)
    root.location = (*CENTER_XY, RADIUS + HOOP_RELIEF)
    root.rotation_euler.z = YAW
    root['construction'] = 'open horizontal galvanised metal drum; two raised rolling hoops support on real foundation'
    root['source_observation'] = '294–311 cylindrical silhouette; stationary held cleanup exposure; removed312'
    root['source_bbox_540x960_frame310'] = [330., 543., 392., 584.]
    root['inferred_metres'] = [LENGTH, RADIUS, YAW]
    shell = _material('Master.CleanupDrum.WornGalvanised',
                      (.067, .060, .047), (.18, .17, .15), .42, .76)
    rim = _material('Master.CleanupDrum.RolledSeams',
                    (.15, .14, .12), (.29, .28, .25), .55, .65)
    end = _material('Master.CleanupDrum.InnerSheet',
                    (.040, .036, .029), (.095, .088, .072), .35, .84)
    _lathe(scene, root, BODY_NAME,
           [(-LENGTH/2, RADIUS*.985), (-LENGTH/2+.018, RADIUS),
            (LENGTH/2-.018, RADIUS), (LENGTH/2, RADIUS*.985)], shell,
           count=16, smooth=False)
    _lathe(scene, root, ROOT_NAME+'.InnerWall',
           [(-LENGTH/2, RADIUS*.985-.004), (-LENGTH/2+.018, RADIUS-.004),
            (LENGTH/2-.018, RADIUS-.004), (LENGTH/2, RADIUS*.985-.004)], end,
           count=16, inward=True, smooth=False)
    for i, sign in enumerate((-1, 1)):
        x = sign*LENGTH/2
        _lathe(scene, root, ROOT_NAME+f'.EndSeam{i}',
               [(x-.006, RADIUS*.985), (x-.004, RADIUS+.004),
                (x+.004, RADIUS+.004), (x+.006, RADIUS*.985)], rim)
        # Source full-resolution inspection shows an open end, not a closed
        # dark disk. A4mm sheet edge joins the outer and inner shells.
        _lathe(scene, root, ROOT_NAME+f'.OpenLip{i}',
               [(x, RADIUS*.985-.004), (x, RADIUS*.985)], rim)
    for i, x in enumerate((-LENGTH*.24, LENGTH*.24)):
        _lathe(scene, root, ROOT_NAME+f'.RollingHoop{i}',
               [(x-.015, RADIUS), (x-.010, RADIUS+HOOP_RELIEF),
                (x+.010, RADIUS+HOOP_RELIEF), (x+.015, RADIUS)], rim)
    scene['master_s12_cleanup_drum_revision'] = VERSION
    scene.frame_set(frame, subframe=subframe)
    bpy.context.view_layer.update()
    return {'version': VERSION, 'root': ROOT_NAME, 'body': BODY_NAME,
            'visible_range': list(VISIBLE_RANGE), 'removed_at': 312,
            'replaced_old_meshes': [ob.name for ob in old],
            'contact_rebind_required': [310, 311],
            'camera_and_actor': 'unchanged by environment helper',
            'native_visual_gate': 'PENDING_GITHUB'}
