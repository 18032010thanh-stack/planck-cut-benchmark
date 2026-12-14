"""Native Uphill frame author; called only by the verified two-Master worker."""
AUTHOR_READY = True


def author_frame(ctx, frame, meshink, *, master_api):
    if master_api.get('verified_frozen') is not True:
        raise RuntimeError('Both actual frozen Masters must be verified first')
    import ink
    from production.uphill_actor.author_support import Helpers
    from production.uphill_actor.driver_passenger import author_seated
    from production.uphill_actor.girl_pickup import author_girl, author_pickup
    from production.uphill_actor.hands_fragments import author_hands
    from production.uphill_actor.exterior_occupants import author_exteriors
    H=Helpers(ctx,frame,meshink,ink,master_api)
    integrated=bool(author_seated(H))
    author_hands(H)
    if 246<=frame<=265:
        H.note(**author_girl(ctx,frame,meshink,ink,H))
    if 214<=frame<=231 or 419<=frame<=454:
        H.note(**author_pickup(ctx,frame,meshink,ink,H))
    exterior=author_exteriors(H)
    if exterior['active']:
        H.note(**exterior)
    integrated=bool(exterior['requires_integrated']) or integrated
    fx=[]
    if 394<=frame<=397:
        drawing=H.load('impact_fx/candidate.py')
        fx.append(H.cel('Impact.%04d'%frame,1.,lambda:drawing.draw_impact_fx(ink,frame)))
        H.note(scope='Native impact exposure',frame=frame,
               compositing_stage='after_threshold_invert_before_typography',
               source_pixels_used=False)
    if master_api['render_mode']=='integrated_agx':
        palette=H.load('actor-color/uphill_driver_agx_palette_candidate.py')
        corrections={}
        for obj in H.objects:
            if obj.get('drawing_function') in palette.FUNCTIONS:
                changed=palette.apply(obj,ctx['scene'])
                if changed:corrections[obj.name]=changed
        H.note(scope='Explicit driver palette in unchanged AgX view',
               corrected_new_objects=corrections,
               limitation='Saturated reds remain approximate; actual canary decides visible acceptability')
    result=H.result(requires_integrated=integrated)
    result['native_fx_objects']=fx
    return result
