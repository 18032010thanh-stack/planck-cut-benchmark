"""Native-observed inverse-colour seeds, always freshly roundtrip-validated.

These are optimizer initial values, not output overrides. Target display
colours and the production scene stay unchanged; incompatible views ignore
this table. Each seed declares its own numeric-observation provenance.
Cloud numeric strips are not GitHub production or visual acceptance.
"""
from __future__ import annotations

_VIEW={'view_transform':'AgX','look':'AgX - Medium High Contrast','exposure':0.0,
       'gamma':1.0,'display_device':'sRGB'}
_OBSERVED={
    '821403':{'linear':[0.23796759796776276,0.024390048134302823,0.02013796861402551],
              'native_roundtrip_max_error_8bit':0.1712062256809337,
              'provenance':{
                  'producer_kind':'CLOUD_BLENDER_NUMERIC_COLOUR_STRIP_ONLY',
                  'blender_version':'4.3.2',
                  'source_frames':[293],
                  'evidence_kind':'MEASURED_AGX_NUMERIC_INVERSE_WARM_START',
                  'scene_rendered':False,
                  'github_native_endpoint_verified':False,
                  'appearance_acceptance_implied':False}},
    'B00A02':{'linear':[0.4308658130790337,0.019587001766301196,0.022316861102145997],
              'native_roundtrip_max_error_8bit':0.0661478599221792},
    'C00A02':{'linear':[0.533307092868942,0.017550618798229348,0.022677866533769193],
              'native_roundtrip_max_error_8bit':0.062256809338521624},
}
_PROVENANCE={'producer_git_sha':'8ba4320dae1b3381bdedd0d46feb7e37cf7a0bdd',
             'run_id':49351991262,'source_frames':[534,622],
             'frame622_png_sha256':'3a6edf28c07f33a4a24b0b58f333b60a106a72242dc30f973be31aa2cc371abf',
             'evidence_kind':'VERIFIED_NATIVE_NUMERIC_DISPLAY_CALIBRATION_RECEIPTS',
             'appearance_acceptance_implied':False}


def initial_values(view,palette):
    if view!=_VIEW:return {},[]
    seeds={};records=[]
    for role,value in palette.items():
        observed=_OBSERVED.get(value.upper())
        if observed is None:continue
        seeds[role]=list(observed['linear'])
        records.append(dict(observed.get('provenance',_PROVENANCE),role=role,target_srgb_hex=value.upper(),
                            observed_native_error_8bit=observed['native_roundtrip_max_error_8bit'],
                            used_only_as_initial_value=True,fresh_native_evaluation_required=True))
    return seeds,records
