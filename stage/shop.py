"""Workshop drawings. The old staging supplies support planes and the handles, not artwork."""
from redraw import *
from gesture import front
from mathutils import Vector as V
import json
from pathlib import Path
def jackpot(f):
 # Toe behind the loaded shin. Silhouette of the second foot changes when he settles.
 if f==249:
  p('M137 611 Q126 633 132 674 Q142 710 183 734 L205 699 196 658 277 735 Q313 803 360 821 Q390 825 365 776 L338 695 254 603Z',P,7)
  p('M320 784 Q343 789 356 766 L377 803 Q385 837 360 827Z','e3e1dc',5)
  p('M118 476 Q77 503 84 594 Q89 616 127 599 L161 578 149 632 Q198 673 272 617 L237 547 Q285 542 277 514 L227 446 155 449Z',R,9)
  p('M129 487 L90 558 119 588 167 564 168 626 195 605 179 536Z',L)
  p('M208 458 Q277 467 280 529 L219 542 156 518 175 486 248 506',L,6)
  p('M113 446 L118 482 178 498 221 455 167 433Z',D,4)
  push(151,391,0,.827);soft('calm','teeth');pop()
  p('M113 557 L154 530 184 548 151 589 102 602 Q77 584 113 557Z',L,6)
  p('M135 542 Q143 521 162 501 L155 490 Q151 481 164 481 L184 477 Q202 470 198 484 L184 497 202 495 Q213 501 197 513 L183 527 167 553Z',SK,3.6)
  stroke('M146 520 L173 501 184 497 M162 528 L187 506 M176 531 L198 512 M159 486 L178 488',2.6)
  return
 mid=f==251
 p('M174 745 L146 694 Q133 649 174 630 L227 632 223 716Z',Q,6)
 p('M149 687 L146 647 Q157 617 179 627 L192 653 Q157 656 149 687Z','e8e6e1',4)
 if mid:
  p('M281 683 L310 771 Q348 801 360 773 L343 682Z','e9e9e5',5)
 p('M165 606 Q149 633 174 682 L182 764 Q184 809 217 804 Q248 801 246 764 L244 671 Q275 673 306 698 Q347 725 359 692 Q372 653 322 634 L272 604Z',P,7)
 p('M174 656 L230 684 239 758 229 674 252 665 302 683 267 647Z',Q)
 stroke('M181 751 Q190 737 214 742 M310 692 Q312 681 322 676',2,'4a4645')
 if mid:
  p('M148 469 Q132 484 108 544 Q94 564 109 580 L134 598 Q150 595 163 573 L177 651 Q221 676 280 633 L275 551 293 545 Q376 570 359 505 L338 451 306 461 305 509 262 464 201 452Z',R,9)
  p('M139 572 Q95 595 104 548 L133 446 164 456Z',L,6)
  push(211,404,0,.814);soft('closed','teeth');pop()
  p('M130 463 Q125 424 137 401 L143 380 Q153 370 152 409 L164 383 Q175 377 168 406 L160 432 174 415 Q188 405 175 436 L158 473Z M306 463 L285 429 280 391 Q285 381 293 399 L307 421 300 388 Q308 373 318 408 L338 439 339 453Z',SK,3.5)
  stroke('M141 442 L151 410 M310 420 L292 413 M318 425 L313 406',2.2)
  return
 p('M160 632 L151 530 Q77 544 102 501 L143 419 186 446 167 481 201 468 275 465 306 485 294 426 334 412 Q405 544 346 537 L304 527 306 626 Q259 647 224 654 Q183 665 160 632Z',R,9)
 p('M166 627 L163 502 239 476 284 514 208 536 191 599 232 647 Q183 657 166 627Z M312 517 L337 509 346 451 332 421 303 432Z',L)
 p('M148 527 Q149 505 185 489 L212 466 177 469 126 505Z M235 540 L278 511 249 553Z',D)
 p('M181 459 L202 449 279 459 302 477 245 521 221 496Z',L,4)
 push(230,412,0,-.824,.824)
 if f==253:soft('closed','teeth')
 else:three('calm',{255:'smirk',257:'a',259:'teeth',261:'teeth'}[f])
 pop()
 # The hand at the far temple turns edge-on. The nearer one fans across the forehead.
 p('M298 422 Q307 403 294 381 L286 357 Q288 346 299 358 L309 371 305 355 Q308 345 318 359 Q333 378 339 408 L334 425Z',SK,3.3)
 stroke('M309 371 L324 392 M304 385 L314 401',2)
 p('M99 502 L148 417 186 433 157 506 Q120 553 99 502Z',L,6)
 p('M144 423 Q153 396 171 373 L179 352 Q188 341 191 355 L187 374 202 348 Q213 344 211 357 L198 377 221 356 Q233 350 232 364 L209 388 231 377 Q243 376 238 389 L207 411 Q195 429 176 439Z',SK,3.4)
 stroke('M182 382 L190 368 M192 386 L202 371 M203 393 L213 383',2)
