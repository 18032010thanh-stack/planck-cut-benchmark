"""Native paper and stencil art for the observed Video 1 F383-F400 transition.

This is an authored candidate, not a recovered particle simulation or an exact
bill count. Positions/widths describe the observed screen envelope: compact
F383, the F384 expansion, large foreground paper by F386, then downward exits.
The six observed pose holds affect paper only; SOLD has its own timeline.
No reference pixels, generated images, new scans, or new font assets are used.

The pure trajectory functions can be checked without importing Blender. The
production builder is called only by the GitHub Blender driver.
"""
from __future__ import annotations

import json
import math
import random


ASPECT_RATIO = 6.14 / 2.61
REFERENCE_SHA256 = 'f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92'
SEED = 382553
POSE_HOLDS = {385:384, 388:387, 391:390, 394:393, 397:396, 400:399}
KEY_FRAMES = (386, 388, 394, 398, 400)

# The R06 continuous comparison exposes poses missed by the first sparse audit.
# These are selected, visible foreground tracks, not a recovered particle count.
# u/v/width are referenced to the full portrait image.  Euler values are the
# inferred rigid orientation needed to present the observed paper silhouette.
# Frame-to-frame identity through dense overlaps remains inferred.  Each native
# mesh nevertheless retains one id, one UV layout and one crease topology.
TRACK_POSE_CORRECTIONS = {
    'upper_reverse': (
        (386,(.52,.10,.60),(.08,-.10,3.24)),
        (390,(.80,.19,.77),(.12,-.06,4.18)),
        (393,(.96,.10,.86),(.05,.10,4.28)),
        (396,(1.13,.48,.76),(.15,.12,4.34)),
        (398,(1.18,.85,.65),(.32,.16,4.50)),
        (399,(1.21,1.07,.60),(.40,.20,4.65)),
    ),
    'upper_middle_wave': (
        (386,(.57,.27,.70),(.10,.08,-.24)),
        (390,(.68,.71,1.04),(.14,-.08,-.19)),
        (393,(.94,.50,.66),(.18,.12,-.55)),
        (396,(1.06,.70,.80),(.32,.20,-.60)),
        (398,(1.12,.92,.68),(.48,.18,-.42)),
        (399,(1.18,1.12,.65),(.64,.20,-.20)),
    ),
    'upright_fold': (
        (386,(.51,.23,.42),(.80,.15,1.42)),
        (390,(.63,.27,.40),(1.12,.10,1.34)),
        (393,(.54,.23,.28),(1.25,.08,1.48)),
        (396,(.55,.42,.40),(1.26,.10,1.48)),
        (398,(.57,.56,.45),(1.25,.08,1.46)),
        (399,(.585,.71,.43),(1.25,.08,1.46)),
    ),
    'upper_left_dark': (
        (386,(.30,.035,.65),(1.08,.10,.08)),
        (390,(.34,.23,.66),(1.16,.12,-.40)),
        (393,(.35,.34,.69),(1.20,.18,-.55)),
        (396,(.23,.47,.70),(1.24,.16,-.22)),
        (398,(.12,.65,.67),(1.29,.14,-.18)),
        (399,(.07,.74,.65),(1.32,.12,-.08)),
    ),
    'middle_downward': (
        (386,(.66,.55,.62),(2.92,.15,.78)),
        (390,(.63,.41,.65),(2.95,.12,.25)),
        (393,(.65,.39,.62),(1.10,.20,.15)),
        (396,(.38,.54,.64),(1.22,.15,-.17)),
        (398,(.20,.69,.58),(1.35,.12,-.12)),
        (399,(.13,.82,.57),(1.40,.10,-.08)),
    ),
    'lower_right_upright': (
        (386,(.84,.87,.52),(.20,.25,-1.02)),
        (390,(.84,.98,.63),(.60,.20,-1.15)),
        (393,(.98,.84,.65),(.45,.20,-.92)),
        (396,(1.03,.91,.59),(.65,.25,-.78)),
        (398,(1.08,1.05,.58),(.85,.28,-.55)),
        (399,(1.10,1.16,.55),(1.05,.30,-.40)),
    ),
    'lower_center_diagonal': (
        (386,(.34,.93,.58),(.30,.30,.74)),
        (390,(.65,.99,.68),(.40,.22,1.16)),
        (393,(.67,1.11,.67),(.55,.30,1.30)),
        (396,(.62,1.10,.70),(.90,.28,1.40)),
        (398,(.55,1.08,.76),(1.32,.20,.55)),
        (399,(.50,1.11,.80),(1.40,.18,.35)),
    ),
    'bottom_left_edge': (
        (386,(.15,.94,.60),(.18,1.15,.10)),
        (390,(.10,1.15,.65),(.48,.85,-.20)),
        (393,(.10,1.17,.72),(.65,.60,-.30)),
        (396,(.16,1.16,.78),(.95,.25,-.15)),
        (398,(.20,1.07,.84),(1.25,.15,-.18)),
        (399,(.22,1.035,.90),(1.32,.12,-.20)),
    ),
}

