"""S17 held 2D ink pose on one fixed world drawing plane.

This is an authored flat vector drawing, not a shaded3D character or NPR rig.
One immutable mesh is instanced for the30 exposure records. All frames share
the same world root, two sole landmarks, body height and raised-hand cue. Only
the physical camera and the existing shutter move. Nothing calls ground(pixel).
Native three-frame review remains required before this candidate is accepted.
"""
import json
import math

import bpy
import numpy as np
from mathutils import Vector as V
import ink
import meshink as m
from structure import memo

VERSION = 'shutter.standing.fixed_plane.v02-candidate'
MESH_NAME = 'Master.S17.HeldHost.FixedInk.v02'
ROOT = V((0.6998438666826216, -1.1516299486816701, 0.003))
FACE_HEIGHT = 1.4091297768524031
UNIT = FACE_HEIGHT/846.
PLANE_YAW = -0.03342641127160665
RIGHT = V((math.cos(PLANE_YAW),-math.sin(PLANE_YAW),0.))
UP = V((0.,0.,1.))
FRONT = RIGHT.cross(UP)
LAYER_METERS = .000002
SOLE_HALF = 119.28804799409265/2.
PALM = (-152.60772536502543,223.40460013726488)
NEAR_ROT = -.12
# The center of ink.grip is approximately(0,-26) from its cuff. Both the
# glyph and the center use this one held authored transform.
NEAR_WRIST = (PALM[0]-26*math.sin(NEAR_ROT),PALM[1]+26*math.cos(NEAR_ROT))
NEAR_ELBOW = (-160.,273.)
FAR_ELBOW = (126.,289.)
FAR_WRIST = (132.,432.)


def world_point(x,y,layer=0):
    return ROOT+RIGHT*(x*UNIT)+UP*((846.-y)*UNIT)+FRONT*(layer*LAYER_METERS)


class _FixedInk(m.Cel):
    """Use the existing native path tessellator; keep vertices on a fixed plane."""
    def __init__(self,frame):
        super().__init__(frame,'Host shutter held',m.depth(ROOT))
        self.sole_layers = {}

    def finish_mesh(self):
        if not self.vertices:raise ValueError('Empty S17 drawing')
        vertices = [tuple(world_point(x,y,n)) for x,y,n,_ in self.vertices]
        mesh = bpy.data.meshes.new(MESH_NAME)
        mesh.from_pydata(vertices,[],self.faces)
        for color in self.colors:mesh.materials.append(m.material(color))
        mesh.polygons.foreach_set('material_index',np.asarray(self.indices,dtype=np.int32))
        mesh.update()
        mesh['master_profile'] = VERSION
        mesh['sole_layers_json'] = json.dumps(self.sole_layers,sort_keys=True)
        mesh['drawing_topology'] = 'authored2D fill/stroke triangles on one fixed vertical plane'
        # Both black sole contours contain the edge point at local(0,0).
        # These physical points, including constant paint-order separation,
        # are the actual rendered sole anchors used by the receipt below.
        soles = [world_point(side*SOLE_HALF,846.,self.sole_layers[str(side)]) for side in (-1,1)]
        mesh['sole_world_json'] = json.dumps([list(p) for p in soles])
        from mathutils.bvhtree import BVHTree
        tree = BVHTree.FromPolygons([v.co for v in mesh.vertices],
                                    [p.vertices for p in mesh.polygons],all_triangles=True)
        for point in soles:
            nearest,_,_,distance = tree.find_nearest(point)
            if nearest is None or distance>.000005:
                raise ValueError('S17 sole landmark is absent from native mesh')
        return mesh


def _mesh(frame):
    cached = bpy.data.meshes.get(MESH_NAME)
    if cached is not None:
        if cached.get('master_profile')!=VERSION:raise ValueError('Stale S17 held drawing mesh')
        return cached
    cel = _FixedInk(frame)
    saved_leg,saved_viseme = ink.leg,ink.viseme

    def standing_leg(a,e,b,side,back=False,profile=None):
        # Source feet are adjacent rounded front views; the former side-pointed
        # boots and209-unit sole spread made a different stance. The legs and
        # the drawn sole patches are now one held narrow-standing family.
        color = '616063' if side>0 else '777679'
        for d,value in ((5,ink.K),(0,color)):
            ink.taper(a,e,45+d,38+d,value)
            ink.taper(e,b,38+d,36+d,value,False)
        ink.push(side*SOLE_HALF,846.)
        cel.sole_layers[str(side)] = cel.n+1
        # Bottom is exactlyy=0; no stroke extends beneath the actual support.
        ink.p('M-66 -83 Q-34 -108 17 -100 Q54 -96 66 -56 L70 -24 Q68 -3 35 0 L0 0 -38 0 Q-69 -6 -70 -30Z',ink.K)
        ink.p('M-59 -78 Q-33 -98 16 -91 Q48 -89 58 -53 L61 -25 Q59 -12 32 -9 L-35 -9 Q-59 -14 -61 -33Z','e9e6de')
        ink.p('M-55 -28 Q-7 -17 56 -26',None,3.1,'655f62')
        ink.pop()

    try:
        ink.leg = standing_leg
        ink.viseme = 'closed'
        # The source holds the released thumb upright after theS16 press.
        # A tiny ink fob and this thumb sit behind the existing grip glyph;
        # the hand/object relationship is fixed in the same drawing plane.
        ink.push(*NEAR_WRIST,NEAR_ROT)
        ink.p('M-13 -52 L12 -52 14 -25 -12 -24Z','171417',2.5)
        ink.p('M-3 -36 Q-13 -39 -9 -55 L-10 -83 Q-10 -91 -3 -91 Q3 -91 4 -82 L5 -58 10 -44Z',ink.SK,3.5)
        ink.pop()
        legs = [((-54.,619.),(-SOLE_HALF,768.)),((57.,621.),(SOLE_HALF,768.))]
        arms = [(NEAR_ELBOW,NEAR_WRIST,'grip',NEAR_ROT),
                (FAR_ELBOW,FAR_WRIST,'hang',0.)]
        ink.actor(0,0,1,446,'idle','smug',0,turn=-.41,tilt=-.07,
                  arms=arms,legs=legs,blink=0,breath_scale=0)
    finally:
        ink.leg,ink.viseme = saved_leg,saved_viseme
    return cel.finish_mesh()


