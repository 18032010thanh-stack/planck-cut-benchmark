"""Observed V02 S06 brown loafer, grey sock and short trouser cuff.

Only the visible partial foot is authored. Three source masters cover the
release/press exposures in F127–149. Native pedals, wheel and steering
column remain separate geometry and supply the observed occlusion. Marker
positions are candidates for native pedal rays, not a contact acceptance.
"""
from __future__ import annotations
from copy import deepcopy
import hashlib,json,math,re
from pathlib import Path
from .artwork_r01 import shape,stroke

REVISION='CAR_V02_DRIVER_PEDAL_R01_SOURCE23_NATIVE_PENDING'
SOURCE_SHA256='e2dae0b453dad537dc5bcff0ef87b1f383dec882cb08cb80776433eaa86528f6'
DATA_SHA256='d1cf626b9d3d123aaecfa6355510264430551340f32a8c5e3056ccc7ac8d5ef4'
CANVAS=(540,960)
PALETTE={'ink':'19130F','shoe':'805543','shoe_lit':'845844',
         'shoe_shade':'553825','sole':'71503A','sole_shade':'523827',
         'sock':'535659','sock_lit':'5E6266','sock_shade':'373D40',
         'trouser':'453F3C','trouser_dark':'2E2B2A'}
IDENTITY={'scale':1.,'rotation_degrees':0.,'translation_canvas':[0.,0.],
          'pivot_canvas':[0.,0.]}
_PAIR=re.compile(r'(-?(?:\d+(?:\.\d*)?|\.\d+))\s+(-?(?:\d+(?:\.\d*)?|\.\d+))')
_DATA=None


def _data():
    global _DATA
    if _DATA is None:
        raw=Path(__file__).with_name('V02_DRIVER_PEDAL_TRACKS_R01.json').read_bytes()
        if hashlib.sha256(raw).hexdigest()!=DATA_SHA256:
            raise ValueError('Observed S06 partial-foot exposure data changed')
        data=json.loads(raw)
        if data['source_sha256']!=SOURCE_SHA256 or data['frames']!=list(range(127,150)):
            raise ValueError('Wrong S06 source scope')
        _DATA=data
    return _DATA


def point(p,t):
    px,py=t['pivot_canvas'];tx,ty=t['translation_canvas']
    a=math.radians(t['rotation_degrees']);c,s=math.cos(a),math.sin(a)
    x,y=p[0]-px,p[1]-py
    return [px+t['scale']*(c*x-s*y)+tx,py+t['scale']*(s*x+c*y)+ty]


def _placed(rows,t):
    out=[]
    for row in rows:
        q=deepcopy(row)
        def sub(m):
            p=point((float(m[1]),float(m[2])),t)
            return f'{p[0]:.6f} {p[1]:.6f}'
        q['path']=_PAIR.sub(sub,q['path']);q['outline_width']*=t['scale'];out.append(q)
    return out


def foot127():
    s=shape
    return [
        s('S06 release short trouser cuff','M 431 748 L 446 744 L 466 797 L 486 830 L 466 829 Q 444 813 433 790 Q 425 769 431 748 Z','trouser',1,'trouser',1.),
        s('S06 release cuff underside','M 437 792 Q 446 815 466 823 L 486 830 L 462 831 L 442 822 Z','trouser_dark',2,'trouser'),
        s('S06 release grey sock','M 358 763 Q 393 759 431 748 Q 425 771 433 790 Q 440 811 462 827 L 367 825 L 344 800 Z','sock',3,'sock',1.),
        s('S06 release sock upper light','M 360 764 L 427 750 L 426 755 L 365 770 Z','sock_lit',4,'sock'),
        s('S06 release sock lower shade','M 363 820 L 457 823 L 464 828 L 369 829 L 346 806 Z','sock_shade',4,'sock'),
        s('S06 release loafer sole','M 252 757 L 263 762 L 321 817 L 344 840 L 394 823 L 400 827 L 380 849 Q 368 860 358 865 Q 348 866 335 853 L 320 831 Q 285 807 252 765 Z','sole',6,'shoe',1.1),
        s('S06 release sole heel shade','M 325 833 L 345 847 Q 360 856 382 841 L 397 827 L 381 851 L 359 863 Q 345 863 336 851 Z','sole_shade',7,'shoe'),
        s('S06 release brown loafer upper','M 253 755 L 281 729 L 289 721 L 319 734 L 325 728 L 337 740 L 375 755 Q 386 751 390 758 L 370 764 L 362 791 L 355 797 L 341 795 L 393 824 Q 378 842 359 852 Q 346 850 335 834 L 319 818 Z','shoe',8,'shoe',1.15),
        s('S06 release vamp side shade','M 325 730 L 337 741 L 375 755 Q 365 757 362 769 L 355 794 L 342 794 L 320 776 Z','shoe_shade',9,'shoe'),
        s('S06 release collar flap','M 342 794 Q 346 761 371 755 Q 383 752 389 758 L 370 764 L 362 791 L 355 797 Z','shoe_lit',10,'shoe',.7),
        s('S06 release cap side tone','M 283 729 L 289 722 L 318 735 L 308 746 L 302 743 L 297 749 Z','shoe_shade',9,'shoe'),
        stroke('S06 release diagonal moccasin seam','M 279 732 L 323 776 Q 323 747 337 740',11,'shoe',1.15),
        stroke('S06 release fine toe welt','M 255 763 L 320 825 Q 341 850 357 855 Q 375 850 390 836',11,'shoe',.75),
        s('S06 release heel slit','M 328 811 Q 340 815 345 825 Q 344 828 340 824 Z','ink',12,'shoe'),
        stroke('S06 release sock fold','M 380 809 L 370 816 L 377 820',12,'sock',.7),
        s('S06 release small sock crease','M 385 816 Q 394 813 398 818 Q 400 822 392 823 L 385 819 Z','sock_shade',12,'sock'),
    ]


