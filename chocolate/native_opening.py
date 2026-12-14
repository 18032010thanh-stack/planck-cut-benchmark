"""Native EP04 source scene. Import the existing closed chocolate mesh,
preserve actual geometry, and test the first two physical cuts. No final claim.
"""
import argparse,hashlib,json,math,sys,time
from pathlib import Path
import bpy,bmesh
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'production'));sys.path.insert(0,str(ROOT/'chocolate'))
import render as base
from common import empty,mat
from hud import HUD
from label_timing import label_state
from episode_profile import assign_story
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def chocolate_material(name,section=False):
    # Native PBR finish applied to a licensed existing mesh. Not a new
    # model, texture image, or AI-generated texture.
    m=mat(name,(.100,.028,.012,1),.51 if section else .38,0.)
    ns=m.node_tree.nodes;links=m.node_tree.links;p=ns.get('Principled BSDF')
    p.inputs['Specular IOR Level'].default_value=.28 if section else .34
    p.inputs['Coat Weight'].default_value=.015 if section else .035
    p.inputs['Coat Roughness'].default_value=.43
    tex=ns.new('ShaderNodeTexCoord')
    noise=ns.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=46. if section else 33.
    noise.inputs['Detail'].default_value=3.5;noise.inputs['Roughness'].default_value=.62
    links.new(tex.outputs['Object'],noise.inputs['Vector'])
    ramp=ns.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position=.18
    ramp.color_ramp.elements[0].color=(.047,.013,.005,1)
    ramp.color_ramp.elements[1].position=.82
    ramp.color_ramp.elements[1].color=(.135,.043,.016,1)
    links.new(noise.outputs['Fac'],ramp.inputs[0]);links.new(ramp.outputs[0],p.inputs['Base Color'])
    bump=ns.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.30 if section else .045
    bump.inputs['Distance'].default_value=.011 if section else .003
    links.new(noise.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs[0],p.inputs['Normal'])
    return m
class ChocolateHUD(HUD):
    def update(self,t,count,label,size,color='#eab17a',film='watermelon',final_start=48):
        measured=label_state('watermelon',round(t*60))
        self.set('counter',str(count));self.set('cuts',col='#eab17a')
        self.set('question',opacity=measured['question_opacity'])
        self.set('question2',opacity=measured['question_opacity'])
        self.set('label','A CHOCOLATE BAR')
        self.set('size',self.size_by_count.get(count,'19.0 cm'),col='#eab17a')
        self.set('size_word');self.set('watermark',visible=False)
        for key in measured['outro']:self.set(key,opacity=0)
        self.panel.hide_render=True
class MacroTimeline(base.Timeline):
    def state(self,frame):
        c,p,_=super().state(frame)
        assert 0<=c<=2,'EP04 first-XY-cut proof only'
        return c,p,(0,'A CHOCOLATE BAR','fruit','#eab17a')