def _support(point):
    sidewalk = m.scene.objects.get('V2 front sidewalk')
    if sidewalk is None or sidewalk.type!='MESH':raise ValueError('Missing S17 physical sidewalk')
    origin = point+UP
    inv = sidewalk.matrix_world.inverted_safe()
    ok,hit,normal,index = sidewalk.ray_cast(inv@origin,(inv.to_3x3()@(-UP)).normalized())
    if not ok:raise ValueError('S17 sole has no sidewalk support')
    support = sidewalk.matrix_world@hit
    normal = (inv.to_3x3().transposed()@normal).normalized()
    if normal.z<.999 or abs((point-support).z-.003)>.00001:
        raise ValueError(('S17 invalid upward sole support',tuple(point),tuple(support),tuple(normal)))
    return support,normal,sidewalk.name,index


def act(frame,notes):
    """Replacement for the S17 branch only; camera helper must run first."""
    if not 446<=frame<=475:raise ValueError(('S17 exposure outside held shot',frame))
    if m.scene.get('master_s17_camera_revision')!='s17-joint-reveal-camera-02-candidate':
        raise ValueError('S17 requires the fixed-support camera candidate before drawing')
    mesh = _mesh(frame)
    obj = bpy.data.objects.new('Astra.%04d.Host shutter held'%frame,mesh)
    m.scene.collection.objects.link(obj)
    obj.visible_diffuse=False;obj.visible_glossy=True;obj.visible_transmission=True;obj.visible_shadow=True
    obj.pass_index=5;obj['drawing']='Host shutter held';obj['exposure']=frame
    obj['master_profile']=VERSION;obj['support_depth']=m.depth(ROOT)
    m.held(obj,frame)
    feet = [V(p) for p in json.loads(mesh['sole_world_json'])]
    supported = [_support(p) for p in feet]
    joints = {'root':ROOT,'face_origin':world_point(0,0),'palm0':world_point(*PALM)}
    for i,side in enumerate((-1,1)):
        for name,p in [('hip',(side*43.,425.)),('knee',((-54.,619.) if i==0 else (57.,621.))),
                       ('ankle',(side*SOLE_HALF,768.))]:
            joints[name+str(i)] = world_point(*p)
        joints['sole'+str(i)] = feet[i]
    for i,(elbow,wrist) in enumerate(((NEAR_ELBOW,NEAR_WRIST),(FAR_ELBOW,FAR_WRIST))):
        joints['shoulder'+str(i)] = world_point((-1 if i==0 else 1)*91.,157.)
        joints['elbow'+str(i)] = world_point(*elbow)
        joints['wrist'+str(i)] = world_point(*wrist)
    memo(notes,frame,'stationary remote hold while shutter rises','V2 rolling shutter control',
         feet,-UP,'V2 front sidewalk',joints)
    notes[-1].update(
        motion_binding=dict(profile=VERSION,exposure_hold=[446,475],source='sourceMP4 F446–475',
                            method='A+B: native held standing ink, fixed world drawing plane and broad front soles',
                            visual_gate='CANDIDATE_REQUIRES_NATIVE_446_461_475'),
        fixed_world=dict(root=list(ROOT),sole_anchors=[list(p) for p in feet],
                         face_height_m=FACE_HEIGHT,meters_per_ink_unit=UNIT,
                         drawing_plane_right=list(RIGHT),mesh_name=mesh.name,
                         declaration='every exposure instances identical immutable 2D geometry'),
        physical_supports=[dict(object=name,polygon=index,point=list(p),normal=list(n),clearance_m=.003)
                           for p,n,name,index in supported],
        screen_landmarks={name:list(m.screen(p)) for name,p in joints.items()},
        shutter_z=float(m.scene.objects['V2 rolling shutter control'].matrix_world.translation.z),
        pose_hold=dict(blink=0,breath=0,mouth='closed',raised_hand='fixed grip around ink fob; released thumb held upright; no new press'))
    return obj
