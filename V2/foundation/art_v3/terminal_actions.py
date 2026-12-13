"""Independently authored opening action phases with exact observed exposures.

The original shot/state cache and successful head/body foundations are kept.
New contours are complete drawn projections, not rotated/deformed old limbs.
Half-frame visibility events keep the neighboring centered0.45-frame exposure
samples unchanged. This module performs no rendering and loads no image.
"""
from motion import constant_visibility,transform_path


def _family(d,labels):
    return [o for o in d.layers if o.get('shape_label') in labels]


def _visible(objects,a,b):
    constant_visibility(objects,[(0,False),(a-.5,True),(b+.5,False),(600,False)])


def _held_until(objects,start,last):
    constant_visibility(objects,[(0,False),(start,True),(last+.5,False),(600,False)])


def _tools(d,prefix,group='opening action',pivot=(270,480)):
    def sh(name,path,color,layer,ink=0):
        return d.shape(prefix+' '+name,path,color,layer,group,pivot,outline=ink)
    def st(name,path,layer,width=2):
        return d.stroke(prefix+' '+name,path,layer,width,group,pivot)
    return sh,st


def _rear_end01(d):
    old=_family(d,{'rear hanging sleeve','rear relaxed hand'})
    _held_until(old,1,9)
    before=len(d.layers);sh,st=_tools(d,'S01 terminal')
    # Shoulder stays at the established garment attachment. The upper arm
    # bows outward to the elbow; the newly drawn forearm returns toward the
    # waist, exposing only the small hand edge that is visible from behind.
    sh('continuous bent sleeve','M 77 533 C 105 541 127 568 142 603 L 172 690 C 179 713 175 738 168 761 L 159 790 C 153 804 141 809 129 801 L 114 783 L 113 731 L 100 678 C 87 642 78 599 72 565 Z','red_shade',5,0)
    st('sleeve outer contour','M 77 533 C 105 541 127 568 142 603 L 172 690 C 179 713 175 738 168 761 L 159 790 C 153 804 141 809 129 801 L 114 783 L 113 731 L 100 678',5,6.5)
    sh('sleeve warm plane','M 99 554 C 117 571 130 602 140 630 L 165 698 C 169 718 164 743 159 762 L 150 786 C 145 795 135 797 128 790 L 123 735 L 112 674 C 104 635 98 590 99 554 Z','red',5.3)
    sh('tucked hand edge','M 125 794 C 132 797 140 801 147 802 L 133 815 L 119 824 L 119 807 Z','skin',21,2.8)
    _visible(d.layers[before:],10,11)
    d.root['opening_terminal_action']='F10–11 authored elbow bend and hand withdrawal; head, body and placement retained'
    d.root['opening_terminal_support_canvas']=[77,548,168,709,136,799,123,814]


def _cross_end02(d):
    # Entry12–14 uses weighted eyes with low annoyed brows. The accepted
    # closed lids/brows remain exact15–32;33 reopens the weighted eyes but
    # raises relaxed arched brows. Head and entry mouth timing are retained.
    _visible(_family(d,{'closed left eyelid','closed right eyelid','relaxed left brow','relaxed right brow'}),15,32)
    before=len(d.layers);sh,st=_tools(d,'S02 terminal','head',(302,563))
    sh('far relaxed weighted brow','M 232 438 C 245 421 257 413 275 416 C 281 416 282 423 276 424 C 260 422 245 429 232 438 Z','ink',27)
    sh('near relaxed weighted brow','M 326 421 C 345 417 364 431 382 449 C 366 438 347 431 329 429 C 323 428 322 422 326 421 Z','ink',27)
    sh('far weighted eye','M 241 450 C 254 447 271 448 285 450 C 287 456 284 462 281 465 L 275 469 C 261 470 249 468 241 470 L 235 470 C 239 468 242 466 247 465 L 241 464 Z','ink',28)
    sh('near weighted eye','M 317 453 C 336 454 355 461 375 463 C 376 470 371 478 365 478 C 350 477 335 474 325 473 L 319 474 L 324 469 C 319 467 316 462 317 453 Z','ink',28)
    sh('open grin warm interior','M 277 529 C 289 525 311 527 326 531 C 314 535 291 534 277 529 Z','red_shade',32.5)
    _visible(d.layers[before:],33,35)
    constant_visibility(_family(d,{'S02 terminal far weighted eye','S02 terminal near weighted eye'}),[(0,False),(11.5,True),(14.5,False),(32.5,True),(35.5,False),(600,False)])
    before=len(d.layers)
    sh('entry low far brow','M 232 434 L 239 425 C 251 425 267 428 280 431 L 280 439 C 262 436 247 436 232 439 Z','ink',27)
    sh('entry low near brow','M 312 439 C 333 433 354 433 373 438 L 380 447 C 358 441 338 444 315 448 Z','ink',27)
    _visible(d.layers[before:],12,14)
    common=[(0,False),(11,False),(12,False),(14,True),(24,True),(25,False),(27,True),(30,True),(31,False)]
    constant_visibility(_family(d,{'rounded grin opening','upper teeth drawing'}),common+[(32.5,True),(35.5,False),(600,False)])
    constant_visibility(_family(d,{'lower teeth drawing','smile tooth separation'}),common+[(35,False),(36,False),(600,False)])
    constant_visibility(_family(d,{'S02 closed dismissive mouth'}),[(0,False),(11,False),(12,True),(13,True),(14,False),(30,False),(31,True),(32.5,False),(600,False)])
    d.root['opening_terminal_expression']='F12–14 weighted eyes with separate low brows; F33–35 weighted eyes with arched brows and open teeth grin; original15–32 closed eye phase and entry mouth preserved'


