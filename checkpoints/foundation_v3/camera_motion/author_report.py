from pathlib import Path
import json,hashlib
import numpy as np
from PIL import Image,ImageDraw

P=Path(__file__).resolve().parent
RAW=json.loads((P/'AUTOMATED_LANDMARK_TRACKS.json').read_text())
POSES=json.loads((P/'EXPLORATORY_TWO_VIEW_POSE.json').read_text())
SELECTED={
 'S07':{12:'Main roof front corner',22:'Left facade base detail'},
 'S10':{107:'Rear machinery flywheel hub',0:'Right window divider',40:'Near-right engine corner'},
 'S18':{41:'GT-R near rear-wheel detail',34:'Distant rack upper detail',16:'Ceiling lamp end'},
 'S19':{2:'GT-R front bumper corner',0:'Far left ceiling lamp end',9:'NSX front bumper detail'},
 'S20':{84:'Near GT-R bumper detail',35:'Rack upper-right corner',50:'Dumbbell stand left foot'},
 'S21':{15:'Near bed platform corner',2:'Headboard left inner corner',14:'Headboard upper-right corner',19:'Back wall plaster spot'},
 'S22':{48:'Near desk T-foot end',28:'High window mullion junction',52:'Lower window mullion junction',51:'Left speaker upper corner'}}
GUIDANCE={
 'S07':('Forward dolly with upward aim change, slowing toward fade.','Keep F135 anchor; bake118/126/135/140/154. Fit facadebase and roofcorner jointly. F154 is blended and sparse: retain lower confidence, use clean140 trend. The two-view118 solution has camera back and aim down relative135. Hold anchor lens before considering any focal change.'),
 'S10':('Horizontal scan and nonlinear vertical movement, with substantial depth parallax.','Use200/212/224/236/248, not forward-only creep. Far-window and near-engine shifts differ strongly. Late two-view pose favors aim sweeping left/up with lateral/down camera displacement. Early200 translation is unstable and has invalid cheirality for some focal hypotheses; do not assign it exact metres. Fixed lens first.'),
 'S18':('Forward/right/up camera move with down-aim compensation.','Preserve F489. Beforemid direction left/down/back; aftermid right/up/forward. At assumed20.5mm, exploratory start/end yaw are+1.02/−1.34deg and downpitch−1.71/+2.24deg relative489. Direction survives±15% focal test; magnitude awaits metric layout. Native near-wheel and far-rack parallax rules out uniform zoom.'),
 'S19':('Nearly axial backward dolly, negligible aim rotation.','Preserve F516. Move forward before516 and backward after; nearly linear. Relative translation direction remains axial under±15% focal. Hold21mm first; derive metric translation from actual car-front distance and bumper tracks.'),
 'S20':('Forward/right/up with down-aim compensation; large near-car parallax.','Preserve F540. End direction approximately(+.38right,+.40up,+.83forward); start reverse. Exploratory downpitch before/aftermid−.79/+.82deg at27mm, yaw+.09/−.10deg. Scale by corrected known car/rack depth. Gym-only similarity hides much larger foreground movement.'),
 'S21':('Truck/orbit right while panning left, holding headboard/backwall nearly still.','Preserve F555. Nearly lateral displacement; start/end yaw approximately+.75/−1.04deg at24mm. Near bedfoot slides−43.8px, backwall practically0. Use known1.98×2.25m platform to scale. Do not translate dominant2D similarity roll into physical camera roll.'),
 'S22':('Truck/orbit left while panning right; opposite near/far horizontal shifts.','Preserve F574. Start/end yaw approximately−2.47/+1.84deg at33mm. Direction survives±15% focal, exact angle depends on lens. Fit near deskfoot and distant window jointly; keep physical desk/wall dimensions. Do not use one uniform zoom or apparent2Droll.')}

