"""Import verified downloaded V2 assets at physically controlled dimensions."""
from pathlib import Path
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1]

def import_asset(slug,location=(0,0,0),target_height=None,target_longest=None,rotation=0,collection=None):
    asset=ROOT/'assets'/'decoded'/f'{slug}.glb'
    if not asset.exists():asset=ROOT/'assets'/f'{slug}.glb'
    before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(asset));objects=list(set(bpy.data.objects)-before)
    dest=collection or bpy.context.scene.collection
    root=bpy.data.objects.new('V2 sourced '+slug,None);dest.objects.link(root)
    for o in objects:
        if o.parent not in objects:o.parent=root
        o.animation_data_clear()
        if collection:
            for c in list(o.users_collection):c.objects.unlink(o)
            dest.objects.link(o)
        o['asset_id']=slug;o['asset_source']='https://tevy.dev/models/'+slug;o['asset_license']='CC0-1.0'
    bpy.context.view_layer.update()
    points=[o.matrix_world@Vector(v) for o in objects if o.type=='MESH' for v in o.bound_box]
    if not points:raise ValueError('No mesh bounds in '+slug)
    low=Vector([min(v[i] for v in points) for i in range(3)]);high=Vector([max(v[i] for v in points) for i in range(3)])
    offset=Vector(((low.x+high.x)/2,(low.y+high.y)/2,low.z))
    for o in objects:
        if o.parent==root:o.location-=offset
    dim=high-low;scale=target_height/dim.z if target_height else target_longest/max(dim) if target_longest else 1
    root.scale=(scale,)*3;root.location=location;root.rotation_euler.z=rotation
    root['source_native_dimensions_m']=list(dim);root['uniform_scale']=scale;root['geometry_origin']='existing verified free asset, placement/uniform scale only'
    return root,objects
