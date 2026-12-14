"""Unexecuted adapter draft. Instantiate only after both real Master ZIP gates.

Source guide pixels are full1080x1920. Native Cel coordinates remain540x960.
Registration attaches a finite source view to one evaluated vehicle, once.
It is not a claim about unseen joints, contacts or a new arbitrary view.
"""
import hashlib
import importlib.util
import math
from pathlib import Path


class Helpers:
    def __init__(self, ctx, frame, meshink, ink, master_api):
        if master_api.get('verified_frozen') is not True:
            raise RuntimeError('Both actual frozen Master packages are required')
        import bpy
        import numpy as np
        from mathutils import Vector
        self.bpy, self.np, self.Vector = bpy, np, Vector
        self.ctx, self.frame, self.m, self.ink = ctx, int(frame), meshink, ink
        self.api, self.timeline = master_api, master_api['timeline']
        self.root = Path(master_api['project_root'])
        self.pending = self.root/'production/pending_uphill_actor'
        self.objects, self.evidence, self.source_hashes, self.modules = [], [], {}, {}
        self.collection = bpy.data.collections.new('Uphill.NativeActors.F%04d' % frame)
        ctx['scene'].collection.children.link(self.collection)

    def load(self, relative):
        path = (self.pending/relative).resolve()
        if not path.is_relative_to(self.pending.resolve()) or path.suffix != '.py':
            raise ValueError('Candidate source must be an existing project Python module')
        key = str(path)
        if key not in self.modules:
            data = path.read_bytes()
            name = 'uphill_art_'+hashlib.sha256(key.encode()).hexdigest()[:16]
            spec = importlib.util.spec_from_file_location(name, path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            self.modules[key] = module
            self.source_hashes[path.relative_to(self.root.resolve()).as_posix()] = hashlib.sha256(data).hexdigest()
        return self.modules[key]

    def _root(self, vehicle):
        return self.ctx['cars'][vehicle]

    def project(self, world, **extra):
        world = tuple(float(x) for x in world)
        pixel = tuple(2*float(x) for x in self.m.screen(world))
        return dict(world=world, pixel=pixel, depth=float(self.m.depth(world)), **extra)

    def world_point(self, vehicle, owner_local):
        obj = self._root(vehicle)
        world = obj.matrix_world @ self.Vector(owner_local)
        return self.project(world, vehicle=vehicle, owner_local=list(owner_local))

    def anchor(self, vehicle, key):
        record = self.ctx['anchor_samples'][vehicle+'.'+key]
        world = record['object'].matrix_world @ self.Vector(record['object_local_sample'])
        local = self._root(vehicle).matrix_world.inverted() @ world
        return self.project(world, vehicle=vehicle, owner_local=list(local), anchor=vehicle+'.'+key)

    def rim(self, vehicle, control_local_point):
        if vehicle == 'hero':
            control = self.ctx['cabin']['steering']
        else:
            control = self.ctx['cars'][vehicle+'_cabin']['steering']
        world = control.matrix_world @ self.Vector(control_local_point)
        local = self._root(vehicle).matrix_world.inverted() @ world
        return self.project(world, vehicle=vehicle, owner_local=list(local),
                            control=control.name, control_local=list(control_local_point))

    def source_point(self, vehicle, base_frame, xy1080, depth):
        if depth <= .025:
            raise ValueError('Source registration needs an explicit positive depth')
        row = self.timeline['frames'][int(base_frame)-1]
        if row['frame'] != base_frame:
            raise ValueError('Incorrect frozen timeline frame origin')
        root_name = self._root(vehicle).name
        camera = self.np.array(row['camera']['world_matrix']).reshape(4,4)
        projection = self.np.array(row['camera']['projection_matrix']).reshape(4,4)
        owner = self.np.array(row['objects'][root_name]['world_matrix']).reshape(4,4)
        x, y = map(float, xy1080)
        point = self.np.array([(2*x/1080-1)*depth/projection[0,0],
                              (1-2*y/1920)*depth/projection[1,1], -depth, 1.])
        local = (self.np.linalg.inv(owner) @ camera @ point)[:3]
        result = self.world_point(vehicle, local)
        result.update(source_frame=int(base_frame), source_pixel=[x,y], source_depth=float(depth))
        return result

    def source_placement(self, vehicle, base_frame, origin_px1080,
                         scale_px_per_normalizedunit, depth=None, roll=0.):
        row = self.timeline['frames'][int(base_frame)-1]
        if depth is None:
            depth = row['anchors'][vehicle+'.driver.back']['camera_depth_m']
        point = self.source_point(vehicle, base_frame, origin_px1080, depth)
        if point['depth'] <= .025 or scale_px_per_normalizedunit <= 0:
            raise ValueError('Registration is behind the camera or has no finite scale')
        source_lens = row['camera']['lens_mm']
        current_lens = float(self.ctx['camera'].data.lens)
        factor = current_lens/source_lens*depth/point['depth']
        # Preserve the source roll while applying the actual camera/owner change.
        root_name = self._root(vehicle).name
        owner = self.np.array(row['objects'][root_name]['world_matrix']).reshape(4,4)
        view = self.np.array(row['camera']['view_matrix']).reshape(4,4)
        projection = self.np.array(row['camera']['projection_matrix']).reshape(4,4)
        local = self.np.array([*point['owner_local'],1.])
        high = local.copy(); high[2] += .1
        def base_pixel(p):
            v = projection @ view @ owner @ p
            return self.np.array([(v[0]/v[3]+1)*540,(1-v[1]/v[3])*960])
        before = base_pixel(high)-base_pixel(local)
        after = self.np.array(self.world_point(vehicle,high[:3])['pixel'])-self.np.array(point['pixel'])
        rotation = math.atan2(after[0],-after[1])-math.atan2(before[0],-before[1])
        return dict(origin=list(point['pixel']), scale=float(scale_px_per_normalizedunit)*factor,
                    roll=float(roll)+rotation, depth=point['depth'], world=point['world'],
                    owner_local=point['owner_local'], source_frame=base_frame,
                    source_origin=list(origin_px1080), source_scale=scale_px_per_normalizedunit)

    def attach(self, draw_function, placement):
        x,y = placement['origin']; scale = float(placement['scale'])
        if scale <= 0:
            raise ValueError('Uniform positive drawing scale required')
        self.ink.push(x/2,y/2,placement.get('roll',0),scale/2)
        try:
            draw_function(self.ink)
        finally:
            self.ink.pop()

    def cel(self, name, depth, callback_noargs, marks=()):
        if depth <= self.ctx['camera'].data.clip_start:
            raise ValueError('Native drawing support is behind the near plane')
        cel = self.m.Cel(self.frame,'Uphill.'+name,float(depth),self.collection)
        for point in marks:
            cel.mark(point['world'] if isinstance(point,dict) else point)
        callback_noargs()
        obj = cel.done(shadow=False)
        if obj is None:
            raise ValueError('An authored visible layer produced no native geometry: '+name)
        obj.animation_data_clear(); obj.hide_render=False; obj.hide_viewport=False
        obj['source_raster_used']=False
        obj['actor_free']=False
        obj['uphill_actor_frame']=self.frame
        obj['master_source_commit']=self.api['manifest']['source_commit']
        if name.startswith('Driver.'):
            obj['drawing_function']='driver_head' if 'Head' in name else 'driver_outfit'
        self.objects.append(obj)
        return obj

    def note(self, **record):
        self.evidence.append(record)

    def result(self, requires_integrated=False):
        return {'objects':self.objects,
                'evidence':{'schema':'uphill.authored-frame-evidence/v1',
                            'frame':self.frame,'source_pixels_used':False,
                            'master_reuse':'Native source construction only; new Uphill views need scoped actual review',
                            'loaded_source_sha256':self.source_hashes,'observations':self.evidence},
                'requires_integrated':bool(requires_integrated)}
