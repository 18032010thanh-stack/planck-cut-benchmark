"""Five inactive source-view body cels for U18/U19; native paths only.

No head, hand, actor object, frame lookup, interpolation or scene binding.
Origin is visible neck/collar join; +X right,+Y down; 200 drawing units = 1.
These are deliberately cropped garment/leg views, not a new anatomical rig.
View closures must stay behind the source-observed native occluder/frame edge.
Each layer can be recorded in a separate later native Cel with actual depth.
"""

STATUS = 'INACTIVE_AUTHORED_PATHS_UNRENDERED'
K, RED, LIGHT, SHADE, PANTS = '080505', 'd10000', 'dd2b12', 'a90000', '616063'
EXPOSURES = ((336, 358, '336'), (359, 360, '359'), (361, 362, '361'),
             (363, 368, '363'), (369, 370, '369'))
LAYERS = {
    '336': ('torso', 'collar'), '359': ('torso', 'collar'),
    '361': ('torso', 'near_sleeve', 'collar', 'foreground_leg'),
    '363': ('torso', 'near_sleeve', 'collar', 'foreground_leg'),
    '369': ('torso', 'near_sleeve', 'collar', 'foreground_leg'),
}

# Visible cuff guides only. No hidden wheel-hand/hip/knee/ankle is supplied.
# Head is always neck-origin. These local ports are drawing guides, not world
# controls; adoption must replace placement with the evaluated native binding.
PORTS = {
    '336': {'neck': (0., 0.), 'near_cuff': None},
    '359': {'neck': (0., 0.), 'near_cuff': None},
    '361': {'neck': (0., 0.), 'near_cuff': (-.49, 1.90)},
    '363': {'neck': (0., 0.), 'near_cuff': (-.48, 1.91)},
    '369': {'neck': (0., 0.), 'near_cuff': (-.51, 2.02)},
}

# Manual silhouette construction from the already inspected source views.
# Long lower closures are outside the source crop; no unseen feet are drawn.
_TORSO = {
    '336': 'M-77 -7 L-43 -23 -17 -8 7 8 43 -8 49 18 17 40 -43 65 -89 73 -82 34Z',
    '359': 'M-68 -13 L-21 -25 3 -3 51 -14 61 17 28 36 -72 64 -79 48 -70 15Z',
    '361': 'M-105 32 Q-85 8 -37 -7 L40 -15 92 12 219 34 225 112 151 116 121 175 102 328 92 444 -71 444 -74 287 -115 183 -139 94Z',
    '363': 'M-109 21 Q-80 4 -38 -9 L38 -18 88 4 219 28 226 98 145 101 109 173 87 334 84 444 -72 444 -83 281 -119 179 -144 88Z',
    '369': 'M-105 25 Q-82 3 -35 -10 L43 -21 90 4 219 41 225 119 169 115 163 213 124 335 77 464 -87 464 -111 300 -125 185 -142 91Z',
}
_SLEEVE = {
    '361': 'M-103 36 Q-130 41 -149 102 L-195 280 -228 424 -182 443 -151 409 Q-103 365 -29 388 L-2 414 Q-50 294 -54 230 L-34 130 Q-34 68 -64 47Z',
    '363': 'M-110 26 Q-135 35 -154 100 L-196 280 -228 425 -183 443 -152 409 Q-102 365 -29 389 L-1 414 Q-55 291 -60 231 L-42 126 Q-42 64 -72 39Z',
    '369': 'M-111 29 Q-136 41 -153 104 L-201 292 -230 450 -181 461 -153 433 Q-100 390 -31 412 L2 443 Q-67 324 -81 260 L-57 134 Q-49 78 -74 47Z',
}
_LEG = {
    '361': 'M104 111 Q133 98 170 109 L323 155 353 167 353 462 28 462 28 267 Q29 180 62 133 Q78 117 104 111Z',
    '363': 'M55 48 Q80 37 126 50 L322 98 353 115 353 462 59 462 15 387 Q-29 289 -24 195 Q-21 107 12 69 Q29 52 55 48Z',
    '369': 'M255 119 Q283 110 316 126 L353 140 353 485 36 485 43 423 Q64 344 132 258 L212 154 Q232 128 255 119Z',
}


def ports(key):
    """Return a copy; no frame-driven state selection or inferred contacts."""
    return dict(PORTS[str(key)])


def draw_layer(ink, key, layer):
    """Record exactly one held body layer. Draw approved head/hands separately.

    U18 torso closes beneath the real dashboard; collar overlays the neck.
    U19 near sleeve ends at the observed cuff; foreground leg covers the body.
    Path closures are support geometry under occlusion, not exposed anatomy.
    """
    key = str(key)
    if key not in LAYERS or layer not in LAYERS[key]:
        raise ValueError((key, layer))
    ink.push(s=1/200)
    try:
        p = ink.p
        if layer == 'torso':
            p(_TORSO[key], RED, 5.6 if key not in ('336', '359') else 3.8, K)
            if key in ('361', '363', '369'):
                p('M82 28 Q102 23 111 47 L120 116 134 188 122 284 96 327 95 181 77 98Z', LIGHT)
            elif key == '359':
                p('M12 6 L40 -7 49 18 24 31 7 35Z', LIGHT)
        elif layer == 'near_sleeve':
            p(_SLEEVE[key], RED, 7.0, K)
            if key == '369':
                p('M-91 107 Q-103 171 -103 243 L-82 316 -50 404 -68 402 -113 306 -121 236 -116 137Z', LIGHT)
                p('M-155 431 Q-101 389 -31 412', None, 12., K)
            else:
                p('M-84 104 Q-97 172 -91 225 L-65 302 -38 382 -55 379 -99 289 -110 224 -105 137Z', LIGHT)
                p('M-151 409 Q-103 365 -29 388', None, 12., K)
        elif layer == 'foreground_leg':
            p(_LEG[key], PANTS, 10., K)
            if key == '363':
                p('M45 329 L75 344 95 343 130 376 114 393 85 367Z', K)
        elif key in ('336', '359'):
            if key == '336':
                p('M-46 -22 L-23 -10 10 9 30 1 43 -8 37 11 14 27 -28 11 -60 10Z', RED, 3.8, K)
                p('M-22 2 L-9 13 12 26 1 10Z', LIGHT)
            else:
                p('M-25 -25 L-57 -16 -67 5 -36 15 4 32 12 9 -1 -3Z', RED, 3.8, K)
                p('M29 -19 L49 -21 52 8 27 25 4 32 10 6Z', RED, 3.8, K)
        else:
            # Same hood identity in all three low-angle held poses. No cloth loop.
            p('M-38 -18 L-92 -10 -113 10 -104 42 -62 43 17 64 13 31 -10 7Z', RED, 4.8, K)
            p('M42 -22 L75 -34 85 8 Q76 35 50 53 L17 64 9 22Z', RED, 4.8, K)
            p('M-12 7 L7 18 17 51 13 29 23 15 31 35 17 64 -3 46 -18 27Z', LIGHT)
            p('M-97 39 Q-51 36 17 64', None, 2.4, K)
    finally:
        ink.pop()
