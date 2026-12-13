"""R03 A+B work poses, independently drawn from joint construction.

These are new contour designs for actual film states. Final geometry consists
only of native flat Bézier fills/ink. The hidden construction never renders.
Each design keeps its own proportions at placement: no width/height fitting.
"""
from drawing import Drawing
from pose_support import attach,check_construction

SUPPORTED={'kneelrear','kneelwork','repairkneel','frontkneel','sidepush','pushstand','beamdangle','beamcrouch'}

def authored_pose(scene,depth,pose,frame):
    from poses import head,omit_joint_closing_ink
    d=Drawing(scene,'V2 ART3 AB '+pose.upper()+' '+str(frame),depth,frame)
    def s(n,p,c,l,ink=3.8,group='work body'):
        return d.shape(n,p,c,l,group,(145,220),outline=ink)
    def ln(n,p,l,width=1.7,group='work body'):
        return d.stroke(n,p,l,width,group,(145,220))
    if pose=='kneelrear':
        # F298–299 are viewed almost directly from behind. This is an
        # independently drawn projection: the front knee is raised beside
        # the pelvis and the rear shin recedes behind the upturned sole.
        # It is deliberately not an X-compressed three-quarter kneel.
        s('AB rear-view forward bent thigh','M 120 235 C 108 247 98 262 98 281 L 96 326 L 118 337 L 128 306 L 135 282 L 152 260 Z','grey',1,4.5,'work legs')
        s('AB rear-view forward planted shoe','M 96 326 C 103 333 114 334 122 329 L 126 347 C 115 358 95 359 83 349 L 86 337 Z','shoe',3,3.6,'work legs')
        s('AB rear-view grounded knee and foreshortened shin','M 146 237 L 188 241 C 194 267 197 302 190 325 L 185 345 C 178 356 158 357 143 346 L 131 325 L 142 290 L 138 265 Z','grey',2,4.5,'work legs')
        s('AB rear-view upturned rear sole','M 146 283 C 158 280 174 285 181 297 C 189 313 188 335 180 349 C 173 360 152 363 140 353 C 129 344 130 322 133 307 C 135 295 138 286 146 283 Z','shoe',4,3.8,'work legs')
        ln('AB rear-view sole inset','M 146 292 C 157 287 172 294 177 305 C 183 319 181 337 174 348',5,1.5,'work legs')
        # The far forearm is in front of the chest, hidden by the back.
        s('AB rear-view far working sleeve','M 114 128 C 102 135 97 151 98 169 L 106 201 L 126 219 L 141 204 L 125 177 L 133 145 Z','red_shade',5.1,4,'work arms')
        s('AB rear-view far grip behind body','M 123 202 C 132 199 141 204 146 212 L 146 226 L 139 233 L 131 227 L 126 216 Z','skin',5.2,2.4,'work arms')
        s('AB rear-view upright torso','M 112 120 C 132 110 163 111 187 120 C 200 143 201 170 196 198 L 194 248 C 176 260 144 265 120 253 L 107 201 L 102 151 Z','red',6,4.6)
        s('AB rear-view near cloth shade','M 181 123 C 193 142 193 171 188 199 L 186 251 L 195 247 L 199 193 L 195 146 Z','red_shade',7,0)
        s('AB rear-view near working sleeve','M 187 128 C 204 135 214 154 215 176 L 220 207 C 217 221 209 229 198 232 L 187 216 L 196 197 L 192 174 L 177 150 Z','red',10,4,'work arms')
        s('AB rear-view near working hand','M 200 216 C 207 213 214 218 215 226 L 214 240 L 208 247 L 202 244 L 200 233 L 196 229 Z','skin',13,2.5,'work arms')
        s('AB rear-view connected neck','M 130 91 L 176 91 L 179 119 L 158 130 L 130 117 Z','skin',9,2.7)
        # Only crown and nape are visible in this rear projection.
        s('AB rear-view crown','M 114 43 L 125 20 L 152 10 L 178 16 L 195 34 L 191 75 C 173 87 143 87 121 76 Z','hair',14,3.6)
        s('AB rear-view nape','M 123 72 C 143 80 171 81 190 72 L 186 99 C 171 110 146 111 128 99 Z','skin',15,2.8)
        s('AB rear-view hood drape','M 115 116 L 129 109 C 142 113 152 115 160 115 L 179 108 L 191 123 C 180 143 165 153 149 151 C 133 146 121 133 115 116 Z','red',18,3.7)
        s('AB rear-view hood inside fold','M 128 114 C 142 120 161 122 180 113 L 178 125 C 162 131 143 128 130 122 Z','red_shade',19,0)
    elif pose in {'kneelwork','repairkneel'}:
        # Front thigh travels forward to one raised knee. The other thigh
        # drops to the floor and its shin folds back; the heel shows its sole.
        s('AB forward bent thigh','M 126 230 C 104 235 79 252 76 274 C 75 290 82 312 81 340 L 109 343 L 117 292 C 139 285 160 274 172 253 Z','grey',1,4.6,'work legs')
        s('AB forward planted shoe','M 78 329 C 87 336 101 337 111 333 L 115 351 C 104 360 76 361 61 354 C 57 346 67 337 78 329 Z','shoe',3,3.6,'work legs')
        s('AB rear knee and folded shin','M 155 235 L 192 239 C 196 264 200 291 195 317 L 223 313 L 231 341 C 215 351 190 358 171 351 C 157 346 151 334 154 317 L 158 286 L 137 268 Z','grey',2,4.6,'work legs')
        s('AB raised rear shoe sole','M 226 304 C 236 303 247 318 254 333 C 257 342 253 350 245 352 C 235 351 226 342 218 327 C 213 317 217 308 226 304 Z','shoe',4,3.8,'work legs')
        ln('AB rear sole inset','M 228 311 C 237 315 245 328 249 340',5,1.5,'work legs')
        s('AB rear turned torso','M 116 117 C 131 107 158 110 178 119 C 193 140 196 168 192 194 L 190 244 C 171 259 146 261 125 249 L 112 190 L 104 143 Z','red',6,4.7)
        s('AB near torso shade','M 172 123 C 184 139 184 174 179 201 L 178 250 L 190 243 L 194 192 L 189 146 Z','red_shade',7,0)
        s('AB bent far sleeve','M 118 130 C 103 141 106 170 119 192 L 170 244 L 187 230 L 147 183 L 139 143 Z','red_shade',8,4.2,'work arms')
        s('AB far working grip','M 169 235 C 176 232 184 234 190 241 L 196 253 C 192 259 184 255 178 250 L 169 247 Z','skin',12,2.5,'work arms')
        s('AB near working sleeve','M 178 130 C 197 134 206 156 210 185 L 219 233 L 199 240 L 186 192 L 165 151 Z','red',10,4.2,'work arms')
        s('AB near working hand','M 200 233 C 205 228 214 230 218 237 L 223 249 L 217 258 L 211 256 L 208 250 L 204 254 L 199 247 Z','skin',13,2.5,'work arms')
        s('AB rear neck','M 130 88 L 169 86 L 174 117 L 142 127 L 127 109 Z','skin',9,2.7)
        s('AB turned rear head skin','M 120 42 C 137 28 164 30 177 43 L 184 66 L 196 83 L 190 90 L 184 91 L 181 106 C 166 115 145 112 132 99 L 120 75 Z','skin',14,3.6)
        s('AB rear crown hair','M 113 43 L 126 20 L 148 10 L 173 16 L 187 33 L 183 64 L 170 74 L 166 90 L 153 91 L 145 83 L 130 89 L 120 80 Z','hair',15,3.6)
        s('AB near ear','M 163 74 C 158 66 151 71 152 80 C 152 90 158 94 163 91 L 167 84 Z','skin',16,2.3)
        ln('AB ear folded inner','M 159 76 C 155 77 156 83 161 84',17,1.3)
        ln('AB rear profile visible eye','M 181 72 L 185 74',17,1.7)
        s('AB draped rear hood','M 120 111 C 131 106 145 111 154 112 L 175 106 L 186 123 C 179 143 163 154 148 152 C 132 147 121 133 116 119 Z','red',18,3.7)
        s('AB hood inside fold','M 126 115 C 140 120 159 121 178 113 L 176 125 C 157 131 142 128 128 122 Z','red_shade',19,0)
    elif pose=='frontkneel':
        s('AB front kneel far thigh','M 120 225 C 102 233 82 251 80 273 L 69 311 L 96 320 L 113 283 L 147 263 Z','grey',1,4.4,'work legs')
        s('AB front kneel far foot','M 65 306 L 94 311 L 98 324 C 86 332 65 329 54 322 Z','shoe',3,3.4,'work legs')
        s('AB front kneel rear knee','M 146 233 L 177 229 C 183 254 185 280 180 298 L 210 296 L 219 315 C 202 325 176 330 161 319 L 145 286 L 127 263 Z','grey',2,4.4,'work legs')
        s('AB front kneel folded shoe','M 209 290 C 220 290 230 306 227 319 L 217 324 L 207 315 L 202 301 Z','shoe',4,3.4,'work legs')
        s('AB front kneel torso','M 100 116 C 119 105 147 108 171 119 L 184 161 L 179 240 C 155 257 125 256 103 244 L 95 188 L 86 147 Z','red',6,4.6)
        s('AB front kneel right fabric','M 161 121 L 175 128 L 183 161 L 178 240 L 158 248 L 154 195 Z','red_shade',7,0)
        s('AB front kneel far sleeve','M 96 127 C 82 133 74 152 72 175 L 71 214 L 91 220 L 101 175 L 118 143 Z','red_shade',8,4,'work arms')
        s('AB tub far hand','M 72 210 L 90 215 L 90 232 L 82 239 L 73 231 Z','skin',13,2.5,'work arms')
        s('AB front kneel near sleeve','M 164 127 C 182 130 195 151 199 176 L 192 216 L 176 235 L 161 223 L 174 205 L 173 177 L 151 147 Z','red',9,4,'work arms')
        s('AB tub near hand','M 162 221 C 168 218 176 222 179 228 L 179 239 L 173 246 L 166 244 L 164 235 L 158 233 Z','skin',13,2.5,'work arms')
        s('AB front kneel neck','M 112 94 L 150 94 L 154 121 L 133 134 L 112 119 Z','skin',10,2.5)
        s('AB front hood folds','M 99 114 L 113 110 L 133 126 L 152 110 L 172 118 L 162 139 L 136 148 L 109 134 Z','red',11,3.2)
        head(d,'threequarter',(79,4,96,120),'calm',view='left3_high')
    elif pose in {'sidepush','pushstand'}:
        s('AB push far braced leg','M 149 238 L 178 254 L 156 307 L 133 367 L 106 366 L 116 305 Z','grey',1,4.8,'work legs')
        s('AB push near braced leg','M 174 246 L 206 235 L 222 293 L 251 364 L 226 376 L 189 312 L 165 285 Z','grey',2,4.8,'work legs')
        s('AB push far planted shoe','M 103 357 L 134 361 L 137 378 C 127 389 94 389 83 380 L 85 369 Z','shoe',3,3.5,'work legs')
        s('AB push near planted shoe','M 224 361 L 249 356 L 268 372 L 267 383 C 254 389 229 386 219 378 Z','shoe',3,3.5,'work legs')
        s('AB push forward tilted torso','M 107 112 C 124 105 147 111 166 127 L 187 177 L 209 239 C 194 259 168 267 149 253 L 124 204 L 94 146 Z','red',6,4.8)
        s('AB push oblique side shade','M 153 124 L 168 131 L 188 178 L 207 240 L 188 252 L 163 186 Z','red_shade',7,0)
        s('AB push continuous far arm','M 113 122 C 98 126 85 142 72 152 L 20 157 L 14 179 L 75 182 C 94 178 112 160 128 146 Z','red_shade',8,4.1,'work arms')
        s('AB push far flat palm','M 18 157 C 9 150 5 155 4 162 L 1 177 L 8 184 L 18 182 L 24 173 Z','skin',13,2.7,'work arms')
        s('AB push continuous near arm','M 150 130 C 164 143 161 164 147 181 L 112 214 C 95 225 61 229 37 225 L 28 204 L 86 194 L 119 159 L 126 140 Z','red',10,4.1,'work arms')
        s('AB push near flat palm','M 31 203 C 24 197 17 199 15 207 L 12 219 L 19 226 L 37 226 L 41 216 Z','skin',14,2.7,'work arms')
        ln('AB push finger separation','M 20 206 L 21 217 L 28 220',15,1.2,'work arms')
        s('AB push connected neck','M 102 82 L 138 80 L 149 116 L 125 129 L 104 108 Z','skin',9,2.6)
        s('AB push hood drape','M 105 107 L 123 116 L 145 104 L 163 125 C 155 144 137 151 121 139 L 99 118 Z','red',11,3.4)
        # Separate downward profile/three-quarter design; the head does not
        # rotate independently after its neck and hood have been drawn.
        if pose=='pushstand':head(d,'threequarter',(70,4,90,116),'calm',view='left3_high')
        else:head(d,'profile',(145,8,-82,101),'original')
    elif pose=='beamdangle':
        s('AB dangling far leg','M 116 242 L 147 252 L 139 312 L 124 370 L 101 371 L 109 311 Z','grey',1,4.2,'work legs')
        s('AB dangling near leg','M 146 249 L 176 242 L 176 306 L 192 373 L 167 378 L 153 317 Z','grey',2,4.2,'work legs')
        s('AB dangling far shoe','M 102 363 L 125 365 L 127 382 L 112 390 L 93 381 Z','shoe',3,3.3,'work legs')
        s('AB dangling near shoe','M 166 368 L 191 364 L 199 383 C 188 391 172 390 164 383 Z','shoe',3,3.3,'work legs')
        s('AB hanging rear torso','M 110 117 C 130 108 160 108 178 119 L 186 170 L 176 251 C 156 262 131 263 111 250 L 103 172 Z','red',6,4.4)
        s('AB supporting left sleeve','M 113 129 C 97 133 81 159 77 179 L 66 153 L 88 143 L 103 163 L 127 150 Z','red_shade',8,4,'work arms')
        s('AB supporting right sleeve','M 174 129 C 190 133 205 160 211 180 L 223 153 L 203 143 L 187 164 L 161 151 Z','red',9,4,'work arms')
        s('AB left beam grip','M 68 153 L 68 143 C 70 135 88 136 91 144 L 90 153 Z','skin',13,2.6,'work arms')
        s('AB right beam grip','M 201 153 L 201 144 C 205 136 219 136 224 144 L 223 153 Z','skin',13,2.6,'work arms')
        s('AB hanging nape','M 126 84 L 166 84 L 165 117 L 128 121 Z','skin',10,2.4)
        s('AB hanging back head','M 113 31 L 126 10 L 158 6 L 178 26 L 180 68 C 163 84 135 85 118 71 Z','hair',14,3.3)
        s('AB hanging nape skin','M 119 67 C 140 75 162 76 178 67 L 174 95 C 160 106 139 106 124 94 Z','skin',15,2.6)
        s('AB hanging hood','M 113 111 L 126 105 L 146 116 L 167 106 L 179 115 C 170 140 153 147 139 141 L 116 126 Z','red',17,3.5)
    elif pose=='beamcrouch':
        s('AB seated far folded thigh','M 97 230 C 118 218 149 204 177 196 C 190 195 197 206 195 220 L 190 263 L 172 270 L 166 229 L 126 262 L 100 265 Z','grey',1,4,'work legs')
        s('AB seated near bent leg','M 106 237 C 127 223 145 211 163 209 C 177 208 186 216 186 232 L 196 269 L 179 280 L 163 246 L 133 272 L 109 280 L 94 264 Z','grey',2,4,'work legs')
        s('AB seated far shoe','M 174 263 L 191 258 L 210 268 L 209 280 L 173 280 Z','shoe',3,3,'work legs')
        s('AB seated near shoe','M 181 267 L 196 263 L 218 275 L 216 286 L 181 285 Z','shoe',4,3,'work legs')
        s('AB seated curved torso','M 116 110 C 135 103 151 116 156 138 L 151 185 L 135 233 L 122 263 L 96 268 L 90 246 L 105 182 L 102 137 Z','red',6,4.3)
        s('AB seated side cloth','M 142 122 C 151 137 148 159 143 184 L 124 248 L 111 266 L 132 257 L 151 204 L 157 155 Z','red_shade',7,0)
        s('AB seated far working arm','M 117 128 C 121 145 131 165 146 178 L 178 191 L 172 208 L 132 195 C 111 180 100 151 102 135 Z','red_shade',8,3.6,'work arms')
        s('AB seated far hand','M 173 191 C 183 190 190 195 192 201 L 189 209 L 176 210 L 170 204 Z','skin',12,2.5,'work arms')
        s('AB seated near arm','M 144 126 C 158 137 163 155 161 175 L 197 195 L 190 212 C 170 206 151 196 142 185 L 129 147 Z','red',9,3.6,'work arms')
        s('AB seated near hand','M 193 195 C 201 191 210 198 214 204 L 211 214 L 200 216 L 190 211 Z','skin',13,2.5,'work arms')
        s('AB seated neck','M 121 82 L 150 82 L 150 112 L 130 124 L 116 108 Z','skin',10,2.4)
        s('AB seated hood','M 111 108 L 127 114 L 150 104 L 158 119 L 147 136 L 128 141 L 112 127 Z','red',11,3.2)
        head(d,'profile',(105,3,79,106),'original')
    attach(d,pose);check_construction(d)
    d.root['work_pose']=pose
    d.root['authored_layer_count']=len(d.layers)
    d.root['pose_version']='R03_AB_1'
    # The closing segment at the shoulder is an internal construction edge.
    omit_joint_closing_ink(d,[ob['shape_label'] for ob in d.layers if ob.get('shape_role')=='flat authored fill' and ('sleeve' in ob.get('shape_label','') or ' arm' in ob.get('shape_label',''))])
    return d