class ChocolateProof(base.Film):
    def __init__(self,args,asset):
        self.asset_path=asset
        args.film='watermelon'
        super().__init__(args)
        self.timeline=MacroTimeline('watermelon')
        self.hud.__class__=ChocolateHUD
        self.init_planes()
    def source(self,stage):
        if stage!='fruit':return super().source(stage)
        if stage in self.sources:return self.sources[stage]
        before=set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(self.asset_path));bpy.context.view_layer.update()
        imported=[o for o in bpy.data.objects if o not in before]
        meshes=[o for o in imported if o.type=='MESH']
        assert len(meshes)==1
        o=meshes[0];d=o.data.copy();d.transform(o.matrix_world)
        bm=bmesh.new();bm.from_mesh(d)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-6)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        assert not any(e.is_boundary or not e.is_manifold for e in bm.edges),'Chocolate shell is not closed'
        tri=sum(len(f.verts)-2 for f in bm.faces);assert tri==436
        source_bounds=(Vector(tuple(min(v.co[i] for v in bm.verts) for i in range(3))),
                       Vector(tuple(max(v.co[i] for v in bm.verts) for i in range(3))))
        bm.to_mesh(d);bm.free()
        lo,hi=source_bounds;extent=hi-lo
        assert extent.z<min(extent.x,extent.y)*.25,'Expected a thin horizontal tablet'
        d.transform(Matrix.Scale(2./max(extent),4)@Matrix.Translation(-(lo+hi)*.5))
        # Fit actual pre-existing beveled facets with weighted normals only;
        # retain all authored silhouette and surface triangles.
        for poly in d.polygons:poly.use_smooth=True
        d.materials.clear();d.materials.append(chocolate_material('CHOCOLATE_EXTERIOR'))
        d.materials.append(chocolate_material('CHOCOLATE_FRACTURE',True))
        for f in d.polygons:f.material_index=0
        root=empty('LICENSED_QUATERNIUS_CHOCOLATE')
        obj=bpy.data.objects.new('IMPORTED_CHOCOLATE_BAR',d);bpy.context.collection.objects.link(obj);obj.parent=root
        obj['asset_imported']=True;obj['source_triangle_count']=tri
        for obj0 in imported:bpy.data.objects.remove(obj0,do_unlink=True)
        h={'root':root,'objects':[obj],'stage':'fruit','film':'watermelon','native_procedural':False,
           'asset_imported':True,'source_triangles':tri,'source_extent':list(extent),'asset_sha256':sha(self.asset_path)}
        self.stabilize_surface_coordinates(h);obj.hide_render=True;root.hide_render=True
        self.sources[stage]=h;return h
    def init_planes(self):
        # The shared proof uses exactly the first two vertical plane cuts;
        # the final episode must switch to the dedicated longest-edge plan
        # before the thin dimension is repeatedly cut.
        h=self.source('fruit');m=self.baked_mesh(h['objects'][0],'fruit')
        lo=Vector(tuple(min(v.co[i] for v in m.vertices) for i in range(3)))
        hi=Vector(tuple(max(v.co[i] for v in m.vertices) for i in range(3)))
        self.story=assign_story(list(hi-lo));self.fruit_planes=[]
        dims=hi-lo;physical=dims*.095;display_sizes={0:max(physical)}
        signs=[]
        for k,axis in enumerate((1,0,2)):
            p=(lo[axis]+hi[axis])*.5
            self.fruit_planes.append(p);signs.append(True);hi[axis]=p
            physical[axis]*=.5;display_sizes[k+1]=max(physical)
        self.fruit_display_planes=self.fruit_planes
        self.hud.size_by_count={i:f'{100*v:.1f} cm' for i,v in display_sizes.items()}
        original=base.fruit_keep_negative
        base.fruit_keep_negative=lambda film,index,axis: signs[index] if film=='watermelon' and index<len(signs) else original(film,index,axis)
        bpy.data.meshes.remove(m)
    def update(self,frame):
        r=super().update(frame);r['label']='A CHOCOLATE BAR';r['episode']='EP04';return r
def main():
    p=argparse.ArgumentParser();p.add_argument('--asset',type=Path,required=True);p.add_argument('--lock',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    lock=json.loads(a.lock.read_text());assert sha(a.asset)==lock['sha256'] and lock['license']=='CC0-1.0'
    a.engine='cycles';a.samples=16;a.resolution_percentage=100;a.film='watermelon';a.output.mkdir(parents=True,exist_ok=True)
    f=ChocolateProof(a,a.asset);scene=bpy.context.scene
    receipt={'status':'STARTED','scope':'EP04 native imported macro proof, not full production','film':'chocolate',
             'native_geometry':True,'reference_raster_playback':False,'blender':bpy.app.version_string,
             'asset':lock,'source_triangles':f.sources['fruit']['source_triangles'],'frames':[]}
    (a.output/'physical_scale_plan.json').write_text(json.dumps(f.story,indent=2))
    try:
        for n in (0,26,59):
            state=f.update(n);assert state['objects']>0
            state['seconds']=0.
            if n==0:
                bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str((a.output/'EP04_CHOCOLATE_IMPORTED.blend').resolve()))
            t=time.monotonic();scene.render.filepath=str((a.output/f'frame_{n:06d}.png').resolve());bpy.ops.render.render(write_still=True)
            state['seconds']=round(time.monotonic()-t,3);state['sha256']=sha(a.output/f'frame_{n:06d}.png')
            receipt['frames'].append(state)
        receipt['status']='TECHNICAL_PASS'
    except Exception as exc:
        receipt['status']='FAILED';receipt['error']=str(exc);raise
    finally:(a.output/'native_receipt.json').write_text(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
