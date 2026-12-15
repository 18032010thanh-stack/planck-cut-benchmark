"""Shared native cubic-curve geometry only, adapted for the independent V02 art.
No old film pose, timing, scene or source raster is imported.
"""
import re
import bpy
from mathutils import Matrix, Vector
CANVAS=(540.,960.)
PALETTE={}
def srgb(v):return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
def material(name, namespace="shared"):
    key="CAR_V02_NATIVE_"+namespace+"_"+name+"_"+PALETTE[name]
    m=bpy.data.materials.get(key)
    if m:return m
    rgb=tuple(srgb(int(PALETTE[name][i:i+2],16)/255)for i in (0,2,4))
    m=bpy.data.materials.new(key);m.use_nodes=True;m.diffuse_color=(*rgb,1)
    n=m.node_tree.nodes;n.clear();e=n.new('ShaderNodeEmission');e.inputs['Color'].default_value=(*rgb,1)
    e.inputs['Strength'].default_value=1;o=n.new('ShaderNodeOutputMaterial');m.node_tree.links.new(e.outputs[0],o.inputs['Surface'])
    m['authorship']='Independent V02 observed display palette in actual Standard native view'
    return m
def parse_path(path):
    """Small absolute M/L/C/Q/Z reader; preserves every authored cubic handle."""
    ts=re.findall(r'[MLCQZ]|[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?',path)
    i=0;nodes=[];closed=False
    while i<len(ts):
        cmd=ts[i];i+=1
        count={'M':2,'L':2,'C':6,'Q':4,'Z':0}[cmd]
        vals=[float(v)for v in ts[i:i+count]];i+=count
        if cmd=='M':
            p=tuple(vals);nodes.append({'p':p,'l':p,'r':p})
        elif cmd=='L':
            p=tuple(vals);nodes[-1]['r']=nodes[-1]['p'];nodes.append({'p':p,'l':p,'r':p})
        elif cmd=='C':
            a=tuple(vals[:2]);b=tuple(vals[2:4]);p=tuple(vals[4:]);nodes[-1]['r']=a
            nodes.append({'p':p,'l':b,'r':p})
        elif cmd=='Q':
            q=Vector(vals[:2]);p=Vector(vals[2:]);old=Vector(nodes[-1]['p'])
            nodes[-1]['r']=tuple(old+(q-old)*2/3);nodes.append({'p':tuple(p),'l':tuple(p+(q-p)*2/3),'r':tuple(p)})
        elif cmd=='Z':closed=True
    if closed and len(nodes)>1 and nodes[-1]['p']==nodes[0]['p']:
        nodes[0]['l']=nodes[-1]['l'];nodes.pop()
    return nodes,closed

class Drawing:
    def __init__(self,scene,name,depth,frame):
        self.scene=scene;self.name=name;self.frame=frame;self.depth=depth;self.layers=[];self.groups={}
        self.collection=bpy.data.collections.new(name);scene.collection.children.link(self.collection)
        self.root=bpy.data.objects.new(name+' CONTROLS',None);self.collection.objects.link(self.root)
        self.root.matrix_world=scene.camera.matrix_world @ Matrix.Translation((0,0,-depth))
        vv=scene.camera.data.view_frame(scene=scene)
        halfheight=max(abs(p.y/p.z)for p in vv)*depth
        self.unit=2*halfheight/CANVAS[1]
        self.root['drawing_method']='Original authored cubic Bézier contours, native layered fill and ink'
        self.root['probe_only']=True;self.root['reference_frame_observed']=frame
        self.root['canvas_units']=list(CANVAS);self.root['world_units_per_canvas_unit']=self.unit

    def group(self,name,pivot):
        if name in self.groups:return self.groups[name]
        ob=bpy.data.objects.new(self.name+' '+name,None);self.collection.objects.link(ob);ob.parent=self.root
        ob.location=((pivot[0]-CANVAS[0]/2)*self.unit,(CANVAS[1]/2-pivot[1])*self.unit,0)
        ob['drawing_pivot']=list(pivot);ob['purpose']='Editable artwork and animation anchor'
        self.groups[name]=ob;return ob

    def shape(self,name,path,color,layer,group='body',pivot=(270,620),outline=0,stroke=False):
        nodes,closed=parse_path(path);parent=self.group(group,pivot)
        # A remapped drawing can add a new mouth/hand to an existing group.
        # Coordinates must use that group's actual retained pivot, not the
        # caller's new suggested pivot; otherwise the part jumps off the face.
        pivot=tuple(parent['drawing_pivot'])
        if not stroke and not closed:raise ValueError('Filled shape must be closed: '+name)
        def create(suffix,ma,ink=False):
            curve=bpy.data.curves.new(self.name+' '+name+suffix,'CURVE')
            curve.dimensions='3D' if ink else '2D';curve.resolution_u=16;curve.render_resolution_u=24
            if ink:curve.bevel_depth=outline*self.unit/2;curve.bevel_resolution=3;curve.use_fill_caps=True
            else:curve.fill_mode='BOTH'
            sp=curve.splines.new('BEZIER');sp.bezier_points.add(len(nodes)-1);sp.use_cyclic_u=closed
            for pt,row in zip(sp.bezier_points,nodes):
                def co(p):return ((p[0]-pivot[0])*self.unit,-(p[1]-pivot[1])*self.unit,0)
                pt.co=co(row['p']);pt.handle_left_type='FREE';pt.handle_right_type='FREE'
                pt.handle_left=co(row['l']);pt.handle_right=co(row['r'])
            ob=bpy.data.objects.new(self.name+' '+name+suffix,curve);self.collection.objects.link(ob);ob.parent=parent
            ob.location.z=layer*.00025+(.00005 if ink else 0)
            # Flatten stroke thickness in depth so later fills occlude it cleanly.
            if ink:ob.scale.z=.003
            curve.materials.append(material(ma,self.name))
            for flag in ['visible_shadow','visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter']:
                if hasattr(ob,flag):setattr(ob,flag,False)
            ob['authored_curve']=True;ob['drawing_layer']=layer;ob['source_path']=path;ob['shape_label']=name
            ob['shape_role']='ink stroke' if ink else 'flat authored fill'
            self.layers.append(ob);return ob
        fill=None
        if not stroke:fill=create(' fill',color)
        if outline>0:create(' ink','ink',True)
        return fill

    def stroke(self,name,path,layer,width=2,group='body',pivot=(270,620)):
        return self.shape(name,path,'ink',layer,group,pivot,width,True)
