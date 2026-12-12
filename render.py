"""G60 • Blender camera-space cel render engine and batch entrypoint."""
import sys, os, time, traceback, bpy, numpy as np, math
from pathlib import Path
BASE=Path(__file__).resolve().parent if '__file__' in globals() and os.path.isfile(__file__) else Path(bpy.path.abspath('//'))
if str(BASE) not in sys.path:sys.path.insert(0,str(BASE))
import ink
from ink import rect,radial,transform
err=[]
def draw(scene,f):
    rect(0,0,960,540,'191d32')
    cam=scene.camera
    z=9.6/cam.data.ortho_scale
    with transform(480-z*cam.location.x*100,270+z*cam.location.y*100,z,angle=math.degrees(cam.rotation_euler.z)):
        with transform(-480,-270):
            if os.getenv('TEST')=='1':
                import broadcast
                with transform(sx=1.2):broadcast.gauge(f)
            elif f<854:
                import action
                action.draw(f)
            elif 1034<=f<1324:
                import broadcast
                broadcast.draw(f)
            else:
                import closing
                closing.draw(f)
    if scene.get('Lens shading',True):
        rect(0,0,960,540,radial(480,263,586,(0,'09072100'),(.51,'09072101'),(.84,'08051c27'),(1,'07041956')))
_LUT=np.arange(256,dtype=np.float32)/255
_LUT=np.where(_LUT<=.04045,_LUT/12.92,((_LUT+.055)/1.055)**2.4)
class G60Engine(bpy.types.RenderEngine):
    bl_idname='G60_INK'
    bl_label='Gravity | Cel & Ink'
    bl_use_preview=False
    def render(self,depsgraph):
        s=depsgraph.scene_eval
        w=s.render.resolution_x*s.render.resolution_percentage//100
        h=s.render.resolution_y*s.render.resolution_percentage//100
        try:
            surf=ink.canvas(lambda:draw(s,s.frame_current),w)
            buf=np.frombuffer(surf.get_data(),np.uint8).reshape(h,w,4)[::-1]
            pix=np.empty((h,w,4),dtype=np.float32)
            pix[:,:,:3]=_LUT[buf[:,:,2::-1]];pix[:,:,3]=1.
            result=self.begin_result(0,0,w,h)
            result.layers[0].passes['Combined'].rect=pix.reshape(w*h,4)
            self.end_result(result)
        except Exception:
            err.append(s.frame_current);traceback.print_exc()
            raise
def register():
    if hasattr(bpy.types,'G60Engine'):
        bpy.utils.unregister_class(bpy.types.G60Engine)
    bpy.utils.register_class(G60Engine)
def init():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.name='Gravity | Stage'
    c=bpy.data.cameras.new('Rostrum');c.type='ORTHO';c.ortho_scale=9.6
    ob=bpy.data.objects.new('Camera | 16x9',c);s.collection.objects.link(ob);ob.location.z=10;s.camera=ob
    s['Lens shading']=True
    s.render.engine='G60_INK'
    s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
    s.render.fps=30;s.frame_start=0;s.frame_end=1799
    s.view_settings.view_transform='Standard'
    s.render.dither_intensity=.7;s.render.film_transparent=False
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=12
    return s
def run():
    register()
    args=sys.argv[sys.argv.index('--')+1:]
    a,b,w,folder=map(str,args[:4]);a,b,w=int(a),int(b),int(w)
    assert 0<=a<=b<=1799
    s=init()
    s.render.resolution_x=w;s.render.resolution_y=round(w*9/16)
    os.makedirs(folder,exist_ok=True)
    s.frame_start=a;s.frame_end=b;s.frame_set(a);s.render.filepath=os.path.abspath(folder)+'/f####'
    t=time.time()
    bpy.ops.render.render(animation=True)
    print('G60 RECEIPT',bpy.app.version_string,a,b,w,'seconds',round(time.time()-t,3),'errors',err,flush=True)
    if err:raise RuntimeError(err)
if __name__=='__main__':run()
