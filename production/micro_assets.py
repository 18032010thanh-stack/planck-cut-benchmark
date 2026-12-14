"""Native procedural microscopic assets for the supplied Planck-cut references.

Blender 4.3 compatible. No footage, image textures, downloads, or raster cards.
The exact chemistry of the illustrated sphere packing is not asserted: this is a
visual reconstruction of the reference's space-filling molecular illustration.

Public API:
    build_micro(stage, film='watermelon') -> handle
    set_material_detail(handle, scale)
    set_flesh_progress(handle, count, phase=0.0)

All returned meshes are parented to handle['root']; bounds are the unit cuboid
(-1,-1,-1)..(1,1,1). Retained/discarded slice animation belongs to the caller.
"""
import bpy
import math
import random
from mathutils import Vector

STAGES = ('tissue', 'cells', 'cell_wall', 'cellulose', 'molecules', 'atom',
          'nucleus', 'quarks', 'unknown', 'planck')


def _node(nodes, kind, name=None):
    n = nodes.new(kind)
    if name:
        n.name = name
        n.label = name
    return n


def _math(nodes, links, op, a=None, b=None, name=None):
    n = _node(nodes, 'ShaderNodeMath', name)
    n.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            links.new(v, n.inputs[i])
    return n.outputs[0]


def _material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    mat.diffuse_color = (0.7, 0.7, 0.7, 1)
    return mat, mat.node_tree.nodes, mat.node_tree.links


def _ramp(nodes, links, factor, stops, name=None):
    n = _node(nodes, 'ShaderNodeValToRGB', name)
    ramp = n.color_ramp
    ramp.interpolation = 'EASE'
    for el in list(ramp.elements)[2:]:
        ramp.elements.remove(el)
    ramp.elements[0].position, ramp.elements[0].color = stops[0]
    ramp.elements[1].position, ramp.elements[1].color = stops[-1]
    for p, c in stops[1:-1]:
        ramp.elements.new(p).color = c
    links.new(factor, n.inputs[0])
    return n.outputs['Color']


def _principled(name, color, roughness=0.24, metallic=0.0, emission=0.0, rim=False):
    mat, ns, ls = _material(name)
    out = _node(ns, 'ShaderNodeOutputMaterial')
    bsdf = _node(ns, 'ShaderNodeBsdfPrincipled')
    bsdf.inputs['Base Color'].default_value = (*color, 1)
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['IOR'].default_value = 1.46
    bsdf.inputs['Coat Weight'].default_value = 0.35
    bsdf.inputs['Coat Roughness'].default_value = 0.16
    bsdf.inputs['Emission Color'].default_value = (*color, 1)
    bsdf.inputs['Emission Strength'].default_value = emission
    if rim:
        # A Fresnel floor gave even the face-on dark carbon a blue glow.
        # The source instead has a dark core and a pale cool outer contour.
        geometry=_node(ns,'ShaderNodeNewGeometry','MOLECULAR_RIM_GEOMETRY')
        facing=_node(ns,'ShaderNodeVectorMath','MOLECULAR_RIM_FACING')
        facing.operation='DOT_PRODUCT'
        ls.new(geometry.outputs['Normal'],facing.inputs[0])
        ls.new(geometry.outputs['Incoming'],facing.inputs[1])
        cosine=_math(ns,ls,'ABSOLUTE',facing.outputs['Value'])
        edge=_math(ns,ls,'SUBTRACT',1.0,cosine)
        rim_factor=_math(ns,ls,'POWER',edge,3.0,name='MOLECULAR_PALE_RIM')
        bsdf.inputs['Emission Color'].default_value = (0.65, 0.75, 0.95, 1)
        ls.new(rim_factor, bsdf.inputs['Emission Strength'])
    ls.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    mat.diffuse_color = (*color, 1)
    return mat


def _carbon_shell_material(material, glass=0.0, visibility=1.0):
    """Keep early opaque atoms, then reveal their translucent blue outer shell.

    This wraps the native sphere surface; the sphere is deliberately not cut at
    the cage boundary. The reference shows that outer rim outside the cage.
    """
    ns=material.node_tree.nodes;ls=material.node_tree.links
    out=next(n for n in ns if n.type=='OUTPUT_MATERIAL')
    surface=out.inputs['Surface'].links[0].from_socket
    control=_node(ns,'ShaderNodeValue','CARBON_GLASS_PROGRESS')
    control.outputs[0].default_value=glass
    visible=_node(ns,'ShaderNodeValue','CARBON_SHELL_VISIBILITY')
    visible.outputs[0].default_value=visibility
    # The visible shell is an illustration, with a transparent interior on
    # both sides. Fresnel on the back face creates a wide total-internal-
    # reflection band even when mixed with Transparent, visible in R06.
    # An unsigned geometric facing term produces the intended thin rim on
    # both front and back without changing the earlier opaque atom surface.
    geometry=_node(ns,'ShaderNodeNewGeometry','CARBON_SHELL_GEOMETRY')
    facing=_node(ns,'ShaderNodeVectorMath','CARBON_SHELL_FACING');facing.operation='DOT_PRODUCT'
    ls.new(geometry.outputs['Normal'],facing.inputs[0]);ls.new(geometry.outputs['Incoming'],facing.inputs[1])
    cosine=_math(ns,ls,'ABSOLUTE',facing.outputs['Value'])
    edge=_math(ns,ls,'SUBTRACT',1.0,cosine)
    # Native front/back thin shells; measured R16 W1695/1716 have far too
    # narrow and dark a contour. Keep the initial opaque BSDF untouched.
    rim=_math(ns,ls,'POWER',edge,2.05)
    alpha=_math(ns,ls,'ADD',.003,_math(ns,ls,'MULTIPLY',rim,.58))
    transparent=_node(ns,'ShaderNodeBsdfTransparent','CARBON_TRANSPARENT_INTERIOR')
    blue=_node(ns,'ShaderNodeEmission','R17_BLUE_SHELL_EMISSION')
    tint=_ramp(ns,ls,edge,[(0.,(.035,.065,.125,1)),(.45,(.095,.19,.37,1)),(1.,(.37,.52,.76,1))],'R17_SHELL_FACING_PALETTE')
    ls.new(tint,blue.inputs['Color']);blue.inputs['Strength'].default_value=.83
    shell=_node(ns,'ShaderNodeMixShader','R17_NATIVE_BLUE_SHELL')
    ls.new(alpha,shell.inputs[0]);ls.new(transparent.outputs[0],shell.inputs[1])
    ls.new(blue.outputs[0],shell.inputs[2])
    mix=_node(ns,'ShaderNodeMixShader','OPAQUE_TO_CARBON_SHELL')
    ls.new(control.outputs[0],mix.inputs[0]);ls.new(surface,mix.inputs[1])
    ls.new(shell.outputs[0],mix.inputs[2])
    final=_node(ns,'ShaderNodeMixShader','R17_ENTRY_SHELL_VISIBILITY')
    ls.new(visible.outputs[0],final.inputs[0]);ls.new(transparent.outputs[0],final.inputs[1])
    ls.new(mix.outputs[0],final.inputs[2]);ls.new(final.outputs[0],out.inputs['Surface'])
    if hasattr(material,'surface_render_method'):material.surface_render_method='DITHERED'
    material['late_carbon_control']=True
    return material


def _nucleon_material(name, warm=True):
    """Soft pastel reference nucleons: low contrast, no hard glossy spots.

    Source W2100 medians are warm sRGB246/212/192 and cool208/216/232;
    actual R03 glossy spheres clipped cyan/yellow and shaded too strongly.
    A mostly emissive native surface retains small spherical shading/rims.
    """
    target=(.921582,.658375,.527115) if warm else (.630757,.686685,.806952)
    mat,ns,ls=_material(name)
    p=_node(ns,'ShaderNodeBsdfPrincipled','SOFT_PASTEL_NUCLEON')
    p.inputs['Base Color'].default_value=tuple(c*.05 for c in target)+(1,)
    p.inputs['Roughness'].default_value=.80
    p.inputs['Specular IOR Level'].default_value=0.0
    p.inputs['Coat Weight'].default_value=0.0
    p.inputs['Emission Strength'].default_value=.92
    edge=_node(ns,'ShaderNodeLayerWeight','SUBTLE_NUCLEON_RIM')
    edge.inputs['Blend'].default_value=.22
    rim=_math(ns,ls,'MULTIPLY',edge.outputs['Fresnel'],.08)
    color=_node(ns,'ShaderNodeMixRGB','PASTEL_WITH_PALE_EDGE')
    ls.new(rim,color.inputs[0]);color.inputs[1].default_value=target+(1,)
    color.inputs[2].default_value=(1,1,1,1)
    # Subtle contact shading separates the touching native nucleons while
    # retaining the measured pastel center colors.
    ao=_node(ns,'ShaderNodeAmbientOcclusion','NUCLEON_CONTACT_SHADE')
    ao.inputs['Distance'].default_value=.34
    shade=_math(ns,ls,'MULTIPLY',ao.outputs['AO'],.18)
    shade=_math(ns,ls,'ADD',shade,.82)
    shaded=_node(ns,'ShaderNodeMixRGB','PASTEL_CONTACT_COLOR');shaded.blend_type='MULTIPLY';shaded.inputs[0].default_value=1.0
    ls.new(color.outputs[0],shaded.inputs[1]);ls.new(shade,shaded.inputs[2])
    # R26 object-local optical controls: white/alpha1 reproduce the
    # previous surface. The selected lower and discarded remnant meshes
    # get their own measured tint and radial falloff without modifying the
    # shared nucleus material or R20 interior volume.
    info=_node(ns,'ShaderNodeObjectInfo','R26_NATIVE_OBJECT_TINT')
    tint=_node(ns,'ShaderNodeMixRGB','R26_NUCLEON_TINT')
    tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1.
    ls.new(shaded.outputs[0],tint.inputs[1]);ls.new(info.outputs['Color'],tint.inputs[2])
    geom=_node(ns,'ShaderNodeNewGeometry','R26_NUCLEON_NORMAL')
    facing=_node(ns,'ShaderNodeVectorMath','R26_NUCLEON_FACING')
    facing.operation='DOT_PRODUCT'
    ls.new(geom.outputs['Normal'],facing.inputs[0]);ls.new(geom.outputs['Incoming'],facing.inputs[1])
    cosine=_math(ns,ls,'ABSOLUTE',facing.outputs['Value'])
    rim=_math(ns,ls,'SUBTRACT',1.,cosine)
    contrast=_math(ns,ls,'SUBTRACT',1.,info.outputs['Alpha'])
    falloff=_math(ns,ls,'SUBTRACT',1.,_math(ns,ls,'MULTIPLY',rim,contrast))
    final=_node(ns,'ShaderNodeMixRGB','R26_NUCLEON_ROUND_SHADING')
    final.blend_type='MULTIPLY';final.inputs[0].default_value=1.
    ls.new(tint.outputs[0],final.inputs[1]);ls.new(falloff,final.inputs[2])
    # R26 actual center medians match within a few RGB levels, but the
    # opaque spheres lack the source's soft irregular interior detail.
    # Add subtle native 3D noise only when per-object contrast is enabled.
    coords=_node(ns,'ShaderNodeTexCoord','R27_NUCLEON_NATIVE_COORDS')
    mottling=_node(ns,'ShaderNodeTexNoise','R27_NUCLEON_SOFT_MOTTLING')
    mottling.noise_dimensions='3D'
    mottling.inputs['Scale'].default_value=5.5
    mottling.inputs['Detail'].default_value=2.0
    mottling.inputs['Roughness'].default_value=.6
    ls.new(coords.outputs['Generated'],mottling.inputs['Vector'])
    perturb=_math(ns,ls,'MULTIPLY',_math(ns,ls,'SUBTRACT',mottling.outputs['Fac'],.5),_math(ns,ls,'MULTIPLY',contrast,.64))
    grain=_node(ns,'ShaderNodeMixRGB','R27_NUCLEON_NATIVE_DETAIL')
    grain.blend_type='MULTIPLY';grain.inputs[0].default_value=1.
    ls.new(final.outputs[0],grain.inputs[1]);ls.new(_math(ns,ls,'ADD',1.,perturb),grain.inputs[2])
    ls.new(grain.outputs[0],p.inputs['Emission Color'])
    out=_node(ns,'ShaderNodeOutputMaterial');ls.new(p.outputs[0],out.inputs['Surface'])
    mat.diffuse_color=target+(1,)
    mat['R04_source_pixel_target']='warm246,212,192' if warm else 'cool208,216,232'
    return mat


