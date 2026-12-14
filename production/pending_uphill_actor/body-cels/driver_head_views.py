"""Two inactive native 2D driver views, separate from the existing six heads.

Observed original F336 and F361 at1080 via Video Tool. Same driver palette and
path vocabulary; no AI, raster, 3D head or automatic expression sequence.
Neck-base origin; +X right,+Y down; 200 illustration units = 1. Uniform native
placement belongs to the later actor adapter. F336 upper-left crown is behind
the mirror; its existing-identity continuation must remain occluded.
"""
STATUS = 'INACTIVE_NATIVE_PATH_CANDIDATES_UNRENDERED'
K, WHITE = '080505', 'fffdf9'
SKIN, LIGHT, SHADE = 'dca286', 'dfb19a', 'c78e77'
HAIR, HAIR_LIGHT = '2c180f', '361e13'
EXPOSURES = ((336, 358, 'driver_quarter_x_336'),
             (361, 362, 'driver_low_clench_361'))
ORIGIN = (0., 0.)
# Conservative authored control-point envelopes, including outline allowance.
BOUNDS = {'driver_quarter_x_336': (-.475, -1.35, .44, .105),
          'driver_low_clench_361': (-.475, -1.37, .48, .105)}


def _neck(ink):
    ink.p('M-26 -37 L29 -34 27 8 5 17 -29 7Z', SKIN, 4., K)
    ink.p('M5 -34 L27 -32 25 7 5 14Z', LIGHT)


def driver_quarter_x_336(ink):
    """U18 held quarter view: unequal X-eye widths, small closed mouth."""
    ink.push(s=1/200)
    try:
        p = ink.p
        _neck(ink)
        p('M-64 -132 Q-83 -140 -80 -118 Q-76 -102 -65 -103Z', SKIN, 3.6, K)
        p('M-64 -188 L73 -198 76 -104 Q74 -65 59 -39 Q48 -17 25 -18 Q-6 -21 -47 -45 Q-68 -64 -69 -105Z', SKIN, 4.7, K)
        p('M28 -191 L70 -195 73 -104 Q71 -65 56 -41 Q46 -21 25 -21 L28 -77Z', LIGHT)
        # Existing angular quarter-view crown/fringe, with the source's narrow
        # far cheek. The obscured crown is not exposed as new detail.
        p('M-70 -145 L-83 -152 -92 -221 -75 -251 59 -259 83 -224 82 -202 48 -189 25 -190 9 -198 -57 -190 -56 -156 -68 -159Z', HAIR, 5.5, K)
        p('M40 -251 L57 -255 79 -223 78 -205 47 -193 27 -194 25 -222Z', HAIR_LIGHT)
        p('M-51 -143 Q-25 -150 8 -147 M32 -151 L69 -158', None, 5.1, K)
        p('M-48 -132 L9 -120 M-48 -117 L9 -135', None, 5.7, K)
        p('M34 -139 L68 -129 M35 -123 L68 -143', None, 5.4, K)
        p('M48 -132 Q50 -109 57 -91 Q60 -82 44 -80', None, 1.7, SHADE)
        p('M16 -61 Q35 -68 57 -65', None, 2.8, K)
    finally:
        ink.pop()


def driver_low_clench_361(ink):
    """U19/F361-362: broad low-angle white clench, bold squeezed lids."""
    ink.push(s=1/200)
    try:
        p = ink.p
        _neck(ink)
        p('M-68 -139 Q-87 -145 -86 -124 Q-85 -106 -68 -101Z', SKIN, 3.8, K)
        p('M-64 -209 L57 -198 77 -182 69 -89 Q60 -49 24 -24 Q15 -17 3 -21 Q-30 -30 -56 -56 Q-73 -77 -72 -117Z', SKIN, 5., K)
        p('M24 -199 L54 -195 73 -181 65 -90 Q57 -51 22 -27 L12 -23 21 -87Z', LIGHT)
        p('M-76 -143 L-87 -137 -90 -224 -79 -243 -27 -270 68 -248 92 -196 81 -169 62 -176 32 -166 8 -182 -62 -190 -65 -148 -76 -148Z', HAIR, 5.8, K)
        p('M41 -245 L66 -244 88 -196 78 -174 61 -181 35 -172 35 -218Z', HAIR_LIGHT)
        p('M-58 -152 L-38 -163 -9 -147 17 -132 22 -139 22 -121 -4 -133 Q-31 -148 -45 -130 Q-47 -141 -34 -146Z', K)
        p('M42 -137 L46 -128 69 -141 78 -157 79 -134 68 -130 77 -124 69 -116 Q57 -131 45 -121 L42 -114Z', K)
        p('M43 -143 Q37 -117 50 -92 L44 -85 M32 -85 Q45 -76 55 -88', None, 2., K)
        # Wide white tooth mass, pointed black inner notch, concave lower edge;
        # no open-mouth tongue or generic phoneme cycle.
        p('M-37 -95 Q-52 -93 -53 -67 Q-55 -47 -40 -45 L19 -49 Q43 -51 60 -42 Q66 -58 69 -81 Q71 -97 64 -98 Q40 -73 10 -84 L-24 -102 Q-32 -103 -37 -95Z', K, 2.1, K)
        p('M-27 -96 Q-3 -85 15 -79 Q42 -70 57 -87 Q61 -73 51 -51 Q29 -61 11 -56 L-37 -50 Q-46 -53 -43 -68 L-14 -64 -39 -78Z', WHITE)
        p('M-60 -66 Q-62 -47 -52 -40 M16 -39 Q30 -48 45 -40 M67 -71 Q67 -48 60 -41', None, 1.9, K)
    finally:
        ink.pop()