# Most source silhouettes are broad planar panels joined by a crease, with a
# few softer curved notes. The first candidate used a two-wave sinusoid on
# every sheet, shortening its projected span and giving repeated ribbon forms.
PAPER_PROFILES = {
    'upper_reverse':('flat',.10),
    'upper_right_curl':('end_fold',.68),
    # R12 F390: this specific foreground note has a continuous broad curl,
    # not two stiff planes joined at the centre. Keep its ID/pose/UV and the
    # other notes' crease choices; the material-axis fix remains untouched.
    'upper_middle_wave':('soft_curve',1.45),
    'upright_fold':('flat',.10),
    'left_diagonal_tail':('flat',.10),
    'right_edge_back':('end_fold',.70),
    'lower_left_white_curl':('soft_curve',.52),
    'lower_right_upright':('crease',.60),
    'lower_right_horizontal':('flat',.12),
    'lower_center_diagonal':('crease',.52),
    'middle_downward':('end_fold',1.10),
    'bottom_left_edge':('flat',.10),
    'upper_left_dark':('crease',.65),
    'late_narrow_tail':('flat',.10),
}

# Each tuple is (id, five (screen u, screen v, nominal long-edge width) keys,
# Euler XYZ at F386, angular increment per four observed frames, curl, twist).
# Width is deliberately authored in projection. Depth controls occlusion;
# changing depth is NOT claimed as the cause of growth.
HERO_TRACKS = (
    ('upper_reverse', ((.49,.10,.65),(.51,.015,.78),(.88,.105,.84),(1.12,.96,.60),(1.18,1.35,.55)),
     (.08,-.10,3.24), (.13,.18,-1.30), .82, .16),
    ('upper_right_curl', ((.75,.25,.63),(.78,.26,.76),(.80,.50,.70),(.86,1.05,.50),(.93,1.30,.50)),
     (.40,.10,.12), (.40,-.45,-.44), 1.18, -.18),
    ('upper_middle_wave', ((.43,.285,.63),(.45,.31,.67),(.43,.39,.52),(.24,.87,.43),(.10,1.15,.40)),
     (.20,.12,-.30), (1.12,.16,.45), 1.24, .12),
    ('upright_fold', ((.50,.20,.48),(.64,.19,.58),(.54,.32,.53),(.57,.82,.44),(.56,1.07,.30)),
     (.15,.10,1.45), (.18,.26,-.10), 1.42, -.12),
    ('left_diagonal_tail', ((.10,.15,.62),(.03,.23,.67),(.13,.12,.65),(-.03,.64,.42),(.08,.73,.33)),
     (.12,.20,-.85), (1.25,.25,.48), .75, .10),
    ('right_edge_back', ((.98,.19,.55),(1.06,.12,.63),(1.15,.75,.60),(1.20,1.25,.55),(1.25,1.55,.48)),
     (3.00,.25,.18), (.55,-.38,.75), .85, -.16),
    ('lower_left_white_curl', ((.15,.70,.68),(.16,.87,.62),(.08,1.20,.57),(-.02,1.52,.48),(-.10,1.72,.42)),
     (.18,.18,-.12), (-.62,.34,.36), 1.55, .16),
    ('lower_right_upright', ((.84,.87,.52),(.92,.91,.60),(1.10,1.30,.50),(1.15,1.60,.44),(1.22,1.84,.38)),
     (.20,.25,-1.02), (.65,.55,-.36), .95, -.20),
    ('lower_right_horizontal', ((.82,.71,.56),(.87,.76,.61),(.91,1.10,.60),(1.04,1.40,.48),(1.10,1.70,.42)),
     (2.96,-.22,-.25), (.52,-.45,-.42), .68, .12),
    ('lower_center_diagonal', ((.34,.93,.58),(.30,1.12,.60),(.40,1.55,.50),(.42,1.80,.42),(.48,2.05,.40)),
     (.30,.30,.74), (-.55,.80,.65), .90, .16),
    ('middle_downward', ((.59,.58,.40),(.65,.63,.42),(.69,.78,.48),(.65,.91,.40),(.60,1.20,.30)),
     (2.85,.30,.92), (.72,.60,.60), 1.12, -.14),
    ('bottom_left_edge', ((.15,.94,.60),(.10,1.18,.65),(-.10,1.70,.50),(-.10,1.95,.40),(-.15,2.20,.35)),
     (.18,1.15,.10), (.68,-.65,-.82), 1.16, -.14),
    ('upper_left_dark', ((.32,.15,.55),(.35,.05,.65),(.25,.28,.60),(.20,.64,.50),(.15,1.12,.45)),
     (1.08,.15,.40), (.48,.28,-.38), .78, .14),
    ('late_narrow_tail', ((.50,.015,.70),(.70,-.08,.73),(.60,.15,.64),(.50,.65,.46),(.51,.88,.35)),
     (.32,1.12,.12), (.52,.36,.54), .88, -.12),
)