def _rear_end03(d):
    replaced={'rear neck','rear hair and nape','rear crown side plane','rear lower head','rear visible ear',
              'rear crossed near sleeve','rear crossed near sleeve visible outer contour','rear crossed sleeve light','rear crossed elbow crease'}
    _held_until(_family(d,replaced),36,52)
    before=len(d.layers);sh,st=_tools(d,'S03 terminal')
    # Final-canvas contours are independently drawn in this shot's existing
    # design coordinates. A new shoulder/elbow silhouette extends toward the
    # front of the chest; no old sleeve is stretched or rotated into it.
    sh('extended near sleeve','M 151 667 C 185 670 222 686 266 696 C 286 700 301 704 302 718 C 303 731 295 738 280 738 L 211 738 C 191 734 172 724 157 708 Z','red',20,0)
    st('extended sleeve outer ink','M 151 667 C 185 670 222 686 266 696 C 286 700 301 704 302 718 C 303 731 295 738 280 738 L 211 738 C 191 734 172 724 157 708',20,5.3)
    sh('extended sleeve light','M 160 675 C 187 679 226 693 264 704 C 281 710 293 715 295 726 L 279 732 L 215 730 C 192 727 174 715 163 699 Z','red_lit',21)
    st('elbow fabric fold','M 270 718 C 279 720 286 724 290 728',22,1.5)
    # The source raises and turns the rear skull slightly at53. Crown,
    # sloping hairline, nape, ear and neck are one newly authored view. It has
    # no frontal face fragments and no rotation of the earlier head cutout.
    sh('connected neck','M 108 656 L 155 654 L 158 672 L 110 672 Z','skin',4,2.7)
    sh('raised rear crown','M 56 579 L 70 550 C 101 545 136 544 165 547 L 190 566 L 188 618 C 152 627 108 630 68 626 L 58 607 Z','hair',15,4.1)
    sh('crown side plane','M 165 548 L 189 566 L 187 618 C 170 623 158 625 146 625 L 151 570 Z','hair_shade',16)
    sh('coherent rear skull and nape','M 68 625 C 108 630 152 627 188 618 L 190 638 L 186 651 C 169 659 137 663 111 659 L 90 657 C 78 654 74 650 69 643 Z','skin',17,3.3)
    sh('side ear','M 185 622 C 192 620 195 626 192 636 L 190 647 L 185 651 L 182 642 Z','skin',18,2.2)
    st('ear inner fold','M 189 627 C 191 632 188 638 187 640',18.2,.9)
    _visible(d.layers[before:],53,53)
    d.root['opening_terminal_head_view']='F53 independent rear-right raised skull/nape; existing F36–52 head retained'
    d.root['opening_terminal_support_canvas']=[151,667,292,717,204,731,124,590,130,654]


def _dismiss_entry(d):
    before=len(d.layers);sh,st=_tools(d,'S04 cheek')
    sh('continuous sleeve','M 193 579 C 173 587 162 600 149 616 L 172 582 L 127 550 C 107 575 83 608 59 632 C 42 650 43 671 59 681 C 83 696 116 685 143 681 L 194 661 Z','red_shade',6,0)
    st('sleeve visible outer ink','M 193 579 C 173 587 162 600 149 616 L 172 582 L 127 550 C 107 575 83 608 59 632 C 42 650 43 671 59 681 C 83 696 116 685 143 681 L 194 661',6,7)
    sh('sleeve light','M 127 560 C 111 585 87 617 67 640 C 55 654 54 666 65 673 C 79 679 95 675 111 668 C 124 650 137 627 151 608 L 165 584 Z','red',7)
    sh('curled hand in front of cheek','M 126 581 C 117 566 114 552 116 538 L 115 520 C 116 504 124 490 133 486 L 143 488 L 147 481 L 158 487 L 162 506 L 165 512 C 169 525 160 534 151 538 L 168 556 L 180 561 C 181 568 173 578 161 585 L 147 593 C 138 593 130 589 126 581 Z','skin',44,3.7)
    st('curled finger fold','M 117 524 L 137 509 C 144 507 150 512 153 520 L 137 536 L 129 554',45,2.2)
    st('thumb fold','M 151 538 L 139 551 L 134 568',45,2)
    _visible(d.layers[before:],54,55)


def _dismiss_terminal(d):
    before=len(d.layers);sh,st=_tools(d,'S04 lowered')
    sh('continuous near sleeve','M 192 583 C 174 592 162 611 155 635 L 149 617 L 111 600 C 90 618 69 645 56 654 C 42 669 45 683 59 691 C 80 710 110 700 139 687 L 195 660 Z','red_shade',6,0)
    st('near sleeve visible outer ink','M 192 583 C 174 592 162 611 155 635 L 149 617 L 111 600 C 90 618 69 645 56 654 C 42 669 45 683 59 691 C 80 710 110 700 139 687 L 195 660',6,7)
    sh('near sleeve light','M 112 609 C 94 627 69 645 56 665 C 50 676 55 682 63 687 C 79 695 102 688 122 679 L 146 620 Z','red',7)
    sh('inward open palm','M 115 614 C 104 608 98 599 95 589 L 88 566 C 84 555 82 543 84 530 L 86 508 L 101 508 L 102 533 L 109 548 L 111 524 L 127 510 C 139 522 145 539 151 553 C 157 568 158 585 156 600 L 146 613 C 137 620 123 620 115 614 Z','skin',44,3.9)
    st('open palm thumb fold','M 109 548 C 117 546 122 555 125 566 L 122 582 C 129 582 134 590 135 600',45,2.2)
    st('index bend','M 84 532 L 101 533',45,2)
    # The far arm drops inward as the torso shifts. Draw its new full sleeve
    # and relaxed hand rather than simply translating the old hanging hand.
    sh('far hanging sleeve','M 374 566 C 399 577 415 604 420 645 L 448 907 C 430 919 404 920 383 906 L 368 740 L 349 611 Z','red_shade',1,7)
    sh('far sleeve light','M 394 711 C 404 746 410 793 415 839 L 429 901 C 417 910 403 909 391 901 L 381 764 Z','red',2)
    sh('far loose hand','M 384 906 C 398 906 416 914 430 918 L 424 952 L 414 982 L 399 982 L 402 950 L 386 976 L 375 972 L 388 940 L 366 958 L 354 943 C 362 928 374 916 384 906 Z','skin',3,3.8)
    _visible(d.layers[before:],68,68)
    # All original head components remain coherent. Translation changes the
    # whole upper-body drawing together; it never turns or warps face parts.
    controller=d.group('S04 terminal body translation',(270,480))
    for group in list(d.groups.values()):
        if group is not controller and group.parent is d.root:group.parent=controller
    for f,x in [(0,0),(67.5,22),(68.5,0),(600,0)]:
        controller.location.x=x*d.unit;controller.keyframe_insert('location',frame=f)
    for fc in controller.animation_data.action.fcurves:
        for point in fc.keyframe_points:point.interpolation='CONSTANT'
    d.root['opening_terminal_translation_canvas']=[22,0]
    d.root['opening_terminal_support_canvas']=[192,583,63,671,123,608,374,566,417,761,400,913]