def foot131():
    s=shape
    return [
        s('S06 press short trouser cuff','M 394 756 L 420 748 L 442 793 L 466 827 L 443 825 Q 419 811 406 791 Q 392 775 394 756 Z','trouser',1,'trouser',1.),
        s('S06 press cuff underside','M 406 793 Q 419 816 442 821 L 466 827 L 435 831 L 413 818 Z','trouser_dark',2,'trouser'),
        s('S06 press grey sock','M 334 765 Q 363 761 394 756 Q 392 775 406 791 Q 419 811 443 825 L 340 825 L 307 797 Z','sock',3,'sock',1.),
        s('S06 press sock upper light','M 337 767 L 392 757 L 390 763 L 338 772 Z','sock_lit',4,'sock'),
        s('S06 press sock lower shade','M 329 820 L 434 825 L 439 831 L 340 831 L 313 808 Z','sock_shade',4,'sock'),
        s('S06 press loafer sole','M 238 773 L 252 778 L 286 820 L 305 844 L 338 827 L 346 828 L 329 848 L 315 855 Q 304 860 295 848 L 280 834 L 267 810 Q 251 795 238 780 Z','sole',6,'shoe',1.1),
        s('S06 press sole heel shade','M 285 833 L 306 849 Q 317 849 336 834 L 343 830 L 330 849 L 313 856 Q 301 855 294 846 Z','sole_shade',7,'shoe'),
        s('S06 press brown loafer upper','M 240 771 L 266 746 L 287 725 L 299 732 L 330 756 L 347 760 L 338 769 L 326 794 L 318 799 L 307 796 L 340 823 Q 327 841 313 849 Q 304 849 293 836 L 279 820 L 266 803 Z','shoe',8,'shoe',1.15),
        s('S06 press vamp side shade','M 299 733 L 330 756 L 339 760 Q 324 765 318 784 L 308 792 L 287 773 Z','shoe_shade',9,'shoe'),
        s('S06 press collar flap','M 308 794 Q 319 760 335 760 L 347 762 L 337 769 L 326 794 L 318 799 Z','shoe_lit',10,'shoe',.7),
        s('S06 press cap side tone','M 269 745 L 287 727 L 297 734 L 281 748 L 276 750 Z','shoe_shade',9,'shoe'),
        stroke('S06 press diagonal moccasin seam','M 265 749 L 289 777 Q 290 746 299 735',11,'shoe',1.15),
        stroke('S06 press fine toe welt','M 241 779 L 268 808 L 283 835 Q 303 854 312 854 Q 326 849 336 838',11,'shoe',.75),
        s('S06 press heel slit','M 280 806 Q 290 811 294 821 Q 291 823 289 818 Z','ink',12,'shoe'),
        stroke('S06 press sock fold','M 340 810 L 329 816 L 337 821',12,'sock',.7),
        s('S06 press small sock crease','M 337 819 Q 351 813 356 818 Q 359 824 353 825 L 341 823 Z','sock_shade',12,'sock'),
    ]


