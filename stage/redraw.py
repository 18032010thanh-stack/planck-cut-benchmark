"""Shot drawings at 540 design units across. All silhouettes and changes authored by hand.
An exposure number identifies a complete drawing on a held set, never a pose interpolation."""
import meshink as m
from ink import push,pop,p,el
K='080207';SK='e3ae9f';SH='d39a8e';CH='341c17';H='2a1512'
R='b40806';L='c32218';D='87020b';T='690008';W='fff8f4';P='6b6868';Q='575657'
BR='be7751';BS='a36143';G='5e882d';GS='41651b'
def stroke(path,w=3,c=K):p(path,None,w,c)
def take(f,*starts):return max(x for x in starts if x<=f)
def exposure(f):
 if f<=11:return take(f,1,10)
 if f<=35:return take(f,12,14,15,22,25,27,31,33)
 if f<=53:return take(f,36,39,40,41,42,49,52)
 if f<=68:return take(f,54,56,60,64,67,68)
 if f<=85:return take(f,69,70,71,72,73,74,75,76,77,78,84)
 if f<=117:return take(f,86,87,89,90,93,104,106,113,115)
 if f<=184:return take(f,141,161,163,165,167,170,174,178,181,182,183,184)
 if f<200:return take(f,185,192,193,194,196)
 if f<=262:return take(f,249,251,253,255,257,259,261)
 if 367<=f<=413:return take(f,367,369,371,375,377,380,383,387,389,392,395,398,402,405,409,412)
 if 414<=f<=432:return take(f,414,416,419,422,425,428,432)
 if 433<=f<=440:return take(f,433,437,438,440)
 if 582<=f<=588:return take(f,582,587)
 return f
def mouth(kind,sk=SK):
 if kind=='down':
  p('M-45 9 Q-41 -5 -13 -3 Q30 -3 40 9 L39 14 Q14 2 -15 3 Q-35 3 -45 9',K)
 elif kind=='o':
  p('M-23 0 Q0 -5 21 0 Q7 22 -8 15 Q-17 12 -23 0Z',K,2)
  p('M-17 0 L14 1 Q4 8 -13 5Z',W);stroke('M-12 22 Q-3 26 7 23',2.2)
 elif kind=='rest':
  p('M-36 -3 Q-33 3 -1 2 Q28 1 34 -6 L35 4 Q19 7 -3 6 Q-31 8 -36 3Z',K)
  stroke('M-13 15 Q1 12 10 15',1.7)
 elif kind=='smirk':
  p('M-38 -3 Q-8 15 28 -10 L31 -4 Q-9 25 -38 -3Z',K)
 elif kind=='strain':
  p('M-56 -14 Q-54 -25 -26 -14 L0 -6 34 -17 Q55 -24 56 -8 L55 12 Q52 20 23 13 L-2 10 -42 17 Q-58 18 -56 -14Z',K,2)
  p('M-43 -13 L-5 -3 39 -13 Q47 -14 46 -7 L45 12 Q6 4 -46 12 L-41 4 -32 -2Z',W)
  stroke('M-27 -2 L-6 1 19 -4 M5 0 L26 4',1.6)
 else:
  opened=kind=='a'
  p('M-50 -7 C-42 -12 -16 -2 11 -3 Q46 -6 47 2 C50 29 -44 31 -50 11 Q-54 1 -50 -7Z' if not opened else 'M-51 -5 Q-48 -13 -28 -7 C-9 -2 22 -6 40 0 Q57 7 46 17 Q12 37 -36 24 Q-55 20 -51 -5Z',K,3)
  if opened:p('M-28 22 Q-6 10 23 23 Q-4 29 -28 22Z','a3373a')
  p('M-42 -3 Q-28 -4 -12 0 Q15 0 38 3 Q40 11 23 11 Q-22 14 -42 6Z' if opened else 'M-41 -3 Q-21 1 1 0 L37 1 Q47 11 31 15 C9 19 -28 21 -42 11Z',W)
  if not opened:p('M-38 7 Q-18 11 11 9 Q-13 13 -38 7','c2afab')
def three(mood,word):
 # A turned cheek, tapered jaw, visible ear and asymmetric hairline.
 p('M-86 -21 L-87 -68 -50 -115 36 -124 93 -80 84 8 67 43 -78 16Z',CH,8)
 p('M34 -118 L90 -78 79 2 59 -2 65 -70Z',H)
 p('M-85 -47 Q-69 -55 -43 -54 L-30 -49 -6 -58 Q22 -58 50 -53 L49 -22 65 -18 62 -2 Q91 0 81 24 Q76 39 65 39 L61 62 Q8 100 -49 104 C-67 103 -81 87 -82 56 L-85 21Z',SK,5.2)
 p('M44 -46 L48 -19 63 -16 59 2 69 3 62 37 56 57 27 72 Q56 44 44 -46',SH)
 stroke('M65 36 Q70 14 74 13',1.5)
 if mood=='closed':
  p('M-81 5 Q-54 20 -36 3 Q-46 28 -72 16Z M-16 5 Q12 20 40 11 Q30 24 8 20 Q-12 18 -16 5',K,1.8)
  p('M-81 -7 Q-67 -28 -42 -22 L-39 -16 Q-61 -21 -81 -7 M-12 -22 Q17 -30 46 -6 Q21 -18 -10 -15Z',K,1.8)
 else:
  p('M-83 -13 Q-68 -19 -46 -15 L-43 -10 -76 -9Z M-18 -14 L28 -24 44 -18 Q17 -16 -14 -7Z',K,2)
  p('M-82 4 Q-69 -2 -43 0 L-47 6 -53 7 -57 15 -80 14Z M-13 3 Q19 -5 42 6 L32 6 37 13 16 9 -3 15 -12 12 -6 7 -17 6Z',K,2.2)
  if mood=='wry':stroke('M10 14 L32 19',2)
 p('M-41 9 Q-42 22 -49 32 L-44 36 -53 34Z M-51 43 L-26 42 Q-42 50 -51 43',K)
 push(-34,64,0,.81);mouth(word);pop()
