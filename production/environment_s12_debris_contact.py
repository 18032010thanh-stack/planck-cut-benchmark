"""Restore seven loose sheet components to the physically cleared S12 aisle.

Call immediately after ``warehouse.aisle(scene)`` for the complete S12 build.
The old aisle lowered terrain and wooden debris but omitted this V4 sheet mesh.
These seven rigid component placements preserve folds, topology, material,
Solidify thickness, camera, actors and all inherited visibility keys. The other
31 components are untouched. No frame-dependent translation or visibility is
introduced. This is a native-QA candidate, never a visual acceptance claim.
"""

VERSION = 's12-seven-aisle-sheets-01-candidate'
OBJECT_NAME = 'V4 sparse folded oxidized sheet fragments'
FLOOR_NAME = 'V2 foundation floor'
TERRAIN_NAME = 'V2 continuous layered debris terrain'
VISIBLE_SCOPE = (263, 282)

COMPONENTS = ({'component': 42,
  'rotation': [[0.9471040147035134, -0.008930172641692267, 0.3208024896241873],
               [-0.008930172641692267, 0.9984923622659936, 0.054159528368194786],
               [-0.3208024896241873, -0.054159528368194786, 0.9455963769695069]],
  'pivot': [0.9703756272792816, 7.756214777628581, 0.8530468543370565],
  'translation': [-0.22, 0.12, -0.8394242093990584],
  'original_base_vertices': [[0.9436795115470886, 7.544633865356445, 0.8205772042274475],
                             [1.051397442817688, 7.674000263214111, 0.9010952711105347],
                             [1.1583313941955566, 7.824979782104492, 0.9094493389129639],
                             [0.7836713790893555, 7.725503444671631, 0.7766523361206055],
                             [0.895334005355835, 7.830824375152588, 0.8579126000404358],
                             [0.9869604706764221, 7.9369401931762695, 0.8609832525253296]],
  'original_base_polygons': [[42, 43, 46, 45], [43, 44, 47, 46]],
  'rotation_deg': 18.98630321155023,
  'support_margin_m': 0.02713405923680443,
  'support_contact_local_ids': [6, 8, 9]},
 {'component': 66,
  'rotation': [[0.9998195037566375, 0.002084421857462819, 0.01888425517067352],
               [0.002084421857462819, 0.9759285046661903, -0.21808073955655488],
               [-0.01888425517067352, 0.21808073955655488, 0.9757480084228278]],
  'pivot': [1.549059788386027, 8.695371071497599, 0.7543858091036478],
  'translation': [-0.7, 0.12, -0.7428491067345561],
  'original_base_vertices': [[1.4090389013290405, 8.423192977905273, 0.8037426471710205],
                             [1.6374009847640991, 8.59848690032959, 0.7979163527488708],
                             [1.8454395532608032, 8.785865783691406, 0.73112952709198],
                             [1.2631001472473145, 8.648713111877441, 0.7505142092704773],
                             [1.4863609075546265, 8.793729782104492, 0.7521135807037354],
                             [1.6528276205062866, 8.924234390258789, 0.6996380686759949]],
  'original_base_polygons': [[66, 67, 70, 69], [67, 68, 71, 70]],
  'rotation_deg': 12.644247034987034,
  'support_margin_m': 0.03266088367611726,
  'support_contact_local_ids': [6, 8, 9]},
 {'component': 120,
  'rotation': [[0.9835558805591148, 0.01446815080063932, 0.18002361631184477],
               [0.01446815080063932, 0.9872703802509737, -0.15839150511156777],
               [-0.18002361631184477, 0.15839150511156777, 0.9708262608100885]],
  'pivot': [-0.16439755266765133, 5.704530636469523, 0.552631268898646],
  'translation': [0.0, 0.12, -0.5333297535777084],
  'original_base_vertices': [[-0.16826044023036957, 5.873495101928711, 0.5072977542877197],
                             [-0.2641916275024414, 5.792422771453857, 0.5563259124755859],
                             [-0.313664972782135, 5.680164337158203, 0.5118115544319153],
                             [0.003290906548500061, 5.693399429321289, 0.5684919357299805],
                             [-0.10040392726659775, 5.633158206939697, 0.6134433150291443],
                             [-0.1446833610534668, 5.555694580078125, 0.5666322112083435]],
  'original_base_polygons': [[120, 121, 124, 123], [121, 122, 125, 124]],
  'rotation_deg': 13.873792797379313,
  'support_margin_m': 0.023179061889556207,
  'support_contact_local_ids': [6, 8, 9]},
 {'component': 126,
  'rotation': [[0.9854848382809679, -0.009116058888701033, 0.16951852697765007],
               [-0.009116058888701033, 0.9942747775552991, 0.10646391025928985],
               [-0.16951852697765007, -0.10646391025928985, 0.979759615836267]],
  'pivot': [0.20815016236156225, 8.3815758228302, 0.7134344677130381],
  'translation': [0.0, 0.0, -0.6863440753834742],
  'original_base_vertices': [[0.30875471234321594, 8.10365104675293, 0.6759335398674011],
                             [0.3338990807533264, 8.363605499267578, 0.785183846950531],
                             [0.35138049721717834, 8.639269828796387, 0.7414899468421936],
                             [0.045705169439315796, 8.167726516723633, 0.637383222579956],
                             [0.08903072774410248, 8.40298080444336, 0.7478504180908203],
                             [0.11846989393234253, 8.611393928527832, 0.7013142704963684]],
  'original_base_polygons': [[126, 127, 130, 129], [127, 128, 131, 130]],
  'rotation_deg': 11.54734823868471,
  'support_margin_m': 0.03205393267340251,
  'support_contact_local_ids': [6, 8, 9]},
 {'component': 132,
  'rotation': [[0.9949686299882224, -0.008278231080865728, -0.09984436002865427],
               [-0.008278231080865728, 0.9863796322536811, -0.16427626720030064],
               [0.09984436002865427, 0.16427626720030064, 0.9813482622419035]],
  'pivot': [1.5342039167881012, 9.57153876622518, 0.6217644910017649],
  'translation': [0.12, 0.12, -0.612428898240239],
  'original_base_vertices': [[1.530536413192749, 9.366825103759766, 0.6499224305152893],
                             [1.637534499168396, 9.498208045959473, 0.6391069293022156],
                             [1.7148427963256836, 9.639740943908691, 0.5854835510253906],
                             [1.3418867588043213, 9.536641120910645, 0.6406890749931335],
                             [1.456427812576294, 9.645254135131836, 0.6336700916290283],
                             [1.5248678922653198, 9.744050979614258, 0.5904906988143921]],
  'original_base_polygons': [[132, 133, 136, 135], [133, 134, 137, 136]],
  'rotation_deg': 11.08344140605246,
  'support_margin_m': 0.02717313348208487,
  'support_contact_local_ids': [6, 8, 9]},
 {'component': 156,
  'rotation': [[0.9917594915937001, 0.012627799901300984, -0.12748980156647055],
               [0.012627799901300984, 0.9806490907496205, 0.19536606532761847],
               [0.12748980156647055, -0.19536606532761847, 0.9724085823433207]],
  'pivot': [0.6956307763854662, 10.150751749674479, 0.6922232160965601],
  'translation': [0.0, 0.0, -0.6603536256565056],
  'original_base_vertices': [[0.48835891485214233, 10.338807106018066, 0.7273022532463074],
                             [0.578035295009613, 10.085867881774902, 0.756847620010376],
                             [0.6738670468330383, 9.88546371459961, 0.6118636131286621],
                             [0.7505184412002563, 10.409485816955566, 0.7071312665939331],
                             [0.8136270046234131, 10.167797088623047, 0.7431814670562744],
                             [0.8707277178764343, 10.015393257141113, 0.6153350472450256]],
  'original_base_polygons': [[156, 157, 160, 159], [157, 158, 161, 160]],
  'rotation_deg': 13.490507710828076,
  'support_margin_m': 0.03130086400517227,
  'support_contact_local_ids': [6, 8, 9]},
 {'component': 198,
  'rotation': [[0.9948101135879358, -0.0011391239676250885, 0.10174251962549735],
               [-0.0011391239676250885, 0.999749974602411, 0.02233138327701335],
               [-0.10174251962549735, -0.02233138327701335, 0.9945600881903468]],
  'pivot': [0.7109883477290472, 4.440712332725525, 0.5177044247587522],
  'translation': [-0.12, -0.12, -0.5055169684925972],
  'original_base_vertices': [[0.584089457988739, 4.3270039558410645, 0.49279388785362244],
                             [0.6796119213104248, 4.301568984985352, 0.5326058268547058],
                             [0.7834548354148865, 4.312164306640625, 0.5128277540206909],
                             [0.6591745615005493, 4.600090980529785, 0.5066067576408386],
                             [0.7416485548019409, 4.554533004760742, 0.5453727841377258],
                             [0.817135214805603, 4.548753261566162, 0.5246773362159729]],
  'original_base_polygons': [[198, 199, 202, 201], [199, 200, 203, 202]],
  'rotation_deg': 5.979028635542888,
  'support_margin_m': 0.02205450908790943,
  'support_contact_local_ids': [6, 8, 9]})