def _dismiss_mouths(d):
    old_open=[o for o in d.layers if any(n in o.get('shape_label','') for n in ['turn speech mouth','turn speech teeth','turn speech warm','turn speech lower lip'])]
    _visible(old_open,60,63)
    constant_visibility(_family(d,{'turn held closed mouth'}),[(0,False),(600,False)])
    x,y,w,h=d.root['head_canvas_bbox'];fn=lambda a,b:(x+a*w/200,y+b*h/280)
    sh,st=_tools(d,'S04 authored mouth','head',(x+w*.5,y+h*.95))
    def s(n,p,c,l):return sh(n,transform_path(p,fn),c,l)
    before=len(d.layers)
    s('teeth grin opening','M 37 209 C 52 205 66 214 82 213 C 99 210 116 208 125 214 C 131 223 126 235 112 240 C 87 249 62 243 42 231 C 34 224 33 216 37 209 Z','ink',41)
    s('teeth grin upper','M 44 214 C 57 214 68 221 82 218 C 99 215 114 214 122 218 C 126 227 118 231 108 234 C 88 239 49 233 43 228 C 40 223 41 217 44 214 Z','white',42)
    s('teeth grin lower','M 44 231 C 64 240 94 244 116 237 C 104 244 81 246 54 238 L 44 234 Z','white',42)
    st('teeth fine separation',transform_path('M 45 229 C 65 237 96 241 117 234',fn),43,.8*w/200)
    _visible(d.layers[before:],54,59)
    before=len(d.layers)
    st('closed downturned',transform_path('M 43 226 C 59 222 80 224 102 231',fn),42,2.6*w/200)
    _visible(d.layers[before:],64,66)
    before=len(d.layers)
    s('final open grin','M 38 208 C 55 209 69 215 86 213 L 114 211 C 129 212 133 219 130 231 C 124 241 107 249 84 248 C 60 249 37 236 38 222 C 34 215 35 210 38 208 Z','ink',41)
    s('final upper teeth','M 44 213 C 57 214 69 217 86 217 L 115 216 C 123 216 126 222 121 227 C 103 232 75 231 61 230 C 50 228 46 221 44 213 Z','white',42)
    s('final warm interior','M 64 242 C 78 236 93 236 110 242 C 98 247 79 247 64 242 Z','red_shade',42)
    _visible(d.layers[before:],67,68)
    d.root['opening_mouth_schedule']='54–59 teeth grin;60–63 small speech;64–66 closed downturned;67–68 open teeth grin'


def _dismiss04(d):
    old_near=[o for o in d.layers if any(n in o.get('shape_label','') for n in ['dismiss bent raised','dismiss raised sleeve','dismiss open palm','dismiss outer finger','dismiss middle crease','dismiss finger crease'])]
    _visible(old_near,56,67)
    _held_until(_family(d,{'dismiss far sleeve','dismiss far sleeve light','dismiss hanging hand'}),54,67)
    _dismiss_entry(d);_dismiss_terminal(d);_dismiss_mouths(d)


def _retain_through(objects,last):
    """Keep every existing exposure before the new authored phase starts."""
    for ob in objects:
        fc=next((f for f in ob.animation_data.action.fcurves if f.data_path=='hide_render'),None) if ob.animation_data and ob.animation_data.action else None
        keys=[(float(k.co.x),not bool(round(k.co.y))) for k in fc.keyframe_points if k.co.x<last+.5] if fc else [(0,False),(89,True)]
        constant_visibility([ob],keys+[(last+.5,False),(600,False)])


