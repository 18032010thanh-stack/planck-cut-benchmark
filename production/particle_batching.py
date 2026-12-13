"""Join already-baked atom copies without changing their geometry.

Call ``objects = merge_atom_meshes(objects)`` after preparing all cut halves.
Only tagged ``micro_role='atom_*'`` meshes with identity local transforms,
one material, no modifiers/animation, and private mesh data are eligible.
Parent, material, render flags, custom tags, attribute layout, and collection
membership must match. Unbaked shared source assets therefore stay untouched.

This reduces object/draw-call count, not polygon count. Runtime improvement
must be measured on the chosen renderer; no performance claim is implied.
"""
from collections import defaultdict
import bpy
from mathutils import Matrix


def _identity(matrix):
    return all(abs(matrix[i][j] - float(i == j)) <= 1e-8
               for i in range(4) for j in range(4))


def _material_safe(material):
    """Generated bounds/object random would change after joining objects."""
    if not material.use_nodes:
        return True
    seen = set()

    def visit(tree):
        if tree.as_pointer() in seen:
            return True
        seen.add(tree.as_pointer())
        for node in tree.nodes:
            if node.type in ('OBJECT_INFO', 'PARTICLE_INFO'):
                if any(socket.is_linked for socket in node.outputs):
                    return False
            if node.type == 'TEX_COORD' and node.outputs['Generated'].is_linked:
                return False
            if node.type == 'ATTRIBUTE' and getattr(node, 'attribute_type', 'GEOMETRY') != 'GEOMETRY':
                return False
            if node.type == 'GROUP' and node.node_tree and not visit(node.node_tree):
                return False
        return True
    return visit(material.node_tree)


def _group_key(ob, safe_materials):
    if ob.type != 'MESH' or not str(ob.get('micro_role', '')).startswith('atom_'):
        return None
    mesh = ob.data
    if (ob.library or mesh.library or mesh.users != 1 or not mesh.vertices
            or ob.modifiers or ob.constraints or ob.animation_data
            or ob.children or ob.vertex_groups or mesh.shape_keys
            or ob.hide_get() or ob.hide_viewport or ob.hide_select
            or not _identity(ob.matrix_basis)
            or not _identity(ob.matrix_parent_inverse)):
        return None
    if len(ob.material_slots) != 1 or not ob.material_slots[0].material:
        return None
    if ob.material_slots[0].link != 'DATA':
        return None
    material = ob.material_slots[0].material
    mp = material.as_pointer()
    if mp not in safe_materials:
        safe_materials[mp] = _material_safe(material)
    if not safe_materials[mp]:
        return None
    # Scalar tags currently carry role and chain-half controls. Unknown
    # structured/object-valued tags are conservatively left unmerged.
    tags = []
    for name, value in ob.items():
        if name == 'atom_batch_count':
            continue
        if not isinstance(value, (str, int, float, bool)):
            return None
        tags.append((name, type(value).__name__, value))
    flags = tuple(getattr(ob, name, None) for name in (
        'hide_render', 'visible_camera', 'visible_diffuse', 'visible_glossy',
        'visible_transmission', 'visible_volume_scatter', 'visible_shadow',
        'is_holdout', 'is_shadow_catcher', 'pass_index'))
    attributes = tuple(sorted((a.name, a.domain, a.data_type) for a in mesh.attributes))
    collections = tuple(sorted(c.as_pointer() for c in ob.users_collection))
    return (ob.parent.as_pointer() if ob.parent else 0, mp,
            tuple(sorted(tags)), flags, attributes, collections)


def merge_atom_meshes(objects):
    """Return a new list with compatible baked atoms joined per parent/material.

    The first object of each group survives, retaining its parent and tags.
    Removed object references are never returned. Private orphan mesh data
    created by the join are released, while shared source data are excluded.
    Original selection/active object are restored where objects survive.
    In non-Object mode this function is a no-op.
    """
    original = list(objects)
    if bpy.context.mode != 'OBJECT':
        return original
    original_pairs = [(ob.as_pointer(), ob) for ob in original]
    groups = defaultdict(list)
    safe_materials = {}
    for pointer, ob in original_pairs:
        key = _group_key(ob, safe_materials)
        if key is not None and all(pointer != item.as_pointer() for item in groups[key]):
            groups[key].append(ob)
    groups = [group for group in groups.values() if len(group) > 1]
    if not groups:
        return original

    selected = [(ob.as_pointer(), ob) for ob in bpy.context.selected_objects]
    old_active = bpy.context.view_layer.objects.active
    old_active_pointer = old_active.as_pointer() if old_active else None
    replacements = {}
    try:
        for group in groups:
            active = group[0]
            pointers = [ob.as_pointer() for ob in group]
            private_meshes = [ob.data for ob in group]
            parent = active.parent
            count = sum(int(ob.get('atom_batch_count', 1)) for ob in group)
            bpy.ops.object.select_all(action='DESELECT')
            # All members have equal identity local matrices. Temporarily
            # detach them so Blender's C join uses exact identity transforms,
            # avoiding inverse-parent float roundoff on baked vertex data.
            for ob in group:
                ob.parent = None
                ob.matrix_parent_inverse = Matrix.Identity(4)
                ob.matrix_basis = Matrix.Identity(4)
                ob.select_set(True)
            bpy.context.view_layer.objects.active = active
            bpy.context.view_layer.update()
            try:
                result = bpy.ops.object.join()
                if 'FINISHED' not in result:
                    raise RuntimeError('Atom mesh join did not finish')
            finally:
                # A cancelled join leaves all objects alive; restore each.
                for ob in group:
                    try:
                        ob.parent = parent
                        ob.matrix_parent_inverse = Matrix.Identity(4)
                        ob.matrix_basis = Matrix.Identity(4)
                    except ReferenceError:
                        pass
            active['atom_batch_count'] = count
            active.name = 'ATOM_BATCH_%s_%s' % (
                parent.name if parent else 'WORLD', active.get('micro_role', 'atoms'))
            # This metadata referred to one sphere, not the merged field.
            if 'particle_center' in active.data:
                del active.data['particle_center']
            for pointer in pointers:
                replacements[pointer] = active
            for mesh in private_meshes:
                if mesh.users == 0:
                    bpy.data.meshes.remove(mesh)
    finally:
        bpy.ops.object.select_all(action='DESELECT')
        for pointer, ob in selected:
            replacements.get(pointer, ob).select_set(True)
        if old_active_pointer is not None:
            bpy.context.view_layer.objects.active = replacements.get(old_active_pointer, old_active)
        bpy.context.view_layer.update()

    result = []
    seen = set()
    for pointer, ob in original_pairs:
        survivor = replacements.get(pointer, ob)
        survivor_pointer = survivor.as_pointer()
        if survivor_pointer not in seen:
            result.append(survivor)
            seen.add(survivor_pointer)
    return result
