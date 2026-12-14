"""Observed S03 view-specific face exposures; no generated pupils or native pass."""
from __future__ import annotations
from .artwork_r01 import shape,stroke

EXPOSURES = {
    **{f:("weighted","closed") for f in (36,37,40,41,58)},
    **{f:("weighted","wide_grin") for f in (38,39,42,43,52,53,61,62,63,64,67,68,69)},
    **{f:("weighted","small_open") for f in (44,45,46)},
    **{f:("weighted","open_grin") for f in (47,48,49,50,51,54,55,59,60,65,66)},
    56:("blink","closed"),57:("blink","closed"),
}


def expression_at(frame):
    if isinstance(frame,bool) or not isinstance(frame,(int,float)) or int(frame)!=frame or int(frame) not in EXPOSURES:
        raise ValueError("S03 expression evidence covers integer source frames36--69")
    eyes,mouth=EXPOSURES[int(frame)]
    return {"eyes":eyes,"mouth":mouth,"source_frame":int(frame)}


def _fills(prefix,rows,layer):
    return [shape(prefix+" "+name,path,"ink",layer,"face") for name,path in rows]


def eyes(head,kind):
    prefix=f"S03 H{head} {kind}"
    if head==40:
        rows=[("near brow","M 222 452 C 228 449 235 451 242 453 L 242 455 C 234 453 228 453 222 454 Z"),
              ("far brow","M 250 453 L 258 452 L 258 454 L 250 455 Z")]
        eye=[("near weighted eye","M 224 459 L 240 459 L 239 462 C 237 467 226 467 224 463 Z"),
             ("far weighted eye","M 249 460 L 258 459 L 257 464 C 254 467 250 466 249 463 Z")]
    elif head==47:
        rows=[("near brow","M 239 440 C 244 438 250 440 257 441 L 257 443 C 250 442 244 442 239 442 Z"),
              ("far brow","M 265 442 L 277 442 L 277 444 L 265 444 Z")]
        eye=[("near weighted eye","M 239 447 L 255 448 L 254 451 C 250 455 242 454 240 451 Z"),
             ("far weighted eye","M 264 448 L 277 448 L 275 453 C 271 457 265 454 264 451 Z")]
        if kind=="blink":
            return _fills(prefix,rows,27)+[
                stroke(prefix+" near closed lid","M 239 448 C 245 452 252 452 257 448",28,"face",1.05),
                stroke(prefix+" far closed lid","M 264 449 C 269 453 275 452 278 448",28,"face",1.0)]
    elif head==66:
        rows=[("near brow","M 257 425 C 262 422 268 422 273 423 L 273 425 C 267 424 262 425 257 428 Z"),
              ("far brow","M 284 423 C 290 421 296 422 300 425 L 300 427 C 294 423 289 423 284 425 Z")]
        eye=[("near sideways weighted eye","M 258 432 L 274 431 L 274 434 L 272 435 L 271 438 L 275 438 L 274 440 C 268 440 262 442 259 439 Z"),
             ("far sideways weighted eye","M 282 431 L 299 430 L 299 433 L 296 434 L 295 437 L 299 437 L 299 438 C 292 440 286 440 283 438 Z")]
    elif head==67:
        rows=[("near raised brow","M 240 443 C 244 439 250 439 254 439 L 254 441 C 248 441 244 443 240 446 Z"),
              ("far raised brow","M 265 437 C 271 435 277 436 282 439 L 282 441 C 276 437 271 438 265 439 Z")]
        eye=[("near weighted eye","M 241 449 L 256 447 L 256 451 L 253 452 L 252 456 L 255 455 L 255 457 C 248 459 244 459 242 456 Z"),
             ("far weighted eye","M 264 446 L 279 443 L 279 446 L 276 448 L 275 451 L 279 450 L 279 452 C 272 454 267 455 264 452 Z")]
    else:raise ValueError("Unobserved source head view")
    if kind!="weighted":raise ValueError("Closed eyes are observed only in the H47 source view")
    return _fills(prefix,rows,27)+_fills(prefix,eye,28)


