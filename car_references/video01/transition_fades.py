"""Observed display-space black dips, independent of lighting and yellow title.

The source's unchanged background patches show equal display-RGB steps. This
is edit opacity, not scene exposure. In particular S17 opens over eight frames
and S10 starts immediately; the former generic three-frame rule was wrong.
Only scalar observations are retained here, never source image pixels.
"""
FADE_ALPHA={184:2/3,185:1/3,188:.2,189:.4,190:.6,191:.8,
            219:.5,234:.5,249:1/3,250:2/3,260:2/3,261:1/3,
            264:1/3,265:2/3,276:.5,279:.5,
            293:.2,294:.4,295:.6,296:.8,331:2/3,332:1/3,
            335:1/8,336:2/8,337:3/8,338:4/8,339:5/8,340:6/8,341:7/8}
BLACK_FRAMES={186,187,201,218,233,247,248,262,263,277,278,291,292,333,334}

def reference_display_fade(frame):
    frame=int(frame)
    return 0. if frame in BLACK_FRAMES else FADE_ALPHA.get(frame,1.)
