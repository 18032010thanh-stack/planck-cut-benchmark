"""Read-only bridge from a live/reopened scene to the dirty winding verifier.

No Blender operation or repair is performed here. A caller must separately
record whether it actually saved and reopened the scene in GitHub Actions.
"""
from __future__ import annotations


def verify_scene(scene, *, required=False):
    from car_references.video01.dirty_kidney_winding_refinement import (
        verify_dirty_kidney_winding_persistence,
    )
    roots = [obj for obj in scene.objects if obj.get('dirty_kidney_winding_r12_json')]
    if not roots:
        if required:
            raise RuntimeError('Required dirty winding root/receipt absent from native scene')
        return {'applied': False, 'reason': 'NO_DIRTY_WINDING_SCENE'}
    if len(roots) != 1:
        raise RuntimeError('Dirty winding scene contains ambiguous vehicle owners')
    root = roots[0]
    objects = []
    for obj in scene.objects:
        ancestor = obj
        while ancestor is not None and ancestor != root:
            ancestor = ancestor.parent
        if ancestor == root:
            objects.append(obj)
    result = verify_dirty_kidney_winding_persistence({'root': root, 'objects': objects})
    return {'applied': True, 'vehicle_root': root.name, **result}