def profile(g=False,mood='set',word='rest'):
 skin=BR if g else SK
 p('M-84 -50 L72 -75 86 -5 114 15 92 23 89 55 68 88 24 103 -55 66 -81 30Z',skin,6.5)
 p('M-78 -21 L-32 -30 -50 46 10 89 -56 65 -76 42Z',BS if g else SH)
 if g:
  p('M-86 10 C-105 -41 -99 -122 -43 -123 Q44 -130 83 -111 Q108 -90 89 -42 L30 -46 4 -52 -25 -16 -29 23Z',H,7)
 else:
  p('M-85 16 L-104 -55 -70 -104 6 -119 80 -78 82 -36 27 -57 12 -43 -12 -38 -13 -9 -26 -10 -25 21Z',CH,8)
  p('M-95 -45 L-61 -79 -32 -64 -50 -7 -83 6Z',H)
 p('M-30 10 Q-51 -14 -58 12 Q-60 36 -39 40',skin,4)
 p('M29 -9 Q48 -18 79 0 L69 3 37 -3Z M36 6 Q58 3 81 14 L69 16 67 22 44 20Z',K,2)
 if word=='rest':stroke('M57 49 Q74 54 89 47' if mood=='set' else 'M38 40 Q63 63 87 46',3.4)
 else:
  push(63,44,.034,.5,.74);mouth(word);pop()
def drawshoe(x,y,d):
 push(x,y,0,d,1)
 p('M-39 -57 L20 -61 Q31 -43 68 -32 Q89 -26 80 -6 Q20 3 -39 -3 Q-48 -24 -39 -57Z','e3e1d8',7)
 stroke('M-39 -16 Q41 -11 78 -19',3,'948e89')
 pop()
def outline(a,b,c,width,fabric,light=False):
 # Continuous outer and inner curves through the bend, no separate joint discs.
 x,y=a;u,v=b;i,j=c
 def normal(a,b):
  t=V(b)-V(a);t.normalize();return V((-t.y,t.x))
 n=normal(a,b);r=normal(b,c)
 def pt(q,w,z):return '%.3f %.3f '%tuple(V(q)+w*z)
 mid=(n+r).normalized()
 A=width;B=width*.85;C=width*.68
 left=pt(a,n,A);right=pt(a,n,-A)
 s='M'+left+'Q'+pt(b,n,B)+pt(b,mid,B*1.12)+'Q'+pt(b,r,B)+pt(c,r,C)+'L'+pt(c,r,-C)+'Q'+pt(b,r,-B)+pt(b,mid,-B*1.12)+'Q'+pt(b,n,-B)+right+'Q'+pt(a,V(a)-V(b),.23)+left+'Z'
 p(s,fabric,8)
 if light:
  p('M'+pt(a,n,A*.8)+'Q'+pt(b,n,B*.92)+pt(b,mid,B*.89)+'L'+pt(c,r,C*.77)+pt(b,mid,B*.13)+'Z',L if fabric==R else '817e7c')
