"""R03 A+B work poses, independently drawn from joint construction.

These are new contour designs for actual film states. Final geometry consists
only of native flat Bézier fills/ink. The hidden construction never renders.
Each design keeps its own proportions at placement: no width/height fitting.
"""
from drawing import Drawing
from motion import transform_path
from pose_support import attach,check_construction

SUPPORTED={'floorcrouch','tubkneel','floorworkkneel','kneelrear','kneelwork','kneelright','machinekneel','repairkneel','frontkneel','sidepush','flywheelpush','pushstand','beamdangle','beamcrouch','beamsit'}

def authored_pose(scene,depth,pose,frame):
    from poses import head,omit_joint_closing_ink
    d=Drawing(scene,'V2 ART3 AB '+pose.upper()+' '+str(frame),depth,frame)
    def s(n,p,c,l,ink=3.8,group='work body'):
        return d.shape(n,p,c,l,group,(145,220),outline=ink)
    def ln(n,p,l,width=1.7,group='work body'):
        return d.stroke(n,p,l,width,group,(145,220))
    if pose=='floorcrouch':
        # Exact352–353 is a low rightward crouch with both knees flexed,
        # chest inclined over the thighs and forearms reaching together.
        # These continuous contours are authored for that action; neither
        # the upright frontkneel nor the rim-bound tub arms is repurposed.
        s('AB floor crouch far flexed thigh','M 129 217 C 151 218 180 228 195 242 C 206 252 208 264 199 278 L 180 307 L 175 330 L 151 333 L 150 309 L 164 274 L 136 259 L 115 242 Z','grey',1,4.1,'work legs')
        s('AB floor crouch far planted shoe','M 156 326 C 167 321 179 321 188 328 L 207 331 C 216 333 220 338 219 344 L 215 348 L 156 348 C 149 343 149 334 156 326 Z','shoe',3,3.4,'work legs')
        s('AB floor crouch near flexed thigh','M 98 216 C 116 214 142 223 164 238 C 178 246 179 258 168 271 L 139 299 L 121 327 L 91 327 L 99 296 L 119 274 L 94 260 C 83 254 78 244 80 233 Z','grey',2,4.1,'work legs')
        s('AB floor crouch near planted shoe','M 91 320 C 102 316 114 318 126 325 L 142 330 C 151 334 155 341 150 348 L 144 352 C 121 356 97 351 82 346 L 82 334 Z','shoe',4,3.5,'work legs')
        ln('AB floor crouch near instep','M 91 325 C 104 326 116 330 123 336',5,1.2,'work legs')
        s('AB floor crouch far diagonal sleeve','M 158 126 C 174 131 181 146 187 166 L 201 185 L 229 205 L 219 222 L 188 207 C 174 199 165 184 159 169 L 146 143 Z','red_shade',5.5,3.7,'work arms')
        s('AB floor crouch inclined torso','M 111 111 C 127 107 149 114 164 129 L 171 164 L 150 194 L 146 227 C 124 237 99 237 80 228 L 81 201 L 91 163 L 96 133 Z','red',6,4.3)
        s('AB floor crouch side cloth','M 106 121 L 101 156 L 94 199 L 94 229 L 81 228 L 82 200 L 92 161 L 97 132 Z','red_shade',7,0)
        s('AB floor crouch connected neck','M 143 91 L 176 94 L 178 120 L 158 133 L 135 118 Z','skin',8,2.5)
        s('AB floor crouch draped hood','M 108 108 L 132 105 L 146 115 L 162 121 L 176 113 L 181 127 L 159 144 L 135 133 L 119 122 L 112 142 L 99 130 Z','red',9,3.2)
        s('AB floor crouch near diagonal sleeve','M 121 133 C 135 131 149 142 157 158 L 174 180 L 225 207 L 217 229 L 163 208 C 146 202 132 188 121 171 L 110 150 Z','red',10,4,'work arms')
        s('AB floor crouch near sleeve light','M 129 144 C 139 147 146 157 151 169 L 170 191 L 218 213 L 215 220 L 165 201 C 149 195 138 182 130 168 L 120 150 Z','red_lit',10.5,0,'work arms')
        s('AB floor crouch far curled palm','M 222 205 C 229 202 237 205 242 212 L 244 220 L 238 225 L 232 222 L 223 218 L 218 212 Z','skin',12,2.3,'work arms')
        s('AB floor crouch near curled palm','M 218 209 C 227 207 237 214 243 221 L 246 230 L 241 236 L 235 232 L 227 232 L 219 227 L 214 219 Z','skin',13,2.4,'work arms')
        ln('AB floor crouch finger fold','M 225 215 C 231 217 236 223 237 229',14,1.1,'work arms')
        # A coherent right three-quarter face: the far eye is compressed
        # beside the nose; the near cheek, brow and mouth share one yaw.
        s('AB floor crouch near ear','M 129 60 C 120 55 118 65 124 76 L 132 82 L 136 73 Z','skin',29,2.1,'head')
        s('AB floor crouch right three quarter face','M 138 39 C 156 32 182 37 198 48 L 201 65 L 207 79 L 201 85 L 196 86 L 194 102 C 184 114 171 122 158 116 L 139 106 L 129 88 L 128 64 Z','skin',30,2.6,'head')
        s('AB floor crouch near cheek plane','M 139 43 C 151 38 163 40 175 45 L 172 66 L 178 87 L 183 110 C 174 117 164 112 153 107 L 137 91 L 130 68 Z','skin_lit',31,0,'head')
        s('AB floor crouch far jaw plane','M 196 87 L 194 101 C 187 111 176 119 166 118 L 181 107 L 189 92 Z','skin_shade',32,0,'head')
        s('AB floor crouch right crown','M 121 38 L 132 16 L 153 9 L 179 13 L 200 23 L 204 46 L 198 57 L 185 52 L 176 45 L 165 51 L 151 49 L 140 62 L 130 62 Z','hair',33,3,'head')
        s('AB floor crouch crown side','M 121 38 L 132 16 L 140 13 L 139 34 L 134 49 L 140 62 L 130 62 Z','hair_shade',34,0,'head')
        s('AB floor crouch near brow','M 148 63 C 158 61 171 64 180 68 L 179 72 C 168 68 158 67 148 68 Z','ink',35,0,'head')
        s('AB floor crouch far brow','M 190 66 L 200 69 L 201 73 L 190 71 Z','ink',35,0,'head')
        s('AB floor crouch near eye','M 149 73 L 178 76 L 177 83 C 169 86 158 84 150 82 Z','ink',36,0,'head')
        s('AB floor crouch far eye','M 191 76 L 201 78 L 200 84 L 191 84 Z','ink',36,0,'head')
        ln('AB floor crouch nose bridge','M 184 70 L 187 85 L 183 90',37,1.2,'head')
        ln('AB floor crouch nose underside','M 181 92 L 188 92',37,1,'head')
        ln('AB floor crouch working mouth','M 159 100 C 169 103 180 104 190 99',38,1.5,'head')
        ln('AB floor crouch lower lip','M 170 111 L 180 111',38,.65,'head')
        d.root['head_view']='right3_low_floor_crouch'
        d.root['floor_crouch_method']='Independent low crouch, flexed knees and continuous reaching arms; no tub rim override or part rotation'
    elif pose=='floorworkkneel':
        # The proven right-front knee and left trailing sole are reused
        # verbatim. A fixed body placement box prevents the newly reaching
        # arms from recentering or narrowing that planted lower body.
        s('AB rightward forward bent thigh','M 149 234 C 169 231 192 242 208 259 C 221 272 221 288 216 305 L 215 340 L 192 341 L 185 298 C 168 291 151 280 139 263 Z','grey',1,4.6,'work legs')
        s('AB rightward forward planted shoe','M 191 330 C 200 334 210 335 218 330 L 234 337 C 244 337 253 342 257 350 L 253 356 C 232 362 210 361 193 355 Z','shoe',3,3.6,'work legs')
        s('AB rightward grounded knee and left folded shin','M 125 235 L 159 242 C 165 264 171 291 169 317 L 164 338 C 153 351 136 355 118 351 L 86 343 L 83 316 L 121 322 L 119 286 L 112 264 Z','grey',2,4.6,'work legs')
        s('AB rightward left upturned sole','M 83 298 C 73 298 67 310 64 324 L 57 341 C 57 350 65 357 76 359 C 85 358 93 348 98 337 L 108 313 C 108 305 97 300 83 298 Z','shoe',4,3.8,'work legs')
        ln('AB rightward rear sole inset','M 83 306 C 76 308 73 318 71 327 L 65 342 C 65 348 70 351 76 352',5,1.5,'work legs')
        # A new leaning back/chest, bent upper arms and extended forearms
        # follow a low target in front/right of the knee. They do not grip
        # the tall flywheel shaft or translate the old resting wrists.
        s('AB floorwork far continuous sleeve','M 149 140 C 165 144 178 161 192 183 L 218 219 L 286 260 L 276 282 L 209 252 C 190 242 176 228 165 210 L 139 174 Z','red_shade',5.5,4,'floor far arm')
        s('AB floorwork leaning torso','M 143 134 C 163 126 185 128 206 142 L 214 172 L 200 213 L 192 244 C 173 258 146 258 125 247 L 118 218 L 129 180 L 133 151 Z','red',6,4.7)
        s('AB floorwork torso side plane','M 198 145 L 209 172 L 195 213 L 184 248 L 192 243 L 201 213 L 214 173 L 207 148 Z','red_shade',7,0)
        s('AB floorwork far working palm','M 277 261 C 284 260 291 264 296 270 L 297 278 L 291 282 L 286 278 L 278 278 L 273 272 Z','skin',12,2.5,'floor far arm')
        ln('AB floorwork far thumb fold','M 281 268 L 289 273 L 291 278',13,1.2,'floor far arm')
        s('AB floorwork near continuous sleeve','M 202 140 C 222 141 235 158 238 181 L 250 222 L 322 252 L 316 276 L 239 254 C 224 248 213 234 206 217 L 188 170 Z','red',10,4.2,'floor near arm')
        s('AB floorwork near sleeve light','M 212 151 C 225 158 229 173 231 189 L 244 232 L 317 259 L 314 267 L 242 246 C 225 240 218 221 214 205 L 200 170 Z','red_lit',10.5,0,'floor near arm')
        s('AB floorwork near working palm','M 318 253 C 326 251 335 256 341 263 L 344 272 L 338 277 L 332 273 L 327 270 L 321 270 L 316 263 Z','skin',13,2.5,'floor near arm')
        ln('AB floorwork near finger fold','M 327 259 C 332 261 336 267 337 272',14,1.2,'floor near arm')
        s('AB floorwork connected neck','M 176 112 L 213 114 L 218 139 L 185 153 L 161 138 Z','skin',9,2.7)
        # Authored rear/right/down skull: a lower crown and sloping nape
        # aim toward the floor target. No visible frontal face is required.
        s('AB floorwork coherent rear skull','M 157 73 C 176 61 210 62 230 77 L 236 96 L 243 105 L 237 112 L 231 115 L 229 127 C 211 137 190 131 172 118 L 159 99 Z','skin',14,3.5)
        s('AB floorwork lowered rear crown','M 151 55 L 160 35 L 186 26 L 216 31 L 236 48 L 232 80 C 211 93 180 96 156 85 Z','hair',15,3.6)
        s('AB floorwork crown side plane','M 217 33 L 234 49 L 230 80 C 219 87 208 90 199 91 L 202 52 Z','hair_shade',15.5,0)
        s('AB floorwork near ear','M 228 88 C 237 86 241 95 237 105 L 232 115 L 225 111 L 224 100 Z','skin',16,2.2)
        ln('AB floorwork ear fold','M 232 94 C 236 96 232 103 230 106',17,1.1)
        s('AB floorwork draped rear hood','M 146 128 L 164 118 C 178 128 192 131 204 125 L 217 137 C 208 155 191 171 171 169 C 153 164 141 147 146 128 Z','red',18,3.6)
        s('AB floorwork hood inner fold','M 158 128 C 176 138 193 140 207 132 L 207 141 C 190 150 172 144 160 136 Z','red_shade',19,0)
        d.root['placement_canvas_bbox']=[56.999995,10.000049,200.000008,349.999966]
        d.root['placement_body_basis']='Frozen c00 kneelright body-fit box; new arm reach never recenters or scales the planted legs'
        d.root['floorwork_surface_object']='R03 retained local flywheel exposed working fragment'
        d.root['floorwork_contact_method']='Fresh low working contours with projection-matched mesh targets; art-plane layer clearance is measured separately from hidden support'
    elif pose=='kneelrear':
        # F298–299 are viewed almost directly from behind. This is an
        # independently drawn projection: the front knee is raised beside
        # the pelvis and the rear shin recedes behind the upturned sole.
        # It is deliberately not an X-compressed three-quarter kneel.
        # The front knee is raised beside the pelvis. Its short visible
        # shin recedes in depth, so the far planted toe ends higher on screen
        # than the rear sole. This is a fresh bent-leg projection, not a
        # translated straight leg. Torso, rear shin/sole and grips stay fixed.
        s('AB rear-view forward bent thigh','M 120 235 C 108 236 98 245 94 257 C 90 268 94 280 105 286 L 102 296 L 127 302 L 137 282 C 137 268 144 258 152 251 Z','grey',1,4.5,'work legs')
        s('AB rear-view forward planted shoe','M 99 282 C 108 289 120 291 131 287 L 142 300 C 133 306 112 307 96 300 L 94 291 Z','shoe',3,3.6,'work legs')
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
    elif pose in {'kneelwork','kneelright','machinekneel','repairkneel'}:
        # Front thigh travels forward to one raised knee. The other thigh
        # drops to the floor and its shin folds back; the heel shows its sole.
        if pose in {'kneelright','machinekneel'}:
            # F320–321: rightward work, right front knee, left trailing shin.
            # These contours are independently drawn. The torso and both
            # working wrists below are unchanged; no reflected leg card is used.
            s('AB rightward forward bent thigh','M 149 234 C 169 231 192 242 208 259 C 221 272 221 288 216 305 L 215 340 L 192 341 L 185 298 C 168 291 151 280 139 263 Z','grey',1,4.6,'work legs')
            s('AB rightward forward planted shoe','M 191 330 C 200 334 210 335 218 330 L 234 337 C 244 337 253 342 257 350 L 253 356 C 232 362 210 361 193 355 Z','shoe',3,3.6,'work legs')
            s('AB rightward grounded knee and left folded shin','M 125 235 L 159 242 C 165 264 171 291 169 317 L 164 338 C 153 351 136 355 118 351 L 86 343 L 83 316 L 121 322 L 119 286 L 112 264 Z','grey',2,4.6,'work legs')
            s('AB rightward left upturned sole','M 83 298 C 73 298 67 310 64 324 L 57 341 C 57 350 65 357 76 359 C 85 358 93 348 98 337 L 108 313 C 108 305 97 300 83 298 Z','shoe',4,3.8,'work legs')
            ln('AB rightward rear sole inset','M 83 306 C 76 308 73 318 71 327 L 65 342 C 65 348 70 351 76 352',5,1.5,'work legs')
        else:
            s('AB forward bent thigh','M 126 230 C 104 235 79 252 76 274 C 75 290 82 312 81 340 L 109 343 L 117 292 C 139 285 160 274 172 253 Z','grey',1,4.6,'work legs')
            s('AB forward planted shoe','M 78 329 C 87 336 101 337 111 333 L 115 351 C 104 360 76 361 61 354 C 57 346 67 337 78 329 Z','shoe',3,3.6,'work legs')
            s('AB rear knee and folded shin','M 155 235 L 192 239 C 196 264 200 291 195 317 L 223 313 L 231 341 C 215 351 190 358 171 351 C 157 346 151 334 154 317 L 158 286 L 137 268 Z','grey',2,4.6,'work legs')
            s('AB raised rear shoe sole','M 226 304 C 236 303 247 318 254 333 C 257 342 253 350 245 352 C 235 351 226 342 218 327 C 213 317 217 308 226 304 Z','shoe',4,3.8,'work legs')
            ln('AB rear sole inset','M 228 311 C 237 315 245 328 249 340',5,1.5,'work legs')
        s('AB rear turned torso','M 116 117 C 131 107 158 110 178 119 C 193 140 196 168 192 194 L 190 244 C 171 259 146 261 125 249 L 112 190 L 104 143 Z','red',6,4.7)
        s('AB near torso shade','M 172 123 C 184 139 184 174 179 201 L 178 250 L 190 243 L 194 192 L 189 146 Z','red_shade',7,0)
        if pose=='machinekneel':
            # Exact366 raises the near palm at chest height, with the far
            # hand across the waist. No hand is stretched to the distant
            # foreground engine. These bent sleeves and palms are authored
            # for this gesture; the established rightward knee is reused.
            s('AB machine kneel far bent sleeve','M 118 130 C 104 141 108 165 120 182 L 170 214 L 189 205 L 185 190 L 146 170 L 139 143 Z','red_shade',8,4.2,'work arms')
            s('AB machine kneel far resting palm','M 181 191 C 192 189 201 195 207 202 L 214 208 C 213 214 206 217 201 213 L 189 206 L 181 209 L 175 201 Z','skin',12,2.5,'work arms')
            s('AB machine kneel near bent sleeve','M 178 130 C 192 127 205 138 207 153 L 209 180 L 227 160 L 242 173 L 222 203 C 212 216 194 220 184 209 L 178 183 L 169 153 Z','red',10,4.2,'work arms')
            s('AB machine kneel raised palm','M 226 160 L 236 150 L 248 138 C 252 135 256 137 255 141 L 247 153 L 258 146 C 262 145 264 148 261 152 L 247 166 L 243 177 L 231 175 Z','skin',13,2.5,'work arms')
            ln('AB machine kneel thumb web','M 236 160 L 243 156 L 247 153',14,1.2,'work arms')
        else:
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
    elif pose in {'frontkneel','tubkneel'}:
        s('AB front kneel far thigh','M 120 225 C 102 233 82 251 80 273 L 69 311 L 96 320 L 113 283 L 147 263 Z','grey',1,4.4,'work legs')
        s('AB front kneel far foot','M 65 306 L 94 311 L 98 324 C 86 332 65 329 54 322 Z','shoe',3,3.4,'work legs')
        s('AB front kneel rear knee','M 146 233 L 177 229 C 183 254 185 280 180 298 L 210 296 L 219 315 C 202 325 176 330 161 319 L 145 286 L 127 263 Z','grey',2,4.4,'work legs')
        s('AB front kneel folded shoe','M 209 290 C 220 290 230 306 227 319 L 217 324 L 207 315 L 202 301 Z','shoe',4,3.4,'work legs')
        s('AB front kneel torso','M 100 116 C 119 105 147 108 171 119 L 184 161 L 179 240 C 155 257 125 256 103 244 L 95 188 L 86 147 Z','red',6,4.6)
        s('AB front kneel right fabric','M 161 121 L 175 128 L 183 161 L 178 240 L 158 248 L 154 195 Z','red_shade',7,0)
        if pose=='tubkneel':
            # Fresh continuous bent arms finish on the real upper/back rim.
            # Their flat artwork is depth-bound to that visible exterior;
            # the validated bowed head, torso and planted legs stay intact.
            s('AB tub rim far continuous sleeve','M 96 127 C 81 132 71 149 71 167 L 73 185 C 76 195 80 198 89 198 L 98 192 L 90 179 L 91 160 L 113 142 Z','red_shade',8,4,'tub far arm')
            s('AB tub rim far cupped palm','M 76 189 C 82 187 89 192 92 199 L 90 207 L 84 209 L 78 206 L 74 202 Z','skin',13,2.5,'tub far arm')
            ln('AB tub rim far finger fold','M 80 194 C 86 195 88 201 86 205',14,1.1,'tub far arm')
            s('AB tub rim near continuous sleeve','M 164 127 C 183 132 198 150 201 168 C 204 184 197 194 185 201 L 174 205 L 161 194 L 174 181 L 177 166 L 151 147 Z','red',9,4,'tub near arm')
            s('AB tub rim near cupped palm','M 163 193 C 170 190 178 194 181 201 L 181 210 L 175 215 L 168 213 L 165 206 L 158 204 Z','skin',13,2.5,'tub near arm')
            ln('AB tub rim near thumb web','M 165 198 L 173 203 L 175 210',14,1.1,'tub near arm')
        else:
            s('AB front kneel far sleeve','M 96 127 C 82 133 74 152 72 175 L 71 214 L 91 220 L 101 175 L 118 143 Z','red_shade',8,4,'work arms')
            s('AB tub far hand','M 72 210 L 90 215 L 90 232 L 82 239 L 73 231 Z','skin',13,2.5,'work arms')
            s('AB front kneel near sleeve','M 164 127 C 182 130 195 151 199 176 L 192 216 L 176 235 L 161 223 L 174 205 L 173 177 L 151 147 Z','red',9,4,'work arms')
            s('AB tub near hand','M 162 221 C 168 218 176 222 179 228 L 179 239 L 173 246 L 166 244 L 164 235 L 158 233 Z','skin',13,2.5,'work arms')
        tub_down=frame in (310,311)
        neck_path=('M 115 101 L 147 103 L 154 121 L 133 134 L 112 119 Z' if tub_down else
                   'M 112 94 L 150 94 L 154 121 L 133 134 L 112 119 Z')
        s('AB front kneel neck',neck_path,'skin',10,2.5)
        s('AB front hood folds','M 99 114 L 113 110 L 133 126 L 152 110 L 172 118 L 162 139 L 136 148 L 109 134 Z','red',11,3.2)
        if tub_down:
            # Exact310–311 has a broad near eye at screen left, a compressed
            # far eye at screen right, and a downward forehead/chin axis.
            # The low-sweep down-view has the opposite yaw, so this projection
            # is separately authored, not mirrored or rotated from that head.
            # Native units remain1:1; crown top preserves the old body fit.
            def ts(n,p,c,l,ink=0):return s('AB tub downward '+n,p,c,l,ink,'head')
            def tl(n,p,l,width=1.2):return ln('AB tub downward '+n,p,l,width,'head')
            ts('near ear','M 98 68 C 91 65 91 75 96 84 L 102 87 L 103 79 Z','skin',30,1.7)
            ts('face','M 109 48 C 126 43 148 48 163 56 L 168 72 C 167 92 158 107 145 117 C 136 124 126 119 115 111 L 101 97 L 97 79 L 101 61 Z','skin',31,2.2)
            ts('near cheek plane','M 106 52 C 115 48 124 49 132 53 L 130 78 L 137 99 L 143 115 C 134 117 125 110 115 101 L 103 84 Z','skin_lit',32)
            ts('far jaw plane','M 164 82 L 157 99 L 147 113 L 140 118 C 151 108 158 96 164 82 Z','skin_shade',33)
            ts('crown','M 95 31 L 108 5.95955 C 126 7 145 14 164 23 L 175 43 L 170 65 L 158 64 L 151 51 L 140 54 L 128 49 L 117 51 L 109 67 L 98 64 Z','hair',34,2.3)
            ts('near hair side','M 95 31 L 108 5.95955 L 112 28 L 106 50 L 109 67 L 98 64 Z','hair_shade',35)
            ts('near brow','M 108 68 C 118 67 129 71 138 74 L 136 77 C 126 74 116 72 108 72 Z','ink',36)
            ts('far brow','M 148 73 L 161 75 L 162 79 L 149 77 Z','ink',36)
            ts('near eye','M 109 77 L 134 81 L 132 88 C 124 90 115 87 111 85 Z','ink',37)
            ts('far eye','M 148 82 L 162 83 L 160 90 L 149 89 Z','ink',37)
            tl('nose bridge','M 143 77 L 145 88 L 142 94',38,1.1)
            tl('nose underside','M 141 96 L 147 96',38,.9)
            tl('closed working mouth','M 120 99 C 130 108 145 109 155 102',39,1.25)
            tl('lower lip','M 135 113 L 146 113',39,.55)
            d.root['head_view']='right3_down_work_tub'
            d.root['head_view_method']='Independently authored rightward downward projection in native units; no rotation, mirroring or nonuniform scale'
            d.root['gaze_target']='hands over the barrel or tub at310–311'
            d.root['face_structure']={'near_eye_side':'left','eye_silhouettes':2,'nose_axis':143.0,'mouth_axis':139.0}
        else:
            head(d,'threequarter',(79,4,96,120),'calm',view='left3_high')
    elif pose=='flywheelpush':
        # F308–309 keeps the narrow feet but bows toward the flywheel. The
        # longer reach is drawn in the forearms and connected neck/shoulder
        # construction, not obtained by stretching the complete character.
        s('AB flywheel far supporting leg','M 92 205 L 117 214 L 111 290 L 96 367 L 75 367 L 79 291 Z','grey',1,4.6,'work legs')
        s('AB flywheel near supporting leg','M 111 215 L 138 207 L 144 286 L 134 367 L 111 374 L 108 304 L 101 248 Z','grey',2,4.6,'work legs')
        s('AB flywheel far planted shoe','M 74 359 L 96 361 L 97 380 C 88 389 64 388 58 380 L 60 368 Z','shoe',3,3.5,'work legs')
        s('AB flywheel near planted shoe','M 110 364 L 133 358 L 147 372 L 146 384 C 136 390 114 389 106 381 Z','shoe',4,3.5,'work legs')
        s('AB flywheel compact working torso','M 77 104 C 92 103 112 107 121 121 L 138 164 L 140 210 C 124 224 105 226 86 217 L 80 185 L 71 146 L 63 117 Z','red',6,4.6)
        s('AB flywheel oblique side cloth','M 115 116 L 125 130 L 140 165 L 140 210 L 123 219 L 122 175 L 105 135 Z','red_shade',7,0)
        s('AB flywheel far reaching arm','M 82 110 C 64 110 43 131 30 136 L -44 133 L -47 156 L 25 162 C 49 158 69 142 95 130 Z','red_shade',8,4,'work arms')
        s('AB flywheel far pressing palm','M -43 133 C -50 130 -55 137 -54 143 L -54 156 L -48 163 L -39 160 L -34 148 Z','skin',13,2.6,'work arms')
        s('AB flywheel near reaching arm','M 106 118 C 119 130 117 145 104 157 L 65 170 C 37 173 -6 170 -41 166 L -44 144 L 39 142 L 74 130 L 92 118 Z','red',10,4,'work arms')
        s('AB flywheel near pressing palm','M -41 144 C -49 142 -53 149 -50 157 L -49 164 L -41 171 L -29 168 L -25 157 Z','skin',14,2.6,'work arms')
        ln('AB flywheel pressing finger fold','M -44 150 L -43 160 L -34 163',15,1.2,'work arms')
        s('AB flywheel bowed connected neck','M 61 91 L 88 89 L 113 118 L 91 132 L 68 112 Z','skin',9,2.5)
        s('AB flywheel shoulder hood','M 75 107 L 91 113 L 110 104 L 129 120 C 121 139 102 145 87 132 L 68 121 Z','red',11,3.3)
        head(d,'profile',(92,5,-105,106.45833333333333),'original')
    elif pose=='sidepush':
        # Distant F300–302 action is a compact left profile. Its shoulders,
        # hips, feet and forearms are drawn in this projection; the wider
        # three-quarter push below cannot be squeezed to obtain this view.
        s('AB profile push far supporting leg','M 90 236 L 118 246 L 111 298 L 96 367 L 75 367 L 79 299 Z','grey',1,4.6,'work legs')
        s('AB profile push near supporting leg','M 111 247 L 139 236 L 144 290 L 134 367 L 111 374 L 108 313 L 101 278 Z','grey',2,4.6,'work legs')
        s('AB profile push far planted shoe','M 74 359 L 96 361 L 97 380 C 88 389 64 388 58 380 L 60 368 Z','shoe',3,3.5,'work legs')
        s('AB profile push near planted shoe','M 110 364 L 133 358 L 147 372 L 146 384 C 136 390 114 389 106 381 Z','shoe',4,3.5,'work legs')
        s('AB compact profile push torso','M 77 104 C 92 103 112 109 121 124 L 139 175 L 140 240 C 124 254 104 258 85 248 L 80 211 L 71 160 L 63 122 Z','red',6,4.6)
        s('AB compact profile side cloth','M 115 119 L 124 133 L 140 178 L 140 240 L 123 249 L 122 197 L 105 141 Z','red_shade',7,0)
        s('AB compact profile far push arm','M 82 117 C 64 115 47 137 30 142 L 9 141 L 5 167 L 40 171 C 61 164 77 147 95 136 Z','red_shade',8,4,'work arms')
        s('AB compact profile far contact palm','M 10 140 C 4 140 -1 145 0 149 L 1 163 L 7 169 L 18 167 L 21 155 Z','skin',13,2.6,'work arms')
        s('AB compact profile near push arm','M 106 125 C 119 137 117 151 105 160 L 76 175 C 55 178 27 176 10 173 L 10 151 L 62 149 L 87 135 L 92 125 Z','red',10,4,'work arms')
        s('AB compact profile near contact palm','M 13 151 C 5 150 5 157 6 163 L 7 168 L 13 176 L 26 174 L 30 164 Z','skin',14,2.6,'work arms')
        ln('AB compact profile contact finger fold','M 13 158 L 13 168 L 20 170',15,1.2,'work arms')
        s('AB compact profile connected neck','M 81 73 L 111 73 L 118 110 L 96 123 L 83 103 Z','skin',9,2.5)
        s('AB compact profile hood drape','M 76 105 L 91 112 L 112 103 L 129 122 C 119 141 102 145 87 131 L 69 119 Z','red',11,3.3)
        # Accepted profile head, uniformly sized (72:73 source construction).
        head(d,'profile',(132,5,-78,79.08333333333333),'original')
    elif pose=='pushstand':
        # Close F303–305 has both shoes below the hips. The far shin is a
        # separate contour that keeps this narrow bracing stance.
        s('AB push far braced leg','M 149 238 L 178 254 L 179 305 L 199 365 L 174 375 L 154 319 L 141 286 Z','grey',1,4.8,'work legs')
        s('AB push near braced leg','M 174 246 L 206 235 L 222 293 L 251 364 L 226 376 L 189 312 L 165 285 Z','grey',2,4.8,'work legs')
        s('AB push far planted shoe','M 176 359 L 199 360 L 211 374 L 210 383 C 199 391 177 388 167 382 L 164 370 Z','shoe',3,3.5,'work legs')
        s('AB push near planted shoe','M 224 361 L 249 356 L 268 372 L 267 383 C 254 389 229 386 219 378 Z','shoe',3,3.5,'work legs')
        s('AB push forward tilted torso','M 107 112 C 124 105 147 111 166 127 L 187 177 L 209 239 C 194 259 168 267 149 253 L 124 204 L 94 146 Z','red',6,4.8)
        s('AB push oblique side shade','M 153 124 L 168 131 L 188 178 L 207 240 L 188 252 L 163 186 Z','red_shade',7,0)
        # Actual F305 revealed that the old grip aimed at a recessed car
        # panel behind the outer body lip. These are fresh diagonal sleeve
        # and pressed-palm drawings. The native support binder places their
        # flat artwork at the real exterior contact depth without changing
        # the screen projection, torso, feet, or the intact car.
        s('AB exterior push far continuous sleeve','M 110 145 C 94 151 74 158 50 169 L 25 188 L 19 204 L 12 201 L 14 184 L 35 155 C 59 144 81 133 99 132 Z','red_shade',8,4.1,'push exterior far arm')
        s('AB exterior push far pressed palm','M 18 189 C 12 186 6 189 4 195 L 1 201 C 1 205 5 208 9 208 L 18 204 L 22 197 Z','skin',13,2.7,'push exterior far arm')
        s('AB exterior push near continuous sleeve','M 164 145 C 172 150 172 161 166 173 C 153 189 135 204 121 213 L 109 216 L 98 206 C 117 191 136 176 145 160 L 149 148 Z','red',10,4.1,'push exterior near arm')
        s('AB exterior push near pressed palm','M 104 200 C 99 199 95 202 96 206 L 103 213 C 107 217 114 217 119 214 L 123 208 L 118 202 L 111 201 Z','skin',14,2.7,'push exterior near arm')
        ln('AB exterior push near finger fold','M 102 204 L 109 211 L 118 210',15,1.2,'push exterior near arm')
        s('AB push bowed connected neck','M 132 99 L 161 91 L 172 123 L 147 140 L 126 126 Z','skin',9,2.6)
        s('AB push bowed hood drape','M 108 116 L 126 127 L 155 113 L 174 130 C 164 149 149 155 130 145 L 104 126 Z','red',11,3.4)
        # F303–305 looks down at the car contact, not toward the viewer.
        # Reuse the genuinely downward view authored for low sweep, at one
        # uniform scale, with this pose's separately connected neck/hood.
        # The crown, face axis and jaw are the drawn view; no group rotation
        # or anisotropic head scaling is used to manufacture a pitch.
        def head_xy(a,b):return 55+1.2*a,4+1.2*b
        def hs(n,p,c,l,ink=0):return s('AB push '+n,transform_path(p,head_xy),c,l,ink*1.2,'head')
        def hl(n,p,l,width=1.4):return ln('AB push '+n,transform_path(p,head_xy),l,width*1.2,'head')
        hs('down-view near ear','M 99 50 C 108 44 114 52 110 63 L 104 73 L 99 68 Z','skin',16,2.3)
        hs('down-view face','M 23 40 C 36 35 56 32 77 33 L 99 42 L 107 58 C 106 75 94 86 79 93 L 60 103 C 51 105 43 99 38 91 L 28 72 L 20 53 Z','skin',17,3.5)
        hs('down-view face plane','M 25 43 L 47 43 L 58 47 L 53 75 L 62 97 L 55 101 C 45 95 39 90 36 79 L 27 58 Z','skin_lit',18)
        hs('down-view jaw plane','M 97 71 L 85 79 L 75 95 L 63 101 L 70 95 C 84 85 92 78 97 71 Z','skin_shade',19)
        hs('lowered crown','M 10 29 L 18 12 L 61 0 L 91 5 L 111 26 L 108 52 L 97 60 L 89 51 L 89 37 L 72 42 L 58 45 L 46 41 L 25 47 L 17 43 Z','hair',20,3.8)
        hs('crown side plane','M 91 5 L 111 26 L 108 52 L 97 60 L 89 51 L 89 37 Z','hair_shade',21)
        hs('far working brow','M 30 56 L 40 54 L 45 56 L 45 59 L 32 59 Z','ink',23)
        hs('near working brow','M 52 54 L 82 48 L 91 52 L 79 53 L 55 58 Z','ink',23)
        hs('far downward eye','M 31 62 L 43 60 L 46 64 L 45 71 L 36 72 L 33 68 Z','ink',24)
        hs('near downward eye','M 55 61 L 82 56 L 89 60 L 84 67 L 62 69 L 57 66 Z','ink',24)
        hl('working nose bridge','M 45 59 L 42 70 L 44 77',25)
        hl('nose underside','M 44 78 C 49 79 53 78 57 76',25,1.3)
        hl('closed working mouth','M 49 85 C 58 89 69 86 78 80',25,1.6)
        hl('lower lip','M 58 93 L 66 92',25,.6)
        d.root['head_view_method']='Existing authored downward view, uniformly sized; new connected push neck and hood; face looks toward hand/car contact.'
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
    elif pose=='beamsit':
        # F341–342 is a rear view seated on the distant beam, with shins
        # hanging below its front edge. The older profile crouch describes
        # a different load-bearing structure and cannot represent this pose.
        s('AB rear seat foreshortened far thigh','M 115 225 C 133 224 148 230 153 244 L 143 275 L 122 274 L 111 250 Z','grey',1,4,'work legs')
        s('AB rear seat far hanging shin','M 122 263 L 143 266 L 143 318 L 136 367 L 115 365 L 117 314 Z','grey',2,4,'work legs')
        s('AB rear seat foreshortened near thigh','M 151 230 L 179 226 C 190 234 192 250 185 265 L 170 280 L 148 269 L 141 251 Z','grey',3,4,'work legs')
        s('AB rear seat near hanging shin','M 153 267 L 176 269 L 180 315 L 181 368 L 158 371 L 151 317 Z','grey',4,4,'work legs')
        s('AB rear seat far shoe','M 113 358 L 137 360 L 138 379 C 129 388 111 387 105 379 L 107 369 Z','shoe',5,3.3,'work legs')
        s('AB rear seat near shoe','M 157 361 L 179 358 L 192 372 L 192 383 C 180 390 163 388 155 380 Z','shoe',6,3.3,'work legs')
        s('AB rear seat back torso','M 111 116 C 132 107 160 108 181 118 L 189 159 L 183 201 L 181 238 C 161 253 134 255 114 242 L 107 202 L 103 156 Z','red',7,4.5)
        s('AB rear seat side cloth','M 172 120 L 183 127 L 189 159 L 182 238 L 169 246 L 169 198 L 175 157 Z','red_shade',8,0)
        s('AB rear seat far balancing sleeve','M 113 127 C 97 133 95 155 99 178 L 105 224 L 122 230 L 122 208 L 118 169 L 127 144 Z','red_shade',9,3.8,'work arms')
        s('AB rear seat far supporting hand','M 105 220 L 120 223 L 124 234 L 121 245 L 108 247 L 102 239 Z','skin',13,2.5,'work arms')
        s('AB rear seat near balancing sleeve','M 179 128 C 195 135 201 155 198 178 L 193 224 L 176 232 L 173 215 L 181 174 L 166 146 Z','red',10,3.8,'work arms')
        s('AB rear seat near supporting hand','M 177 222 L 192 220 L 196 231 L 192 244 L 178 247 L 172 240 Z','skin',14,2.5,'work arms')
        s('AB rear seat connected nape','M 128 90 L 171 90 L 174 118 L 153 131 L 127 116 Z','skin',11,2.7)
        s('AB rear seat crown','M 111 41 L 122 20 L 149 10 L 176 16 L 193 34 L 189 74 C 170 87 141 87 119 75 Z','hair',15,3.6)
        s('AB rear seat visible nape','M 121 71 C 142 80 169 81 188 71 L 184 98 C 169 109 145 110 126 98 Z','skin',16,2.8)
        s('AB rear seat draped hood','M 113 114 L 127 107 C 141 112 151 115 158 114 L 177 107 L 190 121 C 178 142 163 152 148 150 C 132 145 119 132 113 114 Z','red',18,3.7)
        s('AB rear seat hood inner fold','M 126 113 C 140 119 159 121 179 112 L 176 124 C 160 130 141 127 128 121 Z','red_shade',19,0)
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
    if pose=='frontkneel' and frame in (310,311):
        d.root['construction_view']='front right three quarter, head bowed toward both working hands'
    d.root['work_pose']=pose
    d.root['authored_layer_count']=len(d.layers)
    d.root['pose_version']='R03_AB_1'
    # The closing segment at the shoulder is an internal construction edge.
    omit_joint_closing_ink(d,[ob['shape_label'] for ob in d.layers if ob.get('shape_role')=='flat authored fill' and ('sleeve' in ob.get('shape_label','') or ' arm' in ob.get('shape_label',''))])
    return d
