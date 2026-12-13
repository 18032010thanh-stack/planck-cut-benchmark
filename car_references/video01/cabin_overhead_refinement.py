"""Bounded observed overhead housing/support for S19 and S21.

Source410/411 and456/457/466 establish a rounded grey housing, a lower rim,
a dark small recess and a curved black support distinct from the flat brown
roof/visor region. 'Rear-view mirror back' is an interpretation, not an asset
label recovered from the author. The verified E46 source contains no such
central component. It does contain the genuine roof and glazing, retained.

Only the earlier authored full-width rectangular header is hidden: its exact
AABB blocks35--38% of the candidate housing rays. A thin pad follows actual
source roof-front vertices in its place. No camera, source car geometry,
glass, light, seat/wheel/contact anchor or character drawing is changed.
The highest source support outline cannot yet be reconciled with the current
camera/roof pair; the new support stays inside the genuine physical envelope.
"""
from __future__ import annotations
import hashlib
import json
import math
import struct

REVISION='V01_CABIN_OBSERVED_OVERHEAD_R12_MATTE_MATERIAL'
STATUS='CANDIDATE_PENDING_NATIVE_F410_F456'
PREFIX='V01_CABIN_OBSERVED_'
HOUSING_CENTER=(.13225834430388542,-.25270107160048455,1.2345019684622422)
HOUSING_SIZE=(.25787345296235875,.07076749199190817,.06501511705509301)
HOUSING_ROTATION=(
 (.8029148213943432,.5960937758316976,0.),
 (-.5845088524119199,.7873103861601726,.19619316322548197),
 (.1169495234594421,-.15752639860997908,.9805652669269801),
)
# These are actual original roof-front positions, not a made-up ceiling curve.
SOURCE_ROOF_FRONT=(
 (-.5041161,-.2267829,1.2800579),(-.4787566,-.2291455,1.2835060),
 (-.3979300,-.2330438,1.2956668),(-.2247604,-.2547109,1.3001910),
 (.0000001,-.2604838,1.3035374),(.2247605,-.2547109,1.3001910),
 (.4009981,-.2392886,1.2908039),(.4787567,-.2291455,1.2835060),
 (.5041162,-.2267829,1.2800579),
)
SUPPORT_POINTS=((.060,-.225,1.280),(.100,-.270,1.280),(.130,-.320,1.255),
                (.170,-.330,1.230),(.180,-.280,1.218))


def _add(a,b):return tuple(x+y for x,y in zip(a,b))
def _sub(a,b):return tuple(x-y for x,y in zip(a,b))
def _mul(a,s):return tuple(x*s for x in a)
def _dot(a,b):return sum(x*y for x,y in zip(a,b))
def _cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def _unit(a):return _mul(a,1./math.sqrt(_dot(a,a)))

def _housing_point(p):return tuple(HOUSING_CENTER[i]+sum(HOUSING_ROTATION[i][k]*p[k]for k in range(3))for i in range(3))


def housing_geometry(rings=24,sides=48):
    """Closed native ellipsoid with real depth and nondegenerate pole fans."""
    a,b,c=(v/2 for v in HOUSING_SIZE);vertices=[_housing_point((0,0,c))];faces=[]
    for j in range(1,rings):
        phi=math.pi*j/rings
        for i in range(sides):
            t=2*math.pi*i/sides
            vertices.append(_housing_point((a*math.sin(phi)*math.cos(t),b*math.sin(phi)*math.sin(t),c*math.cos(phi))))
    lower=len(vertices);vertices.append(_housing_point((0,0,-c)))
    for i in range(sides):faces.append((0,1+i,1+(i+1)%sides))
    for j in range(rings-2):
        row=1+j*sides;nextrow=row+sides
        for i in range(sides):faces.append((row+i,nextrow+i,nextrow+(i+1)%sides,row+(i+1)%sides))
    row=1+(rings-2)*sides
    for i in range(sides):faces.append((row+i,lower,row+(i+1)%sides))
    return vertices,faces