def _cross_entry06(d):
    # The cross-arm library was framed for S02 and ended in a straight crop.
    # S06 exposes the lower garment. Author its complete curved hem and
    # trousers here; keep the established shoulder, crossed arms and head.
    constant_visibility(_family(d,{'continuous hoodie torso','torso side shade'}),[(0,False),(600,False)])
    before=len(d.layers);sh,st=_tools(d,'S06 entry','torso',(300,665))
    sh('trousers below curved hem','M 190 915 C 242 929 309 930 366 920 L 379 1015 L 174 1015 Z','grey',0,5)
    sh('trousers near plane','M 195 922 L 278 939 L 271 1015 L 180 1015 Z','grey_lit',.1)
    sh('continuous long hoodie','M 226.816 553.233 C 209.995 555.658 193.175 566.974 188.369 584.756 C 181.961 625.169 186.767 676.090 188.369 719.737 L 187 902 C 186 919 188 933 199 940 C 220 954 257 961 291 958 C 327 956 354 946 366 932 C 368 875 369 802 372.592 721.353 L 386.209 648.609 C 393.417 617.086 384.607 587.180 367.786 572.632 C 352.568 561.316 337.350 557.274 316.524 554.850 Z','red',1,5.64)
    sh('long torso side shade','M 346.160 680.132 C 346.961 724.586 347.762 796.541 346.160 888.665 L 345 947 C 355 943 362 938 366 932 L 367 888 L 370.189 722.162 L 376.597 684.981 Z','red_shade',2)
    _visible(d.layers[before:],86,88)
    _visible(_family(d,{'closed left eyelid','closed right eyelid','relaxed left brow','relaxed right brow'}),86,86)
    before=len(d.layers);sh,st=_tools(d,'S06 entry','head',(302,563))
    # Same accepted three-quarter face projection, new open eye/brow phase.
    # Canonical design coordinates are converted to this scene's existing
    # canvas; none of the old skull, jaw or face pieces is moved or warped.
    fx=lambda x,y:(214+(x-220)*165/206,335+(y-308)*215/266)
    def s(n,p,l):return sh(n,transform_path(p,fx),'ink',l)
    s('low far brow','M 232 434 L 239 425 C 251 425 267 428 280 431 L 280 439 C 262 436 247 436 232 439 Z',27)
    s('low near brow','M 312 439 C 333 433 354 433 373 438 L 380 447 C 358 441 338 444 315 448 Z',27)
    s('weighted far eye','M 241 450 C 254 447 271 448 285 450 C 287 456 284 462 281 465 L 275 469 C 261 470 249 468 241 470 L 235 470 C 239 468 242 466 247 465 L 241 464 Z',28)
    s('weighted near eye','M 317 453 C 336 454 355 461 375 463 C 376 470 371 478 365 478 C 350 477 335 474 325 473 L 319 474 L 324 469 C 319 467 316 462 317 453 Z',28)
    _visible(d.layers[before:],87,88)
    d.root['entry_cross_phase']='86 closed lids;87–88 weighted open eyes and low brows; complete authored curved hoodie hem and trousers86–88'


def _shrug_middle_timing06(d):
    # All32 source frames were checked. Reuse the accepted speech/closed
    # drawings; only correct their exposure sequence. The later113–117
    # freshly drawn view remains independent and unchanged.
    mouth=_family(d,{'turn speech mouth','turn speech teeth','turn speech warm interior'})
    constant_visibility(mouth,[(0,False),(89,True),(89.5,False),(92.5,True),(112.5,False),(600,False)])
    _visible(_family(d,{'turn held closed mouth'}),90,92)
    features=_family(d,{'turn far dismissive brow','turn near dismissive brow','turn far weighted eyelid','turn near weighted eyelid'})
    constant_visibility(features,[(0,False),(89,True),(103.5,False),(105.5,True),(112.5,False),(600,False)])
    before=len(d.layers);sh,st=_tools(d,'S06 observed blink','head',(296.5,539.25))
    x,y,w,h=d.root['head_canvas_bbox'];fx=lambda a,b:(x+a*w/200,y+b*h/280)
    def s(n,p,l):return sh(n,transform_path(p,fx),'ink',l)
    s('far brow','M 4 143 C 17 145 32 143 46 140 L 46 147 C 31 151 16 152 4 150 Z',37)
    s('near brow','M 72 144 C 95 144 120 137 142 138 L 155 146 C 131 144 106 152 74 152 Z',37)
    s('far closed eyelid','M 1 165 C 11 177 29 177 42 164 C 38 178 24 183 12 179 C 6 176 2 171 1 165 Z',38)
    s('near closed eyelid','M 72 166 C 91 178 117 180 140 169 C 133 184 110 187 93 180 C 83 177 76 172 72 166 Z',38)
    _visible(d.layers[before:],104,105)
    d.root['observed_shrug_mouth_schedule']='89 grin;90–92 closed;93–112 grin;104–105 coherent blink;113–117 separately authored late view'


def _shrug_late_head(d):
    before=len(d.layers);sh,st=_tools(d,'S06 late','S06 late head',(282,548))
    # One new mild/front construction: broader far cheek, nearly level brows
    # and eyes, centered nose and jaw. It is not a rotated strong-left head.
    sh('connected neck','M 242 530 L 329 528 L 330 561 L 279 592 L 248 567 Z','skin',14,3.2)
    sh('near ear','M 348 458 C 359 453 368 460 365 475 C 363 490 357 495 347 494 Z','skin',30,3)
    sh('continuous cheek and jaw','M 213 410 C 238 399 261 402 282 409 L 307 403 L 342 407 L 348 458 L 353 489 L 348 518 C 330 533 303 547 279 553 C 255 550 234 538 223 521 C 216 494 213 466 212 444 Z','skin',31,3.6)
    sh('cheek broad light','M 215 416 C 238 407 258 410 278 415 L 275 474 L 264 495 C 264 514 274 531 281 546 C 259 546 239 535 226 518 L 217 469 Z','skin_lit',32)
    sh('near jaw side plane','M 343 484 C 350 489 351 502 347 516 C 330 530 308 540 286 546 L 282 544 C 308 532 331 515 338 498 Z','skin_shade',33)
    sh('angular mild crown','M 203 397 L 226 353 L 310 337 L 360 376 L 357 452 L 348 458 L 339 436 L 339 404 L 311 403 L 285 404 L 267 414 L 248 409 L 214 419 Z','hair',34,4)
    sh('mild crown side plane','M 312 340 L 357 377 L 354 448 L 348 452 L 339 434 L 339 404 L 311 403 Z','hair_shade',35)
    sh('far level weighted brow','M 218 446 C 230 441 242 440 256 441 L 257 448 C 244 448 230 447 219 454 Z','ink',37)
    sh('near level weighted brow','M 279 445 C 298 439 318 438 331 442 L 337 449 C 318 447 297 449 280 452 Z','ink',37)
    sh('far weighted eye','M 226 462 C 238 458 250 458 261 460 C 262 467 258 472 253 473 L 233 475 C 228 473 226 468 226 462 Z','ink',38)
    sh('near weighted eye','M 283 459 C 301 456 318 456 333 460 C 335 469 328 474 320 474 L 302 474 C 292 474 286 469 283 459 Z','ink',38)
    st('nose light bridge','M 263 471 C 264 480 260 486 258 489',39,1.2)
    sh('nose underside','M 255 497 C 262 498 269 498 277 495 C 269 501 261 502 255 497 Z','ink',40)
    _visible(d.layers[before:],113,117)
    before=len(d.layers)
    sh('narrow teeth grin','M 249 511 C 263 512 278 506 295 505 C 302 504 303 508 298 512 C 285 518 264 519 249 518 C 245 517 246 513 249 511 Z','ink',41)
    sh('narrow teeth','M 251 513 C 264 514 281 510 296 508 L 295 511 C 279 515 266 516 251 516 Z','white',42)
    _visible(d.layers[before:],113,114)
    before=len(d.layers)
    st('closed downturned mouth','M 249 516 C 263 511 279 511 296 514',42,2.4)
    _visible(d.layers[before:],115,117)