def main():
    report={'schema':1,'status':'REFERENCE_MOTION_MEASURED_3D_PATHS_ARE_HYPOTHESES',
     'resolution':[1080,1920],'fps':24,'coordinate_convention':'Image Xright,Ydown; no referencepixels used as scene input',
     'reference_mp4_sha256':'edf32e522b2791bbf5b9ebe9f69cda1f0f50ab259db08e43feaff5dbadce7ac4',
     'source_bindings':json.loads((P/'snapshots/INPUT_SOURCE_BINDINGS.json').read_text()),
     'raw_tracks':'AUTOMATED_LANDMARK_TRACKS.json','raw_tracks_sha256':hashlib.sha256((P/'AUTOMATED_LANDMARK_TRACKS.json').read_bytes()).hexdigest(),
     'uncertainty':'Approx1–2native pixels for ordinary NCC patches; larger near blends/occlusions. Camera technology, original lens and physical metric scale are not uniquely recoverable.',
     'shots':{}}
    lines=['# Reference camera motion: bounded handoff','','No Blender render or scene/source modification was performed. The fixed title, captions, visible actors and monitor content were excluded. These referenceimages are analysis only. Coordinates are native1080×1920, Xright/Ydown; practical patch uncertainty is about1–2px, with additional blend uncertainty atF154.','','**All seven shots move.** StaticS07/S19–22 remove observed source motion. S10 forward-only drift misses a large horizontal scan and changing vertical motion. The18m room scale is under review; do not lock metric translation against that assumption.','','## Measured begin / middle / end','']
    for name,s in RAW['shots'].items():
        begin,mid,end=s['frames'][0],s['anchor_frame'],s['frames'][-1]
        out={'interval':[begin,end],'anchor_frame':mid,'keyframes':s['frames'],'landmarks':[],
             'motion_interpretation':GUIDANCE[name][0],'bounded_camera_proposal':GUIDANCE[name][1],
             'two_view_pose_hypotheses':POSES['shots'].get(name,{})}
        lines += [f'### {name} · F{begin}–{end}','','| Fixed landmark | Begin (x,y) | Mid (x,y) | End (x,y) | End minus begin |','|---|---:|---:|---:|---:|']
        for tid,label in SELECTED[name].items():
            t=next(t for t in s['tracks']if t['id']==tid)
            coords={f:{'xy':[round(v,3)for v in r['xy']],'ncc':r['ncc'],'back_error_px':r['back_error_px']}for f,r in t['frames'].items()}
            delta=(np.array(coords[str(end)]['xy'])-np.array(coords[str(begin)]['xy'])).tolist()
            out['landmarks'].append({'name':label,'track_id':tid,'native_coordinates':coords,'begin_to_end_shift_px':delta})
            def fmt(f):return '('+', '.join(f'{v:.1f}'for v in coords[str(f)]['xy'])+')'
            lines.append('|'+label+'|'+fmt(begin)+'|'+fmt(mid)+'|'+fmt(end)+'|('+', '.join(f'{v:+.1f}'for v in delta)+')|')
        lines += ['',GUIDANCE[name][0],'',GUIDANCE[name][1],'']
        report['shots'][name]=out
        sheet=Image.new('RGB',(810,510),'#202020');draw=ImageDraw.Draw(sheet)
        for col,f in enumerate([begin,mid,end]):
            im=Image.open(P/'frames'/f'reference_{f:04d}.png').convert('RGB').resize((270,480));d=ImageDraw.Draw(im)
            for j,l in enumerate(out['landmarks'],1):
                x,y=np.array(l['native_coordinates'][str(f)]['xy'])/4
                d.ellipse((x-3,y-3,x+3,y+3),outline='#fffc00',width=2);d.text((x+4,y-6),str(j),fill='#fffc00',stroke_width=1,stroke_fill='black')
            sheet.paste(im,(col*270,30));draw.text((col*270+4,6),f'REFERENCE ANALYSIS {name} F{f}',fill='white')
        sheet.save(P/f'{name}_NAMED_LANDMARKS_BEGIN_MID_END.jpg',quality=93)
    lines += ['## Implementation and evidence limits','','Use native camera location/rotation keys, fixed focal length initially, and preserve each accepted anchorframe composition. Match at least two depth layers jointly. The apparent scale/roll in dominant2D similarities is not proof of optical zoom or physical camera roll. S10early and S07blendedend poses are explicitly weaker.','','Exploratory poses use view axes Xright,Ydown,Zforward and focal multipliers0.85/1.0/1.15 of current reconstruction lenses. Their rotation matrix is new world-to-camera-view rotation relative to the anchor, not Blender Euler axes. At metric anchor median depth D, the exploratory baseline magnitude is D / triangulated_positive_median_depth_in_baseline_units. D must refer to the same landmarks, not an arbitrary18m room. Prefer a known-size car or bed anchor for scale.','','Files: `CAMERA_MOTION_MEASUREMENTS.json` contains all five keyframe targets and proposals. `AUTOMATED_LANDMARK_TRACKS.json` preserves correlation/round-trip errors and inputframe hashes. `EXPLORATORY_TWO_VIEW_POSE.json` and the twoPython measurement scripts reproduce the analysis. `S##_NAMED_LANDMARKS_BEGIN_MID_END.jpg` labels selected points on actual sourceimages. Exact camera/layout inputs read are preserved under `snapshots/`.','','No original renderer, focal value, physical path or full-shot visualPASS is claimed.']
    (P/'CAMERA_MOTION_MEASUREMENTS.json').write_text(json.dumps(report,indent=2)+'\n')
    (P/'CAMERA_MOTION_HANDOFF.md').write_text('\n'.join(lines)+'\n')
    print('MEASUREMENTS_SHA256',hashlib.sha256((P/'CAMERA_MOTION_MEASUREMENTS.json').read_bytes()).hexdigest())

if __name__=='__main__':main()