def _flesh_material(stage, film):
    mat, ns, ls = _material('MICRO_%s_%s_FLESH' % (film, stage))
    mat['R04_PROPOSED_FLESH'] = True
    mat['pith_placement_status'] = 'proposed; requires native-image comparison'
    tex = _node(ns, 'ShaderNodeTexCoord', 'FLESH_REST_COORDINATES')
    generated = tex.outputs['Generated']
    rest = tex.outputs['Object']

    controls = {}
    for name, value in (
        ('MICRO_SCALE', 16.0), ('CELL_WEB_VISIBILITY', 0.0),
        ('CELL_MATURITY', 0.0), ('PITH_VISIBILITY', 0.0),
        ('VASCULAR_RAY_VISIBILITY', 0.0),
        ('VASCULAR_FLECK_VISIBILITY', 0.0),
    ):
        node = _node(ns, 'ShaderNodeValue', name)
        node.outputs[0].default_value = value
        controls[name] = node.outputs[0]

    noise = _node(ns, 'ShaderNodeTexNoise', 'FLESH_PORES')
    noise.inputs['Scale'].default_value = 95
    noise.inputs['Detail'].default_value = 3.4
    noise.inputs['Roughness'].default_value = .6
    ls.new(generated, noise.inputs['Vector'])
    bright = (.74, .071, .027) if film == 'watermelon' else (.70, .067, .026)
    mature = (.320, .052, .038) if film == 'watermelon' else (.287, .042, .031)
    bright_field = _ramp(ns, ls, noise.outputs['Fac'], [
        (.1, tuple(c * .80 for c in bright) + (1,)),
        (.9, tuple(c * 1.14 for c in bright) + (1,)),
    ], 'BRIGHT_CORAL_TISSUE')
    mature_field = _ramp(ns, ls, noise.outputs['Fac'], [
        (.1, tuple(c * .91 for c in mature) + (1,)),
        (.9, tuple(c * 1.09 for c in mature) + (1,)),
    ], 'MATURE_MAROON_CELLS')
    maturity_mix = _node(ns, 'ShaderNodeMixRGB', 'CONTINUOUS_FLESH_COLOR')
    ls.new(controls['CELL_MATURITY'], maturity_mix.inputs[0])
    ls.new(bright_field, maturity_mix.inputs[1])
    ls.new(mature_field, maturity_mix.inputs[2])
    flesh = maturity_mix.outputs[0]

    if film == 'strawberry':
        # A native 3D field: the same pith/rays remain consistent on every
        # clipped cap. root.stabilize_surface_coordinates preserves its domain.
        center = _node(ns, 'ShaderNodeCombineXYZ', 'PITH_CENTER')
        radii = _node(ns, 'ShaderNodeCombineXYZ', 'PITH_RADII')
        # Initial approximate placement: upper/left back face at count7.
        # These are calibration knobs; no claim of a fitted reconstruction.
        for socket, value in zip(center.inputs, (-1.04, .06, .78)):
            socket.default_value = value
        for socket, value in zip(radii.inputs, (.52, .82, 1.05)):
            socket.default_value = value
        delta = _node(ns, 'ShaderNodeVectorMath', 'PITH_RELATIVE_POSITION')
        delta.operation = 'SUBTRACT'
        ls.new(rest, delta.inputs[0]); ls.new(center.outputs[0], delta.inputs[1])
        ellipsoid = _node(ns, 'ShaderNodeVectorMath', 'PITH_ELLIPSOID_COORDINATES')
        ellipsoid.operation = 'DIVIDE'
        ls.new(delta.outputs[0], ellipsoid.inputs[0])
        ls.new(radii.outputs[0], ellipsoid.inputs[1])
        length = _node(ns, 'ShaderNodeVectorMath', 'PITH_ELLIPSOID_RADIUS')
        length.operation = 'LENGTH'; ls.new(ellipsoid.outputs[0], length.inputs[0])
        core = _ramp(ns, ls, length.outputs['Value'], [
            (.84, (1, 1, 1, 1)), (.95, (.82, .82, .82, 1)),
            (1.0, (0, 0, 0, 1)),
        ], 'ROUNDED_PITH_BOUNDARY')

        # Separate flecks survive after the large core leaves the retained half.
        fleck_coord = _node(ns, 'ShaderNodeVectorMath', 'VASCULAR_FLECK_ASPECT')
        fleck_coord.operation = 'MULTIPLY'
        ls.new(rest, fleck_coord.inputs[0])
        fleck_coord.inputs[1].default_value = (1.0, 1.0, 2.1)
        fleck_noise = _node(ns, 'ShaderNodeTexNoise', 'VASCULAR_FLECK_FIELD')
        fleck_noise.inputs['Scale'].default_value = 6.5
        fleck_noise.inputs['Detail'].default_value = 2.0
        ls.new(fleck_coord.outputs[0], fleck_noise.inputs['Vector'])
        flecks = _ramp(ns, ls, fleck_noise.outputs['Fac'], [
            (.66, (0, 0, 0, 1)), (.73, (1, 1, 1, 1)),
        ], 'VASCULAR_FLECK_THRESHOLD')
        fleck_alpha = _math(ns, ls, 'MULTIPLY', flecks,
                            controls['VASCULAR_FLECK_VISIBILITY'])
        fleck_mix = _node(ns, 'ShaderNodeMixRGB', 'PALE_VASCULAR_FLECKS')
        ls.new(fleck_alpha, fleck_mix.inputs[0]); ls.new(flesh, fleck_mix.inputs[1])
        fleck_mix.inputs[2].default_value = (.82, .69, .53, 1)
        flesh = fleck_mix.outputs[0]

        # Choose the coordinates of the current cut plane. No baked rotation
        # is needed: microscopic boxes use their native XYZ coordinates.
        pos = _node(ns, 'ShaderNodeSeparateXYZ', 'PITH_RELATIVE_XYZ')
        ls.new(delta.outputs[0], pos.inputs[0])
        geometry = _node(ns, 'ShaderNodeNewGeometry')
        normal = _node(ns, 'ShaderNodeVectorTransform', 'CUT_NORMAL_IN_OBJECT')
        normal.vector_type = 'NORMAL'
        normal.convert_from = 'WORLD'; normal.convert_to = 'OBJECT'
        ls.new(geometry.outputs['Normal'], normal.inputs[0])
        absolute = _node(ns, 'ShaderNodeVectorMath'); absolute.operation = 'ABSOLUTE'
        ls.new(normal.outputs[0], absolute.inputs[0])
        normal_xyz = _node(ns, 'ShaderNodeSeparateXYZ')
        ls.new(absolute.outputs[0], normal_xyz.inputs[0])
        use_y = _math(ns, ls, 'GREATER_THAN', normal_xyz.outputs['X'], normal_xyz.outputs['Y'])
        use_x = _math(ns, ls, 'SUBTRACT', 1.0, use_y)
        hx = _math(ns, ls, 'MULTIPLY', pos.outputs['X'], use_x)
        hy = _math(ns, ls, 'MULTIPLY', pos.outputs['Y'], use_y)
        horizontal = _math(ns, ls, 'ADD', hx, hy)
        side_angle = _math(ns, ls, 'ARCTAN2', pos.outputs['Z'], horizontal)
        top_angle = _math(ns, ls, 'ARCTAN2', pos.outputs['Y'], pos.outputs['X'])
        max_xy = _math(ns, ls, 'MAXIMUM', normal_xyz.outputs['X'], normal_xyz.outputs['Y'])
        top = _math(ns, ls, 'GREATER_THAN', normal_xyz.outputs['Z'], max_xy)
        side = _math(ns, ls, 'SUBTRACT', 1.0, top)
        selected = _math(ns, ls, 'ADD',
                         _math(ns, ls, 'MULTIPLY', side_angle, side),
                         _math(ns, ls, 'MULTIPLY', top_angle, top))
        rays = _math(ns, ls, 'MULTIPLY', selected, 13.0)
        wobble = _math(ns, ls, 'MULTIPLY', fleck_noise.outputs['Fac'], .22)
        rays = _math(ns, ls, 'ADD', rays, wobble)
        rays = _math(ns, ls, 'SINE', rays)
        rays = _math(ns, ls, 'ABSOLUTE', rays)
        rays = _math(ns, ls, 'LESS_THAN', rays, .035)
        rays = _math(ns, ls, 'MULTIPLY', rays, controls['VASCULAR_RAY_VISIBILITY'])
        ray_mix = _node(ns, 'ShaderNodeMixRGB', 'THIN_RADIAL_VASCULAR_RAYS')
        ls.new(rays, ray_mix.inputs[0]); ls.new(flesh, ray_mix.inputs[1])
        ray_mix.inputs[2].default_value = (.96, .72, .56, 1)
        core_alpha = _math(ns, ls, 'MULTIPLY', core, controls['PITH_VISIBILITY'])
        core_mix = _node(ns, 'ShaderNodeMixRGB', 'CREAM_PITH_INSIDE_CUT_FACE')
        ls.new(core_alpha, core_mix.inputs[0]); ls.new(ray_mix.outputs[0], core_mix.inputs[1])
        core_mix.inputs[2].default_value = (.92, .79, .68, 1)
        flesh = core_mix.outputs[0]

    # Root bakes the selected-octant affine field into each new source mesh.
    # Density stays fixed; the field domain shrinks at each three-cut reset.
    # This preserves cell identity and old discarded pieces independently.
    cell_position = _node(ns, 'ShaderNodeAttribute', 'CELL_MATERIAL_POSITION')
    cell_position.attribute_name = 'cell_material_position'
    mat['cell_reference_cycle'] = 4
    mat['cell_reference_density'] = 16.0
    # Both tissue and cells carry the network; its emergence follows size.
    vor = _node(ns, 'ShaderNodeTexVoronoi', 'CELL_BOUNDARIES')
    vor.distance = 'EUCLIDEAN'; vor.feature = 'DISTANCE_TO_EDGE'
    ls.new(controls['MICRO_SCALE'], vor.inputs['Scale'])
    ls.new(cell_position.outputs['Vector'], vor.inputs['Vector'])
    mask = _ramp(ns, ls, vor.outputs['Distance'], [
        (.012, (1, 1, 1, 1)), (.055, (0, 0, 0, 1)),
    ], 'CELL_WALL_WIDTH')
    visible_mask = _math(ns, ls, 'MULTIPLY', mask, controls['CELL_WEB_VISIBILITY'])
    wall_mix = _node(ns, 'ShaderNodeMixRGB', 'VISIBLE_CELL_BOUNDARIES')
    ls.new(visible_mask, wall_mix.inputs[0]); ls.new(flesh, wall_mix.inputs[1])
    wall_tint = _node(ns, 'ShaderNodeMixRGB', 'CELL_WALL_COLOR_MATURITY')
    ls.new(controls['CELL_MATURITY'], wall_tint.inputs[0])
    # Actual W480 walls are translucent-looking warm pink, while W780 walls
    # are neutral gray. A single bright cream endpoint matched neither.
    wall_tint.inputs[1].default_value = (.95, .40, .25, 1)
    wall_tint.inputs[2].default_value = (.44, .39, .33, 1)
    ls.new(wall_tint.outputs[0], wall_mix.inputs[2])
    p = _node(ns, 'ShaderNodeBsdfPrincipled', 'FLESH_SURFACE')
    ls.new(wall_mix.outputs[0], p.inputs['Base Color'])
    p.inputs['IOR'].default_value = 1.43
    p.inputs['Subsurface Weight'].default_value = .075
    p.inputs['Subsurface Radius'].default_value = (.25, .12, .08)
    p.inputs['Coat Roughness'].default_value = .23
    # These also stay continuous when the caption changes tissue -> cells.
    for socket, initial, change in [('Roughness', .25, .03), ('Coat Weight', .38, -.08)]:
        value = _math(ns, ls, 'ADD', initial,
                      _math(ns, ls, 'MULTIPLY', controls['CELL_MATURITY'], change))
        ls.new(value, p.inputs[socket])
    bump = _node(ns, 'ShaderNodeBump', 'CONTINUOUS_WET_TISSUE_RELIEF')
    for socket, initial, change in [('Strength', .10, -.05), ('Distance', .006, -.004)]:
        value = _math(ns, ls, 'ADD', initial,
                      _math(ns, ls, 'MULTIPLY', controls['CELL_MATURITY'], change))
        ls.new(value, bump.inputs[socket])
    ls.new(noise.outputs['Fac'], bump.inputs['Height'])
    ls.new(bump.outputs[0], p.inputs['Normal'])
    out = _node(ns, 'ShaderNodeOutputMaterial')
    ls.new(p.outputs[0], out.inputs['Surface'])
    mat.diffuse_color = bright + (1,)
    if film == 'strawberry':
        # Initialize on fresh microscopic chunks as well as fruit preparation.
        from strawberry_juice import calibrate_juice_material
        calibrate_juice_material(mat)
    from cell_flesh import configure_cell_flesh
    configure_cell_flesh(mat,film)
    return mat



