"""Fixed distant street context shared by Video1 sale/reaction shots19--24.

Reference515 has a far left window-grid block and layered palms beyond the
near towers. Reference598/606 has a small aqua-banded corner building at the
left edge, several narrow receding palms and a pale blue/grey stepped mass
behind the right palm row. These are closed native exterior volumes and
verified plant assets, never camera cards or walls across the carriageway.

Only the existing far office's overwide/tall mass is corrected to the observed
left edge/roof, with its parapet/windows kept coherent. No near architecture,
existing road/material, camera, interaction or traffic is moved.
Road/walk additions start outside the existing +/-90m endpoints. Identical
world geometry is built for every city frame; frame is receipt metadata only.
No unseen interiors, new downloaded asset or reference texture is used.
"""
from __future__ import annotations

import hashlib
import json
import struct
import time


REVISION = 'V01_CITY_DISTANCE_FIXED_CONTEXT_R01'
STATUS = 'CANDIDATE_PENDING_GITHUB_F515_F606_CONTEXT_QA'
REFERENCE_FRAMES = (515, 598, 606)
BUILDINGS = (
    {'id': 'departure_grid', 'xy': (-27., -205.), 'size_xy': (14., 12.),
     'height': 50., 'floors': 15, 'style': 'white_window_grid',
     'observed': 'F515 far left rectangular window-grid building behind foliage'},
    {'id': 'reaction_aqua_corner', 'xy': (-23., 102.), 'size_xy': (10., 12.),
     'height': 8.2, 'floors': 3, 'style': 'aqua_bands',
     'observed': 'F598/F606 small white/aqua horizontal-banded building at left edge'},
    {'id': 'reaction_blue_midrise', 'xy': (12.8, 150.), 'size_xy': (14., 16.),
     'height': 32., 'floors': 10, 'style': 'pale_blue_step',
     'observed': 'F598/F606 pale grey-blue vertical exterior behind the right palms'},
)
PALMS = (
    # Opposite sidewalk beyond the departure towers; no trunk in road lanes.
    (-18.7, -74., 14.2, .45, 'PDT'),
    (-19.0, -92., 14.0, 1.35, 'PRY'),
    (-18.7, -112., 13.0, 2.20, 'PDT'),
    (-18.8, -137., 12.0, -.70, 'PRY'),
    (-19.1, -162., 13.5, .80, 'PRY'),
    (-19.0, -180., 17.0, 2.90, 'PDT'),
    # Additional narrow layers around/beyond the fixed reaction tower.
    (-18.5, 88., 11.0, -.90, 'PDT'),
    (-18.5, 165., 13.5, .65, 'PRY'),
    (-18.8, 220., 15.0, 1.85, 'PDT'),
    (-18.3, 300., 18.0, -.15, 'PRY'),
    (5.9, 120., 17.0, 2.10, 'PRY'),
    (6.1, 188., 19.0, -.50, 'PDT'),
)
BROADLEAF = {'xy': (-24., -135.), 'height': 17., 'yaw': .38,
             'asset': 'plane-tree',
             'observed': 'F515 irregular green crown between left palms and distant grid facade'}
EXTENSIONS = ((-240., -90.), (90., 330.))
LAYOUT = {'buildings': BUILDINGS, 'palms': PALMS, 'broadleaf': BROADLEAF,
          'road_walk_extensions_y_m': EXTENSIONS,
          'far_office_correction': {'x_bounds_m': [-10., -.8],
                                    'body_y_bounds_m': [57.5, 64.5],
                                    'body_top_z_m': 2.50, 'parapet_top_z_m': 2.64},
          'new_building_and_trunk_x_exclusion_m': [-17.15, 1.15]}
LAYOUT_SHA256 = hashlib.sha256(json.dumps(LAYOUT, sort_keys=True).encode()).hexdigest()


