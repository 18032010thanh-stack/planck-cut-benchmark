from redraw import *
from shop import profile
from gesture import front
import json
from mathutils import Vector as V
def host():
 # Left shoulder persists under the relaxed hood, hand tucked inside the near hem.
 p('M-108 407 L86 434 Q112 503 81 667 L70 869 -16 865 -19 552 -71 863 -149 845 -133 591Z',P,9)
 p('M-117 508 L-72 471 41 488 -10 558 -28 514 -65 561Z',Q)
 p('M-137 410 L-116 427 -99 416 -98 374 -151 376Z',SK,4)
 p('M-163 392 Q-185 270 -158 117 L-99 96 -52 80 86 55 132 98 163 111 Q191 194 182 323 L162 493 Q138 514 102 465 Q8 468 -105 413 L-113 373Z',L,10)
 p('M-149 132 Q-137 176 -126 201 L-108 313 -101 399 17 454 113 457 105 189 144 141 176 212 162 489 Q116 484 115 428 L118 242 103 399 -65 364 -108 232Z',R)
 p('M93 456 L87 469 59 469 54 450 81 445 81 425 100 421 117 461Z',SK,4.6)
 p('M-104 119 Q-69 174 -27 170 Q50 143 98 92 L121 76 79 51 29 70Z',R,4)
 p('M-67 87 L-42 113 -10 127 51 90 51 65Z',SK,4)
 p('M-67 92 Q-76 139 -36 162 L-13 170 -18 124Z M89 164 L102 212 88 379 72 415 78 248Z',D)
 stroke('M100 439 Q109 474 135 491 M-115 375 L-117 335',5)
 push(-13,-3,0,1.092);three('calm','smirk');pop()
def guest(f):
 # The question moves from hip to palm to both forearms. The shoulder contour changes as a unit.
 broad=f>=389
 talk={367:'rest',369:'o',371:'teeth',375:'rest',377:'o',380:'a',383:'teeth',387:'o',389:'teeth',392:'rest',395:'teeth',398:'o',402:'a',405:'teeth',409:'rest',412:'rest'}[f]
 p('M-94 427 L66 395 Q126 530 107 633 L115 856 27 859 8 572 -27 860 -107 866Z',P,9)
 p('M-82 462 L72 436 75 487 20 515 6 562 -41 536Z',Q)
 if broad:
  p('M36 162 L115 183 194 155 Q215 144 220 120 L231 101 Q246 99 239 127 L263 108 282 103 Q296 112 281 128 L277 147 Q269 165 239 175 L212 176 104 226 48 210Z',BR,5.5)
  stroke('M239 129 L262 122 284 104 M258 135 L285 116 M264 147 L280 134',2.7)
 else:
  p('M79 201 Q92 315 97 370 L82 408 99 413 Q115 402 112 372 L106 235Z',BR,5)
 p('M-91 482 L-100 296 -146 235 -121 150 -67 105 20 85 93 122 108 209 91 218 87 408 Q17 494 -91 482Z',G,8)
 p('M-94 274 L-80 397 Q-65 467 53 420 L78 407 Q25 481 -88 474Z M80 166 L89 211 69 288Z',GS)
 p('M-73 109 L-67 67 44 72 82 109 69 164 7 148 -12 182 -30 143Z',G,5.5)
 p('M-40 55 L-37 103 27 142 42 112 44 53Z',BR,5)
 p('M-35 106 L24 136 42 116 57 156 10 144Z',K)
 if f<371:
  p('M-201 301 L-142 288 Q-138 382 -112 448 L-83 472 -93 493 -118 483 -120 548 -154 535 -161 498 -152 454Z',BR,6)
  stroke('M-143 523 L-144 488 M-131 536 L-129 493',3)
  p('M-57 117 Q-139 139 -166 212 L-213 311 Q-155 317 -113 288 L-78 211',G,8)
 elif not broad:
  p('M-70 116 Q-147 128 -185 272 L-141 314 -86 267 -61 208',G,7)
  p('M-167 256 Q-194 268 -186 315 Q-160 344 -42 349 L12 378 59 393 Q76 398 76 383 L46 364 61 361 Q75 350 52 347 L20 335 10 304 Q-3 290 -11 316 L-54 311 -130 275Z',BR,5)
  stroke('M29 352 L51 366 M25 366 L64 387 M-8 319 L-11 337',2.6)
 else:
  p('M-63 115 Q-144 139 -177 269 L-203 338 -91 304 -61 228',G,8)
  p('M-198 324 Q-180 282 -131 275 L-2 251 Q10 227 34 212 Q54 205 46 221 L30 239 94 209 Q110 212 101 227 L111 228 Q120 239 109 246 L100 260 69 279 6 286 -88 315 Q-187 355 -198 344Z',BR,5.5)
  stroke('M36 244 L74 241 103 222 M55 255 L87 248 112 231 M66 267 L98 254 111 242',2.4)
 push(0,-5,0,1.152);profile(True,'set',talk);pop()
