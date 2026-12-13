#!/usr/bin/env python3
"""Fit a handful of display RGB colour parameters through Blender's exact OCIO view.

Numerical calibration only: no Blender execution, no scene/image rendering and
no reference-image texture. Pass the pinned Blender colour config and look.
OpenColorIO and SciPy are analysis dependencies, never render dependencies.
"""
import numpy as np
from scipy.optimize import least_squares


def make_processor(config_path):
    import PyOpenColorIO as ocio
    config=ocio.Config.CreateFromFile(str(config_path))
    group=ocio.GroupTransform()
    group.appendTransform(ocio.LookTransform(src='Linear Rec.709',dst='Linear Rec.709',
                                            looks='AgX - Medium High Contrast'))
    group.appendTransform(ocio.DisplayViewTransform(src='Linear Rec.709',display='sRGB',view='AgX'))
    return config.getProcessor(group).getDefaultCPUProcessor()


def fit_rgb(processor,target_rgb):
    target=np.asarray(target_rgb,dtype=float)/255
    def residual(logv):
        return np.asarray(processor.applyRGB(np.exp(logv).tolist()))-target
    def jacobian(logv):
        # OCIO CPU math is float32; relative differences at log(value)==0
        # otherwise collapse to zero. Fixed log steps avoid that false fit.
        columns=[]
        for axis in range(3):
            delta=np.zeros(3);delta[axis]=.001
            columns.append((residual(logv+delta)-residual(logv-delta))/.002)
        return np.stack(columns,axis=1)
    seed=np.maximum(.002,target**2.4+.011)
    candidates=[]
    for gain in (1.,4.):
        fit=least_squares(residual,np.log(seed*gain),jac=jacobian,
                          bounds=(np.log(1e-8),np.log(128)),max_nfev=120,
                          xtol=1e-9,gtol=1e-9,ftol=1e-9)
        candidates.append(fit)
        if max(abs(residual(fit.x)))<.25/255:break
    fit=min(candidates,key=lambda x:np.linalg.norm(x.fun))
    values=np.exp(fit.x)
    return {'target_rgb_255':list(map(float,target_rgb)),
            'scene_linear':values.tolist(),
            'roundtrip_rgb_255':(np.asarray(processor.applyRGB(values.tolist()))*255).tolist(),
            'maximum_channel_error_255':float(max(abs(fit.fun))*255),
            'scope':'COLOR_TRANSFORM_ROUNDTRIP_ONLY_NOT_SCENE_VISUAL_PASS'}