def _shrug_cupped_phase(d,lowered=False):
    before=len(d.layers);a,b=(115,117) if lowered else(113,114)
    sh,st=_tools(d,'S06 low cup' if lowered else 'S06 cup','S06 late arms',(285,593))
    # Two independently authored continuous sleeve projections, including the
    # changed elbow/wrist paths as the cupped palms settle lower at115.
    if not lowered:
        left='M 218 558 C 198 567 183 591 167 620 L 112 585 L 82 618 C 110 655 136 684 158 695 C 180 709 199 690 218 671 L 237 610 Z'
        ll='M 207 573 C 192 594 180 621 171 640 L 110 599 L 92 619 C 112 645 139 674 160 682 C 176 689 190 674 204 658 Z'
        right='M 363 552 C 387 562 406 593 421 620 L 445 600 L 482 628 C 476 665 462 693 447 710 C 431 726 410 714 395 697 L 365 650 Z'
        rl='M 383 575 C 398 594 410 619 422 640 L 445 613 L 470 633 C 466 660 455 683 445 696 C 434 709 419 697 407 680 L 389 636 Z'
        lh='M 81 632 C 61 628 49 616 45 602 L 39 579 L 46 570 L 54 575 L 62 591 L 55 566 L 64 560 L 80 590 C 87 600 94 602 95 592 L 84 569 L 96 565 L 110 596 C 117 612 110 634 100 641 Z'
        rh='M 452 650 C 443 639 438 625 439 612 L 447 607 L 462 624 L 452 598 L 463 590 L 478 613 L 470 582 L 483 573 C 500 584 511 605 508 627 C 505 641 498 652 486 660 C 474 669 460 661 452 650 Z'
        lfold='M 45 581 C 53 583 57 592 57 601 L 65 612 M 62 591 L 74 603 L 76 619'
        rfold='M 483 580 C 495 594 501 609 500 623 M 472 593 C 480 605 484 617 485 630 M 462 624 L 467 640'
    else:
        left='M 218 558 C 199 569 184 592 168 621 L 103 608 L 74 642 C 106 668 132 692 157 703 C 180 716 201 694 218 673 L 237 610 Z'
        ll='M 207 575 C 192 595 179 622 170 641 L 103 620 L 86 641 C 111 663 138 688 159 691 C 177 697 192 677 204 660 Z'
        right='M 363 552 C 389 565 407 594 422 623 L 465 623 L 498 650 C 482 681 466 707 449 720 C 432 730 412 718 396 700 L 365 650 Z'
        rl='M 383 575 C 398 597 410 621 422 641 L 463 635 L 486 653 C 473 678 460 697 447 706 C 435 713 421 699 408 682 L 389 636 Z'
        lh='M 72 653 C 52 647 40 634 35 620 L 28 595 L 35 586 L 44 591 L 52 609 L 43 582 L 53 577 L 69 605 C 76 615 83 619 85 608 L 75 587 L 88 583 L 102 613 C 110 631 102 652 92 661 Z'
        rh='M 472 667 C 461 657 454 644 454 631 L 461 624 L 477 640 L 467 615 L 479 605 L 493 629 L 485 600 L 498 591 C 514 602 525 624 522 646 C 518 660 511 671 497 677 C 488 681 478 674 472 667 Z'
        lfold='M 34 598 C 42 599 47 611 47 619 L 55 631 M 52 609 L 64 621 L 65 637'
        rfold='M 498 599 C 510 613 516 628 514 641 M 488 609 C 497 622 500 634 499 646 M 477 640 L 483 655'
    sh('left continuous sleeve',left,'red_shade',6)
    st('left sleeve visible outer contour',left.rstrip('Z').rstrip(),6,6.6)
    sh('left sleeve warm plane',ll,'red',7)
    sh('right continuous sleeve',right,'red_shade',8)
    st('right sleeve visible outer contour',right.rstrip('Z').rstrip(),8,6.6)
    sh('right sleeve warm plane',rl,'red',9)
    sh('left cupped palm',lh,'skin',12,3.7)
    for i,path in enumerate(lfold.split(' M ')):
        st('left folded finger '+str(i),path if path.startswith('M ')else 'M '+path,13,2.2)
    sh('right cupped palm',rh,'skin',12,3.7)
    for i,path in enumerate(rfold.split(' M ')):
        st('right folded finger '+str(i),path if path.startswith('M ')else 'M '+path,13,2.2)
    _visible(d.layers[before:],a,b)