def conversation(fr,f,entry):
 for index,who in enumerate(['Guest','Host']):
  x,y=entry['contact'][index][:2];z=entry['depth'][index]
  c=m.Cel(fr,who+' • question',z)
  if index:
   push(408,518,0,.642);host();pop()
  else:
   push(116 if f<389 else 137,484,0,.694);guest(f);pop()
  c.done()
def outside(f):
 # Seen from above. The far shoe disappears underneath the left trouser cuff.
 p('M-81 577 L-81 666 -152 725 Q-164 763 -126 777 L-53 748 -16 650 2 738 -32 817 Q-19 845 57 821 L89 762 88 622Z','deded8',8)
 p('M-92 355 L92 355 86 739 Q36 775 -13 731 L-17 594 -44 717 Q-95 727 -137 685 L-101 567Z',P,10)
 p('M-76 451 L62 472 -8 509 -25 631 -33 497Z',Q)
 if f<416 or f>=425:
  p('M-100 121 Q-146 152 -193 258 L-136 286 -98 235 -104 415 Q8 470 103 436 L128 226 187 266 225 197 117 106 7 68Z',G,9)
  p('M-170 233 L-239 255 -259 246 -289 274 -268 307 -247 290 -207 300 -157 287 -114 264Z M177 244 L206 262 236 241 259 236 275 202 257 177 242 196 241 167 218 184 197 214Z',BR,6)
  stroke('M254 209 L272 196 M240 213 L261 182 M-270 279 L-254 268',3)
 else:
  p('M-94 110 Q-169 187 -153 264 L-99 248 -102 413 Q-2 472 96 440 L124 228 166 259 217 203 102 108 20 82Z',G,10)
  p('M-143 245 L-116 302 -67 318 -45 304 -65 286 -53 262 -88 279 -99 239Z M168 248 Q185 281 235 254 L268 267 292 247 289 215 264 218 268 187 246 194 228 219 207 199Z',BR,6)
  stroke('M255 231 L289 222 M259 241 L286 238 M-97 291 L-67 307',3)
 p('M-90 124 L-73 67 92 83 72 161 5 136 -30 164Z',GS,5)
 p('M-48 74 L-42 98 0 131 53 104 60 57Z',BR,4)
 p('M-85 9 Q-110 22 -83 62 L-76 66 -61 91 Q-18 114 7 103 L65 73 Q99 56 93 21 L76 18 74 -59 -80 -68Z',BR,6)
 p('M-91 9 Q-131 -134 -33 -135 Q86 -138 95 -76 L79 35 60 11 47 -20 -14 -31 -73 -55 -79 26Z',H,8)
 p('M-72 3 L-35 13 -42 20 -76 11Z M-8 18 L47 12 40 5 -6 8Z M-63 26 L-35 33 -50 38Z M-6 31 L30 34 14 43 -5 40Z',K,3)
 push(-24,63,.13,.55,.72);mouth('o' if f in (414,416,425) else 'teeth' if f<432 else 'rest');pop()
def reverse(fr,f,entry):
 c=m.Cel(fr,'Guest looking up',entry['depth'][0])
 push(293,447,0,.334);outside(f);pop();c.done()
 c=m.Cel(fr,'Host profile in doorway',entry['depth'][1])
 from gesture import back
 push(90,511,0,.397);back(36);pop();c.done()
