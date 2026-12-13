"""Authored turn drawings for the active V2, independent of camera billboards.

A screen-oriented root preserves the deliberate 2D silhouette.  The head turn
is in the contours: cheek/jaw asymmetry, visible ear, nose bridge, unequal eye
widths and a shifted mouth axis.  It is never a scaled frontal face.  Profiles
and the accepted F24 frontal-near drawing remain in drawing.py.
"""
import math
from motion import transform_path,constant_visibility


def hero_turn(d,bbox,expression='calm',view='left3',group='head',layer=30):
    x,y,w,h=bbox
    right=view.startswith('right')
    high=view.endswith('high')
    pivot=(x+w*.5,y+h*.95)
    def xy(a,b):
        return x+(200-a if right else a)*w/200,y+b*h/280
    def sh(n,p,c,l=0,ink=0):
        return d.shape('turn '+n,transform_path(p,xy),c,layer+l,group,pivot,outline=ink*abs(w)/200)
    def ln(n,p,l=0,ink=1.5):
        return d.stroke('turn '+n,transform_path(p,xy),layer+l,ink*abs(w)/200,group,pivot)
    # The high view exposes more crown and shortens the visible underside of
    # the jaw; the outer head retains its length rather than being squashed.
    if high:
        cheek='M 31 99 C 48 90 71 91 89 96 L 111 103 L 136 97 L 171 110 L 174 153 L 177 184 C 171 216 157 240 135 254 C 116 264 94 269 74 263 C 50 256 29 241 20 219 L 21 169 Z'
        hair='M 25 65 L 58 8 C 89 2 129 4 155 13 L 191 70 L 179 164 L 172 158 L 174 136 L 169 111 L 136 98 L 111 105 L 89 97 C 66 91 48 92 31 101 L 26 137 Z'
    else:
        cheek='M 30 87 C 49 82 69 83 88 89 L 110 96 L 136 89 L 173 101 L 175 139 L 178 166 C 176 200 169 226 155 244 C 134 259 110 272 83 273 C 60 269 36 254 20 231 C 16 212 20 185 21 165 L 25 119 Z'
        hair='M 23 61 L 61 7 C 91 3 130 5 156 11 L 192 63 L 180 165 L 172 161 L 176 137 L 171 124 L 173 101 L 136 91 L 110 99 L 88 91 C 67 85 49 84 30 91 L 24 129 Z'
    sh('far ear','M 174 165 C 183 160 191 166 190 180 C 188 193 181 207 172 207 L 167 194 Z','skin',0,3.5)
    sh('continuous cheek and jaw',cheek,'skin',1,4.5)
    sh('near cheek light','M 32 94 C 49 88 68 89 86 95 L 98 101 L 93 172 C 80 186 75 194 79 207 C 84 223 108 229 122 229 L 105 258 C 93 265 82 268 71 263 C 48 254 31 243 23 228 L 25 170 Z','skin_lit',2)
    sh('far cheek plane','M 132 184 C 148 182 164 191 171 203 L 162 229 C 150 240 139 247 125 252 C 135 235 142 218 139 208 C 137 197 127 193 121 190 Z','skin_shade',3)
    sh('angular crown',hair,'hair',4,4.8)
    sh('crown side plane','M 156 15 L 189 65 L 178 160 L 174 138 L 170 126 L 173 102 L 156 97 Z','hair_shade',5)
    # Each feature sits on the authored turn axis: far eye at screen left,
    # near eye broad at screen right. Mirroring the whole turn is a valid
    # opposite view; mirroring a frontal face is not used.
    eye_y=5 if high else 0
    def feature_path(p):
        return transform_path(p,lambda a,b:(a,b+eye_y))
    def fs(n,p,c,l=0):return sh(n,feature_path(p),c,l)
    if expression=='jackpot':
        fs('far excited eyebrow','M 28 145 C 39 135 52 133 64 137 L 66 144 C 50 141 40 143 28 150 Z','ink',7)
        fs('near excited eyebrow','M 104 141 C 125 132 145 136 164 149 C 145 142 127 142 109 148 Z','ink',7)
        fs('far excited eye','M 30 158 C 41 154 56 155 67 160 L 65 180 C 54 187 42 185 32 182 Z','ink',8)
        fs('near excited eye','M 104 158 C 120 152 142 153 157 158 C 158 172 155 181 146 184 L 112 183 C 104 176 102 167 104 158 Z','ink',8)
        # Gaze follows the intended turn, toward the reward at frame right.
        fs('far excited glint','M 37 161 C 44 157 51 159 51 165 C 50 172 43 174 39 170 C 35 168 34 164 37 161 Z','white',9)
        fs('near excited glint','M 110 159 C 120 155 130 158 129 166 C 128 173 118 177 113 171 C 107 167 106 162 110 159 Z','white',9)
    else:
        fs('far relaxed eyebrow','M 26 144 C 39 138 52 140 66 143 L 66 150 C 51 147 38 146 26 150 Z','ink',7)
        fs('near raised eyebrow','M 103 146 C 125 137 145 138 165 144 L 171 152 C 150 146 128 146 106 152 Z','ink',7)
        fs('far weighted eyelid','M 28 161 C 40 158 55 160 67 164 C 64 168 58 170 53 169 C 44 176 34 174 30 170 Z','ink',8)
        fs('near weighted eyelid','M 103 162 C 120 157 143 159 160 166 C 162 171 153 172 145 170 C 136 179 118 180 108 173 L 111 170 C 104 169 100 167 103 162 Z','ink',8)
        if expression=='speak':
            fs('near dismissive lower lash','M 133 172 C 142 178 155 184 165 190 C 151 186 139 183 127 183 Z','ink',8.5)
    sh('nose warm bridge','M 85 163 C 82 176 74 189 70 197 C 78 202 87 202 96 199 L 98 205 C 86 209 73 206 65 200 C 70 190 76 174 78 165 Z','skin_shade',9)
    ln('nose fine bridge','M 78 173 C 77 182 72 189 69 193',10,.9)
    sh('nose underside','M 64 205 C 72 209 81 211 91 207 C 84 216 72 216 64 205 Z','ink',10)
    if expression in {'speak','shrug'}:
        sh('speech mouth','M 53 225 C 68 220 87 224 101 225 C 113 225 124 221 134 225 C 140 235 130 246 116 249 C 94 254 69 248 59 240 Z','ink',11)
        sh('speech teeth','M 60 228 C 80 230 100 232 129 228 C 129 233 119 237 108 237 C 89 236 72 234 60 228 Z','white',12)
        sh('speech warm interior','M 79 245 C 90 241 108 242 119 246 C 108 250 91 250 79 245 Z','red_shade',12)
    elif expression=='jackpot':
        ln('delighted mouth','M 54 230 C 67 237 97 241 125 229',11,2.5)
        ln('far smile dimple','M 54 230 L 52 234',11,1.8)
        ln('near smile dimple','M 125 229 C 127 224 129 225 130 229',11,1.8)
        ln('soft lower lip','M 80 248 C 92 246 103 248 112 251',12,1)
    else:
        ln('calm smile','M 55 228 C 71 243 107 244 131 226',11,2.5)
        ln('smile corner','M 130 226 C 130 222 135 222 135 227',11,1.7)
    d.root['head_view']=view
    d.root['head_view_method']='Authored contour view; near/far facial features and cheek planes. No frontal-card squash.'
    d.root['head_canvas_bbox']=list(bbox)
    return d.groups[group]