def workbody(f,row,cel):
 J={k:V(v) for k,v in row['joints'].items()}
 label=row['action'];z=m.depth(J['chest']);unit=1/(z*m.unit*520)
 x,y=m.screen(J['pelvis'])
 fronton=label=='broom stroke' and not 268<=f<=278
 back=f in (294,295) or not fronton and label in ['broom stroke','hanging','rake vines','pull hanging vine','fasten ceiling','coat concrete']
 sign=-1 if m.screen(J['head'])[0]<x and not (fronton or back) else 1
 def uv(name):
  u,v=m.screen(J[name]);return (u-x)*sign/unit,(v-y)/unit
 for name in ['pelvis','chest','head','sole0','sole1','elbow0','elbow1','knee0','knee1','palm0','palm1']:cel.mark(J[name])
 if fronton:
  # Camera-side shaft in front of the sweatshirt. The knuckles have their own depth.
  safe=max(m.depth(J['palm0']),m.depth(J['palm1']))+.045
  cel.zones=[(xx,yy,max(z0,safe),rad) for xx,yy,z0,rad in cel.zones]
 else:
  for i in ('0','1'):
   for key in ['palm','wrist']:
    pt=J[key+i];cel.zones.append((*m.screen(pt),m.depth(pt)-.033,0))
 push(x,y,0,unit*sign,unit)
 cx,cy=uv('chest');hx,hy=uv('head')
 def limb(i):
  a=uv('shoulder'+i);b=uv('elbow'+i);w=uv('wrist'+i);h=uv('palm'+i)
  if fronton:
   # Left and right sleeve openings change completely as the stroke reverses.
   side=-1 if i=='0' else 1
   push(cx,cy,0,side,1)
   u=(h[0]-cx)*side;v=h[1]-cy
   if 281<=f<=284:
    if i=='0':
     p(f'M52 6 Q95 -33 132 29 L186 130 Q196 159 177 175 L{u+19} {v+22} {u+1} {v-29} 105 110 54 49',R,8)
     p(f'M77 18 Q99 12 117 37 L170 132 {u+26} {v-6} 135 130Z',L)
    else:
     p(f'M54 6 Q98 -24 124 17 L177 131 Q190 168 152 174 Q119 178 {u-14} {v+24} L{u+14} {v-21} 82 53 56 21',R,8)
     p('M95 11 L130 69 147 136 95 83 110 84Z',L)
   elif v<190:
    p(f'M52 4 Q89 -30 117 18 L167 151 Q183 196 139 199 Q102 198 {u-17} {v+22} L{u-3} {v-30} 90 116 52 49',R,8)
    p(f'M132 158 L{u} {v-24} {u-9} {v+12} 132 186Z',L)
    stroke('M90 116 L119 132',4)
   else:
    p(f'M57 -2 Q100 -36 126 17 L176 155 Q184 195 {u+21} {v-4} L{u-24} {v-19} 99 160 50 57',R,8)
    p(f'M75 15 Q99 -6 114 21 L160 160 {u+9} {v-26} 131 164Z',L)
   pop();return
  if label.startswith('push'):
   a=(cx-17,cy);b=((cx+w[0])*.5-9,(cy+w[1])*.5+30)
  outline(a,b,w,44,R,True)
  # Finger pads close around the shaft, or flatten across the sheet metal.
  push(*h,0,1 if h[0]>w[0] else -1,1)
  if label.startswith('push') or label=='straddle beam':
   p('M-34 -21 Q-14 -30 12 -15 L56 4 Q66 17 51 16 L28 11 43 23 Q47 36 30 32 L-4 19 -31 12Z',SK,5)
   stroke('M11 4 L31 12 M3 9 L33 26',3)
  else:
   p('M-34 -14 Q-27 -34 -17 -30 L-9 -36 5 -33 10 -28 19 -26 Q38 -3 18 18 L3 24 -22 13 -28 17Z',SK,5)
   stroke('M-9 -32 L2 -15 M6 -28 L14 -15 M-20 3 Q-7 -9 13 0',3)
  pop()
 for i in ('1','0'):
  u,v=uv('sole'+i);ank=uv('ankle'+i)
  drawshoe(u,v,1 if not fronton or i=='1' else -1)
  outline(uv('hip'+i),uv('knee'+i),ank,53,P if i=='0' else Q,i=='0')
 if not fronton:limb('1')
 w=95 if fronton or back else 82
 p(f'M{-w} 0 Q{-w+cx*.4} {cy*.48} {cx-w} {cy+21} Q{cx-w} {cy-39} {cx-15} {cy-44} Q{cx+w} {cy-43} {cx+w} {cy+7} L{w} 9 Q14 60 {-w} 19Z',R,9)
 p(f'M{-w+5} 0 Q{-w+cx*.4+12} {cy*.48} {cx-w+5} {cy+21} L{cx-12} {cy-18} Q-30 -72 -26 26Z',L)
 p('M-68 3 L-29 -28 -50 16 18 4 -12 27Z',D)
 push(cx,cy)
 p('M-88 -25 Q-98 -90 -24 -74 L60 -65 79 -26 Q22 12 -12 16Z',L,6)
 if back:p('M-87 -36 Q-3 -9 64 -27 Q44 32 -20 44 Q-69 29 -87 -36Z',R,6)
 else:p('M-46 -64 L-28 -27 3 -13 49 -40 28 -99Z',SK,5)
 pop()
 push(hx,hy)
 if fronton:three('wry','down')
 elif back:
  p('M-78 -23 L78 -26 71 66 Q7 97 -69 69Z',SK,6)
  p('M-83 31 L-98 -54 -50 -103 47 -109 89 -54 79 23 Q-6 12 -83 31Z',CH,8)
 else:profile()
 pop()
 if fronton:limb('1')
 limb('0');pop()