def remote(fr,f,row):
 w=V(row['joints']['wrist']);key=V(row['joints']['button'])
 x,y=m.screen(w);u,v=m.screen(key)
 c=m.Cel(fr,'Remote • reach',m.depth(w)+.018)
 c.mark(w)
 p(f'M{int(x)} {int(y)-16} L272 583 Q299 580 326 533 L354 501 459 486 512 517 Q543 627 541 847 L495 861 471 708 464 896 334 884 324 601 Q309 628 282 633 L{int(x)+7} {int(y)+25}Z',R,7.5)
 p('M181 596 L269 589 243 601 204 608 245 618 183 631Z M307 595 L347 516 358 563 335 623Z M360 533 L397 573 392 785 353 842 340 734Z',L)
 p('M326 520 L350 472 482 463 505 504 Q467 550 391 564Z',L,5)
 p('M355 471 L365 510 395 531 455 501 464 455Z',SK,5)
 push(404,399,0,1.02);three('calm','smirk');pop()
 push(x,y)
 p('M19 -20 L-6 -25 Q-16 -42 -21 -22 L-25 5 -9 28 21 23Z',SK,3)
 pop();c.done()
 c=m.Cel(fr,'Thumb • click',m.depth(key)-.012)
 push(x,y)
 p('M-12 22 Q-23 26 -28 15 L-33 8 -36 -1 -31 -5 -23 -4 -19 3 -12 4 -8 12 -4 16Z',SK,2.2)
 stroke('M-32 7 L-25 4 -18 6 M-24 14 L-18 12 -11 15',1.6)
 pop()
 push(u,v)
 if f in (438,440,441):p('M17 16 Q4 12 -2 1 Q-6 -9 3 -8 Q12 -8 16 0',SK,2.5)
 else:p('M16 15 Q11 11 9 0 Q7 -14 15 -13 Q22 -12 23 -1',SK,2.5)
 pop();c.done()
def pair(k,fr,f):
 if k not in ('S19','S23'):
  row=next(r for r in json.load(open('stage/data/'+k+'.json')) if r['frame']==fr)
 if k=='S14':conversation(fr,f,row)
 elif k=='S15':reverse(fr,f,row)
 elif k=='S16':remote(fr,f,row)
 elif k=='S23':clasp(fr,f)
 else:reveal(k,fr)
def reveal(k,fr):
 # Compact long shot. The thumb stays over the fob during the rising-door shot.
 rec=next(r for r in json.load(open('stage/data/S17.json')) if r['frame']==fr)
 foot=V(rec['contact'][0]);foot.x-=.068
 x,y=m.screen(foot);z=m.depth(foot)
 c=m.Cel(fr,'Remote • hold',z);c.mark(foot)
 push(x,y,0,1.70/(z*m.unit*995))
 p('M-98 -470 L90 -465 103 -46 15 -38 0 -291 -23 -48 -111 -52Z',P,11)
 p('M-108 -64 L-25 -60 5 -21 Q8 -5 -9 -3 L-110 -4Z M11 -61 L99 -65 151 -25 Q159 -1 121 -3 L14 -6Z','deddd7',8)
 p('M-113 -420 L-115 -617 Q-157 -578 -211 -620 L-222 -704 -173 -699 -108 -729 -45 -780 61 -758 133 -708 Q171 -556 154 -412 L115 -406 97 -558 95 -426 Q-3 -394 -113 -420Z',R,10)
 p('M-105 -709 L-67 -743 7 -675 -21 -415 -104 -424Z M123 -634 L148 -437 128 -422Z',L)
 p('M-72 -760 L-35 -785 86 -754 0 -677Z',L,6)
 p('M-184 -635 L-239 -641 -257 -688 -240 -720 -221 -699 -201 -705Z M117 -417 L122 -359 143 -370 154 -404Z',SK,7)
 p('M-255 -721 L-211 -723 -204 -670 -247 -664Z',H,7);el(-230,-706,12,12,L)
 push(2,-833,0,1.03);three('calm','smirk');pop()
 pop();c.done()
