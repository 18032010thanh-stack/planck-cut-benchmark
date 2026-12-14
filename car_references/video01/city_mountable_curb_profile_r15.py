"""Inactive one-profile feasibility candidate for the near city curb.

This is a finite, load-bearing concrete profile, not an overlay or a hidden
support plane.  Its height, toe and colour split are declared construction
inferences: the reference resolves the beige/salmon boundary, not a 14 cm
vertical face.  The frozen Z ground and every vehicle/camera module remain
unchanged.  No native callsite is installed by this module.
"""
from pathlib import Path
import hashlib
import json
import math

VERSION = 'V01_R15_MOUNTABLE_CURB_PROFILE_FEASIBILITY_01'
SOURCE_READ_SHA256 = 'f8d93a74ee0490665a4c6868ef353110146a12ec800da90f3e296e390ffe620c'
TOP_EDGE_X_M = 1.085
TOP_Z_M = .14
RAMP_WIDTH_M = .35
ROUND_FRACTION = .20
TOP_WIDTH_M = .20
BOTTOM_Z_M = -.035
PROFILE_SEGMENTS = 140
Y_SCOPE_M = (-20., 22.5)
LIFT_M = .141
LIFT_FRAME_KNOTS = (500.20, 503.65, 507.0, 510.35)


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True,
                         separators=(',', ':')).encode()).hexdigest()


def _integrated_smoothstep(u):
    return u*u*u - .5*u*u*u*u


def analytic_height(x):
    """C2 profile with a constant-slope centre and rounded toe/shoulder.

    C2 is spatial regularity of this construction profile. It does not imply
    C2 wheel motion: the highest tire/surface contact can switch triangles.
    """
    x = float(x)
    if not math.isfinite(x):
        raise ValueError('Finite profile coordinate required')
    t = (x-(TOP_EDGE_X_M-RAMP_WIDTH_M))/RAMP_WIDTH_M
    e = ROUND_FRACTION
    if t <= 0.:
        return 0.
    if t >= 1.:
        return TOP_Z_M
    if t < e:
        return TOP_Z_M*e*_integrated_smoothstep(t/e)/(1.-e)
    if t > 1.-e:
        return TOP_Z_M-TOP_Z_M*e*_integrated_smoothstep((1.-t)/e)/(1.-e)
    return TOP_Z_M*(t-e/2.)/(1.-e)


def profile_points():
    toe = TOP_EDGE_X_M-RAMP_WIDTH_M
    return [(toe+RAMP_WIDTH_M*i/PROFILE_SEGMENTS,
             analytic_height(toe+RAMP_WIDTH_M*i/PROFILE_SEGMENTS))
            for i in range(PROFILE_SEGMENTS+1)] + [(TOP_EDGE_X_M+TOP_WIDTH_M, TOP_Z_M)]


def actual_mesh_height(x):
    """Exact piecewise-planar top height of the exported concrete mesh."""
    x = float(x)
    points = profile_points()
    if x <= points[0][0]:
        return 0.
    if x >= TOP_EDGE_X_M:
        return TOP_Z_M
    u = (x-points[0][0])/RAMP_WIDTH_M*PROFILE_SEGMENTS
    i = min(PROFILE_SEGMENTS-1, int(u))
    a, b = points[i], points[i+1]
    return a[1]+(x-a[0])/(b[0]-a[0])*(b[1]-a[1])


def wheel_lift_state(frame):
    """One declared C2 clearance envelope, not a solved suspension model.

    It is evaluated in the same physical clock as the frozen spatial scene.
    A positive tire/surface gap must be reported as loss of contact; this
    function never silently relabels such samples as ground-supported.
    """
    from . import departure_physical_clock_r15 as CLOCK
    tau = CLOCK.physical_time(frame)
    a, b, c, d = [CLOCK.physical_time(f) for f in LIFT_FRAME_KNOTS]
    if tau <= a or tau >= d:
        h, v, acc = 0., 0., 0.
    elif b <= tau <= c:
        h, v, acc = LIFT_M, 0., 0.
    else:
        start, end, sign = (a, b, 1.) if tau < b else (c, d, -1.)
        duration = end-start
        u = (tau-start)/duration
        s = u*u*u*(10.+u*(-15.+6.*u))
        ds = 30.*u*u*(1.-u)*(1.-u)
        dds = 60.*u*(1.-u)*(1.-2.*u)
        h = LIFT_M*(s if sign>0 else 1.-s)
        v = sign*LIFT_M*ds/duration
        acc = sign*LIFT_M*dds/(duration*duration)
    return {'frame': float(frame), 'physical_time_seconds': tau,
            'clock_contract_sha256': CLOCK.CLOCK_SHA256,
            'rear_left_lift_m': h, 'vertical_speed_m_per_s': v,
            'vertical_acceleration_m_per_s2': acc,
            'C2_at_all_declared_knots': True,
            'ground_contact_or_suspension_force_not_inferred_from_this_envelope': True}


def finite_geometry():
    """Closed concrete extrusion; no frame or camera-dependent geometry."""
    top = profile_points()
    section = top+[(top[-1][0], BOTTOM_Z_M), (top[0][0], BOTTOM_Z_M)]
    n = len(section)
    vertices = [(x, y, z) for y in Y_SCOPE_M for x, z in section]
    # Cross-section is clockwise in XZ; these windings point outward.
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    faces += [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)]
    materials = [0, 0]+[1 if i < PROFILE_SEGMENTS else 0 for i in range(n)]
    return {'vertices': vertices, 'faces': faces, 'material_indices': materials,
            'material_semantics': {0: 'beige upper curb and concealed concrete sides',
                                   1: 'salmon/pink concrete gutter ramp; explicit inference'},
            'y_scope_m': Y_SCOPE_M, 'profile_sha256': _digest(top),
            'geometry_sha256': _digest({'vertices': vertices, 'faces': faces})}


def contract():
    return {'schema': VERSION, 'source_module_sha256': _sha(__file__),
            'source_independent_boundary_read_sha256': SOURCE_READ_SHA256,
            'one_profile_no_optimizer_or_vehicle_edit': True,
            'top_edge_x_m': TOP_EDGE_X_M, 'top_z_m': TOP_Z_M,
            'toe_x_m': TOP_EDGE_X_M-RAMP_WIDTH_M,
            'ramp_width_m': RAMP_WIDTH_M, 'top_width_m': TOP_WIDTH_M,
            'round_blend_length_each_end_m': RAMP_WIDTH_M*ROUND_FRACTION,
            'maximum_slope': TOP_Z_M/(RAMP_WIDTH_M*(1.-ROUND_FRACTION)),
            'maximum_grade_angle_degrees': math.degrees(math.atan(
                TOP_Z_M/(RAMP_WIDTH_M*(1.-ROUND_FRACTION)))),
            'fixed_ground_Z_candidate_changed': False,
            'finite_geometry': finite_geometry(),
            'height_toe_and_colour_split_are_inferred_not_source_measurements': True,
            'road_near_edge_must_be_trimmed_to_actual_toe_before_native_install': True,
            'highest_structural_surface_required': True,
            'one_authored_wheel_clearance_envelope': {
                'frame_knots': LIFT_FRAME_KNOTS, 'peak_lift_m': LIFT_M,
                'shape': 'quintic rise, plateau, quintic fall',
                'units': 'derivatives in shared physical tau; no second clock scaling',
                'one_candidate_no_optimizer': True,
                'positive_tire_surface_gaps_are_not_contacts': True},
            'native_installed': False, 'physical_motion_pass': False, 'visual_pass': False}