def workshop(k,fr,f):
 rows=json.load(open('stage/data/'+k+'.json'))
 row=next(r for r in rows if r['frame']==fr)
 if k=='S12':
  t=m.scene.name
  if fr in (330,331):
   for ob in m.scene.objects:
    if ob.name.startswith('Astra.%04d.'%fr):ob.location+=V((-.61,.34,0))
  if fr in (294,295,330,331):
   for i,c in enumerate(row['contact']):
    ob=m.scene.objects.get('Anchor.%04d.%s%d'%(fr,row['action'],i))
    if ob:ob.location=c
  text=m.bpy.data.texts.get('Astra.Supports.json')
  if text and fr==263:text.clear();text.write(json.dumps(rows,indent=1))
 if fr<=262:
  knee=V(row['joints']['weight_knee']);c=m.Cel(fr,'Jackpot',m.depth(knee)-.06)
  c.mark(knee);jackpot(f);c.done();return
 c=m.Cel(fr,row['action'],m.depth(V(row['joints']['pelvis'])))
 workbody(fr,row,c);c.done()
 if row['action']=='broom stroke' and not 268<=fr<=278:
  for i,co in enumerate(row['contact']):
   v=V(co);unit=1/(m.depth(v)*m.unit*520)
   hand=m.Cel(fr,'Fingers around ash '+str(i),m.depth(v)-.042)
   push(*m.screen(v),0,unit*(1 if i==0 else -1),unit)
   p('M-31 -19 Q-23 -33 -10 -32 L12 -31 Q24 -27 28 -15 Q34 -10 30 1 L23 15 12 22 -2 26 -15 19 -28 16Z',SK,5)
   stroke('M-15 -22 Q10 -16 16 -4 M-14 -10 L13 6 M-12 2 L6 15',2.9)
   p('M-26 -20 Q-22 -40 4 -36 L16 -28 Q22 -22 12 -17 L-4 -21 -13 -12',SK,3)
   pop();hand.done()
