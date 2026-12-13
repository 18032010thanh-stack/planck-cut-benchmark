"""Authored turn drawings for the active V2, independent of camera billboards.

A screen-oriented root preserves the deliberate 2D silhouette.  The head turn
is in the contours: cheek/jaw asymmetry, visible ear, nose bridge, unequal eye
widths and a shifted mouth axis.  It is never a scaled frontal face.  Profiles
and the accepted F24 frontal-near drawing remain in drawing.py.
"""
import math
from motion import transform_path,constant_visibility


def hero_turn(d,bbox,expression='calm',view='left3',group='head',layer=30,gaze='turn'):
    x,y,w,h=bbox
    right=view.startswith('right')
    high=view.endswith('high')
    strong=view.endswith('strong') or (expression=='shrug' and not high)
    mild=expression=='speak' and not high
    pivot=(x+w*.5,y+h*.95)
    def xy(a,b):
        return x+(200-a if right else a)*w/200,y+b*h/280
    def sh(n,p,c,l=0,ink=0):
        return d.shape('turn '+n,transform_path(p,xy),c,layer+l,group,pivot,outline=ink*abs(w)/200)
    def ln(n,p,l=0,ink=1.5):
        return d.stroke('turn '+n,transform_path(p,xy),layer+l,ink*abs(w)/200,group,pivot)
    # The high view exposes more crown and shortens the visible underside of
    # the jaw; the outer head retains its length rather than being squashed.
    if strong:
        # The shrug turns farther left than the dismissal. The compressed
        # far cheek, broad near jaw and stepped temple are authored together.
        cheek='M 8 95 C 26 81 57 82 79 80 L 121 75 L 151 84 L 153 137 L 166 149 L 172 171 C 170 201 156 222 135 236 C 113 255 78 274 50 277 C 29 275 13 262 8 251 C 3 228 -2 209 -2 183 L 0 141 Z'
        hair='M 7 74 L 32 18 L 126 0 L 199 64 L 191 166 L 177 175 L 165 162 L 145 151 L 145 90 L 118 88 L 84 89 L 57 99 L 32 92 L 8 103 Z'
    elif high:
        cheek='M 31 99 C 48 90 71 91 89 96 L 111 103 L 136 97 L 171 110 L 174 153 L 177 184 C 171 216 157 240 135 254 C 116 264 94 269 74 263 C 50 256 29 241 20 219 L 21 169 Z'
        hair='M 25 65 L 58 8 C 89 2 129 4 155 13 L 191 70 L 179 164 L 172 158 L 174 136 L 169 111 L 136 98 L 111 105 L 89 97 C 66 91 48 92 31 101 L 26 137 Z'
    elif mild:
        # Fuller crown and far cheek belong to this mild turn. The previous
        # 20-unit side margins made the intended head box unexpectedly narrow.
        cheek='M 12 87 C 34 80 63 82 85 90 L 108 98 L 136 91 L 180 104 L 181 146 L 184 170 C 181 201 174 226 158 244 C 136 259 108 278 80 278 C 54 273 18 257 5 234 C 0 216 1 188 3 167 L 8 120 Z'
        hair='M 4 61 L 41 7 C 79 1 125 2 159 10 L 200 63 L 187 166 L 179 162 L 183 138 L 178 125 L 180 104 L 136 93 L 110 101 L 85 93 C 61 85 33 85 12 89 L 7 128 Z'
    else:
        cheek='M 30 87 C 49 82 69 83 88 89 L 110 96 L 136 89 L 173 101 L 175 139 L 178 166 C 176 200 169 226 155 244 C 134 259 110 272 83 273 C 60 269 36 254 20 231 C 16 212 20 185 21 165 L 25 119 Z'
        hair='M 23 61 L 61 7 C 91 3 130 5 156 11 L 192 63 L 180 165 L 172 161 L 176 137 L 171 124 L 173 101 L 136 91 L 110 99 L 88 91 C 67 85 49 84 30 91 L 24 129 Z'
    sh('visible near ear','M 174 165 C 183 160 191 166 190 180 C 188 193 181 207 172 207 L 167 194 Z','skin',0,3.5)
    sh('continuous cheek and jaw',cheek,'skin',1,4.5)
    cheek_light=('M 8 96 L 57 89 L 85 88 L 82 148 L 59 209 L 53 254 C 33 259 16 250 7 250 L 0 180 Z' if strong else
                 'M 12 94 C 34 88 62 89 85 95 L 103 103 L 98 183 L 84 208 L 81 239 L 72 264 C 48 257 24 245 8 230 L 10 170 Z' if mild else
                 'M 32 94 C 49 88 68 89 86 95 L 98 101 L 93 172 C 80 186 75 194 79 207 C 84 223 108 229 122 229 L 105 258 C 93 265 82 268 71 263 C 48 254 31 243 23 228 L 25 170 Z')
    sh('near cheek light',cheek_light,'skin_lit',2)
    # A narrow side plane follows the jaw; the previous central circular
    # cheek patch read as an unrelated face feature beside the displaced nose.
    jaw_plane=('M 159 185 C 167 188 169 200 164 214 L 150 234 C 126 250 106 257 88 264 L 83 262 C 109 249 135 230 146 208 Z' if strong else
               'M 161 182 C 170 186 172 197 170 210 L 162 232 C 149 245 136 252 122 258 L 116 257 C 135 244 149 225 153 207 Z')
    sh('near jaw side plane',jaw_plane,'skin_shade',3)
    sh('angular crown',hair,'hair',4,4.8)
    crown_plane=('M 126 3 L 197 64 L 189 165 L 176 172 L 164 160 L 145 150 L 145 89 L 126 86 Z' if strong else
                 'M 159 13 L 198 65 L 185 162 L 181 139 L 177 127 L 180 105 L 159 98 Z' if mild else
                 'M 156 15 L 189 65 L 178 160 L 174 138 L 170 126 L 173 102 L 156 97 Z')
    sh('crown side plane',crown_plane,'hair_shade',5)
    # Each feature sits on the authored turn axis: far eye at screen left,
    # near eye broad at screen right. Mirroring the whole turn is a valid
    # opposite view; mirroring a frontal face is not used.
    eye_y=5 if high else 0
    def feature_path(p):
        return transform_path(p,lambda a,b:(a,b+eye_y))
    def fs(n,p,c,l=0):return sh(n,feature_path(p),c,l)
    if expression=='jackpot':
        fs('far excited eyebrow','M 27 143 C 38 141 53 137 64 129 L 67 136 C 55 145 40 149 28 149 Z','ink',7)
        fs('near excited eyebrow','M 104 132 C 122 139 143 140 164 140 L 164 148 C 142 150 120 145 104 138 Z','ink',7)
        fs('far excited eye','M 30 161 C 42 157 55 158 66 162 L 64 177 C 55 182 43 181 33 178 Z','ink',8)
        fs('near excited eye','M 104 162 C 120 158 140 158 156 162 C 157 173 152 178 143 180 L 113 179 C 107 174 104 168 104 162 Z','ink',8)
        # Gaze follows the intended turn, toward the reward at frame right.
        fs('far excited glint','M 37 161 C 44 157 51 159 51 165 C 50 172 43 174 39 170 C 35 168 34 164 37 161 Z','white',9)
        fs('near excited glint','M 110 159 C 120 155 130 158 129 166 C 128 173 118 177 113 171 C 107 167 106 162 110 159 Z','white',9)
    elif strong:
        fs('far dismissive brow','M 3 143 C 17 138 33 138 46 138 L 46 146 C 31 149 15 146 3 149 Z','ink',7)
        fs('near dismissive brow','M 69 146 C 94 144 120 134 142 136 L 157 148 C 132 145 105 151 72 153 Z','ink',7)
        fs('far weighted eyelid','M 1 165 C 13 160 28 159 42 161 C 46 163 42 170 35 172 C 25 176 12 178 1 179 Z','ink',8)
        fs('near weighted eyelid','M 72 162 C 92 159 118 164 140 169 C 145 173 141 177 133 175 L 126 174 C 130 179 135 182 141 185 C 126 181 107 181 93 182 L 98 178 C 85 179 76 175 72 170 Z','ink',8)
    elif expression in {'speak','shrug'}:
        # A dismissive / strained expression has a single connected silhouette
        # for each eye.  Do not append a detached triangular "lower lash": in
        # the R02 speech state that extra black island read as a third eye.
        fs('far dismissive brow','M 14 140 L 21 134 C 39 136 56 141 69 142 L 68 150 C 52 150 33 143 14 147 Z','ink',7)
        fs('near dismissive brow','M 93 146 C 113 145 139 138 156 140 L 168 150 C 146 147 119 151 95 153 Z','ink',7)
        fs('far weighted eyelid','M 14 162 C 30 158 50 160 65 164 C 71 168 65 172 58 171 L 52 171 C 49 178 36 179 25 176 C 18 175 13 168 14 162 Z','ink',8)
        fs('near weighted eyelid','M 90 162 C 111 158 139 163 155 169 C 162 173 158 178 149 175 L 143 174 C 146 179 151 182 157 185 C 142 181 127 180 112 181 L 117 177 C 105 178 94 174 90 169 Z','ink',8)
    else:
        fs('far relaxed eyebrow','M 26 144 C 39 138 52 140 66 143 L 66 150 C 51 147 38 146 26 150 Z','ink',7)
        fs('near raised eyebrow','M 103 146 C 125 137 145 138 165 144 L 171 152 C 150 146 128 146 106 152 Z','ink',7)
        fs('far weighted eyelid','M 24 161 C 35 158 49 160 60 164 C 55 167 49 168 44 166 C 41 175 30 176 26 169 Z','ink',8)
        fs('near weighted eyelid','M 85 161 C 105 157 130 159 153 166 C 149 170 137 170 127 167 L 113 166 C 115 174 108 180 99 178 C 90 177 86 172 90 166 C 84 167 81 165 85 161 Z','ink',8)
    if strong:
        sh('nose warm bridge','M 51 162 C 50 176 44 187 40 196 L 48 202 L 64 202 L 66 207 C 56 213 44 210 34 202 L 30 194 L 43 167 Z','skin_shade',9)
        ln('nose fine bridge','M 48 163 C 47 175 41 185 36 194 L 42 204',10,2.4)
        sh('nose underside','M 37 205 C 47 210 58 211 69 205 C 59 216 47 216 37 205 Z','ink',10)
    elif mild:
        sh('nose warm bridge','M 80 163 C 77 177 70 190 66 198 C 73 203 81 203 89 199 L 91 205 C 81 210 66 207 60 201 C 65 191 71 176 73 165 Z','skin_shade',9)
        ln('nose fine bridge','M 73 174 C 72 182 67 190 65 194',10,.9)
        sh('nose underside','M 59 205 C 68 210 78 211 87 207 C 79 216 67 216 59 205 Z','ink',10)
    else:
        sh('nose warm bridge','M 65 163 C 62 176 54 189 50 197 C 58 202 67 202 76 199 L 78 205 C 66 209 53 206 45 200 C 50 190 56 174 58 165 Z','skin_shade',9)
        ln('nose fine bridge','M 58 173 C 57 182 52 189 49 193',10,.9)
        sh('nose underside','M 44 205 C 52 209 61 211 71 207 C 64 216 52 216 44 205 Z','ink',10)
    if expression=='speak':
        # F60 is a small asymmetric spoken opening, not the large happy grin
        # used in R02. Its centre follows the same turned facial axis as the
        # nose, lower lip and chin.  Shape names are kept for native timing.
        sh('speech mouth','M 45 224 C 59 219 78 222 102 230 C 94 241 77 247 62 240 C 53 236 48 229 45 224 Z','ink',11)
        sh('speech teeth','M 52 225 C 67 224 79 228 94 231 C 83 233 67 230 52 225 Z','white',12)
        sh('speech warm interior','M 65 239 C 75 236 84 237 91 240 C 82 244 73 244 65 239 Z','red_shade',12)
        ln('speech lower lip','M 56 251 C 69 255 84 255 95 249',12,1.25)
    elif expression=='shrug':
        # F100 is an uneasy teeth-bearing response.  Author its contour in the
        # same 3/4 construction instead of reusing the F60 speaking smile.
        sh('speech mouth','M 25 217 C 46 219 69 217 86 216 C 101 215 110 220 111 231 C 110 242 100 246 86 248 C 65 252 43 248 31 244 C 24 238 22 227 25 217 Z','ink',11)
        sh('speech teeth','M 31 222 C 49 224 68 222 86 221 C 97 220 103 224 103 231 C 102 237 94 240 83 241 C 64 244 44 241 33 237 Z','white',12)
        sh('speech warm interior','M 42 246 C 57 244 80 244 92 246 C 76 250 57 250 42 246 Z','red_shade',12)
    elif expression=='jackpot':
        ln('delighted mouth','M 54 230 C 67 237 97 241 125 229',11,2.5)
        ln('far smile dimple','M 54 230 L 52 234',11,1.8)
        ln('near smile dimple','M 125 229 C 127 224 129 225 130 229',11,1.8)
        ln('soft lower lip','M 80 248 C 92 246 103 248 112 251',12,1)
    else:
        ln('calm smile','M 43 228 C 59 243 95 244 119 226',11,2.5)
        ln('smile corner','M 118 226 C 118 222 123 222 123 227',11,1.7)
    d.root['head_view']=view
    d.root['head_view_method']='Authored contour view; near/far facial features and cheek planes. No frontal-card squash.'
    d.root['head_canvas_bbox']=list(bbox)
    d.root['face_structure']={'nose_axis':45.0 if strong else 73.0 if mild else 58.0,'mouth_axis':68.0 if strong else 74.0 if mild else 82.0,'near_eye_side':'left' if right else 'right','head_yaw_degrees':(45 if strong else 25 if mild else 35)*(1 if right else -1),'head_pitch_degrees':18 if high else 0,'gaze_target':gaze,'eye_silhouettes':2}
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
        closed_path=('M 45 230 C 61 237 84 238 103 230' if key=='S04_DISMISS' else
                     'M 31 233 C 48 227 70 229 93 237')
        d.stroke('turn held closed mouth',transform_path(closed_path,fn),42,2.5*abs(w)/200,'head',(x+w*.5,y+h*.95))
        start,end=(54,68) if key=='S04_DISMISS' else(89,117)
        closed={0:False,start:True,end+1:False,600:False}
        for a,b in ranges[key]:closed[a]=False;closed[b+1]=b+1<=end
        constant_visibility(d.layers[before:],sorted(closed.items()))
