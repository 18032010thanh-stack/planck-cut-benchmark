"""V2 art_v3 authored 2D Bézier artwork. No old Cartoon/poly geometry is imported.

Migrated from the new V1 R23 drawing after the user's explicit single-V2 scope
override. V1R23 is archived unchanged; continuing changes live only here.

The path coordinates and cubic handles below are authored by observation. They
are editable native Blender curves, never image textures or auto-traced pixels.
Canvas units are a drawing convention (540 x 960), not a loaded source image.
This initial module is a foundation probe, not a completed599-frame animation.
"""
import re
import bpy
from mathutils import Matrix, Vector

CANVAS=(540.0,960.0)
PALETTE={
 'ink':'090604','skin':'DBA58F','skin_lit':'E1B19C','skin_shade':'D79B83',
 'hair':'3B2117','hair_shade':'321B13','hair_lit':'43261B',
 'red':'C9250D','red_lit':'D12B12','red_shade':'B90000','red_deep':'AC0800',
 'white':'F8F8F6','tooth_shade':'E5E7E5','grey':'656565','grey_lit':'777777',
 'green':'4F7D22','green_lit':'6B923A','green_shade':'3C641A','tan':'CE8B48',
 'tan_lit':'D79B67','tan_shade':'BD7A45',
 'shoe':'D6D6D1','shoe_shade':'B7B7B3','friend_hair':'2C160C',
}

def srgb(v):return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4

def material(name):
    key='V2_ART3_'+name
    m=bpy.data.materials.get(key)
    if m:return m
    rgb=tuple(srgb(int(PALETTE[name][i:i+2],16)/255)for i in (0,2,4))
    m=bpy.data.materials.new(key);m.use_nodes=True;m.diffuse_color=(*rgb,1)
    n=m.node_tree.nodes;n.clear();e=n.new('ShaderNodeEmission');e.inputs['Color'].default_value=(*rgb,1)
    e.inputs['Strength'].default_value=1;o=n.new('ShaderNodeOutputMaterial');m.node_tree.links.new(e.outputs[0],o.inputs['Surface'])
    m['authorship']='V2 art_v3 flat drawing palette, manually chosen from observation'
    return m

def parse_path(path):
    """Small absolute M/L/C/Q/Z reader; preserves every authored cubic handle."""
    ts=re.findall(r'[MLCQZ]|[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?',path)
    i=0;nodes=[];closed=False
    while i<len(ts):
        cmd=ts[i];i+=1
        count={'M':2,'L':2,'C':6,'Q':4,'Z':0}[cmd]
        vals=[float(v)for v in ts[i:i+count]];i+=count
        if cmd=='M':
            p=tuple(vals);nodes.append({'p':p,'l':p,'r':p})
        elif cmd=='L':
            p=tuple(vals);nodes[-1]['r']=nodes[-1]['p'];nodes.append({'p':p,'l':p,'r':p})
        elif cmd=='C':
            a=tuple(vals[:2]);b=tuple(vals[2:4]);p=tuple(vals[4:]);nodes[-1]['r']=a
            nodes.append({'p':p,'l':b,'r':p})
        elif cmd=='Q':
            q=Vector(vals[:2]);p=Vector(vals[2:]);old=Vector(nodes[-1]['p'])
            nodes[-1]['r']=tuple(old+(q-old)*2/3);nodes.append({'p':tuple(p),'l':tuple(p+(q-p)*2/3),'r':tuple(p)})
        elif cmd=='Z':closed=True
    if closed and len(nodes)>1 and nodes[-1]['p']==nodes[0]['p']:
        nodes[0]['l']=nodes[-1]['l'];nodes.pop()
    return nodes,closed