def _shrug06(d):
    old=[o for o in d.layers if o.get('shape_label','').startswith('turn ') or o.get('shape_label')=='connected warm neck' or(o.get('shape_label','').startswith(('shrug left','shrug right'))and'torso'not in o.get('shape_label',''))]
    _retain_through(old,112)
    _shrug_middle_timing06(d)
    _shrug_late_head(d);_shrug_cupped_phase(d,False);_shrug_cupped_phase(d,True)
    d.root['late_shrug_phase']='113–114 newly authored mild/front head, narrow grin and cupped palms;115–117 closed mouth and lower cup phase'
    d.root['late_shrug_support_canvas']=[218,567,164,680,96,630,365,565,443,700,480,650,282,446,280,546]


def _jackpot_clasp_entry(d):
    """A complete forward-lean/clasp projection, observed only249–250."""
    before=len(d.layers);sh,st=_tools(d,'S11 clasp','S11 clasp body',(219,570))
    # The extended front leg and folded rear leg are drawn as a single
    # coherent hip/knee projection. The white shoe belongs to that front
    # shin; its low contour is the sole used for the real-terrain depth ray.
    sh('folded rear heel','M 141 603 L 165 610 L 169 636 L 151 646 L 136 630 Z','shoe_shade',0,4)
    sh('extended front shoe','M 328 721 C 342 718 353 728 359 741 L 374 763 C 379 771 374 777 361 780 C 347 779 330 763 323 747 Z','shoe_shade',.2,4.8)
    sh('front shoe top','M 331 726 C 344 728 350 740 358 752 L 369 766 C 369 771 364 773 358 772 C 346 767 335 754 329 743 Z','shoe',.3)
    sh('continuous asymmetric trousers','M 181 584 C 203 600 240 606 263 581 C 280 603 306 640 326 670 L 350 718 C 360 735 352 747 339 750 C 319 748 305 730 292 711 L 269 675 L 241 645 C 216 657 201 668 181 666 C 165 664 153 652 143 637 L 156 609 L 175 619 L 182 600 Z','grey',1,6)
    sh('front thigh plane','M 243 615 C 260 615 279 635 295 657 L 321 697 C 334 711 346 727 344 737 C 333 740 320 729 309 712 L 280 671 L 247 647 Z','grey_lit',2)
    st('folded rear knee crease','M 177 619 L 168 639 C 170 648 179 652 187 653',3,2)
    sh('forward-lean torso','M 119 448 C 143 438 170 431 194 433 L 230 440 C 251 449 266 467 269 493 L 274 578 C 276 595 263 606 244 611 C 225 616 204 611 191 601 L 174 554 L 151 513 L 119 489 Z','red_shade',4,6)
    sh('forward torso warm plane','M 128 455 C 150 448 174 447 191 449 L 214 471 L 228 540 L 245 601 C 226 609 207 602 197 594 L 179 548 L 156 507 L 126 486 Z','red',5)
    sh('far continuous bent sleeve','M 212 424 C 240 426 270 438 287 451 C 302 462 310 478 298 487 C 281 497 249 493 225 493 L 199 483 L 190 460 L 215 447 L 236 463 L 264 466 L 240 446 Z','red_shade',6)
    st('far sleeve outer contour','M 212 424 C 240 426 270 438 287 451 C 302 462 310 478 298 487 C 281 497 249 493 225 493 L 199 483 L 190 460 L 215 447 L 236 463 L 264 466',6,6)
    sh('far sleeve warm plane','M 227 433 C 253 439 277 450 290 462 C 299 471 300 477 291 481 L 234 483 L 205 475 L 204 462 L 215 456 L 234 471 L 276 474 L 261 455 Z','red',7)
    sh('near continuous clasp sleeve','M 119 461 C 107 482 102 511 101 540 C 98 560 106 576 122 578 C 147 579 178 555 201 536 L 211 516 L 187 492 L 164 511 L 144 523 L 150 490 Z','red_shade',8)
    st('near sleeve outer contour','M 119 461 C 107 482 102 511 101 540 C 98 560 106 576 122 578 C 147 579 178 555 201 536 L 211 516 L 187 492 L 164 511 L 144 523',8,6.5)
    sh('near sleeve warm plane','M 120 479 C 113 504 111 534 111 550 C 110 565 121 570 133 564 C 154 555 176 537 192 523 L 197 515 L 185 502 L 164 521 L 132 543 L 139 502 Z','red',9)
    sh('connected neck','M 142 430 L 206 423 L 214 447 L 179 469 L 145 454 Z','skin',12,2.6)
    sh('far hood throat','M 115 430 L 152 453 L 181 465 L 224 436 L 263 448 L 238 462 L 205 477 L 169 478 L 128 454 Z','red_deep',13,3)
    sh('near folded hood','M 117 432 L 134 449 L 164 469 L 157 482 L 128 462 L 112 444 Z','red',14,2.8)
    sh('far folded hood','M 214 433 L 239 438 L 224 452 L 190 472 L 180 469 L 198 449 Z','red',14.2,2.8)
    # Crown, cheek, chin, ear and face marks form a new pitched/mild view.
    # No old head or facial feature is rotated into this posture.
    sh('near ear','M 219 377 C 231 374 237 385 234 400 C 230 410 223 414 216 410 Z','skin',30,3)
    sh('continuous cheek and chin','M 105 351 L 144 353 L 159 361 L 179 353 L 218 356 L 223 382 L 224 411 C 219 435 202 451 179 459 C 159 462 140 452 128 436 C 116 416 110 391 105 367 Z','skin',31,3.5)
    sh('near cheek light','M 111 358 L 141 359 L 158 368 L 164 415 C 158 426 163 440 178 453 C 157 455 140 444 131 430 C 119 410 115 385 111 358 Z','skin_lit',32)
    sh('coherent angular crown','M 89 327 L 108 291 L 186 283 L 226 313 L 228 377 L 218 383 L 210 357 L 179 356 L 160 364 L 143 357 L 107 358 L 99 347 Z','hair',34,4.2)
    sh('crown side plane','M 186 286 L 223 314 L 225 374 L 218 379 L 210 357 L 186 356 Z','hair_shade',35)
    sh('far relaxed brow','M 113 380 C 126 374 143 376 153 380 L 153 386 C 140 382 127 382 115 386 Z','ink',37)
    sh('near relaxed brow','M 176 377 C 189 370 204 369 218 375 L 220 381 C 205 378 191 379 177 383 Z','ink',37)
    sh('far weighted eye','M 120 395 C 132 390 144 392 154 395 L 152 404 C 141 408 130 407 122 404 Z','ink',38)
    sh('near weighted eye','M 174 392 C 188 387 202 387 216 391 L 213 400 C 202 404 186 404 175 400 Z','ink',38)
    st('nose bridge','M 160 400 L 156 418 L 163 423',39,1.1)
    st('nose underside','M 155 425 C 163 429 171 427 176 424',40,1.5)
    sh('tooth grin opening','M 139 432 C 153 441 175 440 196 428 C 202 435 197 447 185 453 C 167 460 149 452 139 442 Z','ink',41)
    sh('tooth grin white','M 143 435 C 158 442 176 441 195 432 C 192 442 178 449 164 449 C 154 447 147 442 143 440 Z','white',42)
    # Two distinct continuous palms overlap in front of the chin, with
    # thumb and finger folds meeting at the shared clasp—not floating dots.
    sh('far clasp palm','M 164 467 L 182 452 C 192 444 203 443 214 449 L 228 456 C 235 463 230 472 218 479 L 208 492 L 196 488 L 188 480 L 176 482 L 164 475 Z','skin',44,3)
    st('far clasp upper finger fold','M 177 468 L 194 454 L 205 454',45,1.8)
    st('far clasp lower finger fold','M 189 479 L 206 463 L 218 465',45,1.8)
    sh('near clasp palm','M 174 515 C 169 507 171 496 178 489 L 191 475 L 205 467 C 214 463 224 468 220 476 L 209 489 L 223 479 C 231 476 236 483 230 489 L 216 501 L 224 498 C 232 496 235 503 228 508 L 210 524 C 197 531 182 525 174 515 Z','skin',46,3.2)
    st('near clasp upper finger fold','M 184 509 L 200 493 L 209 489',47,1.8)
    st('near clasp lower finger fold','M 192 519 L 210 505 L 216 501',47,1.8)
    _visible(d.layers[before:],249,250)
    d.root['clasp_sole_canvas_anchor']=[374.9775838852,776.1539840698]
    d.root['clasp_support_kind']='outer sole ink on exposed V2 photographed splinter 155 at3mm normal clearance; folded rear leg lifted'
    d.root['clasp_B_landmarks_canvas']=[172,384,179,459,190,515,227,590,271,646,323,716,360,780,181,643,151,622,115,549,192,511,296,475,207,463]