def apply_turn_motion(key,arts):
    """Small mouth variation on actual speech ranges; no arbitrary idle bob."""
    ranges={'S04_DISMISS':[(54,55),(58,62),(65,68)],
            'S06_SHRUG':[(89,94),(98,103),(108,113),(116,117)]}
    if key not in ranges:return
    for d in arts:
        mouth=[o for o in d.layers if any(n in o.name for n in ['turn speech mouth','turn speech teeth','turn speech warm'])]
        keys={0:False,600:False}
        for a,b in ranges[key]:keys[a]=True;keys[b+1]=False
        constant_visibility(mouth,sorted(keys.items()))
        # The closed drawing shares the turn's mouth axis and exactly the
        # same head parent, so expression changes cannot shift the jaw.
        x,y,w,h=d.root['head_canvas_bbox'];right=str(d.root.get('head_view','')).startswith('right')
        fn=lambda a,b:(x+(200-a if right else a)*w/200,y+b*h/280)
        before=len(d.layers)
        d.stroke('turn held closed mouth',transform_path('M 56 230 C 76 237 106 239 129 228',fn),42,2.5*w/200,'head',(x+w*.5,y+h*.95))
        start,end=(54,68) if key=='S04_DISMISS' else(89,117)
        closed={0:False,start:True,end+1:False,600:False}
        for a,b in ranges[key]:closed[a]=False;closed[b+1]=b+1<=end
        constant_visibility(d.layers[before:],sorted(closed.items()))