def _lerp(a, b, t):
    return a + (b - a) * t


def _curve(keys, frame):
    """Linear interpolation of explicit poses; no inferred extra easing."""
    if frame <= keys[0][0]:
        return keys[0][1]
    for (fa, va), (fb, vb) in zip(keys, keys[1:]):
        if frame <= fb:
            t = (frame-fa)/(fb-fa)
            if isinstance(va, tuple):
                return tuple(_lerp(a,b,t) for a,b in zip(va,vb))
            return _lerp(va,vb,t)
    return keys[-1][1]


def _track_rows():
    rows = list(HERO_TRACKS)
    # Twenty-four supporting sheets fill the visible column/edge clusters.
    # Their count is an implementation choice, explicitly not a measured total.
    parents = (0,1,2,3,4,5,6,7,8,9,10,11,12,13,0,1,2,3,4,6,8,10,12,13)
    for i, parent in enumerate(parents):
        rng = random.Random(SEED + 104729*(i+30))
        name, positions, rotation, spin, curl, twist = HERO_TRACKS[parent]
        dx,dy = rng.uniform(-.13,.13),rng.uniform(-.075,.075)
        size = rng.uniform(.40,.72)
        points = tuple((u+dx, v+dy, w*size) for u,v,w in positions)
        rot = (rotation[0]+rng.choice((-.70,.75,math.pi)),
               rotation[1]+rng.uniform(-.90,.90),rotation[2]+rng.uniform(-1.40,1.40))
        rate = tuple(v*rng.uniform(-1.2,1.2) for v in spin)
        rows.append(('support_%02d_%s'%(i,name),points,rot,rate,
                     curl*rng.uniform(.75,1.30),-twist))
    return rows


def _base_track_pose(name, positions, rotation, spin, pose_frame):
    u0,v0,w0=positions[0]
    compact=(.51+(u0-.50)*.23,.45+(v0-.45)*.23,w0*.21)
    expanded=(.50+(u0-.50)*.65,.44+(v0-.44)*.72,w0*.58)
    if name=='upper_reverse':expanded=(.455,.185,.37)
    if name=='right_edge_back':expanded=(.31,.18,.55)
    keys=((383,compact),(384,expanded))+tuple(zip(KEY_FRAMES,positions))
    position=_curve(keys,pose_frame)
    phase=(pose_frame-386)/4.
    angles=tuple(a+b*phase for a,b in zip(rotation,spin))
    if name=='upper_reverse' and pose_frame<=384:angles=(.18,.25,1.04)
    return position,angles


def _corrected_parent_pose(parent, pose_frame):
    name,positions,rotation,spin,_,_=parent
    old_position,old_angles=_base_track_pose(name,positions,rotation,spin,pose_frame)
    if name not in TRACK_POSE_CORRECTIONS or pose_frame<=384:
        return old_position,old_angles,old_position,old_angles
    initial_position,initial_angles=_base_track_pose(name,positions,rotation,spin,384)
    rows=((384,initial_position,initial_angles),)+TRACK_POSE_CORRECTIONS[name]
    position=_curve(tuple((frame,pos) for frame,pos,_ in rows),pose_frame)
    angles=_curve(tuple((frame,angle) for frame,_,angle in rows),pose_frame)
    return old_position,old_angles,position,angles