class _DirectBoxBuilder:
    """Copy one native cube for this helper's plain boxes; retain C.box otherwise.

    The copied native topology/UVs and float32 size multiplication reproduce
    the existing applied-scale cube. Linking data does not force the repeated
    operator/dependency-graph evaluations of primitive_add + transform_apply.
    No cache survives a frame or changes another caller of common.box.
    """
    def __init__(self, common, bpy):
        import numpy as np
        self.common, self.bpy, self.np = common, bpy, np
        self.direct = []; self.fallback = []
        self.direct_seconds = 0.; self.fallback_seconds = 0.
        started = time.perf_counter()
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
        temporary = bpy.context.object
        self.template = temporary.data
        self.template.name = 'City distance native cube template mesh'
        bpy.data.objects.remove(temporary, do_unlink=True)
        values = np.empty(len(self.template.vertices)*3, dtype=np.float32)
        self.template.vertices.foreach_get('co', values)
        self.unit_coordinates = values.reshape(-1, 3)
        self.topology_uv = self._topology_uv(self.template)
        if (len(self.template.vertices), len(self.template.edges),
                len(self.template.polygons), len(self.template.loops)) != (8, 12, 6, 24):
            raise RuntimeError('Native unit cube topology differs from the audited plain-box source')
        if self.template.materials:
            raise RuntimeError('Native unit-cube template unexpectedly has a material')
        self.template_seconds = time.perf_counter()-started

    def __getattr__(self, name):
        return getattr(self.common, name)

    def _topology_uv(self, mesh):
        digest = hashlib.sha256()
        for edge in mesh.edges:
            digest.update(struct.pack('<2I', *edge.vertices))
        for polygon in mesh.polygons:
            digest.update(struct.pack('<I?', len(polygon.vertices), polygon.use_smooth))
            digest.update(struct.pack('<'+'I'*len(polygon.vertices), *polygon.vertices))
        for layer in mesh.uv_layers:
            values = self.np.empty(len(layer.data)*2, dtype=self.np.float32)
            layer.data.foreach_get('uv', values)
            digest.update(layer.name.encode('utf8')+b'\0'); digest.update(values.tobytes())
        return digest.hexdigest()

    def box(self, name, loc, size, material=None, bevel=0, rotation=0):
        started = time.perf_counter()
        # Ten existing beveled masses/belts stay on the original implementation.
        if bevel or rotation:
            obj = self.common.box(name, loc, size, material, bevel, rotation)
            self.fallback.append(obj.name)
            self.fallback_seconds += time.perf_counter()-started
            return obj
        dimensions = self.np.asarray(size, dtype=self.np.float32)
        if dimensions.shape != (3,) or not self.np.isfinite(dimensions).all() or (dimensions <= 0).any():
            raise RuntimeError('Plain distance cube needs three positive finite dimensions')
        expected = self.unit_coordinates*dimensions
        mesh = self.template.copy()
        # Native primitive_cube_add uses this same Blender name allocator.
        mesh.name = 'Cube'
        mesh.vertices.foreach_set('co', expected.ravel())
        mesh.update()
        obj = self.bpy.data.objects.new(name, mesh)
        self.bpy.context.scene.collection.objects.link(obj)
        obj.location = loc
        if material:
            mesh.materials.append(material)
        readback = self.np.empty(expected.size, dtype=self.np.float32)
        mesh.vertices.foreach_get('co', readback)
        if not self.np.array_equal(readback.reshape(-1, 3), expected):
            raise RuntimeError('Direct distance box vertex readback differs from native applied-scale coordinates')
        if self._topology_uv(mesh) != self.topology_uv:
            raise RuntimeError('Direct distance box changed native cube topology, smooth flags or UVs')
        if list(mesh.materials) != ([material] if material else []):
            raise RuntimeError('Direct distance box material assignment differs')
        if obj.parent is not None or tuple(obj.scale) != (1., 1., 1.) or tuple(obj.rotation_euler) != (0., 0., 0.) or obj.modifiers:
            raise RuntimeError('Direct distance cube is not the original plain applied-scale object')
        self.direct.append((obj, tuple(float(v) for v in loc), dimensions.copy()))
        self.direct_seconds += time.perf_counter()-started
        return obj

    def finish(self):
        # The caller has already evaluated the layer once after all additions.
        maximum_error = 0.
        maximum_bound_error = 0.
        for obj, location, dimensions in self.direct:
            expected = self.np.eye(4, dtype=self.np.float32)
            expected[:3, 3] = location
            error = float(self.np.max(self.np.abs(self.np.asarray(obj.matrix_world)-expected)))
            maximum_error = max(maximum_error, error)
            if error != 0.:
                raise RuntimeError('Direct distance box world matrix differs from the original native translation')
            bounds = self.np.asarray(obj.bound_box)
            expected_bounds = self.np.asarray((self.unit_coordinates.min(axis=0)*dimensions,
                                              self.unit_coordinates.max(axis=0)*dimensions))
            bound_error = float(self.np.max(self.np.abs(
                self.np.asarray((bounds.min(axis=0), bounds.max(axis=0)))-expected_bounds)))
            maximum_bound_error = max(maximum_bound_error, bound_error)
            if bound_error != 0. or obj.data.use_auto_texspace != self.template.use_auto_texspace:
                raise RuntimeError('Direct distance box changed the native local bounds or automatic generated-coordinate space')
        if self._topology_uv(self.template) != self.topology_uv:
            raise RuntimeError('Native unit template was modified')
        receipt = {
            'method': 'ONE_NATIVE_UNIT_CUBE_THEN_LOCAL_DIRECT_DATA_COPIES',
            'plain_boxes': len(self.direct), 'unchanged_common_box_fallbacks': len(self.fallback),
            'avoided_primitive_and_transform_operators': 2*len(self.direct),
            'native_template_operators': 1, 'native_template_topology_uv_sha256': self.topology_uv,
            'every_plain_box_float32_coordinate_readback_exact': True,
            'every_plain_box_native_topology_uv_material_match': True,
            'maximum_world_matrix_error': maximum_error,
            'maximum_local_bound_error': maximum_bound_error,
            'native_auto_texture_space': self.template.use_auto_texspace,
            'template_capture_seconds': round(self.template_seconds, 4),
            'direct_data_box_seconds': round(self.direct_seconds, 4),
            'unchanged_fallback_box_seconds': round(self.fallback_seconds, 4),
            'source_object_count_geometry_uvs_names_materials_preserved': True,
            'cross_frame_cache': False, 'rendered_equivalence_and_speedup_pending': True,
        }
        self.bpy.data.meshes.remove(self.template)
        return receipt