def tube_geometry(points,radius,sides=10,closed=False):
    points=list(points);vertices=[];faces=[]
    for i,p in enumerate(points):
        a=points[(i-1)%len(points)] if closed or i else points[0]
        b=points[(i+1)%len(points)] if closed or i<len(points)-1 else points[-1]
        axis=_unit(_sub(b,a));guide=(0,0,1)if abs(axis[2])<.9 else(1,0,0)
        right=_unit(_cross(axis,guide));up=_cross(axis,right)
        for j in range(sides):
            t=2*math.pi*j/sides;vertices.append(_add(p,_add(_mul(right,radius*math.cos(t)),_mul(up,radius*math.sin(t)))))
    for i in range(len(points)if closed else len(points)-1):
        a=i*sides;b=((i+1)%len(points))*sides
        for j in range(sides):faces.append((a+j,a+(j+1)%sides,b+(j+1)%sides,b+j))
    if not closed:
        faces.append(tuple(reversed(range(sides))));faces.append(tuple((len(points)-1)*sides+j for j in range(sides)))
    return vertices,faces


def _smoothed_support_points():
    # One local Chaikin pass rounds the observed rigid bracket's bends without
    # stateful simulation. Endpoints stay attached to roof/body.
    points=[SUPPORT_POINTS[0]]
    for a,b in zip(SUPPORT_POINTS,SUPPORT_POINTS[1:]):
        points.extend((_add(_mul(a,.75),_mul(b,.25)),_add(_mul(a,.25),_mul(b,.75))))
    points.append(SUPPORT_POINTS[-1]);return points


def pad_geometry():
    # Existing lining uses exact sourceX*.96 andZ-.032. The new narrow pad
    # sits4mm below and10mm aft of that same edge, instead of a15cm deep box.
    points=[(x*.96,y+.010,z-.036)for x,y,z in SOURCE_ROOF_FRONT]
    return tube_geometry(points,.0065,10)


def ring_geometry():
    a,b,c=(v/2 for v in HOUSING_SIZE);q=.67;r=math.sqrt(1-q*q)
    points=[_housing_point((a*r*math.cos(2*math.pi*i/64),b*q,c*r*math.sin(2*math.pi*i/64)))for i in range(64)]
    return tube_geometry(points,.0016,8,True)


def recess_geometry():
    # Closest point on the native ellipsoid to the uncertain two-view small
    # oval recess correspondence; conformed to the surface, never floating.
    target=(.12005464682973369,-.2636904348758261,1.2600397166260657)
    delta=_sub(target,HOUSING_CENTER);axes=tuple(x/2 for x in HOUSING_SIZE)
    local=tuple(sum(HOUSING_ROTATION[k][i]*delta[k]for k in range(3))for i in range(3))
    centre=_unit(tuple(local[i]/axes[i]for i in range(3)))
    tangent1=_unit(_cross(centre,(0,0,1)));tangent2=_cross(centre,tangent1)
    def sample(u,v):
        direction=_unit(_add(centre,_add(_mul(tangent1,u),_mul(tangent2,v))))
        position=tuple(axes[i]*direction[i]for i in range(3))
        normal=_unit(tuple(direction[i]/axes[i]for i in range(3)))
        return _housing_point(_add(position,_mul(normal,.0007)))
    vertices=[sample(0,0)]
    for i in range(40):
        t=2*math.pi*i/40;vertices.append(sample(.038*math.cos(t),.18*math.sin(t)))
    return vertices,[(0,1+i,1+(i+1)%40)for i in range(40)]


def _native_mesh(bpy,name,geometry,material,parent,smooth=True):
    vertices,faces=geometry;mesh=bpy.data.meshes.new(PREFIX+name+' mesh')
    mesh.from_pydata(vertices,[],faces);mesh.update();mesh.materials.append(material)
    for p in mesh.polygons:p.use_smooth=smooth
    obj=bpy.data.objects.new(PREFIX+name,mesh);bpy.context.scene.collection.objects.link(obj)
    obj.parent=parent;obj.matrix_parent_inverse.identity();obj.matrix_basis.identity()
    obj['scope']='V01_S19_S21_VISIBLE_CABIN';obj['construction']='Native rounded physical mesh, no image plane/reference texture'
    obj['component_identity']='Observed form; rear-view mirror interpretation remains inferred'
    return obj