def evaluate_money_tracks(frame):
    """Return deterministic candidate poses; fully clear from F401 onward."""
    frame = int(frame)
    if not 383 <= frame <= 400:
        return []
    pose_frame = POSE_HOLDS.get(frame,frame)
    # F399 still presents solid sheets; F400 repeats those same poses with
    # reduced opacity. F401 is clear. Alpha uses absolute frame, not held pose.
    opacity = _curve(((383,1.),(399,1.),(400,.30),(401,0.)),frame)
    parents={row[0]:row for row in HERO_TRACKS}
    result = []
    for i,(name,positions,rotation,spin,curl,twist) in enumerate(_track_rows()):
        (u,v,width),angles=_base_track_pose(name,positions,rotation,spin,pose_frame)
        parent_name=name.split('_',2)[2] if name.startswith('support_') else name
        old_pos,old_ang,new_pos,new_ang=_corrected_parent_pose(parents[parent_name],pose_frame)
        u+=new_pos[0]-old_pos[0];v+=new_pos[1]-old_pos[1]
        width*=new_pos[2]/max(1e-8,old_pos[2])
        angles=tuple(a+(new-old) for a,new,old in zip(angles,new_ang,old_ang))
        phase=(pose_frame-386)/4.
        profile,curl=PAPER_PROFILES[parent_name]
        if name.startswith('support_'):
            # Fixed per-note variations, never a new random bend each frame.
            profile=('flat','crease','end_fold')[i%3]
            curl=(.10,.58,.64)[i%3]
        twist*=.18 if profile=='flat' else .42
        # Each note keeps its depth rank. Scale is explicit, so the new burst
        # cannot silently regress to canceled perspective growth.
        distance=.29+(i%11)*.012
        result.append({'id':i,'name':name,'u':u,'v':v,'width':width,
                       'distance':distance,'rotation':angles,'curl':curl,
                       'curl_phase':i*.71+phase*.57,'twist':twist,
                       'paper_profile':profile,'parent_track':parent_name,
                       'opacity':opacity,'pose_frame':pose_frame,
                       'status':'AUTHORED_CANDIDATE_PENDING_GITHUB_FRAME_AND_MOTION_QA'})
    from .currency_hero_wave import override_tracks
    result=override_tracks(result)
    from .currency_semantic_tracks_r13 import override_tracks as override_semantic_tracks
    result=override_semantic_tracks(result)
    from .currency_rigid_left_r14 import override_tracks as override_rigid_left_tracks
    result=override_rigid_left_tracks(result,frame)
    from .currency_upright_r15 import override_tracks as override_upright_tracks
    result=override_upright_tracks(result,frame)
    from .currency_left_bright_r16 import override_tracks as override_left_bright_tracks
    result=override_left_bright_tracks(result,frame)
    from .currency_foreground_roles_r17 import override_tracks as override_foreground_roles
    result=override_foreground_roles(result,frame)
    from .currency_bottom_phase_r18 import override_tracks as override_bottom_phase
    return override_bottom_phase(result,frame)


def _unit_paper(curl, phase, twist, profile='soft_curve'):
    """Integrate a bent center line so curling preserves its paper arc length."""
    if profile=='foreground_developable_r17':
        from .currency_foreground_roles_r17 import unit_paper
        return unit_paper(curl,phase,twist)
    if profile=='hero2_front_wave':
        if abs(phase)>1e-12 or abs(twist)>1e-12:
            raise RuntimeError('R12 pair requires intrinsic curve, zero added twist/phase')
        from .currency_hero_wave import unit_paper
        return unit_paper(curl)
    sections=24
    points=[(0.,0.)]
    for j in range(sections):
        s=(j+.5)/sections
        if profile=='flat':
            angle=curl*(s-.5)+.025*math.sin(phase)
        elif profile=='crease':
            angle=(-.55*curl if s<.5 else .55*curl)+.035*math.sin(phase)
        elif profile=='end_fold':
            angle=(-.18*curl if s<.75 else 1.10*curl)+.035*math.sin(phase)
        elif profile=='soft_curve':
            angle=curl*math.sin(math.pi*(s-.5)+phase*.12)
        elif profile=='hero2_front_wave':
            from .currency_hero_wave import tangent_angle
            angle=tangent_angle(s,curl)
        else:
            raise ValueError('Unknown persistent paper profile: '+profile)
        x,z=points[-1]
        points.append((x+math.cos(angle)/sections,z+math.sin(angle)/sections))
    mean_x=sum(p[0] for p in points)/len(points)
    mean_z=sum(p[1] for p in points)/len(points)
    vertices=[];uv=[];faces=[]
    for j,(x,z) in enumerate(points):
        for k in range(3):
            q=k/2-.5
            vertices.append((x-mean_x,q/ASPECT_RATIO,z-mean_z+twist*q*(j/sections-.5)))
            uv.append((j/sections,k/2))
    for j in range(sections):
        for k in range(2):
            a=j*3+k;faces.append((a,a+3,a+4,a+1))
    return vertices,faces,uv


