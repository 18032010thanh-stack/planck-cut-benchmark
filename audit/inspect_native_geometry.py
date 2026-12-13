"""Read native geometry/animation evidence without rendering or changing a blend."""
import argparse, json, sys
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

def bbox(scene, objects):
    points=[]
    for obj in objects:
        if obj.type not in {'MESH','CURVE'} or obj.hide_render:
            continue
        evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        for co in evaluated.bound_box:
            world=evaluated.matrix_world @ Vector(co)
            screen=world_to_camera_view(scene,scene.camera,world)
            points.append((screen.x*540,(1-screen.y)*960,world.z,screen.z))
    if not points:return None
    return {'canvas_bbox':[min(p[0] for p in points),min(p[1] for p in points),max(p[0] for p in points),max(p[1] for p in points)],'world_z':[min(p[2] for p in points),max(p[2] for p in points)],'camera_depth':[min(p[3] for p in points),max(p[3] for p in points)]}

def main():
    p=argparse.ArgumentParser();p.add_argument('--frames',required=True);p.add_argument('--output',required=True)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    scene=bpy.context.scene;rows=[]
    for frame in map(int,args.frames.split(',')):
        scene.frame_set(frame);bpy.context.view_layer.update()
        groups=[]
        roots=[o for o in scene.objects if o.get('art_actor_id') or o.name.startswith(('V2 original sourced wreck','V2 sourced rear machine group','V2 rolling shutter control'))]
        for root in roots:
            children=list(root.children_recursive)
            groups.append({'name':root.name,'actor':root.get('art_actor_id'),'state':root.get('art_film_state'),'location':list(root.matrix_world.translation),'has_sole_anchor':'sole_canvas_anchor' in root,'sole_canvas_anchor':list(root.get('sole_canvas_anchor',[])),'visible_geometry':bbox(scene,children),'children_count':len(children)})
        rows.append({'frame':frame,'camera_location':list(scene.camera.location),'groups':groups})
    out=Path(args.output);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps({'blend':bpy.data.filepath,'read_only':True,'rendered':False,'rows':rows},indent=2)+'\n')
    print(json.dumps({'output':str(out),'frames':len(rows)}))

if __name__=='__main__':main()