def _geometry_hash(objects):
    digest=hashlib.sha256()
    for obj in sorted(objects,key=lambda o:o.name):
        digest.update(obj.name.encode()+b'\0')
        for row in obj.matrix_world:
            digest.update(struct.pack('<4d',*row))
        if obj.type=='MESH':
            digest.update(struct.pack('<3I',len(obj.data.vertices),len(obj.data.polygons),len(obj.data.loops)))
            for v in obj.data.vertices:digest.update(struct.pack('<3f',*v.co))
    return digest.hexdigest()


def build_cabin_overhead(frame,vehicle):
    """Isolated later-canary hook after vehicle and before final native render."""
    import bpy
    from . import common
    if not(393<=int(frame)<=422 or 456<=int(frame)<=474):return {'applied':False,'frame':frame}
    root=vehicle['root'] if isinstance(vehicle,dict)else vehicle
    header=bpy.data.objects.get('V01_INTERIOR_FRONT_HEADER')
    lining=bpy.data.objects.get('V01_E46_DERIVED_ROOF_LINING')
    if root is None or header is None or lining is None:raise RuntimeError('Cabin overhead requires the verified E46 and its existing derived header/lining')
    if any(obj.name.startswith(PREFIX)for obj in bpy.context.scene.objects):raise RuntimeError('Observed cabin overhead was applied twice')
    if header.parent!=root or lining.parent!=root:raise RuntimeError('Cabin replacement parent differs from verified vehicle root')
    if any(abs(a-b)>2e-6 for a,b in zip(header.location,(0,-.195,1.252))):raise RuntimeError('The old speculative header moved; ray proof must be reconsidered')
    # Source identity: every selected front-edge point must exist in the exact
    # existing source-derived lining, before creating its small pad replacement.
    original=[tuple(v.co)for v in lining.data.vertices];errors=[]
    for x,y,z in SOURCE_ROOF_FRONT:
        expected=(x*.96,y,z-.032)
        errors.append(min(math.sqrt(sum((a-b)**2 for a,b in zip(expected,p)))for p in original))
    if max(errors)>2e-6:raise RuntimeError('Source roof-front vertices no longer match the audited lining')
    bpy.context.view_layer.update();protected=list(root.children_recursive)
    before=_geometry_hash(protected);old_visibility=header.hide_render
    camera=bpy.context.scene.camera
    camera_before=(tuple(camera.location),tuple(camera.rotation_euler),camera.data.lens,camera.data.shift_x,camera.data.shift_y)
    light_before={o.name:(tuple(v for row in o.matrix_world for v in row),o.data.energy,tuple(o.data.color))for o in bpy.context.scene.objects if o.type=='LIGHT'}
    header.hide_render=True
    # R11 actual F410/F456 is conspicuously glossy/silver relative to the
    # source's broad grey/brown plastic response. This is a bounded material
    # correction, retaining the original two-view geometry and light rig.
    grey=common.mat(PREFIX+'grey curved housing',(.075,.068,.060),.62,0.)
    grey.node_tree.nodes.get('Principled BSDF').inputs['Coat Weight'].default_value=.025
    rim=common.mat(PREFIX+'thin dark housing seam',(.018,.019,.019),.36,.05)
    black=common.mat(PREFIX+'curved charcoal support',(.027,.024,.021),.45,.08)
    pad=common.mat(PREFIX+'narrow roof edge pad',(.055,.052,.048),.92)
    dark=common.mat(PREFIX+'small housing recess',(.005,.006,.006),.42)
    objects=[_native_mesh(bpy,'ROUNDED_HOUSING',housing_geometry(),grey,root),
             _native_mesh(bpy,'LOWER_RIM',ring_geometry(),rim,root),
             _native_mesh(bpy,'DARK_RECESS',recess_geometry(),dark,root),
             _native_mesh(bpy,'CURVED_SUPPORT',tube_geometry(_smoothed_support_points(),.009,12),black,root),
             _native_mesh(bpy,'NARROW_ROOF_EDGE_PAD',pad_geometry(),pad,root)]
    for obj in objects:
        obj['revision']=REVISION
    objects[-1]['asset_derivation']='Front-edge coordinates derived from licensed E46 roof; original exterior and lining unchanged'
    objects[-1]['source_asset_license']='CC-BY-4.0'
    # The source-derived interior roof is opaque fabric, not polished body
    # paint. Low-contrast object-space variation supplies material texture
    # without changing the original roof envelope, exposure or Fresnel glass.
    lining_mat=lining.data.materials[0]
    nodes,links=lining_mat.node_tree.nodes,lining_mat.node_tree.links
    shader=nodes.get('Principled BSDF')
    if shader is None:raise RuntimeError('Native lining Principled shader missing')
    coords=nodes.new('ShaderNodeTexCoord');coords.name='R12 headliner local coordinates'
    variation=nodes.new('ShaderNodeTexNoise');variation.name='R12 subtle fabric panel variation'
    variation.inputs['Scale'].default_value=4.8
    variation.inputs['Detail'].default_value=2.
    links.new(coords.outputs['Generated'],variation.inputs['Vector'])
    tones=nodes.new('ShaderNodeValToRGB');tones.name='R12 bounded warm charcoal fabric'
    tones.color_ramp.elements[0].position=.18
    tones.color_ramp.elements[0].color=(.060,.043,.029,1.)
    tones.color_ramp.elements[1].position=.82
    tones.color_ramp.elements[1].color=(.100,.077,.053,1.)
    links.new(variation.outputs['Fac'],tones.inputs['Fac'])
    links.new(tones.outputs['Color'],shader.inputs['Base Color'])
    shader.inputs['Roughness'].default_value=.90
    shader.inputs['Metallic'].default_value=0.
    shader.inputs['Coat Weight'].default_value=0.
    lining_mat['r12_scope']='S19/S21 interior fabric appearance only; original geometry and optical glass unchanged'
    bpy.context.view_layer.update();after=_geometry_hash(protected)
    if after!=before:raise RuntimeError('Cabin overhead changed protected roof/glass/seat/wheel/anchor geometry or transforms')
    camera_after=(tuple(camera.location),tuple(camera.rotation_euler),camera.data.lens,camera.data.shift_x,camera.data.shift_y)
    if camera_before!=camera_after:raise RuntimeError('Cabin overhead changed the existing camera')
    light_after={o.name:(tuple(v for row in o.matrix_world for v in row),o.data.energy,tuple(o.data.color))for o in bpy.context.scene.objects if o.type=='LIGHT'}
    if light_before!=light_after:raise RuntimeError('Cabin overhead changed existing physical lights')
    result={'applied':True,'frame':int(frame),'revision':REVISION,'status':STATUS,'quality_pass':False,
        'objects':[o.name for o in objects],'housing_center_vehicle_m':HOUSING_CENTER,'housing_size_m':HOUSING_SIZE,
        'housing_rotation':HOUSING_ROTATION,'source_roof_front_point_error_max_m':max(errors),
        'hidden_speculative_header':{'object_id':header.name,'previous_hide_render':old_visibility,
             'proof':'The original authored AABB blocks392/1106 housing samples in S19 and421/1106 in S21; source GLB has no rounded assembly.',
             'only_visibility_changed':True},
        'protected_geometry_sha256_before':before,'protected_geometry_sha256_after':after,
        'source_glb_roof_glass_and_seat_wheel_unchanged':True,'contact_anchors_unchanged':True,
        'camera_and_lights_unchanged':True,'observed_frames':[410,411,456,457,466],
        'r12_material_revision':{'housing_roughness':.62,'housing_metallic':0.,'housing_coat':.025,
            'headliner':'bounded warm charcoal low-contrast native procedural fabric colour',
            'new_image_textures':False,'scope':'S19/S21 only','acceptance':'PENDING_GITHUB_F410_F456'},
        'component_interpretation':'Rounded housing/lip/recess and curved mount observed; rear-view mirror identity inferred. Flat brown roof/visor area remains separate.',
        'current_optical_limits':['Highest apparent mount correspondence would triangulate above the real source roof; candidate mount stays inside physical envelope.',
          'S19 upper grey extent is partly title/flat-visor occluded and remains less constrained than the S21 rounded silhouette.',
          'Native material response, support silhouette and original header replacement need actual410/456 comparison.'],
        'reference_image_texture':False,'new_external_asset':False,'local_blender_execution':False}
    bpy.context.scene['cabin_overhead_diagnostics_json']=json.dumps(result,sort_keys=True)
    return result