def mouth(head,key):
    prefix=f"S03 H{head} {key}";s=shape
    if head==40:
        rows=[stroke(prefix+" nose underside","M 245 471 C 248 473 250 472 252 471",29,"face",.6)]
        if key=="closed":
            return rows+[stroke(prefix+" closed mouth","M 236 475 C 242 478 249 478 252 475",30,"face",1.0),
                         stroke(prefix+" lower lip","M 243 479 L 249 479",30.1,"face",.5)]
        if key!="wide_grin":raise ValueError("Unobserved H40 mouth")
        return rows+[s(prefix+" mouth opening","M 232 472 C 238 475 246 476 252 474 C 256 472 256 476 253 479 C 249 484 237 484 233 479 Z","ink",30,"face"),
            s(prefix+" white tooth band","M 234 474 C 240 477 247 478 252 475 L 251 479 C 246 482 239 481 235 478 Z","white",31,"face")]
    if head==47:
        rows=[stroke(prefix+" nose underside","M 260 455 C 263 457 267 457 270 454",29,"face",.6)]
        if key=="closed":
            return rows+[stroke(prefix+" closed mouth","M 254 463 C 260 467 268 467 274 462",30,"face",.95),
                         stroke(prefix+" lower lip","M 261 469 L 267 468.5",30.1,"face",.5)]
        if key=="small_open":
            return rows+[s(prefix+" small speech opening","M 259 463 C 262 464 267 465 270 462 C 273 462 273 466 270 468 C 266 471 261 470 259 467 Z","ink",30,"face"),
                s(prefix+" small upper teeth","M 261 464 C 264 466 268 466 271 464 L 270 466 C 267 468 263 467 261 466 Z","white",31,"face")]
        if key not in ("open_grin","wide_grin"):raise ValueError("Unobserved H47 mouth")
        rows.append(s(prefix+" grin opening","M 247 460 C 254 463 263 465 271 461 C 276 459 277 462 275 467 C 272 474 254 475 248 468 Z","ink",30,"face"))
        if key=="wide_grin":
            rows.append(s(prefix+" broad white teeth","M 249 461 C 257 465 265 466 274 462 C 273 469 257 472 251 467 Z","white",31,"face"))
        else:
            rows.extend([s(prefix+" lower mouth cavity","M 251 467 C 258 471 267 470 273 466 L 271 471 C 264 474 256 472 252 470 Z","mouth_deep",30.3,"face"),
                s(prefix+" source tongue glimpse","M 256 470 C 261 468 267 469 269 471 L 264 472 L 259 471.5 Z","tongue",30.5,"face"),
                s(prefix+" upper tooth band","M 250 462 C 257 466 265 466 274 462 L 272 466 C 264 470 256 469 251 466 Z","white",31,"face")])
        return rows
    if head==66:
        rows=[stroke(prefix+" small nose underside","M 275 442 C 279 445 284 445 288 442",29,"face",.6)]
        if key=="closed":
            return rows+[stroke(prefix+" closed mouth","M 274 447 C 280 450 287 449 292 446",30,"face",1.0),
                         stroke(prefix+" lower lip","M 279 452 L 286 451",30.1,"face",.5)]
        if key not in ("open_grin","wide_grin"):raise ValueError("Unobserved H66 mouth")
        rows.append(s(prefix+" grin opening","M 266 446 C 274 449 284 449 292 445 C 298 442 302 443 299 448 C 294 456 277 458 268 451 Z","ink",30,"face"))
        if key=="wide_grin":
            rows.append(s(prefix+" broad tooth band","M 269 447 C 277 450 287 450 298 445 C 295 452 281 455 272 451 Z","white",31,"face"))
        else:
            rows.extend([s(prefix+" mouth lower cavity","M 272 451 C 280 454 289 451 295 448 L 291 453 C 282 456 275 454 272 453 Z","mouth_deep",30.4,"face"),
                         s(prefix+" upper tooth band","M 269 447 C 277 450 287 450 298 445 L 295 449 C 287 452 277 454 272 450 Z","white",31,"face")])
        return rows
    if head==67 and key=="wide_grin":
        return [stroke(prefix+" nose underside","M 259 458 C 263 460 268 459 271 457",29,"face",.6),
            s(prefix+" grin opening","M 249 463 C 257 466 265 465 273 462 C 278 459 281 461 278 465 C 274 471 261 474 253 469 C 250 468 249 466 249 463 Z","ink",30,"face"),
            s(prefix+" broad source tooth band","M 251 464 C 258 467 267 466 277 462 C 274 469 263 471 256 468 Z","white",31,"face")]
    raise ValueError("Unobserved source head/mouth combination")


def face(head,frame):
    state=expression_at(frame)
    return eyes(head,state["eyes"])+mouth(head,state["mouth"])