def _coordinates(component, after):
    from mathutils import Matrix, Vector
    rotate = Matrix(component['rotation'])
    pivot = Vector(component['pivot'])
    delta = Vector(component['translation'])
    for i, point in enumerate(component['original_base_vertices']):
        p = Vector(point)
        yield component['component'] + i, (rotate @ (p-pivot) + pivot + delta if after else p)


def _verify_coordinates(mesh, after):
    for component in COMPONENTS:
        for index, expected in _coordinates(component, after):
            if (mesh.vertices[index].co-expected).length > 3e-6:
                raise ValueError(('Unexpected S12 sheet component geometry', index, after))


def _require_cleared_aisle(scene):
    # A representative terrain vertex in the fully cleared part of the aisle
    # distinguishes the post-aisle geometry from the original elevated rubble.
    # This guard is read-only and cannot clear the aisle a second time.
    from mathutils import Vector
    terrain = scene.objects.get(TERRAIN_NAME)
    if terrain is None or terrain.type != 'MESH':
        raise ValueError('S12 debris helper requires the existing terrain')
    nearest = min((terrain.matrix_world @ v.co for v in terrain.data.vertices),
                  key=lambda p: (p.x-.71)**2+(p.y-4.44)**2)
    if (nearest.x-.71)**2+(nearest.y-4.44)**2 > .25**2 or abs(nearest.z+.022) > 2e-5:
        raise ValueError('Call S12 debris helper immediately after warehouse.aisle')
    floor = scene.objects.get(FLOOR_NAME)
    if floor is None or floor.type != 'MESH':
        raise ValueError('S12 debris helper requires the real foundation floor')
    import bpy
    ev = floor.evaluated_get(bpy.context.evaluated_depsgraph_get())
    inverse = ev.matrix_world.inverted()
    normal_matrix = inverse.transposed().to_3x3()
    for component in COMPONENTS:
        x = component['pivot'][0]+component['translation'][0]
        y = component['pivot'][1]+component['translation'][1]
        origin = Vector((x,y,.5))
        direction = (inverse.to_3x3() @ Vector((0,0,-1))).normalized()
        ok, point, normal, _ = ev.ray_cast(inverse @ origin, direction)
        if not ok:
            raise ValueError('S12 sheet has no actual floor support')
        point = ev.matrix_world @ point
        normal = (normal_matrix @ normal).normalized()
        if abs(point.z) > 2e-5 or normal.z < .999:
            raise ValueError('S12 sheet support floor changed')
    return list(nearest)