class Drawing:
    def __init__(self,scene,name,depth,frame):
        self.scene=scene;self.name=name;self.frame=frame;self.depth=depth;self.layers=[];self.groups={}
        self.collection=bpy.data.collections.new(name);scene.collection.children.link(self.collection)
        self.root=bpy.data.objects.new(name+' CONTROLS',None);self.collection.objects.link(self.root)
        self.root.matrix_world=scene.camera.matrix_world @ Matrix.Translation((0,0,-depth))
        vv=scene.camera.data.view_frame(scene=scene)
        halfheight=max(abs(p.y/p.z)for p in vv)*depth
        self.unit=2*halfheight/CANVAS[1]
        self.root['drawing_method']='Original authored cubic Bézier contours, native layered fill and ink'
        self.root['probe_only']=True;self.root['reference_frame_observed']=frame
        self.root['canvas_units']=list(CANVAS);self.root['world_units_per_canvas_unit']=self.unit

    def group(self,name,pivot):
        if name in self.groups:return self.groups[name]
        ob=bpy.data.objects.new(self.name+' '+name,None);self.collection.objects.link(ob);ob.parent=self.root
        ob.location=((pivot[0]-CANVAS[0]/2)*self.unit,(CANVAS[1]/2-pivot[1])*self.unit,0)
        ob['drawing_pivot']=list(pivot);ob['purpose']='Editable artwork and animation anchor'
        self.groups[name]=ob;return ob

    def shape(self,name,path,color,layer,group='body',pivot=(270,620),outline=0,stroke=False):
        nodes,closed=parse_path(path);parent=self.group(group,pivot)
        # A remapped drawing can add a new mouth/hand to an existing group.
        # Coordinates must use that group's actual retained pivot, not the
        # caller's new suggested pivot; otherwise the part jumps off the face.
        pivot=tuple(parent['drawing_pivot'])
        if not stroke and not closed:raise ValueError('Filled shape must be closed: '+name)
        def create(suffix,ma,ink=False):
            curve=bpy.data.curves.new(self.name+' '+name+suffix,'CURVE')
            curve.dimensions='3D' if ink else '2D';curve.resolution_u=16;curve.render_resolution_u=24
            if ink:curve.bevel_depth=outline*self.unit/2;curve.bevel_resolution=3;curve.use_fill_caps=True
            else:curve.fill_mode='BOTH'
            sp=curve.splines.new('BEZIER');sp.bezier_points.add(len(nodes)-1);sp.use_cyclic_u=closed
            for pt,row in zip(sp.bezier_points,nodes):
                def co(p):return ((p[0]-pivot[0])*self.unit,-(p[1]-pivot[1])*self.unit,0)
                pt.co=co(row['p']);pt.handle_left_type='FREE';pt.handle_right_type='FREE'
                pt.handle_left=co(row['l']);pt.handle_right=co(row['r'])
            ob=bpy.data.objects.new(self.name+' '+name+suffix,curve);self.collection.objects.link(ob);ob.parent=parent
            ob.location.z=layer*.00025+(.00005 if ink else 0)
            # Flatten stroke thickness in depth so later fills occlude it cleanly.
            if ink:ob.scale.z=.003
            curve.materials.append(material(ma))
            for flag in ['visible_shadow','visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter']:
                if hasattr(ob,flag):setattr(ob,flag,False)
            ob['authored_curve']=True;ob['drawing_layer']=layer;ob['source_path']=path;ob['shape_label']=name
            ob['shape_role']='ink stroke' if ink else 'flat authored fill'
            self.layers.append(ob);return ob
        fill=None
        if not stroke:fill=create(' fill',color)
        if outline>0:create(' ink','ink',True)
        return fill

    def stroke(self,name,path,layer,width=2,group='body',pivot=(270,620)):
        return self.shape(name,path,'ink',layer,group,pivot,width,True)