def soft(mood,word):
 # Near frontal head with dropped eyelids. New cheek contour and tilted crown.
 p('M-92 9 L-94 -62 -53 -118 53 -116 98 -61 77 28Z',CH,8)
 p('M48 -112 L94 -60 82 2 62 -2 71 -55Z',H)
 p('M-88 -40 Q-77 -51 -39 -49 L-17 -41 -1 -47 Q38 -45 69 -38 L64 1 Q91 -2 80 30 Q76 44 62 44 L57 66 Q8 97 -43 99 Q-73 88 -91 62 L-92 30 Q-101 12 -90 6Z',SK,5.5)
 p('M54 -36 L66 -35 61 6 Q72 0 78 10 Q76 38 61 41 L54 64 22 78 Q52 56 54 -36',SH)
 stroke('M63 39 Q65 22 70 13',1.4)
 if mood=='closed':
  p('M-85 -1 Q-68 -25 -43 -20 L-43 -14 Q-69 -17 -85 -1 M-1 -16 Q23 -23 56 7 Q22 -12 1 -9Z',K,2)
  p('M-81 17 Q-57 25 -38 7 Q-50 32 -80 23Z M-1 11 Q19 28 51 24 Q38 37 16 28 Q3 24 -1 11',K,2)
 else:
  p('M-85 -9 Q-75 -14 -45 -11 L-42 -6 -81 -5Z M-6 -8 Q21 -13 53 -6 L54 -1 -3 -1Z',K,2)
  p('M-85 8 L-42 10 -48 15 -52 22 -78 21 -76 15Z M-6 11 Q29 10 51 17 L43 19 38 24 4 22 7 17Z',K,2.6)
  if mood=='wry':stroke('M15 24 L40 30',1.9)
 p('M-42 32 Q-34 38 -18 35 Q-31 42 -42 32',K)
 push(-22,48,.044,.93);mouth(word);pop()
def folded(f):
 # One outline enclosing torso and crossed sleeves, opposite fingers nest in the crook.
 p('M-111 671 L-111 275 -195 304 Q-232 307 -222 254 Q-217 231 -182 204 L-98 133 -69 126 -68 102 -33 91 46 95 93 108 105 128 129 136 Q207 228 176 312 Q171 337 152 333 L110 318 112 677 -109 677Z',R,11)
 p('M-214 282 Q-225 259 -175 210 L-100 150 -90 219Z M-105 289 L-56 260 88 311 77 676 -105 676Z',L)
 p('M-110 281 L-9 259 107 312 94 369 Q87 332 -19 278Z',D)
 stroke('M-110 277 L-43 259 M105 316 Q2 275 -104 217',7)
 p('M-66 104 Q-56 99 -36 97 L16 94 78 106 95 125 Q75 112 58 131 L-5 169 -66 143Z',L,4.3)
 p('M-34 89 L-32 111 -18 124 -12 129 32 111 41 80Z',SK,4)
 p('M-29 135 L-12 143 0 140 -7 167Z M72 138 L38 165 27 188 14 176Z',D)
 p('M-113 201 Q-132 196 -114 171 L-92 157 Q-73 145 -30 163 L-26 185 -92 209Z',SK,4)
 p('M-139 196 Q-136 155 -91 150 L-32 169 Q4 184 51 196 C70 203 86 214 91 220 Q85 203 57 187 L78 159 120 143 Q185 224 172 293 Q169 327 145 317 Q35 270 -93 208Z',L)
 p('M-123 203 Q-154 184 -105 151 Q-84 141 -60 153 L17 174 33 193 Q-86 153 -96 164 Q-126 185 -92 208 L-6 248 Q-108 220 -123 203Z',K)
 p('M-4 167 Q18 156 51 175 L71 198 65 204 32 188 -6 176Z',SK,4)
 stroke('M20 167 Q37 173 42 191 M39 171 L55 196 M55 197 L82 210',2.5)
 stroke('M-99 213 Q11 269 115 316',6)
 p('M129 154 Q93 183 91 203 L95 181Z M-101 278 L-118 273 -51 256Z',D)
 push(0,0)
 if f==12 or f==14:three('wry','down' if f==12 else 'teeth')
 else:soft('closed' if f<33 else 'calm',{15:'a',22:'teeth',25:'o',27:'teeth',31:'down',33:'teeth',86:'teeth',87:'teeth'}.get(f,'teeth'))
 pop()
def draw(k,fr):
 f=exposure(fr)
 from keyart import draw_key
 if draw_key(k,fr,f):return
 if k=='S02':
  cel=m.Cel(fr,'Folded',3.15)
  push(283,428,0,1.115);folded(f);pop();cel.done(False)
 elif fr<200:
  from gesture import opening
  opening(k,fr,f)
 elif fr<=366:
  from shop import workshop
  workshop(k,fr,f)
 else:
  from people import pair
  pair(k,fr,f)