def prepare_s12_debris_contact(scene, scene_id):
    """Apply one static rigid placement to each of seven proven loose components."""
    if scene_id != 'S12':
        return None
    revision = scene.get('master_s12_debris_contact_revision')
    if revision is not None and revision != VERSION:
        raise ValueError('A different S12 sheet-contact revision is already applied')
    obj = scene.objects.get(OBJECT_NAME)
    if obj is None or obj.type != 'MESH' or obj.parent or obj.constraints:
        raise ValueError('Unexpected S12 loose-sheet object')
    if max(abs(obj.matrix_world[i][j]-(1 if i==j else 0)) for i in range(4) for j in range(4)) > 1e-6:
        raise ValueError('Unexpected S12 loose-sheet object transform')
    mesh = obj.data
    if len(mesh.vertices) != 228 or len(mesh.polygons) != 76 or mesh.shape_keys:
        raise ValueError('Unexpected S12 sheet topology')
    modifiers = list(obj.modifiers)
    if len(modifiers) != 1 or modifiers[0].type != 'SOLIDIFY' or abs(modifiers[0].thickness-.003)>1e-7 or abs(modifiers[0].offset+1)>1e-7:
        raise ValueError('Unexpected S12 native metal thickness')
    for component in COMPONENTS:
        actual = [list(p.vertices) for p in mesh.polygons
                  if all(component['component'] <= i < component['component']+6 for i in p.vertices)]
        if actual != component['original_base_polygons']:
            raise ValueError('Unexpected S12 sheet component topology')
    _verify_coordinates(mesh, bool(revision))
    if revision:
        return dict(version=VERSION, already_prepared=True, visual_gate='CANDIDATE_REQUIRES_NATIVE_QA')
    aisle_probe = _require_cleared_aisle(scene)
    chosen = {component['component']+i for component in COMPONENTS for i in range(6)}
    untouched = {v.index: tuple(v.co) for v in mesh.vertices if v.index not in chosen}
    if mesh.users > 1:
        obj.data = mesh.copy()
        mesh = obj.data
    for component in COMPONENTS:
        for index, point in _coordinates(component, True):
            mesh.vertices[index].co = point
    mesh.update()
    if any(tuple(mesh.vertices[index].co) != point for index,point in untouched.items()):
        raise ValueError('An unselected S12 sheet component changed')
    _verify_coordinates(mesh, True)
    obj.update_tag(refresh={'DATA'})
    scene.frame_set(scene.frame_current, subframe=scene.frame_subframe)
    scene['master_s12_debris_contact_revision'] = VERSION
    scene['master_s12_debris_contact_visual_gate'] = 'CANDIDATE_REQUIRES_NATIVE_QA'
    return dict(version=VERSION, object=OBJECT_NAME, components=[r['component'] for r in COMPONENTS],
                modified_vertices=42, unchanged_vertices=186, unchanged_other_components=31,
                visible_scope=list(VISIBLE_SCOPE), existing_hide_from=283,
                support=FLOOR_NAME, cleared_aisle_probe=aisle_probe,
                component_transforms=[dict(component=r['component'], rotation=r['rotation'],
                    pivot=r['pivot'], translation=r['translation'], rotation_deg=r['rotation_deg'],
                    support_margin_m=r['support_margin_m']) for r in COMPONENTS],
                unchanged=['mesh topology', 'fold shape and scale', 'materials', 'Solidify thickness',
                           'object transform', 'visibility keys', 'other31 components', 'camera',
                           'actors', 'floor', 'terrain', 'all other scene objects'],
                visual_gate='CANDIDATE_REQUIRES_NATIVE_QA')
