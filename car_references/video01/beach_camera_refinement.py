"""S16 rigid camera and native coastal palms, F293--332 only.

One fixed 28mm lens, a small observed camera dolly, grounded parked E46,
fixed world palms and intact native crowns. This is a render candidate;
numerical fit and successful construction are not visual acceptance.

Root integration:
1. Use camera_pose(frame) for the S16 camera; preserve car (-.9,0,0), yaw0.
2. After common.beach and camera creation, call refine_beach_context(frame,cam).
3. Coastal solar_state must use pixel_ray and camera_basis with this camera.
The atmosphere/palette modules are deliberately outside this file's scope.
"""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path

REVISION='V01_S16_R12_RIGID_CAMERA_NATIVE_PALMS_R01'
STATUS='CANDIDATE_PENDING_GITHUB_F300_F309_F329_AND_ALL_40_FRAMES'
FRAME_RANGE=(293,332)
REFERENCE_SHA256='f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
E46_SHA256='8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e'
PALM_SHA256='28175de1f330404e3c1875267f4685839d467badb1ae859f569a5a89947638df'
PALM_RECIPE='PWA_ARTICULATED_FAN_SKIRT_V2'
CAR_ORIGIN=(-.9,0.,0.)
CONTACT_WORLD=(-.0461461132001843,1.4191132857515427,.683716845648881)
SEATED_ROOT_WORLD=(.49157066938840804,1.6637610743652838,0.)
CAMERA_LOCATION_309=(-0.2979885597091763, 4.112947451114591, 0.8867314844235408)
CAMERA_AZIMUTH=-1.458844865587539
CAMERA_PITCH=-0.015734341051742876
LENS_MM=28.028469949527675
DOLLY_M_PER_20_FRAMES=0.06790457606744392
PALM_ATTACHMENT_NATIVE_Z=8.3
PALM_BASE_AXIS_NATIVE=(0.07295989990234375, -0.3102358439389397)
PALM_RECIPES=({'id': 'left_upright',
  'root_world': (42.719040993348706, -89.70346281740355, -0.0),
  'crown_scale': 1.9162409035632233,
  'shaft_length': 25.570211747540895,
  'tilt': 0.0,
  'yaw': 1.2972214684030983,
  'reference_crown_bbox': [-20, 477, 110, 660],
  'expected_alpha_crown_bbox_309': [-0.48388595781773347,
                                    477.0000000000005,
                                    109.99999999999358,
                                    660.0000000000025],
  'inferred_ground_pixel': [48, 950]},
 {'id': 'middle_upright',
  'root_world': (36.64187536037596, -118.51695285371353, -0.0),
  'crown_scale': 1.7928896079852923,
  'shaft_length': 21.0733333678647,
  'tilt': 0.0,
  'yaw': -0.8013183919976319,
  'reference_crown_bbox': [219, 643, 311, 764],
  'expected_alpha_crown_bbox_309': [223.17734401404311,
                                    639.2402259192844,
                                    302.6682525023765,
                                    767.7954098474734],
  'inferred_ground_pixel': [267, 947]},
 {'id': 'far_leaning',
  'root_world': (17.42460572852183, -50.60142885561564, -0.2596481104704167),
  'crown_scale': 0.9613917714344898,
  'shaft_length': 8.762504587041715,
  'tilt': 0.6984600196581177,
  'yaw': -0.06316144766530221,
  'reference_crown_bbox': [35, 733, 160, 857],
  'expected_alpha_crown_bbox_309': [36.7998197573898,
                                    731.2704757905453,
                                    157.16320074783602,
                                    859.5360654597256],
  'inferred_ground_pixel': [235, 960]},
 {'id': 'near_leaning',
  'root_world': (-23.815000620104982, -29.172561667812666, -0.47306585855383443),
  'crown_scale': 1.3160919060855534,
  'shaft_length': 22.84179292657581,
  'tilt': 1.0271551795806004,
  'yaw': -0.08684438017227315,
  'reference_crown_bbox': [747, 345, 1150, 585],
  'expected_alpha_crown_bbox_309': [747.1022016606541,
                                    344.86504509144913,
                                    1081.891142711896,
                                    585.1565921151472],
  'inferred_ground_pixel': [1869.3839121739104, 980]})