def hero_cross24(scene,depth=3.15):
    """Three-quarter, eyes closed, relaxed grin, hands gripping crossed arms."""
    d=Drawing(scene,'V2 ART3 HERO CROSS',depth,24)
    body=('torso',(300,665));head=('head',(302,563));hood=('hood',(291,602));arms=('crossed arms',(307,657))
    def s(name,path,color,layer,where=body,ink=0):return d.shape(name,path,color,layer,*where,outline=ink)
    def line(name,path,layer,width=2,where=head):return d.stroke(name,path,layer,width,*where)

    # Torso is one long fabric contour, with a deliberate broad shoulder turn.
    s('continuous hoodie torso','M 236 578 C 215 581 194 595 188 617 C 180 667 186 730 188 784 L 186 993 L 410 993 C 413 912 413 844 418 786 L 435 696 C 444 657 433 620 412 602 C 393 588 374 583 348 580 Z','red',1,ink=7)
    s('torso side shade','M 385 735 C 386 790 387 879 385 993 L 411 993 L 416 787 L 424 741 Z','red_shade',2)
    s('neck','M 268 547 L 351 549 L 348 582 C 329 591 309 601 287 605 C 278 600 270 593 267 586 Z','skin',3,('neck',(302,562)),4)
    s('neck warm light','M 271 550 L 324 552 L 320 592 L 286 603 L 270 588 Z','skin_lit',4,('neck',(302,562)))

    # Far arm and its visible gripping thumb are behind the near forearm.
    s('far crossed sleeve','M 220 604 C 199 605 178 623 158 637 L 103 674 C 77 692 67 708 74 734 C 79 751 93 762 111 757 L 280 712 L 365 670 C 378 662 377 643 365 634 C 350 621 327 623 305 632 L 164 686 L 213 648 C 230 632 238 617 220 604 Z','red',6,arms,7)
    s('far sleeve reflected red','M 77 730 C 86 747 98 745 118 739 L 265 694 L 291 709 L 111 755 C 92 761 80 747 77 730 Z','red_shade',7,arms)
    s('far gripping thumb','M 187 627 C 173 628 163 634 165 649 C 166 657 173 659 180 655 L 198 641 Z','skin',8,arms,3)
    s('hood left fold','M 236 570 C 244 566 253 570 268 568 L 267 587 C 273 594 280 600 287 603 L 287 618 L 263 624 L 232 614 Z','red',9,hood,4)
    s('hood rear roll','M 288 601 C 310 594 331 584 350 578 L 350 563 C 370 561 382 568 392 571 C 408 570 414 577 410 587 C 392 582 377 593 362 602 L 333 617 L 304 631 L 289 618 L 296 612 Z','red',10,hood,5)
    s('hood crease shadow','M 355 580 C 370 577 381 578 391 584 C 374 590 359 602 341 612 L 313 625 L 299 617 C 322 609 342 594 355 580 Z','red_shade',11,hood)
    line('hood inner seam','M 303 630 C 325 623 350 610 371 598',12,2,hood)

    # A single designed hand silhouette with finger separation, not stacked boxes.
    s('near hand gripping opposite biceps','M 291 632 C 302 625 315 625 328 631 C 341 632 353 640 363 650 C 366 653 364 659 360 660 L 347 652 C 353 658 360 663 359 668 C 356 673 351 670 345 666 L 330 655 C 338 665 345 672 341 676 C 337 680 331 673 325 669 L 311 657 C 319 667 324 673 320 676 C 315 679 309 671 303 667 L 288 649 C 283 642 285 636 291 632 Z','skin',13,arms,3)
    line('grip index fold','M 316 637 C 327 640 337 645 347 652',14,1.5,arms)
    line('grip middle fold','M 309 643 C 318 647 325 651 330 655',14,1.3,arms)
    s('continuous near sleeve and forearm','M 224 616 C 207 609 194 617 187 631 C 178 648 181 672 198 683 L 438 802 C 456 811 467 803 472 783 C 483 752 482 716 471 681 C 464 652 451 628 437 613 C 429 605 418 601 407 602 C 394 603 380 617 371 636 L 402 678 C 348 654 288 630 224 616 Z','red',15,arms,7)
    s('near sleeve long shadow','M 191 672 C 221 691 398 779 438 789 C 453 797 464 792 472 780 L 467 800 C 462 814 452 814 438 808 L 210 696 Z','red_shade',16,arms)
    line('shoulder fabric crease','M 410 632 C 405 642 401 650 397 658',17,1.25,arms)
    # Ink is applied after its clipped-looking flat shade, preserving the silhouette.
    line('near sleeve final outer ink','M 224 616 C 207 609 194 617 187 631 C 178 648 181 672 198 683 L 438 802 C 456 811 467 803 472 783 C 483 752 482 716 471 681 C 464 652 451 628 437 613 C 429 605 418 601 407 602 C 394 603 380 617 371 636 L 402 678 C 348 654 288 630 224 616 Z',18,7,arms)

    # Ear, continuous cheek/jaw and deliberately angular hair are separate designs.
    s('right ear','M 397 472 C 406 470 414 476 414 486 C 413 498 408 510 401 514 L 389 514 Z','skin',20,head,4)
    s('face three-quarter contour','M 237 389 C 252 386 270 386 285 386 L 307 396 L 334 388 L 395 400 L 395 438 L 402 444 L 397 477 C 395 497 391 519 386 538 C 356 553 325 567 287 570 C 266 567 244 553 227 525 C 225 507 227 485 228 467 L 231 417 Z','skin',21,head,5.5)
    s('soft face light shape','M 239 393 C 255 388 268 390 285 390 L 304 400 L 300 487 C 284 489 280 500 282 512 C 287 529 309 532 321 532 L 311 560 C 299 564 289 567 279 563 C 258 557 241 542 230 524 L 231 467 Z','skin_lit',22,head)
    s('right cheek warmth','M 332 487 C 348 484 371 492 382 503 L 378 525 C 367 535 351 542 338 547 C 350 534 360 519 355 509 C 349 503 340 498 332 497 Z','skin_shade',23,head)
    s('brow warm plane','M 330 425 C 350 424 369 431 380 441 C 372 451 350 447 336 438 Z','skin_shade',23,head)
    s('hair silhouette','M 230 368 L 270 312 C 302 309 347 311 379 313 L 425 373 L 403 470 L 398 465 L 402 443 L 395 439 L 396 401 C 377 395 356 392 334 388 L 308 396 L 285 386 C 267 387 248 386 237 392 L 230 427 Z','hair',24,head,5.5)
    s('hair side plane','M 380 316 L 423 374 L 402 465 L 402 443 L 396 439 L 396 401 L 381 396 Z','hair_shade',25,head)

    # Brows and shut eyelids are authored filled strokes with tapered tips.
    s('relaxed left brow','M 233 439 C 246 418 261 412 279 415 C 284 417 282 423 278 423 C 258 421 248 427 233 439 Z','ink',27,head)
    s('relaxed right brow','M 328 419 C 350 417 371 428 385 448 C 371 438 354 430 330 427 C 324 426 324 421 328 419 Z','ink',27,head)
    s('closed left eyelid','M 241 454 C 241 467 267 465 284 452 C 287 451 285 456 283 459 C 275 471 257 474 246 468 C 241 465 240 460 241 454 Z','ink',28,head)
    s('closed right eyelid','M 318 456 C 336 472 362 477 378 466 C 378 477 370 480 358 479 C 338 478 325 470 318 460 C 316 456 317 454 318 456 Z','ink',28,head)
    s('nose bridge warm wash','M 303 450 C 299 466 292 478 288 484 C 292 488 301 489 312 488 L 313 495 C 300 497 289 494 283 489 C 285 481 293 466 296 455 Z','skin_shade',29,head)
    line('nose fine bridge','M 293 461 C 291 471 287 475 285 480',30,.65,head)
    s('nose smiling base','M 277 494 C 285 497 295 499 304 496 C 298 504 287 504 277 494 Z','ink',30,head)

    s('rounded grin opening','M 259 500 C 272 501 281 507 297 506 C 317 505 334 505 341 510 C 347 514 346 523 340 528 C 324 538 283 534 266 528 C 251 525 249 514 253 505 C 254 502 256 500 259 500 Z','ink',31,head)
    s('upper teeth drawing','M 260 504 C 275 507 284 511 298 510 C 316 509 331 509 337 512 C 340 516 339 519 336 522 C 319 526 287 525 265 520 C 260 516 258 509 260 504 Z','white',32,head)
    s('lower teeth drawing','M 262 522 C 281 528 316 529 334 525 C 327 531 291 531 274 527 C 267 526 263 524 262 522 Z','white',32,head)
    line('smile tooth separation','M 266 519 C 285 525 319 526 336 522',33,.5,head)
    d.root['design_states']='Three-quarter head; closed-lid dismissive grin; broad crossed forearms; biceps grip'
    d.root['authored_layer_count']=len(d.layers)
    return d