def _fiber_coordinate_warp(nodes, links, coordinate, prefix='FIBER',
                           flow_coordinate=None, amplitude=.012):
    """Continuous source-coordinate flow, optionally bent along3D strands.

    Early ivory keeps its original subtle2D defaults. Full wall fibers use a
   3D rest-position flow so their long cut sections undulate along the strand,
    rather than merely jittering a field of independent circular dots.
    """
    noise=_node(nodes,'ShaderNodeTexNoise',prefix+'_CONTINUOUS_FLOW')
    noise.noise_dimensions='3D' if flow_coordinate is not None else '2D'
    noise.inputs['Scale'].default_value=2.5
    noise.inputs['Detail'].default_value=2.0
    noise.inputs['Roughness'].default_value=.55
    links.new(flow_coordinate if flow_coordinate is not None else coordinate,noise.inputs['Vector'])
    center=_node(nodes,'ShaderNodeVectorMath',prefix+'_CENTERED_FLOW')
    center.operation='SUBTRACT';center.inputs[1].default_value=(.5,.5,.5)
    links.new(noise.outputs['Color'],center.inputs[0])
    amount=_node(nodes,'ShaderNodeVectorMath',prefix+'_FLOW_AMPLITUDE')
    amount.operation='SCALE';amount.inputs['Scale'].default_value=float(amplitude)
    links.new(center.outputs[0],amount.inputs[0])
    warped=_node(nodes,'ShaderNodeVectorMath',prefix+'_WARPED_FACE_COORDINATE')
    warped.operation='ADD';links.new(coordinate,warped.inputs[0]);links.new(amount.outputs[0],warped.inputs[1])
    return warped.outputs[0]


def _fiber_reference_projection(nodes,links,coordinate,prefix='FIBER',direction_xyz=(.22,.81,-.54)):
    """One continuous3D strand field, cut obliquely by the cube's faces.

    The observed right/front X face has long diagonal ellipses, the left Y
    face short sections, and the top moderate ovals. A strand direction
   (.22,.81,-.54) gives intrinsic aspect ratios4.54,1.23,1.85 respectively.
    This avoids three unrelated circular textures and preserves continuity
    through native cuts and the stable source-coordinate attributes.
    """
    direction=Vector(direction_xyz).normalized()
    first=Vector((0.,direction.z,-direction.y)).normalized()
    second=direction.cross(first).normalized()
    result=_node(nodes,'ShaderNodeCombineXYZ',prefix+'_STRAND_TRANSVERSE_POSITION')
    for axis,vec in [('X',first),('Y',second)]:
        dot=_node(nodes,'ShaderNodeVectorMath',prefix+'_TRANSVERSE_'+axis)
        dot.operation='DOT_PRODUCT';dot.inputs[1].default_value=tuple(vec)
        links.new(coordinate,dot.inputs[0]);links.new(dot.outputs['Value'],result.inputs[axis])
    return result.outputs[0]


def _face_tangent_position(nodes,links,coordinate,prefix):
    """Use the current cut face's two tangent axes from one stable 3D field."""
    xyz=_node(nodes,'ShaderNodeSeparateXYZ',prefix+'_REFERENCE_AXES')
    links.new(coordinate,xyz.inputs[0]);tangents=[]
    for face,axes in [('Z',('X','Y')),('Y',('X','Z')),('X',('Y','Z'))]:
        pair=_node(nodes,'ShaderNodeCombineXYZ',prefix+'_FACE_'+face)
        links.new(xyz.outputs[axes[0]],pair.inputs['X']);links.new(xyz.outputs[axes[1]],pair.inputs['Y'])
        tangents.append(pair.outputs[0])
    geometry=_node(nodes,'ShaderNodeNewGeometry',prefix+'_GEOMETRY')
    normal=_node(nodes,'ShaderNodeVectorTransform',prefix+'_OBJECT_NORMAL')
    normal.vector_type='NORMAL';normal.convert_from='WORLD';normal.convert_to='OBJECT'
    links.new(geometry.outputs['Normal'],normal.inputs[0])
    absolute=_node(nodes,'ShaderNodeVectorMath',prefix+'_ABS_NORMAL');absolute.operation='ABSOLUTE'
    links.new(normal.outputs[0],absolute.inputs[0])
    axes=_node(nodes,'ShaderNodeSeparateXYZ',prefix+'_NORMAL_AXES');links.new(absolute.outputs[0],axes.inputs[0])
    use_y=_math(nodes,links,'GREATER_THAN',axes.outputs['Y'],axes.outputs['Z'])
    yz=_math(nodes,links,'MAXIMUM',axes.outputs['Y'],axes.outputs['Z'])
    use_x=_math(nodes,links,'GREATER_THAN',axes.outputs['X'],yz)
    pick_y=_node(nodes,'ShaderNodeMixRGB',prefix+'_SELECT_Y_FACE')
    links.new(use_y,pick_y.inputs[0]);links.new(tangents[0],pick_y.inputs[1]);links.new(tangents[1],pick_y.inputs[2])
    pick_x=_node(nodes,'ShaderNodeMixRGB',prefix+'_SELECT_X_FACE')
    links.new(use_x,pick_x.inputs[0]);links.new(pick_y.outputs[0],pick_x.inputs[1]);links.new(tangents[2],pick_x.inputs[2])
    return pick_x.outputs[0]