def _add(a,b):return tuple(x+y for x,y in zip(a,b))
def _sub(a,b):return tuple(x-y for x,y in zip(a,b))
def _mul(a,s):return tuple(x*s for x in a)
def _dot(a,b):return sum(x*y for x,y in zip(a,b))
def _cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def _unit(a):return _mul(a,1./math.sqrt(_dot(a,a)))

def camera_pose(frame):
    """Pure absolute-frame camera; native portrait sensor is vertical36mm."""
    frame=float(frame)
    if not FRAME_RANGE[0]<=frame<=FRAME_RANGE[1]:raise ValueError('S16 camera is scoped to F293--332')
    forward=(math.cos(CAMERA_PITCH)*math.cos(CAMERA_AZIMUTH),
             math.cos(CAMERA_PITCH)*math.sin(CAMERA_AZIMUTH),math.sin(CAMERA_PITCH))
    location=_add(CAMERA_LOCATION_309,_mul(forward,DOLLY_M_PER_20_FRAMES*(frame-309.)/20.))
    return {'location':location,'target':_add(location,_mul(forward,7.)),
            'lens':LENS_MM,'roll':0.,'shift_x':0.,'shift_y':0.,'focus':None,
            'sensor_fit':'VERTICAL','sensor_height':36.,'frame_zero_based':frame,
            'revision':REVISION,'status':STATUS,'car_root_world_preserved':CAR_ORIGIN}

def camera_basis(frame=309):
    """Pure world origin/forward/right/up and focal length in1080x1920px."""
    pose=camera_pose(frame);forward=_unit(_sub(pose['target'],pose['location']))
    right=_unit(_cross(forward,(0.,0.,1.)));up=_cross(right,forward)
    return {'origin':pose['location'],'forward':forward,'right':right,'up':up,
            'focal_pixels':1920.*LENS_MM/36.,'image_size':(1080,1920)}

def pixel_ray(pixel,frame=309,normalize=False):
    """World ray through native top-left-origin pixel; forward-depth1 default.

    position = camera_basis(frame)['origin'] + depth * pixel_ray(pixel,frame)
    uses camera-forward depth in metres. normalize=True returns a unit ray.
    """
    basis=camera_basis(frame);focal=basis['focal_pixels']
    ray=_add(basis['forward'],_add(_mul(basis['right'],(float(pixel[0])-540.)/focal),
                                  _mul(basis['up'],(960.-float(pixel[1]))/focal)))
    return _unit(ray) if normalize else ray

def project_native(point,frame=309):
    """Return (x_px,y_px,forward_depth_m); raise for points behind the lens."""
    basis=camera_basis(frame);delta=_sub(point,basis['origin']);depth=_dot(delta,basis['forward'])
    if depth<=0:raise ValueError('S16 projection point is behind the camera')
    focal=basis['focal_pixels']
    return (540.+focal*_dot(delta,basis['right'])/depth,
            960.-focal*_dot(delta,basis['up'])/depth,depth)

def _legacy_palm_roots():
    # Selection only: these are exactly common.beach's prior fixed world roots.
    camera=(.2,5.5,.8);forward=_unit(_sub((-.05,0.,.845),camera))
    right=_unit(_cross(forward,(0.,0.,1.)));up=_cross(right,forward);focal=1920.*43./36.
    roots=[]
    for x,y,z in [(40,550,15.),(268,675,16.),(235,1000,0.),(1450,1010,0.)]:
        ray=_add(forward,_add(_mul(right,(x-540.)/focal),_mul(up,(960.-y)/focal)))
        point=_add(camera,_mul(ray,(z-camera[2])/ray[2]));roots.append((point[0],point[1],0.))
    return roots

def _uv_hash(mesh):
    import struct
    digest=hashlib.sha256()
    for layer in mesh.uv_layers:
        digest.update(layer.name.encode()+b'\0')
        for row in layer.data:digest.update(struct.pack('<2f',*row.uv))
    return digest.hexdigest()

