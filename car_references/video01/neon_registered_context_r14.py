"""S14 metric camera and one static registration of existing native assets.

The licensed car and all facade/palm meshes, UVs, shader graphs and emitter
powers are retained. Only declared object/group transforms and camera/DOF
change. This is a candidate, not reference or motion acceptance.
"""
from array import array
import hashlib
import json
import math
from pathlib import Path

DATA_PATH = Path(__file__).with_name('data') / 'neon_registered_context_r14.json'
DATA_SHA256 = '341cb49f5aefe8c0a959cfb361e46885d369b65182bc5d00d572466e7970d383'
BASE_SHA256 = 'f4cd9ab00639843755fcd485fd692b9d2f41024d909c3989705f88f774c2f067'
REVISION = 'V01_R14_S14_METRIC_CAMERA_STATIC_CONTEXT_R02'


def profile():
    raw = DATA_PATH.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DATA_SHA256:
        raise RuntimeError('S14 registered-context data changed without review')
    return json.loads(raw)


def camera_pose(frame):
    """Same frozen relative camera; unchanged .18m car/camera shot motion."""
    frame = float(frame)
    if not 263.5 <= frame <= 276.5:
        raise RuntimeError('S14 camera requested outside its shot/shutter interval')
    data = profile()
    x, distance, height, heading, pitch, roll, lens = data['camera_parameters']
    u = (frame-264.) / 12.
    location = (x, -distance-.18*u, height)
    forward = (math.sin(heading)*math.cos(pitch), math.cos(heading)*math.cos(pitch), math.sin(pitch))
    target = tuple(a+6.3*b for a,b in zip(location,forward))
    return {'location':location, 'target':target, 'lens':lens, 'roll':roll,
        'focus':data['focus']['focus_distance_m'], 'shift_y':0.,
        'diagnostics':{'schema':REVISION, 'frame':frame,
            'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'data_sha256':DATA_SHA256, 'relative_camera_diagnostic_sha256':data['diagnostic_sha256'],
            'car_transform_spin_contact_geometry_unchanged':True,
            'world_registration_required':True, 'visual_pass':False, 'motion_pass':False}}


def configure_depth_of_field(camera):
    """Replace the stale 5m focus after the shared camera has been created."""
    data = profile(); focus = data['focus']
    if abs(camera.data.lens-data['camera_parameters'][-1]) > 2.e-5:
        raise RuntimeError('Registered S14 DOF requires the same metric camera')
    if camera.data.type != 'PERSP' or camera.data.sensor_fit != 'VERTICAL' or abs(camera.data.sensor_height-36.) > 1.e-6:
        raise RuntimeError('S14 registered camera needs its portrait 36mm gate')
    camera.data.dof.use_dof = True
    camera.data.dof.focus_distance = focus['focus_distance_m']
    camera.data.dof.aperture_fstop = focus['aperture_fstop']
    camera.data.dof.aperture_blades = focus['aperture_blades']
    return dict(focus, module_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                data_sha256=DATA_SHA256, status='CANDIDATE_PENDING_NATIVE_FOREGROUND_AND_BOKEH_REVIEW')


def _geometry_signature(obj):
    """Matrix-independent data/UV/material-slot and lamp-power invariant."""
    digest = hashlib.sha256()
    digest.update(obj.type.encode())
    if obj.type == 'MESH':
        mesh = obj.data
        digest.update(array('f',(float(x) for v in mesh.vertices for x in v.co)).tobytes())
        for polygon in mesh.polygons:
            digest.update(array('I',(*polygon.vertices,polygon.material_index,int(polygon.use_smooth))).tobytes())
        for layer in mesh.uv_layers:
            digest.update(layer.name.encode())
            digest.update(array('f',(float(x) for uv in layer.data for x in uv.uv)).tobytes())
        digest.update(json.dumps([m.name if m else None for m in mesh.materials]).encode())
    elif obj.type == 'LIGHT':
        light = obj.data
        values = {'type':light.type,'energy':light.energy,'color':list(light.color)}
        for key in ('size','size_y','shape','shadow_soft_size','spot_size','spot_blend'):
            if hasattr(light,key):values[key] = getattr(light,key)
        digest.update(json.dumps(values,sort_keys=True).encode())
    digest.update(json.dumps([(m.name,m.type)for m in obj.modifiers]).encode())
    return digest.hexdigest()


