"""Measured, shot-local placement of an existing licensed environment asset."""
VERSION = 'jackpot-front-quarter-01-candidate'


def prepare_jackpot_car(scene):
    if scene.get('master_jackpot_car_revision') == VERSION:
        return
    car = scene.objects['V2 original sourced wreck 0']
    # Preserve the supplied NSX mesh/materials. The old pose exposes its side and
    # crops the nose beyond x600; the source reads as a frontal three-quarter car.
    # This real-world pose fits the source front/cabin region, not a camera card.
    for frame in (249, 262):
        car.location = (-1.8615077174553782, 2.703122373603929, .12)
        car.rotation_euler = (0., 0., 2.687947037421091)
        car.scale = (.90, .90, .90)
        for path in ('location', 'rotation_euler', 'scale'):
            car.keyframe_insert(path, frame=frame)
    car['master_composition_status'] = 'CANDIDATE_REQUIRES_NATIVE_REVIEW'
    car['master_composition_basis'] = 'Existing source mesh; front and cabin reference landmarks'
    scene['master_jackpot_car_revision'] = VERSION