def refine_beach_context(frame,camera):
    """Refit only the four existing beach palm instances after camera creation.

    Original refined crown geometry moves rigidly; source bark shaft is
    extended below the shared native8.3m attachment. Leaning basal rings are
    planted below Z0, with the highest basal vertex at the ground plane.
    Camera/car/ground/ocean/materials/UVs and contact locators are not mutated.
    """
    frame=int(frame)
    if not FRAME_RANGE[0]<=frame<=FRAME_RANGE[1]:
        return {'schema':REVISION,'frame':frame,'applied':False,'status':'OUTSIDE_S16'}
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    from .palm_geometry import _mesh_signature
    if camera is not bpy.context.scene.camera:raise RuntimeError('S16 requires the actual scene camera')
    expected=camera_pose(frame);bpy.context.view_layer.update()
    if ((camera.matrix_world.translation-Vector(expected['location'])).length>2e-4 or
            abs(camera.data.lens-LENS_MM)>2e-4 or camera.data.sensor_fit!='VERTICAL' or
            abs(camera.data.sensor_height-36.)>1e-4):
        raise RuntimeError('Apply the coupled S16 camera before its fixed world palm refinement')
    if ((camera.matrix_world.to_3x3()@Vector((0,0,-1))).normalized()-Vector(camera_basis(frame)['forward'])).length>2e-5:
        raise RuntimeError('S16 camera bearing differs from its calibration')
    asset=Path(__file__).resolve().parents[1]/'assets/nature-palm-kit.glb'
    if hashlib.sha256(asset.read_bytes()).hexdigest()!=PALM_SHA256:raise RuntimeError('S16 palm source hash changed')
    candidates=[o for o in bpy.context.scene.objects if o.type=='EMPTY' and o.get('pwa_geometry_recipe')==PALM_RECIPE]
    if len(candidates)!=4:raise RuntimeError('S16 must have exactly the four original coastal PWA instances')
    ordered=[]
    for old in _legacy_palm_roots():
        matches=[o for o in candidates if (o.matrix_world.translation-Vector(old)).length<.002]
        if len(matches)!=1:raise RuntimeError('Original S16 palm layout no longer matches its audited recipe')
        ordered.append(matches[0])
    if len(set(ordered))!=4:raise RuntimeError('S16 palm selection is not one-to-one')
    allowed=set(ordered)
    for root in ordered:allowed.update(root.children)
    protected={o.name:(o.data.as_pointer() if o.data else None,tuple(x for row in o.matrix_world for x in row),bool(o.hide_render))
               for o in bpy.context.scene.objects if o not in allowed}
    records=[]
    for root,spec in zip(ordered,PALM_RECIPES):
        inverse=root.matrix_world.inverted();parts=list(root.children)
        trunk=[o for o in parts if o.type=='MESH' and o.name.startswith('PWA_Trunk')]
        if len(trunk)!=1 or len(parts)!=3:raise RuntimeError('S16 expects the complete native three-part palm')
        trunk=trunk[0];matrix=inverse@trunk.matrix_world
        original_trunk=[matrix@v.co for v in trunk.data.vertices]
        bottom=[v for v in original_trunk if v.z<=.01]
        axis=tuple(sum(v[k] for v in bottom)/len(bottom) for k in range(2))
        if max(abs(a-b)for a,b in zip(axis,PALM_BASE_AXIS_NATIVE))>2e-4:
            raise RuntimeError('S16 native trunk base axis changed')
        changes=[];scale=spec['crown_scale'];length=spec['shaft_length'];delta=length/scale-PALM_ATTACHMENT_NATIVE_Z
        for obj in parts:
            source=obj.data;source_hash=_mesh_signature(source);uv_before=_uv_hash(source)
            to_root=inverse@obj.matrix_world;from_root=to_root.inverted()
            original=[to_root@v.co for v in source.vertices]
            mesh=source.copy();mesh.name=source.name+' S16 coastal native proportions';obj.data=mesh
            for vertex,point in zip(mesh.vertices,original):
                z=(point.z*length/(PALM_ATTACHMENT_NATIVE_Z*scale)
                   if obj is trunk and point.z<PALM_ATTACHMENT_NATIVE_Z else point.z+delta)
                vertex.co=from_root@Vector((point.x-axis[0],point.y-axis[1],z))
            mesh.update()
            if obj is trunk and mesh.has_custom_normals:
                mesh.normals_split_custom_set([(0.,0.,0.)]*len(mesh.loops))
            if _uv_hash(mesh)!=uv_before or _mesh_signature(source)!=source_hash:
                raise RuntimeError('S16 palm operation changed a source mesh or original UV data')
            crown_error=None
            if obj is not trunk:
                shift=Vector((-axis[0],-axis[1],delta))
                crown_error=max(((to_root@v.co)-a-shift).length for v,a in zip(mesh.vertices,original))
                if crown_error>2e-4:raise RuntimeError('S16 crown was deformed instead of moved rigidly')
            changes.append({'object_id':obj.name,'role':'trunk' if obj is trunk else 'rigid_native_crown',
                'source_mesh_geometry_uv_sha256':source_hash,'uv_sha256':uv_before,'uv_preserved':True,
                'materials_preserved':True,'vertices':len(mesh.vertices),'faces':len(mesh.polygons),
                'crown_translation_residual_native_m':crown_error,
                'operation':'Extend source shaft below native attachment' if obj is trunk else 'Rigid translation, followed by one uniform whole-tree scale'})
        root.location=spec['root_world'];root.rotation_mode='XYZ'
        root.rotation_euler=(0.,spec['tilt'],spec['yaw']);root.scale=(scale,)*3
        root['s16_palm_revision']=REVISION;root['s16_palm_role']=spec['id'];root['s16_static_world']=True
        bpy.context.view_layer.update()
        world_trunk=[trunk.matrix_world@v.co for v in trunk.data.vertices]
        basal=[p for p,old in zip(world_trunk,original_trunk) if old.z<=.01]
        basal_max=max(p.z for p in basal)
        if abs(basal_max)>5e-4 or max(p.z for p in world_trunk)<1:
            raise RuntimeError('S16 tree must have a planted native base and an above-ground shaft')
        record={'id':spec['id'],'root_id':root.name,'root_world':list(root.location),'scale':scale,
                'shaft_length_m':length,'tilt_rad':spec['tilt'],'yaw_rad':spec['yaw'],
                'basal_ring_z_range_m':[min(p.z for p in basal),basal_max],
                'expected_alpha_supported_crown_bbox_309':spec['expected_alpha_crown_bbox_309'],
                'source_image_bounds_are_not_native_render_pass':True,'parts':changes}
        records.append(record);root['s16_palm_receipt_json']=json.dumps(record,sort_keys=True)
    bpy.context.view_layer.update()
    for name,before in protected.items():
        obj=bpy.context.scene.objects.get(name)
        after=(obj.data.as_pointer() if obj and obj.data else None,
               tuple(x for row in obj.matrix_world for x in row) if obj else None,bool(obj.hide_render) if obj else None)
        if before!=after:raise RuntimeError('S16 palm refinement changed a protected scene object: '+name)
    contact={}
    for name,point in [('rear_panel_touch',CONTACT_WORLD),('beach_sit',SEATED_ROOT_WORLD)]:
        native=world_to_camera_view(bpy.context.scene,camera,Vector(point))
        pixels=(1080*native.x,1920*(1-native.y));analytic=project_native(point,frame)
        if max(abs(a-b)for a,b in zip(pixels,analytic[:2]))>.02:
            raise RuntimeError('S16 native camera projection differs from its analytic calibration')
        contact[name]={'world_m':point,'native_pixel':pixels,'forward_depth_m':analytic[2],
                       'locator_not_moved':True,'anatomical_contact_pass':False}
    receipt={'schema':REVISION,'frame_zero_based':frame,'applied':True,'status':STATUS,'quality_pass':False,
             'source_module_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             'reference_sha256':REFERENCE_SHA256,'palm_source_sha256':PALM_SHA256,
             'camera_pose':expected,'camera_basis':camera_basis(frame),'palms':records,
             'native_contact_projections':contact,'protected_object_count':len(protected),
             'camera_car_ground_ocean_materials_uv_and_locators_not_changed_by_hook':True,
             'static_world':True,'character_artwork_created':False,
             'limits':['Reference tire/rear silhouette differs from the locked E46; no mesh warp.',
                       'Palm hidden roots and metre-scale depths are inferred from rigid perspective; canopy alpha and wind need native QA.',
                       'Native canaries300/309/329 and all40frames at24FPS are required.']}
    bpy.context.scene['beach_camera_refinement_json']=json.dumps(receipt,sort_keys=True)
    return receipt