def _existing_transform_hash(objects):
    digest = hashlib.sha256()
    for obj in sorted(objects, key=lambda item: item.name):
        digest.update(obj.name.encode('utf8'))
        digest.update(struct.pack('<16d', *(value for row in obj.matrix_world for value in row)))
        if obj.data:
            digest.update(obj.data.name.encode('utf8'))
    return digest.hexdigest()


def _far_office_objects(bpy):
    body = bpy.data.objects.get('Sale far intersection low building')
    parapet = bpy.data.objects.get('Sale far intersection parapet')
    windows = sorted((obj for obj in bpy.data.objects
                      if obj.name == 'Sale far intersection window' or
                      obj.name.startswith('Sale far intersection window.')),
                     key=lambda obj: obj.location.x)
    if body is None or parapet is None or len(windows) != 5:
        raise RuntimeError('Expected the original far office, parapet and five window bands')
    return body, parapet, windows


def _correct_far_office(bpy):
    body, parapet, windows = _far_office_objects(bpy)
    targets = [body, parapet, *windows]
    def snapshot():
        return {obj.name: {'location_m': list(obj.location),
                          'dimensions_m': list(obj.dimensions)} for obj in targets}
    before = snapshot()
    # The fixed606 camera projects westX=-10/frontY57.5 to approximately82px,
    # and the top of this cap to850px. OldX=-20.8/H3.8 hid the aqua building.
    body.location = (-5.4, 61., 1.25)
    body.dimensions = (9.2, 7., 2.50)
    parapet.location = (-5.4, 57.25, 2.50)
    parapet.dimensions = (9.2, .55, .28)
    for index, window in enumerate(windows):
        window.location.x = -9.15 + index * 1.875
        window.location.z = 1.45
        window.dimensions = (1.30, .05, 1.05)
    bpy.context.view_layer.update()
    return {'authorized_scope': 'Far office only; west edge and roof source correction',
            'before': before, 'after': snapshot(),
            'preserved_east_edge_x_m': -.8, 'preserved_body_front_y_m': 57.5,
            'west_edge_x_m': -10., 'roof_cap_top_z_m': 2.64,
            'reference606_landmarks_native': {'west_edge_about_x': 85., 'roof_about_y': 850.},
            'material_changed': False,
            'status': 'NUMERIC_CANDIDATE_PENDING_NATIVE_F606_OCCLUSION_QA'}


