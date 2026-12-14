"""Lightweight admission gate for the single full-S24 camera candidate."""
FLAG = 's24_single_camera_diagnostic_frames'
FRAME_RANGE = (534,622)
METHOD_FRAMES = (534,546,558,573,576,622)
COMPATIBLE = {FLAG,'character_method_diagnostic_frames','s24_front_bridge_diagnostic_frames',
              's24_foreground_wheel_bridge_diagnostic_frames'}


def validate_request(request):
    values = request.get(FLAG)
    frames = request.get('frames',[])
    if (not isinstance(values,list) or not values
            or any(type(f) is not int or not FRAME_RANGE[0] <= f <= FRAME_RANGE[1] for f in values)
            or values != sorted(set(values)) or not set(values).issubset(frames)
            or request.get('stage') != 'env_canary' or request.get('save_blend') is not True
            or request.get('audit_mode') or request.get('native_shot_overrides')
            or request.get('character_activation')
            or set(values).intersection(request.get('component_probe_frames',[]))):
        raise ValueError('Single S24 camera requires explicit saved534..622 diagnostic stills without production activation')
    for key,value in request.items():
        if key.endswith('_diagnostic_frames') and key not in COMPATIBLE:
            if set(values).intersection(value):
                raise ValueError('Single S24 camera cannot combine with another camera, flight or shell diagnostic')
    method = set(values).intersection(request.get('character_method_diagnostic_frames',[]))
    if not method.issubset(METHOD_FRAMES):
        raise ValueError('S24 camera/actor combination is limited to its declared source method frames')
    return True
