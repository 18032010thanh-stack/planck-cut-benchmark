"""Deterministic, finite tire-smoke eddies in world coordinates.

Numerical density construction only: no Blender, camera or image input.
The R12 candidate replaces continuous swept tubes and absolute-density
clipping with discrete release events, expanding soft compact support and
coherent three-dimensional air channels. Parameters are visual hypotheses,
not recovered fluid settings. Native image and motion QA remain required.
"""
from __future__ import annotations

import math

FPS = 24.
FIRST_FRAME = 500.
RELEASE_INTERVAL_FRAMES = 1.65
MAX_EDDIES_PER_TRACK = 24
UNDILUTED_AGE_SECONDS = .40


def smooth(values):
    import numpy as np
    x = np.clip(values, 0., 1.)
    return x*x*(3.-2.*x)


def _scalar_random(index, lane, salt):
    value = (int(index)*73856093 ^ int(lane+1)*19349663 ^ int(salt)) & 0xffffffff
    value = ((value ^ (value >> 13))*1274126177) & 0xffffffff
    value ^= value >> 16
    return value/4294967295.


def _sample_track(track, births, frame):
    import numpy as np
    if frame <= births[0]:
        return np.asarray(track[0], dtype=float)
    if frame >= births[-1]:
        return np.asarray(track[-1], dtype=float)
    index = next(i for i in range(len(births)-1) if births[i] <= frame <= births[i+1])
    u = (frame-births[index])/(births[index+1]-births[index])
    return (1.-u)*np.asarray(track[index])+u*np.asarray(track[index+1])


def release_eddies(state):
    """Stable release IDs and poses from the uncompressed original history.

    Birth poses interpolate the immutable absolute-clock history available
    in the first integer output frame containing that release. Their world
    positions are identical when rebuilding a later frame, independently of
    the adaptive legacy polyline. Only smoke growth/advection depends on age.
    """
    import numpy as np
    frame = float(state['frame'])
    births = state.get('emission_birth_frames', state['birth_frames'])
    tracks = state.get('emission_tire_tracks_world_m', state['tire_tracks_world_m'])
    eddies = []
    for lane, track in enumerate(tracks):
        # Both launch contacts have one finite pre-roll cloud. Stagger later
        # releases slightly: two perfect mirrored bead strings look artificial.
        phase = .55*lane
        release_frames = [float(births[0])]+[
            FIRST_FRAME+phase+i*RELEASE_INTERVAL_FRAMES
            for i in range(MAX_EDDIES_PER_TRACK)
            if FIRST_FRAME+phase+i*RELEASE_INTERVAL_FRAMES <= frame]
        for release_id, birth in enumerate(release_frames):
            age = max(0., (frame-birth)/FPS)
            if age >= 2.2:
                continue
            origin = _sample_track(track, births, birth)
            # The launch seed predates S23. Clamping this lookup to F500
            # samples a future tire pose and reverses its release tangent.
            # Use the available past interval; the very first finite seed
            # has no prior history and deliberately retains zero speed.
            previous_frame = max(float(births[0]), birth-.75)
            previous = _sample_track(track, births, previous_frame)
            velocity_interval_frames = birth-previous_frame
            displacement = origin[:2]-previous[:2]
            length = float(np.linalg.norm(displacement))
            if velocity_interval_frames > 0. and length > 1e-6:
                tangent = displacement/length
                speed = min(38., length/velocity_interval_frames*FPS)
            else:
                tangent = np.asarray([0., -1.])
                speed = 0.
            lateral = np.asarray([-tangent[1], tangent[0]])
            outward = 1. if lane == 0 else -1.
            variation = _scalar_random(release_id, lane, 10723)
            phase_angle = math.tau*_scalar_random(release_id, lane, 64891)
            growth = math.sqrt(age)
            # Finite clouds spread across the tire path, not a path capsule.
            along = .24+.42*growth+.028*speed
            across = (.25+.78*growth)*(.84+.24*variation)
            vertical = (.18+.30*growth)*(.90+.12*variation)
            curl = math.sin(phase_angle+age*2.1)
            drift = (.12+.24*variation)*age
            center_xy = origin[:2]+outward*lateral*drift+tangent*(-.06*age)
            center_xy += np.asarray([.13, -.035])*age
            center_z = .12+.14*growth+.045*curl*min(age/.2, 1.)
            amplitude = float(smooth(age/.075))*float(smooth((2.2-age)/.7))
            amplitude *= (.83+.17*variation)/(1.+.22*age)
            undiluted_amplitude = amplitude
            support_volume = along*across*vertical
            dilution = 1.
            reference_volume = support_volume
            if age > UNDILUTED_AGE_SECONDS:
                # R12A let a detached cloud grow in all three dimensions
                # while retaining almost its original extinction. Its old
                # cohorts therefore gained optical mass and merged into a
                # foreground veil. Retain the young source core; after the
                # mixing interval dilute by the actual ellipsoid growth.
                # The remaining lifetime fade still decreases this mass
                # proxy. No global density gain or spatial support changes.
                mature_growth = math.sqrt(UNDILUTED_AGE_SECONDS)
                reference_volume = (
                    (.24+.42*mature_growth+.028*speed)*
                    ((.25+.78*mature_growth)*(.84+.24*variation))*
                    ((.18+.30*mature_growth)*(.90+.12*variation)))
                dilution = reference_volume/support_volume
                amplitude *= dilution
            eddies.append({
                'id': f'tire_{lane}_release_{release_id:02d}',
                'lane': lane, 'birth_frame': birth, 'age_seconds': age,
                'birth_world_m': origin.tolist(),
                'center_world_m': [float(center_xy[0]), float(center_xy[1]), center_z],
                'tangent_xy': tangent.tolist(), 'lateral_xy': lateral.tolist(),
                'radii_m': [along, across, vertical],
                'amplitude': amplitude, 'phase': phase_angle,
                'birth_speed_m_per_s': speed,
                'birth_velocity_sample_frames': [previous_frame, birth],
                'birth_velocity_basis': 'Causal rear-contact finite difference; first finite seed has zero-speed bootstrap',
                'undiluted_age_seconds': UNDILUTED_AGE_SECONDS,
                'undiluted_amplitude': undiluted_amplitude,
                'volume_dilution_factor': dilution,
                'support_volume_product_m3': support_volume,
                'reference_volume_product_m3': reference_volume,
                'optical_mass_proxy_m3': amplitude*support_volume,
            })
    return eddies


