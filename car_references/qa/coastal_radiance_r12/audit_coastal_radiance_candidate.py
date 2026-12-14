"""Reproduce sparse OCIO calibration and interval/preservation checks, no render.

Reference PNGs are private measurement inputs. Only scalar coefficients,
statistics and a clearly labelled scientific profile chart are written here.
No source pixels enter a production texture, mask, compositor or video frame.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy.optimize import least_squares,minimize_scalar
from scipy.special import expit,logit

ROOT=Path(__file__).resolve().parents[3]
RUNTIME=Path('/workspace/scratch/3b41a2ea166a/research/color_runtime')
CONFIG=Path('/workspace/scratch/3b41a2ea166a/research/coastal_sky/config.ocio')
CONFIG_SHA='6a072a5e34fb520a35ee858b3b46271504ddd325fc112d2a78a8be75ea333f56'
ACTUAL=ROOT/'car_references/qa/coastal_actual_r12/ACTUAL_Q_AUDIT.json'
ACTUAL_SHA='df28a05222df850106e0d0f572d09abffdf4dfdc5d18b18e55344088388906cc'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ocio-runtime',type=Path,default=RUNTIME)
    parser.add_argument('--ocio-config',type=Path,default=CONFIG)
    parser.add_argument('--actual-q-audit',type=Path,default=ACTUAL)
    parser.add_argument('--output',type=Path,default=Path(__file__).with_name('RADIANCE_CANDIDATE_PROOF.json'))
    parser.add_argument('--chart',type=Path,default=Path(__file__).with_name('HALO_PROFILE_MODEL.png'))
    args=parser.parse_args()
    sys.path[:0]=[str(args.ocio_runtime),str(ROOT)]
    from car_references.video01 import coastal_radiance_refinement as m
    from car_references.video01.beach_camera_refinement import pixel_ray
    from car_references.video01.coastal_palette import palette_for_frame
    from car_references.video01.cloud_structure_refinement import remap_palette_altitudes
    from car_references.video01.layered_cloud_refinement import plane_coordinates,low_bank_envelope,radiance_multiplier
    from car_references.infra.fit_display_color import make_processor,fit_rgb
    assert sha(args.ocio_config)==CONFIG_SHA and sha(args.actual_q_audit)==ACTUAL_SHA
    actual=json.loads(args.actual_q_audit.read_text());processor=make_processor(args.ocio_config)
    source={};witnesses={}
    for row in actual['frames']:
        f=row['frame'];path=Path(row['source_path'])
        assert sha(path)==row['source_png_sha256']
        rgb=np.asarray(Image.open(path).convert('RGB'))
        assert rgb.shape==(1920,1080,3) and hashlib.sha256(rgb.tobytes()).hexdigest()==row['source_RGB_sha256']
        source[f]=rgb;witnesses[f]={'source_png_sha256':sha(path),'native_Q_png_sha256':row['native_png_sha256']}
    def display(rgb):return np.asarray(processor.applyRGB(np.asarray(rgb,dtype=float).tolist()))*255.
    def display_rows(rows):return np.array([display(row) for row in rows])
    def jacobian(fn,q):
        return np.stack([(fn(q+np.eye(len(q))[i]*.001)-fn(q-np.eye(len(q))[i]*.001))/.002 for i in range(len(q))],axis=1)
    halo=[];plotdata=[]
    for row in actual['frames'][:2]:
        f=row['frame'];profile=row['solar_profile']['source']
        all_x=np.asarray(profile['offset_source_px']);all_rgb=np.asarray(profile['median_display_RGB8'])
        center=profile['source_coordinate_centre'];valid=(abs(all_x)>=19)&(abs(all_x)<=190)&((all_x.astype(int)%4)==0)
        x=all_x[valid];target=all_rgb[valid]
        direction=np.asarray(m.radiance_state(f)['solar_direction'])
        rays=np.array([pixel_ray((center[0]+dx,center[1]),f,True) for dx in x]);theta2=2.*(1.-rays@direction)
        base=np.asarray(fit_rgb(processor,np.median(target[abs(x)>=150],axis=0))['scene_linear'])
        def fitted(q):
            c=np.exp(q[:3]);a=np.exp(q[3:6]);sigma=np.exp(q[6])
            return display_rows(c+np.exp(-theta2[:,None]/(2.*sigma*sigma))*a)
        def residual(q):return (fitted(q)-target).ravel()
        fit=least_squares(residual,np.log(np.r_[base,[1.5,2.,3.],.025]),jac=lambda q:jacobian(residual,q),
            bounds=(np.log([.00001]*6+[.005]),np.log([15.]*3+[40.]*3+[.10])),
            loss='soft_l1',f_scale=3.,max_nfev=150)
        parameters=np.exp(fit.x)
        assert max(abs(parameters[:3]-np.asarray(m.HALO_BASELINE_RGB[f])))<1e-6
        two_valid=(abs(all_x)>=16)&(abs(all_x)<=190)&((all_x.astype(int)%2)==0)
        two_x=all_x[two_valid];two_target=all_rgb[two_valid]
        two_rays=np.array([pixel_ray((center[0]+dx,center[1]),f,True) for dx in two_x])
        two_theta2=2.*(1.-two_rays@direction)
        baseline=np.asarray(m.HALO_BASELINE_RGB[f])
        cap=(9.5-1.35*baseline)/(1.-.35/2.4)
        def unpack(q):
            total=expit(q[:3])*cap;compact=total*expit(q[3:6])
            return total-compact,compact,np.exp(q[6]),np.exp(q[7])
        def two_output(q):
            wide,compact,sw,sc=unpack(q)
            return display_rows(baseline+wide*np.exp(-two_theta2[:,None]/(2.*sw*sw))+
                                compact*np.exp(-two_theta2[:,None]/(2.*sc*sc)))
        def two_residual(q):return (two_output(q)-two_target).ravel()
        two_fit=least_squares(two_residual,np.r_[logit([.95,.95,.85]),logit([.15,.35,.65]),np.log([.025,.01])],
            jac=lambda q:jacobian(two_residual,q),
            bounds=(np.r_[[-10.]*6,np.log([.018,.003])],np.r_[[10.]*6,np.log([.06,.018])]),
            loss='soft_l1',f_scale=2.,max_nfev=250)
        wide,compact,sw,sc=unpack(two_fit.x)
        for index,(amp,sig) in enumerate(((wide,sw),(compact,sc))):
            assert max(abs(amp-np.array(m.HALO_LOBES[f][index]['amplitude'])))<.001
            assert abs(sig-m.HALO_LOBES[f][index]['sigma_radians'])<1e-6
        pure=np.array([m.radiance_rgb(f,pixel_ray((center[0]+dx,center[1]),f,True),0.,0.,0.,0.) for dx in all_x])
        pure_display=display_rows(pure)
        q_native=np.asarray(row['solar_profile']['native']['median_display_RGB8'])
        # Existing native data uses its fitted centre; common offsets compare
        # width/colour profiles, not a claim of identical centre registration.
        halo.append({'frame':f,'single_lobe_source_fit_samples':int(valid.sum()),'single_lobe_central_exclusion_source_px':19,
            'fitted_clear_linear':parameters[:3].tolist(),'fitted_halo_amplitude':parameters[3:6].tolist(),
            'sigma_radians':float(parameters[6]),'sigma_degrees':float(math.degrees(parameters[6])),
            'single_lobe_fit_display_RMSE_RGB8':float(np.sqrt(np.mean(residual(fit.x)**2))),
            'selected_two_lobe_fit':{'samples':int(two_valid.sum()),'central_exclusion_source_px':16,
                'fixed_clear_linear':baseline.tolist(),'wide_amplitude':wide.tolist(),'compact_amplitude':compact.tolist(),
                'sigma_wide_radians':float(sw),'sigma_compact_radians':float(sc),
                'display_RMSE_RGB8':float(np.sqrt(np.mean(two_residual(two_fit.x)**2))),
                'coupled_high_transfer_peak_budget':9.5,'all_amplitudes_nonnegative':True},
            'fitted_row_peak_component_without_sun_geometry':float(max(parameters[:3]+parameters[3:6])),
            'frozen_module_clear_curve_plus_halo_annulus_display_RMSE':float(np.sqrt(np.mean((pure_display[two_valid]-two_target)**2))),
            'actual_Q_same_offsets_annulus_display_RMSE':float(np.sqrt(np.mean((q_native[valid]-target)**2))),
            'limits':'Pure zero-cloud background transfer excludes native sun sphere, Fog Glow, Monte Carlo and image sampling; this is not a rendered improvement score'})
        plotdata.append((f,all_x,all_rgb,q_native,pure_display))
    clear_rows=[]
    for f,y,spans in ((300,520,((280,330),(630,680))),
                      (300,610,((280,330),(630,680))),
                      (309,610,((370,420),(720,770))),
                      (309,780,((370,420),))):
        samples=np.concatenate([source[f][y-4:y+5,x0:x1].reshape(-1,3) for x0,x1 in spans])
        target=np.median(samples,axis=0);fit=fit_rgb(processor,target)
        coefficient=m.CLEAR_OVERRIDES[f][y]
        assert max(abs(display(coefficient)-target))<.001
        clear_rows.append({'frame':f,'rectangles_source_px':[[x0,y-4,x1,y+5] for x0,x1 in spans],
            'target_median_RGB8':target.tolist(),'p10_p90_RGB8':np.percentile(samples,[10,90],axis=0).tolist(),
            'scene_linear':coefficient,'roundtrip_max_channel_error_RGB8':fit['maximum_channel_error_255'],
            'interpretation':'Sparse off-sun baseline; residual thin-cloud variation is retained in the uncertainty range, not converted into a texture'})
    classes={300:{'bright':(425,60,[230,223,218]),'shadow':(562,60,[191,130,51])},
             309:{'bright':(566,120,[212,196,180]),'shadow':(638,120,[178,103,4])}}
    cloud_rows=[]
    for f,rows in classes.items():
        for name,(x,y,expected) in rows.items():
            target=np.median(source[f][y-4:y+5,x-4:x+5],axis=(0,1));assert list(target)==expected
            z=pixel_ray((540.,y),f,True)[2]
            base=np.array(m._color_at(remap_palette_altitudes(palette_for_frame(f)),z))
            ratio=np.array(m.LOW_SOURCE_RGB[f][name]);predicted=display(base*(.1+.9*ratio))
            assert max(abs(predicted-target))<.03
            old_fit=minimize_scalar(lambda scalar:np.sum((display(base*scalar)-target)**2),bounds=(.65,1.35),method='bounded')
            cloud_rows.append({'frame':f,'class':name,'rectangle_source_px':[x-4,y-4,x+5,y+5],
                'target_median_RGB8':target.tolist(),'fitted_nonnegative_source_ratio_RGB':ratio.tolist(),
                'calibration_alpha_only':.9,'native_actual_alpha_unchanged':True,
                'endpoint_forward_RGB8':predicted.tolist(),'endpoint_max_channel_error_RGB8':float(max(abs(predicted-target))),
                'old_bounded_scalar_best_max_channel_error_RGB8':float(max(abs(display(base*old_fit.x)-target))),
                'limits':'Source-function representability at a common measured altitude, not a pixel/shape match between the source cloud and licensed bank'})
    protection=[]
    for f in (300,309,329):
        for y in (850.,900.):
            ray=pixel_ray((540.,y),f,True)
            old=m._color_at(remap_palette_altitudes(palette_for_frame(f)),ray[2])
            new=m.radiance_rgb(f,ray,0.,0.,0.,0.)
            err=float(max(abs(display(new)-display(old))))
            assert err<.1
            protection.append({'frame':f,'source_pixel':[540,y],'old_pure_RGB8':display(old).tolist(),
                'new_pure_RGB8':display(new).tolist(),'max_display_delta_RGB8':err,
                'cloud_free_transfer_only':True})
    rng=np.random.default_rng(309329)
    maximum=0.;witness=None
    for i in range(5000):
        f=float(rng.uniform(293,332));z=float(rng.uniform(-1.,1.));az=float(rng.uniform(-math.pi,math.pi))
        ray=(math.sqrt(1-z*z)*math.cos(az),math.sqrt(1-z*z)*math.sin(az),z)
        q=plane_coordinates(ray,f,'low');bank=float(low_bank_envelope(q)) if z>0 else 0.
        alpha=.9*bank*float(rng.uniform(0,1));tau=float(rng.uniform(0,.8)) if z>0 else 0.
        hf,lf=map(float,rng.uniform(0,1,2));color=m.radiance_rgb(f,ray,tau,hf,alpha,lf)
        assert all(math.isfinite(v) and 0.<=v<=m.radiance_bound()['camera_value_upper']+1e-9 for v in color)
        if max(color)>maximum:maximum=max(color);witness={'frame':f,'world_direction':ray,'RGB':color}
        if f>=329.:
            base=m._color_at(remap_palette_altitudes(palette_for_frame(f)),z)
            expected=np.asarray(base)*float(radiance_multiplier(tau,tau*hf,alpha,lf))
            assert np.allclose(expected,color,rtol=0,atol=1e-14)
    continuity=[]
    for f in (300.,309.,316.,324.,329.):
        ray=pixel_ray((500.,600.),f,True)
        left=m.radiance_rgb(f-1e-5,ray,.2,.7,.5,.3)
        right=m.radiance_rgb(f+1e-5,ray,.2,.7,.5,.3)
        delta=max(abs(x-y) for x,y in zip(left,right));assert delta<1e-4
        continuity.append({'key':f,'max_linear_difference_across_2e_minus5_frames':delta})
    hashes={name:sha(ROOT/'car_references/video01'/name) for name in m.FROZEN_INPUT_SHA256}
    assert hashes==m.FROZEN_INPUT_SHA256
    assert 'bpy' not in sys.modules
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(13,4.5),sharey=True)
    for ax,(f,x,target,native,model) in zip(axes,plotdata):
        outside=np.where(abs(x)>=16,model[:,2],np.nan)
        ax.plot(x,target[:,2],label='Exact source blue',color='#a8670b',linewidth=2)
        ax.plot(x,native[:,2],label='Actual Q blue',color='#777777',linewidth=1.5)
        ax.plot(x,outside,label='Pure zero-cloud model; NOT render',color='#187dac',linewidth=2)
        ax.axvspan(-16,16,color='#eeeeee');ax.set(title=f'F{f}: native sphere/Glare excluded in model',xlabel='Offset from each recorded solar centre, source px')
        ax.grid(alpha=.2);ax.set_xlim(-200,200);ax.set_ylim(185,258)
    axes[0].set_ylabel('Display blue, RGB8');axes[1].legend(loc='lower center',fontsize=8)
    fig.suptitle('S16 circumsolar transfer capability — numerical calibration, no candidate pixels rendered')
    fig.tight_layout();args.chart.parent.mkdir(parents=True,exist_ok=True);fig.savefig(args.chart,dpi=150);plt.close(fig)
    report={'schema':'V01_R12_COASTAL_RADIANCE_CANDIDATE_PROOF_R01',
        'status':'SPARSE_PHOTOMETRY_AND_CONSERVATIVE_BOUND_CHECKED_NATIVE_CANARIES_PENDING',
        'module_sha256':sha(ROOT/'car_references/video01/coastal_radiance_refinement.py'),'probe_sha256':sha(__file__),
        'exact_reference_sha256':m.REFERENCE_SHA256,'actual_Q_audit_sha256':ACTUAL_SHA,'OCIO_config_sha256':CONFIG_SHA,
        'frozen_input_modules_unchanged':hashes,'source_witnesses':witnesses,
        'halo_profile_fits':halo,'clear_altitude_overrides':clear_rows,'low_RGB_source_endpoints':cloud_rows,
        'matched_low_sky_protection':protection,'interval_bound_all_directions_frames':m.radiance_bound(),
        'independent_random_transfer_sanity':{'samples':5000,'maximum':maximum,'witness':witness,'not_the_radiance_bound':True},
        'coefficient_key_continuity':continuity,
        'protected_F329_F332_native_hook':'No graph nodes added and exact legacy camera link retained',
        'licensed_cloud_resources_reused':'Exact existing CloudLayers4K plus persistent analytic high image, unchanged coordinates/support/advection/opacity',
        'new_masks_textures_or_reference_pixels':False,'physical_sun_ambient_camera_ground_edited':False,
        'native_Blender_executed':False,'native_graph_API_verified':False,'actual_reopen_verified':False,'visual_pass':False,
        'required_canaries':[300,309,316,329],'required_motion_frames_after_still_progress':[293,332],
        'model_chart_sha256':sha(args.chart)}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'module_sha256':report['module_sha256'],
        'bound':report['interval_bound_all_directions_frames']['camera_value_upper'],
        'selected_halo_RMSEs':[r['selected_two_lobe_fit']['display_RMSE_RGB8'] for r in halo],
        'maximum_low_sky_display_delta':max(r['max_display_delta_RGB8'] for r in protection),
        'native_or_visual_pass':False},indent=2))


if __name__=='__main__':main()
