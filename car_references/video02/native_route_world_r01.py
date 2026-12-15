"""Reusable native city, desert and town sets around the +Y driving route.

Clones share the exact licensed imported meshes/materials. Roads, markings,
palms and terrain are authored native geometry. No image background is used.
"""
from __future__ import annotations
import json
import math


def clone_native_instance(scene,context,prototype,name,location,yaw,scale):
    import bpy
    from mathutils import Matrix,Vector
    source=bpy.data.objects.get(prototype)
    config=next((a for a in context['layout']['assets'] if a['name']==prototype),None)
    if source is None or config is None:raise ValueError('World prototype must be a declared actual imported instance: '+prototype)
    originals=[source]+list(source.children_recursive);copies={}
    for old in originals:
        obj=old.copy();obj.name=name if old is source else name+' '+old.name
        scene.collection.objects.link(obj);copies[old]=obj
        obj['v02_native_world_clone_of']=old.name
    for old,obj in copies.items():
        if old is source:obj.parent=None
        else:
            if old.parent not in copies:raise ValueError('Imported clone hierarchy escaped its declared prototype')
            obj.parent=copies[old.parent];obj.matrix_parent_inverse=old.matrix_parent_inverse.copy();obj.matrix_basis=old.matrix_basis.copy()
    old_placement=(Matrix.Translation(Vector(config['location']))@Matrix.Rotation(math.radians(config.get('yaw_degrees',0)),4,'Z')@Matrix.Scale(config.get('uniform_scale',1),4))
    normalized=old_placement.inverted()@source.matrix_world
    copies[source].matrix_world=(Matrix.Translation(Vector(location))@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Scale(scale,4)@normalized)
    meshes=[o for o in copies.values() if o.type=='MESH']
    if not meshes or any(o.get('v02_asset_id')!=config['asset_id'] for o in meshes):raise ValueError('World clone lost the actual pinned mesh identity')
    return {'instance':name,'prototype':prototype,'asset_id':config['asset_id'],'asset_sha256':meshes[0]['v02_asset_sha256'],
            'location_m':location,'yaw_degrees':yaw,'uniform_scale':scale,'actual_meshes':len(meshes),'mesh_data_shared_with_licensed_import':True}


def _palm(scene,x,y,height,phase,bark,leaves):
    from canary_geometry import mesh
    vertices=[];faces=[];segments=9;sides=10
    for i in range(segments+1):
        t=i/segments;cx=x+.22*t*t*math.cos(phase);cy=y+.22*t*t*math.sin(phase);radius=.13-.055*t
        for j in range(sides):
            a=2*math.pi*j/sides;vertices.append((cx+radius*math.cos(a),cy+radius*math.sin(a),height*t))
    for i in range(segments):
        for j in range(sides):faces.append((i*sides+j,i*sides+(j+1)%sides,(i+1)*sides+(j+1)%sides,(i+1)*sides+j))
    trunk=mesh('V02 actual route curved palm trunk',vertices,faces,bark)
    v=[];f=[];top=(x+.22*math.cos(phase),y+.22*math.sin(phase),height)
    for branch in range(10):
        angle=phase+2*math.pi*branch/10;length=2.0+.45*math.sin(branch*1.7+phase);base=len(v)
        for step in range(9):
            t=step/8;spread=.26*math.sin(math.pi*t);radial=length*t;z=top[2]+.65*math.sin(math.pi*t)-.65*t*t
            for side in [-1,1]:v.append((top[0]+radial*math.cos(angle)+side*spread*math.sin(angle),top[1]+radial*math.sin(angle)-side*spread*math.cos(angle),z))
        for step in range(8):f.append((base+2*step,base+2*step+1,base+2*step+3,base+2*step+2))
    crown=mesh('V02 actual route palm fronds',v,f,leaves)
    for obj in [trunk,crown]:obj['v02_authored_native_world_geometry']=True
    return {'trunk':trunk.name,'fronds':crown.name,'height_m':height,'ground_location_m':[x,y,0]}