def _jackpot_raise_hands(d):
    before=len(d.layers);sh,st=_tools(d,'S11 raised','body',(270,650))
    sh('left continuous sleeve','M 176 489 L 184 511 L 178 535 L 158 579 C 150 596 134 608 119 606 C 101 603 95 590 103 571 L 129 520 L 151 490 Z','red_shade',6)
    st('left sleeve outer contour','M 176 489 L 184 511 L 178 535 L 158 579 C 150 596 134 608 119 606 C 101 603 95 590 103 571 L 129 520 L 151 490',6,6)
    st('left elbow fabric fold','M 141 550 L 151 526',8,1.5)
    sh('left sleeve warm plane','M 155 500 L 172 500 L 174 510 L 147 578 C 140 592 127 599 116 592 C 105 587 108 576 113 566 L 140 518 Z','red',7)
    sh('right continuous sleeve','M 287 508 C 310 512 329 510 333 500 L 324 465 L 355 458 L 367 502 C 373 526 363 536 345 537 L 292 539 L 276 526 Z','red_shade',6)
    st('right sleeve outer contour','M 287 508 C 310 512 329 510 333 500 L 324 465 L 355 458 L 367 502 C 373 526 363 536 345 537 L 292 539',6,6)
    sh('right sleeve warm plane','M 338 471 L 349 469 L 359 505 C 363 521 351 525 337 525 L 296 528 L 290 519 C 316 523 339 518 341 506 Z','red',7)
    sh('left upright palm','M 154 499 C 149 488 152 467 154 448 L 158 419 C 158 413 165 413 166 420 L 166 444 L 174 427 C 178 422 184 424 181 431 L 173 452 L 182 439 C 186 435 192 440 188 446 L 175 468 L 184 458 C 190 454 194 459 190 465 L 181 479 L 176 499 C 169 507 158 507 154 499 Z','skin',42,3)
    st('left thumb fold','M 165 487 L 174 468 L 175 457',43,1.4)
    sh('right open palm','M 326 467 L 309 450 C 304 446 302 440 307 437 L 320 444 L 309 426 L 301 413 C 297 407 302 403 306 407 L 320 423 L 314 410 C 312 403 318 400 322 406 L 337 426 L 347 438 C 355 447 358 458 353 465 C 347 472 335 473 326 467 Z','skin',42,3)
    st('right open thumb fold','M 320 444 L 332 455',43,1.5)
    st('right open finger fold','M 320 423 L 332 437',43,1.5)
    _visible(d.layers[before:],251,252)