def _facade(C, prefix, x, y, span, height, floors, axis, facing, body, trim, glass,
            style='grid', z_base=.14):
    """Shallow window bands and real mullions on a closed exterior volume."""
    storey = height / floors
    visible_span = span - .36
    for level in range(floors):
        z = z_base + (level + .53) * storey
        window_h = storey * (.58 if style == 'aqua' else .72)
        if axis == 'Y':
            pos = (x, y + facing * .025, z)
            size = (visible_span, .045, window_h)
        else:
            pos = (x + facing * .025, y, z)
            size = (.045, visible_span, window_h)
        C.box(prefix + ' shaded exterior window band', pos, size, glass)
        count = max(2, round(visible_span / (1.65 if style == 'grid' else 2.4)))
        for divider in range(1, count):
            offset = -visible_span / 2 + visible_span * divider / count
            if axis == 'Y':
                position = (x + offset, y + facing * .052, z)
                dimensions = (.075, .07, window_h)
            else:
                position = (x + facing * .052, y + offset, z)
                dimensions = (.07, .075, window_h)
            C.box(prefix + ' fine vertical window division', position, dimensions, trim)
        if style == 'aqua':
            band_z = z_base + (level + 1) * storey - .13
            if axis == 'Y':
                position = (x, y + facing * .12, band_z)
                dimensions = (span + .20, .25, .36)
            else:
                position = (x + facing * .12, y, band_z)
                dimensions = (.25, span + .20, .36)
            C.box(prefix + ' pale aqua projecting belt', position, dimensions, body, .035)


def _make_buildings(C):
    white = C.mat('Distance warm white exterior', (.61, .62, .58), .82)
    trim = C.mat('Distance light window mullions', (.66, .67, .63), .74)
    glass = C.mat('Distance muted grey window glass', (.17, .22, .23), .40, .10)
    pale = C.mat('Distance soft grey aqua plaster', (.59, .66, .65), .86)
    aqua = C.mat('Distance restrained pale aqua bands', (.36, .53, .50), .81)
    blue = C.mat('Distance pale blue grey wall', (.43, .56, .58), .79)
    blue_glass = C.mat('Distance blue grey shaded glazing', (.25, .36, .39), .39, .10)
    result = []
    for item in BUILDINGS:
        x, y = item['xy']; dx, dy = item['size_xy']; h = item['height']
        prefix = 'City distance ' + item['id']
        if item['style'] == 'white_window_grid':
            body = C.box(prefix + ' closed mass', (x, y, .14+h/2), (dx, dy, h), white, .035)
            _facade(C, prefix, x, y+dy/2, dx, h, item['floors'], 'Y', 1, white, trim, glass)
            _facade(C, prefix, x+dx/2, y, dy, h, item['floors'], 'X', 1, white, trim, glass)
            C.box(prefix + ' modest roof cap', (x, y, h+.20), (dx+.22, dy+.22, .22), trim)
        elif item['style'] == 'aqua_bands':
            body = C.box(prefix + ' closed low volume', (x, y, .14+h/2), (dx, dy, h), pale, .10)
            _facade(C, prefix, x, y-dy/2, dx, h, 3, 'Y', -1, aqua, trim, glass, 'aqua')
            _facade(C, prefix, x+dx/2, y, dy, h, 3, 'X', 1, aqua, trim, glass, 'aqua')
        else:
            # Small roof setback follows the observed silhouette; no tiered
            # floor-stack or unseen detailed interiors are introduced.
            main_h = 27.
            body = C.box(prefix + ' closed main volume', (x, y, .14+main_h/2),
                         (dx, dy, main_h), blue, .035)
            _facade(C, prefix, x, y-dy/2, dx, main_h, 9, 'Y', -1, blue, trim, blue_glass)
            _facade(C, prefix, x-dx/2, y, dy, main_h, 9, 'X', -1, blue, trim, blue_glass)
            top_x, top_y = x+.65, y+.85
            C.box(prefix + ' shallow roof setback', (top_x, top_y, .14+29.5),
                  (dx-2.4, dy-2.4, 5.), pale, .035)
            # Slender real facade piers match the distant vertical rhythm.
            for xx in (x-dx/2+.16, x-.60, x+dx/2-.16):
                C.box(prefix + ' thin vertical pier', (xx, y-dy/2-.06, .14+main_h/2),
                      (.19, .17, main_h), trim)
        body['reference_role'] = item['observed']
        body['distance_layout_sha256'] = LAYOUT_SHA256
        result.append({'id': item['id'], 'object': body.name,
                       'footprint_x_m': [x-dx/2, x+dx/2],
                       'footprint_y_m': [y-dy/2, y+dy/2],
                       'height_m': h, 'evidence': item['observed']})
    return result


