"""Native paper and stencil art for the observed Video 1 F383-F400 transition.

This is an authored candidate, not a recovered particle simulation or an exact
bill count. Positions/widths describe the observed screen envelope: compact
F383, the F384 expansion, large foreground paper by F386, then downward exits.
The three observed pose holds affect paper only; SOLD has its own timeline.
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
POSE_HOLDS = {385: 384, 391: 390, 397: 396}
KEY_FRAMES = (386, 388, 394, 398, 400)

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
     (3.00,.15,.40), (.48,.28,-.38), .78, .14),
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


def evaluate_money_tracks(frame):
    """Return deterministic candidate poses; fully clear from F401 onward."""
    frame = int(frame)
    if not 383 <= frame <= 400:
        return []
    pose_frame = POSE_HOLDS.get(frame,frame)
    opacity = _curve(((383,1.),(398,1.),(399,.72),(400,.24),(401,0.)),frame)
    result = []
    for i,(name,positions,rotation,spin,curl,twist) in enumerate(_track_rows()):
        u0,v0,w0=positions[0]
        compact=(.51+(u0-.50)*.23,.45+(v0-.45)*.23,w0*.21)
        expanded=(.50+(u0-.50)*.65,.44+(v0-.44)*.72,w0*.58)
        if name=='upper_reverse':
            expanded=(.455,.185,.37)
        if name=='right_edge_back':
            expanded=(.31,.18,.55)
        keys=((383,compact),(384,expanded))+tuple(zip(KEY_FRAMES,positions))
        u,v,width=_curve(keys,pose_frame)
        phase=(pose_frame-386)/4.
        angles=tuple(a+b*phase for a,b in zip(rotation,spin))
        if name=='upper_reverse' and pose_frame<=384:
            angles=(.18,.25,1.04)
        # Each note keeps its depth rank. Scale is explicit, so the new burst
        # cannot silently regress to canceled perspective growth.
        distance=.29+(i%11)*.012
        result.append({'id':i,'name':name,'u':u,'v':v,'width':width,
                       'distance':distance,'rotation':angles,'curl':curl,
                       'curl_phase':i*.71+phase*.57,'twist':twist,
                       'opacity':opacity,'pose_frame':pose_frame,
                       'status':'AUTHORED_CANDIDATE_PENDING_GITHUB_FRAME_AND_MOTION_QA'})
    return result


def _unit_paper(curl, phase, twist):
    """Integrate a bent center line so curling preserves its paper arc length."""
    sections=20
    points=[(0.,0.)]
    for j in range(sections):
        s=(j+.5)/sections
        angle=curl*math.sin(math.tau*s+phase)+.22*curl*math.sin(2*math.tau*s-phase)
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
    unit,faces,uv=_unit_paper(pose['curl'],pose['curl_phase'],pose['twist'])
    vertices=[tuple(v*scale for v in p) for p in unit]
    location=((left+pose['u']*(right-left))*distance,
              (top-pose['v']*(top-bottom))*distance,-distance)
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


def _build_sold(cam, frame, gate):
    import bpy
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    opacity=_curve(((383,1.),(392,1.),(393,.80),(394,.48),(395,.16),(396,0.)),frame)
    if not 383<=frame<=395 or opacity<=0:
        return {'visible':False,'opacity':0.}
    width=_curve(((383,.31),(384,.34),(386,.40),(388,.44),(390,.49),
                  (392,.57),(393,.60),(394,.65),(395,.70)),frame)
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
            'color_status':material['color_status']}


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
            face.use_smooth=True
            for li in face.loop_indices:layer.data[li].uv=uv[mesh.loops[li].vertex_index]
        obj=bpy.data.objects.new('Money burst bill %02d %s'%(pose['id'],pose['name']),mesh)
        scene.collection.objects.link(obj);obj.parent=cam;obj.location=location;obj.rotation_euler=pose['rotation']
        obj.visible_shadow=False;obj.visible_diffuse=False;obj.visible_glossy=False
        obj.visible_transmission=False;obj.visible_volume_scatter=False
        obj.pass_index=pass_index;obj['note_id']=pose['id'];obj['deterministic_seed']=SEED
        obj['reference_composite_role']='foreground_above_title'
        obj['absolute_reference_frame']=frame;obj['paper_pose_frame']=pose['pose_frame']
        obj['motion_status']=pose['status'];objects.append(obj)
        records.append({'id':pose['id'],'object':obj.name,'bounds_uv':[round(v,5) for v in bounds],
                        'nearest_camera_distance_m':round(depths[0],6),'nominal_width_uv':round(pose['width'],5),
                        'center_uv':[round(pose['u'],5),round(pose['v'],5)]})
    sold=_build_sold(cam,frame,gate)
    diagnostics={'status':'AUTHORED_CANDIDATE_PENDING_GITHUB_FRAME_AND_MOTION_QA',
                 'reference_sha256':REFERENCE_SHA256,'reference_frame':frame,
                 'paper_pose_frame':POSE_HOLDS.get(frame,frame),'pose_holds':POSE_HOLDS,
                 'configured_track_count':len(_track_rows()),'visible_note_objects':len(objects),
                 'exact_source_note_count':'UNKNOWN_OVERLAPPING_AND_OFFSCREEN',
                 'paper_opacity':poses[0]['opacity'] if poses else 0.,'clear_from_frame':401,
                 'projection_basis':'AUTHORED_SCREEN_WIDTH_AND_PATH_DEPTH_FOR_OCCLUSION',
                 'SOLD':sold,'notes':records,
                 'pending':['projected_density_scale_orientation','paper_held_pose_cadence',
                            'individual_exits_and_tail_opacity','SOLD_stencil_shape_color_and_fade']}
    scene['money_motion_diagnostics_json']=json.dumps(diagnostics,sort_keys=True)
    return objects