def build_route_world(scene,context):
    import bpy
    from canary_geometry import material,mesh
    from native_mesh_construction_r01 import cube,cylinder
    cfg=context['layout']['native_route_world'];family=cfg['family']
    if family not in ['city','desert','town']:raise ValueError('Unknown native route family')
    cx=float(cfg.get('road_center_x_m',0));width=float(cfg.get('road_width_m',14));y0,y1=cfg.get('y_range_m',[-180,180]);seed=int(cfg.get('seed',21))
    if not 5<=width<=30 or not y0<y1 or y1-y0>2000:raise ValueError('Native road dimensions outside authored route bounds')
    asphalt=material('V02 route '+family+' asphalt',(.095,.09,.085) if family=='desert' else (.13,.125,.12),roughness=.9)
    terrain=material('V02 route '+family+' terrain',(.38,.29,.16) if family=='desert' else (.16,.20,.09) if family=='city' else (.29,.28,.24),roughness=.96)
    white=material('V02 route worn white markings',(.72,.71,.65),roughness=.9);yellow=material('V02 route yellow markings',(.7,.49,.045),roughness=.85)
    road=bpy.data.objects.get('V02 asphalt road')
    if road is not None:
        road.location=(cx,(y0+y1)/2,-.004);road.scale=(width,y1-y0,1);road.data.materials.clear();road.data.materials.append(asphalt)
    else:road=mesh('V02 native route asphalt',[(cx-width/2,y0,-.004),(cx+width/2,y0,-.004),(cx+width/2,y1,-.004),(cx-width/2,y1,-.004)],[(0,1,2,3)],asphalt)
    mesh('V02 native route surrounding terrain',[(cx-400,y0-300,-.012),(cx+400,y0-300,-.012),(cx+400,y1+300,-.012),(cx-400,y1+300,-.012)],[(0,1,2,3)],terrain)
    vertices=[];faces=[]
    for x in [cx-width*.26,cx+width*.26]:
        for i in range(int((y1-y0)/7)):
            y=y0+i*7;base=len(vertices);vertices += [(x-.045,y,.002),(x+.045,y,.002),(x+.045,y+3.2,.002),(x-.045,y+3.2,.002)];faces.append((base,base+1,base+2,base+3))
    mesh('V02 actual native dashed route lines',vertices,faces,white)
    for x in [cx-.07,cx+.07]:cube('V02 actual native route center stripe',(x,(y0+y1)/2,.002),(.045,y1-y0,.003),yellow)
    prototypes=cfg.get('prototype_instances',{});rows=list(cfg.get('instance_rows',[]))
    if not rows:
        if family=='city':
            for side in [-1,1]:
                for j,y in enumerate(range(math.ceil(y0/48)*48,int(y1),48)):
                    if 'office' in prototypes:rows.append({'prototype':'office','location':[cx+side*(width/2+13),y,0],'yaw_degrees':90 if side>0 else -90,'uniform_scale':.32+.04*(j%3)})
                    if 'tree' in prototypes:rows.append({'prototype':'tree','location':[cx+side*(width/2+3),y+18,0],'yaw_degrees':(j*71+seed)%360,'uniform_scale':.27+.025*(j%3)})
        elif family=='desert':
            for j,y in enumerate(range(math.ceil(y0/65)*65,int(y1),65)):
                if 'pylon' in prototypes:rows.append({'prototype':'pylon','location':[cx+31,y,0],'yaw_degrees':0,'uniform_scale':.7})
                if 'tree' in prototypes and j%2==0:rows.append({'prototype':'tree','location':[cx-24,y+22,0],'yaw_degrees':j*43,'uniform_scale':.12})
        else:
            for side in [-1,1]:
                for j,y in enumerate(range(math.ceil(y0/30)*30,int(y1),30)):
                    key='workshop' if j%2==0 and 'workshop' in prototypes else 'shop' if 'shop' in prototypes else None
                    if key:rows.append({'prototype':key,'location':[cx+side*(width/2+11),y,0],'yaw_degrees':90 if side>0 else -90,'uniform_scale':.8})
                    if 'tree' in prototypes and j%2:rows.append({'prototype':'tree','location':[cx+side*(width/2+4),y+12,0],'yaw_degrees':j*47,'uniform_scale':.28})
    clones=[]
    for i,row in enumerate(rows):
        key=row['prototype']
        if key not in prototypes:raise ValueError('Explicit route row has no declared prototype: '+key)
        clones.append(clone_native_instance(scene,context,prototypes[key],f'V02 {family} licensed route {key} {i:03d}',row['location'],row.get('yaw_degrees',0),row.get('uniform_scale',1)))
    palms=[]
    if family=='city' and cfg.get('palms',True):
        bark=material('V02 actual palm bark',(.16,.11,.055),roughness=.9);leaves=material('V02 actual palm leaves',(.055,.12,.022),roughness=.8)
        for side in [-1,1]:
            for j,y in enumerate(range(math.ceil(y0/30)*30,int(y1),30)):
                palms.append(_palm(scene,cx+side*(width/2+1.3),y,6.1+.5*math.sin(j+seed),j*.63+seed,bark,leaves))
    if family=='desert':
        for side in [-1,1]:
            for j in range(6):
                x=cx+side*(48+13*(j%3));y=y0+(y1-y0)*(j+.5)/6;base=[(x-28,y-34,-.01),(x+28,y-34,-.01),(x+32,y+32,-.01),(x-25,y+30,-.01),(x+4,y+3,3.5+1.3*(j%3))];mesh('V02 actual native distant desert rise',base,[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],terrain)
    bpy.context.view_layer.update()
    receipt={'schema':'CAR_V02_NATIVE_ROUTE_WORLD_R01','frame':context['frame'],'family':family,'road_axis':'+Y','road_width_m':width,'y_range_m':[y0,y1],
             'licensed_native_clones':clones,'authored_native_palms':palms,'source_images_in_scene':False,'native_visual_pass':False,'native_motion_pass':False,'final_pass':False}
    scene['v02_native_world_receipt_json']=json.dumps(receipt,sort_keys=True)
    return receipt
