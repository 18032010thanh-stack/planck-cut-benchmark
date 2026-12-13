"""Reference-bound shot cameras for the single active V2.

Metric coordinates are declared reconstruction hypotheses. The measured shell
and accepted numerical corrections stay separate from unreviewed shot poses.
Every camera is baked to native keys before character placement is calculated.
"""
import bpy
from mathutils import Vector, Matrix
from architecture_v3 import LAYOUT_DATA
from exteriors_v3 import camera_parameters
from opening_motion_v3 import opening_camera_spec
import camera_motion_v3

SHOTS = [
    ('S01',1,11),('S02',12,35),('S03',36,53),('S04',54,68),
    ('S05',69,85),('S06',86,117),('S07',118,154),('S08',155,184),
    ('S09',185,199),('S10',200,248),('S11',249,262),('S12',263,335),
    ('S13',336,366),('S14',367,413),('S15',414,432),('S16',433,445),
    ('S17',446,475),('S18',476,505),('S19',506,531),('S20',532,548),
    ('S21',549,564),('S22',565,581),('S23',582,599)]

def shot_for_frame(frame):
    for row in SHOTS:
        if row[1] <= frame <= row[2]:
            return row
    raise ValueError('Frame must be one-based 1–599')

def camera_spec(shot, frame):
    if shot in {'S01','S03','S05'}:
        return opening_camera_spec(shot,frame)
    if shot in {'S02','S04','S06','S08'}:
        result=dict(position=(0,-7.5,1.65),target=(0,2,2.60),lens=42,
                    focus=3.15,aperture=1.4,status='New park background; drawn actors use measured screen anchors')
        if shot=='S08' and frame>180.5:
            # Four source-observed terminal parallax keys, solved against the
            # retained far pole and a real off-left near crossing post. The
            # actor stays on its existing camera-bound 3.15m drawing plane.
            keys=[(180.5,0.,0.),(181,-.3847309128,.0344773181),
                  (182,-.6765267842,.0633935907),
                  (183,-1.1038317606,.1084106871),
                  (184,-1.4504003671,.1474365178)]
            a=b=keys[-1];t=0.
            for first,last in zip(keys,keys[1:]):
                if first[0]<=frame<=last[0]:
                    a,b=first,last;t=(frame-a[0])/(b[0]-a[0]);break
            dx=a[1]+(b[1]-a[1])*t;yaw=a[2]+(b[2]-a[2])*t
            position=Vector((dx,-7.5,1.65))
            direction=Matrix.Rotation(-yaw,3,'Z')@Vector((0,9.5,.95))
            result.update(position=tuple(position),target=tuple(position+direction),
                          status='S08 terminal181–184 inferred 3D lateral/yaw path; static grounded crossing post and far-pole parallax, actual clip QA required')
        return result
    if shot=='S07':
        c=LAYOUT_DATA['shots']['S07_F135']
        return dict(position=c['position_m'],target=c['target_m'],lens=c['lens_mm'],
                    roll=c['yaw_pitch_roll_radians'][2],status='Six measured building corners')
    if shot=='S09':
        t=(frame-185)/14
        y=-1.7+4.9*min(1,t/.62)
        return dict(position=(-2.65,y,1.65),target=(3.35,y-10,1.92),lens=26,
                    focus=1.85,aperture=1.4,
                    status='Observed outward-facing entry: camera retreats under raised shutter, road/trees remain behind actor')
    if shot=='S10':
        t=(frame-200)/48
        return dict(position=(-.2,1.6+.35*t,1.9),target=(.5,13,1.0),lens=22,
                    status='F220 actual ruin probe, small source-observed forward drift')
    if shot=='S11':
        return dict(position=(1.5,8.0,4.45),target=(-1.5,.5,-1.15),lens=25,
                    status='R03 taller reverse view: physical facade/car staging, six actor rays clear; exact-frame visual comparison required')
    if shot in {'S12','S13'}:
        c=LAYOUT_DATA['shots']['S13_F358']
        return dict(position=c['position_m'],target=c['target_m'],lens=c['lens_mm'],
                    roll=c['yaw_pitch_roll_radians'][2],status='Six measured interior corners; shared cleanup/repair camera')
    if shot=='S14':
        return dict(position=(2.05601328,-1.35063249,1.00341310),
                    target=(-7.14770283,2.52234110,1.54349199),lens=15.06720895,roll=.049009,
                    status='F395 oblique near-facade fit: shutter foot/header and personnel-door header; manual landmark hypothesis, actual R02 required')
    if shot=='S15':
        return dict(position=(1.65,-.40,2.30),target=(3.2,-4.3,.25),lens=22,
                    status='F423 outward-open door foreground: camera below door top, road yaw corrected, original drawing anchors retained')
    if shot=='S16':
        return dict(position=(1.40,-1.35,1.00341310),
                    target=(-6.60,4.65,1.13687412),lens=22,roll=.02823811,
                    status='R03 physical facade coverage: left-edge rays now hit shutter; original remote anchors retained, actual render QA required')
    if shot=='S17':
        t=(frame-446)/29
        return dict(position=(-1.2,-16.2+.14*t,.65),target=(-1.2,1.0,.65),lens=80,
                    status='R03 risk review correction: preserve facade-to-car scale with distant reveal camera; broad real forecourt replaces foreground street artifacts')
    if shot=='S18':
        t=(frame-489)/29
        return dict(position=(2.05,4.5+.22*t,1.75),target=(-2.8,18.5,2.10),lens=20.5,
                    status='F489 numerical landmark correction; physical car dimensions retained')
    if shot=='S19':
        return dict(position=(-.7,13.8,1.5),target=(-2.8,2.5,.8),lens=21,
                    status='F516 measured roof/bumper/raised-shutter anchors; physical dimensions retained')
    if shot=='S20':
        return dict(position=(3.82,8.4330848160,2.30),target=(-1.7957607436,16.5663185421,.7789015718),lens=37.3352486645,roll=.02612607215,
                    status='R03 full-scene foreground correction: existing car lower-left, grounded chair rolled back .55m for this cut, native rack corner drift23.63px; GitHub visual QA required')
    if shot=='S21':
        return dict(position=(-1.4899266,13.9962158,1.2701761),target=(1.1519822,16.8878968,.458697),lens=24,
                    status='Native bed platform/headboard four-corner hypothesis,12.9px RMS; pending full-room actual')
    if shot=='S22':
        return dict(position=(1.3758306,15.9504389,1.3758261),target=(3.6688282,12.7689553,.58822),lens=33,
                    status='Native monitor corner hypothesis,4.62px RMS; looking toward front along window wall, deskY13.2')
    if shot=='S23':
        c=LAYOUT_DATA.get('shots',{}).get('S23_F588')
        if c:
            pos,target,lens=c['position_m'],c['target_m'],c['lens_mm']
        else:
            pos=(-4.183288,21.757798,.5);target=(.629112,13.010758,1.074539);lens=30.2105
        return dict(position=pos,target=target,lens=lens,roll=c['yaw_pitch_roll_radians'][2] if c else 0,
                    status='Inside camera constrained by actual floor/rack failure of prior window-only fit; shared physical layout retained')
    raise ValueError(shot)

