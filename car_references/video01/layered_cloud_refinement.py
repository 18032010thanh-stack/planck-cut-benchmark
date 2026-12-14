"""S16 persistent cirrus plus an advected, finite licensed lower cloud bank.

This helper replaces the old rotating/crossfading cloud chain. It does not
build a scene, change the palette, move the camera, illuminate geometry, or
render anything. Generated mask images are constructed only in native
Blender on GitHub. No source-video pixels enter either image.

Coordinates are horizontal world distance divided by an inferred layer
height. Advection is per OUTPUT FRAME in a compressed sky time lapse; neither
the real meteorological duration nor true wind speed is measured.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path

import numpy as np

SCHEMA = "V01_S16_TWO_ADVECTED_CLOUD_LAYERS_R12"
FRAME_RANGE = (293., 332.)
HIGH_IMAGE_NAME = "S16 analytic cirrus optical depth 4K R12"
LOW_IMAGE_NAME = "S16 licensed lower cloud field R12"
HIGH_IMAGE_SIZE = (4096, 4096)
# All filaments and their useful tails fit inside this padded physical plane.
HIGH_U_BOUNDS = (-6.85, 1.65)
HIGH_V_BOUNDS = (.35, 10.7)
HIGH_TAU_ENCODING_MAX = .8
HIGH_AXIS_SLOPE_RF = -.70
HIGH_DENSITY_DETAIL_FREQUENCY = 8.
# These fixed axes are world bearings, not a camera-facing coordinate system.
WORLD_FORWARD_XY = (.1117177573442047, -.9937399774055492)
WORLD_RIGHT_XY = (-.9937399774055492, -.1117177573442047)
HIGH_HEIGHT_M = 8000.  # Inferred scale, not a measured cloud altitude.
LOW_HEIGHT_M = 2000.   # Inferred scale, not a measured cloud altitude.
HIGH_REFERENCE_FRAME = 329.
LOW_REFERENCE_FRAME = 309.
HIGH_DISPLACEMENT_OVER_HEIGHT_PER_FRAME = (-.009798234683113164, .0035476855101051114)
LOW_DISPLACEMENT_OVER_HEIGHT_PER_FRAME = (-.05049240570868795, .012372942789495255)
# R13 actual Y support audit: at F300/F309/F316 the previous finite bank
# becomes zero below roughly y400/1920, while reference cloud structure
# continues into the middle sky. Expand its world-plane support along F;
# keep the licensed texture, density limits, advection and all high cirrus.
LOW_BANK_CENTER_RF = (.35, 2.20)
LOW_BANK_HALF_WIDTH_RF = (.90, 1.25)
LOW_TEXTURE_ROTATION_Z = 0.  # Fixed sector selected by the bounded coverage/coherence audit.
LOW_OPACITY_MAX = .90
HIGH_SOURCE_RATIO_RANGE = (.10, 3.40)
LOW_SOURCE_RATIO_RANGE = (.15, 2.20)
MULTIPLIER_RANGE = (.65, 1.35)
CLOUD_LAYERS_2K = {
    "path": "sky/cloud_layers_2k.hdr",
    "sha256": "66f8fbaf7452c332d05ce607e2c785a2f99578e2b3a095a11cfe9fde7e82c275",
    "bytes": 6985914,
    "dimensions": [2048, 1024],
    "url": "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/cloud_layers_2k.hdr",
    "source_page": "https://polyhaven.com/a/cloud_layers",
    "license": "CC0-1.0", "author": "Greg Zaal", "redistribution": True,
}
CLOUD_LAYERS_4K = {
    **CLOUD_LAYERS_2K,
    "path": "sky/cloud_layers_4k.hdr",
    "sha256": "1c2433a73ea245e376f0f57471938c3f2a713c3a6101ef962fa6022389ee7e6f",
    "bytes": 27763254,
    "dimensions": [4096, 2048],
    "url": "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/cloud_layers_4k.hdr",
    "official_MD5": "c93c30e5984e723157c411f32fc9c3e5",
    "verification_run_id": "49179572027",
}

# Authored deterministic strand parameters, not captured source silhouettes.
# u, v, length, sigma, tau, bend, local slope, phase. No birth/death envelopes.
FILAMENTS = (
    (-0.326402230377, 0.811675423114, 1.37133639254, 0.0143976730408, 0.140635488248, 0.00123001757387, 0.0421982902065, 6.01948902197),
    (-0.741555166073, 0.949271463682, 1.89252511671, 0.0075166919775, 0.100023162219, -0.0338181894791, 0.0743281442143, 4.08948341229),
    (-0.320149272605, 1.10399401744, 1.04006901925, 0.013541337127, 0.259169493224, 0.0284771803336, -0.075081405064, 2.75288792559),
    (-0.168990278695, 1.21537250799, 1.91449394285, 0.0153738476436, 0.24832414719, -0.00126067366798, -0.078247004024, 1.34908480944),
    (-0.522227368496, 1.38309534132, 1.86381976914, 0.0109761704414, 0.124423701216, -0.0154708269046, -0.0458491991606, 0.457196428576),
    (-0.5897730634, 1.59823235327, 1.84355088082, 0.0108758821615, 0.243214778937, 0.0119132436947, -0.0100774076807, 2.83062941458),
    (-0.721926693095, 1.75973550344, 1.53189511976, 0.0074343509746, 0.167202469329, 0.0144053945746, 0.0405147367946, 0.730179271864),
    (-1.0540556051, 1.93890464779, 2.00914881854, 0.00853732359568, 0.127928642899, 0.000729077464123, 0.0501904009999, 3.91683613865),
    (-1.2629295278, 2.13682334073, 1.02357177225, 0.00714142149692, 0.186406669475, 0.0239927282779, -0.0603133177406, 1.63103667588),
    (-1.14414828095, 2.298464978, 1.32508545024, 0.00853682611763, 0.262460882626, 0.0168421984777, 0.0128376744085, 0.930879268158),
    (-1.29764547355, 2.43822680744, 1.457991598, 0.0156449528374, 0.288371528701, -1.15597044899e-05, -0.0560474651158, 5.02732275486),
    (-1.73734085278, 2.59688568825, 1.86337363514, 0.00819055846564, 0.147707874408, -0.0223864569112, -0.0417504672407, 2.92071073366),
    (-1.40125322121, 2.75514688854, 1.64264617716, 0.0134875140399, 0.140939722205, -0.0212009356132, -0.013783882036, 0.338016256624),
    (-1.33817954683, 2.87190144368, 1.0999915685, 0.0121195431274, 0.16618095316, -0.000812343011968, 0.0590253230401, 0.471885666172),
    (-1.71103621701, 3.08707377642, 1.53896499452, 0.00771882754716, 0.19242872768, -0.0223510388671, -0.0181545520896, 2.39206456777),
    (-1.36393947405, 3.19761382179, 0.613896505187, 0.00871842064761, 0.287812250985, -0.0212773254901, -0.0700647339167, 3.86038642523),
    (-1.60598098916, 3.32727498573, 1.04525493443, 0.0157175829591, 0.214805823604, 0.0224106318287, 0.0458257053924, 4.46737330595),
    (-1.98452325488, 3.5333501341, 1.1823169687, 0.00958016546973, 0.230167172876, -0.026155082493, -0.0671179241569, 3.44728928047),
    (-1.83118726633, 3.74567346661, 1.72070966503, 0.0100272038587, 0.107583921024, -0.00825015906017, 0.0619885662471, 1.55843212659),
    (-2.43550127193, 3.86516657499, 0.690111256754, 0.0101345528515, 0.2540264619, -0.0262361194139, 0.0704328279888, 0.461776973052),
    (-1.63764098441, 4.03954198415, 1.15512273887, 0.0135284537392, 0.126454532685, -0.016116809633, -0.0749861038959, 1.62364357711),
    (-2.24169969414, 4.1727918338, 0.965004850102, 0.0128041922211, 0.277595091961, 0.00757564222783, -0.0281543919546, 1.65504705099),
    (-2.68052661932, 4.36416480868, 1.09014400665, 0.00893123162523, 0.212761661708, 0.0343803186218, -0.0307939669768, 5.44979444163),
    (-2.46289624423, 4.56762738952, 1.20160248271, 0.0139112838155, 0.260148412992, 0.0264556695697, 0.0424219309365, 2.14167676019),
    (-2.9406466489, 4.75426306897, 0.85692582374, 0.0145660305516, 0.281397803863, 0.00137572591251, 0.0432030936919, 4.51171739367),
    (-2.66529304501, 4.8770602697, 0.618789944745, 0.0071295565716, 0.214987093834, 0.0150430052009, -0.0532383989202, 2.58520869828),
    (-2.9059758623, 4.99191207224, 0.611916804198, 0.0100196122077, 0.179925406398, 0.033653109621, 0.0635550677719, 3.93621854384),
    (-2.51963447104, 5.16992970778, 1.92952751699, 0.0115858871042, 0.264984076475, -0.0219082907509, -0.0394628471291, 3.21510505496),
    (-2.74313398747, 5.32092436117, 2.04307247396, 0.0140237020018, 0.202062816815, 0.0244431540263, -0.0336720761648, 6.08098669455),
    (-2.4953088465, 5.43853847975, 1.66629320648, 0.00867874768778, 0.196825845185, 0.0321769441984, 0.0779242705393, 3.94213826028),
    (-3.36956866745, 5.58257580411, 0.898412238624, 0.00766215217555, 0.165060796001, -0.0110858957601, -0.0645925577119, 2.45251130504),
    (-2.78316159755, 5.75195152293, 1.53838633702, 0.00704620077236, 0.115219565784, 0.0253006068591, 0.025509854706, 4.53577314276),
    (-2.6427296728, 5.91241050112, 1.54026658456, 0.0107952740268, 0.169653057495, -0.000471576071426, -0.0183933422561, 4.70083868971),
    (-3.50188116874, 6.11636979772, 1.94889049972, 0.0139456199576, 0.12113148018, 0.00969842092502, -0.0584028742772, 4.64809359064),
    (-2.99905427182, 6.30227850289, 0.782537875977, 0.0146966053964, 0.169589600132, 0.0100387709538, 0.0358125446283, 0.394554703324),
    (-3.57613722815, 6.50839569824, 1.25484558609, 0.015062026197, 0.133857838203, -0.0109085192252, -0.0266593202596, 1.04691077161),
    (-3.55759982509, 6.61119495131, 1.9801441903, 0.00704981357411, 0.16119677827, -0.0117021235993, -0.0669867422006, 5.73754260053),
    (-3.34708199152, 6.74070130811, 1.46784077152, 0.0132335007536, 0.271761047414, 0.0258899518413, -0.0745367498061, 0.830005490201),
    (-3.25339452434, 6.95323865233, 1.47695617996, 0.0134386782215, 0.105538143649, -0.00915899373298, -0.00403988156369, 4.21234234317),
    (-3.22925828616, 7.15536796112, 1.909797494, 0.0150261064579, 0.28397159311, 0.0219573783142, 0.00561553815409, 1.7159542421),
    (-3.69557158735, 7.34142922069, 0.910257335896, 0.0100786436389, 0.209522345906, -0.0222236465489, -0.0788307299023, 0.43249055775),
    (-3.72888733322, 7.4891408272, 1.25534273701, 0.00920426178079, 0.135688125049, -0.00621672065486, 0.0442520142179, 3.69898191638),
    (-3.8110640325, 7.67096943151, 1.21564983452, 0.0141586741126, 0.139767100902, -0.0112772105068, 0.0229251271204, 0.00145076044414),
    (-3.99139434999, 7.81808153613, 0.686419635651, 0.010504272052, 0.153735161088, -0.00376942309209, 0.0432171671998, 0.748005486378),
    (-3.75261371804, 7.97933927848, 1.55488459739, 0.013421000344, 0.27639552661, 0.00949538542814, -0.0306071570544, 5.06631750589),
    (-4.15623027852, 8.11538434338, 1.28582333836, 0.0113756685381, 0.236868764738, -0.0302128852478, -0.032680006827, 2.72286509146),
    (-4.57269108008, 8.29374195165, 1.78644963767, 0.00935268435096, 0.153825092728, -0.00647583311621, 0.0782131906314, 5.47608043989),
    (-4.38004480712, 8.48059220957, 1.79109643768, 0.00790958965733, 0.174612205344, -0.0211756238331, 0.0010550136849, 3.12969173946),
    (-4.90781437791, 8.67840770519, 1.48886391183, 0.012329666329, 0.190407006123, -0.00421264250309, -0.0270134383869, 5.10790616962),
    (-4.36262872883, 8.88938562319, 1.69772576274, 0.00756895004393, 0.185727724567, -0.000220572583491, -0.0464229642897, 4.82473270355),
    (-4.35246555072, 9.01571687158, 1.84801652862, 0.0121001748421, 0.101813248493, 0.0346600112174, -0.0448007090534, 1.6414903987),
    (-4.36242592734, 9.14692033153, 1.06599228298, 0.0104357387849, 0.122948134814, 0.000994480469916, -0.0706356884438, 2.0213691413),
    (-4.4392876257, 9.32349577089, 2.02719483746, 0.00721830165577, 0.182530291596, -0.01208946828, -0.0356210783678, 3.19598507876),
    (-4.91714546235, 9.53253888031, 2.0259595149, 0.0083089767439, 0.170107514299, 0.0211445490729, -0.022332520425, 3.96293863058),
    (-5.22032318412, 9.74298906012, 0.904251507146, 0.0106556918398, 0.106871469896, 0.0230719311831, -0.0344165668114, 5.61302118643),
    (-5.35795847263, 9.9288013499, 0.981816799075, 0.00953466930456, 0.26438729784, -0.00450400428955, 0.0532187779004, 2.37845131354),
    (-5.08795440992, 10.0465653008, 0.943246136852, 0.0154232914163, 0.136690675695, -0.0241217626726, -0.0362054684566, 4.25832818812),
    (-5.19099212974, 10.2614086828, 1.37653362044, 0.0140263734135, 0.17040939248, 0.012928656842, -0.00229645307057, 5.03299103131),

)


def _canonical_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def recipe_contract():
    """Frame-independent topology and image interpretation, suitable for receipts."""
    return {
        "schema": SCHEMA, "filaments": FILAMENTS,
        "high_image_size": HIGH_IMAGE_SIZE,
        "high_uv_domain": [HIGH_U_BOUNDS, HIGH_V_BOUNDS],
        "high_axis_slope_RF": HIGH_AXIS_SLOPE_RF,
        "high_density_detail_frequency": HIGH_DENSITY_DETAIL_FREQUENCY,
        "tau_encoding_max": HIGH_TAU_ENCODING_MAX,
        "high_channels": {"R": "optical depth / 0.8",
                          "G": "sunlit optical-depth moment / 0.8",
                          "B": "0", "A": "1"},
        "low_channels": {"R": "licensed HDR cloud coverage",
                         "G": "local log-luminance source-function fraction",
                         "B": "0", "A": "1"},
        "high_source_ratio_range": HIGH_SOURCE_RATIO_RANGE,
        "low_source_ratio_range": LOW_SOURCE_RATIO_RANGE,
        "radiance_multiplier_range": MULTIPLIER_RANGE,
        "coordinate_axes_world_XY": [WORLD_RIGHT_XY, WORLD_FORWARD_XY],
        "low_image_method": "CloudLayers saturation coverage and local log-luminance residual; no video pixels",
        "low_saturation_range": [.22, .57],
        "low_local_log_luminance_sigma_degrees_xy": [4., 3.],
        "low_source_fraction_log_full_range": .75,
        "low_source_hemisphere_gate_degrees": [12., 20.],
        "filament_tail_support_half_lengths": 1.65,
        "high_source_function_structure": "Broad sunlit core plus shared-flow bright/dark fall-streak fibres; no cross-section razor edge",
        "high_branch_base_separation_over_H": .025,
    }


RECIPE_SHA256 = _canonical_hash(recipe_contract())


def cloud_state(frame):
    """Continuous, deterministic layer state; all speeds use output-frame time."""
    frame = float(frame)
    if not math.isfinite(frame) or not FRAME_RANGE[0] <= frame <= FRAME_RANGE[1]:
        raise ValueError("Layered S16 clouds require finite F293--332, including subframes")
    from .beach_camera_refinement import camera_basis
    origin = tuple(map(float, camera_basis(frame)["origin"]))
    return {
        "schema": SCHEMA, "frame_zero_based": frame, "frame_range": FRAME_RANGE,
        "camera_origin_world": origin,
        "high": {"height_m_inferred": HIGH_HEIGHT_M,
                 "reference_frame": HIGH_REFERENCE_FRAME,
                 "displacement_XY_over_H_per_output_frame": HIGH_DISPLACEMENT_OVER_HEIGHT_PER_FRAME,
                 "offset_XY_over_H": tuple((frame-HIGH_REFERENCE_FRAME)*v
                                            for v in HIGH_DISPLACEMENT_OVER_HEIGHT_PER_FRAME)},
        "low": {"height_m_inferred": LOW_HEIGHT_M,
                "reference_frame": LOW_REFERENCE_FRAME,
                "displacement_XY_over_H_per_output_frame": LOW_DISPLACEMENT_OVER_HEIGHT_PER_FRAME,
                "offset_XY_over_H": tuple((frame-LOW_REFERENCE_FRAME)*v
                                           for v in LOW_DISPLACEMENT_OVER_HEIGHT_PER_FRAME),
                "bank_center_RF": LOW_BANK_CENTER_RF,
                "bank_half_width_RF": LOW_BANK_HALF_WIDTH_RF,
                "texture_rotation_z_radians": LOW_TEXTURE_ROTATION_Z},
        "time_scale": "Compressed observed sky time lapse, per output frame; real weather duration and m/s unmeasured",
        "height_and_source_function_are_inferred": True,
        "camera_motion_removed": True, "frame_fade_or_spawn": False,
        "recipe_sha256": RECIPE_SHA256,
    }


def plane_coordinates(world_direction, frame, layer):
    """Intersect a world ray with the moving horizontal cloud plane, in units H."""
    if layer not in ("high", "low"):
        raise ValueError("Cloud layer must be high or low")
    state = cloud_state(frame)
    d = np.asarray(world_direction, dtype=np.float64)
    if d.shape[-1] != 3 or not np.isfinite(d).all():
        raise ValueError("Finite XYZ world directions are required")
    c = np.asarray(state["camera_origin_world"])
    height = state[layer]["height_m_inferred"]
    distance_over_height = (1.-c[2]/height)/np.maximum(d[..., 2], 1e-4)
    q = c[:2]/height + d[..., :2]*distance_over_height[..., None]
    q -= np.asarray(state[layer]["offset_XY_over_H"])
    return q


def world_to_filament_uv(x, y):
    r = WORLD_RIGHT_XY[0]*np.asarray(x) + WORLD_RIGHT_XY[1]*np.asarray(y)
    f = WORLD_FORWARD_XY[0]*np.asarray(x) + WORLD_FORWARD_XY[1]*np.asarray(y)
    a = 1./math.sqrt(1.+HIGH_AXIS_SLOPE_RF**2)
    b = HIGH_AXIS_SLOPE_RF*a
    return a*r+b*f, -b*r+a*f


def _filament_components(u, v, recipe):
    uc, vc, length, width, strength, bend, slope, phase = recipe
    du = u-uc
    longitudinal = du/(length*.5)
    # A real finite weather filament with smooth tails, never a frame mask.
    envelope = np.exp(-np.minimum(np.abs(longitudinal)**6, 90.))
    meander = .006*np.sin(7.*du+phase)+.0025*np.sin(24.*du+1.7*phase)
    center = vc+slope*du+bend*du*du+meander
    density = (.60+.24*np.sin(10.*HIGH_DENSITY_DETAIL_FREQUENCY*du+phase)
               +.16*np.sin(21.*HIGH_DENSITY_DETAIL_FREQUENCY*du+2.1*phase))
    sigma = width*(.65+.35*np.cos(1.2*longitudinal))
    components = []
    cross = (v-center)/sigma
    core = strength*envelope*density*np.exp(-.5*cross*cross)
    # A smooth source-function variation along a coherent strand retains its
    # full width. An earlier tanh across the core made an artificial bright
    # razor edge, halved measured widths and pushed coherence toward .90.
    components.append((core, .74+.10*np.sin(2.*du+phase)))
    for side in (-1., 1.):
        branch = center+side*(.025+.020*np.maximum(0., longitudinal+.3)**1.3)
        branch_width = sigma*(.38 if side < 0 else .52)
        cross = (v-branch)/branch_width
        amount = (strength*.32*envelope*(.7+.3*np.sin(13.*du+phase+side))
                  *np.exp(-.5*cross*cross))
        # Shared parent, envelope and wind; the small shadow component may
        # reduce radiance instead of replacing every cloud with an additive glow.
        components.append((amount, .04 if side < 0 else .70))
    return components


def optical_depth_uv(u, v):
    """Pure point/grid analysis. Returns nonnegative tau and sunlit tau moment."""
    u, v = np.broadcast_arrays(np.asarray(u, dtype=np.float64), np.asarray(v, dtype=np.float64))
    tau = np.zeros(u.shape, dtype=np.float64)
    moment = np.zeros_like(tau)
    for recipe in FILAMENTS:
        for amount, fraction in _filament_components(u, v, recipe):
            tau += amount
            moment += amount*fraction
    return tau, moment


def high_optical_state(world_direction, frame):
    q = plane_coordinates(world_direction, frame, "high")
    u, v = world_to_filament_uv(q[..., 0], q[..., 1])
    tau, moment = optical_depth_uv(u, v)
    valid = np.asarray(world_direction)[..., 2] > 0.
    tau = np.where(valid, tau, 0.)
    moment = np.where(valid, moment, 0.)
    return tau, moment


def low_bank_envelope(q):
    """Static finite weather-bank support transported by the same low-layer wind."""
    q = np.asarray(q, dtype=np.float64)
    r = q[..., 0]*WORLD_RIGHT_XY[0]+q[..., 1]*WORLD_RIGHT_XY[1]
    f = q[..., 0]*WORLD_FORWARD_XY[0]+q[..., 1]*WORLD_FORWARD_XY[1]
    power = ((r-LOW_BANK_CENTER_RF[0])/LOW_BANK_HALF_WIDTH_RF[0])**8
    power += ((f-LOW_BANK_CENTER_RF[1])/LOW_BANK_HALF_WIDTH_RF[1])**8
    return np.exp(-np.minimum(power, 80.))


def radiance_multiplier(high_tau, high_sunlit_moment, low_opacity, low_source_fraction):
    """Two-slab transfer relative to unchanged clear-sky palette, then bounded.

    High: M_h = exp(-tau_h) + (1-exp(-tau_h))*S_h.
    Low: M = (1-alpha_l)*M_h + alpha_l*S_l.
    S_h/S_l are bounded inferred source functions; cloud shadows survive.
    This scalar model cannot reproduce the full observed spectral variation.
    """
    tau = np.maximum(np.asarray(high_tau), 0.)
    fraction = np.clip(np.asarray(high_sunlit_moment)/np.maximum(tau, 1e-9), 0., 1.)
    sh = HIGH_SOURCE_RATIO_RANGE[0]+fraction*(HIGH_SOURCE_RATIO_RANGE[1]-HIGH_SOURCE_RATIO_RANGE[0])
    th = np.exp(-tau)
    high = th+(1.-th)*sh
    alpha = np.clip(np.asarray(low_opacity), 0., LOW_OPACITY_MAX)
    low_fraction = np.clip(np.asarray(low_source_fraction), 0., 1.)
    sl = LOW_SOURCE_RATIO_RANGE[0]+low_fraction*(LOW_SOURCE_RATIO_RANGE[1]-LOW_SOURCE_RATIO_RANGE[0])
    raw = (1.-alpha)*high+alpha*sl
    return np.clip(raw, *MULTIPLIER_RANGE)


def _native_only():
    import bpy
    if os.environ.get("GITHUB_ACTIONS", "").lower() != "true" or not bpy.app.background:
        raise RuntimeError("Generate S16 cloud images only in background Blender on GitHub Actions")
    return bpy


def _cached_image(name, contract_hash, dimensions):
    bpy = _native_only()
    image = bpy.data.images.get(name)
    if image is None:
        return None
    proof = json.loads(image.get("layered_cloud_provenance", "{}"))
    if (proof.get("contract_sha256") != contract_hash
            or proof.get("module_sha256") != hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
            or tuple(image.size) != tuple(dimensions)
            or image.colorspace_settings.name != "Non-Color" or image.is_float
            or image.alpha_mode != "STRAIGHT" or not image.packed_file):
        raise RuntimeError("Stale/incompatible native layered-cloud image: "+name)
    return image, proof


def _pack_image(name, encoded_rgba, proof):
    bpy = _native_only()
    height, width, channels = encoded_rgba.shape
    if channels != 4 or encoded_rgba.dtype != np.uint8:
        raise ValueError("Native cloud masks must have explicit RGBA8 encoding")
    image = bpy.data.images.new(name, width=width, height=height, alpha=True, float_buffer=False)
    image.colorspace_settings.name = "Non-Color"
    image.alpha_mode = "STRAIGHT"
    image.use_view_as_render = False
    values = encoded_rgba.astype(np.float32)/255.
    image.pixels.foreach_set(values.ravel())
    image.update()
    image.pack()
    proof.update({"native_image": image.name, "dimensions": [width, height],
                  "colorspace": "Non-Color", "alpha_mode": "STRAIGHT", "is_float": False,
                  "encoded_RGBA8_sha256": hashlib.sha256(encoded_rgba.tobytes()).hexdigest(),
                  "packed_image_sha256": hashlib.sha256(bytes(image.packed_file.data)).hexdigest(),
                  "module_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  "source_video_pixels": False, "visual_pass": False, "motion_pass": False,
                  "persistence_gate": "Existing generated_image_resources exact decoded float32 before/after native save/reopen",
                  "status": "CANDIDATE_NATIVE_REOPEN_AND_CONTINUOUS_MOTION_QA_PENDING"})
    image["layered_cloud_provenance"] = json.dumps(proof, sort_keys=True, allow_nan=False)
    return image, proof


def build_high_image():
    """Create one reusable native 4K plane field. No per-frame rasterization."""
    _native_only()
    contract = {"recipe_sha256": RECIPE_SHA256, "kind": "analytic_cirrus_4K"}
    signature = _canonical_hash(contract)
    existing = _cached_image(HIGH_IMAGE_NAME, signature, HIGH_IMAGE_SIZE)
    if existing:
        return existing
    width, height = HIGH_IMAGE_SIZE
    du = (HIGH_U_BOUNDS[1]-HIGH_U_BOUNDS[0])/width
    dv = (HIGH_V_BOUNDS[1]-HIGH_V_BOUNDS[0])/height
    tau = np.zeros((height, width), dtype=np.float32)
    moment = np.zeros_like(tau)
    # Only each strand's support rectangle is evaluated. A removed tail has
    # exp(-(1.65)^6)<1.8e-9 strength, far below RGBA8 encoding precision.
    for recipe in FILAMENTS:
        uc, vc, length, sigma, strength, bend, slope, phase = recipe
        reach = .5*length*1.65
        lateral = (abs(slope)*reach+abs(bend)*reach*reach+.0085
                   +.025+.020*(1.65+.3)**1.3+6.*sigma)
        x0 = max(0, int(math.floor((uc-reach-HIGH_U_BOUNDS[0])/du)))
        x1 = min(width, int(math.ceil((uc+reach-HIGH_U_BOUNDS[0])/du))+1)
        y0 = max(0, int(math.floor((vc-lateral-HIGH_V_BOUNDS[0])/dv)))
        y1 = min(height, int(math.ceil((vc+lateral-HIGH_V_BOUNDS[0])/dv))+1)
        if x1 <= x0 or y1 <= y0:
            raise RuntimeError("Authored filament lies outside its padded native atlas")
        u = HIGH_U_BOUNDS[0]+(np.arange(x0, x1, dtype=np.float64)+.5)*du
        v = HIGH_V_BOUNDS[0]+(np.arange(y0, y1, dtype=np.float64)+.5)*dv
        for amount, fraction in _filament_components(u[None, :], v[:, None], recipe):
            tau[y0:y1, x0:x1] += amount.astype(np.float32)
            moment[y0:y1, x0:x1] += (amount*fraction).astype(np.float32)
    maximum = float(tau.max())
    if maximum >= HIGH_TAU_ENCODING_MAX or not np.isfinite(tau).all():
        raise RuntimeError("Cirrus optical depth exceeds its un-clipped native encoding range")
    encoded = np.zeros((height, width, 4), dtype=np.uint8)
    encoded[..., 0] = np.rint(tau/HIGH_TAU_ENCODING_MAX*255.).astype(np.uint8)
    encoded[..., 1] = np.rint(moment/HIGH_TAU_ENCODING_MAX*255.).astype(np.uint8)
    encoded[..., 3] = 255
    proof = {"schema": SCHEMA, "contract_sha256": signature, "contract": contract,
             "recipe_sha256": RECIPE_SHA256, "recipe": recipe_contract(),
             "optical_depth_max_before_encoding": maximum,
             "optical_depth_half_step_error_bound": HIGH_TAU_ENCODING_MAX/(2.*255.),
             "method": "Authored curved/tapered filament families with longitudinal density variation and common advection",
             "license": "Project-authored analytic field; no third-party pixel input"}
    return _pack_image(HIGH_IMAGE_NAME, encoded, proof)


def _cloud_source_contract(source_contract):
    result = dict(CLOUD_LAYERS_2K if source_contract is None else source_contract)
    dimensions = tuple(result.get("dimensions", ()))
    allowed = {(2048, 1024): ("sky/cloud_layers_2k.hdr", 6985914),
               (4096, 2048): ("sky/cloud_layers_4k.hdr", 27763254)}
    if dimensions not in allowed:
        raise ValueError("Only the reviewed official CloudLayers 2K/4K source is permitted")
    name, size = allowed[dimensions]
    digest = result.get("sha256", "")
    if (result.get("path") != name or result.get("bytes") != size
            or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest)
            or result.get("source_page") != "https://polyhaven.com/a/cloud_layers"
            or result.get("license") != "CC0-1.0"):
        raise ValueError("CloudLayers source must carry the verified official file contract")
    return result


def build_low_image(asset_root, source_contract=None):
    """Derive cloud-only scalar channels from the hash-locked licensed HDR."""
    bpy = _native_only()
    source_contract = _cloud_source_contract(source_contract)
    signature = _canonical_hash({"recipe_sha256": RECIPE_SHA256, "source": source_contract})
    existing = _cached_image(LOW_IMAGE_NAME, signature, source_contract["dimensions"])
    if existing:
        return existing
    path = Path(asset_root)/source_contract["path"]
    if path.stat().st_size != source_contract["bytes"] or hashlib.sha256(path.read_bytes()).hexdigest() != source_contract["sha256"]:
        raise RuntimeError("Licensed CloudLayers source identity differs from its asset lock")
    source = bpy.data.images.load(str(path), check_existing=True)
    width, height = map(int, source.size)
    if [width, height] != list(source_contract["dimensions"]):
        raise RuntimeError("Licensed CloudLayers native dimensions differ from asset lock")
    pixels = np.empty(width*height*4, dtype=np.float32)
    source.pixels.foreach_get(pixels)
    rgb = pixels.reshape(height, width, 4)[..., :3]
    if not np.isfinite(rgb).all() or rgb.min() < 0.:
        raise RuntimeError("Licensed CloudLayers must contain finite nonnegative linear HDR RGB")
    maximum, minimum = rgb.max(axis=-1), rgb.min(axis=-1)
    saturation = (maximum-minimum)/np.maximum(maximum, 1e-8)
    coverage = np.clip((.57-saturation)/(.57-.22), 0., 1.)
    logarithm = np.log(np.maximum(rgb@np.array((.2126, .7152, .0722), dtype=np.float32), 1e-4))
    # Native Blender pixels are bottom-up. Latitude mirrors; longitude wraps.
    extended = np.concatenate((logarithm, logarithm[::-1]), axis=0)
    ky = np.fft.fftfreq(extended.shape[0])[:, None]
    kx = np.fft.rfftfreq(extended.shape[1])[None, :]
    sigma_x, sigma_y = width*4./360., height*3./180.
    kernel = np.exp(-2.*np.pi*np.pi*((sigma_y*ky)**2+(sigma_x*kx)**2))
    broad = np.fft.irfft2(np.fft.rfft2(extended)*kernel, s=extended.shape)[:height]
    source_fraction = np.clip(.5+(logarithm-broad)/.75, 0., 1.)
    z = np.sin(((np.arange(height)+.5)/height-.5)*np.pi)
    h = np.clip((z-math.sin(math.radians(12.)))/(math.sin(math.radians(20.))-math.sin(math.radians(12.))), 0., 1.)
    coverage *= (h*h*(3.-2.*h))[:, None]
    encoded = np.zeros((height, width, 4), dtype=np.uint8)
    encoded[..., 0] = np.rint(coverage*255.).astype(np.uint8)
    encoded[..., 1] = np.rint(source_fraction*255.).astype(np.uint8)
    encoded[..., 3] = 255
    proof = {"schema": SCHEMA, "contract_sha256": signature,
             "source": source_contract, "source_image": source.name,
             "source_native_colorspace": source.colorspace_settings.name,
             "source_native_is_float": bool(source.is_float),
             "recipe_sha256": RECIPE_SHA256,
             "method": "Licensed CloudLayers saturation coverage plus local log-luminance source fraction",
             "source_hemisphere_gate_degrees": [12., 20.],
             "finite_world_bank_not_temporal_fade": True,
             "photographed_horizon_or_land_used": False}
    return _pack_image(LOW_IMAGE_NAME, encoded, proof)


def build_layer_nodes(nodes, links, world_direction_socket, frame, asset_root, source_contract=None):
    """Return sockets plus proof; caller replaces the ENTIRE previous cloud chain.

    ``radiance_multiplier``: scalar [0.65,1.35], clear sky exactly 1.
    ``radiance_node``: final clamped MapRange, To Max=1.35 for the glare guard.
    ``high_tau``: nonnegative optical depth (native R *0.8).
    ``low_tau``: -ln(1-alpha), alpha in [0,.9], tau in [0,ln(10)].
    ``proof``: JSON-safe receipt including both exact expected native images.
    These nodes affect only the camera-background branch when connected as
    documented. They must not be added to the old masks or physical lighting.
    """
    _native_only()
    state = cloud_state(frame)
    if any(n.name.startswith("S16 LAYERED ") for n in nodes):
        raise RuntimeError("Layered cloud chain already exists; refuse duplicate contribution")
    high_image, high_proof = build_high_image()
    low_image, low_proof = build_low_image(asset_root, source_contract)

    def new(kind, label):
        node = nodes.new(kind)
        node.name = "S16 LAYERED "+label
        node.label = node.name
        return node

    def connect(socket, value):
        if isinstance(value, (int, float, np.floating)):
            socket.default_value = float(value)
        else:
            links.new(value, socket)

    def scalar(operation, a, b=None, label=None):
        node = new("ShaderNodeMath", label or operation)
        node.operation = operation
        connect(node.inputs[0], a)
        if b is not None:
            connect(node.inputs[1], b)
        return node.outputs[0]

    def remap(value, lo, hi, to_lo, to_hi, label):
        node = new("ShaderNodeMapRange", label)
        node.clamp = True
        for key, val in (("From Min", lo), ("From Max", hi), ("To Min", to_lo), ("To Max", to_hi)):
            node.inputs[key].default_value = val
        links.new(value, node.inputs["Value"])
        return node

    def combine(x, y, z, label):
        node = new("ShaderNodeCombineXYZ", label)
        for key, value in zip(("X", "Y", "Z"), (x, y, z)):
            connect(node.inputs[key], value)
        return node.outputs["Vector"]

    direction = new("ShaderNodeSeparateXYZ", "world ray")
    links.new(world_direction_socket, direction.inputs[0])
    positive_z = scalar("MAXIMUM", direction.outputs["Z"], 1e-4, "safe ray Z")
    above = scalar("GREATER_THAN", direction.outputs["Z"], 0., "upper hemisphere")

    def plane(layer):
        data = state[layer]
        height = data["height_m_inferred"]
        c = state["camera_origin_world"]
        k = scalar("DIVIDE", 1.-c[2]/height, positive_z, layer+" plane distance over H")
        q = []
        for axis, key in enumerate(("X", "Y")):
            q.append(scalar("ADD", scalar("MULTIPLY", direction.outputs[key], k),
                            c[axis]/height-data["offset_XY_over_H"][axis], layer+" material "+key))
        r = scalar("ADD", scalar("MULTIPLY", q[0], WORLD_RIGHT_XY[0]),
                   scalar("MULTIPLY", q[1], WORLD_RIGHT_XY[1]), layer+" world R")
        f = scalar("ADD", scalar("MULTIPLY", q[0], WORLD_FORWARD_XY[0]),
                   scalar("MULTIPLY", q[1], WORLD_FORWARD_XY[1]), layer+" world F")
        return q, r, f

    _, hr, hf = plane("high")
    a = 1./math.sqrt(1.+HIGH_AXIS_SLOPE_RF**2)
    b = HIGH_AXIS_SLOPE_RF*a
    hu = scalar("ADD", scalar("MULTIPLY", hr, a), scalar("MULTIPLY", hf, b), "cirrus world U")
    hv = scalar("ADD", scalar("MULTIPLY", hr, -b), scalar("MULTIPLY", hf, a), "cirrus world V")
    # UV remaps deliberately do not clamp: CLIP outside the padded field.
    uv_values = []
    for value, bounds in ((hu, HIGH_U_BOUNDS), (hv, HIGH_V_BOUNDS)):
        uv_values.append(scalar("DIVIDE", scalar("SUBTRACT", value, bounds[0]), bounds[1]-bounds[0]))
    texture = new("ShaderNodeTexImage", "persistent analytic cirrus 4K")
    texture.image = high_image
    texture.extension = "CLIP"
    texture.interpolation = "Linear"
    links.new(combine(*uv_values, 0., "cirrus atlas UV"), texture.inputs["Vector"])
    channels = new("ShaderNodeSeparateColor", "cirrus optical channels")
    channels.mode = "RGB"
    links.new(texture.outputs["Color"], channels.inputs["Color"])
    high_tau = scalar("MULTIPLY", scalar("MULTIPLY", channels.outputs["Red"], HIGH_TAU_ENCODING_MAX), above, "high optical depth")
    fraction = scalar("DIVIDE", channels.outputs["Green"], scalar("MAXIMUM", channels.outputs["Red"], 1e-9), "high sunlit fraction")
    sh = remap(fraction, 0., 1., *HIGH_SOURCE_RATIO_RANGE, "high source function")
    high_t = scalar("EXPONENT", scalar("MULTIPLY", high_tau, -1.), label="high transmission")
    high_a = scalar("SUBTRACT", 1., high_t, "high opacity")
    high_m = scalar("ADD", high_t, scalar("MULTIPLY", high_a, sh.outputs["Result"]), "high slab radiance")

    lq, lr, lf = plane("low")
    terms = []
    for coordinate, center, width in zip((lr, lf), LOW_BANK_CENTER_RF, LOW_BANK_HALF_WIDTH_RF):
        ratio = scalar("DIVIDE", scalar("SUBTRACT", coordinate, center), width)
        absolute = scalar("MINIMUM", scalar("ABSOLUTE", ratio), 8.)
        terms.append(scalar("POWER", absolute, 8.))
    exponent = scalar("MINIMUM", scalar("ADD", *terms), 80.)
    bank = scalar("EXPONENT", scalar("MULTIPLY", exponent, -1.), label="finite advected low bank")
    mapping = new("ShaderNodeMapping", "fixed licensed lower-cloud sector")
    mapping.vector_type = "VECTOR"
    mapping.inputs["Rotation"].default_value.z = LOW_TEXTURE_ROTATION_Z
    links.new(combine(*lq, 1., "low plane source direction"), mapping.inputs["Vector"])
    low_texture = new("ShaderNodeTexEnvironment", "licensed lower cloud field")
    low_texture.image = low_image
    low_texture.interpolation = "Linear"
    links.new(mapping.outputs["Vector"], low_texture.inputs["Vector"])
    low_channels = new("ShaderNodeSeparateColor", "low optical channels")
    low_channels.mode = "RGB"
    links.new(low_texture.outputs["Color"], low_channels.inputs["Color"])
    low_alpha = scalar("MULTIPLY", scalar("MULTIPLY", low_channels.outputs["Red"], bank),
                       LOW_OPACITY_MAX, "low cloud opacity")
    low_alpha = scalar("MULTIPLY", low_alpha, above, "low upper-hemisphere opacity")
    low_t = scalar("SUBTRACT", 1., low_alpha, "low transmission")
    low_tau = scalar("MULTIPLY", scalar("LOGARITHM", scalar("MAXIMUM", low_t, .1), math.e), -1., "low optical depth")
    sl = remap(low_channels.outputs["Green"], 0., 1., *LOW_SOURCE_RATIO_RANGE, "low source function")
    combined = scalar("ADD", scalar("MULTIPLY", high_m, low_t),
                      scalar("MULTIPLY", low_alpha, sl.outputs["Result"]), "two slab radiance")
    radiance = remap(combined, *MULTIPLIER_RANGE, *MULTIPLIER_RANGE, "audited scalar multiplier")
    proof = {
        "schema": SCHEMA, "state": state, "recipe_sha256": RECIPE_SHA256,
        "module_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "high_image": high_proof, "low_image": low_proof,
        "expected_native_generated_images": [HIGH_IMAGE_NAME, LOW_IMAGE_NAME],
        "socket_semantics": {"radiance_multiplier": "clamp((1-alpha_low)*(exp(-tau_high)+(1-exp(-tau_high))*S_high)+alpha_low*S_low,.65,1.35)",
                             "clear_sky_multiplier": 1., "high_tau_range": [0., HIGH_TAU_ENCODING_MAX],
                             "low_tau_range": [0., math.log(10.)], "multiplier_range": MULTIPLIER_RANGE},
        "replaces_entire_old_cloud_chain": True,
        "old_early_late_crossfade_or_rotation_used": False,
        "palette_RGB_values_unchanged": True, "physical_illumination_unchanged": True,
        "camera_geometry_sun_ground_unchanged": True,
        "source_video_pixels": False, "reference_texture_used": False,
        "real_wind_speed_claimed": False, "layer_height_measured": False,
        "spectral_limitation": "Scalar transfer preserves palette hue in linear RGB; observed early cloud/clear saturation remains unresolved",
        "status": "CANDIDATE_PENDING_NATIVE_CANARIES_AND_FULL_F293_F332_MOTION_QA",
    }
    return {"radiance_multiplier": radiance.outputs["Result"], "radiance_node": radiance,
            "high_tau": high_tau, "low_tau": low_tau, "proof": proof}