def add_early_wall_pores(material, film='watermelon'):
    """Pale directional pore emergence on broad ivory, leaving substrate intact.

    The geometry owner supplies early_wall_reference_position, in authored
    S37/W46 unit-cube coordinates. Scale96 gives24 periods across the retained
    reference span.25 at S44/W53, matching the next stage's effective density.
    """
    if not material or not material.use_nodes:return material
    ns=material.node_tree.nodes;ls=material.node_tree.links
    if ns.get('EARLY_WALL_PORE_VISIBILITY'):return material
    p=next((n for n in ns if n.type=='BSDF_PRINCIPLED'),None)
    if p is None:raise ValueError('Early ivory pores require a Principled cream surface')
    position=_node(ns,'ShaderNodeAttribute','EARLY_WALL_REFERENCE_POSITION')
    position.attribute_name='early_wall_reference_position'
    # The late-early-wall reference shows pale directional sections.
    # Share the mature wall strand axis so the stage boundary cannot rotate
    # the fine structure; preserve the authored reference-coordinate domain.
    tangent=_fiber_reference_projection(ns,ls,position.outputs['Vector'])
    tangent=_fiber_coordinate_warp(ns,ls,tangent,'EARLY_WALL_PORE',
                                   flow_coordinate=position.outputs['Vector'])
    vor=_node(ns,'ShaderNodeTexVoronoi','EARLY_WALL_PORE_SECTIONS')
    vor.voronoi_dimensions='2D';vor.feature='F1';vor.distance='EUCLIDEAN'
    vor.inputs['Scale'].default_value=96.0;vor.inputs['Randomness'].default_value=.50
    ls.new(tangent,vor.inputs['Vector'])
    circles=_ramp(ns,ls,vor.outputs['Distance'],[(.22,(1,1,1,1)),(.34,(0,0,0,1))],'EARLY_WALL_SOFT_PORE_MASK')
    visible=_node(ns,'ShaderNodeValue','EARLY_WALL_PORE_VISIBILITY');visible.outputs[0].default_value=0.0
    strength=_math(ns,ls,'MULTIPLY',visible.outputs[0],.16,name='EARLY_WALL_MAX_COLOR_MODULATION')
    tint=_math(ns,ls,'ADD',1.0,_math(ns,ls,'MULTIPLY',circles,strength))
    original=p.inputs['Base Color'].links[0].from_socket if p.inputs['Base Color'].links else None
    color=_node(ns,'ShaderNodeMixRGB','SUBTLE_PORES_ON_EXISTING_IVORY')
    color.blend_type='MULTIPLY';color.inputs[0].default_value=1.0
    if original:ls.new(original,color.inputs[1])
    else:color.inputs[1].default_value=p.inputs['Base Color'].default_value
    ls.new(tint,color.inputs[2]);ls.new(color.outputs[0],p.inputs['Base Color'])
    original_normal=p.inputs['Normal'].links[0].from_socket if p.inputs['Normal'].links else None
    bump=_node(ns,'ShaderNodeBump','EARLY_WALL_FINE_PORE_RELIEF')
    bump.inputs['Distance'].default_value=.0015
    ls.new(_math(ns,ls,'MULTIPLY',visible.outputs[0],.026),bump.inputs['Strength'])
    ls.new(circles,bump.inputs['Height'])
    if original_normal:ls.new(original_normal,bump.inputs['Normal'])
    ls.new(bump.outputs[0],p.inputs['Normal'])
    material['early_wall_pores_film']=film;material['early_wall_reference_scale']=96.0
    return material



def set_early_wall_pores(material,count,phase=0.0):
    """Absolute displayed time; call after current/history material preparation."""
    if not material or not material.use_nodes:return
    n=material.node_tree.nodes.get('EARLY_WALL_PORE_VISIBILITY')
    if not n:return
    q=float(count)+max(0.0,min(1.0,float(phase)))-(9 if material.get('early_wall_pores_film')=='watermelon' else 0)
    v=max(0.0,min(1.0,(q-41.0)/3.0));n.outputs[0].default_value=v*v*(3-2*v)


