"""Native Blender typography measured in output pixels.

Unit-size glyph tessellation avoids the small-curve damage found in R02.
Separate camera planes with perspective compensation prevent text Z fighting.
"""
import bpy, math, re
from pathlib import Path
from common import mesh
from label_timing import label_state
ROOT=Path(__file__).parent
W,H=1080,1920

def linear(c):
    return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4

def color(value):
    value=value.lstrip('#')
    return tuple(linear(int(value[i:i+2],16)/255) for i in (0,2,4))

class HUD:
    def __init__(self,camera):
        self.camera=camera; self.texts={}; self.glyph_cache={}; self.fonts={}; self.d=1.0
        for weight in (400,500,700,800,900):
            path=ROOT/'fonts'/f'Poppins-{weight}.ttf'
            if not path.exists(): raise FileNotFoundError(path)
            self.fonts[weight]=bpy.data.fonts.load(str(path))
        self.add('counter','0',540,169.5,132,900,metric='0')
        self.add('cuts','C U T S',540,298.5,30,800,'#ff625c')
        self.add('question','HOW MANY CUTS UNTIL',540,418.5,46,900)
        self.add('question2','THE PLANCK LENGTH?',540,505,45,900,'#ffcd53')
        self.add('label','A WATERMELON',540,1397,47,900)
        self.add('size','32.0 cm',540,1497.5,64,900,'#ff625c',metric='0')
        self.add('size_word','S I Z E',540,1577,19,800)
        self.add('watermark','@NeonBounceHQ',540,1657.5,23.86,500,'#c3beba')
        self.add('final_title','THE PLANCK LENGTH',540,638.5,56,900)
        self.add('final_scale','1.6 × 10⁻³⁵ m',540,767.5,90,900,'#ffd25a',metric='0')
        self.add('final_explain','the smallest length that makes sense\nin physics',540,914.75,27.80,500,line_spacing=50.5)
        self.add('final_count','342 CUTS',540,1112,89,900,metric='0')
        self.add('final_no',"you can't cut any further",540,1228.5,32.32,500,'#c9bcff')
        self.panel=self.rounded_panel()

    def material(self,name,col):
        m=bpy.data.materials.new(name); m.use_nodes=True
        n=m.node_tree.nodes; n.clear()
        transparent=n.new('ShaderNodeBsdfTransparent'); emit=n.new('ShaderNodeEmission')
        emit.inputs[0].default_value=(*color(col),1)
        alpha=n.new('ShaderNodeMixShader'); alpha.inputs[0].default_value=1
        output=n.new('ShaderNodeOutputMaterial'); links=m.node_tree.links
        links.new(transparent.outputs[0],alpha.inputs[1]); links.new(emit.outputs[0],alpha.inputs[2]); links.new(alpha.outputs[0],output.inputs[0])
        m.surface_render_method='DITHERED'
        return m,emit,alpha

    def glyph(self,body,weight,offset=0):
        key=(body,weight,round(offset,6))
        if key in self.glyph_cache: return self.glyph_cache[key]
        curve=bpy.data.curves.new('UNIT_GLYPH','FONT'); curve.body=body; curve.font=self.fonts[weight]
        curve.size=1.0; curve.align_x='LEFT'; curve.align_y='BOTTOM_BASELINE'; curve.resolution_u=16; curve.offset=offset
        temp=bpy.data.objects.new('UNIT_GLYPH',curve); bpy.context.collection.objects.link(temp); bpy.context.view_layer.update()
        data=bpy.data.meshes.new_from_object(temp.evaluated_get(bpy.context.evaluated_depsgraph_get())); data.name='GLYPH_'+body[:32]; data.materials.clear()
        coords=[v.co for v in data.vertices]
        bounds=(min(v.x for v in coords),max(v.x for v in coords),min(v.y for v in coords),max(v.y for v in coords)) if coords else (0,0,0,0)
        bpy.data.objects.remove(temp,do_unlink=True); bpy.data.curves.remove(curve)
        self.glyph_cache[key]=(data,bounds)
        return data,bounds

    def add(self,key,body,x,y,px,weight=800,col='#ffffff',metric='H',line_spacing=77):
        self.texts[key]={'body':body,'x':x,'y':y,'px':px,'weight':weight,'color':col,'metric':metric,'line_spacing':line_spacing,'opacity':1,'objects':[]}

    def object_for(self,key,index,layer):
        row=self.texts[key]
        while len(row['objects'])<=index:
            entries=[]
            for suffix,col in [('shadow','#171318'),('outline','#292127'),('front',row['color'])]:
                ob=bpy.data.objects.new('HUD_'+key+'_'+str(len(row['objects']))+'_'+suffix,bpy.data.meshes.new('EMPTY_TEXT_MESH'))
                bpy.context.collection.objects.link(ob); ob.parent=self.camera
                material,emit,alpha=self.material(ob.name,col)
                entries.append({'object':ob,'material':material,'emission':emit,'alpha':alpha,'solid_connected':False})
            row['objects'].append(entries)
        return row['objects'][index][layer]

    def screen_width(self,depth):
        return self.camera.data.sensor_width/self.camera.data.lens*depth

    def piece(self,key,index,body,cx,cy,font_scale,opacity):
        row=self.texts[key]; unit,bbox=self.glyph(body,row['weight']); middle=[(bbox[0]+bbox[1])/2,(bbox[2]+bbox[3])/2]
        if row['metric']=='0':
            metric=self.glyph('0',row['weight'])[1];middle[1]=(metric[2]+metric[3])/2
        # Stroke expansion happens at unit size, before world scaling.
        for layer,(depth,dx,dy,stroke) in enumerate([(1.025,1.6,4.0,1.15),(1.012,0,0,1.0),(1.0,0,0,0)]):
            item=self.object_for(key,index,layer); ob=item['object']
            data,_=self.glyph(body,row['weight'],stroke/max(font_scale,1e-6)) if stroke else (unit,bbox)
            ob.data=data
            if not ob.material_slots: data.materials.append(None)
            ob.material_slots[0].link='OBJECT'; ob.material_slots[0].material=item['material']
            worldpx=self.screen_width(depth)/W; scale=font_scale*worldpx
            ob.scale=(scale,scale,scale)
            ob.location=((cx+dx-W/2)*worldpx-middle[0]*scale,(H/2-cy-dy)*worldpx-middle[1]*scale,-depth)
            ob.hide_render=opacity<=.001
            alpha=opacity*(.64 if layer==0 else 1)
            item['alpha'].inputs[0].default_value=alpha
            solid=alpha>=.999999
            if solid!=item['solid_connected']:
                output=next(n for n in item['material'].node_tree.nodes if n.type=='OUTPUT_MATERIAL')
                shader=item['emission'] if solid else item['alpha']
                item['material'].node_tree.links.new(shader.outputs[0],output.inputs['Surface'])
                item['solid_connected']=solid
            if layer==2: item['emission'].inputs[0].default_value=(*color(row['color']),1)

    def layout(self,key):
        row=self.texts[key]; body=row['body']; mb=self.glyph(row['metric'],row['weight'])[1]
        scale=row['px']/max(.000001,mb[3]-mb[2])
        science=re.fullmatch(r'(.+ × 10)([⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+) m',body)
        count=0
        if science:
            exponent=science.group(2).translate(str.maketrans('⁻⁰¹²³⁴⁵⁶⁷⁸⁹','-0123456789'))
            runs=[(science.group(1),1,0),(exponent,.57,-row['px']*.445),('m',1,0)]
            widths=[]
            for text,ratio,dy in runs:
                b=self.glyph(text,row['weight'])[1]; widths.append((b[1]-b[0])*scale*ratio)
            gap=row['px']*.16; total=sum(widths)+gap*2; factor=min(1,1010/total); x=row['x']-total*factor/2
            row['layout_width']=total*factor
            for i,((text,ratio,dy),width) in enumerate(zip(runs,widths)):
                self.piece(key,i,text,x+width*factor/2,row['y']+dy*factor,scale*ratio*factor,row['opacity']); x+=(width+gap)*factor
            count=3
        else:
            lines=body.split('\n'); widths=[]
            for text in lines:
                b=self.glyph(text,row['weight'])[1]; widths.append((b[1]-b[0])*scale)
            factor=min(1,1010/max(max(widths,default=1),1))
            row['layout_width']=max(widths,default=1)*factor
            for i,text in enumerate(lines):
                cy=row['y']+(i-(len(lines)-1)/2)*row['line_spacing']
                self.piece(key,i,text,row['x'],cy,scale*factor,row['opacity'])
            count=len(lines)
        for entries in row['objects'][count:]:
            for item in entries: item['object'].hide_render=True

    def set(self,key,body=None,col=None,visible=True,opacity=1):
        row=self.texts[key]
        if body is not None: row['body']=body
        if col is not None: row['color']=col
        row['opacity']=opacity if visible else 0; self.layout(key)

    def rounded_panel(self):
        vertices=[(0,0,0)]
        for cx,cy,a in [(195,75,0),(-195,75,90),(-195,-75,180),(195,-75,270)]:
            for j in range(9):
                angle=math.radians(a+j*90/8); vertices.append((cx+25*math.cos(angle),cy+25*math.sin(angle),0))
        faces=[(0,i,1 if i==len(vertices)-1 else i+1) for i in range(1,len(vertices))]
        material,_,alpha=self.material('STRAWBERRY_SIZE_PANEL','#171310'); alpha.inputs[0].default_value=.62
        return mesh('STRAWBERRY_SIZE_PANEL',vertices,faces,material,self.camera)

    def update(self,t,count,label,size,color='#ff625c',film='watermelon',final_start=48):
        frame=round(t*60); measured=label_state(film,frame); final=t>=final_start
        self.texts['size']['weight']=700 if film=='watermelon' else 900
        self.set('counter',str(count),visible=not final); self.set('cuts',col=color,visible=not final)
        actual_label=measured['lower_label'] or label; self.texts['label']['y']=1360 if '\n' in actual_label else 1397
        self.set('label',actual_label,visible=not final,opacity=measured['lower_opacity'])
        self.set('size',size,col=color,visible=not final); self.set('size_word',visible=not final)
        self.set('question',opacity=measured['question_opacity']); self.set('question2',opacity=measured['question_opacity'])
        self.set('watermark')
        for key,alpha in measured['outro'].items():
            text=(('333' if film=='strawberry' else '342')+' CUTS') if key=='final_count' else None
            self.set(key,text,opacity=alpha)
        depth=1.04; px=self.screen_width(depth)/W
        panel_width=max(440,self.texts['size']['layout_width']+80)
        self.panel.scale=(px*panel_width/440,px,px); self.panel.location=(0,(H/2-1530)*px,-depth)
        self.panel.hide_render=film!='strawberry' or final