def foot148():
    s=shape
    return [
        s('S06 second press short trouser cuff','M 407 775 L 433 769 L 455 817 L 474 849 L 453 846 Q 428 827 416 806 Q 405 790 407 775 Z','trouser',1,'trouser',1.),
        s('S06 second press cuff underside','M 419 812 Q 431 838 452 844 L 474 849 L 447 855 L 427 840 Z','trouser_dark',2,'trouser'),
        s('S06 second press grey sock','M 350 789 Q 377 785 407 775 Q 405 790 416 806 Q 428 827 453 846 L 447 856 L 350 856 Q 335 842 326 824 L 340 819 Z','sock',3,'sock',1.),
        s('S06 second press sock upper light','M 351 790 L 405 777 L 405 782 L 353 796 Z','sock_lit',4,'sock'),
        s('S06 second press sock lower shade','M 343 846 L 441 849 L 447 856 L 349 856 L 331 838 Z','sock_shade',4,'sock'),
        s('S06 second press loafer sole','M 240 790 L 255 795 L 286 836 L 312 874 L 367 850 L 379 854 L 361 871 Q 335 885 315 886 Q 303 885 289 869 L 273 847 Q 254 825 241 802 Z','sole',6,'shoe',1.1),
        s('S06 second press sole heel shade','M 287 856 L 312 878 Q 336 878 363 864 L 377 855 L 360 873 Q 336 886 315 886 Q 304 884 294 871 Z','sole_shade',7,'shoe'),
        s('S06 second press brown loafer upper','M 242 788 L 276 755 L 284 745 L 307 755 L 312 751 L 328 767 L 341 778 L 360 779 Q 369 775 376 783 L 364 786 L 350 817 L 341 825 L 326 822 L 377 852 Q 349 871 320 878 Q 308 876 297 861 L 280 836 Q 259 815 242 796 Z','shoe',8,'shoe',1.15),
        s('S06 second press vamp side shade','M 312 753 L 340 778 L 357 781 Q 341 787 335 806 L 326 819 L 309 813 L 290 791 Z','shoe_shade',9,'shoe'),
        s('S06 second press collar flap','M 310 814 Q 326 781 345 781 L 362 779 Q 371 777 376 783 L 364 786 L 350 817 L 341 825 L 326 822 Z','shoe_lit',10,'shoe',.7),
        s('S06 second press cap side tone','M 277 754 L 285 747 L 307 757 L 298 767 L 292 768 Z','shoe_shade',9,'shoe'),
        stroke('S06 second press diagonal moccasin seam','M 275 759 L 310 810 Q 310 773 325 766',11,'shoe',1.15),
        stroke('S06 second press fine toe welt','M 244 799 L 279 840 Q 300 873 319 882 Q 348 875 365 865',11,'shoe',.75),
        s('S06 second press heel slit','M 296 836 Q 306 842 309 849 Q 307 852 303 845 Z','ink',12,'shoe'),
        stroke('S06 second press sock fold','M 353 836 L 342 841 L 350 847',12,'sock',.7),
        s('S06 second press small sock crease','M 358 839 Q 366 836 372 841 Q 375 846 368 847 L 360 842 Z','sock_shade',12,'sock'),
    ]


def get_pose_spec(shot_id,frame):
    if shot_id!='V02_S06' or isinstance(frame,bool) or not isinstance(frame,int) or not 127<=frame<=149:
        raise ValueError('S06 partial-foot art is restricted to observed F127–149')
    d=_data();record=d['placements'][str(frame)];ref=record['reference_frame'];t=record['transform']
    factory={127:foot127,131:foot131,148:foot148}[ref]
    rows=_placed(factory(),t);points=d['masters'][str(ref)]['pedal_contact_candidates_canvas']
    return {'factory':lambda:deepcopy(rows),'drawing_id':f'v02_s06_driver_partial_foot_ref{ref}_f{frame}',
        'role':'anime_driver','view':'cropped_pedal_foot_only','partial_view':True,
        'head_pivot':None,'body_pivot':point(d['masters'][str(ref)]['ankle_pivot_canvas'],t),
        'head_landmarks_canvas':{},'eye_centres_canvas':{},'frames':[127,149],'reference_frame':ref,
        'measured_placement':deepcopy(IDENTITY),'source_pose_placement':deepcopy(t),
        'paths_and_markers_already_placed_once':True,'palette':deepcopy(PALETTE),
        'contact_landmarks_canvas':{k:point(v,t) for k,v in points.items()},
        'contact_groups':{k:'shoe' for k in points},'contact_layers':{k:8 for k in points},
        'contact_binding_status':'NATIVE_PEDAL_RAY_FIT_PENDING',
        'source_sha256':SOURCE_SHA256,'source_frame':frame,
        'native_dependencies':['native_pedal_faces','native_steering_column','native_steering_wheel'],
        'support_status':'VISIBLE_FOREFOOT_PRESS_ONLY_NO_HEEL_FLOOR_OR_FULL_LEG_CLAIM',
        'caption':None,'native_visual_pass':False,'native_contact_pass':False,'native_motion_pass':False,
        'warning':'Only the observed loafer, sock and short cuff are authored. Actual native pedal contact and column/wheel occlusion must be tested; no source-pixel mask or invented hidden anatomy.'}