def _rotate(p, angles):
    x,y,z=p;a,b,c=angles
    y,z=y*math.cos(a)-z*math.sin(a),y*math.sin(a)+z*math.cos(a)
    x,z=x*math.cos(b)+z*math.sin(b),-x*math.sin(b)+z*math.cos(b)
    return x*math.cos(c)-y*math.sin(c),x*math.sin(c)+y*math.cos(c),z


def _camera_gate(cam):
    import bpy
    points=cam.data.view_frame(scene=bpy.context.scene)
    xs=[p.x/-p.z for p in points];ys=[p.y/-p.z for p in points]
    return min(xs),max(xs),min(ys),max(ys)


def project_paper(pose, gate):
    """Geometry/projection data, usable for bounds checks without Blender."""
    left,right,bottom,top=gate;distance=pose['distance']
    scale=(right-left)*distance*pose['width']
    location=((left+pose['u']*(right-left))*distance,
              (top-pose['v']*(top-bottom))*distance,-distance)
    if 'rigid_native_long_arc_m' in pose:
        from .currency_rigid_left_r14 import native_metric_placement
        scale,location=native_metric_placement(pose,gate)
    if 'upright_native_long_arc_m' in pose:
        from .currency_upright_r15 import native_metric_placement
        scale,location=native_metric_placement(pose,gate)
    if 'left_bright_native_long_arc_m' in pose:
        from .currency_left_bright_r16 import native_metric_placement
        scale,location=native_metric_placement(pose,gate)
    if 'foreground_roles_native_long_arc_m' in pose:
        from .currency_foreground_roles_r17 import native_metric_placement
        scale,location=native_metric_placement(pose,gate)
    if 'bottom_phase_r18_absolute_frame' in pose:
        from .currency_bottom_phase_r18 import native_locked_placement
        scale,location=native_locked_placement(pose,gate)
    unit,faces,uv=_unit_paper(pose['curl'],pose['curl_phase'],pose['twist'],pose['paper_profile'])
    vertices=[tuple(v*scale for v in p) for p in unit]
    points=[];depths=[]
    for vertex in vertices:
        p=tuple(a+b for a,b in zip(_rotate(vertex,pose['rotation']),location))
        depth=-p[2];depths.append(depth)
        points.append(((p[0]/depth-left)/(right-left),(top-p[1]/depth)/(top-bottom)))
    bounds=(min(p[0] for p in points),min(p[1] for p in points),
            max(p[0] for p in points),max(p[1] for p in points))
    return vertices,faces,uv,location,bounds,(min(depths),max(depths))