def _append_distant_surfaces(C, bpy):
    # Exact existing materials, surfaces and elevations. No overlap with or
    # edits to the currently calibrated +/-90m near roadway and sidewalk.
    names = {'road': 'Sale pale weathered asphalt',
             'walk': 'Sale pinkish concrete walk', 'curb': 'Sale light beige curb',
             'stripe': 'Sale faded yellow road paint'}
    materials = {key: bpy.data.materials.get(name) for key, name in names.items()}
    if any(material is None for material in materials.values()):
        raise RuntimeError('Build the existing city location before adding distance context')
    records = []
    for start, end in EXTENSIONS:
        y = (start+end)/2; length = end-start
        C.box('City distance continuing roadway', (-8, y, -.10), (18.3, length, .20), materials['road'])
        for x, width in ((3.25, 4.2), (-19., 3.8)):
            C.box('City distance continuing sidewalk', (x, y, .035), (width, length, .21), materials['walk'])
        for x in (1.15, -17.1):
            C.box('City distance continuing curb', (x, y, .055), (.20, length, .17), materials['curb'])
        for x in (-7.10, -6.86):
            C.box('City distance continuing faded lane stripe', (x, y, .006), (.085, length, .008), materials['stripe'])
        records.append({'y_range_m': [start, end], 'original_road_modified': False,
                        'carriageway_x_m': [-17.15, 1.15]})
    return records


def build_city_distance_refinement(frame):
    """Add identical world-fixed distant context after build_city_sale()."""
    import bpy
    from . import common as C

    previous = bpy.context.scene.get('city_distance_refinement_json')
    if previous:
        record = json.loads(previous)
        if record.get('revision') == REVISION:
            return record
        raise RuntimeError('Different city-distance layout already present')
    build_started = time.perf_counter()
    bpy.context.view_layer.update()
    before_objects = set(bpy.data.objects)
    office, parapet, windows = _far_office_objects(bpy)
    protected_objects = before_objects - {office, parapet, *windows}
    before_hash = _existing_transform_hash(protected_objects)
    far_office = _correct_far_office(bpy)
    boxes = _DirectBoxBuilder(C, bpy)
    extensions = _append_distant_surfaces(boxes, bpy)
    buildings = _make_buildings(boxes)
    palms = []
    for index, (x, y, height, yaw, variety) in enumerate(PALMS):
        if -17.15 < x < 1.15:
            raise RuntimeError('A distant palm trunk would occupy the carriageway')
        root = C.palm((x, y, .14), height=height, yaw=yaw, variety=variety)
        root.name = 'City distance receding palm %02d' % index
        root['reference_role'] = 'Layered distant palms observed in515/598/606'
        palms.append({'object': root.name, 'xyz_m': [x, y, .14],
                      'height_m': height, 'verified_kit_variety': variety})
    x, y = BROADLEAF['xy']
    tree, objects = C.import_asset(BROADLEAF['asset'], (x, y, .14),
                                   height=BROADLEAF['height'], yaw=BROADLEAF['yaw'],
                                   name='City distance departure irregular foliage crown')
    C.foliage_materials(objects)
    tree['reference_role'] = BROADLEAF['observed']
    bpy.context.view_layer.update()
    if _existing_transform_hash(protected_objects) != before_hash:
        raise RuntimeError('Distance helper changed a protected existing city object transform or data link')
    direct_box_proof = boxes.finish()
    created = set(bpy.data.objects) - before_objects
    for obj in created:
        obj['city_distance_revision'] = REVISION
        obj['distance_world_fixed'] = True
        obj['distance_layout_sha256'] = LAYOUT_SHA256
    receipt = {'applied': True, 'revision': REVISION, 'status': STATUS,
               'frame_zero_based': int(frame), 'same_geometry_for_shots': [19,20,21,22,23,24],
               'layout_sha256': LAYOUT_SHA256, 'reference_frames': list(REFERENCE_FRAMES),
               'buildings': buildings, 'palms': palms, 'broadleaf': BROADLEAF,
               'distant_surface_extensions': extensions,
               'verified_asset_ids': ['nature-palm-kit', 'plane-tree'],
               'created_object_count': len(created),
               'direct_box_build': direct_box_proof,
               'city_distance_total_build_seconds': round(time.perf_counter()-build_started, 4),
               'authorized_far_office_correction': far_office,
               'all_other_existing_object_transforms_and_data_links_unchanged': True,
               'protected_existing_transform_sha256': before_hash,
               'camera_parented_objects': False, 'reference_image_textures': False,
               'new_interiors': False, 'new_transverse_closing_wall': False,
               'construction_inference': 'Fixed depth/height estimates from visible silhouette and camera projection, not recovered author scene.',
               'known_limit': 'Far-city depth/height and crown spread are inferred; camera projection is not native visibility proof.'}
    bpy.context.scene['city_distance_refinement_json'] = json.dumps(receipt, sort_keys=True)
    return receipt
