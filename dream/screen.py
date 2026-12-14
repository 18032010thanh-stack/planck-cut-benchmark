"""Blender entry point for the character passes."""
import os
from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cels import build, stage
from cast_ink import actor


def draw_test(f):
    if f == 0:
        actor(270,350,1.28,mood='smile',talk=.85,hands=[(-153,60,'palm',-.7),(160,16,'point',.44)])
    if f == 1:
        actor(145,359,.83,b=1,mood='doubt',look=.9,hands=[(-94,320,'fist',-3),(180,114,'palm',1.18)])
        actor(410,372,.8,mood='smirk',flip=True,tilt=-.13)
    if f == 2:
        actor(98,610,1.42,rear=True)
    if f == 3:
        actor(307,364,1.4,tilt=.14,hands=[(-149,68,'remote',-.4),(92,318,'fist',3)])


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:]
    scene, material = stage()
    out = Path('cels').resolve()
    out.mkdir(exist_ok=True)
    test = args[0]=='test'
    if not test:
        from performance import draw
    save = args[0] == 'library'
    if save:
        args = args[1:]
    scene.frame_start = 1
    scene.frame_end = 720
    for frame in range(4) if test else range(*map(int,args),2):
        (draw_test if test else draw)(frame)
        cel = build(scene, material, f'Ink {frame:03}')
        if save and cel.data.polygons:
            for key, hidden in [(frame,True), (frame+1,False), (frame+3,True)]:
                for prop in ('hide_render', 'hide_viewport'):
                    setattr(cel, prop, hidden)
                    cel.keyframe_insert(data_path=prop, frame=key)
            continue
        if cel.data.polygons and os.getenv('GITHUB_ACTIONS')=='true':
            scene.render.filepath = str(out/f'{frame:03}.png')
            bpy.ops.render.render(write_still=True)
        mesh = cel.data
        bpy.data.objects.remove(cel, do_unlink=True)
        bpy.data.meshes.remove(mesh)

    if save:
        scene.frame_set(int(args[0])+1)
        bpy.ops.wm.save_as_mainfile(filepath=str(out/f'Ink-{args[0]}.blend'),compress=True)
