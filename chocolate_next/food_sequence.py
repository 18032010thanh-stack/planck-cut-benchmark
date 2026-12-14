"""Native EP04 continuous food-section proof (cut19..78).
No arbitrary replacement cube: continue bisecting the actual imported mesh.
All coordinates remain well-conditioned by normalizing each retained half.
Chemical/atomic stages are separate integration work, not final-approved.
"""
import argparse,json,math,os,sys,time
from pathlib import Path
import bpy
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'production'),str(ROOT/'chocolate'),str(ROOT/'chocolate_next')]
from macro_sequence import ChocolateMacro,split,volume,camera_pose,smooth,TABLE,LOCK
from macro_material import node,link,mathn,ramp
from common import mat,look_at
from native_opening import sha
from episode_clock import EVENTS,state,CLOCK
from section_domains import exact_domains,owner_side,spans,child_transform,band,rel_bounds,validate,FOCUS
from hud import linear
from macro_wood_optics import update_wood_optics
START=19
STOP=79
FIRST=EVENTS[START]['frame']
END=EVENTS[STOP]['frame']
CHECK=(451,452,453,477,586,796,797,798,1000,1219,1220,1221,1380,1506)
def field(m,attr,stage,tag):
    a=node(m,'ShaderNodeAttribute',tag+'_REST');a.attribute_name=attr
    coord=a.outputs['Vector']
    n=node(m,'ShaderNodeTexNoise',tag+'_WARP');n.inputs['Scale'].default_value=4.2
    n.inputs['Detail'].default_value=2.8;n.inputs['Roughness'].default_value=.65
    link(m,coord,n.inputs['Vector'])
    v=node(m,'ShaderNodeVectorMath',tag+'_OFFSET');v.operation='SCALE'
    v.inputs['Scale'].default_value=.035 if stage=='crystal' else .075;link(m,n.outputs['Color'],v.inputs[0])
    a=node(m,'ShaderNodeVectorMath',tag+'_DOMAIN');a.operation='ADD'
    link(m,coord,a.inputs[0]);link(m,v.outputs['Vector'],a.inputs[1])
    t=node(m,'ShaderNodeTexVoronoi',tag+'_GRAIN');t.feature='F1' if stage!='crystal' else 'DISTANCE_TO_EDGE'
    t.inputs['Scale'].default_value={'solid':7.0,'granules':7.2,'crystal':4.8}[stage]
    link(m,a.outputs['Vector'],t.inputs['Vector'])
    g=node(m,'ShaderNodeTexNoise',tag+'_FINE');g.inputs['Scale'].default_value=32.;g.inputs['Detail'].default_value=3.
    link(m,coord,g.inputs['Vector'])
    q=mathn(m,'ADD',t.outputs['Distance'],mathn(m,'MULTIPLY',g.outputs['Fac'],.045 if stage=='crystal' else .085,tag+'_NOISE'),tag+'_FIELD')
    palettes={
      'solid':[(.08,(.28,.15,.057)),(.26,(.19,.087,.028)),(.39,(.09,.028,.009)),(.82,(.13,.041,.013))],
      'granules':[(.055,(.52,.36,.16)),(.15,(.49,.32,.125)),(.23,(.31,.17,.058)),(.30,(.19,.083,.026)),(.52,(.105,.042,.015)),(.90,(.13,.055,.018))],
      'crystal':[(0.,(.24,.19,.12)),(.035,(.36,.29,.19)),(.085,(.48,.42,.31)),(.18,(.56,.50,.39)),(.45,(.60,.54,.43))]}
    color=ramp(m,q,palettes[stage],tag+'_PALETTE')
    p=node(m,'ShaderNodeBsdfPrincipled',tag+'_SURFACE')
    p.inputs['Roughness'].default_value={'solid':.59,'granules':.60,'crystal':.57}[stage]
    p.inputs['Specular IOR Level'].default_value=.18 if stage=='crystal' else .21
    p.inputs['Coat Weight'].default_value=.008
    link(m,color,p.inputs['Base Color'])
    bump=node(m,'ShaderNodeBump',tag+'_RELIEF');bump.inputs['Strength'].default_value=.36 if stage=='crystal' else .40
    bump.inputs['Distance'].default_value=.008 if stage=='crystal' else .012
    if stage=='crystal':
        height=mathn(m,'MINIMUM',1.,mathn(m,'DIVIDE',q,.085,tag+'_FACET_SLOPE'),tag+'_FACET_LIMIT')
    else:
        height=mathn(m,'MINIMUM',1.,mathn(m,'DIVIDE',q,.34,tag+'_GRAIN_SLOPE'),tag+'_GRAIN_LIMIT')
    link(m,mathn(m,'ADD',height,mathn(m,'MULTIPLY',g.outputs['Fac'],.07,tag+'_FINE_HEIGHT'),tag+'_HEIGHT'),bump.inputs['Height'])
    link(m,bump.outputs['Normal'],p.inputs['Normal'])
    return p.outputs[0]