def hero_grimace194(scene,depth=3.15):
    """Actual front-facing grimace, rounded garment and downward hanging hands."""
    d=Drawing(scene,'V2 ART3 HERO GRIMACE',depth,194)
    body=('torso',(273,724));head=('head',(275,579));hood=('hood',(276,602))
    left=('left arm',(153,594));right=('right arm',(385,599))
    def s(name,path,color,layer,where=body,ink=0):return d.shape(name,path,color,layer,*where,outline=ink)
    def line(name,path,layer,width=2,where=head):return d.stroke(name,path,layer,width,*where)
    s('left relaxed sleeve','M 145 558 C 133 562 126 582 117 608 L 31 852 C 23 868 25 879 32 884 L 108 913 C 120 894 127 864 134 833 L 170 678 L 184 612 C 188 587 165 561 145 558 Z','red_shade',1,left,7)
    s('left sleeve designed light','M 145 574 C 133 594 129 625 119 658 L 44 858 C 63 856 72 858 85 866 L 124 714 L 142 673 L 158 651 L 156 625 Z','red',2,left)
    s('right relaxed sleeve','M 371 551 C 392 554 409 569 417 589 C 437 649 456 773 476 878 L 483 924 C 473 935 462 936 450 932 L 384 918 C 378 899 376 865 371 833 L 361 688 L 343 607 C 340 576 354 557 371 551 Z','red_shade',3,right,7)
    s('right sleeve designed light','M 408 720 C 421 747 433 822 440 868 L 449 912 L 386 914 C 384 879 382 819 384 784 C 386 759 395 730 408 720 Z','red',4,right)
    s('continuous front hoodie','M 181 544 C 166 548 151 557 145 578 C 149 614 162 645 168 677 L 171 874 C 171 928 189 947 223 954 C 263 966 312 959 338 941 C 352 929 357 909 358 881 L 367 680 C 375 643 391 610 408 581 C 402 562 384 553 371 548 L 351 532 Z','red_shade',5,body,6.5)
    s('torso broad red light','M 178 550 C 154 557 145 576 145 601 C 151 631 166 648 172 677 L 176 860 C 181 893 198 927 235 949 C 232 929 236 909 232 886 C 208 882 210 858 216 848 C 215 825 196 811 196 788 C 185 765 183 744 187 719 C 190 694 205 675 206 653 C 191 627 192 586 178 550 Z','red',6)
    s('hood throat opening','M 203 539 L 274 575 L 345 536 L 320 610 L 275 636 L 241 609 Z','ink',7,hood)
    s('left hood folded fabric','M 181 524 C 175 545 176 582 193 607 C 213 632 236 649 267 657 L 260 612 C 245 600 226 581 208 562 Z','red',8,hood,3)
    s('left hood fold shade','M 184 529 C 188 554 206 578 223 592 L 244 606 L 233 616 L 228 638 C 242 649 255 655 267 657 L 260 612 L 208 562 Z','red_shade',9,hood)
    s('right hood folded fabric','M 373 522 C 378 548 368 577 351 603 C 333 626 308 648 277 657 L 268 637 L 275 607 C 296 587 324 567 350 540 Z','red_shade',10,hood,3)
    s('right hood red light','M 346 542 C 338 554 323 565 312 574 L 320 578 L 334 585 C 314 599 291 623 279 650 L 270 639 L 277 609 C 295 591 322 572 346 542 Z','red',11,hood)

    s('left hanging hand','M 49 862 C 67 856 86 861 99 871 C 112 881 117 896 116 912 L 111 948 L 94 951 L 90 924 C 87 923 85 944 81 961 L 75 987 L 10 995 C 1 989 0 978 5 963 L 18 931 L 30 904 C 36 886 39 869 49 862 Z','skin',12,left,5)
    s('left hand warm shade','M 68 864 C 68 881 72 900 78 912 L 77 946 L 70 979 L 75 987 L 81 961 L 90 924 L 94 951 L 110 947 L 114 911 C 116 884 93 867 68 864 Z','skin_shade',13,left)
    line('left hand finger one','M 42 920 C 32 945 28 963 25 981',14,1.5,left)
    line('left hand finger two','M 55 924 C 49 946 43 967 42 988',14,1.3,left)
    line('left hand finger three','M 68 927 C 63 949 59 970 58 989',14,1.2,left)
    s('right hanging hand','M 405 908 C 421 901 442 905 455 916 C 466 929 474 947 480 961 L 492 992 L 379 993 L 383 957 C 386 937 393 917 405 908 Z','skin',15,right,5)
    s('right hand light','M 405 911 C 399 929 396 949 400 963 L 414 989 L 381 989 L 384 956 C 389 935 394 918 405 911 Z','skin_lit',16,right)

    s('left ear small rim','M 172 430 C 164 429 164 440 166 451 L 178 469 Z','skin_shade',19,head,4)
    s('right ear','M 379 433 C 387 431 390 438 388 447 C 386 458 383 469 375 471 Z','skin',19,head,4)
    s('front face continuous contour','M 177 351 L 243 348 L 275 362 L 302 348 L 377 354 L 381 416 C 379 460 374 496 366 527 C 345 552 315 575 278 584 C 250 583 215 563 186 532 C 179 513 176 478 173 448 L 170 405 Z','skin',20,head,6)
    s('front face light plane','M 177 354 L 242 352 L 273 366 L 271 481 C 268 494 257 496 248 492 C 244 503 250 514 267 519 L 269 581 C 242 576 213 558 188 531 C 181 505 177 472 176 445 L 173 404 Z','skin_lit',21,head)
    s('left brow warm patch','M 181 407 C 197 401 216 398 239 399 C 248 401 252 407 247 414 C 239 426 220 428 203 421 Z','skin_shade',22,head)
    s('left cheek pressure shade','M 191 469 C 195 460 202 465 201 475 L 198 509 C 198 524 204 536 212 543 C 200 539 192 529 190 517 Z','skin_shade',22,head)
    s('front hair designed silhouette','M 155 316 L 203 240 C 245 236 309 237 351 241 L 399 315 L 385 405 L 379 404 L 377 354 C 352 348 328 348 302 348 L 275 362 L 243 348 C 220 350 196 350 177 355 L 171 404 L 166 395 Z','hair',23,head,6)
    s('hair angular right plane','M 305 245 L 351 244 L 397 316 L 384 402 L 379 402 L 377 354 C 349 348 326 348 303 349 L 276 360 L 272 303 Z','hair_shade',24,head)
    s('squeezed left brow and eye','M 179 423 L 192 409 C 210 421 234 431 248 435 L 252 429 C 255 425 258 427 257 432 L 251 453 C 231 443 214 439 201 442 L 190 447 C 186 439 193 433 202 431 C 192 426 185 422 179 423 Z','ink',26,head)
    s('squeezed right brow and eye','M 292 431 C 289 426 287 429 289 435 L 295 454 C 314 443 336 439 350 444 L 361 449 C 364 441 356 434 345 431 L 359 421 L 373 425 L 358 409 C 339 421 315 431 299 435 Z','ink',26,head)
    s('grimace nose smiling base','M 253 500 C 265 508 277 509 290 501 C 278 515 264 514 253 500 Z','ink',27,head)
    s('grimace mouth opening','M 222 495 C 234 491 255 513 275 515 C 293 516 312 499 323 496 C 336 491 339 514 332 531 C 329 545 312 542 276 543 L 238 544 C 217 545 211 533 213 516 C 214 503 217 497 222 495 Z','ink',28,head)
    s('grimace white teeth','M 227 499 C 240 503 257 518 275 519 C 294 520 312 506 322 501 C 326 511 322 519 316 524 C 320 525 324 521 325 519 C 325 531 321 538 315 539 C 288 536 256 539 236 539 C 230 535 228 529 228 522 L 239 527 C 230 522 224 512 227 499 Z','white',29,head)
    s('lower lip tension','M 254 552 C 265 548 278 548 289 552 C 277 551 267 552 254 552 Z','ink',30,head)
    d.root['design_states']='Front grimace; authored brow/eyelid pinches and tooth opening; relaxed downward arms and hands'
    d.root['expression_timing_note']='Source grimace starts185;186–195grimace;196–199worried/downturned half-closed expression requires its own authored state.'
    d.root['authored_layer_count']=len(d.layers)
    return d