class _ConstructionGroups:
    """Observe unchanged builder calls; direct bpy window meshes stay grouped.

    This proxy does not replace a global common function or alter arguments.
    Boundaries are pinned to the exact neon_architecture module. Every new
    scene object must have one group, including directly created window data.
    """
    def __init__(self, common, scene):
        self.common = common; self.scene = scene
        self.seen = set(scene.objects); self.current = 'ground'; self.groups = {}
        self.annex_index = -1; self.palm_index = -1; self.lamp_index = -1

    def __getattr__(self, name):
        return getattr(self.common,name)

    def _boundary(self, label):
        now = set(self.scene.objects)
        additions = now-self.seen
        if additions:self.groups.setdefault(self.current,set()).update(additions)
        self.seen = now; self.current = label

    def mat(self, name, *args, **kwargs):
        if name.startswith('S14 shop plaster '):self._boundary('shop_'+name.rsplit(' ',1)[1])
        elif name == 'S14 low continuous shop infill':self._boundary('annex_pending')
        elif name == 'S14 warm streetlight metal':self._boundary('lamp_pending')
        return self.common.mat(name,*args,**kwargs)

    def box(self, name, *args, **kwargs):
        if name == 'S14 low connected street infill':
            self.annex_index += 1; self._boundary('annex_'+str(self.annex_index))
        elif name.startswith('S14 stepped real highrise mass '):
            self._boundary('tower_'+name.rsplit(' ',1)[1])
        return self.common.box(name,*args,**kwargs)

    def palm(self, *args, **kwargs):
        self.palm_index += 1; self._boundary('palm_'+str(self.palm_index))
        return self.common.palm(*args,**kwargs)

    def rod(self, name, *args, **kwargs):
        if name == 'S14 streetlamp upright':
            self.lamp_index += 1; self._boundary('lamp_'+str(self.lamp_index))
        return self.common.rod(name,*args,**kwargs)

    def area_light(self, name, *args, **kwargs):
        if name in ('S14 warm near storefront reflection','S14 cool narrow opposite facade reflection','S14 broad warm ground spill'):
            self._boundary('preserved_'+name)
        return self.common.area_light(name,*args,**kwargs)

    def finish(self):
        self._boundary('finished')
        ground = self.groups.pop('ground')
        for obj in ground:
            if obj.name.startswith('S14 continuous raised sidewalk'):
                label = 'left_walk' if obj.location.x < 0. else 'right_walk'
            elif obj.name.startswith('S14 physical street curb') and obj.location.x < 0.:
                label = 'left_curb'
            elif obj.name.startswith('S14 sidewalk transverse joint'):
                label = 'left_seams'
            else:label = 'preserved_ground'
            self.groups.setdefault(label,set()).add(obj)
        if (self.annex_index,self.palm_index,self.lamp_index) != (4,5,3):
            raise RuntimeError('Pinned S14 group construction count changed')
        return self.groups