def _jackpot_expression_phases(d):
    eyes={'turn far excited eyebrow','turn near excited eyebrow','turn far excited eye','turn near excited eye','turn far excited glint','turn near excited glint'}
    _visible(_family(d,eyes),255,262)
    mouths={'turn delighted mouth','turn far smile dimple','turn near smile dimple','turn soft lower lip'}
    _visible(_family(d,mouths),255,257)
    # The validated high/right head is retained251–262. These feature
    # drawings share its full face construction and precisely the same axis.
    x,y,w,h=(168,344,133,185);fx=lambda a,b:(x+(200-a)*w/200,y+b*h/280)
    sh,st=_tools(d,'S11 phase','head',(x+w*.5,y+h*.95))
    def s(n,p,c,l):return sh(n,transform_path(p,fx),c,l)
    before=len(d.layers)
    s('calm far brow','M 26 143 C 40 141 55 137 68 136 L 68 142 C 54 145 40 149 27 149 Z','ink',37)
    s('calm near brow','M 103 140 C 120 143 142 142 163 138 L 164 145 C 144 150 122 151 103 147 Z','ink',37)
    _visible(d.layers[before:],251,254)
    before=len(d.layers)
    s('far closed eyelid','M 27 164 C 39 176 56 174 67 163 C 60 179 41 183 29 173 Z','ink',38)
    s('near closed eyelid','M 102 163 C 121 175 142 173 159 162 C 149 181 124 185 106 174 Z','ink',38)
    _visible(d.layers[before:],251,252)
    before=len(d.layers)
    s('far weighted eye','M 28 162 C 41 158 55 158 68 161 L 65 172 C 54 177 42 177 31 173 Z','ink',38)
    s('near weighted eye','M 102 162 C 120 157 141 158 159 161 L 156 172 C 140 178 121 178 106 173 Z','ink',38)
    _visible(d.layers[before:],253,254)
    before=len(d.layers)
    s('open happy mouth','M 44 218 C 65 229 95 231 129 216 C 136 221 130 238 120 245 C 101 259 70 254 54 240 C 46 233 42 225 44 218 Z','ink',41)
    s('happy upper teeth','M 49 222 C 70 232 98 233 127 220 C 124 230 113 236 100 238 C 81 239 62 235 51 228 Z','white',42)
    s('happy warm interior','M 69 246 C 80 240 100 241 113 247 C 99 253 83 253 69 246 Z','red_shade',42)
    constant_visibility(d.layers[before:],[(0,False),(250.5,True),(254.5,False),(257.5,True),(260.5,False),(600,False)])
    before=len(d.layers)
    s('narrow teeth grin','M 50 226 C 71 234 97 233 125 223 C 129 230 121 239 107 243 C 86 248 65 242 53 235 Z','ink',41)
    s('narrow white teeth','M 54 229 C 75 237 98 235 122 227 C 118 234 104 238 92 239 C 77 239 65 236 56 233 Z','white',42)
    _visible(d.layers[before:],261,262)


def _jackpot11(d):
    # The original cache contained only the later temple pose. Keep that
    # successful later view, but expose it only where that action exists.
    original=list(d.layers);_visible(original,251,262)
    old_arms={n for n in ('kneel right bent sleeve','kneel right bent sleeve visible outer contour','kneel right sleeve light','kneel left continuous raised sleeve','kneel left continuous raised sleeve visible outer contour','kneel left sleeve light','left temple palm and fingers','left palm thumb fold','right temple palm and fingers','right palm crease')}
    _visible(_family(d,old_arms),253,262)
    constant_visibility(_family(d,{'folded far ankle'}),[(0,False),(600,False)])
    before=len(d.layers);sh,st=_tools(d,'S11 support','body',(270,650))
    # Pale folded LEFT heel is visible behind the supporting thigh in all
    # later frames. The right short shin/shoe is exposed only251–252; the
    # sideways knee genuinely hides it253–262 in the reference.
    sh('folded left heel','M 181 681 C 169 685 163 700 166 720 L 173 749 L 187 744 L 199 700 Z','shoe_shade',0,4)
    sh('folded left heel top','M 181 688 C 171 692 168 704 173 718 L 179 729 L 185 721 L 192 699 Z','shoe',.1)
    _visible(d.layers[before:],251,262)
    before=len(d.layers)
    sh('folded right short shin and shoe','M 325 707 C 340 710 357 713 371 708 L 368 748 C 367 760 357 769 346 765 C 334 762 324 746 320 733 Z','shoe_shade',.2,4.5)
    sh('right folded shoe light','M 329 724 C 342 731 355 733 366 727 L 363 749 C 360 758 353 759 346 754 C 338 748 332 736 329 724 Z','shoe',.3)
    _visible(d.layers[before:],251,252)
    _jackpot_clasp_entry(d);_jackpot_raise_hands(d);_jackpot_expression_phases(d)
    d.root['observed_jackpot_phases']='249–250 complete forward lean, clasp and asymmetric legs;251–252 hands beside face/closed eyes;253–254 temple hands/weighted eyes;255–257 worried closed;258–260 open warm grin;261–262 teeth grin'
    d.root['jackpot_B_support_note']='249–250 exposed front-sole ink ray(374.9775838852,776.1539840698) on splinter155;251–262 original left-knee ray(216,836), visible folded shoes are not falsely grounded'


def apply_opening_action_phases(key,arts):
    """Called after existing state visibility and dialogue setup, once/cache."""
    handler={'S01_REAR':_rear_end01,'S02_CROSS':_cross_end02,'S03_REAR':_rear_end03,'S04_DISMISS':_dismiss04,'S06_CROSS':_cross_entry06,'S06_SHRUG':_shrug06,'S11_KNEEL':_jackpot11}.get(key)
    if handler is None:return
    for d in arts:
        handler(d);d.root['authored_layer_count']=len(d.layers)
        d.root['opening_action_method']='Fresh continuous2D projections with explicit authored phase visibility; no old-limb mechanical pose substitution'