def hero_profile588(scene,depth):
    """Right-facing drawing, hand cocked beside hair, bent near knee."""
    d=Drawing(scene,'V2 ART3 HERO PROFILE',depth,588)
    body=('torso',(164,493));head=('profile head',(163,441));leg=('legs',(165,555))
    near=('near raised arm',(151,473));far=('far lowered arm',(184,481))
    def s(name,path,color,layer,where=body,ink=0):return d.shape(name,path,color,layer,*where,outline=ink)
    def line(name,path,layer,width=1,where=head):return d.stroke(name,path,layer,width,*where)

    # The source bench hides the lower red legs. Their continuation is explicit
    # design extrapolation, not a claim of observed source pixels under the bench.
    s('far trouser leg','M 145 550 L 177 553 C 176 578 172 609 172 632 L 171 673 L 141 674 L 142 618 Z','grey',1,leg,2.7)
    s('far trouser light','M 149 554 L 160 555 L 158 619 L 154 673 L 143 673 L 145 612 Z','grey_lit',2,leg)
    s('bent near trouser leg','M 174 552 C 188 560 205 574 214 585 C 221 595 220 617 220 627 L 224 663 L 214 677 L 193 674 L 193 634 L 185 611 L 173 599 Z','grey',3,leg,2.7)
    s('bent knee light','M 177 558 C 191 569 207 580 212 590 C 216 600 214 615 215 626 L 217 658 L 211 665 L 205 634 L 199 605 C 192 590 183 583 176 579 Z','grey_lit',4,leg)
    s('far white shoe inferred behind bench','M 143 669 L 171 670 L 173 681 C 165 688 146 691 136 686 L 135 679 Z','shoe',5,leg,2.5)
    s('near white shoe inferred behind bench','M 195 668 L 217 670 L 223 680 C 217 687 199 688 189 683 L 190 676 Z','shoe',5,leg,2.5)

    s('profile neck joined to hoodie','M 151 431 L 174 440 L 174 455 L 151 449 Z','skin',6,('neck',(162,443)),2)
    s('far sleeve relaxed diagonal','M 182 464 C 195 483 211 499 232 516 L 228 527 C 214 522 199 511 184 500 L 177 482 Z','red_shade',7,far,2.5)
    s('far sleeve light strip','M 187 478 C 199 491 213 504 229 517 L 226 521 C 211 512 197 501 185 490 Z','red',8,far)
    s('far open hand','M 230 520 C 235 523 239 525 242 529 L 245 534 C 246 537 243 538 241 535 L 235 531 L 242 538 C 243 541 241 542 239 539 L 233 534 L 239 541 C 239 543 236 544 234 541 L 229 533 C 226 529 226 524 230 520 Z','skin',9,far,1.25)
    s('curved profile torso','M 143 442 C 153 437 167 440 178 447 C 186 454 191 466 192 483 C 195 507 190 534 186 555 L 145 551 C 142 528 142 502 142 479 L 136 458 Z','red_shade',10,body,2.8)
    s('profile torso red light','M 145 449 C 155 445 167 448 174 455 C 179 471 179 488 179 506 L 173 550 L 145 548 C 142 521 143 491 143 475 Z','red',11,body)
    s('hood profile folded roll','M 146 438 C 155 436 168 442 176 448 L 180 461 C 168 454 156 449 145 449 L 139 450 L 136 442 Z','red',12,('hood',(156,448)),2.2)
    s('hood inner shade','M 148 441 C 157 441 168 446 176 451 L 179 459 C 170 455 157 450 146 450 Z','red_shade',13,('hood',(156,448)))

    # Forearm is a bent continuous sleeve with a deliberately rounded elbow turn.
    s('wind-up bent sleeve','M 121 424 L 140 423 C 140 438 141 452 143 460 C 146 465 152 468 158 469 L 160 487 C 146 488 130 483 122 477 C 119 464 119 442 121 424 Z','red',14,near,2.6)
    s('wind-up sleeve shadow','M 122 426 L 128 425 L 128 462 C 128 473 141 477 156 478 L 159 486 C 144 487 130 482 123 476 Z','red_shade',15,near)
    line('wind-up final ink','M 121 424 L 140 423 C 140 438 141 452 143 460 C 146 465 152 468 158 469 L 160 487 C 146 488 130 483 122 477 C 119 464 119 442 121 424 Z',16,2.6,near)
    s('hand cocked by own head','M 124 424 L 123 414 C 122 411 124 407 127 405 L 130 400 C 131 398 133 399 132 402 L 128 409 L 134 403 C 137 400 139 401 137 404 L 132 412 C 138 408 141 408 141 411 C 139 415 135 419 134 421 L 136 424 Z','skin',30,near,1.5)
    line('raised finger fold','M 128 409 L 126 414',31,.65,near)

    s('profile face silhouette','M 141 410 C 149 404 159 403 171 404 L 184 401 L 190 405 L 190 416 L 199 427 L 193 430 L 191 442 C 183 446 174 444 162 438 L 145 432 L 138 424 Z','skin',20,head,2.2)
    s('jaw side light','M 145 416 C 154 412 162 414 168 420 L 174 434 L 189 442 C 180 445 170 439 161 435 L 146 430 Z','skin_lit',21,head)
    s('profile hair deliberately shaped','M 126 399 L 141 379 C 153 378 172 378 181 381 L 191 392 L 191 407 L 177 401 L 174 412 L 142 411 L 135 424 L 125 420 Z','hair',22,head,2.5)
    s('hair side plane','M 175 380 L 181 382 L 190 393 L 190 405 L 177 401 L 174 410 L 167 411 L 169 395 Z','hair_shade',23,head)
    s('profile ear','M 151 414 C 146 413 145 418 148 423 L 154 427 L 156 425 C 152 422 151 418 153 416 Z','skin',24,head)
    line('ear inner contour','M 153 415 C 147 413 147 421 152 424',25,.9,head)
    s('profile lowered brow','M 175 410 C 182 411 187 413 190 415 L 189 417 C 183 414 178 413 175 413 Z','ink',26,head)
    s('profile half-closed eye','M 178 416 C 182 416 186 417 188 418 C 186 423 181 422 179 420 Z','ink',27,head)
    line('profile confident mouth','M 186 433 C 190 435 193 435 195 434',28,1.2,head)
    d.root['design_states']='Right profile, relaxed half-closed eye, cocked palm beside hair, bent knee'
    d.root['hidden_leg_note']='Below the source bench, red lower legs/shoes are authored continuity extrapolation; not observable source evidence.'
    d.root['palm_anchor_canvas']=[130,414]
    d.root['authored_layer_count']=len(d.layers)
    return d