def build_registered_context(common):
    """Call instead of common.build_location('neon_street') for S14 only."""
    import bpy
    from mathutils import Matrix, Vector
    from . import neon_architecture as baseline
    if hashlib.sha256(Path(baseline.__file__).read_bytes()).hexdigest() != BASE_SHA256:
        raise RuntimeError('Pinned S14 native architecture builder changed')
    data = profile(); scene = bpy.context.scene
    existing = set(scene.objects); proxy = _ConstructionGroups(common,scene)
    result = baseline.build_neon_architecture(proxy)
    groups = proxy.finish(); created = set(scene.objects)-existing
    grouped = set().union(*groups.values())
    if grouped != created or sum(len(v)for v in groups.values()) != len(created):
        raise RuntimeError('Registered S14 object ownership is incomplete or duplicated')
    missing = set(data['groups'])-set(groups)
    if missing:raise RuntimeError('Missing registered S14 groups: '+str(sorted(missing)))
    bpy.context.view_layer.update()
    matrices = {obj:obj.matrix_world.copy()for obj in created}
    signatures = {obj:_geometry_signature(obj)for obj in created}
    old_counts = (len(bpy.data.objects),len(bpy.data.meshes),len(bpy.data.materials),len(bpy.data.images),len(bpy.data.lights))
    receipt_groups=[]; controllers={}
    for label, group in groups.items():
        if label not in data['groups']:continue
        matrix = Matrix(data['groups'][label]['matrix_world_delta'])
        roots = [obj for obj in group if obj.parent not in group]
        if not roots:raise RuntimeError('S14 group has no transform root: '+label)
        for obj in roots:
            if obj.parent is not None:raise RuntimeError('Unexpected external parent of S14 group')
        # Keep the two factors separate. A nonuniform world scale applied to
        # a tilted rod/light produces shear in matrix @ original_world. Blender
        # decomposes an unparented object's assigned world matrix into TRS,
        # which cannot represent that product (shop_1's arch exposed this).
        # A native group parent preserves the original local transforms and
        # lets Blender evaluate the exact ordered product without changing any
        # mesh, UV, shader, modifier or emitter data.
        controller = bpy.data.objects.new('S14 registered group '+label, None)
        scene.collection.objects.link(controller)
        controller.empty_display_type = 'PLAIN_AXES'
        controller.empty_display_size = .1
        controller['s14_registered_group'] = label
        controller['role'] = 'static_world_affine_group'
        controller.matrix_world = matrix
        controllers[label] = controller
        for obj in roots:
            obj.parent = controller
            obj.matrix_parent_inverse.identity()
        receipt_groups.append({'id':label,'root_objects':[o.name for o in sorted(roots,key=lambda x:x.name)],
            'object_count':len(group),'transform_parent':controller.name,
            'matrix_world_delta':data['groups'][label]['matrix_world_delta']})
    bpy.context.view_layer.update()
    expected_counts = (old_counts[0]+len(controllers),*old_counts[1:])
    if expected_counts != (len(bpy.data.objects),len(bpy.data.meshes),len(bpy.data.materials),len(bpy.data.images),len(bpy.data.lights)):
        raise RuntimeError('Static S14 registration unexpectedly created data')
    if set(scene.objects)-existing-created != set(controllers.values()):
        raise RuntimeError('Static S14 registration added undeclared scene objects')
    if len(controllers) != len(data['groups']) or any(
            obj.type != 'EMPTY' or obj.data is not None or obj.parent is not None
            for obj in controllers.values()):
        raise RuntimeError('Static S14 registration requires one data-free parent per group')
    maximum_matrix_error=0.;worst_matrix_object=None
    for label,obj in controllers.items():
        expected=Matrix(data['groups'][label]['matrix_world_delta'])
        error=max(abs(a-b)for ra,rb in zip(expected,obj.matrix_world)for a,b in zip(ra,rb))
        if error>maximum_matrix_error:maximum_matrix_error=error;worst_matrix_object=obj.name
    for label,group in groups.items():
        matrix=Matrix(data['groups'][label]['matrix_world_delta']) if label in data['groups'] else Matrix.Identity(4)
        for obj in group:
            if _geometry_signature(obj) != signatures[obj]:raise RuntimeError('S14 registration changed source data: '+obj.name)
            expected=matrix@matrices[obj]
            error=max(abs(a-b)for ra,rb in zip(expected,obj.matrix_world)for a,b in zip(ra,rb))
            if error>maximum_matrix_error:maximum_matrix_error=error;worst_matrix_object=obj.name
    if maximum_matrix_error>2.e-4:
        raise RuntimeError('S14 group transform parity failed: '+str(worst_matrix_object)+
                           ' maximum error='+format(maximum_matrix_error,'.9g'))
    # Exact trunk contacts with the widened physical slab, including its XY
    # footprint. This does not certify foliage silhouettes or unseen topology.
    contacts=[]
    for i in range(6):
        group=groups['palm_'+str(i)]
        trunk=[o for o in group if o.type=='MESH'and o.name.startswith('PWA_Trunk')]
        if len(trunk)!=1:raise RuntimeError('S14 exact licensed trunk missing')
        points=[trunk[0].matrix_world@v.co for v in trunk[0].data.vertices]
        z=min(p.z for p in points);foot=[p for p in points if p.z<z+.002]
        slab_group=groups['left_walk' if i<3 else 'right_walk']
        if len(slab_group)!=1:raise RuntimeError('S14 palm support slab is ambiguous')
        slab=next(iter(slab_group));bounds=[slab.matrix_world@Vector(p)for p in slab.bound_box]
        low=[min(p[k]for p in bounds)for k in range(3)];high=[max(p[k]for p in bounds)for k in range(3)]
        gap=z-high[2];margin=min(min(p[k]-low[k],high[k]-p[k])for p in foot for k in(0,1))
        if abs(gap)>2.e-4 or margin<.03:raise RuntimeError('S14 palm lacks real supported footprint')
        contacts.append({'palm_index':i,'trunk':trunk[0].name,'support_slab':slab.name,'contact_gap_m':gap,'minimum_footprint_margin_m':margin})
    proof={'schema':REVISION,'module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'data_sha256':DATA_SHA256,'baseline_builder_sha256':BASE_SHA256,'fixed_world_all_frames':True,
        'registered_groups':receipt_groups,'maximum_native_matrix_error':maximum_matrix_error,
        'worst_native_matrix_object':worst_matrix_object,'native_matrix_error_limit':2.e-4,
        'native_transform_representation':'GROUP_PARENT_TIMES_UNCHANGED_ORIGINAL_LOCAL_TRANSFORMS',
        'new_data_free_transform_parents':len(controllers),
        'new_meshes_materials_images_lights_after_baseline_build':0,
        'source_mesh_UV_material_slots_lamp_powers_unchanged':True,
        'global_car_lights_world_texture_anchor_unchanged':True,'palm_contacts':contacts,
        'curb':data['curb'],'camera_diagnostic_sha256':data['diagnostic_sha256'],
        'actor_geometry_or_source_rasters_used':False,'visual_pass':False,'motion_pass':False,
        'status':'CANDIDATE_PENDING_NATIVE_270_273_276','limits':data['limits']}
    result['native_neon_architecture']['construction_coordinates_superseded_by_registered_context']=True
    result['native_neon_architecture']['registered_context_r14']=proof
    result['left_curb_x']=data['curb']['center_x_m']
    return result
