"""U01/F1 visible passenger profile only; standalone/unrendered candidate.

Same palette as the scoped Uphill passenger. This is not a transformed Dream
Guest or a front-face rescale. No far eye, unseen ear or rear-head completion.
Origin is visible neck/collar join; +X right,+Y down; 1 unit=200 drawing units.
The unfinished left edge must stay off-frame in later U01 staging. No timeline,
blink, mouth loop, scene creation or global drawing mutation is performed.
"""

STATUS = 'CANDIDATE_UNRENDERED_U01_PROFILE_ONLY'
K = '0d0908'
SKIN, SHADE, LIGHT = 'c78f82', 'ae766d', 'd69e90'
HAIR, HAIR_LIGHT = '696159', '80756b'
GUIDES = {'neck': (0, 0), 'left_crop_seam_x': -.235,
          'source_neck_approx_1080': (94, 1152),
          'visible_eye': (.235, -.665), 'nose_tip': (.515, -.508),
          'source_scale_note': 'At this visual source guide, one authored unit is approximately two source pixels.'}


def passenger_profile_001(ink):
    """Left-cropped, right-facing older passenger; one static F1 expression."""
    ink.push(s=1/200)
    try:
        p=ink.p
        # Front contour includes the projected nose and squared lower jaw;
        # the short neck ends at the visible polo opening, not a hidden back.
        p('M-47 -214 L60 -223 69 -165 Q77 -127 91 -112 L103 -102 85 -94 79 -43 Q78 -34 61 -34 L19 -38 7 -44 0 0 -47 -19Z', SKIN, 4.8, K)
        p('M15 -217 L58 -220 66 -162 Q75 -126 100 -103 L82 -96 76 -44 Q74 -37 61 -37 L29 -40 24 -76 Q8 -98 5 -126 Q-2 -150 11 -181Z', LIGHT)
        p('M-47 -49 L-10 -32 5 -43 0 -2 -13 -7Z', SHADE)
        # Gray front crown is cropped at screen left. Its flat/bevelled outline
        # and long temple edge differ from both existing passenger views.
        p('M-47 -312 L50 -300 100 -252 72 -203 61 -225 Q9 -208 -39 -213 L-42 -153 Q-43 -145 -47 -145Z', HAIR, 5.6, K)
        p('M-9 -261 L38 -280 42 -247 82 -254 96 -251 72 -208 63 -229 Q17 -215 -8 -215 L-14 -241Z', HAIR_LIGHT)
        # The one visible heavy brow/lid has no white highlight or far eye.
        p('M7 -157 L28 -164 63 -155 Q68 -153 65 -149 L60 -148 Q35 -157 8 -153Z', K)
        p('M18 -145 Q37 -147 63 -142 Q70 -139 63 -135 L62 -129 Q59 -123 47 -124 Q33 -124 33 -133 L20 -137 Q13 -140 18 -145Z', K)
        # Narrow neutral lip opening, not the stern/listen teeth exposures.
        p('M54 -74 Q59 -87 71 -89 L84 -91 82 -77 Q71 -72 54 -74Z', HAIR_LIGHT, 2.8, K)
        p('M-47 -64 Q-32 -59 -21 -55 M6 -44 L8 -38', None, 1.35, K)
    finally:
        ink.pop()