def friend_profile588(scene,depth):
    """Left-facing green friend, near arm relaxed, far palm extended in wind-up."""
    d=Drawing(scene,'V2 ART3 FRIEND PROFILE',depth,588)
    body=('torso',(387,500));head=('profile head',(392,438));leg=('legs',(381,558))
    far=('far raised arm',(370,447));near=('near relaxed arm',(403,475));hood=('polo collar',(387,448))
    def s(name,path,color,layer,where=body,ink=0):return d.shape(name,path,color,layer,*where,outline=ink)
    def line(name,path,layer,width=1,where=head):return d.stroke(name,path,layer,width,*where)

    s('far trouser leg','M 385 554 L 405 555 C 398 593 398 622 402 653 L 409 670 L 406 691 L 382 691 L 378 651 C 378 618 377 589 385 554 Z','grey',1,leg,2.7)
    s('far shoe','M 382 677 L 406 679 L 404 695 C 400 700 388 699 382 696 Z','shoe',2,leg,2.6)
    s('near trouser leg with soft knee','M 361 554 L 396 555 C 383 594 374 622 379 651 L 382 680 C 370 691 349 688 335 679 L 335 664 C 344 653 343 637 347 613 C 352 593 359 571 361 554 Z','grey',3,leg,2.8)
    s('near knee and shin light','M 369 562 L 389 558 C 380 588 370 619 369 638 C 367 651 373 662 375 669 L 348 671 C 344 667 350 656 351 649 C 353 619 363 584 369 562 Z','grey_lit',4,leg)
    s('near broad white sneaker','M 337 680 C 349 683 361 689 378 689 L 379 706 C 361 716 340 720 324 712 L 323 704 C 323 692 329 687 337 680 Z','shoe',5,leg,3)
    s('sneaker upper highlight','M 337 685 C 350 690 361 693 375 692 L 375 702 C 362 709 344 712 327 708 L 327 700 C 329 693 332 689 337 685 Z','white',6,leg)

    s('neck continuous skin bridge','M 379 434 L 403 434 L 401 451 L 381 452 Z','tan',7,('neck',(390,441)),1.8)
    s('extended far arm and hand','M 363 443 L 355 431 L 351 419 C 349 413 345 411 340 409 L 328 406 C 325 405 324 403 326 402 C 332 399 341 402 348 404 C 353 407 356 410 357 414 L 370 435 Z','tan',8,far,1.8)
    line('far finger contour one','M 328 403 C 333 402 337 403 341 404',9,.7,far)
    line('far finger contour two','M 328 406 L 338 407',9,.6,far)
    s('green continuous torso','M 381 444 C 394 437 410 439 415 451 C 416 478 412 521 405 555 C 390 558 375 558 361 555 C 358 536 359 502 360 479 C 359 457 367 450 381 444 Z','green',10,body,2.6)
    s('green side light','M 380 450 C 370 454 366 464 365 482 L 365 550 C 375 554 385 555 394 553 C 393 523 394 490 399 461 L 400 447 Z','green_lit',11,body)
    s('green right side shade','M 410 448 C 415 459 413 482 411 500 L 404 554 L 394 555 C 396 530 398 499 397 478 Z','green_shade',12,body)
    s('near polo short sleeve','M 399 449 C 411 450 417 462 415 473 L 410 485 C 401 488 390 482 385 477 L 382 463 Z','green',13,near,2.5)
    s('relaxed forearm and curved fingers','M 409 476 C 415 482 411 488 402 491 L 369 495 C 361 498 355 502 351 506 L 349 518 C 349 521 346 522 344 520 L 343 509 L 343 521 C 340 523 339 519 340 516 L 340 507 C 343 495 355 488 367 483 L 395 477 Z','tan',14,near,1.7)
    line('relaxed finger division','M 346 506 C 345 511 345 516 346 520',15,.6,near)
    s('polo collar curved outer','M 382 440 C 392 437 405 437 411 441 L 410 450 L 396 449 L 387 459 L 380 452 L 369 458 L 361 446 C 368 442 375 440 382 440 Z','green',16,hood,2)
    s('collar underside','M 382 444 L 380 451 L 387 457 L 394 449 L 401 443 L 391 443 L 385 451 Z','green_shade',17,hood)

    s('friend profile face silhouette','M 370 396 C 386 392 406 401 424 408 L 425 420 C 422 431 413 436 402 439 L 372 441 C 366 439 364 435 365 429 L 360 423 L 364 418 L 364 406 Z','tan',20,head,2.2)
    s('friend dark swept hair','M 371 398 C 367 384 372 373 381 372 C 398 370 419 374 428 381 C 435 388 433 400 428 411 L 425 418 L 408 413 C 398 410 391 406 386 402 Z','friend_hair',21,head,2.6)
    s('friend profile ear','M 409 416 C 417 414 419 420 413 427 L 406 428 L 407 426 L 412 425 C 415 420 413 418 409 418 Z','tan',22,head)
    line('friend ear inner contour','M 409 417 C 418 414 417 423 412 426 L 407 427',23,1,head)
    s('friend profile brow','M 370 406 C 376 405 382 408 385 410 L 384 412 C 377 409 372 409 369 409 Z','ink',24,head)
    s('friend calm eye','M 369 414 C 374 412 380 414 383 416 C 378 420 372 419 369 417 Z','ink',25,head)
    line('friend profile mouth','M 365 428 C 369 431 373 430 376 428',26,1.2,head)
    d.root['design_states']='Left profile, connected neck, short polo sleeve, curved fingers, far palm extended before impact'
    d.root['palm_anchor_canvas']=[334,404]
    d.root['authored_layer_count']=len(d.layers)
    return d