def _fade_material(base, opacity):
    import bpy
    if opacity>=1:
        return base
    material=base.copy();material.name='Money paper opacity only %.3f'%opacity
    nodes,links=material.node_tree.nodes,material.node_tree.links
    output=next(n for n in nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
    surface=output.inputs['Surface']
    original=surface.links[0].from_socket
    for link in list(surface.links):links.remove(link)
    transparent=nodes.new('ShaderNodeBsdfTransparent')
    mix=nodes.new('ShaderNodeMixShader');mix.inputs[0].default_value=opacity
    links.new(transparent.outputs[0],mix.inputs[1]);links.new(original,mix.inputs[2])
    links.new(mix.outputs[0],surface)
    material['opacity_wrapper_only']=base.name
    material['reference_tail_opacity_candidate']=opacity
    return material


def _stamp_shapes():
    """Self-drawn stencil letter polygons: S, O, L, D; no external font."""
    polygons=[]
    # A filled, curved S contour with open stencil cuts at top and bottom.
    s=[(.86,.96),(.86,.68),(.76,.68)]
    def cubic(points,p1,p2,p3):
        p0=points[-1]
        for k in range(1,9):
            t=k/8;u=1-t
            points.append((u*u*u*p0[0]+3*u*u*t*p1[0]+3*u*t*t*p2[0]+t*t*t*p3[0],
                           u*u*u*p0[1]+3*u*u*t*p1[1]+3*u*t*t*p2[1]+t*t*t*p3[1]))
    cubic(s,(.70,.86),(.48,.90),(.28,.80))
    cubic(s,(.12,.70),(.31,.61),(.56,.55))
    cubic(s,(1.01,.45),(1.03,.12),(.70,.025))
    s.extend([(.57,.005),(.57,.09)])
    cubic(s,(.75,.16),(.66,.29),(.39,.36))
    cubic(s,(-.01,.47),(-.035,.78),(.18,.94))
    cubic(s,(.29,1.01),(.42,1.02),(.49,1.00))
    s.extend([(.49,.92),(.55,.92),(.55,1.0),(.72,.95),(.77,.99)])
    polygons.append((0,s))
    polygons.append((0,[(.08,.04),(.08,.32),(.18,.32),(.30,.14),(.49,.09),(.49,.005),(.24,.04),(.15,.005)]))
    # O uses a narrow counter and explicit breaks, matching the stencil role.
    for start,end in [(-math.pi/2+.055,math.pi/2-.055),(math.pi/2+.055,3*math.pi/2-.055)]:
        for k in range(20):
            a=start+(end-start)*k/20;b=start+(end-start)*(k+1)/20
            polygons.append((1,[(.5+.46*math.cos(a),.5+.50*math.sin(a)),
                                (.5+.46*math.cos(b),.5+.50*math.sin(b)),
                                (.5+.09*math.cos(b),.5+.43*math.sin(b)),
                                (.5+.09*math.cos(a),.5+.43*math.sin(a))]))
    polygons.extend([(2,[(.04,1),(.67,1),(.67,.92),(.55,.88),(.55,.08),(.04,.08),(.04,.15),(.17,.19),(.17,.86),(.04,.91)]),
                     (2,[(.63,.08),(.96,.08),(.96,.42),(.87,.42),(.78,.20),(.63,.15)]),
                     (3,[(.02,1),(.47,1),(.47,.92),(.38,.88),(.38,.12),(.47,.08),(.47,0),(.02,0),(.02,.08),(.13,.12),(.13,.88),(.02,.92)])])
    for k in range(24):
        a=-math.pi/2+.045+(math.pi-.09)*k/24;b=-math.pi/2+.045+(math.pi-.09)*(k+1)/24
        polygons.append((3,[(.44+.55*math.cos(a),.5+.50*math.sin(a)),
                            (.44+.55*math.cos(b),.5+.50*math.sin(b)),
                            (.44+.12*math.cos(b),.5+.42*math.sin(b)),
                            (.44+.12*math.cos(a),.5+.42*math.sin(a))]))
    return polygons


def evaluate_sold(frame):
    """Independent stamp timeline; the source retains a faint F397 tail."""
    opacity=_curve(((383,1.),(392,1.),(393,.80),(394,.48),
                    (395,.24),(396,.11),(397,.035),(398,0.)),frame)
    visible=383<=frame<=397 and opacity>0
    width=_curve(((383,.31),(384,.34),(386,.40),(388,.44),(390,.49),
                  (392,.57),(393,.60),(394,.65),(395,.70),(396,.75),(397,.80)),frame)
    return {'visible':visible,'opacity':opacity if visible else 0.,'width_uv':width,
            'clear_from_frame':398,'alpha_status':'AUTHORED_TAIL_CANDIDATE_FROM_VISUAL_REVIEW'}


def _build_sold(cam, frame, gate):
    import bpy
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    timing=evaluate_sold(frame);opacity=timing['opacity']
    if not timing['visible']:
        return {'visible':False,'opacity':0.}
    width=timing['width_uv']
    material=bpy.data.materials.new('Money SOLD stencil candidate red');material.use_nodes=True
    n,l=material.node_tree.nodes,material.node_tree.links;n.clear()
    out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission')
    em.inputs['Color'].default_value=(.64,.0006,.0002,1);em.inputs['Strength'].default_value=1
    transparent=n.new('ShaderNodeBsdfTransparent');mix=n.new('ShaderNodeMixShader')
    mix.inputs[0].default_value=opacity;l.new(transparent.outputs[0],mix.inputs[1])
    l.new(em.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],out.inputs['Surface'])
    material['color_status']='AGX_BEAUTY_RED_CANDIDATE_REQUIRES_ACTUAL_PNG_QA'
    material['glyph_provenance']='Native hand-drawn stencil S O L D geometry; no font/texture input'
    distance=max(.045,float(cam.data.clip_start)*2.4)
    left,right,bottom,top=gate;size=width*(right-left)*distance/3.9
    vertices=[];faces=[]
    for letter,points in _stamp_shapes():
        polygon=[Vector(((.20+letter*.90+x*.78-1.95)*size,(y+.25-.75)*size,0)) for x,y in points]
        triangles=tessellate_polygon([polygon])
        for tri in triangles:
            if len(tri)!=3 or any(type(index) is not int for index in tri):
                raise RuntimeError('SOLD tessellation must return three integer vertex indices')
            if any(index<0 or index>=len(polygon) for index in tri):
                raise RuntimeError('SOLD tessellation index is outside the original polygon')
            start=len(vertices)
            vertices.extend(tuple(polygon[index]) for index in tri)
            faces.append((start,start+1,start+2))
    # Flat rounded border: opaque strips, not a beveled tube.
    outside=[];inside=[]
    for cx,cy,start in [(1.80,.60,0),(-1.80,.60,90),(-1.80,-.60,180),(1.80,-.60,270)]:
        for k in range(9):
            a=math.radians(start+k*90/8)
            outside.append(((cx+.15*math.cos(a))*size,(cy+.15*math.sin(a))*size,0))
            inside.append(((cx+.105*math.cos(a))*size,(cy+.105*math.sin(a))*size,0))
    offset=len(vertices);vertices.extend(outside+inside);count=len(outside)
    for k in range(count):faces.append((offset+k,offset+(k+1)%count,offset+count+(k+1)%count,offset+count+k))
    mesh=bpy.data.meshes.new('Money SOLD native stencil mesh');mesh.from_pydata(vertices,[],faces);mesh.update()
    mesh.materials.append(material)
    obj=bpy.data.objects.new('Money SOLD foreground stencil',mesh);bpy.context.scene.collection.objects.link(obj)
    obj.parent=cam;obj.location=((left+.525*(right-left))*distance,(top-.49*(top-bottom))*distance,-distance)
    obj.rotation_euler=(0,0,.20)
    obj.visible_shadow=False;obj.visible_diffuse=False;obj.visible_glossy=False
    obj.visible_transmission=False;obj.visible_volume_scatter=False
    obj['reference_composite_role']='SOLD_above_currency_below_separate_title_no_overlap'
    obj['native_stencil_geometry']=True
    return {'visible':True,'object':obj.name,'opacity':opacity,'width_uv':width,
            'center_uv':[.525,.49],'rotation_radians':.20,'distance_m':distance,
            'color_status':material['color_status'],'clear_from_frame':398,
            'alpha_status':timing['alpha_status']}


