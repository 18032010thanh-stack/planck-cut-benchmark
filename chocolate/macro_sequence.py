"""EP04 actual 18-cut macro sequence; retain original licensed native mesh.
Validate all 452 frame states, true volume partition, source-space cap UV-free
materials, and sample the opening/late macro images at native output quality.
This does not yet implement or certify the complete microscopic episode.
"""
import argparse,bisect,itertools,json,math,sys,time
from pathlib import Path
import bpy,bmesh
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'production'));sys.path.insert(0,str(ROOT/'chocolate'))
import render as base
from native_opening import ChocolateProof,sha
from episode_profile import assign_story
from common import look_at
from macro_wood_optics import update_wood_optics
from macro_material import build_cap,bind_uncut,owner_cap,set_progress
TABLE=-1.074
LAST=18
FRAMES=452
CHECK=(0,20,26,38,59,91,158,201,222,277,357,432,451)
LOCK='0c6f8e18a6c5f6704ae8f8e52855d9c97eff1cf11c8889a979c4fdec341f3e0f'
def smooth(x):
    x=max(0.,min(1.,x));return x*x*(3.-2.*x)
def bounds(m):
    assert len(m.vertices)>0
    return tuple(Vector(tuple(fn(v.co[i] for v in m.vertices) for i in range(3))) for fn in (min,max))
def volume(m):
    bm=bmesh.new();bm.from_mesh(m)
    try:
        assert bm.faces and all(e.is_manifold for e in bm.edges),('Open mesh',m.name)
        return bm.calc_volume(signed=False)
    finally:bm.free()
def split(source,axis,plane,negative,name):
    part=source.copy();part.name=name
    bm=bmesh.new();bm.from_mesh(part)
    try:
        lo,hi=bounds(source);eps=max(1e-9,min(1e-6,max(hi-lo)*1e-5))
        point=Vector((0,0,0));point[axis]=plane;normal=Vector((0,0,0));normal[axis]=1.
        bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
             dist=eps,plane_co=point,plane_no=normal,clear_outer=negative,clear_inner=not negative)
        edges=[e for e in bm.edges if e.is_boundary and all(abs(v.co[axis]-plane)<=eps*5 for v in e.verts)]
        if edges:
            caps=bmesh.ops.holes_fill(bm,edges=edges,sides=0).get('faces',[])
            for f in caps:f.material_index=1;f.smooth=False
            if caps:bmesh.ops.triangulate(bm,faces=caps,quad_method='BEAUTY',ngon_method='BEAUTY')
        assert bm.faces and all(e.is_manifold for e in bm.edges),('Invalid section',name)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(part);part.update()
    finally:bm.free()
    return part
def focus_inside(m,lo,hi):
    tree=BVHTree.FromPolygons([v.co for v in m.vertices],[tuple(p.vertices) for p in m.polygons])
    candidates=[]
    for xyz in itertools.product((.43,.39,.46,.34,.52),(.57,.61,.53,.46,.68),(.40,.35,.48,.30,.56)):
        q=lo+Vector(tuple((hi[i]-lo[i])*xyz[i] for i in range(3)))
        hit=tree.find_nearest(q)
        if hit[0] is not None and (q-hit[0]).dot(hit[1])<-1e-4:candidates.append((hit[3],xyz))
    assert candidates,'No validated interior focus'
    return max(candidates)[1]
def pose(box):
    lo,hi=box;scale=2./max(hi-lo);center=(lo+hi)*.5
    zoffset=TABLE-(lo.z-center.z)*scale
    return center,scale,zoffset
def camera_pose(box,owner):
    lo,hi=box;e=hi-lo;e*=2./max(e)
    center=Vector((0,0,TABLE+.5*e.z))
    az=math.radians(40.+5.*smooth(owner/12.));elev=math.radians(24.+5.*smooth(owner/12.))
    direction=Vector((math.sin(az)*math.cos(elev),-math.cos(az)*math.cos(elev),math.sin(elev)))
    q=(-direction).to_track_quat('-Z','Y');inv=q.conjugated()
    aim=center+q@Vector((0,-.16,0))
    corners=[Vector(v) for v in itertools.product((-.5*e.x,.5*e.x),(-.5*e.y,.5*e.y),(TABLE,TABLE+e.z))]
    local=[inv@(v-aim) for v in corners];f=1080.*85./36.
    target_w=.69+.27*smooth(owner/8.);target_h=.33+.25*smooth(owner/8.)
    def spans(distance):
        xs=[f*v.x/(distance-v.z)/1080 for v in local]
        ys=[f*v.y/(distance-v.z)/1920 for v in local]
        return max(xs)-min(xs),max(ys)-min(ys)
    a,b=3.25,18.
    for _ in range(35):
        mid=(a+b)*.5;w,h=spans(mid)
        if w>target_w or h>target_h:a=mid
        else:b=mid
    return aim+direction*b,aim
