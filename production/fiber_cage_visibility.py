"""Native cellulose outline visibility measured from both source videos."""


def apply_fiber_cage_visibility(objects, film, owner_count, stage):
    if stage != 'cellulose':
        return False
    first_wire_owner = 63 if film == 'strawberry' else 72
    visible = int(owner_count) >= first_wire_owner
    affected = False
    for obj in objects:
        if obj.name.startswith('CUT_VOLUME_OUTLINE'):
            obj.hide_render = not visible
            affected = True
    return affected