def build_money_burst(cam, frame, material=None, pass_index=1901):
    """Build native notes and separate SOLD; return note meshes for ID masking."""
    import bpy
    from .currency import build_banknote_material, NOTE_ASPECT_RATIO
    if abs(ASPECT_RATIO-NOTE_ASPECT_RATIO)>1e-12:
        raise RuntimeError('Paper geometry/material physical aspect ratios disagree')
    frame=int(frame);scene=bpy.context.scene;gate=_camera_gate(cam)
    legacy_sold_names=('Phone UI SOLD','Phone SOLD stamp border')
    for obj in scene.objects:
        if any(obj.name==name or obj.name.startswith(name+'.') for name in legacy_sold_names):
            obj.hide_render=True
    poses=evaluate_money_tracks(frame)
    if poses:
        material=material or build_banknote_material()
        from .currency_studio import apply_currency_studio
        studio_receipt=apply_currency_studio(material)
        material=_fade_material(material,poses[0]['opacity'])
    objects=[];records=[]
    for pose in poses:
        vertices,faces,uv,location,bounds,depths=project_paper(pose,gate)
        if not all(math.isfinite(v) for p in vertices for v in p):
            raise RuntimeError('Non-finite native currency geometry')
        if depths[0]<=cam.data.clip_start*1.15:
            raise RuntimeError('Authored currency intersects the camera near clip')
        if bounds[2]<0 or bounds[0]>1 or bounds[3]<0 or bounds[1]>1:
            continue
        mesh=bpy.data.meshes.new('Money %02d curved paper mesh'%pose['id'])
        mesh.from_pydata(vertices,[],faces);mesh.update();mesh.materials.append(material)
        layer=mesh.uv_layers.new(name='Verified physical paper UV')
        for face in mesh.polygons:
            face.use_smooth=pose['paper_profile'] in {'soft_curve','hero2_front_wave','foreground_developable_r17'}
            for li in face.loop_indices:layer.data[li].uv=uv[mesh.loops[li].vertex_index]
        obj=bpy.data.objects.new('Money burst bill %02d %s'%(pose['id'],pose['name']),mesh)
        scene.collection.objects.link(obj);obj.parent=cam;obj.location=location;obj.rotation_euler=pose['rotation']
        obj.visible_shadow=False;obj.visible_diffuse=False;obj.visible_glossy=False
        obj.visible_transmission=False;obj.visible_volume_scatter=False
        obj.pass_index=pass_index;obj['note_id']=pose['id'];obj['deterministic_seed']=SEED
        obj['reference_composite_role']='foreground_above_title'
        obj['absolute_reference_frame']=frame;obj['paper_pose_frame']=pose['pose_frame']
        obj['persistent_paper_profile']=pose['paper_profile']
        obj['motion_status']=pose['status'];objects.append(obj)
        records.append({'id':pose['id'],'object':obj.name,'bounds_uv':[round(v,5) for v in bounds],
                        'nearest_camera_distance_m':round(depths[0],6),'nominal_width_uv':round(pose['width'],5),
                        'center_uv':[round(pose['u'],5),round(pose['v'],5)],
                        'paper_profile':pose['paper_profile'],'parent_track':pose['parent_track']})
    sold=_build_sold(cam,frame,gate)
    diagnostics={'status':'AUTHORED_CANDIDATE_PENDING_GITHUB_FRAME_AND_MOTION_QA',
                 'reference_sha256':REFERENCE_SHA256,'reference_frame':frame,
                 'paper_pose_frame':POSE_HOLDS.get(frame,frame),'pose_holds':POSE_HOLDS,
                 'configured_track_count':len(_track_rows()),'visible_note_objects':len(objects),
                 'selected_corrected_tracks':list(TRACK_POSE_CORRECTIONS),
                 'hero2_refinement':next((p.get('hero2_refinement') for p in poses if p['id']==2),None),
                 'rigid_left_r14':next((p.get('rigid_left_r14') for p in poses if p['id']==4),None),
                 'upright_r15':next((p.get('upright_r15') for p in poses if p['id']==3),None),
                 'left_bright_r16':next((p.get('left_bright_r16') for p in poses if p['id']==13),None),
                 'foreground_roles_r17':[p['foreground_roles_r17'] for p in poses if 'foreground_roles_r17' in p],
                 'bottom_phase_r18':[p['bottom_phase_r18'] for p in poses if 'bottom_phase_r18' in p],
                 'paper_form_basis':'Native full sheets; pair2/16, semantic9/10, rigid-left4/11 and late-upright3 have separate scoped producer receipts; source particle identity/UV unresolved.',
                 'exact_source_note_count':'UNKNOWN_OVERLAPPING_AND_OFFSCREEN',
                 'paper_opacity':poses[0]['opacity'] if poses else 0.,'clear_from_frame':401,
                 'projection_basis':'AUTHORED_SCREEN_WIDTH_AND_PATH_DEPTH_FOR_OCCLUSION',
                 'SOLD':sold,'notes':records,
                 'native_currency_studio':studio_receipt if poses else None,
                 'pending':['projected_density_scale_orientation','paper_held_pose_cadence',
                            'individual_exits_and_tail_opacity','SOLD_stencil_shape_color_and_fade']}
    scene['money_motion_diagnostics_json']=json.dumps(diagnostics,sort_keys=True)
    return objects