def fmt(m):
    return f'{m*100:.2f} cm' if m>=.01 else f'{m*1000:.2f} mm'
class ChocolateMacro(ChocolateProof):
    def __init__(self,args,asset):
        args.film='watermelon';self.asset_path=asset
        base.Film.__init__(self,args)
        self.clock=[r['frame'] for r in self.timeline.steps if r['count']<=LAST+1]
        assert len(self.clock)==LAST+2 and self.clock[-1]==FRAMES
        self.beam.hide_render=True;self.late_beam.hide_render=True
        source=self.source('fruit')['objects'][0];first=self.baked_mesh(source,'fruit')
        lo,hi=bounds(first);self.origin=lo.copy();self.units=max(hi-lo)/.19
        self.story=assign_story(list(hi-lo),focus_inside(first,lo,hi))
        assert self.story['total_cuts']==337
        bind_uncut(first)
        # F158/201: broad white sheen hides the imported shallow tablet
        # details, while F222/357/432 show a clipped horizontal steel glare.
        # Preserve actual mesh, cut domains and shader coordinate continuity.
        exterior=first.materials[0]
        p=exterior.node_tree.nodes.get('Principled BSDF')
        p.inputs['Roughness'].default_value=.48
        p.inputs['Specular IOR Level'].default_value=.24
        p.inputs['Coat Weight'].default_value=.012
        for nd in exterior.node_tree.nodes:
            if nd.type=='VALTORGB':
                for el in nd.color_ramp.elements:
                    r,g,b,a=el.color;el.color=(r*1.16,g*1.20,b*1.23,a)
        cap=build_cap()
        p=cap.node_tree.nodes.get('Principled BSDF')
        p.inputs['Roughness'].default_value=.56
        p.inputs['Specular IOR Level'].default_value=.21
        p.inputs['Coat Weight'].default_value=.012
        for nd in cap.node_tree.nodes:
            if nd.name.startswith('EP04_PARTICULATE_COLOR_'):
                for el in nd.color_ramp.elements:
                    r,g,b,a=el.color;el.color=(r*1.22,g*1.24,b*1.26,a)
        self.caps={};self.reject_caps={}
        self.meshes=[first];self.boxes=[(lo,hi)];self.rejects=[];self.audit=[]
        for c in range(1,LAST+1):
            r=self.story['cuts'][c];axis=r['axis'];plane=self.origin[axis]+r['plane_m']*self.units
            previous=self.meshes[-1];v=volume(previous)
            keep=split(previous,axis,plane,r['keep_negative'],f'KEEP_{c:02d}')
            reject=split(previous,axis,plane,not r['keep_negative'],f'REMOVE_{c:02d}')
            va,vb=volume(keep),volume(reject);err=abs(va+vb-v)/max(1e-12,v)
            assert va>0 and vb>0 and err<.005,('Volume partition',c,err)
            self.caps[c]=owner_cap(keep,cap,c);self.reject_caps[c]=owner_cap(reject,cap,c)
            self.meshes.append(keep)
            self.boxes.append(tuple(self.origin+Vector(p)*self.units for p in r['retained_bounds_m']))
            ob=bpy.data.objects.new(f'CHOCOLATE_DISCARD_{c:02d}',reject);bpy.context.collection.objects.link(ob)
            ob.hide_render=True;self.rejects.append(ob)
            self.audit.append({'cut':c,'axis':axis,'plane':plane,'keep_negative':r['keep_negative'],
                'volume_before':v,'retained':va,'discarded':vb,'partition_error':err,'size_m':r['size_m']})
        self.hero=bpy.data.objects.new('CHOCOLATE_HERO',first);bpy.context.collection.objects.link(self.hero)
        self.poses=[pose(box) for box in self.boxes]
        self.cameras=[camera_pose(box,c) for c,box in enumerate(self.boxes)]
        self.keylight.data.energy=650;self.fill.data.energy=400
        self.front.data.energy=12;self.front.data.size=1.30
        self.rim.data.energy=140;self.rim.data.size=4.0;self.rim.data.color=(1.,.95,.87)
        steel=self.knife.data.materials[0].node_tree.nodes
        p=steel.get('Principled BSDF')
        p.inputs['Base Color'].default_value=(.37,.40,.43,1)
        p.inputs['Roughness'].default_value=.49
        steel['BRUSHED_AMBIENT_STRENGTH'].outputs[0].default_value=.58
        self.hud.panel.hide_render=True
    def transform(self,frame,c,phase):
        old=max(0,c-1);k=smooth(phase/.78)
        ca,sa,za=self.poses[old];cb,sb,zb=self.poses[c]
        center=ca.lerp(cb,k);scale=sa+(sb-sa)*k
        zoffset=TABLE-(self.boxes[c][0].z-center.z)*scale
        # At a cut boundary the old exact geometry shares the previous
        # transform; if a bottom half is rejected, settle the top piece
        # onto the table progressively rather than teleporting.
        if c>0:zoffset=(1-k)*(TABLE-(self.boxes[old][0].z-center.z)*scale)+k*zoffset
        return center,scale,zoffset,k
    def knife_pose(self,c,phase,center,scale,zoffset):
        outgoing=c>0 and phase<.45
        owner=c if outgoing else c+1
        if owner>LAST or (c==0 and phase<.09):self.knife.hide_render=True;return {'owner':None,'visible':False}
        r=self.story['cuts'][owner];axis=r['axis'];plane=self.origin[axis]+r['plane_m']*self.units
        lo,hi=self.boxes[owner-1]
        loc=((lo+hi)*.5-center)*scale+Vector((0,0,zoffset))
        n=Vector((0,0,0));n[axis]=1.
        sweep=Vector((0,1,0)) if axis==2 else Vector((0,0,1))
        long=sweep.cross(n);along=next(i for i in range(3) if abs(long[i])>.5)
        span=max(.7,min(1.25,.55+.42*(hi.z-lo.z)*scale))
        length=max(3.6,min(7.6,(hi[along]-lo[along])*scale*2.5))
        loc[axis]=(plane-center[axis])*scale+(zoffset if axis==2 else 0.)
        sweep_axis=1 if axis==2 else 2
        low=(lo[sweep_axis]-center[sweep_axis])*scale+(zoffset if sweep_axis==2 else 0.)
        high=(hi[sweep_axis]-center[sweep_axis])*scale+(zoffset if sweep_axis==2 else 0.)
        if outgoing:
            u=smooth(phase/.45);edge=low+(high-low+.9)*u
        else:
            start=0. if c==0 else .45;u=smooth((phase-start)/(1.-start))
            edge=high+.95-(high-low+.95)*u
        loc[sweep_axis]=edge+.5*span
        self.knife.hide_render=False;self.knife.location=loc
        self.knife.rotation_euler=Matrix((long,sweep,n)).transposed().to_euler()
        self.knife.scale=(length/8.,span/.88,1.)
        # Horizontal blade catches a much larger reflection than vertical.
        # Preserve its directional brushed grain instead of a white plate.
        steel=self.knife.data.materials[0].node_tree.nodes
        steel['BRUSHED_AMBIENT_STRENGTH'].outputs[0].default_value=.28 if axis==2 else .58
        return {'owner':owner,'axis':axis,'plane_world':loc[axis],'cutting_edge':edge,'visible':True}
    def update(self,frame):
        c=bisect.bisect_right(self.clock,frame)-1;assert 0<=c<=LAST
        phase=(frame-self.clock[c])/max(1,self.clock[c+1]-self.clock[c])
        center,scale,zoffset,k=self.transform(frame,c,phase)
        self.hero.data=self.meshes[c];self.hero.scale=(scale,)*3
        if c>0:set_progress(self.caps[c],c+phase)
        self.hero.location=-center*scale+Vector((0,0,zoffset))
        for i,ob in enumerate(self.rejects,1):
            ob.hide_render=not(0<=c-i<=2)
            if ob.hide_render:continue
            age=c-i+phase;r=self.story['cuts'][i];ax=r['axis'];sign=1. if r['keep_negative'] else -1.
            set_progress(self.reject_caps[i],i+min(1.,age))
            # Same physical geometry and material domain; old fragments
            # retain their own scale and leave smoothly rather than respawn.
            co,sc,zo=self.poses[max(0,i-1)]
            if i==c:co,sc,zo=center,scale,zoffset
            else:
                endco,endsc,endzo=self.poses[i]
                co,sc,zo=endco,endsc,endzo
            ob.scale=(sc,)*3;ob.rotation_euler=(0,0,0)
            ob.location=-co*sc+Vector((0,0,zo))
            travel=smooth(min(1.,age/.65))
            ob.location[ax]+=sign*(1.30*travel+2.4*max(0.,age-.65))
            if ax==2:ob.location.x+=2.1*travel
            ob.location.z+=.15*travel
            # No opacity or geometry replacement: any piece may leave the
            # camera naturally, then is removed from the active scene.
        pa,ta=self.cameras[max(0,c-1)];pb,tb=self.cameras[c]
        self.cam.location=pa.lerp(pb,k);look_at(self.cam,ta.lerp(tb,k));self.cam.data.lens=85.
        base.update_soft_lights('watermelon',frame,self.bokeh)
        for ob in self.bokeh:
            depth=float(ob.get('camera_depth',29));w=depth*self.cam.data.sensor_width/self.cam.data.lens
            ob.location=((ob['screen_x']-.5)*w,(.5-ob['screen_y'])*w*1920/1080,-depth)
            ob.scale=(ob['screen_radius']*w,ob['screen_radius']*w,1)
        fade=smooth((frame-120)/30)
        def lin(rgb):return tuple(base.linear(v/255.) for v in rgb)+(1,)
        self.bg_ramp.color_ramp.elements[0].color=lin((151,107,69))
        self.bg_ramp.color_ramp.elements[1].color=lin(tuple((1-fade)*a+fade*b for a,b in zip((59,40,26),(151,107,69))))
        base.update_macro_focus(self.environment,self.cam,'watermelon',self.opening_keys)
        update_wood_optics(self.environment,self.cam,'watermelon',frame)
        row=self.story['cuts'][c];label='A CHOCOLATE BAR' if c<9 else 'INSIDE THE CHOCOLATE'
        state=base.label_state('watermelon',frame) if hasattr(base,'label_state') else None
        from label_timing import label_state
        q=label_state('watermelon',frame)['question_opacity']
        for key,val in [('counter',str(c)),('label',label),('size',fmt(row['size_m']))]:self.hud.set(key,val)
        self.hud.set('cuts',col='#eab17a');self.hud.set('size',col='#eab17a')
        self.hud.set('question',opacity=q);self.hud.set('question2',opacity=q)
        self.hud.set('size_word');self.hud.set('watermark',visible=False)
        for key in ('final_title','final_scale','final_explain','final_count','final_no'):self.hud.set(key,visible=False)
        knife=self.knife_pose(c,phase,center,scale,zoffset)
        scene=bpy.context.scene;scene.frame_set(frame);bpy.context.view_layer.update()
        pts=[world_to_camera_view(scene,self.cam,self.hero.matrix_world@v.co) for v in self.hero.data.vertices]
        rect=[min(v.x for v in pts),min(v.y for v in pts),max(v.x for v in pts),max(v.y for v in pts)]
        assert all(math.isfinite(x) for x in rect) and all(v.z>0 for v in pts)
        return {'frame':frame,'count':c,'phase':phase,'stage':'macro','label':label,'size_m':row['size_m'],
            'hero_rect':rect,'knife':knife,'retained_vertices':len(self.hero.data.vertices),
            'visible_fragments':sum(not ob.hide_render for ob in self.rejects),'material_detail_clock':c+phase if c else None}
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--asset',type=Path,required=True);p.add_argument('--lock',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--frames',default=','.join(map(str,CHECK)))
    p.add_argument('--validate-only',action='store_true')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    lock=json.loads(a.lock.read_text());assert sha(a.asset)==lock['sha256']==LOCK
    a.engine='cycles';a.samples=16;a.resolution_percentage=100;a.film='watermelon';a.output.mkdir(parents=True,exist_ok=True)
    f=ChocolateMacro(a,a.asset);scene=bpy.context.scene
    receipt={'status':'STARTED','film':'chocolate','scope':'18 native macro cuts; 452-frame state validation; not final',
       'native_geometry':True,'reference_raster_playback':False,'asset':lock,'cut_audit':f.audit,'frames':[],
       'blender':bpy.app.version_string,'commit':__import__('os').environ.get('GITHUB_SHA')}
    (a.output/'physical_scale_plan.json').write_text(json.dumps(f.story,indent=2))
    try:
        states=[f.update(n) for n in range(FRAMES)]
        assert [x['frame'] for x in states]==list(range(FRAMES))
        (a.output/'all_macro_states.json').write_text(json.dumps(states,indent=2))
        receipt['validated_states']=len(states)
        receipt['max_volume_partition_error']=max(x['partition_error'] for x in f.audit)
        if not a.validate_only:
            for n in [int(x) for x in a.frames.split(',')]:
                state=f.update(n);path=a.output/f'frame_{n:06d}.png'
                start=time.monotonic();scene.render.filepath=str(path.resolve());bpy.ops.render.render(write_still=True)
                state['seconds']=round(time.monotonic()-start,3);state['sha256']=sha(path);receipt['frames'].append(state)
                if n==0:
                    bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str((a.output/'EP04_MACRO_NATIVE.blend').resolve()))
                print('FRAME_RECEIPT '+json.dumps(state),flush=True)
        receipt['status']='TECHNICAL_PASS'
    except Exception as exc:
        receipt['status']='FAILED';receipt['error']=str(exc);raise
    finally:(a.output/'native_receipt.json').write_text(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