def support_at_points(points, eddies):
    """MAX of finite, smoothly edged, gently curled ellipsoidal eddies."""
    import numpy as np
    points = np.asarray(points, dtype=float)
    result = np.zeros(points.shape[:-1], dtype=float)
    for eddy in eddies:
        if eddy['amplitude'] <= 0.:
            continue
        delta = points-np.asarray(eddy['center_world_m'])
        t, n = eddy['tangent_xy'], eddy['lateral_xy']
        a, b, c = eddy['radii_m']
        qx = (delta[..., 0]*t[0]+delta[..., 1]*t[1])/a
        qy = (delta[..., 0]*n[0]+delta[..., 1]*n[1])/b
        qz = delta[..., 2]/c
        # Distort the support itself, not just extinction inside a straight
        # tube. A bounded local curl follows each stable birth and its age.
        phase = eddy['phase']+eddy['age_seconds']*1.35
        qy = qy+.19*np.sin(2.2*qx+phase)*np.cos(1.7*qz)
        qz = qz+.12*np.sin(2.8*qy-phase)*np.cos(1.4*qx)
        radius2 = qx*qx+qy*qy+qz*qz
        envelope = smooth(1.-radius2)*eddy['amplitude']
        np.maximum(result, envelope, out=result)
    return result


def bounded_support(state, voxel_size):
    """Tight world AABB; additional radius covers the analytic curl bounds."""
    import numpy as np
    lows, highs = [], []
    for eddy in state['eddies']:
        center = np.asarray(eddy['center_world_m'])
        along, across, vertical = eddy['radii_m']
        t, n = np.abs(eddy['tangent_xy']), np.abs(eddy['lateral_xy'])
        # |qx|<=1, |qy|<=1.19, |qz|<=1.12 from the bounded warp.
        extent = np.r_[t*along+n*across*1.19, vertical*1.12]+2.*voxel_size
        lows.append(center-extent); highs.append(center+extent)
    low, high = np.min(lows, axis=0), np.max(highs, axis=0)
    low[2] = 0.
    return low, high