def material_for(anchor,previous,macro_cap):
    if previous is None:
        m=macro_cap.copy()
        m.node_tree.nodes['EP04_DETAIL_OWNER'].outputs[0].default_value=19.
        out=next(n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL')
        old=out.inputs['Surface'].links[0].from_socket
    else:
        m=mat('EP04_FOOD_BAND_%02d'%anchor)
        out=next(n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL')
        old=field(m,'ep04_food_old',EVENTS[previous]['stage'],'OLD')
    new=field(m,'ep04_food_new',EVENTS[anchor]['stage'],'NEW')
    mix=node(m,'ShaderNodeMixShader','EP04_CONTINUOUS_SECTION_HANDOFF')
    w=node(m,'ShaderNodeValue','EP04_BAND_BLEND');w.outputs[0].default_value=0.
    link(m,w.outputs[0],mix.inputs[0]);link(m,old,mix.inputs[1]);link(m,new,mix.inputs[2])
    link(m,mix.outputs[0],out.inputs['Surface'])
    m.name='EP04_CONTINUOUS_BAND_%02d'%anchor
    return m
def bind(mesh,name,domain,dims):
    lo,hi=domain
    a=mesh.attributes.get(name) or mesh.attributes.new(name,'FLOAT_VECTOR','POINT')
    a.data.foreach_set('vector',[
        lo[k]+(hi[k]-lo[k])*(v.co[k]/dims[k]+.5)
        for v in mesh.vertices for k in range(3)])
def owner_mat(mesh,template,name):
    m=template.copy();m.name=name
    assert len(mesh.materials)>=2
    for i in range(len(mesh.materials)):mesh.materials[i]=m
    return m
def set_blend(m,c,phase):
    anchor,_=band(c)
    m.node_tree.nodes['EP04_BAND_BLEND'].outputs[0].default_value=smooth((c+phase-anchor)/2.5)
def size_text(m):
    if m>=.001:return f'{m*1000:.2f} mm'
    if m>=1e-6:return f'{m*1e6:.2f} um'
    return f'{m*1e9:.2f} nm'
def bg_linear(rgb):
    return tuple(linear(v/255.) for v in rgb)+(1.,)
class ChocolateFood(ChocolateMacro):
    def __init__(self,args,asset):
        super().__init__(args,asset)
        self.domains=exact_domains();self.food_mesh={};self.food_reject={};self.food_audit=[]
        self.band_materials={};self.keep_mats={};self.remove_mats={}
        c0=18
        prev=self.meshes[c0].copy()
        center,zoom,_=self.poses[c0]
        prev.transform(Matrix.Scale(zoom,4)@Matrix.Translation(-center))
        dims=spans(c0);focus=Vector(tuple((float(FOCUS[i])-.5)*dims[i] for i in range(3)))
        tree=BVHTree.FromPolygons([v.co for v in prev.vertices],[tuple(p.vertices) for p in prev.polygons])
        hit=tree.find_nearest(focus)
        assert hit[0] is not None and (focus-hit[0]).dot(hit[1])<-1e-5,'Food focus outside real cut18'
        assert prev.attributes.get('ep04_macro_domain')
        for c in range(START,STOP):
            a=EVENTS[c]['axis'];neg=owner_side(self.domains,c)
            anchor,prior=band(c);old_dims=spans(c-1)
            bind(prev,'ep04_food_new',rel_bounds(self.domains,c-1,anchor-1),old_dims)
            if prior is not None:bind(prev,'ep04_food_old',rel_bounds(self.domains,c-1,prior-1),old_dims)
            if anchor not in self.band_materials:self.band_materials[anchor]=material_for(anchor,prior,self.caps[18])
            template=self.band_materials[anchor]
            v=volume(prev);keep=split(prev,a,0.,neg,f'EP04_FOOD_KEEP_{c:02d}')
            reject=split(prev,a,0.,not neg,f'EP04_FOOD_REMOVE_{c:02d}')
            va,vb=volume(keep),volume(reject)
            err=abs(va+vb-v)/max(v,1e-12)
            assert min(va,vb)>0 and err<.005,('Food volume partition',c,err)
            assert abs(va/v-.5)<.005,('Retained physical half',c,va/v)
            self.keep_mats[c]=owner_mat(keep,template,f'EP04_KEEP_MATERIAL_{c}')
            self.remove_mats[c]=owner_mat(reject,template,f'EP04_REMOVE_MATERIAL_{c}')
            child,z=child_transform(c,neg)
            keep.transform(Matrix.Scale(z,4)@Matrix.Translation(-Vector(child)))
            for name in ('ep04_macro_domain','ep04_food_new'):
                assert keep.attributes.get(name) and reject.attributes.get(name)
            self.food_mesh[c]=keep
            ob=bpy.data.objects.new(f'EP04_FOOD_DISCARDED_{c}',reject);bpy.context.collection.objects.link(ob)
            ob.hide_render=True;self.food_reject[c]=ob
            self.food_audit.append({'cut':c,'axis':a,'keep_negative':neg,'volume_before':v,'volume_keep':va,'volume_remove':vb,'partition_error':err,'normalization':z})
            # Do not mutate meshes already owned by prior visible frames.
            # Every cut is derived from the previous retained mesh.
            bpy.data.meshes.remove(prev)
            prev=keep.copy()
            if c==STOP-1:bpy.data.meshes.remove(prev)
        self.food_hero=bpy.data.objects.new('EP04_FOOD_HERO',self.food_mesh[START]);bpy.context.collection.objects.link(self.food_hero)
        self.food_hero.hide_render=True
        self.table_initial={o.name:o.location.copy() for o in self.environment}
        self.camera_end={}
        for c in range(18,STOP):
            d=Vector(spans(c));self.camera_end[c]=camera_pose((-d*.5,d*.5),max(18,c))
        # Retain the exact macro camera pose at the seam.
        self.camera_end[18]=self.cameras[18]
    def parent_motion(self,c,phase):
        center,z=child_transform(c,owner_side(self.domains,c))
        k=smooth(phase/.78);magnification=1+(z-1)*k
        center=Vector(center)
        oldz=TABLE+.5*spans(c-1)[2];newz=TABLE+.5*spans(c)[2]
        seat=(1-k)*oldz+k*newz
        # Float the enlarged section while moving the physical table down.
        float_weight=smooth((c+phase-21.)/12.)
        origin=Vector((0.,0.,seat*(1-float_weight)))
        return center,k,magnification,z,origin
    def fragment(self,c,phase):
        center,k,s,z,origin=self.parent_motion(c,min(1.,phase))
        axis=EVENTS[c]['axis'];sign=1. if owner_side(self.domains,c) else -1.
        travel=smooth(phase/.65);age=max(0.,phase-.65)
        pos=origin-center*k*s;pos[axis]+=sign*(1.30*travel+2.4*age)
        if axis==2:pos.x+=2.10*travel
        pos.z+=.15*travel
        return pos,s
    def knife_food(self,c,phase,center,k,s,z,origin,hero_loc):
        outgoing=phase<.45;owner=c if outgoing else c+1
        if owner>=STOP:self.knife.hide_render=True;return {'visible':False,'owner':None}
        axis=EVENTS[owner]['axis'];d=Vector(spans(c-1) if outgoing else spans(c))
        if outgoing:
            pos=origin-center*k*s;d*=s
        else:
            pos=hero_loc.copy();d*=s/z
        normal=Vector((0.,0.,0.));normal[axis]=1.
        sweep=Vector((0.,1.,0.)) if axis==2 else Vector((0.,0.,1.))
        long=sweep.cross(normal);sw=1 if axis==2 else 2
        along=next(i for i in range(3) if abs(long[i])>.5)
        span=max(.72,min(1.45,.58+.40*d.z));length=max(3.6,min(7.6,d[along]*2.5))
        low=pos[sw]-.5*d[sw];high=pos[sw]+.5*d[sw]
        u=smooth(phase/.45) if outgoing else smooth((phase-.45)/.55)
        edge=low+(high-low+.9)*u if outgoing else high+.95-(high-low+.95)*u
        pos[sw]=edge+.5*span
        self.knife.location=pos;self.knife.rotation_euler=Matrix((long,sweep,normal)).transposed().to_euler()
        self.knife.scale=(length/8.,span/.88,1.);self.knife.hide_render=False
        # Same calibrated brushed-steel response as the verified macro path.
        steel=self.knife.data.materials[0].node_tree.nodes
        steel['BRUSHED_AMBIENT_STRENGTH'].outputs[0].default_value=.28 if axis==2 else .58
        return {'visible':True,'owner':owner,'axis':axis,'plane_world':pos[axis]}
    def update(self,frame):
        if frame<FIRST:
            self.keylight.data.energy=650.;self.fill.data.energy=400.
            self.front.data.energy=12.;self.rim.data.energy=140.
            self.food_hero.hide_render=True
            for ob in self.food_reject.values():ob.hide_render=True
            for ob in self.environment:
                ob.location=self.table_initial[ob.name];ob.hide_render=False
            self.hero.hide_render=False
            return super().update(frame)
        st=state(frame);c=st['count'];phase=st['phase'];assert START<=c<STOP
        # Absolute values on each frame (no accumulated dimming on seeks).
        # Keep the F451 macro seam identical; roll off light only at crystals.
        crystal=smooth((c+phase-57.)/12.)
        self.keylight.data.energy=650.*(1.-.20*crystal)
        self.fill.data.energy=400.*(1.-.12*crystal)
        self.front.data.energy=12.;self.rim.data.energy=140.*(1.-.40*crystal)
        self.hero.hide_render=True
        center,k,s,z,origin=self.parent_motion(c,phase)
        hero_loc=origin+center*(1.-k)*s
        self.food_hero.hide_render=False;self.food_hero.data=self.food_mesh[c]
        self.food_hero.scale=(s/z,)*3;self.food_hero.location=hero_loc
        set_blend(self.keep_mats[c],c,phase)
        for i,ob in enumerate(self.rejects,1):
            age=c-i+phase;ob.hide_render=not(0<=age<3.)
            if ob.hide_render:continue
            from macro_material import set_progress
            set_progress(self.reject_caps[i],i+min(1.,age))
            co,sc,zo=self.poses[i];axis=self.story['cuts'][i]['axis']
            sign=1. if self.story['cuts'][i]['keep_negative'] else -1.
            ob.scale=(sc,)*3;ob.location=-co*sc+Vector((0,0,zo))
            travel=smooth(age/.65);ob.location[axis]+=sign*(1.30*travel+2.4*max(0.,age-.65))
            if axis==2:ob.location.x+=2.10*travel
            ob.location.z+=.15*travel
        for i,ob in self.food_reject.items():
            age=c-i+phase;ob.hide_render=not(0<=age<3.)
            if ob.hide_render:continue
            ob.location,scale=self.fragment(i,age);ob.scale=(scale,)*3
            set_blend(self.remove_mats[i],i,min(1.,age))
        pa,ta=self.camera_end[c-1];pb,tb=self.camera_end[c]
        float_weight=smooth((c+phase-21.)/12.)
        # Camera moves with the retained material, not a new distant shot.
        table_aim=TABLE+.5*((1-k)*spans(c-1)[2]+k*spans(c)[2])
        offset=Vector((0.,0.,-table_aim*float_weight))
        self.cam.location=pa.lerp(pb,k)+offset;look_at(self.cam,ta.lerp(tb,k)+offset)
        self.cam.data.lens=85.
        self.beam.hide_render=True;self.late_beam.hide_render=True
        for ob in self.environment:
            ob.location=self.table_initial[ob.name]+Vector((0.,0.,-8.*float_weight))
            ob.hide_render=float_weight>.999
        # Shared camera-space background and bokeh remain native.
        top=(151,107,69);target=(174,182,189);q=smooth((frame-520.)/320.)
        top=tuple((1-q)*a+q*b for a,b in zip(top,target))
        bottom=tuple((1-q)*a+q*b for a,b in zip((151,107,69),(123,141,156)))
        self.bg_ramp.color_ramp.elements[0].color=bg_linear(bottom)
        self.bg_ramp.color_ramp.elements[1].color=bg_linear(top)
        import render as base
        base.update_soft_lights('watermelon',frame,self.bokeh)
        for ob in self.bokeh:
            depth=float(ob.get('camera_depth',29));w=depth*self.cam.data.sensor_width/self.cam.data.lens
            ob.location=((ob['screen_x']-.5)*w,(.5-ob['screen_y'])*w*1920/1080,-depth)
            ob.scale=(ob['screen_radius']*w,ob['screen_radius']*w,1)
        bw=35*self.cam.data.sensor_width/self.cam.data.lens
        self.bg.scale=(bw/30,bw*1920/1080/60,1)
        if float_weight<.999:
            base.update_macro_focus(self.environment,self.cam,'watermelon',self.opening_keys)
            update_wood_optics(self.environment,self.cam,'watermelon',frame)
        color='#eab17a' if c<37 else '#ffd65a'
        for key,val in [('counter',str(c)),('label',st['label']),('size',size_text(st['size_m']))]:self.hud.set(key,val)
        self.hud.texts['label']['y']=1397
        self.hud.set('label',st['label'])
        self.hud.set('cuts',col=color);self.hud.set('size',col=color)
        for key in ('question','question2','watermark','final_title','final_scale','final_explain','final_count','final_no'):self.hud.set(key,visible=False)
        self.hud.set('size_word');self.hud.panel.hide_render=True
        knife=self.knife_food(c,phase,center,k,s,z,origin,hero_loc)
        scene=bpy.context.scene;scene.frame_set(frame);bpy.context.view_layer.update()
        pts=[world_to_camera_view(scene,self.cam,self.food_hero.matrix_world@v.co) for v in self.food_hero.data.vertices]
        rect=[min(v.x for v in pts),min(v.y for v in pts),max(v.x for v in pts),max(v.y for v in pts)]
        assert all(math.isfinite(x) for x in rect) and all(v.z>0 for v in pts)
        return dict(st,hero_rect=rect,knife=knife,native_cut18_continuation=True,
            vertices=len(self.food_hero.data.vertices),visible_fragments=sum(not o.hide_render for o in self.food_reject.values())+sum(not o.hide_render for o in self.rejects))
def main():
    p=argparse.ArgumentParser();p.add_argument('--asset',type=Path,required=True);p.add_argument('--lock',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--frames',default=','.join(map(str,CHECK)));p.add_argument('--validate-only',action='store_true')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);lock=json.loads(a.lock.read_text());assert sha(a.asset)==lock['sha256']==LOCK
    a.film='watermelon';a.engine='cycles';a.samples=16;a.resolution_percentage=100;a.output.mkdir(parents=True,exist_ok=True)
    receipt={'status':'STARTED','scope':'EP04 real mesh continuation cuts19..78','asset':lock,'native_geometry':True,
        'reference_raster_playback':False,'commit':os.environ.get('GITHUB_SHA'),'domain_check':validate(),'frames':[]}
    try:
        f=ChocolateFood(a,a.asset);scene=bpy.context.scene
        receipt['partitions']=f.food_audit
        states=[f.update(n) for n in range(FIRST,END)]
        assert len(states)==1055
        # Verify arbitrary frame seeks against the sequential state receipts.
        for n in (1506,452,1220,797,453,796,1506):
            assert f.update(n)==states[n-FIRST],('Seek mismatch',n)
        receipt['validated_states']=len(states);receipt['seek_equivalence']=True
        (a.output/'food_states.json').write_text(json.dumps(states,indent=2))
        if not a.validate_only:
            for n in map(int,a.frames.split(',')):
                st=f.update(n);path=a.output/f'frame_{n:06d}.png';scene.render.filepath=str(path.resolve())
                t=time.monotonic();bpy.ops.render.render(write_still=True)
                st.update(sha256=sha(path),seconds=round(time.monotonic()-t,3));receipt['frames'].append(st)
                print('FRAME_RECEIPT '+json.dumps(st),flush=True)
        receipt['status']='TECHNICAL_PASS'
    except Exception as e:receipt['status']='FAILED';receipt['error']=str(e);raise
    finally:(a.output/'native_receipt.json').write_text(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
