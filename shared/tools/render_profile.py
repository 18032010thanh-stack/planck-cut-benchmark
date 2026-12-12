"""Common sampling and compute controls for the two independent asset methods.

Lighting, camera and material choices remain variant owned. This profile changes
neither geometry nor image resolution. Local preliminary probes predating this
profile are diagnostic, and are not used as a controlled final cost comparison.
"""
def apply_cycles_profile(scene, samples=32, denoise=True, threads=4):
    scene.render.threads_mode='FIXED'
    scene.render.threads=int(threads)
    scene.render.use_persistent_data=True
    if scene.render.engine != 'CYCLES':
        return {'engine':scene.render.engine,'threads':int(threads)}
    cycles=scene.cycles
    cycles.device='CPU'
    cycles.samples=int(samples)
    cycles.use_adaptive_sampling=True
    cycles.adaptive_threshold=0.03
    cycles.adaptive_min_samples=min(8,int(samples))
    cycles.use_denoising=bool(denoise)
    if denoise:
        cycles.denoiser='OPENIMAGEDENOISE'
        cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
        cycles.denoising_prefilter='ACCURATE'
    cycles.max_bounces=12
    cycles.diffuse_bounces=4
    cycles.glossy_bounces=4
    cycles.transmission_bounces=12
    cycles.transparent_max_bounces=16
    cycles.seed=120126
    cycles.use_animated_seed=False
    profile={'engine':'CYCLES','device':'CPU','samples_max':int(samples),
             'adaptive_threshold':0.03,'adaptive_min_samples':min(8,int(samples)),
             'denoise':bool(denoise),'denoiser':'OPENIMAGEDENOISE' if denoise else None,
             'denoising_prefilter':'ACCURATE' if denoise else None,'threads':int(threads),
             'persistent_data':True,'max_bounces':12,'diffuse_bounces':4,
             'glossy_bounces':4,'transmission_bounces':12,'transparent_max_bounces':16,
             'seed':120126,'animated_seed':False}
    scene['controlled_render_profile']=str(profile)
    return profile