def install_camera(scene, shot, frame_range=None):
    _,start,end=next(row for row in SHOTS if row[0]==shot)
    data=bpy.data.cameras.new('V2 camera '+shot)
    camera=bpy.data.objects.new(data.name,data);scene.collection.objects.link(camera);scene.camera=camera
    data.sensor_fit='VERTICAL';data.sensor_height=36;data.clip_start=.025;data.clip_end=500
    motion_row=camera_motion_v3.DATA['shots'].get(shot)
    anchor_spec=camera_spec(shot,motion_row['anchor_frame']) if motion_row else None
    motion_keys=camera_motion_v3.prepare_motion(scene,shot,anchor_spec) if motion_row else None
    for f in frame_range if frame_range is not None else range(start,end+1):
        c=camera_motion_v3.at_frame(motion_keys,f,anchor_spec) if motion_keys else camera_spec(shot,f)
        camera.location=c['position']
        if c.get('orientation_quaternion'):
            camera.rotation_euler=c['orientation_quaternion'].to_euler()
        else:
            camera.rotation_euler=(Vector(c['target'])-camera.location).to_track_quat('-Z','Y').to_euler()
            if c.get('roll'):
                camera.rotation_euler=(camera.rotation_euler.to_matrix().to_4x4()@Matrix.Rotation(-c['roll'],4,'Z')).to_euler()
        data.lens=c['lens'];data.dof.use_dof=bool(c.get('aperture'))
        data.dof.focus_distance=c.get('focus',3.15);data.dof.aperture_fstop=c.get('aperture',4)
        camera.keyframe_insert('location',frame=f);camera.keyframe_insert('rotation_euler',frame=f);data.keyframe_insert('lens',frame=f)
    if shot=='S08':
        # Preserve the held frame180 and its exposure neighbourhood. These
        # keys also leave every141–161 auxiliary camera sample unchanged.
        held=camera_spec('S08',180)
        camera.location=held['position'];camera.rotation_euler=(Vector(held['target'])-camera.location).to_track_quat('-Z','Y').to_euler()
        camera.keyframe_insert('location',frame=180.5);camera.keyframe_insert('rotation_euler',frame=180.5)
    for obj in [camera,data]:
        if obj.animation_data and obj.animation_data.action:
            for fc in obj.animation_data.action.fcurves:
                for key in fc.keyframe_points:key.interpolation='LINEAR'
    camera['reference_status']=c['status'];camera['original_technology_inferred']=False
    scene.frame_set(start);bpy.context.view_layer.update()
    return camera