def _wall_material(stage, film):
    mat, ns, ls = _material('MICRO_%s_%s_FIBERS' % (film, stage))
    tex = _node(ns, 'ShaderNodeTexCoord')
    # A2D Voronoi field perpendicular to the shared strand axis describes
    # continuous cylinders, not 3D spheres. Every cut plane therefore exposes
    # sections; the formerly blank3D-sphere failure cannot recur.
    field=tex.outputs['Generated']
    if stage=='cell_wall':
        wall_attr=_node(ns,'ShaderNodeAttribute','R23_WALL_REST_COORDINATE')
        wall_attr.attribute_name='wall_material_position'
        field=wall_attr.outputs['Vector']
        mat['R23_NATIVE_WALL_LAMELLAE']=True
    if stage=='cellulose':
        attr=_node(ns,'ShaderNodeAttribute','R10_FIBER_POSITION')
        attr.attribute_name='fiber_material_position'
        field=attr.outputs['Vector']
        mat['R10_NATIVE_FIBER_FIELD']=True
    transverse=_fiber_reference_projection(ns,ls,field,
        direction_xyz=(.72,.40,-.56) if stage=='cellulose' else (.30,.82,-.48))
    coord=_fiber_coordinate_warp(ns,ls,transverse,
                                flow_coordinate=field,amplitude=.085 if stage=='cellulose' else .0035)
    scale = _node(ns, 'ShaderNodeValue', 'MICRO_SCALE')
    scale.outputs[0].default_value = 8.0 if stage == 'cell_wall' else 3.0
    big = _node(ns, 'ShaderNodeTexVoronoi', 'FIBER_CROSS_SECTIONS')
    big.voronoi_dimensions='2D'
    big.feature = 'F1'
    big.distance = 'EUCLIDEAN'
    big.inputs['Randomness'].default_value = 0.68 if stage=='cellulose' else .24
    ls.new(coord, big.inputs['Vector'])
    # Source S1200 contains about twice the native spatial periods. Mature
    # wall requires denser connected strands, while retaining one3D axis.
    density = 1.0 if stage == 'cell_wall' else 2.0
    spatial_scale=scale.outputs[0]
    if stage=='cell_wall':
        physical_wall=_node(ns,'ShaderNodeValue','R23_WALL_PHYSICAL_FREQUENCY')
        physical_wall.outputs[0].default_value=110.
        spatial_scale=physical_wall.outputs[0]
    if stage=='cellulose':
        physical=_node(ns,'ShaderNodeValue','R10_FIBER_FIELD_SCALE')
        physical.outputs[0].default_value=6.
        spatial_scale=physical.outputs[0]
    effective = _math(ns,ls,'MULTIPLY',spatial_scale,density,
                      name='FIBER_OBSERVED_DENSITY_CORRECTION')
    ls.new(effective, big.inputs['Scale'])
    variation = _node(ns,'ShaderNodeTexNoise','FIBER_CONNECTED_BUNDLE_WIDTH')
    variation.noise_dimensions='3D';variation.inputs['Scale'].default_value=5.0
    variation.inputs['Detail'].default_value=2.0
    variation.inputs['Roughness'].default_value=.65
    ls.new(field,variation.inputs['Vector'])
    widening = _math(ns,ls,'MULTIPLY',variation.outputs['Fac'],.025 if stage=='cell_wall' else .08)
    distance = _math(ns,ls,'SUBTRACT',big.outputs['Distance'],widening,
                     name='FIBER_CONTINUOUS_SECTION_DISTANCE')
    inner,outer = (.26,.35) if stage == 'cell_wall' else (.28,.36)
    circles = _ramp(ns, ls, distance, [
        (inner, (1,1,1,1)), (outer, (0,0,0,1))], 'ELLIPTIC_PORE_MASK')
    if stage=='cell_wall':
        # Alternate two strand families in one native lamellar stack.
        # Their common plane normal is derived from the two strand axes;
        # both families are three-dimensional and survive arbitrary cuts.
        alternate=(.84,.26,-.48)
        other=_fiber_reference_projection(ns,ls,field,'R23_WALL_ALTERNATE',alternate)
        other=_fiber_coordinate_warp(ns,ls,other,'R23_WALL_ALTERNATE',flow_coordinate=field,amplitude=.0035)
        sections=_node(ns,'ShaderNodeTexVoronoi','R23_WALL_SECOND_FAMILY')
        sections.voronoi_dimensions='2D';sections.feature='F1';sections.distance='EUCLIDEAN'
        sections.inputs['Randomness'].default_value=.24
        ls.new(other,sections.inputs['Vector'])
        ls.new(_math(ns,ls,'MULTIPLY',effective,1.08),sections.inputs['Scale'])
        secondary=_ramp(ns,ls,sections.outputs['Distance'],[
            (.26,(1,1,1,1)),(.35,(0,0,0,1))],'R23_WALL_SECOND_MASK')
        layer_normal=Vector((.30,.82,-.48)).cross(Vector(alternate)).normalized()
        bands=_node(ns,'ShaderNodeVectorMath','R23_WALL_LAYER_COORD')
        bands.operation='DOT_PRODUCT';bands.inputs[1].default_value=tuple(layer_normal)
        ls.new(field,bands.inputs[0])
        cycle=_math(ns,ls,'MULTIPLY',bands.outputs['Value'],18.)
        fraction=_math(ns,ls,'FRACT',cycle)
        layer=_ramp(ns,ls,fraction,[(.04,(0,0,0,1)),(.10,(1,1,1,1)),(.46,(1,1,1,1)),(.53,(0,0,0,1))],
                    'R23_ALTERNATING_LAMELLAE')
        stacked=_node(ns,'ShaderNodeMixRGB','R23_NATIVE_LAYER_SECTIONS')
        ls.new(layer,stacked.inputs[0]);ls.new(circles,stacked.inputs[1]);ls.new(secondary,stacked.inputs[2])
        circles=stacked.outputs[0]
    mix = _node(ns, 'ShaderNodeMixRGB')
    ls.new(circles, mix.inputs[0])
    # R07 actual W1140 median was already close, but its pale/base contrast
    # was about4x the source. Broaden the cream field without brightening all
    # surfaces. S1200 keeps its warm palette; density supplies missing detail.
    substrate=(.205,.127,.047,1) if stage=='cell_wall' else (.265,.162,.055,1)
    pale=(.31,.205,.10,1) if stage=='cell_wall' else (.330,.235,.095,1)
    if stage=='cellulose':mix.name='R11_FIBER_PALETTE'
    mix.inputs[1].default_value = substrate
    mix.inputs[2].default_value = pale
    pigment = mix.outputs[0]
    if stage=='cell_wall':
        # Warm translucent-looking bundles alternate with higher-contrast
        # olive/ivory cross-sections, as observed on S1070/W1140. All
        # variation is in the same fixed material domain, not screen space.
        patch_noise=_node(ns,'ShaderNodeTexNoise','R23_WALL_REGION_FIELD')
        patch_noise.noise_dimensions='3D';patch_noise.inputs['Scale'].default_value=5.0
        patch_noise.inputs['Detail'].default_value=1.5
        ls.new(field,patch_noise.inputs['Vector'])
        patch=_ramp(ns,ls,patch_noise.outputs['Fac'],[(.37,(0,0,0,1)),(.62,(1,1,1,1))],'R23_WALL_WARM_REGION')
        for name,slot,a,b in [
            ('R23_WALL_MATRIX',1,(.125,.126,.073,1),(.198,.125,.048,1)),
            ('R23_WALL_PALE_SECTION',2,(.385,.365,.278,1),(.315,.229,.122,1))]:
            palette=_node(ns,'ShaderNodeMixRGB',name)
            ls.new(patch,palette.inputs[0]);palette.inputs[1].default_value=a;palette.inputs[2].default_value=b
            ls.new(palette.outputs[0],mix.inputs[slot])
        # R23 matched source ROIs: S1070 RGB134/124/94 vs127/130/105;
        # W1140 RGB134/113/80 vs117/115/91. Correct only diffuse pigment
        # in the native wall field; the source itself has bright top-face
        # steel reflections, so do not globally dim the lights or coat.
        wall_gain=_node(ns,'ShaderNodeMixRGB','R25_MEASURED_WALL_PIGMENT_GAIN')
        wall_gain.blend_type='MULTIPLY';wall_gain.inputs[0].default_value=1.
        wall_gain.inputs[2].default_value=(1.13,.95,.80,1) if film=='strawberry' else (1.27,.97,.78,1)
        ls.new(pigment,wall_gain.inputs[1]);pigment=wall_gain.outputs[0]
    if stage == 'cellulose':
        small = _node(ns, 'ShaderNodeTexVoronoi', 'SUBFIBRIL_PORES')
        small.voronoi_dimensions='2D'
        small.feature = 'F1'
        small.distance = 'EUCLIDEAN'
        small.inputs['Randomness'].default_value = 0.12
        small.inputs['Scale'].default_value = 17.0
        fine_scale=_node(ns,'ShaderNodeValue','R10_SUBFIBER_FIELD_SCALE')
        fine_scale.outputs[0].default_value=48.
        ls.new(fine_scale.outputs[0],small.inputs['Scale'])
        # Smaller strands have an independent native direction. The source
        # later cross-sections expose long interior ovals on the right face.
        fine_coord=_fiber_reference_projection(ns,ls,field,prefix='R12_SUBFIBER',
            direction_xyz=(.27,.81,-.52))
        ls.new(fine_coord, small.inputs['Vector'])
        small_mask = _ramp(ns, ls, small.outputs['Distance'], [
            (0.26, (1,1,1,1)), (0.33, (0,0,0,1))])
        small_mix = _node(ns, 'ShaderNodeMixRGB','R11_FIBER_FINE_PALETTE')
        ls.new(small_mask, small_mix.inputs[0])
        small_mix.inputs[1].default_value = (.225,.170,.070,1)
        small_mix.inputs[2].default_value = (.400,.310,.170,1)
        # Pale circular fiber cross-sections come first. Their smaller bundled
        # pores become visible during further zoom, rather than dark polka dots
        # appearing at the entry to CELLULOSE FIBERS (the R02 error).
        reveal=_node(ns,'ShaderNodeValue','FIBER_PORE_VISIBILITY')
        reveal.outputs[0].default_value=0.0
        blend=_node(ns,'ShaderNodeMixRGB','FIBER_BUNDLE_REVEAL')
        blend.inputs[1].default_value=pale
        ls.new(reveal.outputs[0],blend.inputs[0])
        ls.new(small_mix.outputs[0],blend.inputs[2])
        ls.new(blend.outputs[0], mix.inputs[2])
    out = _node(ns, 'ShaderNodeOutputMaterial')
    p = _node(ns, 'ShaderNodeBsdfPrincipled')
    ls.new(pigment, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.3
    p.inputs['Coat Weight'].default_value = 0.42
    if stage=='cellulose':
        # Bounded native diffuse fill compensates the measured underlit -Y face.
        # Reference S1194/W1285 show similar exposed-side luminance, not the
        # R10 left/right imbalance. This is surface shading, not a screen overlay.
        geom=_node(ns,'ShaderNodeNewGeometry','R11_FIBER_FILL_NORMAL')
        dot=_node(ns,'ShaderNodeVectorMath','R11_FIBER_FILL_DIRECTION')
        dot.operation='DOT_PRODUCT';dot.inputs[1].default_value=(0.,-1.,0.)
        ls.new(geom.outputs['Normal'],dot.inputs[0])
        side=_math(ns,ls,'MAXIMUM',dot.outputs['Value'],0.)
        fill=_math(ns,ls,'ADD',.25,_math(ns,ls,'MULTIPLY',side,.50),name='R11_FIBER_DIFFUSE_FILL')
        ls.new(pigment,p.inputs['Emission Color']);ls.new(fill,p.inputs['Emission Strength'])
        # The first cellulose blade is seen through the warm matrix, while
        # fiber cross-sections retain more of their opaque surface color.
        matrix=_math(ns,ls,'SUBTRACT',1.,circles,name='R13_FIBER_MATRIX_MASK')
        matrix_trans=_math(ns,ls,'ADD',.18,_math(ns,ls,'MULTIPLY',matrix,.50))
        trans=_node(ns,'ShaderNodeValue','R13_CELLULOSE_TRANSMISSION')
        trans.outputs[0].default_value=0.
        ls.new(_math(ns,ls,'MULTIPLY',matrix_trans,trans.outputs[0]),p.inputs['Transmission Weight'])
    p.inputs['Coat Roughness'].default_value = 0.26
    broad=_node(ns,'ShaderNodeTexNoise','FIBER_MATRIX_UNDULATION')
    broad.noise_dimensions='3D';broad.inputs['Scale'].default_value=8.
    broad.inputs['Detail'].default_value=3.;broad.inputs['Roughness'].default_value=.65
    ls.new(field,broad.inputs['Vector'])
    relief=_node(ns,'ShaderNodeBump','FIBER_WAVY_GOLD_RELIEF')
    relief.inputs['Strength'].default_value=.30;relief.inputs['Distance'].default_value=.010
    ls.new(broad.outputs['Fac'],relief.inputs['Height'])
    grain=_node(ns,'ShaderNodeTexNoise','FIBER_LONGITUDINAL_MICROGRAIN')
    grain.noise_dimensions='2D';grain.inputs['Scale'].default_value=90.
    grain.inputs['Detail'].default_value=2.5;grain.inputs['Roughness'].default_value=.6
    ls.new(coord,grain.inputs['Vector'])
    fine=_node(ns,'ShaderNodeBump','FIBER_FINE_GOLD_RELIEF')
    fine.inputs['Strength'].default_value=.15;fine.inputs['Distance'].default_value=.0022
    ls.new(grain.outputs['Fac'],fine.inputs['Height']);ls.new(relief.outputs[0],fine.inputs['Normal'])
    rough=_math(ns,ls,'ADD',.32,_math(ns,ls,'MULTIPLY',broad.outputs['Fac'],.12),name='R13_FIBER_SURFACE_ROUGHNESS')
    ls.new(rough,p.inputs['Roughness'])
    bump = _node(ns, 'ShaderNodeBump','FIBER_CUT_SECTION_RELIEF')
    bump.inputs['Strength'].default_value = 0.12
    bump.inputs['Distance'].default_value = 0.004
    ls.new(circles, bump.inputs['Height'])
    ls.new(fine.outputs[0],bump.inputs['Normal'])
    ls.new(bump.outputs[0], p.inputs['Normal'])
    ls.new(p.outputs[0], out.inputs['Surface'])
    if stage=='cellulose':
        # R14: measured R13/S1198 had an excessively dark top and bright
        # discrete pores. S1324 instead has contiguous large sections in
        # olive patches and fine warm bundles in adjacent gold patches.
        # Keep the existing field for chain clones; only the pure owner
        # material enables this native hierarchical optical branch.
        pure=_node(ns,'ShaderNodeValue','R14_PURE_ENABLE')
        pure.outputs[0].default_value=0.
        maturity=_node(ns,'ShaderNodeValue','R14_BUNDLE_MATURITY')
        maturity.outputs[0].default_value=0.
        clear=_node(ns,'ShaderNodeValue','R14_CLEAR_WEIGHT')
        clear.outputs[0].default_value=0.
        def palette_node(name,factor,a,b):
            n=_node(ns,'ShaderNodeMixRGB',name)
            ls.new(factor,n.inputs[0])
            for i,value in ((1,a),(2,b)):
                if isinstance(value,tuple):n.inputs[i].default_value=value
                else:ls.new(value,n.inputs[i])
            return n.outputs[0]
        early=palette_node('R14_WARM_LOW_CONTRAST',circles,
                           (.335,.205,.084,1),(.405,.275,.151,1))
        # Nested macro-section and fine-bundle field, not a blanket fine-dot
        # replacement. The neighboring patch shares the same rest position.
        patch_noise=_node(ns,'ShaderNodeTexNoise','R14_BUNDLE_PATCH_FIELD')
        patch_noise.noise_dimensions='3D'
        patch_noise.inputs['Scale'].default_value=2.4
        patch_noise.inputs['Detail'].default_value=1.25
        patch_noise.inputs['Roughness'].default_value=.42
        ls.new(field,patch_noise.inputs['Vector'])
        patch=_ramp(ns,ls,patch_noise.outputs['Fac'],
                    [(.39,(0,0,0,1)),(.59,(1,1,1,1))],'R14_GOLD_PATCH_MASK')
        olive=palette_node('R14_OLIVE_LARGE_SECTIONS',circles,
                           (.155,.162,.101,1),(.414,.410,.340,1))
        small_bundle=_math(ns,ls,'MULTIPLY',circles,small_mask)
        gold=palette_node('R14_GOLD_FINE_BUNDLES',small_bundle,
                          (.268,.178,.077,1),(.343,.260,.140,1))
        mature=palette_node('R14_HIERARCHICAL_PATCHES',patch,olive,gold)
        actual=palette_node('R14_OWNER_APPEARANCE',maturity.outputs[0],early,mature)
        actual=palette_node('R14_PURE_ONLY',pure.outputs[0],pigment,actual)
        ls.new(actual,p.inputs['Base Color'])
        ls.new(actual,p.inputs['Emission Color'])
        topdot=_node(ns,'ShaderNodeVectorMath','R14_TOP_FACE_DIRECTION')
        topdot.operation='DOT_PRODUCT';topdot.inputs[1].default_value=(0.,0.,1.)
        ls.new(geom.outputs['Normal'],topdot.inputs[0])
        top=_math(ns,ls,'MAXIMUM',topdot.outputs['Value'],0.)
        face_fill=_math(ns,ls,'ADD',.17,_math(ns,ls,'MULTIPLY',side,.16))
        face_fill=_math(ns,ls,'ADD',face_fill,_math(ns,ls,'MULTIPLY',top,.68))
        # Preserve chain emission and its R09 optics when pure is zero.
        oldfill=_math(ns,ls,'MULTIPLY',fill,_math(ns,ls,'SUBTRACT',1.,pure.outputs[0]))
        newfill=_math(ns,ls,'MULTIPLY',face_fill,pure.outputs[0])
        ls.new(_math(ns,ls,'ADD',oldfill,newfill),p.inputs['Emission Strength'])
        # A tinted transparent native surface reveals the intersecting
        # physical blade through the early cellulose. This replaces the
        # high-contrast selective transmission that regressed R13.
        tr=_node(ns,'ShaderNodeBsdfTransparent','R14_TINTED_MATRIX')
        tr.inputs['Color'].default_value=(.94,.88,.78,1)
        surface=_node(ns,'ShaderNodeMixShader','R14_EARLY_MATRIX_OPTICS')
        ls.new(_math(ns,ls,'MULTIPLY',pure.outputs[0],clear.outputs[0]),surface.inputs[0])
        ls.new(p.outputs[0],surface.inputs[1]);ls.new(tr.outputs[0],surface.inputs[2])
        ls.new(surface.outputs[0],out.inputs['Surface'])
    mat.diffuse_color = substrate
    mat['fiber_density_correction'] = density
    mat['fiber_reference_direction_unchanged'] = True
    return mat


def slice_volume_coordinates(nodes, links, texcoord):
    """Use the uncut source cube's coordinates inside both cut volume halves.

    Generated coordinates stretch each new mesh's bounding box to0..1, which
    duplicates an entire cloud in each half. The scene stores the inverse
    normalization in Object Color/Alpha, so Object coordinates recover the
    same continuous native volume field on both sides of the cutting plane.
    """
    info=_node(nodes,'ShaderNodeObjectInfo','UNCUT_VOLUME_DOMAIN')
    half_scale=_math(nodes,links,'MULTIPLY',info.outputs['Alpha'],.5)
    scaled=_node(nodes,'ShaderNodeVectorMath','VOLUME_UNNORMALIZE_SCALE')
    scaled.operation='SCALE'
    links.new(texcoord.outputs['Object'],scaled.inputs[0])
    links.new(half_scale,scaled.inputs['Scale'])
    offset=_node(nodes,'ShaderNodeVectorMath','VOLUME_UNCUT_COORDINATES')
    offset.operation='ADD'
    links.new(scaled.outputs['Vector'],offset.inputs[0])
    links.new(info.outputs['Color'],offset.inputs[1])
    return offset.outputs['Vector']


def _fog_material(stage, film):
    mat, ns, ls = _material('MICRO_%s_%s_VOLUME' % (film, stage))
    tex = _node(ns, 'ShaderNodeTexCoord')
    coord = slice_volume_coordinates(ns,ls,tex)
    clock = _node(ns, 'ShaderNodeValue', 'VOLUME_TIME')
    clock.outputs[0].default_value = 0
    subtract = _node(ns, 'ShaderNodeVectorMath', 'ATOM_CLOUD_CENTER' if stage=='atom' else None)
    subtract.operation = 'SUBTRACT'
    subtract.inputs[1].default_value = (0.5,0.5,0.78) if stage=='atom' else (0.5,0.5,0.5)
    ls.new(coord, subtract.inputs[0])
    length = _node(ns, 'ShaderNodeVectorMath')
    length.operation = 'LENGTH'
    ls.new(subtract.outputs[0], length.inputs[0])
    falloff = _math(ns, ls, 'SUBTRACT', 0.86, length.outputs['Value'])
    falloff = _math(ns, ls, 'MAXIMUM', falloff, 0)
    if stage=='atom':
        # Actual S1800 has a broad pale field, not a bright central ball.
        # Preserve the early clumpy cloud; mature atoms fill the cage edges.
        flat=_math(ns,ls,'ADD',.44,_math(ns,ls,'MULTIPLY',falloff,.20))
        uniform=_node(ns,'ShaderNodeMixRGB','ATOM_CLOUD_UNIFORMITY')
        uniform.inputs[0].default_value=0.0
        ls.new(falloff,uniform.inputs[1]);ls.new(flat,uniform.inputs[2]);falloff=uniform.outputs[0]
    noise = _node(ns, 'ShaderNodeTexNoise', 'MICRO_CLOUDS')
    noise.inputs['Scale'].default_value = 5.5 if stage == 'unknown' else (4.2 if stage=='atom' else 3.5)
    noise.inputs['Detail'].default_value = 3
    noise.inputs['Roughness'].default_value = 0.67
    ls.new(coord, noise.inputs['Vector'])
    pattern=noise.outputs['Fac']
    if stage in ('atom','unknown'):
        sparse=_math(ns,ls,'SUBTRACT',pattern,.40 if stage=='atom' else .42)
        sparse=_math(ns,ls,'MAXIMUM',sparse,0)
        sparse=_math(ns,ls,'MULTIPLY',sparse,4.0)
        sparse=_math(ns,ls,'POWER',sparse,2.0)
        if stage=='atom':
            blend=_node(ns,'ShaderNodeMixRGB','ATOM_CLOUD_LUMPINESS')
            blend.inputs[0].default_value=1.0
            ls.new(pattern,blend.inputs[1]);ls.new(sparse,blend.inputs[2]);pattern=blend.outputs[0]
        else:
            pattern=sparse
            noise.noise_dimensions='4D'
            ls.new(_math(ns,ls,'MULTIPLY',clock.outputs[0],.12),noise.inputs['W'])
    mottled = _math(ns, ls, 'MULTIPLY', pattern, falloff)
    if stage=='atom':
        # Both EEVEE and Cycles R03 made an even bright central column.
        # Source W1800 has an upper cloud and a substantially darker lower
        # region. A native vertical envelope changes distribution, not only
        # the overall exposure. R04 must be compared at the same engine.
        xyz=_node(ns,'ShaderNodeSeparateXYZ','ATOM_CLOUD_HEIGHT')
        ls.new(coord,xyz.inputs[0])
        height=_math(ns,ls,'SUBTRACT',xyz.outputs['Z'],.80,name='ATOM_CLOUD_CENTER_HEIGHT')
        height=_math(ns,ls,'DIVIDE',height,.27,name='ATOM_CLOUD_HEIGHT_WIDTH')
        square=_math(ns,ls,'MULTIPLY',height,height)
        exponent=_math(ns,ls,'MULTIPLY',square,-1.0)
        envelope=_math(ns,ls,'EXPONENT',exponent,name='UPPER_ATOM_CLOUD_ENVELOPE')
        mottled=_math(ns,ls,'MULTIPLY',mottled,envelope)
    color, density, emissive = {
        'atom': ((0.66,0.72,0.94,1), 2.1, 1.25),
        'quarks': ((0.70,0.55,0.43,1), 1.8, 0.52),
        'unknown': ((0.12,0.12,0.29,1), 1.0, 0.26),
        'planck': ((0.24,0.47,0.57,1), 1.0, 0.4),
    }[stage]
    out = _node(ns, 'ShaderNodeOutputMaterial')
    volume = _node(ns, 'ShaderNodeVolumePrincipled', 'ATOM_CLOUD_VOLUME' if stage=='atom' else None)
    volume.inputs['Color'].default_value = color
    volume.inputs['Anisotropy'].default_value = 0.1
    volume.inputs['Emission Color'].default_value = color
    if stage == 'planck':
        # R04 actual EEVEE64 QA: larger angular foam cells, less cloud wash.
        # Source50..53s retains its cube but the internal web moves. A native
        # flowing coordinate field keeps this outro alive at every frame.
        motion = _node(ns, 'ShaderNodeCombineXYZ', 'FOAM_DRIFT')
        for socket,speed in zip(motion.inputs,(.012,-.009,.014)):
            ls.new(_math(ns,ls,'MULTIPLY',clock.outputs[0],speed),socket)
        flow = _node(ns, 'ShaderNodeVectorMath', 'FOAM_FLOW_POSITION')
        flow.operation='ADD';ls.new(coord,flow.inputs[0]);ls.new(motion.outputs[0],flow.inputs[1])
        warp_noise = _node(ns, 'ShaderNodeTexNoise', 'FOAM_WARP')
        warp_noise.noise_dimensions='4D'
        warp_noise.inputs['Scale'].default_value = 4.0
        warp_noise.inputs['Detail'].default_value = 2.5
        ls.new(flow.outputs[0], warp_noise.inputs['Vector'])
        ls.new(_math(ns,ls,'MULTIPLY',clock.outputs[0],.14),warp_noise.inputs['W'])
        warp = _node(ns, 'ShaderNodeVectorMath')
        warp.operation = 'SCALE'
        warp.inputs['Scale'].default_value = 0.085
        ls.new(warp_noise.outputs['Color'], warp.inputs[0])
        add = _node(ns, 'ShaderNodeVectorMath')
        add.operation = 'ADD'
        ls.new(flow.outputs[0], add.inputs[0])
        ls.new(warp.outputs[0], add.inputs[1])
        vor = _node(ns, 'ShaderNodeTexVoronoi', 'QUANTUM_FOAM_WEB')
        vor.feature = 'DISTANCE_TO_EDGE'
        vor.inputs['Scale'].default_value = 7.0
        ls.new(add.outputs[0], vor.inputs['Vector'])
        edge = _ramp(ns, ls, vor.outputs['Distance'], [
            (0.0, (1,1,1,1)), (0.016, (0.65,0.65,0.65,1)),
            (0.040, (0,0,0,1))], 'FOAM_FILAMENT_WIDTH')
        edge_strength = _math(ns, ls, 'MULTIPLY', edge, 1.40)
        base = _math(ns, ls, 'MULTIPLY', mottled, 0.30)
        d = _math(ns, ls, 'ADD', base, edge_strength)
        e = _math(ns, ls, 'MULTIPLY', edge, .95)
        e = _math(ns, ls, 'ADD', e, 0.015)
        # Source outro contains blue and violet regions, rather than one cyan.
        tint_noise=_node(ns,'ShaderNodeTexNoise','FOAM_BROAD_COLOR_FIELD')
        tint_noise.inputs['Scale'].default_value=1.55
        tint_noise.inputs['Detail'].default_value=2.0
        ls.new(flow.outputs[0],tint_noise.inputs['Vector'])
        tint=_ramp(ns,ls,tint_noise.outputs['Fac'],[
            (.35,(.18,.35,.49,1)),(.48,(.23,.33,.48,1)),
            (.61,(.29,.27,.51,1))],'FOAM_BLUE_VIOLET_PALETTE')
        # R17 actual final lower cube ROI (340,1390)-(690,1510):
        # S source median21/55/73, W21/52/72, native38/39/55 both.
        # Restore the lower blue-green region using the continuous *native*
        # source-volume height, not a camera-space gradient. Keep the web,
        # motion, density, geometry, and camera unchanged.
        height=_node(ns,'ShaderNodeSeparateXYZ','R19_FOAM_SOURCE_HEIGHT')
        ls.new(coord,height.inputs[0])
        cool=_ramp(ns,ls,height.outputs['Z'],[
            (.10,(.84,.84,.84,1)),(.28,(.67,.67,.67,1)),
            (.64,(0,0,0,1))],'R19_FOAM_LOWER_COOL_WEIGHT')
        palette=_node(ns,'ShaderNodeMixRGB','R19_FOAM_HEIGHT_COLOR')
        ls.new(cool,palette.inputs[0]);ls.new(tint,palette.inputs[1])
        palette.inputs[2].default_value=(.060,.355,.54,1)
        ls.new(palette.outputs[0],volume.inputs['Color'])
        ls.new(palette.outputs[0],volume.inputs['Emission Color'])
    else:
        d = _math(ns, ls, 'MULTIPLY', mottled, density)
        e = _math(ns, ls, 'MULTIPLY', mottled, emissive, name='ATOM_CLOUD_EMISSION' if stage=='atom' else None)
    if stage=='atom':
        alpha=_node(ns,'ShaderNodeValue','CARBON_CLOUD_ALPHA')
        alpha.outputs[0].default_value=1.0
        d=_math(ns,ls,'MULTIPLY',d,alpha.outputs[0])
        e=_math(ns,ls,'MULTIPLY',e,alpha.outputs[0])
    if stage=='quarks':
        from proton_field import configure_quark_volume
        d,e=configure_quark_volume(mat,coord,d,e,volume)
    ls.new(d, volume.inputs['Density'])
    ls.new(e, volume.inputs['Emission Strength'])
    ls.new(volume.outputs['Volume'], out.inputs['Volume'])
    mat.diffuse_color = color
    return mat


def set_volume_time(handle, seconds):
    """Frame-derived procedural motion, stable for independent render chunks."""
    seen=set()
    for ob in handle['objects']:
        if ob.type!='MESH':continue
        for material in ob.data.materials:
            if not material or material in seen or not material.use_nodes:continue
            seen.add(material)
            clock=material.node_tree.nodes.get('VOLUME_TIME')
            if clock:clock.outputs[0].default_value=float(seconds)-52.0


def _cube(name, material, parent, role='solid'):
    verts = [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
             (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),
             (2,3,7,6),(3,0,4,7)]
    mesh = bpy.data.meshes.new(name+'_MESH')
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(material)
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    ob.parent = parent
    ob['micro_role'] = role
    return ob


def _cage(name, parent, radius=0.0032):
    vertices=[]
    faces=[]
    corners=[Vector((x,y,z)) for x in (-1,1) for y in (-1,1) for z in (-1,1)]
    for a, p in enumerate(corners):
        for b, q in enumerate(corners):
            if b<=a or sum(abs(p[k]-q[k])>0.1 for k in range(3)) != 1:
                continue
            axis=(q-p).normalized()
            ref=Vector((0,0,1)) if abs(axis.z)<0.9 else Vector((0,1,0))
            u=axis.cross(ref).normalized()*radius
            v=axis.cross(u).normalized()*radius
            base=len(vertices)
            for point in (p,q):
                for j in range(8):
                    angle=2*math.pi*j/8
                    vertices.append(tuple(point+u*math.cos(angle)+v*math.sin(angle)))
            for j in range(8):
                faces.append((base+j,base+(j+1)%8,base+8+(j+1)%8,base+8+j))
            faces.append(tuple(base+j for j in reversed(range(8))))
            faces.append(tuple(base+8+j for j in range(8)))
    mesh=bpy.data.meshes.new(name+'_MESH')
    mesh.from_pydata(vertices,[],faces)
    mat=_principled(name+'_LIGHT', (0.77,0.9,1), roughness=0.3, emission=1.0)
    mesh.materials.append(mat)
    ob=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(ob)
    ob.parent=parent
    ob['micro_role']='wireframe'
    return ob


def _sphere_mesh(name, material, segments=24, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=1)
    template=bpy.context.object
    mesh=template.data
    mesh.name=name+'_MESH'
    mesh.materials.append(material)
    for poly in mesh.polygons:
        poly.use_smooth=True
    bpy.data.objects.remove(template,do_unlink=True)
    return mesh


def _sphere(name, mesh, parent, position, radius, role='particle'):
    ob=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(ob)
    ob.parent=parent
    ob.location=position
    ob.scale=(radius,radius,radius)
    ob['micro_role']=role
    return ob


def build_micro(stage, film='watermelon'):
    if stage not in STAGES:
        raise ValueError('Unknown stage %r; expected %s' % (stage,STAGES))
    root=bpy.data.objects.new('MICRO_%s_%s_ROOT' % (film,stage),None)
    bpy.context.collection.objects.link(root)
    root.empty_display_type='PLAIN_AXES'
    root['micro_stage']=stage
    root['micro_film']=film
    root['native_procedural']=True
    objects=[]
    tag='MICRO_%s_%s' % (film,stage)
    if stage in ('tissue','cells'):
        objects.append(_cube(tag,_flesh_material(stage,film),root))
    elif stage in ('cell_wall','cellulose'):
        objects.append(_cube(tag,_wall_material(stage,film),root))
        if stage=='cellulose':
            objects.append(_cage(tag+'_EDGE',root,radius=0.002))
    elif stage=='molecules':
        objects.append(_cage(tag+'_EDGE',root))
        materials={
            'C': _principled(tag+'_CARBON',(0.007,0.012,0.022),0.14,0.06,rim=True),
            'O': _principled(tag+'_OXYGEN',(0.40,0.014,0.006),0.15,0.025,rim=True),
            'H': _principled(tag+'_HYDROGEN',(0.25,0.27,0.29),0.25,0.02,rim=True),
        }
        _carbon_shell_material(materials['C'])
        # R15 source ROI: near-white glints cover 4.83% versus 3.15% in
        # W1609. Reduce the actual specular/coat contribution, not exposure.
        for kind in ('C','O'):
            surface=next(n for n in materials[kind].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
            surface.inputs['Roughness'].default_value=.25 if kind=='C' else .24
            surface.inputs['Specular IOR Level'].default_value=.27
            surface.inputs['Coat Weight'].default_value=.08
            surface.inputs['Coat Roughness'].default_value=.36
        # Expose the red/black lobes beneath the pale hydrogen shell. Native
        # sphere geometry and rigid bond poses are retained, not remapped.
        hn=materials['H'].node_tree.nodes;hl=materials['H'].node_tree.links
        ho=next(n for n in hn if n.type=='OUTPUT_MATERIAL')
        hs=ho.inputs['Surface'].links[0].from_socket
        hp=next(n for n in hn if n.type=='BSDF_PRINCIPLED')
        hp.inputs['Coat Weight'].default_value=.06
        hp.inputs['Specular IOR Level'].default_value=.24
        hp.inputs['Roughness'].default_value=.29
        ht=_node(hn,'ShaderNodeBsdfTransparent','R14_PALE_SHELL_CLEAR')
        ht.inputs['Color'].default_value=(.88,.91,.95,1)
        hm=_node(hn,'ShaderNodeMixShader','R14_PALE_SHELL_MIX')
        hm.inputs[0].default_value=.20
        hl.new(hs,hm.inputs[1]);hl.new(ht.outputs[0],hm.inputs[2])
        hl.new(hm.outputs[0],ho.inputs['Surface'])
        meshes={kind:_sphere_mesh(tag+'_'+kind,mat) for kind,mat in materials.items()}
        # Only the six carbons that reach the extreme close-up need a fine
        # silhouette. Keep the other642 atom meshes at their existing density.
        close_carbon=_sphere_mesh(tag+'_CLOSE_CARBON',materials['C'],segments=64,rings=40)
        from molecular_layout import molecular_layout
        from molecular_reprojection import _owner
        # The selected upper octant is already a blue-shell illustration by
        # W90/S81, while the lower rejected octant remains colored. R16
        # retained three opaque H/O lobes. Keep their element, fixed center,
        # and discard owner; use a separate optical variant only in the
        # terminal selected material domain, not across all H/O spheres.
        selected_meshes={}
        for count, atom in enumerate(molecular_layout(film)):
            kind=atom['kind']
            shape=close_carbon if kind=='C' and atom['molecule_id']==13 else meshes[kind]
            if kind in ('H','O') and _owner(atom['position'])>=91:
                if kind not in selected_meshes:
                    selected=materials[kind].copy()
                    selected.name=tag+'_'+kind+'_TERMINAL_SELECTED_SHELL'
                    selected['r17_late_selected_shell']=True
                    _carbon_shell_material(selected)
                    selected_meshes[kind]=_sphere_mesh(tag+'_'+kind+'_TERMINAL_SHELL',selected,segments=48,rings=32)
                shape=selected_meshes[kind]
            ob=_sphere(tag+'_%s_%03d'%(kind,count),shape,root,
                       atom['position'],atom['radius'],'atom_'+kind)
            ob['molecule_id']=atom['molecule_id'];ob['molecule_atom_id']=atom['atom_id']
            ob['molecule_neighbors']=atom['bonded_to']
            if atom['focus']:ob['focus_carbon']=True
            objects.append(ob)
        root['molecular_layout']='27 independently posed native ring clusters; 6C/6O/12H each'
        cloud_mat=_fog_material('atom',film)
        cloud_mat.name=tag+'_LATE_CARBON_CLOUD';cloud_mat['late_carbon_cloud']=True
        cloud_mat.node_tree.nodes['CARBON_CLOUD_ALPHA'].outputs[0].default_value=0.0
        cloud=_cube(tag+'_LATE_CARBON_CLOUD',cloud_mat,root,'volume')
        cloud['late_carbon_cloud']=True;objects.append(cloud)
    elif stage in ('atom','quarks','unknown','planck'):
        cloud_material=_fog_material(stage,film)
        cloud=_cube(tag+'_CLOUD',cloud_material,root,'volume')
        objects.append(cloud)
        objects.append(_cage(tag+'_EDGE',root))
        if stage=='quarks':cloud['r20_late_quark_box']=True
        if stage=='atom':
            material=_carbon_shell_material(_principled(tag+'_CARBON_SHELL',(.007,.012,.022),.14,.06,rim=True),1.0)
            mesh=_sphere_mesh(tag+'_CARBON_SHELL',material,segments=64,rings=40)
            # The same carbon continues from the final molecular octant.
            from molecular_layout import RADII
            shell=_sphere(tag+'_CARBON_SHELL',mesh,root,(-.5,.5,.5),RADII['C']*8,'atom_C')
            shell['focus_carbon']=True;shell['atom_entry_shell']=True;objects.append(shell)
        if stage=='quarks':
            # At the first Z cut the actual spherical volume is physically
            # split, rather than replacing it with a beige cube. Subsequent
            # cubes sample the same rest-coordinate field. Internal colored
            # lobes are generated by the native volume, not detached dots.
            from proton_field import INITIAL_CENTER,INITIAL_RADIUS
            sphere_mesh=_sphere_mesh(tag+'_ENTRY_PROTON',cloud_material,segments=64,rings=40)
            sphere=_sphere(tag+'_ENTRY_PROTON',sphere_mesh,root,
                           INITIAL_CENTER,INITIAL_RADIUS,'volume')
            sphere['r20_early_proton_volume']=True
            objects.append(sphere)
    elif stage=='nucleus':
        objects.append(_cage(tag+'_EDGE',root))
        warm=_nucleon_material(tag+'_PROTON',True)
        cool=_nucleon_material(tag+'_NEUTRON',False)
        meshes=[_sphere_mesh(tag+'_P',warm),_sphere_mesh(tag+'_N',cool)]
        positions=[]
        for k in (-1,1):
            positions += [(k*.24,0,-.2),(0,k*.24,-.2),(k*.24,0,.2),(0,k*.24,.2)]
        positions += [(-.17,-.17,0),(.17,.17,0),(-.17,.17,0),(.17,-.17,0)]
        warm_indices={0,4,5,7,9,11}
        for i,pos in enumerate(positions):
            # Source W135: blue upper/left and central front nucleons;
            # peach right/lower nucleons. Geometry remains unchanged.
            objects.append(_sphere(tag+'_NUCLEON_%02d'%i,meshes[0 if i in warm_indices else 1],root,pos,.215,'nucleon'))
    return {'root':root,'objects':objects,'bounds':((-1,-1,-1),(1,1,1)),
            'stage':stage,'film':film,'native_procedural':True}


def carbon_transition_state(film,count,phase=0.0):
    """Absolute displayed count, so random-access chunks get identical controls.

    R04 S1800 source/actual middle medians186/195/213 versus79/86/104
    establish that the mature cloud needs substantial lower-body fill. The
    source entry is translucent blue; it grows pale over the following cuts.
    """
    atom_start=84 if film=='strawberry' else 93
    q=float(count)+float(phase)-atom_start
    def ease(x):
        x=max(0.0,min(1.0,x));return x*x*(3-2*x)
    middle=ease(q/4.0);mature=ease((q-4.0)/6.0)
    return {'glass':ease((q+6.0)/2.0),
            'selected_shell':ease(q+4.0),
            'molecular_cloud':ease((q+3.0)/2.0),
            'entry_shell':1.0-ease(q/.85),
            'pale_atom_progress':ease((q-2.0)/8.0),
            'atom_center_z':.5+.28*middle-.23*mature,
            'atom_width_z':.55-.28*middle+.43*mature}


def set_carbon_transition(handle,count,phase=0.0):
    """Update shared native materials after prepare(), including live history.

    Root calls for every loaded molecules/atom handle. The chain builder removes
    the late volume; chain materials stay opaque-to-alpha as before.
    """
    if handle.get('stage') not in ('molecules','atom'):return
    state=carbon_transition_state(handle['film'],count,phase)
    seen=set()
    for ob in handle['objects']:
        if ob.type!='MESH':continue
        for material in ob.data.materials:
            if not material or material in seen or not material.use_nodes:continue
            seen.add(material);ns=material.node_tree.nodes
            control=ns.get('CARBON_GLASS_PROGRESS')
            if control:control.outputs[0].default_value=state['selected_shell'] if material.get('r17_late_selected_shell') else state['glass']
            visible=ns.get('CARBON_SHELL_VISIBILITY')
            if visible:visible.outputs[0].default_value=state['entry_shell'] if handle['stage']=='atom' else 1.0
            alpha=ns.get('CARBON_CLOUD_ALPHA')
            if not alpha:continue
            is_late=bool(material.get('late_carbon_cloud'))
            alpha.outputs[0].default_value=state['molecular_cloud'] if is_late else 1.0
            mix=0.0 if is_late else state['pale_atom_progress']
            center=.5 if is_late else state['atom_center_z']
            width=.55 if is_late else state['atom_width_z']
            ns['ATOM_CLOUD_CENTER'].inputs[1].default_value=(.5,.5,center)
            ns['ATOM_CLOUD_CENTER_HEIGHT'].inputs[1].default_value=center
            ns['ATOM_CLOUD_HEIGHT_WIDTH'].inputs[1].default_value=width
            # Actual R18 S1800 fixed interior ROI210/220/230 source vs
            # 232/245/255 native. Preserve entry and reduce mature emission.
            ns['ATOM_CLOUD_EMISSION'].inputs[1].default_value=.38+.62*mix
            ns['ATOM_CLOUD_UNIFORMITY'].inputs[0].default_value=mix
            ns['MICRO_CLOUDS'].inputs['Scale'].default_value=3.6+.6*mix
            lumpiness=ns.get('ATOM_CLOUD_LUMPINESS')
            if lumpiness:lumpiness.inputs[0].default_value=1.0-mix
            color=tuple(a+(b-a)*mix for a,b in zip((.16,.27,.62,1),(.75,.77,.82,1)))
            volume=ns['ATOM_CLOUD_VOLUME']
            volume.inputs['Color'].default_value=color;volume.inputs['Emission Color'].default_value=color


def set_material_detail(handle, scale):
    """Adjust cell/fiber procedural scale without rebuilding geometry."""
    seen=set()
    for ob in handle['objects']:
        if ob.type!='MESH':
            continue
        for mat in ob.data.materials:
            if not mat or mat.name in seen or not mat.use_nodes:
                continue
            seen.add(mat.name)
            set_fiber_material_detail(mat,scale)


def set_fiber_material_detail(mat,scale):
    """Update native fiber detail, including copied transition materials."""
    n=mat.node_tree.nodes.get('MICRO_SCALE')
    if n:n.outputs[0].default_value=float(scale)
    pores=mat.node_tree.nodes.get('FIBER_PORE_VISIBILITY')
    if pores:
        p=max(0.0,min(1.0,(3.4-float(scale))/1.8));p=p*p*(3-2*p)
        pores.outputs[0].default_value=p
        circles=mat.node_tree.nodes.get('ELLIPTIC_PORE_MASK')
        if circles:
            circles.color_ramp.elements[0].position=.28+.14*p
            circles.color_ramp.elements[-1].position=.36+.14*p


def set_flesh_progress(handle, count, phase=0.0):
    """Set shared tissue/cell controls after prepare(); no geometry rebuild.

    Count and phase are the existing counter/timing values. Source materials are
    shared with the cut halves; a single update reaches both halves correctly.
    """
    if handle.get('stage') not in ('tissue', 'cells'):
        return {}
    film = handle['film']
    q = float(count) + max(0.0, min(1.0, float(phase))) - (9 if film == 'watermelon' else 0)

    def smooth_between(a, b, value):
        v = max(0.0, min(1.0, (value-a)/(b-a)))
        return v*v*(3.0-2.0*v)

    strawberry = film == 'strawberry'
    controls = {
        'MICRO_SCALE': 16.0,  # Constant: root owns absolute selected-octant coordinates.
        'CELL_WEB_VISIBILITY': (smooth_between(7.0, 10.0, q) if strawberry else smooth_between(6.0, 9.0, q)),
        'CELL_MATURITY': smooth_between(17.0, 25.0, q),
        # Clipping performs most core removal; this late residual fade is a
        # fallback and remains explicitly adjustable after native-image QA.
        'PITH_VISIBILITY': (1.0-smooth_between(8.5, 10.0, q)) if strawberry else 0.0,
        'VASCULAR_RAY_VISIBILITY': .70*(1.0-smooth_between(7.5, 11.0, q)) if strawberry else 0.0,
        'VASCULAR_FLECK_VISIBILITY': .58*(1.0-smooth_between(9.0, 13.0, q)) if strawberry else 0.0,
    }
    seen = set()
    for ob in handle['objects']:
        if ob.type != 'MESH':
            continue
        for mat in ob.data.materials:
            if not mat or not mat.use_nodes or mat.name in seen:
                continue
            seen.add(mat.name)
            for name, value in controls.items():
                node = mat.node_tree.nodes.get(name)
                if node:
                    node.outputs[0].default_value = value
            width=mat.node_tree.nodes.get('CELL_WALL_WIDTH')
            if width:
                maturity=controls['CELL_MATURITY']
                width.color_ramp.elements[0].position=.012*(1-maturity)+.004*maturity
                width.color_ramp.elements[-1].position=.055*(1-maturity)+.022*maturity
    return {'equivalent_count': q, **controls}