def clasp(fr,f):
 data=json.load(open('stage/data/S23.json'))
 row=next(r for r in data if r['frame']==fr)
 if fr>=595:
  text=m.bpy.data.texts.get('Astra.Supports.json')
  if text:text.clear();text.write(json.dumps(data,indent=1))
  for i,pt in enumerate(row['contact']):
   ob=m.scene.objects.get('Anchor.%04d.settle%d'%(fr,i))
   if ob:ob.location=pt
 J={n:V(v) for n,v in row['joints'].items()}
 for name,d in [('Guest',-1),('Host',1)]:
  g=d<0
  def point(part):return m.screen(J[name+part])
  x,y=point('Shoulder');x+=d*11
  z=m.depth(J[name+'Sole0']);c=m.Cel(fr,name+' • greet',z)
  for lab in ['Sole0','Sole1','Knee0','Knee1','Wrist','Shoulder']:c.mark(J[name+lab])
  if f>=590:c.mark(J[name+'Palm'])
  push(x,y,0,d,1)
  def at(part):
   a,b=point(part);return ((a-x)*d,b-y)
  # Trouser silhouette follows the planted toe while the hips pass over the leading shoe.
  for i in ['1','0']:
   u,v=at('Sole'+i);a,b=at('Knee'+i)
   w=18 if g else 16;off=-10 if i=='0' else 11
   p(f'M{u-w} {v-21} L{u+14} {v-21} Q{u+43} {v-13} {u+34} {v-1} Q{u+12} {v+3} {u-w} {v-2}Z','dfded7',2.7)
   p(f'M{off-w} 76 L{off+w} 80 Q{a+w} {b-7} {a+w} {b} L{u+14} {v-17} Q{u} {v-12} {u-w} {v-21} L{a-w} {b}Z',P if i=='0' else Q,3)
  if not g:
   p('M19 2 Q40 9 52 32 L79 70 63 81 Q30 54 15 33Z',R,3)
   p('M63 80 L77 72 91 85 Q96 94 90 94 L83 91 82 99 Q75 105 63 80Z',SK,1.7)
   stroke('M72 85 L79 95 M77 84 L84 94',1)
  u,v=at('Wrist')
  def arm():
   if f<589 and not g:
    p('M4 -4 L-20 -8 -30 -44 -55 -39 -51 14 Q-46 33 -20 28 L6 21Z',R,3.5)
    p('M-52 -40 L-48 -60 -39 -66 -35 -72 -28 -67 -20 -68 -13 -60 -19 -50 -31 -43Z',SK,2)
    stroke('M-43 -56 L-33 -67 M-35 -54 L-26 -65 M-29 -53 L-21 -62',1.4)
   elif f<589:
    p('M17 10 L33 -28 72 -45 83 -47 80 -42 88 -41 78 -35 83 -32 70 -31 48 -16 36 24Z',BR,2.5)
    p('M-9 -7 L23 -16 41 8 29 31 -1 22Z',G,3)
   else:
    if g:
     p(f'M11 1 L44 11 {u-5} {v-9} {u+5} {v+8} 53 34 Q31 39 7 24Z',BR,2.3)
     p('M-4 -12 L39 2 33 34 -11 24Z',G,3)
    else:
     p(f'M-14 -9 Q4 -18 16 3 L34 17 {u-9} {v-11} {u+10} {v+6} 43 45 Q30 52 13 38 L-18 13',R,3.2)
     p(f'M-10 -8 L11 4 33 22 {u-10} {v-6} 36 32 15 25Z',L)
    if f==589:
     push(u,v)
     p('M-9 4 L-21 -17 -17 -20 -10 -14 -12 -32 -8 -33 -4 -19 -2 -34 2 -34 4 -19 7 -30 11 -28 10 -14 17 -19 18 -14 9 5Z',BR if g else SK,1.6)
     pop()
  if g:arm()
  p('M-31 87 Q-34 31 -35 -1 L-13 -22 18 -16 Q36 -7 31 30 L26 92Z',G if g else R,3.5)
  p('M-28 9 L-20 12 -22 82 -31 84Z',GS if g else L)
  p('M-21 -34 L-17 -17 6 -8 22 -19 21 -43Z',BR if g else SK,2)
  p('M-32 1 L-37 -17 -24 -29 10 -10 -11 2 -16 -10Z' if g else 'M-32 0 L-56 -25 -28 -31 11 -18 22 -9 10 6 -22 -10Z',G if g else L,2.9)
  push(8 if f<590 or f>=595 else 13,-51 if not g else -55,0,.306 if not g else .32)
  profile(g,'smile' if f<590 else 'set');pop()
  if not g:arm()
  elif f<589:
   p('M-26 -10 Q-53 8 -47 43 L-15 52 1 19Z',G,3)
   p('M-44 45 L-20 36 17 42 25 71 19 72 14 55 2 52 -37 61Z',BR,2.4)
  else:
   p('M-12 -12 Q-42 -10 -58 22 L-33 37 -7 10',G,3)
   p('M-56 20 L-28 57 -24 75 -15 85 -16 70 -6 80 -8 62 -18 48 -39 21Z',BR,2.2)
   stroke('M-21 64 L-19 73 M-15 63 L-12 72',1)
  pop();c.done()
 if f>=590:
  loc=J['HostPalm']
  c=m.Cel(fr,'Clasp • alternating fingers',m.depth(loc)-.055)
  push(*m.screen(loc))
  p('M-11 10 L-11 -3 -5 -9 3 -10 11 -5 16 5 10 12 4 8 -1 14Z',SK,2)
  p('M-14 3 L-14 -2 -11 -4 -10 -8 -7 -9 -5 -13 4 -10 9 -6 5 -4 3 0 0 3 -3 5 -8 6Z',BR,1.3)
  stroke('M-8 -9 L5 -4 M-11 -5 L3 0 M-13 -2 L-2 4',1)
  pop();c.done()
